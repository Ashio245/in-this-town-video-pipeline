#!/usr/bin/env python3
"""Preview & parallel Blender EEVEE renderer for the Kaon sa Taba Roblox remake."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = ROOT / "output" / "kaon_sa_taba_roblox"
PLAN_PATH = WORK_DIR / "scene_plan.json"
ASS_PATH = WORK_DIR / "captions.ass"
SOURCE_REEL = ROOT / "input" / "kaon_sa_taba" / "source.mp4"
BLENDER = "/opt/homebrew/bin/blender"
FFMPEG_CANDIDATES = [
    "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
    "/opt/homebrew/bin/ffmpeg",
    "ffmpeg",
]
FFMPEG = next((p for p in FFMPEG_CANDIDATES if Path(p).exists()), "ffmpeg")
PYTHON = str(ROOT / ".venv" / "bin" / "python")


def build_tex(plan_path: Path, tex_dir: Path) -> None:
    tex_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [PYTHON, str(ROOT / "scripts" / "render_blender_assets.py"),
         "--scene", str(plan_path), "--out-dir", str(tex_dir)],
        cwd=ROOT, check=True,
    )


def write_wrapper(wrapper_path: Path) -> None:
    wrapper_path.write_text(f"""
import sys, os, bpy
sys.path.insert(0, {str(ROOT)!r})
sys.path.insert(0, {str(ROOT / 'scripts')!r})
import render_blender as rb

_orig_setup = rb.setup_world_and_lights
def _patched_setup():
    cam, world, sun, fill, rim = _orig_setup()
    sc = bpy.context.scene
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = True
    cam.data.dof.use_dof = False
    sc.compositing_node_group = None
    return cam, world, sun, fill, rim
rb.setup_world_and_lights = _patched_setup

_orig_render = bpy.ops.render.render
def _fast_render(*args, **kwargs):
    sc = bpy.context.scene
    sc.render.ffmpeg.ffmpeg_preset = 'REALTIME'
    sc.render.ffmpeg.constant_rate_factor = 'MEDIUM'
    return _orig_render(*args, **kwargs)
bpy.ops.render.render = _fast_render

rb.main()
""", encoding="utf-8")


def render_preview(plan_path: Path, out_dir: Path) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    tex_dir = out_dir / "tex"
    build_tex(plan_path, tex_dir)
    prev_dir = out_dir / "preview_stills"
    prev_dir.mkdir(parents=True, exist_ok=True)
    wrapper = out_dir / "_wrapper.py"
    write_wrapper(wrapper)

    # Render mid-frame of every single scene (all 15 scenes!)
    times = []
    chosen = []
    for sc in plan["scenes"]:
        frac = 0.55
        if "hero_ladle" in sc["label"]:
            frac = 0.52
        elif "peel_plastic" in sc["label"]:
            frac = 0.42
        elif "unstrap" in sc["label"]:
            frac = 0.58
        t = round(sc["start"] + sc["duration"] * frac, 2)
        times.append(f"{t:.2f}")
        chosen.append((sc["label"], t))

    subprocess.run([
        BLENDER, "-b", "-P", str(wrapper), "--",
        "--scene", str(plan_path),
        "--tex-dir", str(tex_dir),
        "--times", ",".join(times),
        "--out-prefix", str(prev_dir / "shot"),
        "--samples", "4",
        "--preview-scale", "50",
    ], cwd=ROOT, check=True)

    from PIL import Image, ImageDraw
    imgs = []
    for lbl, t in chosen:
        p = prev_dir / f"shot-{t:.2f}.png"
        im = Image.open(p).convert("RGB").resize((360, 640), Image.Resampling.LANCZOS)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 360, 34], fill=(15, 23, 42))
        dr.text((8, 8), f"{t:04.1f}s {lbl[:26]}", fill=(253, 224, 71))
        imgs.append(im)

    cols = 5
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 360, rows * 640), (10, 15, 25))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * 360, (i // cols) * 640))
    sheet_path = out_dir / "preview_contact_sheet.png"
    sheet.save(sheet_path)
    print(f"Saved 15-scene preview sheet -> {sheet_path}")


def ffmpeg_filter_path(p: Path) -> str:
    return str(p).replace("\\", "/").replace(":", "\\:").replace("'", "'\\''")


def render_full(workers: int = 3, fps: int = 30, samples: int = 4) -> None:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    duration = float(plan["duration"])
    tex_dir = WORK_DIR / "tex"
    chunks_dir = WORK_DIR / "chunks"
    if chunks_dir.exists():
        shutil.rmtree(chunks_dir)
    chunks_dir.mkdir(parents=True, exist_ok=True)
    build_tex(PLAN_PATH, tex_dir)

    wrapper = WORK_DIR / "_wrapper.py"
    write_wrapper(wrapper)

    # Split evenly into 6 chunks (~9.5s each) across workers for super fast parallel rendering
    total_frames = round(duration * fps)
    n_chunks = 6
    frames_per_chunk = (total_frames + n_chunks - 1) // n_chunks
    chunks: list[tuple[int, float, float, Path]] = []
    f0 = 0
    ci = 0
    while f0 < total_frames:
        f1 = min(total_frames, f0 + frames_per_chunk)
        st = f0 / float(fps)
        dur = (f1 - f0) / float(fps)
        chunks.append((ci, st, dur, chunks_dir / f"chunk_{ci:02d}.mp4"))
        ci += 1
        f0 = f1

    print(f"Rendering {duration:.2f}s ({total_frames} frames @ {fps}fps, {samples} samples) in {len(chunks)} chunks ({workers} workers)", flush=True)
    t0 = time.time()

    def run_chunk(item: tuple[int, float, float, Path]) -> tuple[int, float]:
        idx, st, dur, out_p = item
        ct0 = time.time()
        env = dict(os.environ)
        env["TMPDIR"] = "/tmp"
        res = subprocess.run([
            BLENDER, "-b", "-P", str(wrapper), "--",
            "--scene", str(PLAN_PATH),
            "--tex-dir", str(tex_dir),
            "--output", str(out_p),
            "--start-time", f"{st:.6f}",
            "--duration", f"{dur:.6f}",
            "--fps", str(fps),
            "--samples", str(samples),
        ], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0 or not out_p.exists():
            raise RuntimeError(f"Chunk {idx} failed: {res.stderr[-500:]}")
        return idx, time.time() - ct0

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, el in ex.map(run_chunk, chunks):
            print(f"Chunk {idx:02d} finished in {el:.1f}s", flush=True)

    concat_txt = chunks_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{ch[3].resolve()}'" for ch in chunks) + "\n", encoding="utf-8")
    raw_mp4 = WORK_DIR / "blender_raw.mp4"
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_mp4),
    ], check=True)

    out_video = WORK_DIR / "final_video.mp4"
    sub_filter = f"subtitles='{ffmpeg_filter_path(ASS_PATH)}'"
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-i", str(raw_mp4),
        "-i", str(SOURCE_REEL),
        "-vf", f"{sub_filter},fps={fps}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(out_video),
    ], check=True)

    std_final = ROOT / "output" / "final_video.mp4"
    shutil.copy2(out_video, std_final)

    # Extract 6 inspection frames across key moments + contact sheet
    insp_dir = ROOT / "output" / "inspection"
    insp_dir.mkdir(parents=True, exist_ok=True)
    for i, ts in enumerate([1.2, 4.5, 19.9, 34.0, 43.8, 53.0], 1):
        subprocess.run([
            FFMPEG, "-y", "-loglevel", "error",
            "-ss", f"{ts:.2f}", "-i", str(out_video),
            "-frames:v", "1", str(insp_dir / f"frame-{i}.png"),
        ], check=True)

    print(f"DONE in {(time.time() - t0):.1f}s -> {out_video} & {std_final}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=4)
    args = ap.parse_args()
    if args.preview:
        render_preview(PLAN_PATH, WORK_DIR)
    else:
        render_full(workers=args.workers, fps=args.fps, samples=args.samples)


if __name__ == "__main__":
    main()
