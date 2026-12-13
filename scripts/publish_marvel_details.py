#!/usr/bin/env python3
"""Package, reconcile, and publish the approved 14m20s 30 Marvel Details Roblox 3D video
to YouTube (Ashio245) and Facebook Page (BlockClip, 1533206906542764).

Fail-closed: refuses to upload unless hash-bound story_review.json approves the exact video and plan.
Checks remote YouTube and Facebook uploads before creating new ones to prevent duplicates.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

WORK_DIR = ROOT / "output" / "marvel_details_roblox"
VIDEO_PATH = WORK_DIR / "final_video.mp4"
PLAN_PATH = WORK_DIR / "scene_plan.json"
REVIEW_PATH = WORK_DIR / "story_review.json"
RESULTS_PATH = WORK_DIR / "publish_results.json"
PKG_PATH = WORK_DIR / "publish_package.json"
EXPECTED_FB_PAGE = "1533206906542764"


def load_env() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_approval() -> tuple[str, str]:
    if not VIDEO_PATH.exists():
        raise SystemExit(f"Blocked: final video missing: {VIDEO_PATH}")
    if not REVIEW_PATH.exists():
        raise SystemExit(f"Blocked: missing hash-bound approval {REVIEW_PATH}")
    review = json.loads(REVIEW_PATH.read_text(encoding="utf-8"))
    if review.get("status") != "approved" or not review.get("action_frames_reviewed"):
        raise SystemExit(f"Blocked: review not approved ({review.get('status')})")
    vid_sha = sha256_file(VIDEO_PATH)
    plan_sha = sha256_file(PLAN_PATH)
    if review.get("video_sha256") != vid_sha:
        raise SystemExit(f"Blocked: video_sha256 mismatch (review={review.get('video_sha256')} actual={vid_sha})")
    if review.get("plan_sha256") != plan_sha:
        raise SystemExit(f"Blocked: plan_sha256 mismatch (review={review.get('plan_sha256')} actual={plan_sha})")
    return vid_sha, plan_sha


def make_cover(src_frame: Path, out_cover: Path) -> Path:
    img = Image.open(src_frame).convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    draw.rectangle([0, 0, w, 340], fill=(10, 15, 28, 225))
    font_candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    font_path = next((p for p in font_candidates if Path(p).exists()), None)
    f_big = ImageFont.truetype(font_path, 74) if font_path else ImageFont.load_default()
    f_sub = ImageFont.truetype(font_path, 46) if font_path else ImageFont.load_default()
    t1 = "30 MARVEL DETAILS"
    t2 = "BEFORE DOOMSDAY (ROBLOX 3D)"
    b1 = draw.textbbox((0, 0), t1, font=f_big)
    b2 = draw.textbbox((0, 0), t2, font=f_sub)
    draw.text(((w - (b1[2] - b1[0])) / 2, 72), t1, fill=(253, 224, 71, 255), font=f_big)
    draw.text(((w - (b2[2] - b2[0])) / 2, 195), t2, fill=(255, 255, 255, 255), font=f_sub)
    img.save(out_cover, "PNG")
    return out_cover


def build_package(cover_path: Path) -> dict:
    yt_title = "30 Marvel Small Details To Watch Before Doomsday (Full Roblox 3D)"
    yt_desc = (
        "30 hidden Marvel movie details you probably missed before Avengers: Doomsday — "
        "recreated shot-for-shot in full 14-minute Roblox 3D animation!\n\n"
        "From Bast sitting in Omnipotence City, Tony's stockings for JARVIS & Dum-E, "
        "Mark 46's hidden XLVI numerals, and Thanos's Uru blade vs Kamar-Taj shields, "
        "all the way to Odin's two ravens, the Ancestral Plane shift, and why Mjolnir wouldn't leave Jane's side.\n\n"
        "Which of these 30 Marvel details surprised you the most?\n\n"
        "#Marvel #AvengersDoomsday #Roblox #RobloxAnimation #MCU #BlockClip #3DAnimation"
    )
    fb_title = "30 Marvel Small Details Before Doomsday (Full Roblox 3D)"
    fb_desc = (
        "Every single one of these 30 hidden Marvel details recreated in full 14-minute Roblox 3D!\n\n"
        "Watch all 30 details before Avengers: Doomsday — from Bast in Omnipotence City and Mark 46's "
        "hidden numerals to Deadpool's cat shirt, Stan Lee's Watcher cameo, Odin's ravens, and why Mjolnir "
        "refused to fly to Thor.\n\n"
        "Which detail blew your mind? Drop the number in the comments!\n\n"
        "#Marvel #Roblox #BlockClip #AvengersDoomsday #MCU #3DAnimation"
    )
    pkg = {
        "slug": "marvel_details_roblox",
        "title": "30 Marvel Small Details To Watch Before Doomsday (Roblox 3D)",
        "duration": 860.65,
        "pinned_comment": "Which of these 30 Marvel details caught you off guard the most — Mark 46's XLVI numerals, Kamar-Taj's shields, or why Mjolnir refused to leave Jane?",
        "platforms": {
            "youtube": {
                "title": yt_title,
                "description": yt_desc,
                "tags": [
                    "marvel", "avengers doomsday", "marvel details", "mcu details",
                    "roblox", "roblox animation", "blockclip", "3d animation", "blender",
                ],
                "cover": str(cover_path),
            },
            "facebook": {
                "title": fb_title,
                "description": fb_desc,
                "cover": str(cover_path),
            },
        },
    }
    PKG_PATH.write_text(json.dumps(pkg, indent=2), encoding="utf-8")
    return pkg


def reconcile_remote(yt_title: str, fb_title: str) -> dict:
    """Check existing YouTube and Facebook uploads so we never create a duplicate."""
    import api_publish as ap

    found = {"youtube": None, "facebook": None}
    # Check YouTube recent uploads
    yt_tok = ap.yt_access_token()
    ch = ap._check(requests.get(
        "https://www.googleapis.com/youtube/v3/channels",
        timeout=30,
        params={"part": "contentDetails,snippet", "mine": "true"},
        headers={"Authorization": f"Bearer {yt_tok}"},
    ))
    uploads_pl = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items = ap._check(requests.get(
        "https://www.googleapis.com/youtube/v3/playlistItems",
        timeout=30,
        params={"part": "snippet", "playlistId": uploads_pl, "maxResults": 15},
        headers={"Authorization": f"Bearer {yt_tok}"},
    )).get("items", [])
    for it in items:
        t = (it.get("snippet") or {}).get("title", "")
        if "30 marvel" in t.lower() and "doomsday" in t.lower():
            vid = it["snippet"]["resourceId"]["videoId"]
            found["youtube"] = {"id": vid, "title": t, "url": f"https://www.youtube.com/watch?v={vid}"}
            break

    # Check Facebook Page recent videos
    page, fb_tok = ap.fb_creds()
    if page != EXPECTED_FB_PAGE:
        raise SystemExit(f"Blocked: FACEBOOK_PAGE_ID={page} != expected {EXPECTED_FB_PAGE}")
    ver = os.getenv("META_GRAPH_VERSION", "v23.0")
    fb_vids = ap._check(requests.get(
        f"https://graph.facebook.com/{ver}/{page}/videos",
        timeout=30,
        params={"fields": "id,title,description,permalink_url,status", "limit": 15, "access_token": fb_tok},
    )).get("data", [])
    for v in fb_vids:
        blob = f"{v.get('title', '')} {v.get('description', '')}".lower()
        if "30 marvel" in blob and "doomsday" in blob:
            purl = v.get("permalink_url") or f"https://www.facebook.com/{page}/videos/{v['id']}"
            if not purl.startswith("http"):
                purl = f"https://www.facebook.com{purl}"
            found["facebook"] = {"id": v["id"], "url": purl, "status": v.get("status")}
            break
    return found


def persist(state: dict) -> None:
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    RESULTS_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def publish_facebook_long_video(video: Path, pkg: dict, state: dict) -> dict:
    import api_publish as ap

    page, tok = ap.fb_creds()
    if page != EXPECTED_FB_PAGE:
        raise SystemExit(f"Blocked: FACEBOOK_PAGE_ID={page} != expected {EXPECTED_FB_PAGE}")
    ver = os.getenv("META_GRAPH_VERSION", "v23.0")
    graph_video = f"https://graph-video.facebook.com/{ver}"
    graph_api = f"https://graph.facebook.com/{ver}"

    p = pkg["platforms"]["facebook"]
    size = video.stat().st_size

    print(f"[Facebook] Starting resumable Page video upload ({size / (1024*1024):.1f} MB)...", flush=True)
    start = ap._check(requests.post(
        f"{graph_video}/{page}/videos",
        timeout=60,
        data={"upload_phase": "start", "file_size": str(size), "access_token": tok},
    ))
    session_id = start["upload_session_id"]
    vid = start["video_id"]
    start_offset = int(start["start_offset"])
    end_offset = int(start["end_offset"])

    # Persist video_id immediately before transferring chunks
    state["facebook"] = {
        "platform": "facebook",
        "status": "uploading",
        "verified": False,
        "video_id": vid,
        "destination_page_id": page,
    }
    persist(state)

    chunk_idx = 0
    with video.open("rb") as fh:
        while start_offset < size:
            chunk_idx += 1
            fh.seek(start_offset)
            data_bytes = fh.read(max(1, end_offset - start_offset))
            if chunk_idx == 1 or chunk_idx % 25 == 0 or end_offset >= size:
                print(
                    f"[Facebook] Chunk {chunk_idx}: {start_offset/(1024*1024):.1f}-{end_offset/(1024*1024):.1f} / {size/(1024*1024):.1f} MB",
                    flush=True,
                )
            tr = ap._check(requests.post(
                f"{graph_video}/{page}/videos",
                timeout=300,
                data={
                    "upload_phase": "transfer",
                    "upload_session_id": session_id,
                    "start_offset": str(start_offset),
                    "access_token": tok,
                },
                files={"video_file_chunk": ("chunk.mp4", data_bytes, "application/octet-stream")},
            ))
            new_start, new_end = int(tr["start_offset"]), int(tr["end_offset"])
            if new_start == new_end:
                break
            start_offset, end_offset = new_start, new_end

    print("[Facebook] Finishing upload and publishing to BlockClip Page...", flush=True)
    ap._check(requests.post(
        f"{graph_video}/{page}/videos",
        timeout=120,
        data={
            "upload_phase": "finish",
            "upload_session_id": session_id,
            "title": p["title"][:255],
            "description": p["description"][:4000],
            "published": "true",
            "access_token": tok,
        },
    ))

    ready, phase, permalink = False, "processing", f"https://www.facebook.com/{page}/videos/{vid}"
    for attempt in range(45):
        st = ap._check(requests.get(
            f"{graph_api}/{vid}",
            timeout=30,
            params={"fields": "status,permalink_url", "access_token": tok},
        ))
        if st.get("permalink_url"):
            p_url = st["permalink_url"]
            permalink = p_url if p_url.startswith("http") else f"https://www.facebook.com{p_url}"
        s = st.get("status", {})
        vstat = s.get("video_status")
        pub_stat = (s.get("publishing_phase") or {}).get("status")
        phase = f"{vstat}/{pub_stat}"
        print(f"[Facebook] Poll {attempt+1}: {phase}", flush=True)
        if vstat == "ready" and pub_stat in (None, "complete"):
            ready = True
            break
        if vstat == "error":
            raise RuntimeError(f"Facebook rejected video: {json.dumps(s)[:300]}")
        time.sleep(15)

    notes = []
    if ready and pkg.get("pinned_comment"):
        from api_comments import starter
        try:
            notes.append(starter("facebook", vid, pkg["pinned_comment"], "marvel_details_roblox"))
        except Exception as exc:
            notes.append(f"starter skipped ({type(exc).__name__})")

    return {
        "platform": "facebook",
        "status": "submitted",
        "verified": ready,
        "video_id": vid,
        "destination_page_id": page,
        "url": permalink,
        "detail": "; ".join([f"video {vid} {phase}"] + notes),
    }


def main() -> None:
    load_env()
    import api_publish as ap

    vid_sha, plan_sha = verify_approval()
    src_frame = WORK_DIR / "inspection" / "frame-3.png"
    if not src_frame.exists():
        src_frame = WORK_DIR / "inspection" / "frame-1.png"
    cover_path = make_cover(src_frame, WORK_DIR / "cover.png")
    pkg = build_package(cover_path)
    print(f"Verified approval hashes & prepared cover -> {cover_path}", flush=True)

    state = json.loads(RESULTS_PATH.read_text(encoding="utf-8")) if RESULTS_PATH.exists() else {}
    state.update({
        "video": "output/marvel_details_roblox/final_video.mp4",
        "video_sha256": vid_sha,
        "plan_sha256": plan_sha,
        "status": "publishing",
    })
    persist(state)

    remote = reconcile_remote(pkg["platforms"]["youtube"]["title"], pkg["platforms"]["facebook"]["title"])
    state["remote_check"] = remote
    persist(state)

    # 1. YouTube (Ashio245)
    if state.get("youtube", {}).get("verified"):
        print(f"[YouTube] Already verified: {state['youtube']['url']}", flush=True)
    elif remote.get("youtube"):
        print(f"[YouTube] Found existing remote upload (preventing duplicate): {remote['youtube']}", flush=True)
        state["youtube"] = {
            "platform": "youtube",
            "status": "reconciled_existing",
            "verified": True,
            "video_id": remote["youtube"]["id"],
            "url": remote["youtube"]["url"],
            "detail": f"existing upload matched: {remote['youtube']['title']}",
        }
        persist(state)
    else:
        print(f"[YouTube] Uploading {VIDEO_PATH.stat().st_size / (1024*1024):.1f} MB to Ashio245...", flush=True)
        yt_res = ap.publish_youtube(VIDEO_PATH, pkg)
        if "/shorts/" in yt_res.get("url", ""):
            vid_id = yt_res["url"].rstrip("/").split("/")[-1]
            yt_res["video_id"] = vid_id
            yt_res["watch_url"] = f"https://www.youtube.com/watch?v={vid_id}"
            yt_res["url"] = yt_res["watch_url"]
        state["youtube"] = yt_res
        persist(state)
        print(f"[YouTube] Result: {json.dumps(yt_res)}", flush=True)

    # 2. Facebook Page (BlockClip)
    if state.get("facebook", {}).get("verified"):
        print(f"[Facebook] Already verified: {state['facebook']['url']}", flush=True)
    elif remote.get("facebook"):
        print(f"[Facebook] Found existing remote upload (preventing duplicate): {remote['facebook']}", flush=True)
        state["facebook"] = {
            "platform": "facebook",
            "status": "reconciled_existing",
            "verified": True,
            "video_id": remote["facebook"]["id"],
            "destination_page_id": EXPECTED_FB_PAGE,
            "url": remote["facebook"]["url"],
            "detail": f"existing upload matched: {remote['facebook'].get('status')}",
        }
        persist(state)
    else:
        fb_res = publish_facebook_long_video(VIDEO_PATH, pkg, state)
        state["facebook"] = fb_res
        persist(state)
        print(f"[Facebook] Result: {json.dumps(fb_res)}", flush=True)

    both_ok = bool(state.get("youtube", {}).get("verified")) and bool(state.get("facebook", {}).get("verified"))
    state["status"] = "published_verified" if both_ok else "partial_or_unverified"
    persist(state)
    print("PUBLISH_COMPLETE:", json.dumps(state, indent=2), flush=True)


if __name__ == "__main__":
    main()
