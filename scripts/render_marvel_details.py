#!/usr/bin/env python3
"""Parallel Blender EEVEE renderer & previewer for the full 14m20s 30 Marvel Details Roblox video."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import hashlib
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = ROOT / "output" / "marvel_details_roblox"
PLAN_PATH = WORK_DIR / "scene_plan.json"
ASS_PATH = WORK_DIR / "captions.ass"
SOURCE_REEL = ROOT / "input" / "fb_reel_2" / "reel.mp4"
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
    rig_bytes=(ROOT/'scripts/marvel_source_rig.py').read_bytes()
    rig_dir=WORK_DIR/'render_inputs'/hashlib.sha256(rig_bytes).hexdigest()[:16]
    rig_dir.mkdir(parents=True,exist_ok=True)
    (rig_dir/'marvel_source_rig.py').write_bytes(rig_bytes)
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
    # Preserve the supplied 16:9 shot composition inside the required portrait
    # container. The final mux pads this full-width picture; it never crops it.
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 608
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = True
    cam.data.dof.use_dof = False
    # Keep the local EEVEE bloom compositor for source-matched energy effects.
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


def render_preview_sheet(plan_path: Path, out_dir: Path) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    scenes = plan["scenes"]
    wanted = [
        "d01_omnipotence_thor",
        "d02_stark_christmas",
        "d03_roman_xlvi",
        "d04_peter_sewing",
        "d06_cap_vs_loki",
        "d07_combined_laser_block",
        "d07_wanda_snaps_blade",
        "d09_iron_legion_launch",
        "d10_curving_web_save",
        "d12_loki_wormhole",
        "d13_kamartaj_shields",
        "d15_galaga_highscore",
        "d17_deadpool_wheelchair",
        "d18_kyln_lineup",
        "d20_four_cosmic_entities",
        "d26_sakaar_bilgesnipe",
        "d27_odin_throne_ravens",
        "d30_hotdog_thor_mjolnir",
    ]
    times, chosen = [], []
    for lbl in wanted:
        for sc in scenes:
            if sc.get("label") == lbl:
                t = round(sc["start"] + sc["duration"] * 0.52, 2)
                times.append(f"{t:.2f}")
                chosen.append((lbl, t))
                break

    tex_dir = out_dir / "tex"
    build_tex(plan_path, tex_dir)
    prev_dir = out_dir / "preview_stills"
    prev_dir.mkdir(parents=True, exist_ok=True)
    wrapper = out_dir / "_fast_wrapper.py"
    write_wrapper(wrapper)

    subprocess.run([
        BLENDER, "-b", "-P", str(wrapper), "--",
        "--scene", str(plan_path),
        "--tex-dir", str(tex_dir),
        "--times", ",".join(times),
        "--out-prefix", str(prev_dir / "shot"),
        "--samples", "2",
        "--preview-scale", "50",
    ], cwd=ROOT, check=True)

    from PIL import Image, ImageDraw
    imgs = []
    for lbl, t in chosen:
        im = Image.open(prev_dir / f"shot-{t:.2f}.png").convert("RGB").resize((360, 640), Image.Resampling.LANCZOS)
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
    render_fps: int = 30,
    out_fps: int = 30,
    samples: int = 8,
    chunk_seconds: float = 34.0,
) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    duration = float(plan["duration"])
    tex_dir = WORK_DIR / "tex"
    # A file's mere existence does not establish that its frames match this plan.
    # Key the cache to all renderer inputs and settings before reusing any chunk.
    digest = hashlib.sha256()
    for source in [plan_path, ROOT / 'scripts/render_blender.py', ROOT / 'scripts/story_stage.py', ROOT / 'scripts/marvel_source_rig.py', Path(__file__)]:
        digest.update(source.read_bytes())
    def images(value):
        if isinstance(value,dict):
            for k,v in value.items():
                if k=='image_path':yield Path(v)
                else:yield from images(v)
        elif isinstance(value,list):
            for v in value:yield from images(v)
    image_paths=sorted(set(images(plan)))
    for asset in image_paths:digest.update(asset.read_bytes())
    settings=json.dumps([render_fps,out_fps,samples,chunk_seconds]).encode()
    digest.update(settings)
    renderer_digest=hashlib.sha256(settings)
    for dep in [ROOT/'scripts/render_blender.py',ROOT/'scripts/story_stage.py',ROOT/'scripts/marvel_source_rig.py',ROOT/'scripts/render_blender_assets.py',Path(__file__)]:renderer_digest.update(dep.read_bytes())
    renderer_key=renderer_digest.hexdigest()
    original_plan=plan
    cache_key = digest.hexdigest()
    chunks_dir = WORK_DIR / "render_cache" / cache_key[:16]
    chunks_dir.mkdir(parents=True, exist_ok=True)
    original_plan_sha=hashlib.sha256(plan_path.read_bytes()).hexdigest()
    frozen_assets=chunks_dir/'assets';frozen_assets.mkdir(exist_ok=True)
    replacements={}
    for asset in image_paths:
        dest=frozen_assets/(hashlib.sha256(asset.read_bytes()).hexdigest()[:16]+asset.suffix);shutil.copy2(asset,dest);replacements[str(asset)]=str(dest)
    def freeze_assets(value):
        if isinstance(value,dict):return {k:(replacements[v] if k=='image_path' else freeze_assets(v)) for k,v in value.items()}
        if isinstance(value,list):return [freeze_assets(v) for v in value]
        return value
    frozen_path=chunks_dir/'scene_plan.json';frozen_path.write_text(json.dumps(freeze_assets(plan)))
    plan_path=frozen_path
    tex_dir=chunks_dir/'tex';build_tex(plan_path,tex_dir)
    wrapper = chunks_dir / "wrapper.py"
    write_wrapper(wrapper)

    total_frames = round(duration * render_fps)
    frames_per_chunk = max(render_fps, round(chunk_seconds * render_fps))
    chunks: list[tuple[int, float, float, Path]] = []
    idx, f0 = 0, 0
    while f0 < total_frames:
        f1 = min(total_frames, f0 + frames_per_chunk)
        st = f0 / float(render_fps)
        dur = (f1 - f0) / float(render_fps)
        subset=[scene for scene in original_plan['scenes'] if scene['start']<st+dur and scene['start']+scene['duration']>st]
        chunk_digest=hashlib.sha256(renderer_key.encode()+json.dumps([st,dur,subset],sort_keys=True).encode())
        for asset in sorted(set(images(subset))):chunk_digest.update(asset.read_bytes())
        shared_chunks=WORK_DIR/'render_cache'/'chunks';shared_chunks.mkdir(exist_ok=True)
        chunks.append((idx,st,dur,shared_chunks/(chunk_digest.hexdigest()[:24]+'.mp4')))
        idx += 1
        f0 = f1

    (chunks_dir/'chunk_manifest.json').write_text(json.dumps([{'index':i,'start':st,'duration':dur,'path':str(path)} for i,st,dur,path in chunks],indent=2))
    print(f"Full render plan: {duration:.2f}s ({total_frames} frames @ {render_fps}fps -> {out_fps}fps), {len(chunks)} chunks, {workers} workers, {samples} samples", flush=True)
    t_start = time.time()

    def run_chunk(item: tuple[int, float, float, Path]) -> tuple[int, float]:
        ci, st, dur, out_p = item
        if out_p.exists() and out_p.stat().st_size>20_000:
            probe=subprocess.run(['/opt/homebrew/bin/ffprobe','-v','error','-show_entries','format=duration:stream=width,height','-of','json',str(out_p)],capture_output=True,text=True)
            if probe.returncode==0:
                info=json.loads(probe.stdout);stream=info.get('streams',[{}])[0]
                if stream.get('width')==1080 and stream.get('height')==608 and abs(float(info['format']['duration'])-dur)<.05:return ci,0.0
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

    concat_txt = chunks_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{ch[3].resolve()}'" for ch in chunks) + "\n", encoding="utf-8")
    raw_full = chunks_dir / "blender_raw_full.mp4"
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_full),
    ], check=True)

    out_video.parent.mkdir(parents=True, exist_ok=True)
    sub_filter = f"subtitles='{ffmpeg_filter_path(ass_path)}'"
    print(f"Muxing final 1080x1920 {out_fps}fps video with original audio & captions -> {out_video}", flush=True)
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-i", str(raw_full),
        "-i", str(audio_src),
        "-vf", f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,{sub_filter},fps={out_fps}",
        "-map", "0:v:0", "-map", "1:a:0",
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(out_video),
    ], check=True)

    insp_dir = WORK_DIR / "inspection"
    insp_dir.mkdir(parents=True, exist_ok=True)
    for idx_i, frac in enumerate([0.04, 0.25, 0.50, 0.75, 0.97], 1):
        ts = duration * frac
        subprocess.run([
            FFMPEG, "-y", "-loglevel", "error",
            "-ss", f"{ts:.2f}", "-i", str(out_video),
            "-frames:v", "1", str(insp_dir / f"frame-{idx_i}.png"),
        ], check=True)
    (WORK_DIR/'render_receipt.json').write_text(json.dumps({
        'cache_key': cache_key, 'video_sha256': hashlib.sha256(out_video.read_bytes()).hexdigest(),
        'plan_sha256': original_plan_sha, 'frozen_plan_path': str(plan_path),
        'duration': duration, 'render_fps': render_fps, 'out_fps': out_fps,
        'samples': samples, 'status': 'rendered_awaiting_visual_review',
    }, indent=2))
    print(f"ALL DONE in {(time.time()-t_start)/60:.1f} min -> {out_video}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--render-fps", type=int, default=30)
    ap.add_argument("--out-fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--chunk-seconds", type=float, default=34.0)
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
