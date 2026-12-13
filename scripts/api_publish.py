#!/usr/bin/env python3
"""Official-API publishers for YouTube Shorts and Facebook Page Reels (no browser, no AI).

Credentials live only in `.env` (gitignored). See `.env.example` and WORKFLOW.md for setup.
Each publisher returns {platform, status, detail, url, verified}. `verified` is True only when the
platform's API confirmed the post is public/ready, so "submitted" and "live" are never confused.
"""

from __future__ import annotations

import http.server
import json
import os
import re
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
GRAPH = f"https://graph.facebook.com/{os.getenv('META_GRAPH_VERSION', 'v23.0')}"
YT_SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl"


def env(name: str) -> str | None:
    v = os.getenv(name)
    return v.strip() if v and v.strip() else None


def save_env(key: str, value: str) -> None:
    """Upsert KEY=value in .env (local file only, never printed)."""
    lines = ENV_FILE.read_text().splitlines() if ENV_FILE.exists() else []
    for i, line in enumerate(lines):
        if re.match(rf"^\s*{re.escape(key)}\s*=", line):
            lines[i] = f"{key}={value}"
            break
    else:
        lines.append(f"{key}={value}")
    ENV_FILE.write_text("\n".join(lines) + "\n")
    ENV_FILE.chmod(0o600)
    os.environ[key] = value


def _check(r: requests.Response) -> dict:
    try:
        data = r.json()
    except ValueError:
        data = {}
    if not r.ok or (isinstance(data, dict) and data.get("error")):
        err = data.get("error", data) if isinstance(data, dict) else data
        raise RuntimeError(f"HTTP {r.status_code}: {str(err)[:300]}")
    return data


# --------------------------------------------------------------------------- YouTube
def yt_access_token() -> str:
    cid, sec, rt = env("YOUTUBE_CLIENT_ID"), env("YOUTUBE_CLIENT_SECRET"), env("YOUTUBE_REFRESH_TOKEN")
    if not (cid and sec and rt):
        raise RuntimeError("YouTube not configured: run `pipeline.py auth youtube` (needs YOUTUBE_CLIENT_ID/SECRET)")
    data = _check(requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": cid, "client_secret": sec, "refresh_token": rt, "grant_type": "refresh_token"}))
    return data["access_token"]


def auth_youtube() -> None:
    """One-time browser consent (you click Allow). Stores a long-lived refresh token in .env."""
    cid, sec = env("YOUTUBE_CLIENT_ID"), env("YOUTUBE_CLIENT_SECRET")
    if not (cid and sec):
        raise SystemExit("Put YOUTUBE_CLIENT_ID and YOUTUBE_CLIENT_SECRET in .env first (Desktop-app OAuth client).")
    port, box = 8765, {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            box["code"] = (q.get("code") or [None])[0]
            box["err"] = (q.get("error") or [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h3>BlockClip: you can close this tab.</h3>")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", port), H)
    redirect = f"http://127.0.0.1:{port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": YT_SCOPES,
        "access_type": "offline", "prompt": "consent"})
    print("Opening Google consent page. Sign in as the channel owner and click Allow:\n", url)
    webbrowser.open(url)
    t = threading.Thread(target=srv.handle_request)
    t.start()
    t.join(300)
    if not box.get("code"):
        raise SystemExit(f"No authorization code received ({box.get('err') or 'timeout'}).")
    tok = _check(requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": cid, "client_secret": sec, "code": box["code"], "redirect_uri": redirect,
        "grant_type": "authorization_code"}))
    if not tok.get("refresh_token"):
        raise SystemExit("Google returned no refresh token; remove the app from myaccount.google.com/permissions and retry.")
    save_env("YOUTUBE_REFRESH_TOKEN", tok["refresh_token"])
    print("Saved YOUTUBE_REFRESH_TOKEN to .env")


def publish_youtube(video: Path, pkg: dict) -> dict:
    token = yt_access_token()
    p = pkg["platforms"]["youtube"]
    meta = {
        "snippet": {"title": p["title"][:100], "description": p["description"][:4900],
                    "categoryId": env("YOUTUBE_CATEGORY_ID") or "24", "tags": p.get("tags", [])[:15]},
        "status": {"privacyStatus": env("YOUTUBE_PRIVACY") or "public", "selfDeclaredMadeForKids": False},
    }
    size = video.stat().st_size
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"},
        data=json.dumps(meta), timeout=60)
    if not init.ok:
        raise RuntimeError(f"YouTube init HTTP {init.status_code}: {init.text[:300]}")
    with video.open("rb") as fh:
        up = requests.put(init.headers["Location"], data=fh, timeout=1800,
                          headers={"Content-Length": str(size), "Content-Type": "video/mp4"})
    vid = _check(up)["id"]
    url = f"https://youtube.com/shorts/{vid}"
    notes: list[str] = []

    cover = Path(p.get("cover", ""))
    if cover.exists():  # needs a phone-verified channel; harmless if refused
        r = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                          headers={"Authorization": f"Bearer {token}", "Content-Type": "image/png"},
                          data=cover.read_bytes(), timeout=120)
        notes.append("thumbnail set" if r.ok else f"thumbnail skipped (HTTP {r.status_code})")
    if pkg.get("pinned_comment"):  # API cannot pin; posts the creator comment only
        from api_comments import starter
        try:
            notes.append(starter("youtube", vid, pkg["pinned_comment"][:9000], video.parent.name))
        except Exception as exc:
            notes.append(f"starter needs attention ({type(exc).__name__}); see comment ledger")

    st = _check(requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=30,
                             params={"part": "status", "id": vid}, headers={"Authorization": f"Bearer {token}"}))
    items = st.get("items") or []
    privacy = items[0]["status"]["privacyStatus"] if items else "unknown"
    verified = privacy == "public"
    detail = f"video {vid} is {privacy}"
    if privacy == "private" and (env("YOUTUBE_PRIVACY") or "public") == "public":
        detail += " (API project is unaudited: request the YouTube API compliance audit to allow public uploads)"
    return {"platform": "youtube", "status": "submitted", "verified": verified, "url": url,
            "detail": "; ".join([detail] + notes)}


# --------------------------------------------------------------------------- Facebook Reels
def fb_creds() -> tuple[str, str]:
    page, tok = env("FACEBOOK_PAGE_ID"), env("FACEBOOK_PAGE_ACCESS_TOKEN")
    if not (page and tok):
        raise RuntimeError("Facebook not configured: run `pipeline.py auth facebook` (see WORKFLOW.md)")
    return page, tok


def auth_facebook() -> None:
    """Exchange a short-lived user token for a never-expiring Page token and save it to .env.

    Put FACEBOOK_APP_ID, FACEBOOK_APP_SECRET, FACEBOOK_USER_TOKEN (Graph API Explorer token with
    pages_show_list, pages_read_engagement, pages_manage_posts, pages_manage_engagement) in .env.
    """
    app, sec, ut = env("FACEBOOK_APP_ID"), env("FACEBOOK_APP_SECRET"), env("FACEBOOK_USER_TOKEN")
    page = env("FACEBOOK_PAGE_ID")
    if not (app and sec and ut and page):
        raise SystemExit("Need FACEBOOK_APP_ID, FACEBOOK_APP_SECRET, FACEBOOK_USER_TOKEN, FACEBOOK_PAGE_ID in .env")
    ll = _check(requests.get(f"{GRAPH}/oauth/access_token", timeout=30, params={
        "grant_type": "fb_exchange_token", "client_id": app, "client_secret": sec, "fb_exchange_token": ut}))
    accts = _check(requests.get(f"{GRAPH}/me/accounts", timeout=30,
                                params={"access_token": ll["access_token"], "limit": 100}))
    match = next((a for a in accts.get("data", []) if a["id"] == page), None)
    if not match:
        raise SystemExit(f"Page {page} not among your pages: {[a['name'] for a in accts.get('data', [])]}")
    save_env("FACEBOOK_PAGE_ACCESS_TOKEN", match["access_token"])
    print(f"Saved FACEBOOK_PAGE_ACCESS_TOKEN for page '{match['name']}' (Page tokens from long-lived user tokens don't expire).")


def publish_facebook(video: Path, pkg: dict) -> dict:
    page, tok = fb_creds()
    desc = pkg["platforms"]["facebook"]["description"]
    size = video.stat().st_size
    start = _check(requests.post(f"{GRAPH}/{page}/video_reels", timeout=60,
                                 data={"upload_phase": "start", "access_token": tok}))
    vid, upload_url = start["video_id"], start["upload_url"]
    with video.open("rb") as fh:
        up = requests.post(upload_url, data=fh, timeout=1800, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)})
    _check(up)
    _check(requests.post(f"{GRAPH}/{page}/video_reels", timeout=60, params={
        "access_token": tok, "video_id": vid, "upload_phase": "finish", "video_state": "PUBLISHED",
        "description": desc[:2000]}))
    ready, phase = False, "?"
    for _ in range(40):  # up to ~10 min of processing
        st = _check(requests.get(f"{GRAPH}/{vid}", timeout=30, params={"fields": "status", "access_token": tok}))
        s = st.get("status", {})
        phase = f"{s.get('video_status')}/{s.get('publishing_phase', {}).get('status')}"
        if s.get("video_status") == "ready" and s.get("publishing_phase", {}).get("status") == "complete":
            ready = True
            break
        if s.get("video_status") == "error":
            raise RuntimeError(f"Facebook rejected the reel: {json.dumps(s)[:300]}")
        time.sleep(15)
    notes = []
    if ready and pkg.get("pinned_comment"):
        from api_comments import starter
        try:
            notes.append(starter("facebook", vid, pkg["pinned_comment"], video.parent.name))
        except Exception as exc:
            notes.append(f"starter needs attention ({type(exc).__name__}); see comment ledger")
    return {"platform": "facebook", "status": "submitted", "verified": ready,
            "url": f"https://www.facebook.com/reel/{vid}",
            "detail": "; ".join([f"reel {vid} {phase}"] + notes)}


PUBLISHERS = {"youtube": publish_youtube, "facebook": publish_facebook}


def doctor() -> list[tuple[str, bool, str]]:
    """Credential check that posts nothing."""
    out = []
    try:
        tok = yt_access_token()
        ch = _check(requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=30,
                                 params={"part": "snippet", "mine": "true"}, headers={"Authorization": f"Bearer {tok}"}))
        name = ch["items"][0]["snippet"]["title"] if ch.get("items") else "no channel on this login"
        out.append(("youtube", bool(ch.get("items")), f"channel: {name}"))
    except Exception as exc:
        out.append(("youtube", False, str(exc)))
    try:
        page, tok = fb_creds()
        info = _check(requests.get(f"{GRAPH}/{page}", timeout=30, params={"fields": "name", "access_token": tok}))
        out.append(("facebook", True, f"page: {info.get('name')}"))
    except Exception as exc:
        out.append(("facebook", False, str(exc)))
    return out
