"""Blender 5.3 EEVEE Roblox-style recreation of Facebook reel 1CSwAb4Rtw (61.47s).
Driven by per-frame MediaPipe pose tracking and observed prop/camera choreography.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
import render_blender as rb

O = ROOT / "output/fb_1CSwAb4Rtw_roblox"
TEX = O / "tex"

parser = argparse.ArgumentParser()
parser.add_argument("--scene", default=str(O / "scene_plan.json"))
parser.add_argument("--times", default="", help="Comma-separated seconds for still previews")
parser.add_argument("--out-prefix", default=str(O / "preview"))
parser.add_argument("--start-frame", type=int, default=0)
parser.add_argument("--end-frame", type=int, default=1843)
parser.add_argument("--output", default=str(O / "part0.mp4"))
parser.add_argument("--samples", type=int, default=4)
parser.add_argument("--preview-scale", type=int, default=50)
opt = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

PLAN = json.loads(Path(opt.scene).read_text())
ROWS = PLAN["motion_capture"]["frames"]
FPS = float(PLAN["fps"])
N_FRAMES = len(ROWS)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def interp_keys(keys, t):
    if t <= keys[0][0]:
        return list(keys[0][1:])
    if t >= keys[-1][0]:
        return list(keys[-1][1:])
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            return [a[k] + (b[k] - a[k]) * u for k in range(1, len(a))]
    return list(keys[-1][1:])


def screen_to_b(nx, ny, depth=0.0):
    """Map normalized source screen (nx in 0..1, ny in 0..1 top-down) to Blender coords."""
    tx = (nx - 0.5) * 7.875
    ty = (1.0 - ny) * 14.0
    return rb.t2b_vec((tx, ty, depth))


def set_visible(obj, on):
    if obj.type == "MESH":
        obj.hide_render = not on
    for c in obj.children:
        set_visible(c, on)


def make_uv_disc_mesh(name, radius=1.0, dome=0.0, sides=36, rings=6):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    center = bm.verts.new((0.0, 0.0, dome))
    ring_verts = []
    for r_i in range(1, rings + 1):
        frac = r_i / rings
        rr = radius * frac
        zz = dome * math.cos(frac * math.pi * 0.5) if dome > 0 else 0.0
        rv = []
        for s_i in range(sides):
            ang = s_i * math.tau / sides
            rv.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz)))
        ring_verts.append(rv)

    def uv_of(v):
        return (0.5 + 0.5 * (v.co.x / max(1e-5, radius)), 0.5 + 0.5 * (v.co.y / max(1e-5, radius)))

    # Center fan
    for s_i in range(sides):
        v1 = ring_verts[0][s_i]
        v2 = ring_verts[0][(s_i + 1) % sides]
        f = bm.faces.new((center, v1, v2))
        f.smooth = True
        for loop in f.loops:
            loop[uv_layer].uv = uv_of(loop.vert)

    # Outer rings
    for r_i in range(rings - 1):
        r0 = ring_verts[r_i]
        r1 = ring_verts[r_i + 1]
        for s_i in range(sides):
            s_next = (s_i + 1) % sides
            f = bm.faces.new((r0[s_i], r1[s_i], r1[s_next], r0[s_next]))
            f.smooth = True
            for loop in f.loops:
                loop[uv_layer].uv = uv_of(loop.vert)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_hollow_rim_mesh(name, r_inner=0.92, r_outer=1.05, height=0.22, sides=36):
    """Hollow cylindrical pot rim ring so food inside the pot is 100% unobstructed."""
    bm = bmesh.new()
    top_in, top_out, bot_in, bot_out = [], [], [], []
    hz = height * 0.5
    for s in range(sides):
        ang = s * math.tau / sides
        ca, sa = math.cos(ang), math.sin(ang)
        top_in.append(bm.verts.new((r_inner * ca, r_inner * sa, hz)))
        top_out.append(bm.verts.new((r_outer * ca, r_outer * sa, hz)))
        bot_in.append(bm.verts.new((r_inner * ca, r_inner * sa, -hz)))
        bot_out.append(bm.verts.new((r_outer * ca, r_outer * sa, -hz)))
    for s in range(sides):
        sn = (s + 1) % sides
        for quad in [
            (top_in[s], top_out[s], top_out[sn], top_in[sn]),     # top lip
            (bot_out[s], bot_in[s], bot_in[sn], bot_out[sn]),     # bottom
            (top_out[s], bot_out[s], bot_out[sn], top_out[sn]),   # outer wall
            (bot_in[s], top_in[s], top_in[sn], bot_in[sn]),       # inner wall
        ]:
            f = bm.faces.new(quad)
            f.smooth = True
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_translucent_mat(name, color_hex="#edf2f6", alpha=0.42, roughness=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rgba = rb.hex_to_rgba(color_hex, 1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.75
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    return m


# ---------------------------------------------------------------------------
# Scene Initialization
# ---------------------------------------------------------------------------

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

sc = bpy.context.scene
assets = rb.AssetStore(TEX, sc.collection)
sb = rb.SceneBuilder(assets)
cam, world, sun, fill, rim = rb.setup_world_and_lights()

sc.eevee.use_raytracing = False
sc.compositing_node_group = None
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.eevee.taa_render_samples = opt.samples

# Crisp bright street-stall fluorescent lighting
world.node_tree.nodes["Background"].inputs["Color"].default_value = rb.hex_to_rgba("#aeb8c0")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
sun.data.energy = 1.45
sun.data.angle = math.radians(24)
fill.data.energy = 1.25
rim.data.energy = 110.0

cam.location = rb.t2b_vec((0.0, 7.0, 30.0))
target = rb.t2b_vec((0.0, 7.0, 0.0))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 14.0
cam.data.dof.use_dof = False

# Shared Materials
mat_metal_pot = assets.get_std_mat("#cfd6dc", roughness=0.28, metalness=0.76)
mat_metal_dark = assets.get_std_mat("#9aa3ab", roughness=0.35, metalness=0.70)
mat_metal_counter = assets.get_std_mat("#b7c0c7", roughness=0.34, metalness=0.62)
mat_wall_galv = assets.get_std_mat("#9099a0", roughness=0.52, metalness=0.28)
mat_lid_shiny = assets.get_std_mat("#d6dde2", roughness=0.24, metalness=0.80)
mat_plastic_sheet = make_translucent_mat("clear_plastic_sheet", "#f0f4f8", alpha=0.46, roughness=0.18)
mat_yellow_bowl = assets.get_std_mat("#f5c624", roughness=0.32, metalness=0.04)
mat_ladle = assets.get_std_mat("#dce3e8", roughness=0.20, metalness=0.88)
mat_black_dip = assets.get_std_mat("#020202", unlit=True)

mat_luffy = assets.get_tex_mat(str(TEX / "luffy_shirt.png"), transparent=False, unlit=False, roughness=0.72)
mat_stickers = assets.get_tex_mat(str(TEX / "wall_stickers.png"), transparent=True, unlit=False, roughness=0.55)
mat_chicharon = assets.get_tex_mat(str(TEX / "chicharon_tex.png"), transparent=False, unlit=False, roughness=0.75)
mat_taba = assets.get_tex_mat(str(TEX / "taba_tex.png"), transparent=False, unlit=False, roughness=0.32)
mat_broth = assets.get_tex_mat(str(TEX / "broth_tex.png"), transparent=False, unlit=False, roughness=0.14)
mat_rice = assets.get_tex_mat(str(TEX / "rice_tex.png"), transparent=False, unlit=False, roughness=0.85)
mat_eyes_neutral = assets.get_tex_mat(str(TEX / "eyes_neutral.png"), transparent=True, unlit=True)
mat_eyes_happy = assets.get_tex_mat(str(TEX / "eyes_happy.png"), transparent=True, unlit=True)
mat_mouth = assets.get_tex_mat(str(TEX / "mouth.png"), transparent=True, unlit=True)

# Reusable UV & hollow rim meshes
mesh_disc_flat = make_uv_disc_mesh("uv_disc_flat", radius=1.0, dome=0.0, sides=36, rings=5)
mesh_disc_rice = make_uv_disc_mesh("uv_disc_rice", radius=1.0, dome=0.44, sides=36, rings=8)
mesh_hollow_rim = make_hollow_rim_mesh("hollow_pot_rim", r_inner=0.92, r_outer=1.05, height=0.24, sides=36)

# Black dip overlay card right in front of camera
black_card = sb.box("black_dip_card", [12.0, 18.0, 0.05], mat_black_dip, (0.0, 7.0, 22.0), col=sc.collection, bevel=0.0)
black_card.hide_render = True


# ---------------------------------------------------------------------------
# Reusable Pot & Lid Builders
# ---------------------------------------------------------------------------

def build_pot_body(name, radius, height, parent, col):
    root = sb.empty(name, (0, 0, 0), parent, col)
    # Main brushed aluminum cylindrical body sits BELOW y = -0.14 so food at y = 0.0 is never covered!
    sb.cylinder(f"{name}_body", radius * 0.99, radius * 0.92, height, mat_metal_pot, (0, -height * 0.5 - 0.12, 0), root, col, sides=36)
    # Hollow rolled aluminum rim collar wrapping cleanly around the open food top
    sb.mesh_obj(f"{name}_rim", mesh_hollow_rim, mat_lid_shiny, pos=(0, -0.02, 0), scale=(radius, radius, 1.0), parent=root, col=col)
    # Two classic kaldero side handles
    for sgn in (-1.0, 1.0):
        hx = sgn * (radius * 1.08)
        sb.box(f"{name}_h_top_{sgn}", [0.24, 0.08, 0.40], mat_metal_pot, (hx, -0.24, 0), root, col, bevel=0.02)
        sb.box(f"{name}_h_bot_{sgn}", [0.24, 0.08, 0.40], mat_metal_pot, (hx, -0.48, 0), root, col, bevel=0.02)
        sb.box(f"{name}_h_out_{sgn}", [0.09, 0.34, 0.40], mat_lid_shiny, (hx + sgn * 0.13, -0.36, 0), root, col, bevel=0.02)
    return root


def build_domed_lid(name, radius, parent, col):
    lid = sb.empty(name, (0, 0, 0), parent, col)
    # Stepped shiny domed kaldero lid
    sb.cylinder(f"{name}_rim", radius * 1.04, radius * 1.06, 0.08, mat_lid_shiny, (0, 0.04, 0), lid, col, sides=36)
    sb.cylinder(f"{name}_tier1", radius * 0.86, radius * 1.01, 0.22, mat_lid_shiny, (0, 0.18, 0), lid, col, sides=36)
    sb.cylinder(f"{name}_tier2", radius * 0.56, radius * 0.86, 0.22, mat_lid_shiny, (0, 0.38, 0), lid, col, sides=36)
    sb.cylinder(f"{name}_cap", radius * 0.22, radius * 0.56, 0.14, mat_lid_shiny, (0, 0.54, 0), lid, col, sides=36)
    # Classic arched metal handle knob on top
    sb.box(f"{name}_knob_bar", [0.46, 0.09, 0.10], mat_metal_dark, (0, 0.72, 0), lid, col, bevel=0.02)
    for sgn in (-1.0, 1.0):
        sb.box(f"{name}_knob_leg_{sgn}", [0.08, 0.16, 0.10], mat_metal_dark, (sgn * 0.19, 0.64, 0), lid, col, bevel=0.015)
    return lid


# ---------------------------------------------------------------------------
# 1. VENDOR ROBLOX R15 RIG (Source-Tracked)
# ---------------------------------------------------------------------------

vendor_spec = dict(
    id="vendor",
    color="#2b202e",
    pants="#4b5340",
    skin="#c69876",
    hair="#18191b",
    hairStyle="short",
    robloxHead=True,
    shortSleeves=True,
    face="roblox_talk",
    position=[0, 0, 0],
)
vendor_actor = sb.make_actor(vendor_spec, sc.collection)
vendor_head = vendor_actor["head"]
vendor_head.parent = None

def _hide_orig(ob):
    if ob == vendor_head:
        return
    ob.hide_render = True
    for c in ob.children:
        _hide_orig(c)

for ch in vendor_actor["root"].children:
    _hide_orig(ch)

# Replace head face with crisp neutral/happy Roblox eyes + animated talking mouth
vendor_face_mesh = next(c for c in vendor_head.children if c.name.startswith("face"))
vendor_face_mesh.data = vendor_face_mesh.data.copy()
vendor_face_mesh.data.materials.clear()
vendor_face_mesh.data.materials.append(mat_eyes_neutral)

# High-fade cropped blocky haircut fitting snugly on the rounded classic Roblox cylinder head
sb.cylinder("vendor_hair_crown", 0.66, 0.69, 0.28, "#16171a", (0.0, 0.54, -0.02), vendor_head, sc.collection, sides=20)
for k in range(3):
    sb.box(
        f"vendor_hair_{k}",
        [0.34, 0.16, 0.42],
        "#16171a",
        (-0.30 + k * 0.30, 0.68, 0.08),
        vendor_head,
        sc.collection,
        bevel=0.05,
    )

vrig = {"head": vendor_head}
vrig["mouth"] = sb.plane("vendor_mouth", 0.36, 0.14, mat_mouth, (0.0, -0.25, 0.725), vendor_head, sc.collection, cast=False)

# Articulated chunky blocky R15 limbs (dark fiery sleeves + skin forearms + olive pants)
part_defs = [
    ("torso", 1.48, 0.78, "#2c1e2f"),
    ("neck", 0.50, 0.50, "#c69876"),
    ("upperL", 0.58, 0.56, "#b84522"),
    ("upperR", 0.58, 0.56, "#b84522"),
    ("foreL", 0.48, 0.48, "#c69876"),
    ("foreR", 0.48, 0.48, "#c69876"),
    ("handL", 0.50, 0.46, "#c69876"),
    ("handR", 0.50, 0.46, "#c69876"),
    ("thighL", 0.62, 0.60, "#4c5442"),
    ("thighR", 0.62, 0.60, "#4c5442"),
]
for pname, w, d, col_hex in part_defs:
    vrig[pname] = sb.box(f"v_{pname}", [w, 1.0, d], col_hex, col=sc.collection, bevel=0.06)

# Vibrant fiery anime graphic print panels on torso front & sleeves
sb.plane("shirt_front_art", 1.46, 0.98, mat_luffy, (0.0, 0.0, 0.405), vrig["torso"], sc.collection, cast=False)
sb.plane("shirt_back_art", 1.46, 0.98, mat_luffy, (0.0, 0.0, -0.405), vrig["torso"], sc.collection, cast=False)
# Sleeve flame color bands so arms immediately match the fiery purple/orange anime print
for s_side in ("upperL", "upperR"):
    sb.box(f"{s_side}_flame1", [0.60, 0.32, 0.58], "#79359e", (0, 0.24, 0), vrig[s_side], sc.collection, bevel=0.04)
    sb.box(f"{s_side}_flame2", [0.60, 0.28, 0.58], "#f29d22", (0, -0.18, 0), vrig[s_side], sc.collection, bevel=0.04)

# Olive-green diagonal crossbody sling bag strap trimmed flush inside torso!
sling_front = sb.box("olive_sling_front", [0.20, 1.24, 0.07], "#637844", (0.02, 0.00, 0.425), vrig["torso"], sc.collection, bevel=0.02)
rb.set_three_rot(sling_front, 0.0, 0.0, 0.72)
sling_buckle = sb.box("olive_sling_buckle", [0.24, 0.13, 0.10], "#242826", (-0.14, -0.10, 0.445), vrig["torso"], sc.collection, bevel=0.02)
rb.set_three_rot(sling_buckle, 0.0, 0.0, 0.72)
sling_back = sb.box("olive_sling_back", [0.20, 1.24, 0.07], "#556839", (0.02, 0.00, -0.425), vrig["torso"], sc.collection, bevel=0.02)
rb.set_three_rot(sling_back, 0.0, 0.0, -0.72)

# Raised blocky thumb attached to handR (only shown during closing thumbs-up 60.8-61.47s)
vrig["thumb_up"] = sb.box("vendor_thumb_up", [0.24, 0.52, 0.24], "#c69876", (0.18, 0.42, 0.0), vrig["handR"], sc.collection, bevel=0.05)
vrig["thumb_up"].hide_render = True

# Silver ring on vendor's right hand
sb.box("vendor_silver_ring", [0.53, 0.09, 0.49], "#e4e9ee", (0.0, -0.12, 0.0), vrig["handR"], sc.collection, bevel=0.015)

vendor_dynamic = list(vrig.values())


# ---------------------------------------------------------------------------
# 2. PHASE 1 STAGE: CHICHARON POT 0 + CLOSE-UP RINGED HAND (0.0 - 4.15s)
# ---------------------------------------------------------------------------

stage_p0 = sb.empty("stage_pot0", (0, 0, 0), col=sc.collection)
# Corner kitchen backdrop
sb.box("p0_wall_right", [9.0, 18.0, 0.3], "#d9dfe2", (2.8, 7.0, -4.5), stage_p0, sc.collection, bevel=0.02)
sb.box("p0_wall_left", [7.0, 18.0, 0.3], "#a9b3b9", (-3.2, 7.0, -4.6), stage_p0, sc.collection, bevel=0.02)
sb.box("p0_counter", [10.0, 7.0, 0.4], mat_metal_counter, (0.0, 2.2, -3.4), stage_p0, sc.collection, bevel=0.04)
# Overhead wooden shelf & fan silhouette visible at 3-4s
sb.box("p0_top_shelf", [3.6, 2.2, 0.6], "#ceb680", (-0.8, 12.6, -3.8), stage_p0, sc.collection, bevel=0.04)
sb.box("p0_shelf_inner", [3.2, 1.8, 0.5], "#4a4337", (-0.8, 12.6, -3.55), stage_p0, sc.collection, bevel=0.02)
# Pink wall-mounted mini fan / dispenser behind pot
sb.cylinder("p0_pink_dispenser", 0.38, 0.32, 0.55, "#e04892", (1.2, 10.6, -3.6), stage_p0, sc.collection, sides=18)
sb.cylinder("p0_pink_nozzle", 0.14, 0.14, 0.50, "#f2f2f2", (0.8, 10.5, -3.4), stage_p0, sc.collection, sides=14)
# Pink/white striped plastic bag & small white styrofoam cup on counter edge
sb.box("p0_bag", [1.7, 1.8, 1.2], "#e23d68", (-2.2, 6.2, -2.5), stage_p0, sc.collection, bevel=0.14)
for sx in (-0.5, 0.0, 0.5):
    sb.box(f"p0_bag_stripe_{sx}", [0.22, 1.82, 1.24], "#f4f4f2", (-2.2 + sx, 6.2, -2.5), stage_p0, sc.collection, bevel=0.04)
sb.cylinder("p0_cup", 0.36, 0.28, 0.72, "#ecebe6", (-2.4, 3.0, -1.0), stage_p0, sc.collection, sides=18)
sb.cylinder("p0_cup_coffee", 0.31, 0.31, 0.04, "#684222", (-2.4, 3.35, -1.0), stage_p0, sc.collection, sides=18)

# Pot 0 root (tilted toward camera so we look right down into the chicharon!)
pot0_root = sb.empty("pot0_root", (0, 5.2, 1.0), stage_p0, sc.collection)
rb.set_three_rot(pot0_root, 1.08, 0.0, 0.0)
build_pot_body("pot0", 1.85, 1.45, pot0_root, sc.collection)
p0_bed = sb.mesh_obj("pot0_chicharon_bed", mesh_disc_flat, mat_chicharon, pos=(0, -0.02, 0), scale=(1.74, 1.74, 1.0), parent=pot0_root, col=sc.collection)
# 3D blocky crunchy chicharon cubes inside Pot 0
rng_p0 = random.Random(101)
chich_cols = ["#bda268", "#a88c52", "#ceb67a", "#8f7540", "#d6c088"]
for idx in range(96):
    ang = rng_p0.uniform(0, math.tau)
    rr = math.sqrt(rng_p0.uniform(0.0, 0.90)) * 1.62
    sz = rng_p0.uniform(0.16, 0.30)
    cb = sb.box(
        f"p0_chunk_{idx}",
        [sz, sz * rng_p0.uniform(0.7, 1.2), sz * rng_p0.uniform(0.8, 1.3)],
        rng_p0.choice(chich_cols),
        (rr * math.cos(ang), 0.04 + rng_p0.uniform(0.0, 0.14), rr * math.sin(ang)),
        pot0_root,
        sc.collection,
        bevel=0.03,
    )
    rb.set_three_rot(cb, rng_p0.uniform(-0.5, 0.5), rng_p0.uniform(0, math.tau), rng_p0.uniform(-0.5, 0.5))

pot0_lid = build_domed_lid("pot0_lid", 1.85, pot0_root, sc.collection)

# Close-up blocky Roblox hand + silver ring lifting Pot 0 lid (0.0-4.15s)
p0_hand = sb.empty("p0_closeup_hand", (0, 0, 0), col=sc.collection)
sb.box("p0_wrist", [1.05, 1.6, 0.72], "#c69876", (-0.95, 0.65, 0.0), p0_hand, sc.collection, bevel=0.09)
sb.box("p0_palm", [1.15, 0.92, 0.72], "#c69876", (0.0, 0.12, 0.0), p0_hand, sc.collection, bevel=0.10)
# Blocky fingers gripping the lid knob + shiny silver ring on ring finger!
for fi, (fx, fz) in enumerate([(-0.34, 0.15), (-0.11, 0.18), (0.12, 0.18), (0.34, 0.14)]):
    sb.box(f"p0_finger_{fi}", [0.21, 0.55, 0.24], "#bf906d", (fx, -0.25, fz), p0_hand, sc.collection, bevel=0.04)
sb.box("p0_silver_ring", [0.24, 0.10, 0.28], "#edf1f4", (0.12, -0.18, 0.18), p0_hand, sc.collection, bevel=0.02)
rb.set_three_rot(p0_hand, 0.25, 0.0, -0.45)


# ---------------------------------------------------------------------------
# 3. PHASE 3 STAGE: BRIGHT YELLOW TABLE + SMALL CHICHARON POT (8.7 - 12.15s)
# ---------------------------------------------------------------------------

stage_ytable = sb.empty("stage_yellow_table", (0, 0, 0), col=sc.collection)
# Dark floor behind table
sb.box("yt_floor", [16.0, 20.0, 0.3], "#55504a", (0, 7.0, -4.5), stage_ytable, sc.collection, bevel=0.02)
# Pink plastic bucket/stool behind table
sb.cylinder("yt_pink_stool", 1.15, 0.95, 1.8, "#e24387", (0.8, 10.6, -2.5), stage_ytable, sc.collection, sides=20)
# Bright yellow square side table tilted slightly toward camera
yt_board = sb.empty("yt_board", (0.0, 6.2, -1.0), stage_ytable, sc.collection)
rb.set_three_rot(yt_board, 1.18, 0.0, -0.06)
sb.box("yt_top", [6.8, 0.24, 6.2], "#e4d736", (0.0, -0.12, 0.0), yt_board, sc.collection, bevel=0.05)
# Small chicharon pot sitting centered on yellow table
yt_pot = sb.empty("yt_pot", (0.18, 0.42, 0.35), yt_board, sc.collection)
build_pot_body("yt_pot_body", 1.55, 1.15, yt_pot, sc.collection)
sb.mesh_obj("yt_chich_bed", mesh_disc_flat, mat_chicharon, pos=(0, -0.04, 0), scale=(1.44, 1.44, 1.0), parent=yt_pot, col=sc.collection)
rng_yt = random.Random(202)
for idx in range(56):
    ang = rng_yt.uniform(0, math.tau)
    rr = math.sqrt(rng_yt.uniform(0.0, 0.86)) * 1.32
    sz = rng_yt.uniform(0.14, 0.24)
    cb = sb.box(
        f"yt_chunk_{idx}",
        [sz, sz * 0.9, sz],
        rng_yt.choice(chich_cols),
        (rr * math.cos(ang), 0.02 + rng_yt.uniform(0, 0.12), rr * math.sin(ang)),
        yt_pot,
        sc.collection,
        bevel=0.025,
    )
    rb.set_three_rot(cb, rng_yt.uniform(-0.4, 0.4), rng_yt.uniform(0, math.tau), rng_yt.uniform(-0.4, 0.4))
# Iconic upright white plastic spoon stuck right in the center of the yellow-table pot!
yt_spoon = sb.empty("yt_white_spoon", (0.0, 0.35, 0.0), yt_pot, sc.collection)
rb.set_three_rot(yt_spoon, 0.22, 0.0, -0.12)
sb.box("yt_spoon_handle", [0.12, 1.05, 0.05], "#f6f7f4", (0.0, 0.05, 0.0), yt_spoon, sc.collection, bevel=0.015)
sb.cylinder("yt_spoon_bowl", 0.21, 0.17, 0.07, "#f6f7f4", (0.0, 0.62, 0.0), yt_spoon, sc.collection, sides=16)

# Table props on left side of yellow table: calculator, orange bowl, black glasses, scissors, flat spoon
sb.box("yt_calc", [0.85, 0.10, 1.15], "#c9cfd4", (-2.2, 0.08, -1.5), yt_board, sc.collection, bevel=0.02)
sb.box("yt_calc_scr", [0.64, 0.04, 0.30], "#434c48", (-2.2, 0.14, -1.82), yt_board, sc.collection, bevel=0.01)
sb.cylinder("yt_orange_bowl", 0.58, 0.42, 0.36, "#e86e24", (-2.2, 0.20, 0.15), yt_board, sc.collection, sides=20)
sb.box("yt_glasses_l", [0.42, 0.08, 0.32], "#1e2024", (-2.35, 0.06, 1.35), yt_board, sc.collection, bevel=0.02)
sb.box("yt_glasses_r", [0.42, 0.08, 0.32], "#1e2024", (-1.80, 0.06, 1.35), yt_board, sc.collection, bevel=0.02)
sb.box("yt_glasses_b", [0.22, 0.06, 0.08], "#1e2024", (-2.08, 0.06, 1.35), yt_board, sc.collection, bevel=0.01)
sb.box("yt_flat_spoon", [0.85, 0.05, 0.14], "#f4f5f2", (0.25, 0.05, 2.05), yt_board, sc.collection, bevel=0.01)
# Foreground clear tub with bright yellow noodles
sb.box("yt_noodle_tub", [3.4, 1.5, 2.0], make_translucent_mat("noodle_tub", "#e6ecee", 0.42, 0.25), (-0.8, 1.6, 2.5), stage_ytable, sc.collection, bevel=0.08)
sb.box("yt_noodles", [2.6, 0.9, 1.4], "#f2e13c", (-0.8, 1.4, 2.3), stage_ytable, sc.collection, bevel=0.14)


# ---------------------------------------------------------------------------
# 4. MAIN STALL STAGE (Back Wall, Speaker Shelf, Stickers, Counter, Pot 1 & Pot 2)
# ---------------------------------------------------------------------------

stage_main = sb.empty("stage_main", (0, 0, 0), col=sc.collection)

# Galvanized gray metal back wall + vertical sheet seams + corrugated metal roof ceiling
sb.box("back_galv_wall", [34.0, 16.0, 0.35], mat_wall_galv, (2.0, 9.5, -5.2), stage_main, sc.collection, bevel=0.02)
for sx in range(-12, 18, 3):
    sb.box(f"wall_seam_{sx}", [0.05, 16.0, 0.08], "#767f86", (sx, 9.5, -4.98), stage_main, sc.collection, bevel=0.005)
sb.box("metal_ceiling", [34.0, 2.6, 6.0], "#7e857e", (2.0, 15.8, -2.5), stage_main, sc.collection, bevel=0.02)
for rx in range(-10, 16, 2):
    sb.box(f"roof_beam_{rx}", [0.10, 0.18, 5.8], "#5d645c", (rx, 14.55, -2.5), stage_main, sc.collection, bevel=0.01)

# Colorful wall sticker cluster behind Pot 1 / left-center wall
sb.plane("wall_stickers_left", 4.6, 4.2, mat_stickers, (-1.2, 9.6, -4.92), stage_main, sc.collection, cast=False)
sb.plane("wall_stickers_mid", 3.6, 3.4, mat_stickers, (2.2, 9.8, -4.92), stage_main, sc.collection, cast=False)

# Hanging black jacket / apron on right side of Pot 1 wall
sb.box("hanging_apron", [1.05, 4.4, 0.42], "#1a1d21", (3.6, 10.6, -4.55), stage_main, sc.collection, bevel=0.14)

# Iconic wooden wall shelf + black dual-woofer speaker box + white soundbar + white desk fan!
# Placed on the right side above Pot 2 (visible during walkthrough 4.2-8.7s, 11.2-12.15s, Pot 2 24.3-39.8s, finale 59-61.5s)
shelf = sb.empty("speaker_shelf_group", (8.3, 10.6, -4.3), stage_main, sc.collection)
sb.box("shelf_back", [3.6, 4.6, 0.16], "#bfa572", (0.0, 0.0, -0.55), shelf, sc.collection, bevel=0.03)
sb.box("shelf_left", [0.16, 4.6, 1.3], "#d5be8a", (-1.75, 0.0, 0.0), shelf, sc.collection, bevel=0.02)
sb.box("shelf_right", [0.16, 4.6, 1.3], "#d5be8a", (1.75, 0.0, 0.0), shelf, sc.collection, bevel=0.02)
for sy in (-2.2, -0.35, 2.2):
    sb.box(f"shelf_plank_{sy}", [3.6, 0.16, 1.35], "#d8c28d", (0.0, sy, 0.0), shelf, sc.collection, bevel=0.02)
# Black dual-woofer speaker cabinet on upper shelf
sb.box("speaker_box", [3.15, 2.15, 1.15], "#1e2024", (0.0, 0.92, 0.05), shelf, sc.collection, bevel=0.06)
for wx, wr in [(-0.78, 0.62), (0.68, 0.62)]:
    w_rim = sb.cylinder(f"woofer_rim_{wx}", wr, wr, 0.12, "#8f969c", (wx, 0.90, 0.64), shelf, sc.collection, sides=24)
    rb.set_three_rot(w_rim, math.pi / 2, 0, 0)
    w_cone = sb.cylinder(f"woofer_cone_{wx}", wr * 0.80, wr * 0.80, 0.14, "#15171a", (wx, 0.90, 0.66), shelf, sc.collection, sides=24)
    rb.set_three_rot(w_cone, math.pi / 2, 0, 0)
    w_cap = sb.cylinder(f"woofer_cap_{wx}", wr * 0.28, wr * 0.28, 0.16, "#3c4147", (wx, 0.90, 0.68), shelf, sc.collection, sides=18)
    rb.set_three_rot(w_cap, math.pi / 2, 0, 0)
tw = sb.cylinder("speaker_tweeter", 0.22, 0.22, 0.12, "#4b5158", (-0.05, 1.48, 0.64), shelf, sc.collection, sides=18)
rb.set_three_rot(tw, math.pi / 2, 0, 0)
# White Bluetooth soundbar sitting on top of wooden shelf
sb.box("white_soundbar", [2.6, 0.82, 0.82], "#e2e6ea", (-0.15, 2.70, 0.05), shelf, sc.collection, bevel=0.14)
# Small white desk fan on lower shelf
sb.cylinder("desk_fan_base", 0.34, 0.38, 0.14, "#e6e9ec", (0.4, -2.05, 0.05), shelf, sc.collection, sides=16)
sb.cylinder("desk_fan_stem", 0.08, 0.08, 0.62, "#d8dde0", (0.4, -1.72, 0.05), shelf, sc.collection, sides=12)
fan_head = sb.cylinder("desk_fan_head", 0.56, 0.56, 0.20, "#eceff2", (0.4, -1.18, 0.18), shelf, sc.collection, sides=22)
rb.set_three_rot(fan_head, math.pi / 2, 0, 0)

# Stainless-steel main commercial counter top sits BEHIND/BENEATH the pots (z = -2.4, NEVER clipping in front of pots!)
sb.box("stainless_counter_top", [32.0, 7.6, 1.4], mat_metal_counter, (2.6, 2.2, -2.5), stage_main, sc.collection, bevel=0.05)
sb.box("stainless_counter_edge", [32.0, 0.22, 1.4], "#8e98a0", (2.6, 5.95, -2.4), stage_main, sc.collection, bevel=0.02)
# Far-left counter props (blue water jug + pink/white striped bag + yellow bowl)
sb.cylinder("blue_water_jug", 0.65, 0.62, 1.85, "#1d5ec4", (-3.7, 6.6, -3.2), stage_main, sc.collection, sides=18)
sb.box("pink_cloth_left", [1.3, 0.9, 1.1], "#d63b6e", (-3.1, 5.4, -2.2), stage_main, sc.collection, bevel=0.12)
for sx in (-0.35, 0.0, 0.35):
    sb.box(f"pink_cloth_st_{sx}", [0.16, 0.92, 1.14], "#f2f2ee", (-3.1 + sx, 5.4, -2.2), stage_main, sc.collection, bevel=0.02)
# Extra walkthrough foreground bowls/bags visible at 4.2-8.0s
walk_props = sb.empty("walk_foreground_props", (0, 0, 0), stage_main, sc.collection)
sb.cylinder("walk_yellow_bowl1", 0.56, 0.38, 0.42, "#f0b429", (1.6, 3.8, 2.2), walk_props, sc.collection, sides=18)
sb.cylinder("walk_yellow_bowl2", 0.56, 0.38, 0.42, "#f0b429", (2.7, 3.4, 2.4), walk_props, sc.collection, sides=18)
sb.box("walk_striped_bag", [2.0, 1.3, 1.4], "#d93548", (3.8, 3.3, 2.3), walk_props, sc.collection, bevel=0.12)
for sx in (-0.5, 0.0, 0.5):
    sb.box(f"walk_bag_st_{sx}", [0.24, 1.32, 1.44], "#f4f4f2", (3.8 + sx, 3.3, 2.3), walk_props, sc.collection, bevel=0.02)


# ---------------------------------------------------------------------------
# POT 1: GIANT PARES / TABA KALDERO (Centered at x = 0.0 on stage_main)
# ---------------------------------------------------------------------------

POT1_R = 2.55
pot1_root = sb.empty("pot1_pares_root", (-0.10, 3.55, 2.35), stage_main, sc.collection)
rb.set_three_rot(pot1_root, 0.96, 0.0, 0.0)
build_pot_body("pot1", POT1_R, 2.15, pot1_root, sc.collection)

# Glistening golden-cream pork fat base layer cleanly visible at top of pot!
pot1_taba_disc = sb.mesh_obj(
    "pot1_taba_base", mesh_disc_flat, mat_taba,
    pos=(0, -0.02, 0), scale=(POT1_R * 0.94, POT1_R * 0.94, 1.0),
    parent=pot1_root, col=sc.collection,
)

# Expanding dark golden-brown savory pares broth surface (rises/expands during 42.0-52.5s!)
pot1_broth_disc = sb.mesh_obj(
    "pot1_broth_pool", mesh_disc_flat, mat_broth,
    pos=(0, 0.02, 0), scale=(0.01, 0.01, 1.0),
    parent=pot1_root, col=sc.collection,
)

# 110 3D Beveled Blocky Pork Fat Cubes on top of Pot 1 that physically part outward as ladle stirs!
rng_p1 = random.Random(303)
taba_cols = ["#ebda9e", "#dfc47e", "#f2e6b8", "#cfa860", "#e6d08e"]
pot1_cubes = []
for idx in range(110):
    ang = rng_p1.uniform(0, math.tau)
    base_r = math.sqrt(rng_p1.uniform(0.0, 0.92)) * (POT1_R * 0.88)
    sz = rng_p1.uniform(0.16, 0.28)
    floater = (idx % 4 == 0)  # ~27 cubes remain floating & swirling inside the dark broth pool!
    cb = sb.box(
        f"p1_cube_{idx}",
        [sz, sz * rng_p1.uniform(0.65, 1.0), sz * rng_p1.uniform(0.8, 1.2)],
        rng_p1.choice(taba_cols),
        (base_r * math.cos(ang), 0.05, base_r * math.sin(ang)),
        pot1_root,
        sc.collection,
        bevel=0.025,
    )
    rb.set_three_rot(cb, rng_p1.uniform(-0.3, 0.3), rng_p1.uniform(0, math.tau), rng_p1.uniform(-0.3, 0.3))
    pot1_cubes.append((cb, ang, base_r, floater, rng_p1.uniform(0.0, math.tau)))

# Pot 1 Domed Aluminum Lid (independent so it can lift cleanly in world/hand space)
pot1_lid = build_domed_lid("pot1_lid", POT1_R, stage_main, sc.collection)

# Translucent Crumpled Plastic Sheet covering Pot 1 (16.7-20.1s)
plastic_root = sb.empty("pot1_plastic_sheet", (0, 0, 0), stage_main, sc.collection)
plastic_parts = []
rng_pl = random.Random(404)
for pi in range(14):
    ang = pi * math.tau / 14.0
    rr = 0.0 if pi < 2 else (0.75 if pi < 8 else 1.45)
    pw = 2.15 if pi < 2 else 1.45
    sh = sb.box(
        f"plastic_fold_{pi}",
        [pw, 0.14, pw * 0.85],
        mat_plastic_sheet,
        (rr * math.cos(ang), 0.08 + (pi % 3) * 0.06, rr * math.sin(ang)),
        plastic_root,
        sc.collection,
        bevel=0.05,
    )
    rb.set_three_rot(sh, rng_pl.uniform(-0.35, 0.35), ang, rng_pl.uniform(-0.35, 0.35))
    plastic_parts.append((sh, ang, rr))
set_visible(plastic_root, False)


# ---------------------------------------------------------------------------
# POT 2: GIANT STEAMED WHITE RICE KALDERO (At x = +6.15 on stage_main)
# ---------------------------------------------------------------------------

POT2_R = 2.62
pot2_root = sb.empty("pot2_rice_root", (6.15, 3.45, 2.35), stage_main, sc.collection)
rb.set_three_rot(pot2_root, 0.92, 0.0, 0.0)
build_pot_body("pot2", POT2_R, 2.25, pot2_root, sc.collection)

# Generous domed fluffy white rice mound!
pot2_rice_mound = sb.mesh_obj(
    "pot2_rice_mound", mesh_disc_rice, mat_rice,
    pos=(0, 0.02, 0), scale=(POT2_R * 0.96, POT2_R * 0.96, 1.85),
    parent=pot2_root, col=sc.collection,
)
# Subtle darker scoop dimple ring on top of rice after yellow bowl presses into it (32.5-39.7s)
pot2_dimple = sb.cylinder("pot2_rice_dimple", 0.64, 0.48, 0.06, "#dcd8c6", (0.10, 0.72, 0.04), pot2_root, sc.collection, sides=24)
pot2_dimple.hide_render = True

# Pot 2 Domed Aluminum Lid
pot2_lid = build_domed_lid("pot2_lid", POT2_R, stage_main, sc.collection)

# Bright Yellow Plastic Rice Bowl (31.7-39.7s)
yellow_bowl = sb.empty("yellow_rice_bowl", (0, 0, 0), col=sc.collection)
sb.cylinder("ybowl_body", 0.48, 0.70, 0.58, mat_yellow_bowl, (0, 0.29, 0), yellow_bowl, sc.collection, sides=24)
sb.cylinder("ybowl_top", 0.38, 0.48, 0.10, mat_yellow_bowl, (0, 0.60, 0), yellow_bowl, sc.collection, sides=24)
set_visible(yellow_bowl, False)


# ---------------------------------------------------------------------------
# LONG SILVER STAINLESS-STEEL LADLE + LIFTED CHUNKY SCOOP (39.9 - 60.8s)
# ---------------------------------------------------------------------------

ladle_root = sb.empty("silver_ladle", (0, 0, 0), col=sc.collection)
# Handle extends from grip at (0, 0, 0) downward along -Y to scoop bowl at (0, -2.55, 0)
sb.box("ladle_handle", [0.11, 2.55, 0.06], mat_ladle, (0.0, -1.25, 0.0), ladle_root, sc.collection, bevel=0.015)
sb.cylinder("ladle_scoop_outer", 0.46, 0.32, 0.26, mat_ladle, (0.0, -2.58, 0.16), ladle_root, sc.collection, sides=22)
sb.cylinder("ladle_scoop_inner", 0.40, 0.28, 0.08, mat_metal_dark, (0.0, -2.47, 0.16), ladle_root, sc.collection, sides=22)

# Visible chunky pork & dark broth filling sitting inside the ladle scoop (especially clear when lifted high at 47.5-48.8s!)
ladle_scoop_food = sb.empty("ladle_scoop_food", (0.0, -2.45, 0.16), ladle_root, sc.collection)
sb.cylinder("ladle_broth", 0.38, 0.34, 0.05, mat_broth, (0, 0, 0), ladle_scoop_food, sc.collection, sides=18)
for li, (lx, ly, lz) in enumerate([
    (-0.14, 0.05, -0.08), (0.12, 0.06, -0.06), (0.0, 0.09, 0.08),
    (-0.16, 0.04, 0.12), (0.16, 0.05, 0.10), (0.02, 0.06, -0.16),
    (-0.04, 0.11, -0.01), (0.10, 0.08, 0.02),
]):
    sb.box(f"ladle_chunk_{li}", [0.15, 0.12, 0.14], taba_cols[li % len(taba_cols)], (lx, ly, lz), ladle_scoop_food, sc.collection, bevel=0.025)
set_visible(ladle_root, False)


# ---------------------------------------------------------------------------
# PER-FRAME ANIMATION DRIVER
# ---------------------------------------------------------------------------

def place_seg(obj, start, end, width):
    d = end - start
    obj.location = (start + end) * 0.5
    obj.rotation_mode = "QUATERNION"
    if d.length > 1e-4:
        obj.rotation_quaternion = d.to_track_quat("Z", "Y")
    obj.scale = (width, width, max(0.06, d.length))


def apply_frame(t):
    f = max(0.0, min(N_FRAMES - 1.0, t * FPS))
    i = int(f)
    u = f - i
    j = min(i + 1, N_FRAMES - 1)
    r = ROWS[i]
    rj = ROWS[j]

    # 0. Black 3-frame dip transitions (12.17-12.23s & 39.80-39.87s)
    is_black = r["black_dip"]
    black_card.hide_render = not is_black

    # Determine active stage phase
    in_pot0 = t < 4.15
    in_walk = (4.15 <= t < 8.70) or (11.15 <= t < 12.16)
    in_ytable = 8.70 <= t < 11.15
    in_main = t >= 12.24

    set_visible(stage_p0, in_pot0)
    set_visible(p0_hand, in_pot0 and (t < 0.95 or t > 2.75))
    set_visible(stage_ytable, in_ytable)
    set_visible(stage_main, in_walk or in_main)
    set_visible(walk_props, 4.15 <= t < 8.70)
    if in_walk:
        # During walkthrough & vendor close-up (4.15-8.70s, 11.15-12.16s), hide Pot 1 & Pot 2
        set_visible(pot1_root, False)
        set_visible(pot1_lid, False)
        set_visible(pot2_root, False)
        set_visible(pot2_lid, False)
        set_visible(plastic_root, False)
    elif in_main:
        set_visible(pot1_root, True)
        set_visible(pot1_lid, True)
        set_visible(pot2_root, True)
        set_visible(pot2_lid, True)

    # -----------------------------------------------------------------------
    # PHASE 1: POT 0 CHICHARON CLOSE-UP (0.0 - 4.15s)
    # -----------------------------------------------------------------------
    if in_pot0:
        nx, ny, sc0 = interp_keys(PLAN["pot0_keys"], t)
        pot0_root.location = screen_to_b(nx, ny, 1.2)
        pot0_root.scale = (sc0, sc0, sc0)
        # Lid lift (0.35-0.90s), brief hover (2.85-3.25s), pull back (3.45s), close (3.75-4.15s)
        if t < 0.38:
            lift = 0.0
            slide_x = 0.0
            tilt_lid = 0.0
        elif t < 0.95:
            p = rb.smoothstep(0.38, 0.90, t)
            lift = p * 3.8
            slide_x = -p * 1.4
            tilt_lid = p * 0.35
        elif t < 2.75:
            lift = 6.0
            slide_x = -4.0
            tilt_lid = 0.4
        elif t < 3.25:
            p = rb.smoothstep(2.75, 3.10, t)
            lift = (1.0 - p) * 2.5 + 0.55
            slide_x = -(1.0 - p) * 2.2 - 0.55
            tilt_lid = 0.25 * (1.0 - p) + 0.15
        elif t < 3.65:
            p = rb.smoothstep(3.25, 3.55, t)
            lift = 0.55 + p * 2.2
            slide_x = -0.55 - p * 1.9
            tilt_lid = 0.25
        else:
            p = rb.smoothstep(3.65, 4.10, t)
            lift = (1.0 - p) * 2.75
            slide_x = -(1.0 - p) * 2.45
            tilt_lid = (1.0 - p) * 0.25
        pot0_lid.location = rb.t2b_vec((slide_x, lift, 0.0))
        rb.set_three_rot(pot0_lid, 0.0, 0.0, tilt_lid)
        # Sync close-up ringed blocky hand right onto lid knob!
        bpy.context.view_layer.update()
        knob_world = pot0_lid.matrix_world @ rb.t2b_vec((0.0, 0.78, 0.0))
        p0_hand.location = knob_world + rb.t2b_vec((-0.10, 0.22, 0.65))
        h_sc = sc0 * 0.85
        p0_hand.scale = (h_sc, h_sc, h_sc)

    # -----------------------------------------------------------------------
    # PHASE 3: BRIGHT YELLOW TABLE (8.70 - 12.16s)
    # -----------------------------------------------------------------------
    if in_ytable:
        nx, ny, sy = interp_keys(PLAN["ytable_keys"], t)
        stage_ytable.location = screen_to_b(nx, ny, -0.5) - rb.t2b_vec((0.0, 6.2, -0.5))
        stage_ytable.scale = (sy, sy, sy)

    # -----------------------------------------------------------------------
    # MAIN STAGE PAN/ZOOM (Walkthrough 4.15-8.70s & Main Counter 12.24-61.47s)
    # -----------------------------------------------------------------------
    if in_walk:
        px, py, zm = interp_keys(PLAN["walk_stage_keys"], t)
        stage_main.location = rb.t2b_vec((px, py, 0.0))
        stage_main.scale = (zm, zm, zm)
    elif in_main:
        px, py, zm = interp_keys(PLAN["main_stage_keys"], t)
        # Zoom around viewport center (0, 5.2) so pots scale smoothly in place
        stage_main.scale = (zm, zm, zm)
        stage_main.location = rb.t2b_vec((px * zm, py + 5.0 * (1.0 - zm), 0.0))

    # -----------------------------------------------------------------------
    # VENDOR SOURCE-TRACKED BLOCKY R15 POSE
    # -----------------------------------------------------------------------
    v_vis = r["vendor_visible"] and (not is_black)
    for ob in vendor_dynamic:
        set_visible(ob, v_vis)
    vrig["thumb_up"].hide_render = True

    rw_world = screen_to_b(0.45, 0.55, 1.5)
    lw_world = screen_to_b(0.65, 0.55, 1.5)
    v_unit = interp_keys(PLAN["scale_keys"], t)[0]

    if v_vis:
        p = [[a + (b - a) * u for a, b in zip(pa, pb)] for pa, pb in zip(r["pose"], rj["pose"])]
        w = [[a + (b - a) * u for a, b in zip(pa, pb)] for pa, pb in zip(r["world"], rj["world"])]

        # Base depth behind the pots (stage pots sit at Three.js z ~ +2.35, vendor torso at z ~ -0.6)
        base_z = -0.6 if in_main else 0.2
        width = v_unit * 0.285

        def pt(k):
            # Subtle world-Z gives natural reaching forward over the pots toward camera!
            dz = max(-0.55, min(0.55, -w[k][2])) * v_unit * 0.65
            return screen_to_b(p[k][0], p[k][1], base_z + dz)

        v = {k: pt(k) for k in range(33)}

        # Stabilize occluded hips behind counter so torso NEVER tilts wildly or flies sideways
        sh_mid = (v[11] + v[12]) * 0.5
        sh_vec = v[11] - v[12]
        torso_len = max(1.35, v_unit * 0.62)
        if in_walk and t < 8.4:
            obs_hip = (v[23] + v[24]) * 0.5
            hip_mid = obs_hip.lerp(sh_mid + Vector((0, 0, -torso_len)), 0.55)
        else:
            hip_mid = sh_mid + Vector((0, 0, -torso_len))
        hip_mid.y = sh_mid.y  # Keep torso upright in depth

        # Torso orientation (upright + natural shoulder turn)
        up = (sh_mid - hip_mid).normalized()
        right_v = (v[11] - v[12])
        if right_v.length < 0.15:
            right_v = Vector((1, 0, 0))
        else:
            right_v = right_v.normalized()
        front_v = right_v.cross(up)
        if front_v.length < 1e-4 or front_v.y > 0:
            front_v = Vector((0, -1, 0))
        else:
            front_v = front_v.normalized()
        right_v = up.cross(front_v).normalized()
        t_mat = Matrix((
            (right_v.x, -front_v.x, up.x),
            (right_v.y, -front_v.y, up.y),
            (right_v.z, -front_v.z, up.z),
        ))

        sh_span = rb.clamp((v[11] - v[12]).length * 1.08, v_unit * 0.44, v_unit * 0.78)
        hip_half = max(0.30, sh_span * 0.28)
        v[23] = hip_mid + right_v * hip_half
        v[24] = hip_mid - right_v * hip_half

        # Anchor arms directly to torso shoulder sockets so there is ZERO floating shoulder gap!
        sh_sockets = {
            "L": sh_mid + right_v * (sh_span * 0.47),
            "R": sh_mid - right_v * (sh_span * 0.47),
        }
        for side, s, e, h in [("L", 11, 13, 15), ("R", 12, 14, 16)]:
            s_pt = sh_sockets[side]
            hand_pt = v[h].copy()
            if in_main and p[h][1] > 0.34:
                hand_pt.y = min(hand_pt.y, -3.4)  # Three.js z >= +3.4 (cleanly in front of pot rim!)
            elbow_pt = v[e].copy()
            elbow_pt.y = min(elbow_pt.y, (s_pt.y + hand_pt.y) * 0.5)
            place_seg(vrig["upper" + side], s_pt, elbow_pt, width * 0.98)
            place_seg(vrig["fore" + side], elbow_pt, hand_pt, width * 0.92)
            hand_ob = vrig["hand" + side]
            hand_ob.location = hand_pt
            hand_ob.rotation_mode = "QUATERNION"
            d_fore = hand_pt - elbow_pt
            if d_fore.length > 1e-4:
                hand_ob.rotation_quaternion = d_fore.to_track_quat("Z", "Y")
            hand_ob.scale = (width * 0.90, width * 0.90, width * 0.90)
            if side == "R":
                rw_world = hand_pt
            else:
                lw_world = hand_pt

        # ALWAYS show olive pants legs extending cleanly down behind the counter so torso NEVER floats!
        for side, hp in [("L", 23), ("R", 24)]:
            vrig["thigh" + side].hide_render = False
            leg_top = v[hp].copy()
            leg_bot = leg_top + Vector((0, 0, -torso_len * 1.75))
            if in_main:
                # Tuck legs slightly behind the stainless counter top (Three.js z = -2.5 -> Blender y = +2.5)
                leg_top.y = max(leg_top.y, 0.8)
                leg_bot.y = 2.65
            place_seg(vrig["thigh" + side], leg_top, leg_bot, width * 1.05)

        # Chunky classic Roblox head with crisp screen-space roll/yaw/pitch tracking!
        ear_mid = (v[7] + v[8]) * 0.5
        hscale = max(0.62, min(1.38, v_unit * 0.285))
        head = vrig["head"]
        head.location = ear_mid + up * (0.14 * width)
        head.location.y = min(head.location.y, sh_mid.y - 0.22)
        head.rotation_mode = "QUATERNION"

        eye_mid = Vector(((p[2][0] + p[5][0]) * 0.5 * 7.875, -(p[2][1] + p[5][1]) * 0.5 * 14.0))
        lip_mid = Vector(((p[9][0] + p[10][0]) * 0.5 * 7.875, -(p[9][1] + p[10][1]) * 0.5 * 14.0))
        hu_2d = (eye_mid - lip_mid)
        if hu_2d.length < 1e-4:
            hu_2d = Vector((0, 1))
        else:
            hu_2d.normalize()
        hup = Vector((hu_2d.x, 0.0, hu_2d.y)).normalized()
        rr_h = Vector((hu_2d.y, 0.0, -hu_2d.x)).normalized()
        nose_off = v[0] - ear_mid
        yaw = rb.clamp(nose_off.dot(rr_h) / max(0.26, hscale * 0.72), -1.05, 1.05)
        pitch = rb.clamp((p[0][1] - (p[7][1] + p[8][1]) * 0.5 - 0.015) * 6.5, -0.22, 0.36)
        hf = (rr_h * math.sin(yaw) + Vector((0, -1, 0)) * math.cos(yaw) + Vector((0, 0, -math.sin(pitch)))).normalized()
        hr = hup.cross(hf).normalized()
        hup_orth = hf.cross(hr).normalized()
        h_mat = Matrix((
            (hr.x, -hf.x, hup_orth.x),
            (hr.y, -hf.y, hup_orth.y),
            (hr.z, -hf.z, hup_orth.z),
        ))
        head.rotation_quaternion = h_mat.to_quaternion()
        head.scale = (hscale, hscale, hscale)

        # Torso & neck linking cleanly to head
        neck_top = head.location - up * (hscale * 0.55)
        torso = vrig["torso"]
        torso.location = (neck_top + hip_mid) * 0.5
        torso.rotation_mode = "QUATERNION"
        torso.rotation_quaternion = t_mat.to_quaternion()
        torso.scale = (sh_span / 1.48, width * 0.92, max(0.35, (neck_top - hip_mid).length))
        place_seg(vrig["neck"], sh_mid, neck_top, width * 0.85)

        # Facial expression & talking mouth
        is_thumbs_up = (t >= 60.80)
        vendor_face_mesh.data.materials[0] = mat_eyes_happy if is_thumbs_up else mat_eyes_neutral
        if is_thumbs_up:
            vrig["mouth"].hide_render = True
            vrig["thumb_up"].hide_render = False
            vrig["handR"].rotation_mode = "XYZ"
            vrig["handR"].rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        else:
            vrig["mouth"].hide_render = False
            m_open = r["mouth"] + (rj["mouth"] - r["mouth"]) * u
            vrig["mouth"].scale.y = 1.0
            vrig["mouth"].scale.z = 0.12 * (0.35 + m_open * 1.65)

    # -----------------------------------------------------------------------
    # MAIN COUNTER PROP INTERACTIONS (Lids, Plastic Sheet, Broth, Yellow Bowl, Ladle)
    # -----------------------------------------------------------------------
    if in_main:
        bpy.context.view_layer.update()

        # --- POT 1 LID (Pares/Taba) ---
        # Closed: 12.24-16.65s | Lifted & set behind-left: 16.65-21.35s | Replaced: 21.35-23.45s
        # Closed: 23.45-39.80s | Lifted out top at 39.88-40.35s | Open: 40.35-52.05s
        # Brought in from right with left hand & closed: 52.05-53.35s | Closed: 53.35-61.47s
        p1_rest_loc = pot1_root.location.copy()
        p1_rest_rot = (0.96, 0.0, 0.0)
        if t < 16.65:
            pot1_lid.location = p1_rest_loc
            rb.set_three_rot(pot1_lid, *p1_rest_rot)
        elif t < 17.85:
            # Smoothly lifts up and tilts back-left following vendor's hand
            p = rb.smoothstep(16.65, 17.25, t)
            q = rb.smoothstep(17.25, 17.85, t)
            dx = -p * 0.4 - q * 2.2
            dy = p * 2.6 - q * 0.9
            dz = -p * 0.4 - q * 2.4
            pot1_lid.location = p1_rest_loc + rb.t2b_vec((dx, dy, dz))
            rb.set_three_rot(pot1_lid, 0.96 - p * 0.55 + q * 0.2, 0.0, p * 0.30 + q * 0.25)
        elif t < 21.25:
            # Resting behind-left on counter while vendor peels plastic & shows pork cubes
            pot1_lid.location = p1_rest_loc + rb.t2b_vec((-2.9, 1.5, -2.8))
            rb.set_three_rot(pot1_lid, 0.55, 0.0, 0.45)
        elif t < 23.40:
            # Lifts from behind-left and closes cleanly back onto Pot 1
            p = rb.smoothstep(21.25, 22.30, t)
            q = rb.smoothstep(22.30, 23.35, t)
            dx = -2.9 * (1.0 - p) * (1.0 - q)
            dy = 1.5 * (1.0 - q) + math.sin(p * math.pi) * 1.4
            dz = -2.8 * (1.0 - p) * (1.0 - q)
            pot1_lid.location = p1_rest_loc + rb.t2b_vec((dx, dy, dz))
            rb.set_three_rot(pot1_lid, 0.55 + 0.41 * q, 0.0, 0.45 * (1.0 - q))
        elif t < 39.85:
            pot1_lid.location = p1_rest_loc
            rb.set_three_rot(pot1_lid, *p1_rest_rot)
        elif t < 40.40:
            # Rising swiftly out top of frame right after second black dip!
            p = rb.smoothstep(39.87, 40.38, t)
            pot1_lid.location = p1_rest_loc + rb.t2b_vec((0.0, 1.6 + p * 4.5, 1.2))
            rb.set_three_rot(pot1_lid, 0.50, 0.0, -0.15)
        elif t < 52.05:
            # Hidden off-screen while stirring & ladling Pot 1
            set_visible(pot1_lid, False)
        elif t < 53.35:
            # Brought in from screen-right by vendor's left hand and closed cleanly onto Pot 1!
            set_visible(pot1_lid, True)
            p = rb.smoothstep(52.05, 53.25, t)
            dx = (1.0 - p) * 3.6
            dy = (1.0 - p) * 2.2
            pot1_lid.location = p1_rest_loc + rb.t2b_vec((dx, dy, (1.0 - p) * 0.6))
            rb.set_three_rot(pot1_lid, 0.96 - (1.0 - p) * 0.45, 0.0, -(1.0 - p) * 0.25)
        else:
            pot1_lid.location = p1_rest_loc
            rb.set_three_rot(pot1_lid, *p1_rest_rot)

        # --- TRANSLUCENT PLASTIC SHEET ON POT 1 (16.70 - 20.05s) ---
        show_plastic = 16.70 <= t <= 20.05
        set_visible(plastic_root, show_plastic)
        if show_plastic:
            if t < 17.65:
                # Spread across top of Pot 1 underneath the lifted lid
                plastic_root.location = p1_rest_loc + rb.t2b_vec((0.0, 0.24, 0.25))
                rb.set_three_rot(plastic_root, 0.96, 0.0, 0.0)
                plastic_root.scale = (1.0, 1.0, 1.0)
                for sh, ang, rr in plastic_parts:
                    sh.location = rb.t2b_vec((rr * math.cos(ang), 0.06, rr * math.sin(ang)))
                    sh.scale = (1.0, 1.0, 1.0)
            else:
                # Peeled up & bunched together into a fluffy crumpled translucent ball following vendor's hands!
                peel = rb.smoothstep(17.65, 19.30, t)
                drop = rb.smoothstep(19.30, 20.00, t)
                hand_mid_stage = stage_main.matrix_world.inverted() @ ((rw_world + lw_world) * 0.5)
                target_pt = hand_mid_stage + rb.t2b_vec((-0.35, -0.35, 1.45))
                if drop > 0:
                    set_down = p1_rest_loc + rb.t2b_vec((-2.2, 2.0, -2.2))
                    target_pt = target_pt.lerp(set_down, drop)
                plastic_root.location = (p1_rest_loc + rb.t2b_vec((0.0, 0.24, 0.25))).lerp(target_pt, peel)
                rb.set_three_rot(plastic_root, 0.96 * (1.0 - peel) + 0.55 * peel, peel * 1.4, peel * 0.4)
                for k_idx, (sh, ang, rr) in enumerate(plastic_parts):
                    r_cur = rr * (1.0 - 0.74 * peel)
                    y_cur = 0.06 + peel * ((k_idx % 4) - 1.5) * 0.22
                    sh.location = rb.t2b_vec((r_cur * math.cos(ang), y_cur, r_cur * math.sin(ang)))
                    s_xz = 1.0 - 0.56 * peel
                    s_y = 1.0 + 1.15 * peel
                    sh.scale = (s_xz, s_y, s_xz)

        # --- EXPANDING DARK AMBER-BROWN PARES BROTH + PARTING PORK CUBES (40.0 - 53.5s) ---
        b_open = r["broth_open"] + (rj["broth_open"] - r["broth_open"]) * u
        if b_open > 0.005:
            pot1_broth_disc.hide_render = False
            b_rad = POT1_R * (0.14 + 0.76 * b_open)
            pot1_broth_disc.scale = (b_rad, b_rad, 1.0)
            pot1_broth_disc.location = rb.t2b_vec((0.0, 0.02 + 0.02 * b_open, 0.0))
        else:
            pot1_broth_disc.hide_render = True

        for cb, ang, base_r, floater, phase in pot1_cubes:
            if b_open > 0.005:
                swirl = ang + b_open * 0.45 * math.sin(t * 2.2 + phase)
                if floater:
                    rr = base_r * (0.92 + 0.08 * math.sin(t * 1.8 + phase))
                    yy = 0.06 + 0.02 * math.sin(t * 3.0 + phase)
                else:
                    min_r = POT1_R * (0.12 + 0.68 * b_open)
                    rr = max(base_r, min_r + (base_r / POT1_R) * 0.34)
                    rr = min(rr, POT1_R * 0.90)
                    yy = 0.07 + 0.03 * b_open
                cb.location = rb.t2b_vec((rr * math.cos(swirl), yy, rr * math.sin(swirl)))
            else:
                cb.location = rb.t2b_vec((base_r * math.cos(ang), 0.05, base_r * math.sin(ang)))

        # --- POT 2 LID (Giant White Rice Pot) ---
        # Closed: 12.24-27.70s | Lifted off to left: 27.70-28.55s | Open: 28.55-39.05s | Replaced: 39.05-39.75s
        p2_rest_loc = pot2_root.location.copy()
        p2_rest_rot = (0.92, 0.0, 0.0)
        if t < 27.70:
            pot2_lid.location = p2_rest_loc
            rb.set_three_rot(pot2_lid, *p2_rest_rot)
        elif t < 28.65:
            p = rb.smoothstep(27.70, 28.55, t)
            pot2_lid.location = p2_rest_loc + rb.t2b_vec((-p * 4.5, p * 2.6, p * 0.8))
            rb.set_three_rot(pot2_lid, 0.92 - p * 0.45, 0.0, p * 0.38)
        elif t < 39.00:
            set_visible(pot2_lid, False)
        elif t < 39.75:
            set_visible(pot2_lid, True)
            p = rb.smoothstep(39.00, 39.68, t)
            pot2_lid.location = p2_rest_loc + rb.t2b_vec((-(1.0 - p) * 4.2, (1.0 - p) * 1.9, (1.0 - p) * 0.6))
            rb.set_three_rot(pot2_lid, 0.92 - (1.0 - p) * 0.35, 0.0, (1.0 - p) * 0.32)
        else:
            pot2_lid.location = p2_rest_loc
            rb.set_three_rot(pot2_lid, *p2_rest_rot)

        # Hide rice mound whenever Pot 2 lid is fully closed so white rice never clips through lid!
        pot2_rice_mound.hide_render = not (27.72 <= t <= 39.62)
        # Rice scoop dimple appears once yellow bowl presses into rice mound at 32.5s
        pot2_dimple.hide_render = not (32.50 <= t <= 39.62)

        # --- BRIGHT YELLOW PLASTIC RICE BOWL (31.70 - 39.55s) ---
        show_ybowl = 31.70 <= t <= 39.55
        set_visible(yellow_bowl, show_ybowl)
        if show_ybowl:
            bpy.context.view_layer.update()
            rice_peak_world = pot2_root.matrix_world @ rb.t2b_vec((0.12, 0.78, 0.12))
            if t < 37.80:
                # Direct physical hand-to-bowl contact! Pull right forearm/hand gently down onto the yellow bowl as he scoops/presses
                press = 0.0
                for ta, tb in [(32.1, 32.9), (34.0, 34.8), (35.3, 36.2), (36.9, 37.8)]:
                    if ta <= t <= tb:
                        press = math.sin((t - ta) / (tb - ta) * math.pi)
                bowl_pos = (rw_world + rb.t2b_vec((0.15, -0.35, 0.40))).lerp(
                    rice_peak_world + rb.t2b_vec((0.0, 0.12, 0.55)), 0.35 + 0.55 * press
                )
                yellow_bowl.location = bowl_pos
                # Snap right hand directly onto the top of the yellow bowl for authentic physical contact!
                grip_top = bowl_pos + rb.t2b_vec((-0.08, 0.38, -0.15))
                if v_vis:
                    el_r = vrig["upperR"].location + (vrig["foreR"].location - vrig["upperR"].location) * 0.5
                    # Keep elbow near tracked elbow while extending forearm right onto the bowl grip
                    e_pt = screen_to_b(p[14][0], p[14][1], base_z + 0.8)
                    place_seg(vrig["upperR"], sh_sockets["R"], e_pt, width * 0.98)
                    place_seg(vrig["foreR"], e_pt, grip_top, width * 0.92)
                    vrig["handR"].location = grip_top
                tilt = 0.78 + 0.22 * math.sin(t * 2.5)
                rb.set_three_rot(yellow_bowl, tilt, 0.0, -0.20 * math.cos(t * 2.0))
            else:
                yellow_bowl.location = rice_peak_world + rb.t2b_vec((0.05, 0.02, 0.55))
                rb.set_three_rot(yellow_bowl, 0.92, 0.0, 0.05)
            yb_sc = stage_main.scale.x * 0.95
            yellow_bowl.scale = (yb_sc, yb_sc, yb_sc)

        # --- LONG SILVER LADLE + LIFTED CHUNKY SCOOP (39.90 - 60.75s) ---
        show_ladle = 39.90 <= t <= 60.75
        set_visible(ladle_root, show_ladle)
        if show_ladle:
            bpy.context.view_layer.update()
            pot1_center_world = pot1_root.matrix_world @ rb.t2b_vec((0.0, 0.0, 0.0))
            grip = rw_world + rb.t2b_vec((0.0, -0.05, 0.65))
            ladle_root.location = grip
            l_sc = max(0.85, stage_main.scale.x * 0.95)
            stretch_z = l_sc

            if t < 47.45:
                # Ladle dips & stirs RIGHT INSIDE Pot 1's dark pares broth!
                swirl_x = 0.65 * math.cos(t * 2.6)
                swirl_y = 0.35 * math.sin(t * 2.6)
                aim = pot1_center_world + rb.t2b_vec((swirl_x, swirl_y - 0.15, 0.45))
                d_dist = (aim - grip).length
                stretch_z = max(l_sc, d_dist / 2.48)
                set_visible(ladle_scoop_food, False)
            elif t < 48.85:
                # Lifted HIGH up toward camera showing a heaping ladleful of pork cubes & dark broth!
                lift_p = math.sin(rb.clamp((t - 47.45) / 1.40, 0.0, 1.0) * math.pi)
                aim = grip + rb.t2b_vec((1.45 * lift_p, -1.95, 1.25))
                set_visible(ladle_scoop_food, True)
            elif t < 52.10:
                # Back inside Pot 1 stirring/scooping rich broth
                swirl_x = 0.55 * math.sin(t * 2.4)
                swirl_y = 0.30 * math.cos(t * 2.4)
                aim = pot1_center_world + rb.t2b_vec((swirl_x, swirl_y - 0.15, 0.45))
                d_dist = (aim - grip).length
                stretch_z = max(l_sc, d_dist / 2.48)
                set_visible(ladle_scoop_food, t > 50.8 and t < 51.6)
            else:
                aim = grip + rb.t2b_vec((0.18, -2.55, 0.15))
                set_visible(ladle_scoop_food, False)

            ladle_root.scale = (l_sc, l_sc, stretch_z)
            d_ladle = aim - grip
            if d_ladle.length > 1e-4:
                ladle_root.rotation_mode = "QUATERNION"
                ladle_root.rotation_quaternion = d_ladle.to_track_quat("-Z", "Y")
    else:
        set_visible(yellow_bowl, False)
        set_visible(ladle_root, False)

    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Render Execution (Stills Preview OR Video Segment)
# ---------------------------------------------------------------------------

if opt.times:
    sc.render.image_settings.file_format = "PNG"
    sc.render.resolution_percentage = opt.preview_scale
    for tok in opt.times.split(","):
        tok = tok.strip()
        if not tok:
            continue
        t_val = float(tok)
        apply_frame(t_val)
        out_fp = f"{opt.out_prefix}-{tok}.png"
        sc.render.filepath = out_fp
        bpy.ops.render.render(write_still=True)
        print("Rendered preview:", out_fp, flush=True)
else:
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.frame_start = opt.start_frame + 1
    sc.frame_end = opt.end_frame + 1
    sc.render.image_settings.media_type = "VIDEO"
    sc.render.image_settings.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.ffmpeg.ffmpeg_preset = "REALTIME"
    sc.render.filepath = opt.output

    def _on_frame(scene, depsgraph=None):
        fi = scene.frame_current - 1
        apply_frame(fi / 30.0)

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(_on_frame)
    apply_frame(opt.start_frame / 30.0)
    bpy.ops.render.render(animation=True)
    print("Rendered video segment:", opt.output, flush=True)
