"""API comment inbox and durable reply ledger. No paid AI API is used."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

import api_publish as api
from pipeline import ROOT, Lock, active_platforms, load_env, read_json, write_json

BASE = "https://www.googleapis.com/youtube/v3"
LEDGER = ROOT / "output/comment_api_ledger.json"
INBOX = ROOT / "output/comment_inbox.json"


class Client:
    def __init__(self, platform):
        self.platform = platform
        if platform == "youtube":
            self.token = api.yt_access_token()
            self.headers = {"Authorization": f"Bearer {self.token}"}
            channels = self.get("channels", part="snippet", mine="true")["items"]
            self.owner = channels[0]["id"]
        else:
            self.owner, self.token = api.fb_creds()
            self.headers = {"Authorization": f"Bearer {self.token}"}

    def get(self, path, **params):
        base = BASE if self.platform == "youtube" else api.GRAPH
        return api._check(requests.get(f"{base}/{path}", params=params,
                                      headers=self.headers, timeout=30))

    def pages(self, path, **params):
        # Pagination follows cursors on our own API host, never arbitrary URLs.
        for _ in range(100):
            data = self.get(path, **params)
            yield from data.get("items" if self.platform == "youtube" else "data", [])
            if self.platform == "youtube":
                cursor = data.get("nextPageToken")
                if not cursor:
                    return
                params["pageToken"] = cursor
            else:
                paging = data.get("paging", {})
                cursor = paging.get("cursors", {}).get("after")
                if not paging.get("next") or not cursor:
                    return
                params["after"] = cursor
        raise RuntimeError("Pagination limit reached; inbox is incomplete")

    def replies(self, parent):
        if self.platform == "youtube":
            for r in self.pages("comments", part="snippet", parentId=parent, maxResults=100, textFormat="plainText"):
                s = r["snippet"]
                yield r["id"], s.get("authorChannelId", {}).get("value"), s.get("textOriginal", s.get("textDisplay", ""))
        else:
            for r in self.pages(f"{parent}/comments", fields="id,message,from", limit=100):
                yield r["id"], r.get("from", {}).get("id"), r.get("message", "")

    def post(self, parent, text, starter=False):
        if self.platform == "youtube":
            path = "commentThreads" if starter else "comments"
            body = {"snippet": {"videoId": parent, "topLevelComment": {"snippet": {"textOriginal": text}}}} if starter else {"snippet": {"parentId": parent, "textOriginal": text}}
            data = api._check(requests.post(f"{BASE}/{path}", params={"part": "snippet"},
                                           headers=self.headers, json=body, timeout=30))
            return data["snippet"]["topLevelComment"]["id"] if starter else data["id"]
        return api._check(requests.post(f"{api.GRAPH}/{parent}/comments", headers=self.headers,
                                       data={"message": text}, timeout=30))["id"]


def stamp():
    return datetime.now(timezone.utc).isoformat()


def starter(platform, post_id, text, episode):
    """Reserve before POST. Ambiguous network failures never cause blind retries."""
    with Lock("comments"):
        ledger = read_json(LEDGER, {})
        key = f"starter:{platform}:{post_id}"
        if key in ledger:
            return f"starter {ledger[key]['status']} (pin manually)"
        client = Client(platform)
        ledger[key] = dict(status="pending", episode=episode, text=text, at=stamp())
        write_json(LEDGER, ledger)
        try:
            cid = client.post(post_id, text, starter=True)
        except Exception:
            # pending is intentionally retained for reconciliation, not reposted.
            raise RuntimeError("Starter outcome unconfirmed; inspect comment ledger before retrying") from None
        ledger[key].update(status="posted", comment_id=cid)
        write_json(LEDGER, ledger)
        return "starter posted (pin manually)"


def owned_reply(client, parent):
    return next((cid for cid, owner, _ in client.replies(parent) if owner == client.owner), None)


def collect():
    """Read public top-level comments. Never mark errors as empty success."""
    with Lock("comments"):
        ledger = read_json(LEDGER, {})
        inbox, errors, skipped = [], [], []
        for platform in active_platforms():
            try:
                client = Client(platform)
                if platform == "youtube":
                    rows = []
                    for thread in client.pages("commentThreads", part="snippet", allThreadsRelatedToChannelId=client.owner,
                                               maxResults=100, order="time", textFormat="plainText"):
                        top = thread["snippet"]["topLevelComment"]
                        s = top["snippet"]
                        rows.append(dict(id=top["id"], post_id=s.get("videoId"), text=s.get("textDisplay", ""),
                                         author=s.get("authorChannelId", {}).get("value"), author_name=s.get("authorDisplayName", "")))
                else:
                    posts = {v["id"] for v in client.pages(f"{client.owner}/videos", fields="id", limit=100)}
                    posts.update(p["id"] for p in client.pages(f"{client.owner}/published_posts", fields="id", limit=100))
                    for path in (ROOT / "output").glob("**/publish_results.json"):
                        for r in read_json(path, {}).get("results", []):
                            if r.get("platform") == "facebook" and r.get("url"):
                                posts.add(urlparse(r["url"]).path.rstrip("/").split("/")[-1])
                    rows = []
                    post_skips = []
                    for post in sorted(posts):
                        try:
                            fetched = list(client.pages(f"{post}/comments", fields="id,message,from",
                                                        limit=100, filter="toplevel"))
                        except Exception as exc:
                            # One deleted or invisible node must not abort the whole platform.
                            post_skips.append(dict(post=post, error=str(exc)[:200]))
                            continue
                        for c in fetched:
                            rows.append(dict(id=c["id"], post_id=post, text=c.get("message", ""),
                                             author=c.get("from", {}).get("id"), author_name=c.get("from", {}).get("name", "")))
                    if posts and len(post_skips) == len(posts):
                        raise RuntimeError(f"every Facebook post comment fetch failed: {post_skips[0]['error']}")
                    skipped.extend(post_skips)
                for row in rows:
                    if not row["post_id"] or not row["text"] or not row["author"] or row["author"] == client.owner:
                        continue
                    key = f"reply:{platform}:{row['id']}"
                    if key in ledger:
                        continue
                    if owned_reply(client, row["id"]):
                        ledger[key] = dict(status="already_replied", at=stamp())
                        continue
                    inbox.append(dict(row, key=key, platform=platform))
            except Exception as exc:
                # requests exceptions can contain credential-bearing URLs; print no raw URL.
                errors.append(dict(platform=platform, error=str(exc)[:300] if isinstance(exc, RuntimeError) else type(exc).__name__))
        write_json(LEDGER, ledger)
        write_json(INBOX, dict(collected_at=stamp(), comments=inbox, errors=errors, skipped_posts=skipped))
        print(json.dumps(dict(comments=len(inbox), errors=errors, skipped=len(skipped), inbox=str(INBOX))))
        return 1 if errors else 0


def apply(path):
    drafts = json.loads(Path(path).read_text())
    if not isinstance(drafts, list):
        raise ValueError("Draft file must be an array of {key, reply} objects")
    with Lock("comments"):
        ledger = read_json(LEDGER, {})
        inbox = {r["key"]: r for r in read_json(INBOX, {}).get("comments", [])}
        clients = {}
        sent = 0
        for draft in drafts:
            key, text = draft["key"], draft.get("reply", "").strip()
            if key in ledger:
                continue
            row = inbox[key]  # Targets are taken only from the fetched inbox.
            if row["platform"] not in active_platforms():
                continue
            if not text or len(text) > 1000:
                raise ValueError("Reply must contain 1–1000 characters")
            platform = row["platform"]
            if platform not in clients:
                clients[platform] = Client(platform)
            client = clients[platform]
            if owned_reply(client, row["id"]):
                ledger[key] = dict(status="already_replied", at=stamp())
            else:
                ledger[key] = dict(status="pending", at=stamp(), platform=platform,
                                   post_id=row["post_id"], comment_id=row["id"], reply=text)
                write_json(LEDGER, ledger)
                cid = client.post(row["id"], text)
                ledger[key].update(status="posted", reply_id=cid)
                sent += 1
            write_json(LEDGER, ledger)
        print(f"Posted {sent} replies; duplicates skipped")


def doctor():
    for platform in active_platforms():
        try:
            client = Client(platform)
            if platform == "youtube":
                client.get("commentThreads", part="snippet", allThreadsRelatedToChannelId=client.owner, maxResults=1)
                print("OK youtube comment reads; writes require youtube.force-ssl")
            else:
                data = api._check(requests.get(f"{api.GRAPH}/debug_token", timeout=30,
                    params={"input_token": client.token}, headers={"Authorization": f"Bearer {api.env('FACEBOOK_APP_ID')}|{api.env('FACEBOOK_APP_SECRET')}"}))["data"]
                missing = {"pages_manage_engagement", "pages_read_user_content", "pages_read_engagement"} - set(data.get("scopes", []))
                print("FAIL facebook missing: " + ", ".join(sorted(missing)) if missing else "OK facebook comment scopes")
        except Exception as exc:
            print(f"FAIL {platform}: " + (str(exc)[:300] if isinstance(exc, RuntimeError) else type(exc).__name__))


def main():
    load_env()
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("collect")
    sub.add_parser("doctor")
    sub.add_parser("apply").add_argument("drafts", type=Path)
    args = parser.parse_args()
    if args.cmd == "collect":
        return collect()
    if args.cmd == "doctor":
        doctor()
    else:
        apply(args.drafts)


if __name__ == "__main__":
    raise SystemExit(main())
