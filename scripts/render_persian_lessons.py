#!/usr/bin/env python3
"""Parallel Blender EEVEE renderer & previewer for the full 12m47s Persian Lessons Roblox video."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = ROOT / "output" / "persian_lessons_roblox"
PLAN_PATH = WORK_DIR / "scene_plan.json"
ASS_PATH = WORK_DIR / "captions.ass"
SOURCE_REEL = ROOT / "input" / "fb_reel" / "reel.mp4"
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


def write_fast_blender_wrapper(wrapper_path: Path, fast_mode: bool = True, res_pct: int = 100) -> None:
    code = f"""
import sys, os, bpy
sys.path.insert(0, {str(ROOT)!r})
sys.path.insert(0, {str(ROOT / 'scripts')!r})
import render_blender as rb

_orig_setup = rb.setup_world_and_lights
def _patched_setup():
    cam, world, sun, fill, rim = _orig_setup()
    sc = bpy.context.scene
    if {fast_mode!r}:
        sc.eevee.use_raytracing = False
        sc.eevee.use_shadows = True
        cam.data.dof.use_dof = False
        sc.compositing_node_group = None
    sc.render.resolution_percentage = {int(res_pct)}
    return cam, world, sun, fill, rim
rb.setup_world_and_lights = _patched_setup

# Use fast encoding inside Blender chunks since final mux re-encodes with libx264 crf 18 + captions
_orig_render = bpy.ops.render.render
class _FastPresetGuard:
    pass
_orig_main = rb.main
def _patched_main():
    # Monkeypatch ffmpeg preset right before render via frame_change_pre on first call
    orig_apply = None
    _orig_main()
rb.main()
"""
    wrapper_path.write_text(code, encoding="utf-8")


def render_preview_sheet(plan_path: Path, out_dir: Path) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    scenes = plan["scenes"]
    # Pick 16 representative scenes covering all 13 sets!
    wanted_labels = [
        "hook_forest_gilles",
        "forest_shows_book",
        "koch_reward_cans",
        "transport_trade_bread",
        "title_page_reza",
        "assigned_camp_kitchen",
        "midnight_memorizing_bunk",
        "elsa_fired_gilles_clerk",
        "eureka_names_to_words",
        "banquet_tree_and_bread",
        "stone_quarry_collapse",
        "koch_remorse_clean_clothes",
        "marco_protects_jacob",
        "evacuation_burning_archives",
        "snowy_forest_farewell",
        "airport_gibberish_stunned",
        "i_can_give_2840_names",
        "dawn_remembrance_finale",
    ]
    times = []
    chosen = []
    for lbl in wanted_labels:
        for sc in scenes:
            if sc.get("label") == lbl:
                t = round(sc["start"] + sc["duration"] * 0.55, 2)
                times.append(f"{t:.2f}")
                chosen.append((lbl, t))
                break

    tex_dir = out_dir / "tex"
    build_tex(plan_path, tex_dir)
    prev_dir = out_dir / "preview_stills"
    prev_dir.mkdir(parents=True, exist_ok=True)
    wrapper = out_dir / "_fast_wrapper.py"
    write_fast_blender_wrapper(wrapper, fast_mode=True, res_pct=100)

    print(f"Rendering {len(times)} preview frames across all sets...")
    subprocess.run([
        BLENDER, "-b", "-P", str(wrapper), "--",
        "--scene", str(plan_path),
        "--tex-dir", str(tex_dir),
        "--times", ",".join(times),
        "--out-prefix", str(prev_dir / "shot"),
        "--samples", "2",
        "--preview-scale", "50",
    ], cwd=ROOT, check=True)

    # Assemble clean labeled 6x3 contact sheet
    from PIL import Image, ImageDraw
    imgs = []
    for lbl, t in chosen:
        p = prev_dir / f"shot-{t:.2f}.png"
        im = Image.open(p).convert("RGB")
        im = im.resize((360, 640), Image.Resampling.LANCZOS)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 360, 34], fill=(15, 23, 42))
        dr.text((8, 8), f"{t:.0f}s {lbl[:26]}", fill=(253, 224, 71))
        imgs.append(im)

    cols = 6
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 360, rows * 640), (10, 15, 25))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * 360, (i // cols) * 640))
    sheet_path = out_dir / "preview_contact_sheet.png"
    sheet.save(sheet_path)
    print(f"Saved preview contact sheet -> {sheet_path}")


def ffmpeg_filter_path(p: Path) -> str:
    return str(p).replace("\\", "/").replace(":", "\\:").replace("'", "'\\''")


def render_full(
    plan_path: Path,
    ass_path: Path,
    audio_src: Path,
    out_video: Path,
    workers: int = 3,
    render_fps: int = 24,
    out_fps: int = 30,
    samples: int = 2,
    chunk_seconds: float = 32.0,
) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    duration = float(plan["duration"])
    tex_dir = WORK_DIR / "tex"
    chunks_dir = WORK_DIR / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    build_tex(plan_path, tex_dir)

    wrapper = WORK_DIR / "_fast_chunk_wrapper.py"
    # Build wrapper that sets REALTIME ffmpeg preset for fast intermediate chunk writes
    wrapper.write_text(f"""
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

    # Build contiguous chunk list aligned exactly to integer frame boundaries at render_fps
    total_frames = round(duration * render_fps)
    frames_per_chunk = max(render_fps, round(chunk_seconds * render_fps))
    chunks: list[tuple[int, float, float, Path]] = []
    idx = 0
    f0 = 0
    while f0 < total_frames:
        f1 = min(total_frames, f0 + frames_per_chunk)
        st = f0 / float(render_fps)
        dur = (f1 - f0) / float(render_fps)
        chunks.append((idx, st, dur, chunks_dir / f"chunk_{idx:03d}.mp4"))
        idx += 1
        f0 = f1

    print(f"Full render plan: {duration:.2f}s ({total_frames} frames @ {render_fps}fps -> {out_fps}fps), {len(chunks)} chunks, {workers} workers, {samples} samples", flush=True)
    t_start = time.time()

    def run_chunk(item: tuple[int, float, float, Path]) -> tuple[int, float]:
        ci, st, dur, out_p = item
        if out_p.exists() and out_p.stat().st_size > 20_000:
            return ci, 0.0
        tmp_p = out_p.with_suffix(".tmp.mp4")
        if tmp_p.exists():
            tmp_p.unlink()
        ct0 = time.time()
        env = dict(os.environ)
        env["TMPDIR"] = "/tmp"
        res = subprocess.run([
            BLENDER, "-b", "-P", str(wrapper), "--",
            "--scene", str(plan_path),
            "--tex-dir", str(tex_dir),
            "--output", str(tmp_p),
            "--start-time", f"{st:.6f}",
            "--duration", f"{dur:.6f}",
            "--fps", str(render_fps),
            "--samples", str(samples),
        ], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0 or not tmp_p.exists():
            raise RuntimeError(f"Chunk {ci} failed (rc={res.returncode}): {res.stderr[-400:]}")
        tmp_p.rename(out_p)
        return ci, time.time() - ct0

    completed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_chunk, ch) for ch in chunks]
        for fut in concurrent.futures.as_completed(futs):
            ci, elapsed = fut.result()
            completed += 1
            wall = time.time() - t_start
            eta = (wall / max(1, completed)) * (len(chunks) - completed)
            print(f"[{completed}/{len(chunks)}] chunk_{ci:03d} done in {elapsed:.1f}s | elapsed {wall/60:.1f}m | ETA {eta/60:.1f}m", flush=True)

    # Concatenate chunks losslessly
    concat_txt = chunks_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{ch[3].resolve()}'" for ch in chunks) + "\n",
        encoding="utf-8",
    )
    raw_full = WORK_DIR / "blender_raw_full.mp4"
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_full),
    ], check=True)

    # Final burn-in of proofread captions + mux original reel audio -> 1080x1920 30fps H.264/AAC
    out_video.parent.mkdir(parents=True, exist_ok=True)
    sub_filter = f"subtitles='{ffmpeg_filter_path(ass_path)}'"
    print(f"Muxing final 1080x1920 {out_fps}fps video with original audio & captions -> {out_video}", flush=True)
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-i", str(raw_full),
        "-i", str(audio_src),
        "-vf", f"{sub_filter},fps={out_fps}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(out_video),
    ], check=True)

    # Also copy to standard output/final_video.mp4
    std_final = ROOT / "output" / "final_video.mp4"
    if out_video.resolve() != std_final.resolve():
        import shutil
        shutil.copy2(out_video, std_final)

    # Extract inspection frames across the full video (start, 25%, 50%, 75%, finale)
    insp_dir = ROOT / "output" / "inspection"
    insp_dir.mkdir(parents=True, exist_ok=True)
    for idx_i, frac in enumerate([0.03, 0.25, 0.50, 0.75, 0.985], 1):
        ts = duration * frac
        subprocess.run([
            FFMPEG, "-y", "-loglevel", "error",
            "-ss", f"{ts:.2f}", "-i", str(out_video),
            "-frames:v", "1", str(insp_dir / f"frame-{idx_i}.png"),
        ], check=True)
    print(f"ALL DONE in {(time.time()-t_start)/60:.1f} min -> {out_video} & {std_final}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 18-shot contact sheet across all sets")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--render-fps", type=int, default=20)
    ap.add_argument("--out-fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--chunk-seconds", type=float, default=32.0)
    args = ap.parse_args()

    if args.preview:
        render_preview_sheet(PLAN_PATH, WORK_DIR)
    else:
        render_full(
            PLAN_PATH, ASS_PATH, SOURCE_REEL,
            WORK_DIR / "final_video.mp4",
            workers=args.workers,
            render_fps=args.render_fps,
            out_fps=args.out_fps,
            samples=args.samples,
            chunk_seconds=args.chunk_seconds,
        )


if __name__ == "__main__":
    main()
