#!/usr/bin/env python3
"""Download CC0 3D models, generate 512x512 face decals, and synthesize WAV SFX/music."""

from __future__ import annotations

import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

import requests
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FFMPEG = os.environ.get(
    "FFMPEG_PATH",
    "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"
    if Path("/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg").exists()
    else (shutil.which("ffmpeg") or "ffmpeg"),
)

KENNEY_PACKS = [
    {
        "slug": "city-kit-commercial",
        "legacy_url": "https://kenney.nl/content/3-assets/162/city-kit-commercial_1.0.zip",
        "dest": ROOT / "assets/models/town",
        "colormap_alias": "colormap-commercial.png",
    },
    {
        "slug": "city-kit-roads",
        "legacy_url": "https://kenney.nl/content/3-assets/161/city-kit-roads_1.0.zip",
        "dest": ROOT / "assets/models/town",
        "colormap_alias": "colormap-roads.png",
    },
    {
        "slug": "car-kit",
        "legacy_url": "https://kenney.nl/content/3-assets/125/car-kit_1.6.zip",
        "dest": ROOT / "assets/models/town",
        "colormap_alias": "colormap-cars.png",
    },
    {
        "slug": "blocky-characters",
        "legacy_url": "https://kenney.nl/content/3-assets/141/blocky-characters_20.zip",
        "dest": ROOT / "assets/models/characters",
        "colormap_alias": None,
    },
]


def rewrite_glb_colormap_uri(glb_bytes: bytes, new_filename: str) -> bytes:
    """Rewrite Textures/colormap.png inside a GLB JSON chunk so packs can share a folder."""
    magic, version, _total_len, json_len, json_type = struct.unpack_from("<4sIIII", glb_bytes, 0)
    if magic != b"glTF" or json_type != 0x4E4F534A:
        return glb_bytes
    json_chunk = glb_bytes[20 : 20 + json_len]
    rest = glb_bytes[20 + json_len :]
    doc = json.loads(json_chunk.decode("utf-8"))
    changed = False
    for img in doc.get("images", []):
        uri = img.get("uri", "")
        if uri.endswith("colormap.png"):
            img["uri"] = f"Textures/{new_filename}"
            changed = True
    if not changed:
        return glb_bytes
    new_json = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    pad = (4 - (len(new_json) % 4)) % 4
    new_json += b" " * pad
    total_len = 12 + 8 + len(new_json) + len(rest)
    header = struct.pack("<4sIIII", magic, version, total_len, len(new_json), json_type)
    return header + new_json + rest


def download_kenney_models() -> None:
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"})

    for pack in KENNEY_PACKS:
        slug = pack["slug"]
        dest: Path = pack["dest"]
        dest.mkdir(parents=True, exist_ok=True)
        tex_dir = dest / "Textures"
        tex_dir.mkdir(parents=True, exist_ok=True)
        try:
            resp = session.get(pack["legacy_url"], timeout=15)
            if resp.status_code != 200 or not resp.content.startswith(b"PK"):
                page = session.get(f"https://kenney.nl/assets/{slug}", timeout=15)
                page.raise_for_status()
                match = re.search(r"data-download-id=['\"]([0-9a-f]+)['\"]", page.text)
                if not match:
                    raise RuntimeError(f"Could not locate download token for {slug}")
                dl_info = session.get(
                    f"https://kenney.nl/download-link/{match.group(1)}",
                    headers={"Referer": f"https://kenney.nl/assets/{slug}"},
                    timeout=15,
                ).json()
                resp = session.get(dl_info["url"], timeout=60)
                resp.raise_for_status()

            zf = zipfile.ZipFile(io.BytesIO(resp.content))
            glb_count = 0
            alias = pack["colormap_alias"]
            for member in zf.namelist():
                lower = member.lower()
                if lower.endswith(".glb") and "glb format/" in lower:
                    raw = zf.read(member)
                    if alias:
                        raw = rewrite_glb_colormap_uri(raw, alias)
                    (dest / Path(member).name).write_bytes(raw)
                    glb_count += 1
                elif "glb format/textures/" in lower and lower.endswith(".png"):
                    fname = Path(member).name
                    if alias and fname.lower() == "colormap.png":
                        fname = alias
                    (tex_dir / fname).write_bytes(zf.read(member))
                elif slug == "blocky-characters" and "textures/" in lower and lower.endswith(".png"):
                    fname = Path(member).name
                    if not (tex_dir / fname).exists():
                        (tex_dir / fname).write_bytes(zf.read(member))
            print(f"[models] Extracted {glb_count} GLB models from Kenney '{slug}' -> {dest.relative_to(ROOT)}")
        except Exception as exc:
            print(f"[models] Warning: Could not download '{slug}' ({exc}); procedural Blender library will cover fallback.")


def generate_faces() -> None:
    faces_dir = ROOT / "assets/faces"
    faces_dir.mkdir(parents=True, exist_ok=True)
    S = 1024  # Draw at 2x and downsample to 512x512 for crisp anti-aliasing
    INK = (20, 24, 38, 255)
    WHITE = (255, 255, 255, 255)
    TONGUE = (255, 94, 126, 255)
    BLUSH = (255, 130, 150, 115)
    SWEAT = (78, 205, 255, 245)
    SWEAT_OUTLINE = (20, 95, 160, 255)

    def new_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        return img, ImageDraw.Draw(img)

    def save_face(img: Image.Image, name: str) -> None:
        out = img.resize((512, 512), Image.Resampling.LANCZOS)
        out.save(faces_dir / f"{name}.png", "PNG")

    def draw_pill_eye(draw: ImageDraw.ImageDraw, cx: int, cy: int, w: int = 110, h: int = 165) -> None:
        draw.rounded_rectangle([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2], radius=w // 2, fill=INK)
        draw.ellipse([cx - w // 4 - 6, cy - h // 3, cx + w // 6 - 6, cy - h // 3 + 46], fill=WHITE)
        draw.ellipse([cx + 8, cy + 12, cx + 30, cy + 34], fill=WHITE)

    # 1. neutral.png
    img, d = new_canvas()
    draw_pill_eye(d, 340, 420)
    draw_pill_eye(d, 684, 420)
    d.line([(275, 290), (395, 282)], fill=INK, width=28)
    d.line([(629, 282), (749, 290)], fill=INK, width=28)
    d.arc([385, 560, 639, 710], start=15, end=165, fill=INK, width=32)
    save_face(img, "neutral")

    # 2. happy.png
    img, d = new_canvas()
    d.ellipse([205, 495, 335, 575], fill=BLUSH)
    d.ellipse([689, 495, 819, 575], fill=BLUSH)
    # Joyful arched eyes
    d.arc([265, 340, 425, 500], start=195, end=345, fill=INK, width=38)
    d.arc([599, 340, 759, 500], start=195, end=345, fill=INK, width=38)
    d.arc([260, 255, 420, 345], start=200, end=340, fill=INK, width=26)
    d.arc([604, 255, 764, 345], start=200, end=340, fill=INK, width=26)
    # Big D-shaped cartoon grin
    d.chord([330, 470, 694, 800], start=0, end=180, fill=INK, outline=INK, width=28)
    d.chord([362, 510, 662, 665], start=0, end=180, fill=WHITE)
    d.ellipse([415, 685, 609, 785], fill=TONGUE)
    d.chord([330, 470, 694, 800], start=0, end=180, fill=None, outline=INK, width=30)
    save_face(img, "happy")

    # 3. shocked.png
    img, d = new_canvas()
    for cx in (340, 684):
        d.ellipse([cx - 95, 315, cx + 95, 525], fill=WHITE, outline=INK, width=28)
        d.ellipse([cx - 32, 395, cx + 32, 465], fill=INK)
        d.ellipse([cx - 18, 402, cx + 2, 422], fill=WHITE)
    d.arc([245, 200, 435, 320], start=195, end=345, fill=INK, width=30)
    d.arc([589, 200, 779, 320], start=195, end=345, fill=INK, width=30)
    d.ellipse([432, 575, 592, 805], fill=INK)
    d.ellipse([468, 695, 556, 780], fill=TONGUE)
    save_face(img, "shocked")

    # 4. panicked.png
    img, d = new_canvas()
    # Wide asymmetrical frantic eyes
    d.ellipse([235, 315, 435, 535], fill=WHITE, outline=INK, width=28)
    d.ellipse([318, 405, 368, 458], fill=INK)
    d.ellipse([595, 330, 775, 520], fill=WHITE, outline=INK, width=28)
    d.ellipse([655, 402, 705, 455], fill=INK)
    # Worried angled eyebrows
    d.line([(230, 295), (425, 235)], fill=INK, width=32)
    d.line([(599, 235), (794, 295)], fill=INK, width=32)
    # Sweat droplet on temple
    sweat_pts = [(835, 235), (885, 345), (835, 385), (785, 345)]
    d.polygon(sweat_pts, fill=SWEAT, outline=SWEAT_OUTLINE)
    d.ellipse([785, 312, 885, 405], fill=SWEAT, outline=SWEAT_OUTLINE, width=14)
    # Wavy screaming mouth
    d.rounded_rectangle([325, 585, 699, 805], radius=75, fill=INK)
    d.rectangle([365, 608, 659, 655], fill=WHITE)
    d.ellipse([415, 705, 609, 792], fill=TONGUE)
    d.rounded_rectangle([325, 585, 699, 805], radius=75, fill=None, outline=INK, width=28)
    save_face(img, "panicked")

    # 5. angry.png
    img, d = new_canvas()
    draw_pill_eye(d, 350, 435, w=105, h=145)
    draw_pill_eye(d, 674, 435, w=105, h=145)
    # Furrowed V-brows masking top of eyes slightly
    d.polygon([(225, 275), (465, 375), (450, 415), (210, 315)], fill=INK)
    d.polygon([(799, 275), (559, 375), (574, 415), (814, 315)], fill=INK)
    # Gritted teeth scowl
    d.rounded_rectangle([340, 610, 684, 755], radius=46, fill=WHITE, outline=INK, width=28)
    d.line([(355, 682), (669, 682)], fill=INK, width=18)
    for x in (430, 512, 594):
        d.line([(x, 622), (x, 742)], fill=INK, width=16)
    save_face(img, "angry")

    print("[faces] Generated 5 transparent 512x512 face decals in assets/faces/")


def run_ffmpeg(args: list[str]) -> None:
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *args]
    subprocess.run(cmd, check=True)


def generate_audio_assets() -> None:
    sfx_dir = ROOT / "assets/sfx"
    music_dir = ROOT / "assets/music"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    music_dir.mkdir(parents=True, exist_ok=True)

    # 1. whoosh.wav: filtered white-noise sweep for fast cuts
    run_ffmpeg([
        "-f", "lavfi",
        "-i", "anoisesrc=color=white:r=48000:d=0.34:a=0.55",
        "-af",
        "highpass=f=240,lowpass=f=3600,vibrato=f=7:d=0.4,"
        "afade=t=in:st=0:d=0.06,afade=t=out:st=0.11:d=0.23,volume=0.85,"
        "aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo",
        str(sfx_dir / "whoosh.wav"),
    ])

    # 2. pop.wav: short pitch-bent sine pop for item spawns/captions
    run_ffmpeg([
        "-f", "lavfi",
        "-i", "aevalsrc=exprs='0.65*sin(2*PI*(240+1900*t)*t)*exp(-22*t)':s=48000:d=0.15",
        "-af", "afade=t=in:st=0:d=0.004,afade=t=out:st=0.08:d=0.07,"
               "aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo",
        str(sfx_dir / "pop.wav"),
    ])

    # 3. boom.wav: low sub-bass drop for plot twists/punchlines
    run_ffmpeg([
        "-f", "lavfi",
        "-i", "aevalsrc=exprs='0.82*sin(2*PI*(125*exp(-3.4*t)+34*t)*t)*exp(-2.8*t)+0.22*sin(4*PI*(95*exp(-4*t))*t)*exp(-6*t)':s=48000:d=0.85",
        "-af", "lowpass=f=220,afade=t=in:st=0:d=0.006,afade=t=out:st=0.45:d=0.40,"
               "aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo",
        str(sfx_dir / "boom.wav"),
    ])

    # 4. ding.wav: bright bell chime
    run_ffmpeg([
        "-f", "lavfi",
        "-i", "aevalsrc=exprs='0.48*sin(2*PI*1046.5*t)*exp(-5.2*t)+0.26*sin(2*PI*2093*t)*exp(-8.5*t)+0.14*sin(2*PI*3139.5*t)*exp(-13*t)':s=48000:d=0.65",
        "-af", "afade=t=in:st=0:d=0.003,afade=t=out:st=0.35:d=0.30,"
               "aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo",
        str(sfx_dir / "ding.wav"),
    ])

    # 5. bg_loop.wav: Default background music ("Numbers" by TEMPOREX instrumental, calibrated at -14.5dB).
    bg_wav = music_dir / "bg_loop.wav"
    master_mp3 = music_dir / "temporex_numbers_instrumental.mp3"
    if master_mp3.exists():
        run_ffmpeg([
            "-i", str(master_mp3),
            "-af", "volume=-14.5dB,aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo",
            str(bg_wav),
        ])
        print("[audio] Generated whoosh/pop/boom/ding WAVs and built bg_loop.wav from temporex_numbers_instrumental.mp3")
        return
    if bg_wav.exists():
        print("[audio] Generated whoosh/pop/boom/ding WAVs and preserved existing assets/music/bg_loop.wav")
        return
    # 5. bg_loop.wav: subtle, upbeat 30-second 120 BPM rhythmic synth loop mixed softly at -24dB
    # Chord roots over an 8-second (4-bar @ 120BPM) progression C - G - Am - F:
    # Step every 0.25s (16th/8th bounce) with warm bass + plucky fifth/octave synth
    expr = (
        "0.35*sin(2*PI*(if(lt(mod(t\\,8)\\,2)\\,130.81\\,if(lt(mod(t\\,8)\\,4)\\,98.00\\,if(lt(mod(t\\,8)\\,6)\\,110.00\\,87.31))))*t)"
        "*exp(-5.5*mod(t\\,0.5))"
        "+0.25*sin(2*PI*(if(lt(mod(t\\,8)\\,2)\\,523.25\\,if(lt(mod(t\\,8)\\,4)\\,392.00\\,if(lt(mod(t\\,8)\\,6)\\,440.00\\,349.23)))"
        "*(1+0.25*mod(floor(t*4)\\,2)))*t)*exp(-11*mod(t\\,0.25))"
        "+0.14*sin(2*PI*659.25*t)*exp(-16*mod(t+0.125\\,0.5))"
    )
    run_ffmpeg([
        "-f", "lavfi",
        "-i", f"aevalsrc=exprs='{expr}':s=48000:d=30.0",
        "-af", "lowpass=f=2400,highpass=f=65,volume=-24dB,"
               "afade=t=in:st=0:d=0.15,afade=t=out:st=29.8:d=0.20,"
               "aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo",
        str(music_dir / "bg_loop.wav"),
    ])
    print("[audio] Generated whoosh.wav, pop.wav, boom.wav, ding.wav, and 30s bg_loop.wav (-24dB)")


if __name__ == "__main__":
    download_kenney_models()
    generate_faces()
    generate_audio_assets()
