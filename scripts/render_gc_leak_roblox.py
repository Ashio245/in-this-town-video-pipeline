#!/usr/bin/env python3
"""Parallel Blender 5.3 EEVEE renderer & source-paired previewer for the 25.194s
'POV: na leak yung gc niyo...' Roblox 3D replication."""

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
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = ROOT / "output" / "gc_leak_roblox"
PLAN_PATH = WORK_DIR / "scene_plan.json"
TRACK_PATH = WORK_DIR / "face_track.json"
OVERLAY_PATH = WORK_DIR / "assets" / "meme_frame_overlay.png"
SANDO_TEX = WORK_DIR / "assets" / "floral_sando.png"
WALL_TEX = WORK_DIR / "assets" / "concrete_wall.png"
SOURCE_REEL = ROOT / "input" / "fb_reel_4" / "reel.mp4"

BLENDER = "/opt/homebrew/bin/blender"
FFMPEG_CANDIDATES = [
    "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg",
    "/opt/homebrew/bin/ffmpeg",
    "ffmpeg",
]
FFMPEG = next((p for p in FFMPEG_CANDIDATES if Path(p).exists()), "ffmpeg")

INNER_X = 301
INNER_Y = 868
INNER_W = 764
INNER_H = 624
FPS = 30


BLENDER_SCENE_SCRIPT = r'''
import bpy
import json
import math
import sys
from pathlib import Path

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
opts = {}
i = 0
while i < len(args):
    if args[i].startswith("--"):
        opts[args[i][2:]] = args[i + 1]
        i += 2
    else:
        i += 1

track_path = Path(opts["track"])
sando_tex = Path(opts["sando-tex"])
wall_tex = Path(opts["wall-tex"])
mode = opts.get("mode", "video")
samples = int(opts.get("samples", "8"))

face_track = json.loads(track_path.read_text(encoding="utf-8"))

# Reset scene cleanly
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = samples
scene.eevee.use_raytracing = False
scene.eevee.use_shadows = True
scene.render.resolution_x = int(opts.get("width", "764"))
scene.render.resolution_y = int(opts.get("height", "624"))
scene.render.resolution_percentage = int(opts.get("scale", "100"))
scene.render.fps = 30
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.05

# Dark bedroom world fill
world = bpy.data.worlds.new("BedroomWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.08, 0.10, 0.11, 1.0)
    bg.inputs[1].default_value = 0.45


def hex_rgba(h: str):
    h = h.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    # sRGB to linear
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)


def make_mat(name: str, color_hex: str, roughness: float = 0.55, metallic: float = 0.0, specular: float = 0.35, unlit: bool = False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if unlit:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = hex_rgba(color_hex)
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = hex_rgba(color_hex)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_tex_mat(name: str, img_path: Path, roughness: float = 0.72):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_box(name, size, loc, mat, parent=None, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def add_cyl(name, r, h, loc, mat, parent=None, rot=(0, 0, 0), verts=48, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 4
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def add_sphere(name, r, loc, mat, parent=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=r, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj


# Materials (Blender native Z-up, camera looks along +Y from negative Y)
m_skin = make_mat("Skin", "#c99472", roughness=0.58, specular=0.28)
m_skin_shade = make_mat("SkinShade", "#b47d5c", roughness=0.62, specular=0.22)
m_skin_lid = make_mat("SkinLid", "#bc8665", roughness=0.58, specular=0.24)
m_hair = make_mat("Hair", "#1d1a18", roughness=0.80, specular=0.12)
m_brow = make_mat("Brow", "#1a1614", roughness=0.75, specular=0.10)
m_sclera = make_mat("Sclera", "#f7f8fa", roughness=0.18, specular=0.75)
m_iris = make_mat("Iris", "#1e1510", roughness=0.12, specular=0.85)
m_pupil = make_mat("Pupil", "#070606", roughness=0.08, specular=0.90)
m_glint = make_mat("Glint", "#ffffff", unlit=True)
m_mouth_bg = make_mat("MouthBG", "#261213", roughness=0.85)
m_teeth = make_mat("Teeth", "#f5f4f0", roughness=0.22, specular=0.50)
m_tongue = make_mat("Tongue", "#b85c62", roughness=0.45)
m_lip = make_mat("Lip", "#9f6452", roughness=0.52)
m_silver = make_mat("Silver", "#dce3ea", roughness=0.18, metallic=0.95)
m_sando = make_tex_mat("FloralSando", sando_tex, roughness=0.78)
m_wall = make_tex_mat("ConcreteWall", wall_tex, roughness=0.88)
m_dark_room = make_mat("DarkRoom", "#1d2226", roughness=0.90)
m_chair = make_mat("DarkChair", "#13161a", roughness=0.75)

# ---------------------------------------------------------------------------
# Dim Filipino Concrete Bedroom Background (matches f_006.jpg / f_024.jpg)
# ---------------------------------------------------------------------------
# Concrete plaster wall on left/center behind character (+Y is behind character)
add_box("BackWallLeft", (5.4, 0.3, 6.0), (-0.75, 2.35, 1.3), m_wall)
# Dark doorway / shadow recess on right side of frame (+X)
add_box("BackWallDoorway", (3.2, 0.3, 6.0), (2.75, 2.75, 1.3), m_dark_room)
add_box("DoorFrameEdge", (0.25, 0.45, 6.0), (1.92, 2.30, 1.3), m_dark_room)
# Dark bed / chair backrest silhouette in lower-right background (matches f_024.jpg!)
add_cyl("BgChairBack", 0.52, 0.45, (1.42, 1.80, 0.15), m_chair, rot=(math.pi / 2, 0, 0.25))
add_box("BgCeiling", (10.0, 8.0, 0.3), (0.0, 1.0, 3.8), m_dark_room)

# ---------------------------------------------------------------------------
# Articulated 3D Blocky Roblox Rant Character
# ---------------------------------------------------------------------------
body_root = bpy.data.objects.new("BodyRoot", None)
scene.collection.objects.link(body_root)
body_root.location = (0.0, 0.0, 0.0)

# Boxy Roblox torso (bare tan upper chest/collarbone + floral sando tank top!)
add_box("TorsoBareChest", (1.66, 0.86, 1.55), (0.0, 0.0, -0.58), m_skin, parent=body_root, bevel=0.05)
# Floral sleeveless sando lower chest & thick tank straps over shoulders!
add_box("SandoChestLower", (1.70, 0.90, 1.08), (0.0, 0.0, -0.92), m_sando, parent=body_root, bevel=0.04)
add_box("SandoStrapL", (0.44, 0.92, 0.72), (-0.64, 0.0, -0.14), m_sando, parent=body_root, bevel=0.03)
add_box("SandoStrapR", (0.44, 0.92, 0.72), (0.64, 0.0, -0.14), m_sando, parent=body_root, bevel=0.03)
# Bare Roblox blocky arms / shoulders on both sides
arm_l = add_box("ArmL", (0.64, 0.72, 1.65), (-1.18, 0.02, -0.58), m_skin, parent=body_root, rot=(0.06, 0.08, 0.0), bevel=0.05)
arm_r = add_box("ArmR", (0.64, 0.72, 1.65), (1.18, 0.02, -0.58), m_skin, parent=body_root, rot=(0.06, -0.08, 0.0), bevel=0.05)
# Roblox neck
add_cyl("Neck", 0.34, 0.44, (0.0, 0.0, 0.32), m_skin_shade, parent=body_root, verts=28)

# Articulated Roblox Head Pivot
head_root = bpy.data.objects.new("HeadRoot", None)
scene.collection.objects.link(head_root)
head_root.parent = body_root
head_root.location = (0.0, 0.0, 0.48)

# Classic beveled cylindrical Roblox head (centered at z=0.68 above head_root)
HEAD_Z = 0.68
HEAD_R = 0.66
add_cyl("HeadCyl", HEAD_R, 1.28, (0.0, 0.0, HEAD_Z), m_skin, parent=head_root, verts=48, bevel=0.14)
# Close-cropped buzzcut dark hair cap hugging upper scalp & temples
add_cyl("BuzzHairTop", HEAD_R + 0.015, 0.32, (0.0, 0.02, HEAD_Z + 0.50), m_hair, parent=head_root, verts=48, bevel=0.08)
add_box("BuzzTempleL", (0.12, 0.46, 0.46), (-HEAD_R + 0.02, 0.08, HEAD_Z + 0.30), m_hair, parent=head_root, bevel=0.03)
add_box("BuzzTempleR", (0.12, 0.46, 0.46), (HEAD_R - 0.02, 0.08, HEAD_Z + 0.30), m_hair, parent=head_root, bevel=0.03)
# Blocky stylized ears sticking out slightly on left & right (-X is viewer's LEFT!)
add_box("EarL", (0.18, 0.22, 0.38), (-HEAD_R - 0.04, 0.02, HEAD_Z + 0.02), m_skin_shade, parent=head_root, rot=(0, -0.18, 0.12), bevel=0.05)
add_box("EarR", (0.18, 0.22, 0.38), (HEAD_R + 0.04, 0.02, HEAD_Z + 0.02), m_skin_shade, parent=head_root, rot=(0, 0.18, -0.12), bevel=0.05)
# Signature silver stud/hoop earring on viewer's LEFT ear (-X)!
add_sphere("EarringL", 0.052, (-HEAD_R - 0.08, -0.02, HEAD_Z - 0.16), m_silver, parent=head_root)

# Subtle sleek Roblox nose accent on front face (-Y faces camera!)
add_box("NoseBridge", (0.10, 0.05, 0.18), (0.0, -HEAD_R - 0.005, HEAD_Z - 0.04), m_skin_shade, parent=head_root, bevel=0.02)

# Articulated 3D Eyes (Left = -X, Right = +X)
eyes = {}
brows = {}
for side, sx in (("L", -1), ("R", 1)):
    eye_pivot = bpy.data.objects.new(f"EyePivot_{side}", None)
    scene.collection.objects.link(eye_pivot)
    eye_pivot.parent = head_root
    eye_pivot.location = (sx * 0.25, -HEAD_R + 0.03, HEAD_Z + 0.16)
    eye_pivot.rotation_euler = (0.0, 0.0, -sx * 0.22)

    sclera = add_sphere(f"Sclera_{side}", 0.138, (0.0, -0.02, 0.0), m_sclera, parent=eye_pivot, scale=(1.16, 0.36, 0.90))
    iris = add_sphere(f"Iris_{side}", 0.082, (0.0, -0.068, 0.0), m_iris, parent=eye_pivot, scale=(1.0, 0.28, 1.0))
    pupil = add_sphere(f"Pupil_{side}", 0.046, (0.0, -0.088, 0.0), m_pupil, parent=eye_pivot, scale=(1.0, 0.24, 1.0))
    glint = add_sphere(f"Glint_{side}", 0.022, (sx * 0.026, -0.098, 0.030), m_glint, parent=eye_pivot, scale=(1.0, 0.4, 1.0))
    # Thin sleek eyelid flap that stays hidden unless blinking (zero blocky cheek/forehead bars!)
    lid_top = add_box(f"LidTop_{side}", (0.34, 0.06, 0.28), (0.0, -0.085, 0.0), m_skin_lid, parent=eye_pivot, bevel=0.02)
    lid_line = add_box(f"LidLine_{side}", (0.33, 0.04, 0.028), (0.0, -0.105, -0.02), m_brow, parent=eye_pivot, bevel=0.01)

    brow = add_box(f"Brow_{side}", (0.36, 0.06, 0.068), (sx * 0.25, -HEAD_R - 0.035, HEAD_Z + 0.37), m_brow, parent=head_root, rot=(0.0, 0.0, -sx * 0.22), bevel=0.018)
    eyes[side] = (eye_pivot, sclera, iris, pupil, glint, lid_top, lid_line)
    brows[side] = brow

# Articulated 3D Audio-Synced Mouth (positioned cleanly above POV text!)
mouth_root = bpy.data.objects.new("MouthRoot", None)
scene.collection.objects.link(mouth_root)
mouth_root.parent = head_root
mouth_root.location = (0.0, -HEAD_R + 0.02, HEAD_Z - 0.30)

mouth_rim = add_box("MouthRim", (0.42, 0.08, 0.19), (0.0, -0.01, 0.0), m_lip, parent=mouth_root, bevel=0.035)
mouth_cav = add_box("MouthCav", (0.35, 0.10, 0.15), (0.0, -0.03, 0.0), m_mouth_bg, parent=mouth_root, bevel=0.02)
mouth_teeth = add_box("MouthTeeth", (0.31, 0.05, 0.052), (0.0, -0.052, 0.050), m_teeth, parent=mouth_root, bevel=0.01)
mouth_tongue = add_box("MouthTongue", (0.23, 0.05, 0.052), (0.0, -0.050, -0.045), m_tongue, parent=mouth_root, bevel=0.02)

# ---------------------------------------------------------------------------
# Camera & Dim Bedroom Selfie Lighting
# ---------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("SelfieCam")
cam_data.lens = 38.0
cam_obj = bpy.data.objects.new("SelfieCam", cam_data)
scene.collection.objects.link(cam_obj)
cam_obj.location = (0.0, -2.42, 0.88)
cam_obj.rotation_euler = (math.pi / 2 + 0.03, 0.0, 0.0)
scene.camera = cam_obj

# Front warm smartphone selfie key light
key_d = bpy.data.lights.new("PhoneKey", type="AREA")
key_d.energy = 125.0
key_d.size = 1.9
key_d.color = (1.0, 0.93, 0.87)
key_o = bpy.data.objects.new("PhoneKey", key_d)
scene.collection.objects.link(key_o)
key_o.location = (-0.50, -2.6, 1.85)
key_o.rotation_euler = (math.radians(62), 0.0, math.radians(-12))

# Cool overhead bedroom tube fill lighting concrete left wall cleanly
fill_d = bpy.data.lights.new("RoomFill", type="AREA")
fill_d.energy = 95.0
fill_d.size = 3.2
fill_d.color = (0.82, 0.92, 1.0)
fill_o = bpy.data.objects.new("RoomFill", fill_d)
scene.collection.objects.link(fill_o)
fill_o.location = (-1.6, 0.4, 2.5)
fill_o.rotation_euler = (math.radians(52), 0.0, math.radians(-18))

# Subtle rim light separating buzzcut head from dark doorway
rim_d = bpy.data.lights.new("RimLight", type="POINT")
rim_d.energy = 42.0
rim_d.color = (0.82, 0.90, 0.96)
rim_o = bpy.data.objects.new("RimLight", rim_d)
scene.collection.objects.link(rim_o)
rim_o.location = (-1.6, 1.1, 2.2)


def apply_frame(f_idx: int) -> None:
    f_idx = max(0, min(len(face_track) - 1, f_idx))
    d = face_track[f_idx]
    t = d["t"]
    mouth = d["mouth"]
    eye_wide = d["eye_wide"]
    brow_angry = d["brow_angry"]
    blink = d["blink"]
    pitch = d["pitch"]
    yaw = d["yaw"]
    roll = d["roll"]
    lean_z = d["lean_z"]

    # Torso lean-in toward selfie camera & subtle passionate breathing sway
    body_root.location = (math.sin(t * 1.9) * 0.03, -lean_z * 0.28, math.sin(t * 3.8) * 0.012)
    body_root.rotation_euler = (pitch * 0.25, roll * 0.30, yaw * 0.30)
    arm_l.rotation_euler = (0.06 + mouth * 0.06, 0.08 + math.sin(t * 4.5) * 0.03, 0.0)
    arm_r.rotation_euler = (0.06 + mouth * 0.06, -0.08 - math.sin(t * 4.5) * 0.03, 0.0)

    # Expressive head motion
    head_root.rotation_euler = (pitch, roll, yaw)

    # Eyes: clean Roblox bug-eye widening + snappy blinks (hidden lids when open!)
    for side, sx in (("L", -1), ("R", 1)):
        eye_pivot, sclera, iris, pupil, glint, lid_top, lid_line = eyes[side]
        # Sclera pops HUGE vertically when eye_wide peaks (the viral bug-eye stare!)
        sclera.scale = (1.0 + 0.14 * eye_wide, 1.0, 0.88 + 0.52 * eye_wide)
        iris.location = (-yaw * 0.05, -0.068, -pitch * 0.04)
        pupil.location = (-yaw * 0.05, -0.088, -pitch * 0.04)
        glint.location = (sx * 0.026 - yaw * 0.04, -0.098, 0.030 - pitch * 0.03)

        # Show clean closed eyelid only during actual blink!
        is_blinking = blink > 0.22
        lid_top.hide_render = not is_blinking
        lid_line.hide_render = not is_blinking
        sclera.hide_render = blink > 0.55
        iris.hide_render = blink > 0.45
        pupil.hide_render = blink > 0.45
        glint.hide_render = blink > 0.45
        lid_top.scale = (1.0, 1.0, max(0.15, blink))

        # Crisp visible dark eyebrows: shoot up high for bug-eyes, angle sharply down-inward for angry shouting!
        brow = brows[side]
        brow_z = HEAD_Z + 0.355 + 0.090 * eye_wide - 0.065 * brow_angry
        brow.location.z = brow_z
        brow.rotation_euler = (0.0, -sx * (0.28 * brow_angry - 0.16 * eye_wide), -sx * 0.22)

    # 3D Audio-synced Mouth: closed lip line when silent -> wide open shouting mouth on loud speech!
    m_h = 0.16 + 1.55 * mouth
    m_w = 0.90 + 0.30 * mouth
    mouth_rim.scale = (m_w, 1.0, m_h)
    mouth_cav.scale = (m_w, 1.0, max(0.05, 0.08 + 1.58 * mouth))
    # Show upper teeth & tongue clearly once mouth opens > 0.18
    show_inner = mouth > 0.16
    mouth_teeth.hide_render = not show_inner
    mouth_tongue.hide_render = not (mouth > 0.28)
    mouth_teeth.location.z = 0.03 + 0.075 * mouth
    mouth_tongue.location.z = -0.02 - 0.065 * mouth


if mode == "stills":
    times = [float(x) for x in opts["times"].split(",")]
    out_prefix = Path(opts["out-prefix"])
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    for t_val in times:
        f_idx = round(t_val * 30.0)
        apply_frame(f_idx)
        scene.render.filepath = f"{out_prefix}-{t_val:.2f}.png"
        bpy.ops.render.render(write_still=True)
else:
    f_start = int(opts["f-start"])
    f_end = int(opts["f-end"])
    out_mp4 = Path(opts["output"])
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    scene.frame_start = f_start
    scene.frame_end = f_end
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.ffmpeg_preset = "REALTIME"
    scene.render.filepath = str(out_mp4)

    def on_frame(sc):
        apply_frame(sc.frame_current)

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(on_frame)
    apply_frame(f_start)
    bpy.ops.render.render(animation=True)
'''


def write_blender_script(path: Path) -> None:
    path.write_text(BLENDER_SCENE_SCRIPT, encoding="utf-8")


def composite_still(inner_png: Path, out_png: Path) -> None:
    canvas = Image.new("RGBA", (1080, 1920), (255, 255, 255, 255))
    inner = Image.open(inner_png).convert("RGBA").resize((INNER_W, INNER_H), Image.Resampling.LANCZOS)
    canvas.paste(inner, (INNER_X, INNER_Y))
    ov = Image.open(OVERLAY_PATH).convert("RGBA")
    out = Image.alpha_composite(canvas, ov).convert("RGB")
    out.save(out_png)


def render_preview() -> Path:
    script_p = WORK_DIR / "_blender_gc_leak.py"
    write_blender_script(script_p)
    prev_dir = WORK_DIR / "preview_stills"
    prev_dir.mkdir(parents=True, exist_ok=True)

    times = [0.50, 1.50, 3.00, 4.20, 6.00, 8.80, 12.00, 14.50, 16.50, 18.00, 22.00, 24.20]
    t_arg = ",".join(f"{t:.2f}" for t in times)
    print(f"Rendering {len(times)} paired preview keyframes...", flush=True)
    subprocess.run([
        BLENDER, "-b", "-P", str(script_p), "--",
        "--mode", "stills",
        "--track", str(TRACK_PATH),
        "--sando-tex", str(SANDO_TEX),
        "--wall-tex", str(WALL_TEX),
        "--times", t_arg,
        "--out-prefix", str(prev_dir / "inner"),
        "--width", str(INNER_W),
        "--height", str(INNER_H),
        "--samples", "6",
        "--scale", "75",
    ], cwd=ROOT, check=True)

    tw, th, hdr = 270, 480, 24
    pairs = []
    for t in times:
        comp_p = prev_dir / f"comp-{t:.2f}.png"
        composite_still(prev_dir / f"inner-{t:.2f}.png", comp_p)
        src_p = prev_dir / f"src-{t:.2f}.png"
        subprocess.run([
            FFMPEG, "-y", "-loglevel", "error",
            "-ss", f"{t:.2f}", "-i", str(SOURCE_REEL), "-frames:v", "1", str(src_p),
        ], check=True)
        im_s = Image.open(src_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        im_r = Image.open(comp_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        pair = Image.new("RGB", (tw * 2, th + hdr), (12, 16, 24))
        dr = ImageDraw.Draw(pair)
        dr.rectangle([0, 0, tw * 2, hdr], fill=(15, 23, 42))
        dr.text((8, 5), f"{t:05.2f}s  |  LEFT: SOURCE   RIGHT: ROBLOX 3D", fill=(253, 224, 71))
        pair.paste(im_s, (0, hdr))
        pair.paste(im_r, (tw, hdr))
        pairs.append(pair)

    cols = 3
    rows = (len(pairs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw * 2, rows * (th + hdr)), (10, 14, 22))
    for i, p in enumerate(pairs):
        sheet.paste(p, ((i % cols) * tw * 2, (i // cols) * (th + hdr)))
    sheet_p = WORK_DIR / "preview_pairs.jpg"
    sheet.save(sheet_p, quality=92)
    print(f"Saved paired preview sheet -> {sheet_p}", flush=True)
    return sheet_p


def render_full(workers: int = 3, samples: int = 8) -> Path:
    t0 = time.time()
    script_p = WORK_DIR / "_blender_gc_leak.py"
    write_blender_script(script_p)
    track = json.loads(TRACK_PATH.read_text(encoding="utf-8"))
    total_frames = len(track)

    digest = hashlib.sha256()
    for p in [script_p, TRACK_PATH, SANDO_TEX, WALL_TEX, OVERLAY_PATH]:
        digest.update(p.read_bytes())
    digest.update(json.dumps([INNER_W, INNER_H, FPS, samples]).encode())
    cache_dir = WORK_DIR / "render_cache" / digest.hexdigest()[:16]
    cache_dir.mkdir(parents=True, exist_ok=True)

    # Split 756 frames cleanly across 3 workers
    chunk_size = (total_frames + workers - 1) // workers
    chunks = []
    for ci in range(workers):
        fs = ci * chunk_size
        fe = min(total_frames - 1, (ci + 1) * chunk_size - 1)
        if fs <= fe:
            chunks.append((ci, fs, fe, cache_dir / f"chunk_{ci:02d}.mp4"))

    def run_chunk(item):
        ci, fs, fe, out_p = item
        if out_p.exists() and out_p.stat().st_size > 20_000:
            return ci, 0.0
        ct = time.time()
        tmp_p = out_p.with_suffix(".tmp.mp4")
        if tmp_p.exists():
            tmp_p.unlink()
        env = dict(os.environ)
        env["TMPDIR"] = "/tmp"
        res = subprocess.run([
            BLENDER, "-b", "-P", str(script_p), "--",
            "--mode", "video",
            "--track", str(TRACK_PATH),
            "--sando-tex", str(SANDO_TEX),
            "--wall-tex", str(WALL_TEX),
            "--f-start", str(fs),
            "--f-end", str(fe),
            "--width", str(INNER_W),
            "--height", str(INNER_H),
            "--samples", str(samples),
            "--output", str(tmp_p),
        ], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0 or not tmp_p.exists():
            raise RuntimeError(f"Chunk {ci} failed: {res.stderr[-400:]}")
        tmp_p.rename(out_p)
        return ci, time.time() - ct

    print(f"Rendering {total_frames} frames @ {FPS}fps ({INNER_W}x{INNER_H}, {samples} samples) across {len(chunks)} workers...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(run_chunk, ch) for ch in chunks]):
            ci, dt = fut.result()
            print(f"Chunk {ci} done in {dt:.1f}s", flush=True)

    concat_txt = cache_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{c[3].resolve()}'" for c in chunks) + "\n", encoding="utf-8")
    raw_inner = cache_dir / "inner_full.mp4"
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(raw_inner),
    ], check=True)

    out_video = WORK_DIR / "final_video.mp4"
    # Composite inner 764x624 3D Roblox render onto 1080x1920 white canvas underneath meme_frame_overlay.png!
    fc = (
        f"color=c=white:s=1080x1920:r={FPS}[bg];"
        f"[bg][0:v]overlay={INNER_X}:{INNER_Y}:shortest=1[with_inner];"
        f"[with_inner][2:v]overlay=0:0[vout]"
    )
    subprocess.run([
        FFMPEG, "-y", "-loglevel", "warning",
        "-i", str(raw_inner),
        "-i", str(SOURCE_REEL),
        "-i", str(OVERLAY_PATH),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "1:a:0",
        "-t", "25.194",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(out_video),
    ], check=True)

    shutil.copy2(out_video, ROOT / "output" / "final_video.mp4")

    for insp_dir in [WORK_DIR / "inspection", ROOT / "output" / "inspection"]:
        insp_dir.mkdir(parents=True, exist_ok=True)
        for idx, ts in enumerate([1.5, 4.2, 12.0, 22.0], 1):
            subprocess.run([
                FFMPEG, "-y", "-loglevel", "error",
                "-ss", f"{ts:.2f}", "-i", str(out_video),
                "-frames:v", "1", str(insp_dir / f"frame-{idx}.png"),
            ], check=True)

    print(f"ALL DONE in {(time.time() - t0):.1f}s -> {out_video}", flush=True)
    return out_video


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--samples", type=int, default=8)
    args = ap.parse_args()
    if args.preview:
        render_preview()
    else:
        render_full(workers=args.workers, samples=args.samples)


if __name__ == "__main__":
    main()
