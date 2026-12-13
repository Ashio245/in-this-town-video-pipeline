#!/usr/bin/env python3
"""Preview & parallel Blender EEVEE renderer for the GTA SA OG Loc Roblox remake."""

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
WORK_DIR = ROOT / "output" / "og_loc_roblox"
PLAN_PATH = WORK_DIR / "scene_plan.json"
ASS_PATH = WORK_DIR / "captions.ass"
SOURCE_REEL = ROOT / "input" / "fb_reel_3" / "source.mp4"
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
    code = """
import sys, os, math, bpy
sys.path.insert(0, __ROOT__)
sys.path.insert(0, __SCRIPTS__)
import render_blender as rb
import story_stage as ss

# 1. Enhance story_stage.build_stage with emissive/unlit support, sphere & point light nodes
def _enhanced_build_stage(f, prop, col, rot, xyz):
    animations = []

    def node(d, parent=None):
        g = f.empty(d['id'], d.get('position', [0, 0, 0]), parent, col)
        scale = d.get('scale', [1, 1, 1])
        if isinstance(scale, (float, int)):
            scale = [scale] * 3
        g.scale = (scale[0], scale[2], scale[1])
        rot(g, *d.get('rotation', [0, 0, 0]))
        shape = d.get('shape', 'group')
        color = d.get('color', '#e8b97b')
        size = d.get('size', [1, 1, 1])
        alpha = float(d.get('alpha', 1.0))
        unlit = bool(d.get('unlit', False))
        emission = float(d.get('emission', 0.0))
        mat = f.assets.get_std_mat(color, alpha=alpha, unlit=unlit, emission_strength=emission) if (unlit or emission > 0.0) else color

        if shape == 'box':
            f.box(d['id'] + '-mesh', size, mat, (0, 0, 0), g, col, cast=(not unlit and alpha > 0.5), alpha=alpha)
        elif shape == 'cylinder':
            f.cylinder(d['id'] + '-mesh', size[0] / 2.0, size[0] / 2.0, size[1], mat, (0, 0, 0), g, col, 18)
        elif shape == 'sphere':
            m_obj = f.assets.get_std_mat(color, alpha=alpha, unlit=unlit, emission_strength=emission)
            rad = (size[0] / 2.0, size[1] / 2.0, size[2] / 2.0)
            f.mesh_obj(d['id'] + '-mesh', f.assets.meshes['sphere'], m_obj, (0, 0, 0), scale=rad, parent=g, col=col, cast_shadow=(not unlit))
        elif shape == 'light':
            ldata = bpy.data.lights.new(d['id'] + '-pt', type='POINT')
            ldata.energy = float(d.get('energy', 180.0))
            ldata.color = rb.hex_to_rgba(color)[:3]
            ldata.shadow_soft_size = float(d.get('radius', 0.6))
            ldata.use_shadow = False
            lobj = bpy.data.objects.new(d['id'] + '-pt', ldata)
            col.objects.link(lobj)
            lobj.parent = g
            lobj.location = (0, 0, 0)
        elif shape == 'sign':
            f.box(d['id'] + '-back', [size[0], size[1], 0.08], '#172033', (0, 0, -0.06), g, col)
            material = f.assets.get_tex_mat(d['image_path'], transparent=False, unlit=True) if d.get('image_path') else f.assets.get_sign_mat(
                d.get('text', ''), d.get('subtext', ''), d.get('bg', '#234766'), d.get('border', '#ffe29b'))
            f.plane(d['id'] + '-text', size[0], size[1], material, (0, 0, 0), g, col)
        elif shape == 'wedge':
            w, h, depth = size
            verts = [xyz(x, y, z) for z in (-depth / 2, depth / 2) for x, y in ((-w / 2, 0), (w / 2, 0), (0, h))]
            mesh = bpy.data.meshes.new(d['id'] + '-folded-mesh')
            mesh.from_pydata(verts, [], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
            mesh.update()
            f.mesh_obj(d['id'] + '-mesh', mesh, f.assets.get_std_mat(color), (0, 0, 0), (1, 1, 1), g, col)
        elif shape != 'group':
            raise ValueError('Unsupported story shape: ' + shape)
        animations.append(dict(kind='stage_node', obj=g, spec=d, seconds=prop['_scene_duration']))
        for child in d.get('children', []):
            node(child, g)

    for d in prop['nodes']:
        node(d)
    return animations

ss.build_stage = _enhanced_build_stage
rb.build_stage = _enhanced_build_stage

# 2. Enhance SceneBuilder.make_actor with GTA San Andreas Roblox accessories!
_orig_make_actor = rb.SceneBuilder.make_actor

def _gta_make_actor(self, spec: dict, col) -> dict:
    actor = _orig_make_actor(self, spec, col)
    root = actor['root']
    head = actor['head']
    left_arm = actor['leftArm']
    right_arm = actor['rightArm']
    left_leg = actor['leftLeg']
    right_leg = actor['rightLeg']

    # Hide default hair meshes when custom headwear is applied
    if spec.get('durag') or spec.get('beanieColor') or spec.get('bowlerHat'):
        for ch in list(head.children):
            if ch.name.startswith('hair'):
                ch.hide_render = True
                ch.hide_viewport = True

    # OG Loc's iconic black-and-white patterned tied bandana / durag!
    if spec.get('durag'):
        self.cylinder('durag-cap', 0.76, 0.76, 0.44, '#18181b', (0, 0.56, 0.0), head, col, 24)
        self.cylinder('durag-crown', 0.64, 0.76, 0.16, '#18181b', (0, 0.82, 0.0), head, col, 24)
        # Crisp white paisley/checker blocks all around the bandana headband!
        for i in range(12):
            ang = (2.0 * math.pi * i) / 12.0
            rx = math.sin(ang) * 0.77
            rz = math.cos(ang) * 0.77
            pat_col = '#f8fafc' if i % 2 == 0 else '#cbd5e1'
            p = self.box(f'durag-pat-{i}', [0.22, 0.18 if i % 2 == 0 else 0.12, 0.06], pat_col, (rx, 0.44 + (i % 2) * 0.14, rz), head, col, cast=False, bevel=0.01)
            rb.set_three_rot(p, 0, ang, 0.35 if i % 2 == 0 else -0.25)
        # Tied bandana knot/ears on front-top!
        k1 = self.box('durag-knot-l', [0.22, 0.34, 0.18], '#f8fafc', (-0.14, 0.94, 0.38), head, col, bevel=0.02)
        rb.set_three_rot(k1, 0.25, 0.15, 0.42)
        k2 = self.box('durag-knot-r', [0.22, 0.34, 0.18], '#18181b', (0.14, 0.94, 0.38), head, col, bevel=0.02)
        rb.set_three_rot(k2, 0.25, -0.15, -0.42)

    # CJ's green Grove Street knit beanie!
    if spec.get('beanieColor'):
        bc = spec['beanieColor']
        bc_rib = rb.scale_hex(bc, 0.78)
        self.cylinder('beanie-cuff', 0.79, 0.79, 0.22, bc_rib, (0, 0.38, 0.0), head, col, 24)
        self.cylinder('beanie-dome', 0.76, 0.76, 0.36, bc, (0, 0.62, 0.0), head, col, 24)
        self.cylinder('beanie-top', 0.56, 0.76, 0.18, bc, (0, 0.84, 0.0), head, col, 24)

    # CJ's green Grove Street face bandana mask!
    if spec.get('bandanaMask'):
        mc = spec['bandanaMask']
        self.cylinder('mask-wrap', 0.765, 0.765, 0.44, mc, (0, -0.24, 0.0), head, col, 24)
        bib = self.box('mask-bib', [0.96, 0.42, 0.14], mc, (0, -0.50, 0.71), head, col, bevel=0.02)
        rb.set_three_rot(bib, -0.16, 0, 0)
        # Subtle light-green paisley dots on bandana
        for dx, dy in ((-0.24, -0.24), (0.0, -0.34), (0.24, -0.24), (-0.14, -0.46), (0.14, -0.46)):
            self.box('mask-dot', [0.09, 0.09, 0.04], '#86efac', (dx, dy, 0.78), head, col, cast=False, bevel=0.0)
        self.box('mask-knot', [0.30, 0.20, 0.18], mc, (0, -0.26, -0.78), head, col, bevel=0.02)

    # Big Smoke's classic black bowler hat!
    if spec.get('bowlerHat'):
        self.cylinder('bowler-brim', 1.04, 1.04, 0.10, '#14161a', (0, 0.68, 0.0), head, col, 24)
        self.cylinder('bowler-band', 0.74, 0.74, 0.14, '#15803d', (0, 0.78, 0.0), head, col, 24)
        self.cylinder('bowler-crown', 0.58, 0.73, 0.48, '#14161a', (0, 1.04, 0.0), head, col, 24)

    # Ryder's dark sunglasses!
    if spec.get('shades'):
        for sx in (-0.25, 0.25):
            self.box('shade-lens', [0.42, 0.24, 0.06], '#09090b', (sx, 0.10, 0.74), head, col, cast=False, bevel=0.01)
        self.box('shade-bridge', [0.14, 0.06, 0.06], '#18181b', (0, 0.14, 0.74), head, col, cast=False)

    # OG Loc's chunky metallic Gold Chain!
    if spec.get('goldChain'):
        gmat = self.assets.get_std_mat('#facc15', roughness=0.22, metalness=0.88)
        chain_pts = [
            (-0.36, 3.86, 0.43), (-0.30, 3.60, 0.45), (-0.18, 3.38, 0.46),
            (0.0, 3.30, 0.47), (0.18, 3.38, 0.46), (0.30, 3.60, 0.45), (0.36, 3.86, 0.43),
        ]
        for ci, (cx, cy, cz) in enumerate(chain_pts):
            self.box(f'gchain-{ci}', [0.16, 0.16, 0.10], gmat, (cx, cy, cz), root, col, cast=False, bevel=0.03)
        # Neck wrap sides
        self.box('gchain-sl', [0.10, 0.12, 0.86], gmat, (-0.38, 3.92, 0.0), root, col, cast=False, bevel=0.02)
        self.box('gchain-sr', [0.10, 0.12, 0.86], gmat, (0.38, 3.92, 0.0), root, col, cast=False, bevel=0.02)
        # Chunky medallion
        med = self.cylinder('gchain-med', 0.20, 0.20, 0.08, gmat, (0.0, 3.12, 0.48), root, col, 14)
        rb.set_three_rot(med, math.pi / 2, 0, 0)

    # CJ's silver chain + dog tag!
    if spec.get('silverChain'):
        smat = self.assets.get_std_mat('#e2e8f0', roughness=0.25, metalness=0.85)
        for ci, (cx, cy, cz) in enumerate([(-0.28, 3.82, 0.43), (-0.18, 3.45, 0.44), (0.0, 3.22, 0.45), (0.18, 3.45, 0.44), (0.28, 3.82, 0.43)]):
            self.box(f'schain-{ci}', [0.09, 0.26, 0.06], smat, (cx, cy, cz), root, col, cast=False, bevel=0.01)
        self.box('schain-tag', [0.16, 0.24, 0.05], smat, (0.0, 3.04, 0.46), root, col, cast=False, bevel=0.01)

    # CJ's bright neon green watch on left wrist (visible in key_33.5.png & key_35.5.png!)
    if spec.get('neonWatch'):
        wmat = self.assets.get_std_mat('#4ade80', roughness=0.30, emission_strength=0.6)
        self.box('neon-watch', [0.56, 0.16, 0.58], wmat, (0, -1.26, 0), left_arm, col, cast=False, bevel=0.02)

    # Sweet's white undershirt sleeve cuffs under green tee
    if spec.get('whiteUndershirt'):
        for arm in (left_arm, right_arm):
            self.box('undersleeve', [0.54, 0.16, 0.58], '#f8fafc', (0, -0.66, 0), arm, col, cast=False, bevel=0.02)

    # Boxer waistband & gold belt buckle (OG Loc's iconic sagging pants!)
    if spec.get('waistband'):
        self.box('waistband', [1.50, 0.22, 0.84], spec['waistband'], (0, 2.02, 0), root, col, cast=False, bevel=0.02)
    if spec.get('beltBuckle'):
        bmat = self.assets.get_std_mat(spec['beltBuckle'], roughness=0.25, metalness=0.85)
        self.box('belt-strap', [1.52, 0.16, 0.86], '#1c1917', (0, 1.84, 0), root, col, cast=False, bevel=0.01)
        self.box('belt-buckle', [0.34, 0.20, 0.08], bmat, (0, 1.84, 0.45), root, col, cast=False, bevel=0.01)

    # Crisp Roblox white sneakers!
    if spec.get('shoeColor'):
        scol = spec['shoeColor']
        for leg in (left_leg, right_leg):
            self.box('shoe-body', [0.62, 0.34, 0.82], scol, (0, -1.78, 0.10), leg, col, bevel=0.03)
            self.box('shoe-sole', [0.64, 0.08, 0.84], '#cbd5e1', (0, -1.93, 0.10), leg, col, cast=False)

    # Seated mode inside cars: hide legs and lower upper body cleanly below car roof!
    if spec.get('seated'):
        for leg in (left_leg, right_leg):
            rb.set_hidden_recursive(leg, True)
        # Shift torso, head, arms, and any root-attached props down into the car seat
        seat_drop = float(spec.get('seatDrop', 0.68))
        for ch in list(root.children):
            if ch not in (left_leg, right_leg):
                ch.location.z -= seat_drop

    return actor

rb.SceneBuilder.make_actor = _gta_make_actor

# 3. Fast crisp EEVEE settings (with subtle Bloom for night streetlamps/headlights!)
_orig_setup = rb.setup_world_and_lights
def _patched_setup():
    cam, world, sun, fill, rim = _orig_setup()
    sc = bpy.context.scene
    sc.eevee.use_raytracing = False
    sc.eevee.use_shadows = True
    cam.data.dof.use_dof = False
    sc.view_settings.exposure = 0.35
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
"""
    code = code.replace("__ROOT__", repr(str(ROOT))).replace("__SCRIPTS__", repr(str(ROOT / "scripts")))
    wrapper_path.write_text(code, encoding="utf-8")


def render_preview(plan_path: Path, out_dir: Path) -> None:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    tex_dir = out_dir / "tex"
    build_tex(plan_path, tex_dir)
    prev_dir = out_dir / "preview_stills"
    prev_dir.mkdir(parents=True, exist_ok=True)
    wrapper = out_dir / "_wrapper.py"
    write_wrapper(wrapper)

    times = []
    chosen = []
    for sc in plan["scenes"]:
        frac = 0.50
        if "steps_flex" in sc["label"]:
            frac = 0.32
        elif "slams_door" in sc["label"]:
            frac = 0.35
        elif "dap_up" in sc["label"]:
            frac = 0.36
        elif "blowup" in sc["label"]:
            frac = 0.48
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
        im = Image.open(p).convert("RGB").resize((324, 576), Image.Resampling.LANCZOS)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 324, 34], fill=(15, 23, 42))
        dr.text((8, 8), f"{t:04.1f}s {lbl[:26]}", fill=(253, 224, 71))
        imgs.append(im)

    cols = 5
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 324, rows * 576), (10, 15, 25))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * 324, (i // cols) * 576))
    sheet_path = out_dir / "preview_contact_sheet.png"
    sheet.save(sheet_path)
    print(f"Saved {len(imgs)}-scene preview sheet -> {sheet_path}")


def ffmpeg_filter_path(p: Path) -> str:
    return str(p).replace("\\", "/").replace(":", "\\:").replace("'", "'\\''")


def render_full(workers: int = 2, fps: int = 30, samples: int = 4) -> None:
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

    # Extract 6 inspection frames across key moments into WORK_DIR/inspection
    insp_dir = WORK_DIR / "inspection"
    insp_dir.mkdir(parents=True, exist_ok=True)
    for i, ts in enumerate([1.8, 5.2, 19.5, 23.3, 33.5, 36.2, 39.0], 1):
        subprocess.run([
            FFMPEG, "-y", "-loglevel", "error",
            "-ss", f"{ts:.2f}", "-i", str(out_video),
            "-frames:v", "1", str(insp_dir / f"frame-{i}.png"),
        ], check=True)

    print(f"DONE in {(time.time() - t0):.1f}s -> {out_video}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=4)
    args = ap.parse_args()
    if args.preview:
        render_preview(PLAN_PATH, WORK_DIR)
    else:
        render_full(workers=args.workers, fps=args.fps, samples=args.samples)


if __name__ == "__main__":
    main()
