#!/usr/bin/env python3
"""Generate organic-reach metadata, pinned comment prompts, and cover frames for an episode."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FFMPEG = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
if not Path(FFMPEG).exists():
    FFMPEG = "ffmpeg"


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial Bold.ttf",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def clean_sentence(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_hook_and_twist(script_text: str, plan: dict) -> tuple[str, str, str]:
    title_raw = str(plan.get("title") or "In This Town").strip()
    short_title = re.sub(r"^In This Town:\s*", "", title_raw, flags=re.IGNORECASE).strip()
    sentences = [clean_sentence(s) for s in re.split(r"(?<=[.!?])\s+", script_text.strip()) if clean_sentence(s)]
    hook_line = sentences[0] if sentences else title_raw
    twist_line = sentences[-2] if len(sentences) >= 2 else (sentences[-1] if sentences else "")
    return short_title, hook_line, twist_line


def choose_cover_timestamp(plan: dict, duration: float) -> float:
    scenes = plan.get("scenes") or []
    best_score = -1.0
    best_time = max(0.5, duration * 0.62)
    for idx, sc in enumerate(scenes):
        start = float(sc.get("start", 0.0))
        dur = float(sc.get("duration", 2.0))
        mid = start + dur * 0.5
        if mid < 2.0 or mid > max(2.5, duration - 2.0):
            continue
        score = 0.0
        for a in sc.get("actors", []):
            face = (a.get("face") or "").lower()
            if face in ("shocked", "panicked", "angry"):
                score += 2.0
            if a.get("phone") or a.get("holding"):
                score += 1.0
        if sc.get("props"):
            score += 1.0
        if 0.35 * duration <= mid <= 0.85 * duration:
            score += 1.5
        if score > best_score:
            best_score = score
            best_time = mid
    return round(min(max(0.5, best_time), max(0.6, duration - 0.5)), 2)


def render_cover_images(video_path: Path, out_dir: Path, timestamp: float, badge_text: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    clean_cover = out_dir / "cover.png"
    text_cover = out_dir / "cover_text.png"
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-ss", f"{timestamp:.2f}", "-i", str(video_path), "-frames:v", "1", str(clean_cover)],
        check=True,
    )
    img = Image.open(clean_cover).convert("RGBA")
    draw = ImageDraw.Draw(img)
    words = badge_text.upper().split()
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        if len(" ".join(cur + [w])) > 18 and cur:
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    lines = lines[:3]

    font = load_font(76)
    line_heights = []
    max_w = 0
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font)
        max_w = max(max_w, bb[2] - bb[0])
        line_heights.append(bb[3] - bb[1])

    pad_x, pad_y, gap = 36, 26, 16
    box_w = min(980, max_w + pad_x * 2)
    box_h = sum(line_heights) + gap * max(0, len(lines) - 1) + pad_y * 2
    x0 = (img.width - box_w) // 2
    y0 = 190
    draw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=24, fill=(15, 23, 42, 225), outline=(250, 204, 21, 255), width=6)

    cy = y0 + pad_y
    for ln, lh in zip(lines, line_heights):
        bb = draw.textbbox((0, 0), ln, font=font)
        lw = bb[2] - bb[0]
        lx = (img.width - lw) // 2
        draw.text((lx + 3, cy + 3), ln, fill=(0, 0, 0, 220), font=font)
        draw.text((lx, cy), ln, fill=(250, 204, 21, 255), font=font)
        cy += lh + gap

    img.convert("RGB").save(text_cover)
    return clean_cover, text_cover


def build_package(
    script_path: Path,
    scene_path: Path,
    video_path: Path,
    out_dir: Path,
    hook_override: str | None = None,
    question_override: str | None = None,
    chapter_part: int | None = None,
    episode_path: Path | None = None,
) -> dict:
    script_text = script_path.read_text(encoding="utf-8").strip()
    plan = json.loads(scene_path.read_text(encoding="utf-8"))
    episode = json.loads(episode_path.read_text(encoding="utf-8")) if episode_path else {}
    platform_copy = episode.get("platforms", {})
    duration = float(plan.get("duration") or 60.0)
    short_title, hook_line, twist_line = extract_hook_and_twist(script_text, plan)

    hook_badge = hook_override or short_title
    yt_title = platform_copy.get("youtube", {}).get("title") or f"{short_title} | In This Town"
    if len(yt_title) > 70:
        yt_title = yt_title[:67].rstrip() + "..."

    cta_question = question_override or "Would you survive 24 hours in this town? Comment below 👇"
    if chapter_part and chapter_part < episode.get("total_parts", 2):
        cta_question = f"Part {chapter_part + 1} drops next — what happens next? 👇"

    cover_ts = choose_cover_timestamp(plan, duration)
    clean_cover, text_cover = render_cover_images(video_path, out_dir, cover_ts, hook_badge)

    yt_desc = (
        f"{hook_line}\n"
        f"Watch till the ending twist 👀\n\n"
        f"{cta_question}\n"
        f"Subscribe for a new In This Town 3D story every day!\n\n"
        f"#shorts #InThisTown #3DAnimation #StoryTime #BlockClip"
    )
    tt_caption = (
        f"{hook_line}\n"
        f"{cta_question}\n"
        f"#storytime #3danimation #inthistown #plottwist #blockclip"
    )
    ig_caption = (
        f"{short_title} 👀 {hook_line}\n\n"
        f"Wait for the ending — share this with a friend who loves wild stories!\n"
        f"{cta_question}\n\n"
        f"#inthistown #3danimation #reels #storytime #animatedstory #plottwist #blockclip"
    )
    fb_caption = (
        f"{hook_line}\n\n"
        f"Watch until the end for the twist! {cta_question}\n\n"
        f"#InThisTown #3DAnimation #StoryTime #Reels"
    )

    # Weekly queue episodes may carry hand-authored per-platform copy. Each
    # package is built from the same episode.json as its script and scene plan,
    # so captions cannot be accidentally mixed between episodes.
    yt_desc = platform_copy.get("youtube", {}).get("description") or yt_desc
    tt_caption = platform_copy.get("tiktok", {}).get("caption") or tt_caption
    ig_caption = platform_copy.get("instagram", {}).get("caption") or ig_caption
    fb_title = platform_copy.get("facebook", {}).get("title") or yt_title
    fb_caption = platform_copy.get("facebook", {}).get("description") or fb_caption

    package = {
        "episode_title": plan.get("title", short_title),
        "short_title": short_title,
        "duration_seconds": round(duration, 2),
        "cover_timestamp": cover_ts,
        "cover_clean": str(clean_cover),
        "cover_with_hook": str(text_cover),
        "hook_banner_text": hook_badge.upper(),
        "pinned_comment": cta_question,
        "organic_growth_checklist": {
            "target_sweet_spot_duration": "42s-65s (highest completion + rewatch loop on Shorts/Reels/TikTok)",
            "first_2s_hook_overlay": "Enabled via top HookBanner + immediate action/SFX",
            "post_publish_action": "Post pinned_comment immediately after upload and reply to first 5 comments within 1 hour",
            "recommended_schedule_asia_manila": ["12:00 PM (PH lunch + US late night)", "7:00 PM - 9:00 PM (PH prime + US morning)", "1:00 AM (US midday + EU evening)"],
        },
        "platforms": {
            "youtube": {
                "title": yt_title,
                "description": yt_desc,
                "tags": ["In This Town", "BlockClip", "3D animation story", "short animated story", "plot twist", "storytime shorts"],
                "cover": str(text_cover),
            },
            "tiktok": {
                "caption": tt_caption[:2200],
                "cover": str(text_cover),
            },
            "instagram": {
                "caption": ig_caption,
                "cover": str(text_cover),
            },
            "facebook": {
                "title": fb_title,
                "description": fb_caption,
                "cover": str(text_cover),
            },
        },
    }

    pkg_path = out_dir / "publish_package.json"
    pkg_path.write_text(json.dumps(package, indent=2) + "\n", encoding="utf-8")

    copy_txt = out_dir / "post_copy.txt"
    copy_txt.write_text(
        f"=== YOUTUBE SHORTS ===\nTITLE: {yt_title}\n\n{yt_desc}\n\n"
        f"=== TIKTOK ===\n{tt_caption}\n\n"
        f"=== INSTAGRAM REELS ===\n{ig_caption}\n\n"
        f"=== FACEBOOK REELS ===\n{fb_caption}\n\n"
        f"=== PINNED COMMENT (ALL PLATFORMS) ===\n{cta_question}\n",
        encoding="utf-8",
    )
    print(f"Generated {pkg_path}, {copy_txt}, and covers at {clean_cover} / {text_cover}")
    return package


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", type=Path, default=ROOT / "script.txt")
    parser.add_argument("--scene", type=Path, default=ROOT / "scene_plan.json")
    parser.add_argument("--video", type=Path, default=ROOT / "output/final_video.mp4")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "output")
    parser.add_argument("--hook", default=None)
    parser.add_argument("--question", default=None)
    parser.add_argument("--part", type=int, default=None)
    parser.add_argument("--episode", type=Path, default=None,
                        help="episode.json containing optional per-platform title/caption overrides")
    args = parser.parse_args()
    build_package(args.script, args.scene, args.video, args.out_dir, args.hook, args.question, args.part, args.episode)


if __name__ == "__main__":
    main()
