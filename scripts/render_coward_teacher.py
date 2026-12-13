#!/usr/bin/env python3
"""Parallel Blender EEVEE renderer & source-paired previewer for the full 177.152s
'He lived as a coward—but fought bravely in his final moments' Roblox 3D conversion."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = ROOT / "output" / "coward_teacher_roblox"
PLAN_PATH = WORK_DIR / "scene_plan.json"
ASS_PATH = WORK_DIR / "captions.ass"
RETICLE_PATH = WORK_DIR / "assets" / "sniper_reticle.png"
SOURCE_REEL = ROOT / "input" / "fb_reel_3" / "reel.mp4"
BLENDER = "/opt/homebrew/bin/blender"
FFMPEG_CANDIDATES = [
    "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
    "/opt/homebrew/bin/ffmpeg",
    "ffmpeg",
]
FFMPEG = next((p for p in FFMPEG_CANDIDATES if Path(p).exists()), "ffmpeg")
FFPROBE = "/opt/homebrew/bin/ffprobe"
PYTHON = str(ROOT / ".venv" / "bin" / "python")

RENDER_W = 1080
RENDER_H = 810  # 4:3 active movie frame, padded cleanly into 1080x1920 portrait

# Exact source-matched B&W viewfinder / monochrome shots and sniper-scope POV shots
BW_CUTS = {13, 19, 24, 80}
SCOPE_CUTS = {56, 70, 77}


def build_tex(plan_path: Path, tex_dir: Path) -> None:
    tex_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [PYTHON, str(ROOT / "scripts" / "render_blender_assets.py"),
         "--scene", str(plan_path), "--out-dir", str(tex_dir)],
        cwd=ROOT, check=True,
    )


def write_wrapper(wrapper_path: Path) -> None:
    rig_bytes = (ROOT / "scripts" / "marvel_source_rig.py").read_bytes()
    rig_dir = WORK_DIR / "render_inputs" / hashlib.sha256(rig_bytes).hexdigest()[:16]
    rig_dir.mkdir(parents=True, exist_ok=True)
    (rig_dir / "marvel_source_rig.py").write_bytes(rig_bytes)
    wrapper_path.write_text(f"""
import sys, os, bpy
sys.path.insert(0, {str(ROOT)!r})
sys.path.insert(0, {str(ROOT / 'scripts')!r})
import render_blender as rb
sys.path.insert(0, {str(rig_dir)!r})
import marvel_source_rig
marvel_source_rig.install(rb)

_orig_setup = rb.setup_world_and_lights
def _patched_setup():
    cam, world, sun, fill, rim = _orig_setup()
    sc = bpy.context.scene
    sc.render.resolution_x = {RENDER_W}
    sc.render.resolution_y = {RENDER_H}
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = True
    cam.data.dof.use_dof = False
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


def ffmpeg_filter_path(p: Path) -> str:
    return str(p).replace("\\", "/").replace(":", "\\:").replace("'", "'\\''")


def build_between_expr(plan: dict, cut_indices: set[int]) -> str:
    terms = []
    for sc in plan["scenes"]:
        if sc.get("cut_index") in cut_indices:
            a = float(sc["start"])
            b = a + float(sc["duration"])
            terms.append(f"between(t,{a:.3f},{b:.3f})")
    return "+".join(terms)


def render_preview_sheets(plan_path: Path, out_dir: Path) -> list[Path]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    scenes = plan["scenes"]
    pick_indices = [
        0, 1, 2, 4, 7, 8, 11, 12,
        13, 17, 21, 23, 28, 29, 33, 36,
        38, 40, 43, 45, 47, 53, 56, 60,
        64, 65, 68, 70, 73, 76, 77, 79,
        80, 81, 82,
    ]
    chosen = []
    times = []
    for ci in pick_indices:
        sc = scenes[ci]
        t = round(sc["start"] + sc["duration"] * 0.55, 2)
        times.append(f"{t:.2f}")
        chosen.append((ci, sc["label"], t))

    tex_dir = out_dir / "tex"
    build_tex(plan_path, tex_dir)
    prev_dir = out_dir / "preview_stills"
    prev_dir.mkdir(parents=True, exist_ok=True)
    wrapper = out_dir / "_preview_wrapper.py"
    write_wrapper(wrapper)

    print(f"Rendering {len(times)} preview frames across all environments...", flush=True)
    subprocess.run([
        BLENDER, "-b", "-P", str(wrapper), "--",
        "--scene", str(plan_path),
        "--tex-dir", str(tex_dir),
        "--times", ",".join(times),
        "--out-prefix", str(prev_dir / "shot"),
        "--samples", "4",
        "--preview-scale", "50",
    ], cwd=ROOT, check=True)

    reticle = Image.open(RETICLE_PATH).convert("RGBA") if RETICLE_PATH.exists() else None
    tile_w, tile_h = 360, 270
    pair_w = tile_w * 2
    header_h = 26

    # Extract matching source frames & compose side-by-side pairs
    pairs: list[Image.Image] = []
    for ci, lbl, t in chosen:
        src_png = prev_dir / f"src-{ci:02d}.png"
        if not src_png.exists():
            subprocess.run([
                FFMPEG, "-y", "-loglevel", "error",
                "-ss", f"{t:.2f}", "-i", str(SOURCE_REEL),
                "-frames:v", "1", str(src_png),
            ], check=True)
        src_raw = Image.open(src_png).convert("RGB")
        # Crop central active movie frame from 960x1280 blurred-pillarbox reel
        sw, sh = src_raw.size
        crop_h = int(sw * 0.72)
        y0 = (sh - crop_h) // 2
        src_im = src_raw.crop((0, y0, sw, y0 + crop_h)).resize((tile_w, tile_h), Image.Resampling.LANCZOS)

        ren_im = Image.open(prev_dir / f"shot-{t:.2f}.png").convert("RGBA").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        if ci in BW_CUTS:
            ren_im = ImageOps.grayscale(ren_im.convert("RGB")).convert("RGBA")
        if ci in SCOPE_CUTS and reticle is not None:
            ren_im = Image.alpha_composite(ren_im, reticle.resize((tile_w, tile_h), Image.Resampling.LANCZOS))
        ren_rgb = ren_im.convert("RGB")

        pair = Image.new("RGB", (pair_w, tile_h + header_h), (14, 18, 28))
        dr = ImageDraw.Draw(pair)
        dr.rectangle([0, 0, pair_w, header_h], fill=(15, 23, 42))
        dr.text((8, 5), f"#{ci:02d} ({t:.1f}s) {lbl}  |  LEFT: SOURCE   RIGHT: ROBLOX", fill=(253, 224, 71))
        pair.paste(src_im, (0, header_h))
        pair.paste(ren_rgb, (tile_w, header_h))
        pairs.append(pair)

    sheet_paths: list[Path] = []
    per_sheet = 12  # 2 columns x 6 rows of side-by-side pairs
    cols = 2
    for s_idx in range(0, len(pairs), per_sheet):
        batch = pairs[s_idx:s_idx + per_sheet]
        rows = (len(batch) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * pair_w, rows * (tile_h + header_h)), (10, 14, 22))
        for k, p_im in enumerate(batch):
            sheet.paste(p_im, ((k % cols) * pair_w, (k // cols) * (tile_h + header_h)))
        sp = out_dir / f"preview_pairs_{s_idx // per_sheet}.jpg"
        sheet.save(sp, quality=90)
        sheet_paths.append(sp)
        print(f"Saved paired preview sheet -> {sp}", flush=True)
    return sheet_paths


def render_full(
    plan_path: Path,
    ass_path: Path,
    audio_src: Path,
    out_video: Path,
    workers: int = 3,
    render_fps: int = 30,
    out_fps: int = 30,
    samples: int = 6,
    chunk_seconds: float = 22.5,
) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    duration = float(plan["duration"])

    def iter_images(value):
        if isinstance(value, dict):
            for k, v in value.items():
                if k == "image_path":
                    yield Path(v)
                else:
                    yield from iter_images(v)
        elif isinstance(value, list):
            for v in value:
                yield from iter_images(v)

    image_paths = sorted(set(iter_images(plan)))
    deps = [
        ROOT / "scripts" / "render_blender.py",
        ROOT / "scripts" / "render_blender_assets.py",
        ROOT / "scripts" / "story_stage.py",
        ROOT / "scripts" / "marvel_source_rig.py",
        Path(__file__),
    ]
    settings = json.dumps([RENDER_W, RENDER_H, render_fps, out_fps, samples, chunk_seconds]).encode()
    renderer_digest = hashlib.sha256(settings)
    for dep in deps:
        renderer_digest.update(dep.read_bytes())
    renderer_key = renderer_digest.hexdigest()

    digest = hashlib.sha256(renderer_key.encode())
    digest.update(plan_path.read_bytes())
    for asset in image_paths:
        digest.update(asset.read_bytes())
    cache_key = digest.hexdigest()

    chunks_dir = WORK_DIR / "render_cache" / cache_key[:16]
    chunks_dir.mkdir(parents=True, exist_ok=True)
    original_plan_sha = hashlib.sha256(plan_path.read_bytes()).hexdigest()

    # Freeze image assets & scene plan for deterministic workers
    frozen_assets = chunks_dir / "assets"
    frozen_assets.mkdir(exist_ok=True)
    replacements: dict[str, str] = {}
    for asset in image_paths:
        dest = frozen_assets / (hashlib.sha256(asset.read_bytes()).hexdigest()[:16] + asset.suffix)
        if not dest.exists():
            shutil.copy2(asset, dest)
        replacements[str(asset)] = str(dest)

    def freeze_assets(val):
        if isinstance(val, dict):
            return {k: (replacements[v] if k == "image_path" else freeze_assets(v)) for k, v in val.items()}
        if isinstance(val, list):
            return [freeze_assets(v) for v in val]
        return val

    frozen_path = chunks_dir / "scene_plan.json"
    frozen_path.write_text(json.dumps(freeze_assets(plan)), encoding="utf-8")
    tex_dir = chunks_dir / "tex"
    build_tex(frozen_path, tex_dir)
    wrapper = chunks_dir / "wrapper.py"
    write_wrapper(wrapper)

    total_frames = round(duration * render_fps)
    frames_per_chunk = max(render_fps, round(chunk_seconds * render_fps))
    shared_chunks = WORK_DIR / "render_cache" / "chunks"
    shared_chunks.mkdir(parents=True, exist_ok=True)

    chunks: list[tuple[int, float, float, Path]] = []
    idx, f0 = 0, 0
    while f0 < total_frames:
        f1 = min(total_frames, f0 + frames_per_chunk)
        st = f0 / float(render_fps)
        dur = (f1 - f0) / float(render_fps)
        subset = [sc for sc in plan["scenes"] if sc["start"] < st + dur and sc["start"] + sc["duration"] > st]
        chunk_digest = hashlib.sha256(renderer_key.encode() + json.dumps([st, dur, subset], sort_keys=True).encode())
        for asset in sorted(set(iter_images(subset))):
            chunk_digest.update(asset.read_bytes())
        chunks.append((idx, st, dur, shared_chunks / (chunk_digest.hexdigest()[:24] + ".mp4")))
        idx += 1
        f0 = f1

    print(f"Full render plan: {duration:.2f}s ({total_frames} frames @ {render_fps}fps), {len(chunks)} chunks, {workers} workers, {samples} samples", flush=True)
    t_start = time.time()

    def run_chunk(item: tuple[int, float, float, Path]) -> tuple[int, float]:
        ci, st, dur, out_p = item
        if out_p.exists() and out_p.stat().st_size > 20_000:
            probe = subprocess.run(
                [FFPROBE, "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "json", str(out_p)],
                capture_output=True, text=True,
            )
            if probe.returncode == 0:
                info = json.loads(probe.stdout)
                stream = info.get("streams", [{}])[0]
                if stream.get("width") == RENDER_W and stream.get("height") == RENDER_H and abs(float(info["format"]["duration"]) - dur) < 0.06:
                    return ci, 0.0
        tmp_p = out_p.with_suffix(".tmp.mp4")
        if tmp_p.exists():
            tmp_p.unlink()
        ct0 = time.time()
        env = dict(os.environ)
        env["TMPDIR"] = "/tmp"
        res = subprocess.run([
            BLENDER, "-b", "-P", str(wrapper), "--",
            "--scene", str(frozen_path),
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

    concat_txt = chunks_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{ch[3].resolve()}'" for ch in chunks) + "\n", encoding="utf-8")
    raw_full = chunks_dir / "blender_raw_full.mp4"
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_full),
    ], check=True)

    bw_expr = build_between_expr(plan, BW_CUTS)
    scope_expr = build_between_expr(plan, SCOPE_CUTS)
    sub_filter = f"subtitles='{ffmpeg_filter_path(ass_path)}'"

    # Composite monochrome viewfinder/reaction tint + sniper scope reticle + 1080x1920 letterbox + karaoke ASS
    filter_complex = (
        f"[0:v]hue=s=0:enable='{bw_expr}'[v_bw];"
        f"[v_bw][2:v]overlay=0:0:enable='{scope_expr}'[v_scope];"
        f"[v_scope]pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,{sub_filter},fps={out_fps}[vout]"
    )

    out_video.parent.mkdir(parents=True, exist_ok=True)
    print(f"Muxing final 1080x1920 {out_fps}fps video with B&W viewfinder, sniper reticle, original audio & karaoke captions -> {out_video}", flush=True)
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-i", str(raw_full),
        "-i", str(audio_src),
        "-i", str(RETICLE_PATH),
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "1:a:0",
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(out_video),
    ], check=True)

    # Copy to root output/final_video.mp4 per AGENTS.md
    shutil.copy2(out_video, ROOT / "output" / "final_video.mp4")

    # Extract standard inspection frames into both output/coward_teacher_roblox/inspection and output/inspection
    for insp_dir in [WORK_DIR / "inspection", ROOT / "output" / "inspection"]:
        insp_dir.mkdir(parents=True, exist_ok=True)
        for idx_i, frac in enumerate([0.05, 0.35, 0.72, 0.96], 1):
            ts = duration * frac
            subprocess.run([
                FFMPEG, "-y", "-loglevel", "error",
                "-ss", f"{ts:.2f}", "-i", str(out_video),
                "-frames:v", "1", str(insp_dir / f"frame-{idx_i}.png"),
            ], check=True)

    (WORK_DIR / "render_receipt.json").write_text(json.dumps({
        "cache_key": cache_key,
        "video_sha256": hashlib.sha256(out_video.read_bytes()).hexdigest(),
        "plan_sha256": original_plan_sha,
        "frozen_plan_path": str(frozen_path),
        "duration": duration,
        "render_fps": render_fps,
        "out_fps": out_fps,
        "samples": samples,
        "status": "rendered_awaiting_visual_review",
    }, indent=2), encoding="utf-8")
    print(f"ALL DONE in {(time.time() - t_start) / 60:.1f} min -> {out_video}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--render-fps", type=int, default=30)
    ap.add_argument("--out-fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=6)
    ap.add_argument("--chunk-seconds", type=float, default=22.5)
    args = ap.parse_args()

    if args.preview:
        render_preview_sheets(PLAN_PATH, WORK_DIR)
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
