#!/usr/bin/env python3
"""Package and publish the full 12m47s Persian Lessons Roblox 3D video to YouTube and BlockClip Facebook Page."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

WORK_DIR = ROOT / "output" / "persian_lessons_roblox"
VIDEO_PATH = WORK_DIR / "final_video.mp4"
RESULTS_PATH = WORK_DIR / "publish_results.json"


def load_env() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def make_cover(src_frame: Path, out_cover: Path) -> Path:
    """Create a bold high-contrast vertical cover PNG for YouTube/Facebook."""
    img = Image.open(src_frame).convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    # Subtle dark top gradient bar for crisp title legibility
    draw.rectangle([0, 0, w, 310], fill=(10, 15, 28, 200))
    font_candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    font_path = next((p for p in font_candidates if Path(p).exists()), None)
    f_big = ImageFont.truetype(font_path, 76) if font_path else ImageFont.load_default()
    f_sub = ImageFont.truetype(font_path, 46) if font_path else ImageFont.load_default()

    t1 = "2,840 FAKE WORDS"
    t2 = "PERSIAN LESSONS (ROBLOX 3D)"
    b1 = draw.textbbox((0, 0), t1, font=f_big)
    b2 = draw.textbbox((0, 0), t2, font=f_sub)
    draw.text(((w - (b1[2] - b1[0])) / 2, 70), t1, fill=(253, 224, 71, 255), font=f_big)
    draw.text(((w - (b2[2] - b2[0])) / 2, 185), t2, fill=(255, 255, 255, 255), font=f_sub)
    img.save(out_cover, "PNG")
    return out_cover


def build_package(cover_path: Path) -> dict:
    yt_title = "He Invented a Fake Language to Survive 2 Years (Persian Lessons in Roblox 3D)"
    yt_desc = (
        "To stay alive, a captive pretends to be Persian and invents 2,840 fake words from scratch — "
        "secretly hiding the real names of fellow prisoners inside every syllable so they are never forgotten.\n\n"
        "Full 12-minute animated Roblox 3D adaptation of the unforgettable true-inspired story behind Persian Lessons.\n\n"
        "Which moment hit you the hardest — the airport arrest or the 2,840 names at dawn?\n\n"
        "#Roblox #RobloxAnimation #PersianLessons #MovieRecap #BlockClip #StoryTime #3DAnimation"
    )
    fb_title = "He Invented 2,840 Fake Words to Survive (Roblox 3D Full Story)"
    fb_desc = (
        "He pretended to be Persian and invented an entire fake language from scratch to survive 2 years — "
        "using the real names of fellow prisoners to remember every single word.\n\n"
        "Watch the full 12-minute Roblox 3D animated retelling all the way to the airport twist and the ending at dawn.\n\n"
        "Which scene gave you chills? Drop it in the comments!\n\n"
        "#Roblox #BlockClip #MovieRecap #PersianLessons #3DAnimation #Drama #Story"
    )
    pkg = {
        "slug": "persian_lessons_roblox",
        "title": "Persian Lessons — Roblox 3D Adaptation",
        "duration": 767.2,
        "pinned_comment": "Which twist hit harder — Koch getting caught at the airport speaking 2,800 fake words, or Gilles reciting all 2,840 names at dawn?",
        "platforms": {
            "youtube": {
                "title": yt_title,
                "description": yt_desc,
                "tags": [
                    "roblox", "roblox animation", "persian lessons", "movie recap",
                    "blockclip", "3d animation", "storytime", "blender", "roblox movie",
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
    (WORK_DIR / "publish_package.json").write_text(json.dumps(pkg, indent=2), encoding="utf-8")
    return pkg


def publish_facebook_long_video(video: Path, pkg: dict) -> dict:
    """Upload full-length vertical video to BlockClip Facebook Page via resumable Graph Video API."""
    import api_publish as ap

    page, tok = ap.fb_creds()
    ver = os.getenv("META_GRAPH_VERSION", "v23.0")
    graph_video = f"https://graph-video.facebook.com/{ver}"
    graph_api = f"https://graph.facebook.com/{ver}"

    p = pkg["platforms"]["facebook"]
    size = video.stat().st_size

    print(f"[Facebook] Starting resumable Page video upload ({size / (1024*1024):.1f} MB)...", flush=True)
    start = ap._check(requests.post(
        f"{graph_video}/{page}/videos",
        timeout=60,
        data={
            "upload_phase": "start",
            "file_size": str(size),
            "access_token": tok,
        },
    ))
    session_id = start["upload_session_id"]
    vid = start["video_id"]
    start_offset = int(start["start_offset"])
    end_offset = int(start["end_offset"])

    chunk_idx = 0
    with video.open("rb") as fh:
        while start_offset < size:
            chunk_idx += 1
            fh.seek(start_offset)
            chunk_len = max(1, end_offset - start_offset)
            data_bytes = fh.read(chunk_len)
            print(
                f"[Facebook] Uploading chunk {chunk_idx}: {start_offset/(1024*1024):.1f}-{end_offset/(1024*1024):.1f} MB / {size/(1024*1024):.1f} MB",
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
            new_start = int(tr["start_offset"])
            new_end = int(tr["end_offset"])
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
    for attempt in range(40):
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
            notes.append(starter("facebook", vid, pkg["pinned_comment"], "persian_lessons_roblox"))
        except Exception as exc:
            notes.append(f"starter skipped ({type(exc).__name__})")

    return {
        "platform": "facebook",
        "status": "submitted",
        "verified": ready,
        "video_id": vid,
        "url": permalink,
        "detail": "; ".join([f"video {vid} {phase}"] + notes),
    }


def main() -> None:
    load_env()
    import api_publish as ap

    if not VIDEO_PATH.exists():
        raise SystemExit(f"Video not found: {VIDEO_PATH}")

    existing = json.loads(RESULTS_PATH.read_text(encoding="utf-8")) if RESULTS_PATH.exists() else {}

    src_frame = ROOT / "output" / "inspection" / "frame-1.png"
    cover_path = make_cover(src_frame, WORK_DIR / "cover.png")
    pkg = build_package(cover_path)
    print(f"Prepared cover -> {cover_path}", flush=True)

    # 1. YouTube
    if existing.get("youtube", {}).get("verified"):
        print(f"[YouTube] Already published & verified: {existing['youtube']['url']}", flush=True)
    else:
        print(f"[YouTube] Uploading {VIDEO_PATH.stat().st_size / (1024*1024):.1f} MB to Ashio245...", flush=True)
        yt_res = ap.publish_youtube(VIDEO_PATH, pkg)
        # Long vertical video (>3 min) uses watch?v= URL
        if "/shorts/" in yt_res.get("url", ""):
            vid_id = yt_res["url"].rstrip("/").split("/")[-1]
            yt_res["watch_url"] = f"https://www.youtube.com/watch?v={vid_id}"
            yt_res["url"] = yt_res["watch_url"]
        existing["youtube"] = yt_res
        RESULTS_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        print(f"[YouTube] Result: {json.dumps(yt_res)}", flush=True)

    # 2. Facebook Page (BlockClip)
    if existing.get("facebook", {}).get("verified"):
        print(f"[Facebook] Already published & verified: {existing['facebook']['url']}", flush=True)
    else:
        fb_res = publish_facebook_long_video(VIDEO_PATH, pkg)
        existing["facebook"] = fb_res
        RESULTS_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        print(f"[Facebook] Result: {json.dumps(fb_res)}", flush=True)

    print("PUBLISH_COMPLETE:", json.dumps(existing, indent=2), flush=True)


if __name__ == "__main__":
    main()
