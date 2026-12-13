#!/usr/bin/env python3
"""Build assets, audio-synced 30fps facial performance track, and storyboard metadata
for the Roblox 3D replication of 'POV: na leak yung gc niyo...' (25.194s)."""

from __future__ import annotations

import json
import math
import random
import struct
import wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
IN_DIR = ROOT / "input" / "fb_reel_4"
OUT_DIR = ROOT / "output" / "gc_leak_roblox"
ASSETS_DIR = OUT_DIR / "assets"
WAV_PATH = IN_DIR / "audio_16k.wav"

TOTAL_DURATION = 25.194
FPS = 30
# Exact pixel box of the inner video scaled to 1080x1920
INNER_X = 301
INNER_Y = 868
INNER_W = 764
INNER_H = 624


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def make_floral_sando_tex(path: Path) -> None:
    """Light grey-white cotton floral sando tank-top print matching the source video."""
    w, h = 512, 512
    img = Image.new("RGBA", (w, h), "#d7dde0")
    d = ImageDraw.Draw(img)
    rng = random.Random(42)
    # Subtle woven cotton micro-variation
    for _ in range(90):
        cx = rng.randint(12, w - 12)
        cy = rng.randint(12, h - 12)
        r = rng.randint(10, 22)
        col = rng.choice(["#94a4ad", "#8596a1", "#a9b7bf", "#73838e"])
        # Small stylized leaf / petal cluster
        for ang in [0.0, 1.25, 2.5, 3.75, 5.0]:
            px = cx + math.cos(ang) * r * 0.55
            py = cy + math.sin(ang) * r * 0.55
            d.ellipse([px - r * 0.42, py - r * 0.30, px + r * 0.42, py + r * 0.30], fill=col)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill="#c7d0d6")
    img.save(path)


def make_concrete_wall_tex(path: Path) -> None:
    """Authentic dim Filipino grey-blue concrete plaster bedroom wall texture."""
    w, h = 512, 512
    img = Image.new("RGBA", (w, h), "#738086")
    d = ImageDraw.Draw(img)
    rng = random.Random(17)
    for _ in range(140):
        x = rng.randint(0, w)
        y = rng.randint(0, h)
        rx = rng.randint(18, 70)
        ry = rng.randint(14, 55)
        shade = rng.choice([(104, 117, 123, 55), (126, 138, 144, 50), (92, 103, 109, 48)])
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=shade)
    img.save(path)


def draw_shocked_emoji(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    """Crisp glossy yellow shocked emoji (😮) matching bottom-left of source inner video."""
    # Outer golden-yellow face gradient rings
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(242, 174, 24, 255))
    d.ellipse([cx - int(r * 0.94), cy - int(r * 0.94), cx + int(r * 0.94), cy + int(r * 0.90)], fill=(255, 206, 46, 255))
    # Top highlight sheen
    d.ellipse([cx - int(r * 0.65), cy - int(r * 0.82), cx + int(r * 0.65), cy - int(r * 0.12)], fill=(255, 224, 96, 150))
    # Dark oval eyes
    erx, ery = int(r * 0.14), int(r * 0.17)
    for sx in (-1, 1):
        ex = cx + int(sx * r * 0.34)
        ey = cy - int(r * 0.16)
        d.ellipse([ex - erx, ey - ery, ex + erx, ey + ery], fill=(56, 36, 18, 255))
    # Open shocked O-mouth
    mrx, mry = int(r * 0.21), int(r * 0.27)
    my = cy + int(r * 0.36)
    d.ellipse([cx - mrx, my - mry, cx + mrx, my + mry], fill=(66, 34, 14, 255))


def make_meme_overlay(path: Path) -> None:
    """2x supersampled 1080x1920 RGBA overlay replicating the exact source meme layout:
    white canvas, top caption, 'ME:', side-profile head outline, transparent cutout at
    (INNER_X, INNER_Y, INNER_W, INNER_H), plus inner POV caption & shocked emoji."""
    S = 2  # 2x supersampling for razor-sharp anti-aliased strokes & typography
    W, H = 1080 * S, 1920 * S
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)

    # 1. Top meme prompt text
    f_top = load_font(52 * S, bold=True)
    d.text((44 * S, 492 * S), "Why you so quiet? What’s on your", fill=(20, 20, 20, 255), font=f_top)
    d.text((44 * S, 558 * S), "mind?", fill=(20, 20, 20, 255), font=f_top)

    # 2. 'ME:' label
    f_me = load_font(56 * S, bold=True)
    d.text((64 * S, 782 * S), "ME:", fill=(20, 20, 20, 255), font=f_me)

    # 3. Classic side-profile head outline (facing left, wrapping cleanly around the inner video!)
    lw = 7 * S
    col = (118, 118, 118, 255)
    col_soft = (158, 158, 158, 255)

    # Cranium dome arc from forehead (228, 920) over top (570, 675) to back of head (925, 920)
    pts_dome = []
    for i in range(61):
        t = i / 60.0
        # Smooth arch matching source silhouette
        ang = math.pi * (1.03 - 1.06 * t)
        px = (576 + 348 * math.cos(ang)) * S
        py = (935 - 258 * math.sin(ang)) * S
        pts_dome.append((px, py))
    d.line(pts_dome, fill=col, width=lw, joint="curve")

    # Left face profile: forehead -> brow dip -> prominent nose -> upper lip -> lower lip -> chin -> jawline
    profile = [
        (228, 920), (226, 975), (244, 1020), (242, 1055),
        (210, 1110), (156, 1188), (144, 1216), (168, 1234), (218, 1244),
        (224, 1272), (190, 1288), (222, 1308), (198, 1326), (226, 1344),
        (226, 1396), (248, 1442), (305, 1468),
    ]
    d.line([(x * S, y * S) for x, y in profile], fill=col, width=lw, joint="curve")
    # Subtle nostril & lip crease lines
    d.line([(212 * S, 1222 * S), (242 * S, 1228 * S), (254 * S, 1214 * S)], fill=col_soft, width=4 * S)
    d.line([(204 * S, 1306 * S), (266 * S, 1312 * S), (292 * S, 1304 * S)], fill=col_soft, width=4 * S)
    d.line([(216 * S, 1328 * S), (272 * S, 1332 * S)], fill=col_soft, width=3 * S)
    # Subtle side-profile eyebrow & eye crease peeking to the left of the video box
    d.line([(256 * S, 1030 * S), (298 * S, 1044 * S)], fill=col_soft, width=5 * S)
    d.line([(260 * S, 1072 * S), (296 * S, 1078 * S)], fill=col_soft, width=4 * S)
    d.line([(262 * S, 1105 * S), (294 * S, 1118 * S)], fill=col_soft, width=3 * S)

    # 4. Transparent cutout for the 3D Blender Roblox video!
    x0, y0 = INNER_X * S, INNER_Y * S
    x1, y1 = (INNER_X + INNER_W) * S, (INNER_Y + INNER_H) * S
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(0, 0, 0, 0))

    # 5. Inner POV text overlay (exact Tagalog text from source, white with crisp black stroke, positioned below mouth!)
    f_pov = load_font(31 * S, bold=True)
    pov_lines = [
        "POV: na leak yung gc niyo tapos",
        "ikaw yung mas maraming nalait",
        "kaya nilabas mo rin mga baho",
        "nila:",
    ]
    cx_inner = (INNER_X + INNER_W // 2) * S
    y_start = (INNER_Y + 382) * S
    line_step = 48 * S
    for idx, line in enumerate(pov_lines):
        bb = d.textbbox((0, 0), line, font=f_pov)
        tw = bb[2] - bb[0]
        tx = cx_inner - tw / 2
        ty = y_start + idx * line_step
        d.text(
            (tx, ty), line,
            fill=(255, 255, 255, 255),
            font=f_pov,
            stroke_width=5 * S,
            stroke_fill=(10, 10, 10, 255),
        )

    # 6. Yellow shocked emoji 😮 at bottom-left of inner video box
    draw_shocked_emoji(d, (INNER_X + 78) * S, (INNER_Y + INNER_H - 68) * S, 58 * S)

    out_im = img.resize((1080, 1920), Image.Resampling.LANCZOS)
    out_im.save(path, "PNG")


def eval_keys(t: float, keys: list[tuple[float, float]]) -> float:
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-5, t1 - t0)
            u = u * u * (3.0 - 2.0 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def build_face_track(wav_path: Path) -> list[dict]:
    """Compute exact 30fps audio-synced mouth aperture + source-matched eye/brow/blink/head curves."""
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        n_frames_wav = wf.getnframes()
        raw = wf.readframes(n_frames_wav)
        samples = struct.unpack(f"<{n_frames_wav}h", raw)

    total_video_frames = round(TOTAL_DURATION * FPS)
    hop = sr / float(FPS)

    # Raw RMS per video frame
    raw_rms = []
    for f in range(total_video_frames):
        i0 = int(f * hop)
        i1 = min(len(samples), int((f + 1) * hop))
        seg = samples[i0:i1]
        if not seg:
            raw_rms.append(0.0)
            continue
        rms = math.sqrt(sum(x * x for x in seg) / len(seg)) / 32768.0
        raw_rms.append(rms)

    # Robust 95th percentile normalization so shouting syllables hit 1.0 cleanly
    sorted_r = sorted(raw_rms)
    p95 = max(0.02, sorted_r[int(len(sorted_r) * 0.94)])
    p10 = sorted_r[int(len(sorted_r) * 0.12)]

    # Source-observed expression keyframes directly traced from timeline_sheet_0.jpg & timeline_sheet_1.jpg
    eye_wide_keys = [
        (0.0, 0.25), (0.8, 0.35), (1.5, 0.20), (3.0, 0.30),
        (3.6, 0.95), (4.5, 1.00), (5.0, 0.45), (7.2, 0.20),
        (8.0, 0.40), (8.6, 1.00), (9.3, 0.95), (10.0, 0.35),
        (11.3, 0.30), (12.0, 1.00), (12.8, 0.85), (13.5, 0.30),
        (15.5, 0.40), (16.4, 0.95), (17.2, 0.20), (19.0, 0.35),
        (21.5, 0.30), (22.8, 0.55), (24.0, 0.95), (25.2, 0.85),
    ]
    brow_angry_keys = [
        (0.0, 0.20), (0.9, 0.85), (2.2, 0.95), (3.2, 0.65),
        (3.8, 0.10), (4.7, 0.15), (5.4, 0.80), (6.8, 0.90),
        (7.8, 0.25), (8.8, 0.08), (10.2, 0.70), (11.8, 0.10),
        (13.2, 0.85), (14.8, 0.90), (16.2, 0.30), (17.5, 0.95),
        (19.0, 0.50), (20.2, 0.88), (21.6, 0.75), (23.2, 0.65), (25.2, 0.85),
    ]
    # Natural quick blinks matching the source (including 22.0s eyes-closed frame!)
    blink_times = [2.15, 7.45, 10.85, 15.20, 18.85, 22.00]

    # Head tilts, bobs, and camera-lean motion traced from source frames
    head_yaw_keys = [
        (0.0, -0.06), (1.2, 0.04), (2.8, -0.05), (4.2, 0.06),
        (6.0, -0.07), (7.5, 0.03), (8.8, -0.08), (10.5, 0.05),
        (12.0, -0.04), (13.8, 0.07), (15.5, -0.05), (17.2, 0.04),
        (19.0, -0.06), (20.8, 0.06), (22.5, -0.03), (24.2, 0.04), (25.2, 0.0),
    ]
    head_roll_keys = [
        (0.0, 0.06), (1.5, -0.05), (3.5, 0.07), (5.5, -0.06),
        (7.6, 0.04), (9.0, -0.09), (11.0, 0.06), (12.5, -0.04),
        (14.5, 0.08), (16.5, -0.07), (18.5, 0.05), (20.5, -0.06),
        (22.5, 0.04), (24.5, -0.04), (25.2, 0.0),
    ]
    lean_z_keys = [
        (0.0, 0.00), (1.4, 0.14), (3.2, 0.05), (4.5, 0.22),
        (6.5, 0.30), (7.6, 0.08), (8.8, 0.26), (10.8, 0.10),
        (12.0, 0.28), (14.2, 0.14), (16.4, 0.32), (18.0, 0.12),
        (20.0, 0.24), (22.0, 0.16), (24.0, 0.30), (25.2, 0.22),
    ]

    track_frames: list[dict] = []
    sm_mouth = 0.0
    for f in range(total_video_frames):
        t = f / float(FPS)
        norm = max(0.0, min(1.0, (raw_rms[f] - p10) / max(1e-4, p95 - p10)))
        # Slight power curve so loud speech pops open and pauses close cleanly
        target_m = math.pow(norm, 0.78) if norm > 0.08 else 0.0
        alpha = 0.62 if target_m > sm_mouth else 0.36
        sm_mouth = sm_mouth + alpha * (target_m - sm_mouth)

        # Compute blink pulse
        blink = 0.0
        for bt in blink_times:
            dt = abs(t - bt)
            if dt < 0.13:
                blink = max(blink, math.cos((dt / 0.13) * (math.pi / 2.0)) ** 1.6)

        eye_wide = eval_keys(t, eye_wide_keys)
        brow_angry = eval_keys(t, brow_angry_keys)
        # Emphatic syllable pitch bob coupled subtly to speech energy
        pitch = -0.04 + 0.08 * sm_mouth + 0.05 * math.sin(t * 2.4)
        yaw = eval_keys(t, head_yaw_keys)
        roll = eval_keys(t, head_roll_keys)
        lean_z = eval_keys(t, lean_z_keys)

        track_frames.append({
            "frame": f,
            "t": round(t, 4),
            "mouth": round(sm_mouth, 4),
            "eye_wide": round(eye_wide, 4),
            "brow_angry": round(brow_angry, 4),
            "blink": round(blink, 4),
            "pitch": round(pitch, 4),
            "yaw": round(yaw, 4),
            "roll": round(roll, 4),
            "lean_z": round(lean_z, 4),
        })
    return track_frames


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    sando_path = ASSETS_DIR / "floral_sando.png"
    wall_path = ASSETS_DIR / "concrete_wall.png"
    overlay_path = ASSETS_DIR / "meme_frame_overlay.png"

    make_floral_sando_tex(sando_path)
    make_concrete_wall_tex(wall_path)
    make_meme_overlay(overlay_path)

    face_track = build_face_track(WAV_PATH)
    track_path = OUT_DIR / "face_track.json"
    track_path.write_text(json.dumps(face_track, indent=2), encoding="utf-8")

    # Storyboard plan metadata (version-2 contract)
    plan = {
        "title": "POV: Na Leak Yung GC Niyo (Roblox 3D)",
        "duration": TOTAL_DURATION,
        "fps": FPS,
        "storyboard_version": 2,
        "requires_story_review": True,
        "source_reel": "input/fb_reel_4/reel.mp4",
        "audio_source": "source_reel",
        "inner_box": {"x": INNER_X, "y": INNER_Y, "w": INNER_W, "h": INNER_H},
        "assets": {
            "floral_sando": str(sando_path),
            "concrete_wall": str(wall_path),
            "meme_overlay": str(overlay_path),
            "face_track": str(track_path),
        },
        "scenes": [
            {
                "index": 0,
                "start": 0.0,
                "duration": TOTAL_DURATION,
                "label": "s00_gc_leak_rant_continuous_selfie",
                "source_interval": [0.0, TOTAL_DURATION],
                "source_evidence": {
                    "source_video": "input/fb_reel_4/reel.mp4",
                    "expected_action": "Continuous close-up selfie rant in concrete bedroom wearing floral sando + silver stud earring, with real-time audio lip-sync, bug-eye widenings (3.6-4.7s, 8.5-9.3s, 11.8-12.8s, 16.4s, 24.0s), angry brow furrows, natural blinks (incl. 22.0s), and head lean/bob motion inside exact 'Why you so quiet? What's on your mind? / ME:' meme frame.",
                    "review_status": "unreviewed_candidate",
                },
            }
        ],
    }
    plan_path = OUT_DIR / "scene_plan.json"
    plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (ROOT / "scene_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")

    script_txt = (
        "Why you so quiet? What's on your mind?\n"
        "ME:\n"
        "POV: na leak yung gc niyo tapos ikaw yung mas maraming nalait kaya nilabas mo rin mga baho nila:\n"
    )
    (OUT_DIR / "script.txt").write_text(script_txt, encoding="utf-8")
    (ROOT / "script.txt").write_text(script_txt, encoding="utf-8")

    print(f"Built floral sando, concrete wall, 2x-supersampled meme overlay, and {len(face_track)} audio-synced frames -> {OUT_DIR}")


if __name__ == "__main__":
    main()
