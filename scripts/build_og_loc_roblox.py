#!/usr/bin/env python3
"""Build scene_plan.json, custom Pillow textures, and synced captions.ass for the
Roblox-style 3D remake of the GTA San Andreas 'OG Loc' Facebook Reel (40.00s)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "og_loc_roblox"
TEX_DIR = OUT_DIR / "custom_tex"
TOTAL_DURATION = 40.00


# ---------------------------------------------------------------------------
# Custom Pillow Textures (License Plate, Neon Signs, Police Emblem, US Flag)
# ---------------------------------------------------------------------------

def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in (
        "/System/Library/Fonts/Supplemental/Arial Black.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def build_custom_textures() -> dict[str, str]:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}

    # 1. Iconic Los Santos License Plate: MAR LOS SANTOS 92 / 3NBB B10
    p_plate = TEX_DIR / "plate_3nbb_b10.png"
    img = Image.new("RGB", (512, 256), "#e8eef2")
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([10, 10, 502, 246], radius=22, fill="#edf3f6", outline="#0f172a", width=8)
    dr.rounded_rectangle([20, 20, 492, 236], radius=16, fill="#e6f0f2", outline="#1e3a5f", width=4)
    # Top sticker tags: MAR and 92
    dr.rectangle([38, 34, 108, 72], fill="#1d4ed8")
    dr.text((48, 41), "MAR", fill="#ffffff", font=_load_font(22))
    dr.rectangle([408, 34, 474, 72], fill="#dc2626")
    dr.text((422, 41), "92", fill="#ffffff", font=_load_font(22))
    # LOS SANTOS header
    f_hdr = _load_font(34)
    tb = dr.textbbox((0, 0), "LOS SANTOS", font=f_hdr)
    dr.text((256 - (tb[2] - tb[0]) / 2, 34), "LOS SANTOS", fill="#0b3b60", font=f_hdr)
    # Main plate code: 3NBB B10
    f_code = _load_font(86)
    tb = dr.textbbox((0, 0), "3NBB B10", font=f_code)
    dr.text((256 - (tb[2] - tb[0]) / 2, 106), "3NBB B10", fill="#0c2d48", font=f_code)
    # Corner screw holes
    for sx, sy in ((46, 212), (466, 212)):
        dr.ellipse([sx - 8, sy - 8, sx + 8, sy + 8], fill="#334155")
    img.save(p_plate)
    paths["plate"] = str(p_plate.resolve())

    # 2. Neon "LIQUOR" Storefront Sign
    p_liq = TEX_DIR / "sign_liquor.png"
    img = Image.new("RGB", (512, 192), "#1e1035")
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, 500, 180], radius=18, fill="#2e1065", outline="#f472b6", width=8)
    f_big = _load_font(84)
    tb = dr.textbbox((0, 0), "LIQUOR", font=f_big)
    dr.text((256 - (tb[2] - tb[0]) / 2, 44), "LIQUOR", fill="#facc15", font=f_big)
    img.save(p_liq)
    paths["liquor"] = str(p_liq.resolve())

    # 3. Neon "24/7 MARKET" Sign
    p_mkt = TEX_DIR / "sign_247.png"
    img = Image.new("RGB", (512, 192), "#0c2538")
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([12, 12, 500, 180], radius=18, fill="#0f3448", outline="#38bdf8", width=8)
    f_big = _load_font(76)
    tb = dr.textbbox((0, 0), "24/7 CLUB", font=f_big)
    dr.text((256 - (tb[2] - tb[0]) / 2, 48), "24/7 CLUB", fill="#4ade80", font=f_big)
    img.save(p_mkt)
    paths["club"] = str(p_mkt.resolve())

    # 4. Los Santos Police Dept Sign
    p_lspd = TEX_DIR / "sign_lspd.png"
    img = Image.new("RGB", (768, 160), "#102a24")
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([8, 8, 760, 152], radius=10, fill="#133a30", outline="#6ee7b7", width=6)
    f_lspd = _load_font(54)
    tb = dr.textbbox((0, 0), "LOS SANTOS POLICE", font=f_lspd)
    dr.text((384 - (tb[2] - tb[0]) / 2, 46), "LOS SANTOS POLICE", fill="#d1fae5", font=f_lspd)
    img.save(p_lspd)
    paths["lspd"] = str(p_lspd.resolve())

    # 5. US Flag banner hanging above Police HQ
    p_flag = TEX_DIR / "us_flag.png"
    img = Image.new("RGB", (512, 320), "#f8fafc")
    dr = ImageDraw.Draw(img)
    sh = 320 / 13.0
    for i in range(13):
        if i % 2 == 0:
            dr.rectangle([0, int(i * sh), 512, int((i + 1) * sh)], fill="#b91c1c")
    dr.rectangle([0, 0, 210, int(7 * sh)], fill="#1e3a8a")
    for r in range(5):
        for c in range(6):
            cx = 20 + c * 33
            cy = 18 + r * 32
            dr.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill="#f8fafc")
    img.save(p_flag)
    paths["flag"] = str(p_flag.resolve())

    return paths


# ---------------------------------------------------------------------------
# story_stage Geometry Helpers
# ---------------------------------------------------------------------------

def box(id_: str, pos, size, color="#cbd5e1", **kw) -> dict:
    d = {"id": id_, "shape": "box", "position": list(pos), "size": list(size), "color": color}
    d.update(kw)
    return d


def cyl(id_: str, pos, d_xz: float, h: float, color="#94a3b8", **kw) -> dict:
    d = {"id": id_, "shape": "cylinder", "position": list(pos), "size": [d_xz, h, d_xz], "color": color}
    d.update(kw)
    return d


def sphere(id_: str, pos, diameter: float, color="#fef08a", **kw) -> dict:
    d = {"id": id_, "shape": "sphere", "position": list(pos), "size": [diameter, diameter, diameter], "color": color}
    d.update(kw)
    return d


def light(id_: str, pos, color="#ffbe55", energy: float = 180.0, radius: float = 0.6) -> dict:
    return {
        "id": id_,
        "shape": "light",
        "position": list(pos),
        "color": color,
        "energy": energy,
        "radius": radius,
    }


def sign(id_: str, pos, size, image_path: str, **kw) -> dict:
    d = {
        "id": id_,
        "shape": "sign",
        "position": list(pos),
        "size": list(size),
        "image_path": image_path,
    }
    d.update(kw)
    return d


def group(id_: str, children: list[dict], pos=(0, 0, 0), **kw) -> dict:
    d = {"id": id_, "shape": "group", "position": list(pos), "children": children}
    d.update(kw)
    return d


def track(node: dict, channel: str, a, b, start=0.0, end=1.0, ease="smooth") -> dict:
    node.setdefault("tracks", []).append({
        "channel": channel, "from": list(a), "to": list(b),
        "start": start, "end": end, "ease": ease,
    })
    return node


# ---------------------------------------------------------------------------
# Roblox Characters (CJ, OG Loc / Jeffrey, Sweet, Big Smoke, Ryder)
# ---------------------------------------------------------------------------

def make_og_loc(
    pos=(0, 0, 0),
    rot_y: float = 0.0,
    face: str = "roblox_smile",
    anim: str = "idle",
    scale: float = 1.0,
    hand_targets: dict | None = None,
    keyframes: list | None = None,
    motion: dict | None = None,
    suitcase: str | None = None,
    head_yaw: float = 0.0,
) -> dict:
    a = {
        "id": "og_loc",
        "role": "og_loc",
        "robloxHead": True,
        "shirtless": True,
        "sleeveless": True,
        "color": "#5d3720",        # Shirtless dark brown torso
        "skin": "#5d3720",
        "pants": "#3b2218",        # Baggy dark brown pants
        "waistband": "#bae6fd",    # Iconic light-blue/white boxer waistband!
        "beltBuckle": "#facc15",   # Gold belt buckle
        "shoeColor": "#f8fafc",    # White sneakers
        "durag": True,             # Iconic B&W patterned tied bandana/durag!
        "goldChain": True,         # Chunky gold chain!
        "face": face,
        "position": list(pos),
        "rotation": rot_y,
        "scale": scale,
        "animation": anim,
    }
    if hand_targets:
        a["hand_targets"] = hand_targets
    if keyframes:
        a["keyframes"] = keyframes
    if motion:
        a["motion"] = motion
    if suitcase:
        a["suitcase"] = suitcase
    if head_yaw:
        a["headYaw"] = head_yaw
    return a


def make_cj(
    pos=(0, 0, 0),
    rot_y: float = 0.0,
    face: str = "serious",
    anim: str = "idle",
    scale: float = 1.04,
    hand_targets: dict | None = None,
    keyframes: list | None = None,
    motion: dict | None = None,
    seated: bool = False,
    head_yaw: float = 0.0,
) -> dict:
    a = {
        "id": "cj",
        "role": "cj",
        "robloxHead": True,
        "sleeveless": True,
        "tankTop": True,
        "color": "#111418",        # Black tank top (matches source clip!)
        "skin": "#663c24",
        "pants": "#1f241c",        # Dark olive/camo baggy cargo pants
        "waistband": "#e2e8f0",
        "shoeColor": "#f8fafc",
        "beanieColor": "#2d6a4f",  # Green Grove Street knit beanie
        "bandanaMask": "#166534",  # Green paisley face bandana!
        "silverChain": True,       # Silver dog-tag chain + neon green watch!
        "neonWatch": True,
        "face": face,
        "position": list(pos),
        "rotation": rot_y,
        "scale": scale,
        "animation": anim,
        "seated": seated,
    }
    if hand_targets:
        a["hand_targets"] = hand_targets
    if keyframes:
        a["keyframes"] = keyframes
    if motion:
        a["motion"] = motion
    if head_yaw:
        a["headYaw"] = head_yaw
    return a


def make_sweet(
    pos=(0, 0, 0),
    rot_y: float = 0.0,
    face: str = "serious",
    anim: str = "idle",
    scale: float = 1.04,
    hand_targets: dict | None = None,
    keyframes: list | None = None,
    seated: bool = False,
) -> dict:
    a = {
        "id": "sweet",
        "role": "sweet",
        "robloxHead": True,
        "shortSleeves": True,
        "whiteUndershirt": True,
        "color": "#16a34a",        # Bright Grove Street green tee
        "skin": "#623922",
        "pants": "#1e293b",        # Dark jeans
        "shoeColor": "#f8fafc",
        "capColor": "#22c55e",     # Bright green Grove Street baseball cap!
        "hair": "#181414",
        "face": face,
        "position": list(pos),
        "rotation": rot_y,
        "scale": scale,
        "animation": anim,
        "seated": seated,
    }
    if hand_targets:
        a["hand_targets"] = hand_targets
    if keyframes:
        a["keyframes"] = keyframes
    return a


def make_big_smoke(
    pos=(0, 0, 0),
    rot_y: float = 0.0,
    face: str = "roblox_chill",
    anim: str = "idle",
    scale: float = 1.10,
    seated: bool = False,
) -> dict:
    return {
        "id": "big_smoke",
        "role": "big_smoke",
        "robloxHead": True,
        "shortSleeves": True,
        "color": "#15803d",        # Grove Street green shirt
        "skin": "#5b341e",
        "pants": "#1f2937",
        "shoeColor": "#e2e8f0",
        "bowlerHat": True,         # Iconic black bowler hat!
        "glasses": True,
        "glassesColor": "#18181b",
        "hair": "#141414",
        "face": face,
        "position": list(pos),
        "rotation": rot_y,
        "scale": scale,
        "animation": anim,
        "seated": seated,
    }


def make_ryder(
    pos=(0, 0, 0),
    rot_y: float = 0.0,
    face: str = "serious",
    anim: str = "idle",
    scale: float = 0.98,
    seated: bool = False,
) -> dict:
    return {
        "id": "ryder",
        "role": "ryder",
        "robloxHead": True,
        "shortSleeves": False,
        "color": "#166534",        # Dark green jacket/shirt
        "skin": "#643b24",
        "pants": "#27272a",
        "shoeColor": "#f1f5f9",
        "capColor": "#18181b",     # Black baseball cap
        "shades": True,            # Dark sunglasses!
        "hair": "#141414",
        "face": face,
        "position": list(pos),
        "rotation": rot_y,
        "scale": scale,
        "animation": anim,
        "seated": seated,
    }


# ---------------------------------------------------------------------------
# Sweet's Iconic Turquoise-and-White Roblox Greenwood Sedan
# Local coords: car faces -Z (front at z = -4.2, rear at z = +4.2), wheel base y = 0
# ---------------------------------------------------------------------------

def build_greenwood_car(
    plate_tex: str,
    pos=(0, 0, 0),
    rot=(0, 0, 0),
    brake_glow: bool = False,
    door_open_anim: bool = False,
    include_driver_door_open: float = 0.0,
    prefix: str = "car",
) -> dict:
    turq = "#1ca7be"
    turq_dark = "#137a8e"
    white_roof = "#e8f1f5"
    chrome = "#cbd5e1"
    dark_int = "#0f172a"
    tire = "#14181f"
    tail_col = "#ff2b2b" if brake_glow else "#dc2626"
    tail_em = 4.5 if brake_glow else 2.2

    parts: list[dict] = [
        # Lower chassis + turquoise body + front hood + rear trunk
        box(f"{prefix}-chassis", (0, 0.72, 0), (3.55, 0.36, 8.10), "#18202c"),
        box(f"{prefix}-body-mid", (0, 1.48, 0.10), (3.72, 1.25, 8.20), turq),
        # Lower dark grime/rust trim strip (like source Greenwood!)
        box(f"{prefix}-trim-l", (-1.87, 0.96, 0.05), (0.04, 0.30, 5.20), turq_dark),
        box(f"{prefix}-trim-r", (1.87, 0.96, 0.05), (0.04, 0.30, 5.20), turq_dark),
        # Chrome side moldings
        box(f"{prefix}-mold-l", (-1.88, 1.56, 0.05), (0.05, 0.09, 7.60), chrome),
        box(f"{prefix}-mold-r", (1.88, 1.56, 0.05), (0.05, 0.09, 7.60), chrome),
        # Sculpted classic rounded hood & trunk deck
        box(f"{prefix}-hood", (0, 2.15, -2.55), (3.36, 0.24, 2.95), turq),
        box(f"{prefix}-hood-center", (0, 2.28, -2.45), (1.35, 0.14, 2.75), turq),
        box(f"{prefix}-trunk", (0, 2.12, 2.85), (3.42, 0.20, 2.35), turq),
        # White roof & pillars (classic Greenwood 2-tone, tall enough for blocky Roblox heads!)
        box(f"{prefix}-roof", (0, 3.78, 0.35), (3.24, 0.22, 3.75), white_roof),
        box(f"{prefix}-roof-trim", (0, 3.66, 0.35), (3.30, 0.08, 3.80), chrome),
        # A/B/C pillars
        box(f"{prefix}-pil-fl", (-1.52, 2.94, -1.28), (0.16, 1.56, 0.18), white_roof, rotation=[0.20, 0, 0]),
        box(f"{prefix}-pil-fr", (1.52, 2.94, -1.28), (0.16, 1.56, 0.18), white_roof, rotation=[0.20, 0, 0]),
        box(f"{prefix}-pil-ml", (-1.54, 2.94, 0.42), (0.14, 1.52, 0.18), white_roof),
        box(f"{prefix}-pil-mr", (1.54, 2.94, 0.42), (0.14, 1.52, 0.18), white_roof),
        box(f"{prefix}-pil-rl", (-1.52, 2.94, 2.04), (0.18, 1.56, 0.24), white_roof, rotation=[-0.18, 0, 0]),
        box(f"{prefix}-pil-rr", (1.52, 2.94, 2.04), (0.18, 1.56, 0.24), white_roof, rotation=[-0.18, 0, 0]),
        # Clean Roblox open-frame windshield with subtle tinted top sun-strip (zero alpha-dither noise!)
        box(f"{prefix}-ws-top", (0, 3.55, -1.42), (2.94, 0.22, 0.06), "#1e3a5f", rotation=[0.20, 0, 0]),
        box(f"{prefix}-ws-bot", (0, 2.22, -1.16), (2.98, 0.10, 0.08), chrome),
        box(f"{prefix}-rear-strip", (0, 3.55, 2.16), (2.92, 0.22, 0.06), "#1e3a5f", rotation=[-0.18, 0, 0]),
        # Interior seats & dashboard + steering wheel
        box(f"{prefix}-dash", (0, 1.98, -1.05), (2.96, 0.56, 0.72), dark_int),
        cyl(f"{prefix}-steer", (-0.68, 2.28, -0.78), 0.56, 0.08, "#1e293b", rotation=[1.25, 0, 0]),
        box(f"{prefix}-seat-front", (0, 1.56, 0.10), (2.88, 0.92, 0.65), "#1e293b"),
        box(f"{prefix}-seat-rear", (0, 1.62, 1.48), (2.88, 0.98, 0.68), "#1e293b"),
        # Chrome front grille, oval mouth, & chunky classic bumper
        box(f"{prefix}-grille-bg", (0, 1.38, -4.11), (2.55, 0.64, 0.12), "#0f172a"),
        box(f"{prefix}-grille-bar1", (0, 1.52, -4.17), (2.42, 0.08, 0.08), chrome),
        box(f"{prefix}-grille-bar2", (0, 1.38, -4.17), (2.42, 0.08, 0.08), chrome),
        box(f"{prefix}-grille-bar3", (0, 1.24, -4.17), (2.42, 0.08, 0.08), chrome),
        sphere(f"{prefix}-grille-bullet", (0, 1.38, -4.22), 0.44, chrome),
        box(f"{prefix}-bumper-f", (0, 0.88, -4.26), (3.88, 0.34, 0.44), chrome),
        box(f"{prefix}-bumper-r", (0, 0.90, 4.24), (3.86, 0.34, 0.40), chrome),
        # Iconic round chrome headlights & glowing bulbs
        cyl(f"{prefix}-hl-bezel-l", (-1.46, 1.72, -4.08), 0.76, 0.24, turq, rotation=[1.5708, 0, 0]),
        cyl(f"{prefix}-hl-bezel-r", (1.46, 1.72, -4.08), 0.76, 0.24, turq, rotation=[1.5708, 0, 0]),
        sphere(f"{prefix}-hl-l", (-1.46, 1.72, -4.18), 0.56, "#fef9c3", unlit=True, emission=3.6),
        sphere(f"{prefix}-hl-r", (1.46, 1.72, -4.18), 0.56, "#fef9c3", unlit=True, emission=3.6),
        # Headlight warm cone glow on ground ahead
        light(f"{prefix}-hl-light", (0, 1.65, -5.6), color="#ffe8a3", energy=220.0, radius=0.8),
        # Side mirrors
        sphere(f"{prefix}-mir-l", (-1.94, 2.28, -1.10), 0.28, chrome),
        sphere(f"{prefix}-mir-r", (1.94, 2.28, -1.10), 0.28, chrome),
        # Glowing Red Taillights
        box(f"{prefix}-tl-l", (-1.52, 1.56, 4.14), (0.48, 0.36, 0.14), tail_col, unlit=True, emission=tail_em),
        box(f"{prefix}-tl-r", (1.52, 1.56, 4.14), (0.48, 0.36, 0.14), tail_col, unlit=True, emission=tail_em),
        # Crisp LOS SANTOS 3NBB B10 License Plates (front & rear!)
        sign(f"{prefix}-plate-front", (-0.56, 1.24, -4.24), (0.98, 0.48, 0.04), plate_tex, rotation=[0, math.pi, 0]),
        sign(f"{prefix}-plate-rear", (0.0, 1.30, 4.18), (0.98, 0.48, 0.04), plate_tex),
    ]

    # 4 Wheels with chrome hubcaps
    for wi, (wx, wz) in enumerate(((-1.82, -2.45), (1.82, -2.45), (-1.82, 2.35), (1.82, 2.35))):
        parts.append(cyl(f"{prefix}-tire-{wi}", (wx, 0.66, wz), 1.32, 0.48, tire, rotation=[0, 0, 1.5708]))
        cap_x = wx - 0.22 if wx < 0 else wx + 0.22
        parts.append(cyl(f"{prefix}-hub-{wi}", (cap_x, 0.66, wz), 0.72, 0.12, chrome, rotation=[0, 0, 1.5708]))

    # Hinged Driver Door (for Scene 8 when CJ steps out & slams the door!)
    if door_open_anim or include_driver_door_open != 0.0:
        door_piv = group(
            f"{prefix}-driver-door",
            [
                box(f"{prefix}-dd-panel", (0, 0, 0.92), (0.14, 1.24, 1.84), turq),
                box(f"{prefix}-dd-mold", (-0.08, 0.08, 0.92), (0.04, 0.09, 1.80), chrome),
                box(f"{prefix}-dd-top", (0, 1.56, 0.92), (0.10, 0.14, 1.82), white_roof),
                box(f"{prefix}-dd-front-p", (0, 1.08, 0.08), (0.10, 0.96, 0.14), white_roof),
                box(f"{prefix}-dd-rear-p", (0, 1.08, 1.76), (0.10, 0.96, 0.14), white_roof),
                box(f"{prefix}-dd-handle", (-0.10, 0.36, 1.48), (0.08, 0.10, 0.28), chrome),
            ],
            pos=(-1.88, 1.52, -1.25),
            rotation=[0, include_driver_door_open, 0],
        )
        if door_open_anim:
            track(door_piv, "rotation", (0, -0.95, 0), (0, -0.02, 0), start=0.05, end=0.52, ease="smooth")
        parts.append(door_piv)

    return group(f"{prefix}-root", parts, pos=pos, rotation=list(rot))


# ---------------------------------------------------------------------------
# Vintage Brown Leather Suitcase (for OG Loc on the stairs & sidewalk)
# ---------------------------------------------------------------------------

def build_suitcase(id_: str, pos=(0, 0, 0), rot=(0, 0, 0)) -> dict:
    return group(id_, [
        box(f"{id_}-body", (0, 0.66, 0), (1.68, 1.24, 0.56), "#5c3d22"),
        box(f"{id_}-trim1", (-0.52, 0.66, 0), (0.12, 1.28, 0.60), "#3b2412"),
        box(f"{id_}-trim2", (0.52, 0.66, 0), (0.12, 1.28, 0.60), "#3b2412"),
        box(f"{id_}-clasp1", (-0.52, 1.26, 0.30), (0.18, 0.14, 0.08), "#eab308"),
        box(f"{id_}-clasp2", (0.52, 1.26, 0.30), (0.18, 0.14, 0.08), "#eab308"),
        box(f"{id_}-handle", (0, 1.42, 0), (0.56, 0.14, 0.12), "#3b2412"),
        box(f"{id_}-sticker", (0.14, 0.52, 0.29), (0.28, 0.28, 0.02), "#facc15", rotation=[0, 0, 0.65]),
    ], pos=pos, rotation=list(rot))


# ---------------------------------------------------------------------------
# Palm Tree & Los Santos Night Streetlamp Props
# ---------------------------------------------------------------------------

def build_palm_tree(id_: str, pos=(0, 0, 0), height: float = 11.5, lean: float = 0.08) -> dict:
    parts = [
        cyl(f"{id_}-trunk1", (0, height * 0.25, 0), 0.72, height * 0.52, "#6b4c35", rotation=[lean * 0.5, 0, lean]),
        cyl(f"{id_}-trunk2", (lean * 2.2, height * 0.72, lean * 1.1), 0.56, height * 0.52, "#78573d", rotation=[lean, 0, lean * 1.4]),
    ]
    top_x = lean * 4.4
    top_y = height * 0.96
    top_z = lean * 2.2
    for fi in range(7):
        ang = (2.0 * math.pi * fi) / 7.0
        fx = top_x + math.cos(ang) * 2.15
        fz = top_z + math.sin(ang) * 2.15
        parts.append(box(
            f"{id_}-frond-{fi}",
            (fx, top_y - 0.15, fz),
            (3.6, 0.18, 0.95),
            "#15803d" if fi % 2 == 0 else "#166534",
            rotation=[0.0, -ang, -0.35],
        ))
    return group(id_, parts, pos=pos)


def build_streetlamp(id_: str, pos=(0, 0, 0), rot_y: float = 0.0, add_light: bool = True) -> dict:
    parts = [
        cyl(f"{id_}-pole", (0, 5.2, 0), 0.30, 10.4, "#64748b"),
        box(f"{id_}-arm", (1.25, 10.2, 0), (2.6, 0.20, 0.20), "#64748b", rotation=[0, 0, 0.12]),
        box(f"{id_}-hood", (2.45, 10.45, 0), (0.85, 0.22, 0.52), "#334155"),
        sphere(f"{id_}-bulb", (2.45, 10.22, 0), 0.62, "#ffbe3b", unlit=True, emission=5.5),
    ]
    if add_light:
        parts.append(light(f"{id_}-pt", (2.45, 9.3, 0), color="#ffae33", energy=340.0, radius=1.2))
    return group(id_, parts, pos=pos, rotation=[0, rot_y, 0])


def build_globe_lamp(id_: str, pos=(0, 0, 0), add_light: bool = True) -> dict:
    """Iconic white spherical globe lamp right outside Los Santos Police Station!"""
    parts = [
        box(f"{id_}-pedestal", (0, 1.4, 0), (1.55, 2.8, 1.55), "#2e6b58"),
        cyl(f"{id_}-pole", (0, 4.4, 0), 0.32, 3.8, "#386b66"),
        sphere(f"{id_}-globe", (0, 6.65, 0), 1.32, "#fffbeb", unlit=True, emission=5.8),
    ]
    if add_light:
        parts.append(light(f"{id_}-pt", (0, 6.65, 0.5), color="#fff4d2", energy=380.0, radius=1.1))
    return group(id_, parts, pos=pos)


# ---------------------------------------------------------------------------
# Environment 1: Los Santos Night Boulevard (Scrolling Driving Set, Scenes 1-5)
# ---------------------------------------------------------------------------

def build_driving_boulevard(
    tex: dict[str, str],
    scroll_z: float = 36.0,
    with_traffic_light: bool = True,
    with_neon_shops: bool = False,
    with_police_ahead: bool = False,
) -> list[dict]:
    nodes: list[dict] = []

    # Static dark asphalt road & sidewalks
    nodes.append(box("road-asphalt", (0, -0.15, -20), (18.0, 0.30, 150.0), "#1f2530"))
    nodes.append(box("sidewalk-l", (-12.5, 0.08, -20), (7.0, 0.36, 150.0), "#4b5563"))
    nodes.append(box("sidewalk-r", (12.5, 0.08, -20), (7.0, 0.36, 150.0), "#4b5563"))

    # Scrolling street elements moving toward +Z (giving high-speed forward driving sensation!)
    scroll_children: list[dict] = []
    # Double yellow centerlines + dashed white lane markers
    for i in range(18):
        z = 16.0 - i * 7.0
        scroll_children.append(box(f"yl-a-{i}", (-0.18, 0.02, z), (0.14, 0.02, 5.4), "#eab308"))
        scroll_children.append(box(f"yl-b-{i}", (0.18, 0.02, z), (0.14, 0.02, 5.4), "#eab308"))
        scroll_children.append(box(f"wl-l-{i}", (-4.8, 0.02, z), (0.16, 0.02, 2.8), "#94a3b8"))
        scroll_children.append(box(f"wl-r-{i}", (4.8, 0.02, z), (0.16, 0.02, 2.8), "#94a3b8"))

    # Streetlamps & Palm trees along both sidewalks
    for i in range(7):
        z = 14.0 - i * 16.0
        scroll_children.append(build_streetlamp(f"sl-l-{i}", (-9.4, 0.25, z), rot_y=0.0, add_light=(i in (1, 2, 3))))
        scroll_children.append(build_streetlamp(f"sl-r-{i}", (9.4, 0.25, z - 8.0), rot_y=math.pi, add_light=(i in (1, 2))))
        scroll_children.append(build_palm_tree(f"pt-l-{i}", (-13.0, 0.25, z - 6.0), height=11.5, lean=-0.06))
        scroll_children.append(build_palm_tree(f"pt-r-{i}", (13.0, 0.25, z - 2.0), height=12.0, lean=0.07))

    # Stylized Los Santos night buildings along both sides
    b_colors = ("#2b3847", "#3a2e45", "#243d39", "#3c342b", "#273549")
    for i in range(6):
        z = 10.0 - i * 18.0
        for side, sx in (("l", -21.5), ("r", 21.5)):
            bh = 11.0 + (i % 3) * 5.0
            bc = b_colors[(i + (1 if side == "r" else 0)) % len(b_colors)]
            scroll_children.append(box(f"bldg-{side}-{i}", (sx, bh / 2.0, z), (10.5, bh, 14.0), bc))
            # Lit warm/cyan windows
            wx = sx + (5.32 if side == "l" else -5.32)
            for wr in range(3):
                for wc in range(3):
                    lit = ((i + wr + wc) % 3 != 0)
                    wcol = "#fde68a" if (wr + i) % 2 == 0 else "#7dd3fc"
                    scroll_children.append(box(
                        f"win-{side}-{i}-{wr}-{wc}",
                        (wx, 3.2 + wr * 3.0, z - 4.0 + wc * 4.0),
                        (0.12, 1.45, 2.0),
                        wcol if lit else "#111827",
                        unlit=lit,
                        emission=2.0 if lit else 0.0,
                    ))

    if with_traffic_light:
        tz = -36.0
        scroll_children.extend([
            box("tl-post-l", (-9.8, 4.8, tz), (0.48, 9.6, 0.48), "#b8b09c"),
            box("tl-post-r", (9.8, 4.8, tz), (0.48, 9.6, 0.48), "#b8b09c"),
            box("tl-beam", (0, 9.2, tz), (20.2, 0.44, 0.44), "#b8b09c"),
            box("tl-box", (0, 9.2, tz + 0.35), (2.4, 0.88, 0.55), "#18181b"),
            sphere("tl-green", (-0.65, 9.2, tz + 0.65), 0.46, "#22c55e", unlit=True, emission=6.0),
            sphere("tl-amber", (0.0, 9.2, tz + 0.65), 0.42, "#3f3f46"),
            sphere("tl-red", (0.65, 9.2, tz + 0.65), 0.42, "#3f3f46"),
        ])

    if with_neon_shops:
        scroll_children.append(sign("neon-liq-1", (-15.8, 5.2, -12.0), (6.5, 2.4, 0.14), tex["liquor"], rotation=[0, math.pi / 2, 0]))
        scroll_children.append(sign("neon-club-1", (15.8, 5.6, -24.0), (6.8, 2.4, 0.14), tex["club"], rotation=[0, -math.pi / 2, 0]))
        scroll_children.append(sign("neon-liq-2", (-15.8, 5.2, -44.0), (6.5, 2.4, 0.14), tex["liquor"], rotation=[0, math.pi / 2, 0]))
        scroll_children.append(box("neon-strip-p1", (-15.7, 3.6, -12.0), (0.16, 0.25, 13.0), "#e879f9", unlit=True, emission=4.0))
        scroll_children.append(box("neon-strip-c1", (15.7, 3.8, -24.0), (0.16, 0.25, 13.0), "#38bdf8", unlit=True, emission=4.0))

    if with_police_ahead:
        # Green-lit Los Santos Police HQ waiting at the end of the boulevard!
        pz = -56.0
        scroll_children.extend([
            box("ahead-pd", (0, 8.5, pz), (28.0, 17.0, 8.0), "#25594c"),
            box("ahead-pd-arch", (0, 4.4, pz + 4.12), (6.2, 5.2, 0.20), "#fef3c7", unlit=True, emission=3.0),
            sign("ahead-pd-sign", (0, 10.6, pz + 4.2), (12.5, 2.4, 0.12), tex["lspd"]),
            box("ahead-steps", (0, 1.2, pz + 6.5), (12.0, 2.4, 5.0), "#6b7280"),
            light("ahead-pd-glow", (0, 9.0, pz + 8.0), color="#4ade80", energy=480.0, radius=3.0),
        ])

    scroll_grp = group("scrolling-city", scroll_children, pos=(0, 0, 0))
    if scroll_z != 0.0:
        track(scroll_grp, "position", (0, 0, 0), (0, 0, scroll_z), start=0.0, end=1.0, ease="linear")
    nodes.append(scroll_grp)

    # Distant starry skyline backdrop
    sky_nodes: list[dict] = []
    for si in range(28):
        sx = -42.0 + ((si * 19) % 84)
        sy = 16.0 + ((si * 13) % 24)
        sz = -82.0 - (si % 4) * 5.0
        sky_nodes.append(sphere(f"star-{si}", (sx, sy, sz), 0.45, "#f8fafc", unlit=True, emission=3.5))
    nodes.append(group("night-stars", sky_nodes))

    return nodes


# ---------------------------------------------------------------------------
# Environment 2: Pershing Square / Los Santos Police Station Exterior (Scenes 6-13)
# Coordinate system:
#   - Police Station facade sits at Z = -12.0 (facing +Z toward street)
#   - Concrete steps rise from Z = -4.2 (Y = 0) up to Z = -10.8 (Y = 2.40)
#   - Sidewalk runs Z = -4.2 to Z = +2.8 (Y = 0.0)
#   - Street runs Z = +2.8 to Z = +18.0 (Y = -0.15)
#   - Sweet's turquoise Greenwood is parked along the curb at (X = +2.6, Y = 0, Z = +5.2), facing +X (rotation = -pi/2)
#   - Iconic White Globe Lamp at (X = -2.8, Y = 0, Z = -3.8) right beside the steps!
# ---------------------------------------------------------------------------

def build_police_plaza(tex: dict[str, str]) -> list[dict]:
    nodes: list[dict] = []

    # Sidewalk & Street & Lawn planter
    nodes.append(box("plaza-street", (0, -0.32, 12.0), (64.0, 0.34, 22.0), "#1f2730"))
    nodes.append(box("plaza-yellow-1", (0, -0.14, 11.2), (64.0, 0.02, 0.16), "#eab308"))
    nodes.append(box("plaza-yellow-2", (0, -0.14, 11.55), (64.0, 0.02, 0.16), "#eab308"))
    nodes.append(box("plaza-curb", (0, -0.08, 2.85), (64.0, 0.24, 0.45), "#64748b"))
    nodes.append(box("plaza-sidewalk", (0, -0.15, -3.5), (64.0, 0.30, 12.8), "#647a74"))
    # Green lawn planters flanking the steps
    nodes.append(box("lawn-r", (11.0, 0.12, -7.2), (9.5, 0.30, 7.2), "#14532d"))
    nodes.append(box("lawn-curb-r", (11.0, 0.14, -3.5), (9.8, 0.36, 0.42), "#94a3b8"))
    nodes.append(box("bush-r1", (8.8, 1.05, -6.2), (2.8, 1.8, 2.4), "#166534"))
    nodes.append(box("bush-r2", (12.4, 1.25, -7.4), (3.4, 2.2, 2.8), "#15803d"))

    # Concrete Grand Steps (6 crisp steps from Y=0.0 up to Y=2.40, Z=-4.0 back to Z=-10.2)
    step_nodes: list[dict] = []
    for si in range(6):
        sy = (si + 1) * 0.40
        sz = -4.2 - si * 1.05
        step_nodes.append(box(f"step-{si}", (0.0, sy / 2.0, sz), (10.4, sy, 1.10), "#787c76" if si % 2 == 0 else "#6d716b"))
    # Landing top platform
    step_nodes.append(box("step-landing", (0.0, 1.20, -11.2), (14.0, 2.40, 3.2), "#737872"))
    # Sloped stone stair cheek walls (emerald-tinted concrete matching GTA SA!)
    step_nodes.append(box("stair-wall-l", (-5.55, 1.65, -7.2), (0.85, 3.30, 7.2), "#2f7560", rotation=[-0.32, 0, 0]))
    step_nodes.append(box("stair-wall-r", (5.55, 1.65, -7.2), (0.85, 3.30, 7.2), "#2f7560", rotation=[-0.32, 0, 0]))
    nodes.append(group("police-steps", step_nodes))

    # Classical Emerald-Lit Los Santos Police HQ Facade (matching key_22.5.png & key_33.5.png!)
    pd_nodes: list[dict] = [
        box("pd-main-wall", (0, 10.5, -13.2), (38.0, 21.0, 2.2), "#276654"),
        box("pd-wing-r", (19.0, 10.5, -6.5), (2.2, 21.0, 14.0), "#215a4a"),
        # Cornice & classical pilasters
        box("pd-cornice-mid", (0, 11.4, -12.0), (38.6, 0.75, 0.85), "#35826c"),
        box("pd-cornice-top", (0, 20.6, -12.0), (38.8, 1.10, 1.15), "#3b8f77"),
        # Iconic glowing warm-white arched multipane doorway window!
        box("pd-door-frame", (-1.5, 6.2, -12.05), (6.6, 7.6, 0.45), "#1a473b"),
        box("pd-door-lower", (-1.5, 4.0, -11.98), (5.6, 3.4, 0.25), "#0f172a"),
        box("pd-door-transom", (-1.5, 7.45, -11.95), (5.8, 3.3, 0.16), "#fef3c7", unlit=True, emission=3.4),
        # Multipane window mullions on transom
        box("pd-mull-h1", (-1.5, 6.8, -11.84), (5.85, 0.14, 0.08), "#142620"),
        box("pd-mull-h2", (-1.5, 7.9, -11.84), (5.85, 0.14, 0.08), "#142620"),
        box("pd-mull-v1", (-3.1, 7.45, -11.84), (0.14, 3.35, 0.08), "#142620"),
        box("pd-mull-v2", (-1.5, 7.45, -11.84), (0.14, 3.35, 0.08), "#142620"),
        box("pd-mull-v3", (0.1, 7.45, -11.84), (0.14, 3.35, 0.08), "#142620"),
        # Police HQ banner & US Flag overhanging the steps!
        sign("pd-sign", (6.2, 12.6, -11.88), (10.5, 2.1, 0.12), tex["lspd"]),
        sign("pd-flag", (-2.2, 13.8, -10.8), (4.6, 2.9, 0.08), tex["flag"], rotation=[0.42, 0.12, 0.08]),
    ]
    # Classical columns & dark tall rectangular windows across main wall & right wing
    for cx in (-14.0, -7.2, 3.2, 9.8, 16.2):
        pd_nodes.append(box(f"pd-col-{cx}", (cx, 10.5, -11.95), (1.15, 20.5, 0.72), "#33806a"))
    for wy in (6.5, 14.5):
        for wx in (5.2, 8.2, 11.8, 14.8, -10.5, -13.5):
            pd_nodes.append(box(f"pd-win-{wx}-{wy}", (wx, wy, -12.02), (1.95, 3.4, 0.18), "#0f201d"))
            pd_nodes.append(box(f"pd-wsill-{wx}-{wy}", (wx, wy - 1.78, -11.92), (2.20, 0.22, 0.36), "#3b8f77"))
    for wy in (6.5, 14.5):
        for wz in (-10.2, -6.8, -3.4):
            pd_nodes.append(box(f"pd-rwin-{wz}-{wy}", (17.85, wy, wz), (0.18, 3.4, 1.95), "#0f201d"))
    # Emerald-green uplight flooding the Police Station facade
    pd_nodes.append(light("pd-green-wash", (0.0, 6.5, -5.5), color="#5eead4", energy=420.0, radius=2.5))
    nodes.append(group("police-hq", pd_nodes))

    # Iconic White Spherical Globe Lamps right next to the steps (one sits directly between OG Loc & CJ in Scenes 11-12!)
    nodes.append(build_globe_lamp("pd-globe-lamp", pos=(3.45, 0.0, -3.55), add_light=True))
    nodes.append(build_globe_lamp("pd-globe-lamp-l", pos=(-5.85, 0.0, -3.55), add_light=False))

    # Palm trees & warm amber streetlamps on the curb and across the street
    nodes.append(build_palm_tree("plaza-palm-1", (11.5, 0.1, -4.5), height=13.5, lean=-0.05))
    nodes.append(build_palm_tree("plaza-palm-2", (-11.0, 0.1, -2.5), height=12.8, lean=0.06))
    nodes.append(build_palm_tree("plaza-palm-3", (12.5, 0.0, 17.5), height=14.0, lean=-0.06))
    nodes.append(build_palm_tree("plaza-palm-4", (-9.5, 0.0, 18.2), height=13.0, lean=0.07))
    nodes.append(build_streetlamp("plaza-sl-1", (-7.5, 0.0, 2.2), rot_y=-math.pi / 2, add_light=True))
    nodes.append(build_streetlamp("plaza-sl-2", (9.5, 0.0, 2.2), rot_y=-math.pi / 2, add_light=True))
    nodes.append(build_streetlamp("plaza-sl-opp1", (-3.5, 0.0, 18.5), rot_y=math.pi / 2, add_light=False))
    nodes.append(build_streetlamp("plaza-sl-opp2", (14.0, 0.0, 18.5), rot_y=math.pi / 2, add_light=False))

    # Across-the-street Pershing Square high-rise & park trees (visible in reverse shot Scene 13 & Scene 8!)
    opp_nodes: list[dict] = [
        box("opp-tower-1", (-12.0, 14.0, 28.0), (16.0, 28.0, 10.0), "#2d4054"),
        box("opp-tower-2", (10.0, 10.5, 29.5), (18.0, 21.0, 10.0), "#253b4a"),
        box("opp-tree-1", (2.5, 5.2, 22.0), (7.5, 7.8, 6.0), "#14532d"),
        cyl("opp-trunk-1", (2.5, 2.0, 22.0), 1.2, 4.0, "#4a3222"),
    ]
    for wy in range(4):
        for wx in range(5):
            lit = ((wy + wx) % 3 == 0)
            opp_nodes.append(box(
                f"opp-win-{wy}-{wx}",
                (-17.0 + wx * 2.5, 5.0 + wy * 5.0, 22.9),
                (1.2, 2.2, 0.16),
                "#bae6fd" if lit else "#0f172a",
                unlit=lit,
                emission=1.8 if lit else 0.0,
            ))
    nodes.append(group("opposite-skyline", opp_nodes))

    # Starry Los Santos Night Sky
    stars = []
    for si in range(26):
        sx = -38.0 + ((si * 23) % 76)
        sy = 16.0 + ((si * 11) % 22)
        sz = -28.0 if si % 2 == 0 else 36.0
        stars.append(sphere(f"pstar-{si}", (sx, sy, sz), 0.42, "#f8fafc", unlit=True, emission=3.2))
    nodes.append(group("plaza-stars", stars))

    return nodes


# ---------------------------------------------------------------------------
# Scene Lighting Presets (Crisp Stylized GTA Night — Vivid & Phone-Readable!)
# ---------------------------------------------------------------------------

def base_night_scene(
    start: float,
    duration: float,
    label: str,
    cam_p,
    cam_t,
    cam_ep=None,
    cam_et=None,
    fov: float = 48.0,
    sun_energy: float = 2.05,
    sun_color: str = "#d9ecff",
    sun_pos=(10.0, 18.0, 14.0),
    fill_energy: float = 0.85,
    rim_energy: float = 340.0,
    shake: float = 0.0,
    handheld: bool = True,
) -> dict:
    sc = {
        "label": label,
        "start": round(start, 3),
        "duration": round(duration, 3),
        "environment": "story",
        "background": "#091326",
        "bgStrength": 0.48,
        "sunEnergy": sun_energy,
        "sunColor": sun_color,
        "sunPos": list(sun_pos),
        "fillEnergy": fill_energy,
        "rimEnergy": rim_energy,
        "camera": "story",
        "cameraPosition": list(cam_p),
        "cameraTarget": list(cam_t),
        "fov": fov,
        "handheld": handheld,
        "shake": shake,
    }
    if cam_ep is not None:
        sc["cameraEndPosition"] = list(cam_ep)
    if cam_et is not None:
        sc["cameraEndTarget"] = list(cam_et)
    return sc


def stage_prop(nodes: list[dict]) -> list[dict]:
    return [{"type": "story_stage", "nodes": nodes}]


# ---------------------------------------------------------------------------
# Full 13-Scene Beat-Accurate Storyboard (0.00s -> 40.00s)
# ---------------------------------------------------------------------------

def build_scene_plan(tex: dict[str, str]) -> dict:
    scenes: list[dict] = []

    # Seated 4-man crew inside the Greenwood when car is at origin facing -Z (rot_y=pi)
    # At scale=0.66 and seatDrop=0.68, head center sits at Y=2.63 & even Big Smoke's bowler hat sits cleanly under Y=3.66 roof!
    def crew_in_driving_car(offset_x: float = 0.0, offset_z: float = 0.0) -> list[dict]:
        return [
            make_cj(pos=(-0.72 + offset_x, 0.0, -0.15 + offset_z), rot_y=math.pi, face="serious", anim="speak", scale=0.66, seated=True),
            make_sweet(pos=(0.72 + offset_x, 0.0, -0.15 + offset_z), rot_y=math.pi, face="roblox_smile", anim="dynamic_talk", scale=0.66, seated=True),
            make_big_smoke(pos=(-0.72 + offset_x, 0.0, 1.15 + offset_z), rot_y=math.pi, face="roblox_talk", anim="speak", scale=0.68, seated=True),
            make_ryder(pos=(0.72 + offset_x, 0.0, 1.15 + offset_z), rot_y=math.pi, face="serious", anim="chill_nod", scale=0.64, seated=True),
        ]

    # 1. 0.00 - 4.30: GTA Classic Third-Person Chase Cam ("Hey, it ain't Jeffrey no more. It's OG Loc!")
    car1 = build_greenwood_car(tex["plate"], pos=(0, 0, 0), rot=(0, 0, 0), prefix="car1")
    track(car1, "position", (0.25, 0.0, 0.0), (-0.30, 0.04, -0.8), start=0.0, end=0.55)
    track(car1, "position", (-0.30, 0.04, -0.8), (0.15, 0.0, -0.4), start=0.55, end=1.0)
    track(car1, "rotation", (0, 0.03, 0), (0, -0.04, 0), start=0.0, end=1.0)
    s1 = base_night_scene(
        0.00, 4.30, "01_gta_chase_drive_intro",
        cam_p=[0.0, 5.45, 14.5], cam_t=[0.0, 2.35, -14.0],
        cam_ep=[0.35, 5.15, 13.6], cam_et=[-0.2, 2.45, -16.0],
        fov=54, sun_energy=2.25,
    )
    s1["props"] = stage_prop(build_driving_boulevard(tex, scroll_z=40.0, with_traffic_light=True) + [car1])
    s1["actors"] = crew_in_driving_car()
    scenes.append(s1)

    # 2. 4.30 - 6.40: Hood-Cam Through Windshield ("OG Loc?") — CJ skeptical, Sweet hyping!
    car2 = build_greenwood_car(tex["plate"], pos=(0, 0, 0), rot=(0, 0, 0), prefix="car2")
    track(car2, "position", (0, 0.0, 0), (0, 0.05, 0), start=0.0, end=0.5)
    track(car2, "position", (0, 0.05, 0), (0, 0.0, 0), start=0.5, end=1.0)
    s2 = base_night_scene(
        4.30, 2.10, "02_hood_cam_og_loc_huh",
        cam_p=[-0.85, 3.25, -6.95], cam_t=[0.0, 2.65, 0.45],
        cam_ep=[-0.45, 3.15, -6.25], cam_et=[0.0, 2.68, 0.45],
        fov=46, sun_energy=2.55, sun_pos=[-6.0, 14.0, -14.0], fill_energy=1.15,
    )
    s2["props"] = stage_prop(build_driving_boulevard(tex, scroll_z=24.0, with_traffic_light=False, with_neon_shops=True) + [car2])
    s2["actors"] = [
        make_cj(pos=(-0.72, 0.0, -0.15), rot_y=math.pi + 0.16, face="shocked", anim="speak", scale=0.66, seated=True, head_yaw=-0.28),
        make_sweet(pos=(0.72, 0.0, -0.15), rot_y=math.pi - 0.18, face="roblox_smile", anim="dynamic_talk", scale=0.66, seated=True),
        make_big_smoke(pos=(-0.72, 0.05, 1.15), rot_y=math.pi + 0.08, face="roblox_talk", anim="speak", scale=0.68, seated=True),
        make_ryder(pos=(0.72, 0.05, 1.15), rot_y=math.pi - 0.08, face="serious", anim="chill_nod", scale=0.64, seated=True),
    ]
    scenes.append(s2)

    # 3. 6.40 - 10.20: 3/4 Side Tracking Shot Past Neon Liquor & 24/7 Storefronts
    car3 = build_greenwood_car(tex["plate"], pos=(0, 0, 0), rot=(0, -0.14, 0), prefix="car3")
    track(car3, "rotation", (0, -0.16, 0), (0, 0.08, 0), start=0.0, end=1.0)
    track(car3, "position", (0.8, 0, 0), (-0.6, 0.03, -0.5), start=0.0, end=1.0)
    s3 = base_night_scene(
        6.40, 3.80, "03_neon_corner_cruising",
        cam_p=[7.8, 4.6, 8.8], cam_t=[-0.4, 2.2, -2.5],
        cam_ep=[6.5, 4.2, 7.2], cam_et=[-0.8, 2.1, -4.0],
        fov=52, sun_energy=2.25,
    )
    s3["props"] = stage_prop(build_driving_boulevard(tex, scroll_z=42.0, with_traffic_light=False, with_neon_shops=True) + [car3])
    s3["actors"] = crew_in_driving_car()
    scenes.append(s3)

    # 4. 10.20 - 13.80: Low-Angle Quarter-Front Hero Shot ("Anything he could to get thrown in jail for...")
    car4 = build_greenwood_car(tex["plate"], pos=(0, 0, 0), rot=(0, 0.06, 0), prefix="car4")
    track(car4, "position", (-0.3, 0, 0), (0.35, 0.04, 0), start=0.0, end=1.0)
    s4 = base_night_scene(
        10.20, 3.60, "04_low_quarter_jail_roast",
        cam_p=[-6.4, 2.65, -8.2], cam_t=[0.2, 2.15, 0.2],
        cam_ep=[-5.6, 2.95, -7.2], cam_et=[0.1, 2.30, 0.4],
        fov=50, sun_energy=2.35, sun_pos=[-8.0, 14.0, -12.0], fill_energy=1.10,
    )
    s4["props"] = stage_prop(build_driving_boulevard(tex, scroll_z=38.0, with_traffic_light=False, with_neon_shops=True) + [car4])
    s4["actors"] = crew_in_driving_car()
    scenes.append(s4)

    # 5. 13.80 - 17.80: GTA Chase Cam Braking into Pershing Square Police HQ ("Joyriding, parking fines...")
    car5 = build_greenwood_car(tex["plate"], pos=(0, 0, 0), rot=(0, 0, 0), brake_glow=True, prefix="car5")
    track(car5, "position", (0.2, 0, 0), (0.0, 0, -4.5), start=0.0, end=0.85, ease="smooth")
    track(car5, "rotation", (0, 0, 0), (0.035, 0, 0), start=0.65, end=0.92)  # Nose dip on braking!
    track(car5, "rotation", (0.035, 0, 0), (0.0, 0, 0), start=0.92, end=1.0)
    s5 = base_night_scene(
        13.80, 4.00, "05_approach_police_hq_brake",
        cam_p=[0.0, 5.4, 14.2], cam_t=[0.0, 2.8, -18.0],
        cam_ep=[0.6, 4.7, 9.2], cam_et=[0.0, 3.0, -22.0],
        fov=54, sun_energy=2.25,
    )
    s5["props"] = stage_prop(build_driving_boulevard(tex, scroll_z=32.0, with_traffic_light=True, with_police_ahead=True) + [car5])
    s5["actors"] = crew_in_driving_car(offset_z=-1.6)
    scenes.append(s5)

    # -----------------------------------------------------------------------
    # CUTSCENE AT LOS SANTOS POLICE STATION (17.80s -> 40.00s)
    # Exact cuts matched to source reel: 17.80, 22.433, 25.00, 27.50, 30.50, 32.80, 38.167
    # -----------------------------------------------------------------------

    # 6. 17.80 - 22.433: ICONIC FRONT BUMPER & PLATE CLOSE-UP ("Hey, there that fool go! / Look at this fool, man...")
    # Matches key_18.0.png! Entire 3NBB B10 plate + headlights + grille + 4 homies peering cleanly through windshield!
    car6 = build_greenwood_car(tex["plate"], pos=(0.0, 0.0, 5.2), rot=(0, math.pi, 0), prefix="car6")
    s6 = base_night_scene(
        17.80, 4.633, "06_bumper_plate_3nbb_b10",
        cam_p=[-0.25, 2.35, 15.60], cam_t=[0.0, 2.15, 7.60],
        cam_ep=[-0.15, 2.50, 14.55], cam_et=[0.0, 2.25, 7.60],
        fov=48, sun_energy=2.45, sun_pos=[-6.0, 12.0, 18.0], fill_energy=1.15,
    )
    s6["props"] = stage_prop(build_police_plaza(tex) + [car6])
    # Crew seated cleanly inside car facing +Z toward camera (peering out windshield!)
    s6["actors"] = [
        make_cj(pos=(0.72, 0.0, 5.35), rot_y=0.0, face="serious", anim="chill_nod", scale=0.66, seated=True),
        make_sweet(pos=(-0.72, 0.0, 5.35), rot_y=0.0, face="roblox_talk", anim="speak", scale=0.66, seated=True),
        make_big_smoke(pos=(0.72, 0.08, 4.05), rot_y=0.0, face="roblox_chill", anim="speak", scale=0.68, seated=True),
        make_ryder(pos=(-0.72, 0.08, 4.05), rot_y=0.0, face="serious", anim="dynamic_talk", scale=0.64, seated=True),
    ]
    scenes.append(s6)

    # 7. 22.433 - 25.00: OG LOC FLEXING ON POLICE STATION STEPS ("Perpetrating like he bangin'! Think he hard...")
    # Exact match to key_22.5.png & contact_2.png 22.5-24.5s — generous framing showing stairs, glowing arch & suitcase!
    suit7 = build_suitcase("suit7", pos=(1.65, 0.80, -5.25), rot=(0, 0.25, 0))
    s7 = base_night_scene(
        22.433, 2.567, "07_og_loc_steps_flex",
        cam_p=[-1.25, 2.50, 5.40], cam_t=[0.10, 4.15, -5.60],
        cam_ep=[-0.75, 2.65, 4.45], cam_et=[0.15, 4.25, -5.60],
        fov=51, sun_energy=2.35, sun_pos=[6.0, 14.0, 12.0], fill_energy=1.15, rim_energy=380.0,
    )
    s7["props"] = stage_prop(build_police_plaza(tex) + [suit7])
    # OG Loc standing on step 2 (Y=0.80, Z=-5.4), throwing BOTH HANDS UP throwing fake gang signs & flexing!
    s7["actors"] = [
        make_og_loc(
            pos=(-0.25, 0.80, -5.45), rot_y=0.12, face="roblox_smile", anim="hero_pose", scale=1.05,
            keyframes=[
                {"t": 0.0, "pos": [-0.25, 0.80, -5.45], "rot": 0.12},
                {"t": 0.35, "pos": [-0.25, 0.80, -5.45], "rot": -0.18},
                {"t": 0.72, "pos": [-0.15, 0.80, -5.30], "rot": 0.28},
                {"t": 1.0, "pos": [-0.10, 0.80, -5.25], "rot": 0.15},
            ],
            hand_targets={
                "left": {"keys": [
                    [0.00, [-1.85, 3.65, -4.95]],
                    [0.24, [-1.45, 6.25, -4.80]],   # Throws gang signs high!
                    [0.50, [-1.95, 5.85, -4.70]],   # Waves cockily!
                    [0.78, [-1.55, 4.75, -4.55]],   # Flexes bicep!
                    [1.00, [-1.70, 4.55, -4.60]],
                ]},
                "right": {"keys": [
                    [0.00, [1.45, 3.65, -4.95]],
                    [0.24, [1.05, 6.30, -4.80]],    # Both hands thrown up!
                    [0.50, [1.65, 5.90, -4.65]],
                    [0.78, [1.30, 5.15, -4.50]],    # Puffing chest / flexing!
                    [1.00, [1.40, 4.85, -4.55]],
                ]},
            },
        ),
    ]
    scenes.append(s7)

    # 8. 25.00 - 27.50: CJ STEPS OUT OF TURQUOISE CAR & SLAMS DOOR!
    # Exact match to key_25.5.png! Full turquoise Greenwood + CJ slamming door + Sweet walking around back!
    car8 = build_greenwood_car(tex["plate"], pos=(0.4, 0.0, 4.8), rot=(0, math.pi / 2, 0), door_open_anim=True, prefix="car8")
    s8 = base_night_scene(
        25.00, 2.50, "08_cj_steps_out_slams_door",
        cam_p=[-3.8, 2.45, 17.2], cam_t=[1.4, 2.75, 5.2],
        cam_ep=[-2.9, 2.65, 16.0], cam_et=[1.7, 2.85, 5.2],
        fov=51, sun_energy=2.40, sun_pos=[-8.0, 14.0, 18.0], fill_energy=1.15,
    )
    s8["props"] = stage_prop(build_police_plaza(tex) + [car8])
    s8["actors"] = [
        # CJ standing right beside driver door, reaching to slam it shut, then turning toward the station!
        make_cj(
            pos=(1.95, 0.0, 7.25), rot_y=math.pi - 0.35, face="serious", anim="speak", scale=1.04,
            keyframes=[
                {"t": 0.0, "pos": [1.75, 0.0, 7.35], "rot": math.pi - 0.25},
                {"t": 0.52, "pos": [1.95, 0.0, 7.45], "rot": math.pi - 0.55},
                {"t": 1.0, "pos": [2.25, 0.0, 6.85], "rot": math.pi + 0.15},
            ],
            hand_targets={
                "right": {"keys": [
                    [0.00, [0.35, 2.55, 7.20]],    # Pushing open door inward!
                    [0.50, [0.55, 2.45, 6.62]],    # Slams door shut!
                    [0.85, [1.55, 2.65, 6.95]],    # Pulls hand back casually
                    [1.00, [1.75, 2.50, 6.80]],
                ]},
            },
        ),
        # Sweet stepping out around rear of car (visible in background right of key_25.5.png!)
        make_sweet(
            pos=(4.95, 0.0, 4.10), rot_y=math.pi, face="serious", anim="walk", scale=1.02,
            keyframes=[
                {"t": 0.0, "pos": [4.90, 0.0, 4.90], "rot": math.pi},
                {"t": 1.0, "pos": [5.00, 0.0, 2.60], "rot": math.pi - 0.2},
            ],
        ),
    ]
    scenes.append(s8)

    # 9. 27.50 - 30.50: OG LOC GRABS SUITCASE & SWAGGERS DOWN STEPS ("I know that fool can't be serious.")
    # Exact match to contact_2.png 27.5s -> 30.5s! Clean full-body framing with stairs & glowing doorway!
    suit9 = build_suitcase("suit9", pos=(1.15, 0.80, -5.25), rot=(0, 0.25, 0))
    track(suit9, "position", (1.15, 0.80, -5.25), (1.15, 0.80, -5.25), start=0.0, end=0.22)
    track(suit9, "position", (1.15, 0.80, -5.25), (1.10, 1.35, -4.60), start=0.22, end=0.45)
    track(suit9, "position", (1.10, 1.35, -4.60), (0.95, 0.85, -2.50), start=0.45, end=0.78)
    track(suit9, "position", (0.95, 0.85, -2.50), (0.85, 0.60, -0.45), start=0.78, end=1.00)
    s9 = base_night_scene(
        27.50, 3.00, "09_og_loc_grabs_suitcase_descends",
        cam_p=[-1.60, 2.55, 5.85], cam_t=[0.15, 3.50, -4.80],
        cam_ep=[-1.15, 2.65, 6.25], cam_et=[0.15, 2.95, -2.20],
        fov=51, sun_energy=2.35, sun_pos=[6.0, 14.0, 14.0], fill_energy=1.15,
    )
    s9["props"] = stage_prop(build_police_plaza(tex) + [suit9])
    s9["actors"] = [
        make_og_loc(
            pos=(-0.20, 0.80, -5.45), rot_y=0.10, face="roblox_smile", anim="walk", scale=1.05,
            keyframes=[
                {"t": 0.00, "pos": [-0.20, 0.80, -5.45], "rot": 0.32},
                {"t": 0.25, "pos": [0.05, 0.80, -5.20], "rot": 0.35},
                {"t": 0.55, "pos": [0.00, 0.40, -3.70], "rot": 0.05},
                {"t": 0.80, "pos": [-0.05, 0.00, -2.25], "rot": -0.05},
                {"t": 1.00, "pos": [-0.10, 0.00, -0.55], "rot": 0.02},
            ],
            hand_targets={
                "right": {"keys": [
                    [0.00, [0.95, 2.35, -5.15]],
                    [0.24, [1.15, 2.05, -5.20]],    # Grabs suitcase handle!
                    [0.45, [1.10, 2.65, -4.55]],
                    [0.78, [0.95, 2.15, -2.45]],
                    [1.00, [0.85, 1.90, -0.40]],
                ]},
            },
        ),
    ]
    scenes.append(s9)

    # 10. 30.50 - 32.80: OG LOC CROSSES SIDEWALK TOWARD CJ & CREW ("Hey, what's happening with you, Jeffrey?")
    # Exact match to key_31.5.png! Camera on -Z side looking toward +Z -> +X is LEFT on screen, -X is RIGHT on screen!
    # So put OG Loc on +X (screen LEFT) striding toward CJ on -X (screen RIGHT) near the turquoise car!
    car10 = build_greenwood_car(tex["plate"], pos=(-5.2, 0.0, 5.2), rot=(0, -math.pi / 2, 0), prefix="car10")
    suit10 = build_suitcase("suit10", pos=(3.4, 0.65, 0.55), rot=(0, -1.50, 0))
    track(suit10, "position", (3.4, 0.65, 0.55), (0.85, 0.58, 0.72), start=0.0, end=1.0, ease="smooth")
    s10 = base_night_scene(
        30.50, 2.30, "10_sidewalk_approach_cj",
        cam_p=[1.8, 3.40, -10.8], cam_t=[-0.4, 2.85, 1.0],
        cam_ep=[1.1, 3.40, -10.0], cam_et=[-0.5, 2.85, 1.0],
        fov=54, sun_energy=2.35, sun_pos=[6.0, 15.0, -8.0], fill_energy=1.15,
    )
    s10["props"] = stage_prop(build_police_plaza(tex) + [car10, suit10])
    s10["actors"] = [
        # OG Loc striding from screen-left (+X) -> center with suitcase!
        make_og_loc(
            pos=(2.8, 0.0, -0.15), rot_y=-1.45, face="roblox_smile", anim="walk", scale=1.04,
            keyframes=[
                {"t": 0.0, "pos": [2.8, 0.0, -0.15], "rot": -1.45},
                {"t": 1.0, "pos": [0.35, 0.0, 0.10], "rot": -1.48},
            ],
            hand_targets={
                "left": {"keys": [
                    [0.0, [3.35, 1.95, 0.52]],
                    [1.0, [0.85, 1.88, 0.70]],
                ]},
            },
        ),
        # CJ standing screen-right (-X), facing left toward OG Loc, extending friendly greeting hand!
        make_cj(
            pos=(-2.35, 0.0, 0.45), rot_y=1.45, face="roblox_smile", anim="speak", scale=1.04,
            hand_targets={
                "left": {"keys": [
                    [0.0, [-1.45, 2.55, 0.35]],
                    [0.65, [-0.95, 3.25, 0.25]],
                    [1.0, [-0.80, 3.15, 0.20]],
                ]},
            },
        ),
        # Sweet & Big Smoke standing behind CJ on the sidewalk
        make_sweet(pos=(-3.65, 0.0, 2.35), rot_y=1.55, face="serious", anim="idle", scale=1.02),
        make_big_smoke(pos=(-4.85, 0.0, 1.25), rot_y=1.65, face="roblox_chill", anim="idle", scale=1.06),
    ]
    scenes.append(s10)

    # 11. 32.80 - 34.70: TIGHT TWO-SHOT UNDER GLOBE LAMP — DAP-UP & SUITCASE DROP!
    # Exact match to key_33.5.png! Both actors fully framed + glowing white Globe Lamp shining right between them!
    suit11 = build_suitcase("suit11", pos=(1.35, 0.55, 0.65), rot=(0, 1.45, 0))
    track(suit11, "position", (1.35, 0.55, 0.65), (1.35, 0.0, 0.65), start=0.42, end=0.82, ease="smooth")
    s11 = base_night_scene(
        32.80, 1.90, "11_dap_up_and_suitcase_drop",
        cam_p=[3.35, 3.55, 9.10], cam_t=[3.25, 3.65, -1.20],
        cam_ep=[3.30, 3.50, 8.55], cam_et=[3.20, 3.60, -1.20],
        fov=48, sun_energy=2.45, sun_pos=[6.0, 14.0, 16.0], fill_energy=1.20, rim_energy=380.0,
    )
    s11["props"] = stage_prop(build_police_plaza(tex) + [suit11])
    s11["actors"] = [
        # OG Loc: steps in, daps CJ's hand at t=0.35, then drops suitcase & shifts to offended!
        make_og_loc(
            pos=(1.75, 0.0, 0.05), rot_y=1.35, face="angry", anim="apologize", scale=1.04,
            keyframes=[
                {"t": 0.00, "pos": [1.65, 0.0, 0.05], "rot": 1.35},
                {"t": 0.40, "pos": [2.00, 0.0, 0.05], "rot": 1.40},
                {"t": 0.78, "pos": [1.95, -0.32, 0.10], "rot": 1.25},  # Bends down setting suitcase!
                {"t": 1.00, "pos": [1.95, -0.18, 0.10], "rot": 1.35},
            ],
            hand_targets={
                "left": {"keys": [
                    [0.00, [2.75, 3.15, 0.25]],
                    [0.35, [3.30, 3.35, 0.35]],   # Slaps/daps CJ's hand!
                    [0.65, [2.85, 2.85, 0.30]],
                    [1.00, [2.75, 3.10, 0.25]],
                ]},
                "right": {"keys": [
                    [0.00, [1.45, 1.85, 0.65]],
                    [0.45, [1.40, 1.55, 0.65]],
                    [0.80, [1.40, 1.32, 0.65]],   # Sets suitcase firmly on pavement!
                    [1.00, [1.80, 2.25, 0.55]],
                ]},
            },
        ),
        # CJ foreground right: extends warm handshake ("Hey, what's happening with you, Jeffrey?")
        make_cj(
            pos=(4.65, 0.0, 0.55), rot_y=-1.42, face="roblox_smile", anim="speak", scale=1.05,
            hand_targets={
                "right": {"keys": [
                    [0.00, [3.60, 3.25, 0.42]],
                    [0.35, [3.30, 3.35, 0.35]],   # Handshake contact!
                    [0.75, [3.70, 3.10, 0.45]],
                    [1.00, [3.85, 2.95, 0.48]],
                ]},
            },
        ),
    ]
    scenes.append(s11)

    # 12. 34.70 - 38.167: OG LOC BLOWS UP & FLEXES WILDLY ("Hey, man, it's OG Loc, homie — OG LOC!!")
    # Exact match to key_35.5.png! Both OG Loc & CJ cleanly framed with glowing white Globe Lamp between them!
    suit12 = build_suitcase("suit12", pos=(1.35, 0.0, 0.65), rot=(0, 1.45, 0))
    s12 = base_night_scene(
        34.70, 3.467, "12_its_og_loc_homie_blowup",
        cam_p=[3.30, 3.55, 8.65], cam_t=[3.25, 3.75, -1.20],
        cam_ep=[3.20, 3.60, 7.95], cam_et=[3.15, 3.85, -1.20],
        fov=48, sun_energy=2.50, sun_pos=[6.0, 14.0, 16.0], fill_energy=1.22, rim_energy=400.0,
        shake=0.14,
    )
    s12["props"] = stage_prop(build_police_plaza(tex) + [suit12])
    s12["actors"] = [
        # OG Loc pops straight up, jabs finger, throws BOTH ARMS UP flexing wildly, yells "OG LOC!"
        make_og_loc(
            pos=(1.95, 0.0, 0.08), rot_y=1.35, face="angry", anim="dynamic_talk", scale=1.04,
            keyframes=[
                {"t": 0.00, "pos": [1.95, -0.15, 0.08], "rot": 1.35},
                {"t": 0.14, "pos": [2.10, 0.08, 0.08], "rot": 1.48},   # Pops up hyped!
                {"t": 0.45, "pos": [2.20, 0.00, 0.05], "rot": 1.25},   # Throws arms up flexing!
                {"t": 0.72, "pos": [2.35, 0.06, 0.10], "rot": 1.55},   # Leans right into CJ's face on "OG LOC!"
                {"t": 1.00, "pos": [2.25, 0.00, 0.08], "rot": 1.45},
            ],
            hand_targets={
                "left": {"keys": [
                    [0.00, [2.85, 3.30, 0.25]],
                    [0.18, [3.40, 4.35, 0.28]],   # Jabs hand toward CJ ("Hey man!")
                    [0.42, [2.85, 5.25, 0.05]],   # Flexes high ("it's OG Loc, homie!")
                    [0.65, [3.50, 4.55, 0.30]],   # Emphatic double wave ("OG LOC!")
                    [0.85, [2.95, 5.35, 0.15]],
                    [1.00, [3.30, 4.40, 0.25]],
                ]},
                "right": {"keys": [
                    [0.00, [2.50, 2.85, 0.55]],
                    [0.20, [2.70, 4.80, 0.68]],   # Throws right arm up flexing!
                    [0.45, [3.00, 5.30, 0.60]],
                    [0.70, [3.40, 4.20, 0.55]],   # Slashes hand down on "OG LOC!"
                    [0.88, [2.80, 5.15, 0.62]],
                    [1.00, [3.15, 4.10, 0.52]],
                ]},
            },
        ),
        # CJ steps back slightly, raising hands defensively ("Whoa chill!")
        make_cj(
            pos=(4.65, 0.0, 0.55), rot_y=-1.45, face="shocked", anim="idle", scale=1.05,
            keyframes=[
                {"t": 0.00, "pos": [4.65, 0.0, 0.55], "rot": -1.45},
                {"t": 0.55, "pos": [4.85, 0.0, 0.58], "rot": -1.48},
                {"t": 1.00, "pos": [5.00, 0.0, 0.62], "rot": -1.45},
            ],
            hand_targets={
                "right": {"keys": [
                    [0.00, [3.85, 2.95, 0.45]],
                    [0.35, [3.85, 3.65, 0.38]],
                    [0.75, [4.05, 3.95, 0.42]],
                    [1.00, [4.15, 3.85, 0.45]],
                ]},
                "left": {"keys": [
                    [0.00, [4.25, 2.85, 0.95]],
                    [0.50, [4.15, 3.55, 0.92]],
                    [1.00, [4.30, 3.75, 0.98]],
                ]},
            },
        ),
    ]
    scenes.append(s12)

    # 13. 38.167 - 40.00: REVERSE ANGLE ON CJ + SWEET + BIG SMOKE + RYDER ("Ah, ah, my bad!")
    # Exact match to key_38.5.png! Camera positioned cleanly in front of the globe lamp (Z=-2.75 > -3.55) so ZERO pole blocks CJ!
    s13 = base_night_scene(
        38.167, round(TOTAL_DURATION - 38.167, 3), "13_reverse_crew_my_bad",
        cam_p=[3.25, 3.35, -2.75], cam_t=[3.25, 3.25, 5.50],
        cam_ep=[3.30, 3.35, -2.35], cam_et=[3.25, 3.25, 5.50],
        fov=54, sun_energy=2.45, sun_pos=[-6.0, 14.0, -14.0], fill_energy=1.20, rim_energy=360.0,
    )
    s13["props"] = stage_prop(build_police_plaza(tex))
    s13["actors"] = [
        # CJ center foreground: backing off slightly with BOTH HANDS raised sheepishly ("Ah, ah, my bad!")
        make_cj(
            pos=(3.20, 0.0, 3.85), rot_y=math.pi - 0.15, face="remorseful", anim="speak", scale=1.04,
            keyframes=[
                {"t": 0.0, "pos": [3.15, 0.0, 3.65], "rot": math.pi - 0.20},
                {"t": 1.0, "pos": [3.35, 0.0, 4.15], "rot": math.pi - 0.10},
            ],
            hand_targets={
                "left": {"keys": [
                    [0.0, [4.05, 3.55, 2.95]],
                    [0.5, [4.25, 3.95, 2.85]],
                    [1.0, [4.15, 3.60, 3.05]],
                ]},
                "right": {"keys": [
                    [0.0, [2.25, 3.55, 3.05]],
                    [0.5, [2.10, 3.95, 2.95]],
                    [1.0, [2.35, 3.60, 3.15]],
                ]},
            },
        ),
        # Sweet on screen-RIGHT (X = 1.15, bright green cap & green tee, completely deadpan!) — matches key_38.5.png!
        make_sweet(pos=(1.15, 0.0, 4.75), rot_y=math.pi + 0.12, face="serious", anim="chill_nod", scale=1.04),
        # Big Smoke & Ryder on screen-LEFT behind CJ (green tees, bowler hat & black cap + shades!)
        make_big_smoke(pos=(4.65, 0.0, 5.45), rot_y=math.pi - 0.15, face="roblox_chill", anim="idle", scale=1.06),
        make_ryder(pos=(5.75, 0.0, 4.85), rot_y=math.pi - 0.28, face="serious", anim="idle", scale=0.98),
    ]
    scenes.append(s13)

    return {
        "title": "The Moment We Realized Jeffrey Was Never Going to Be a Real Gangster (Roblox Style)",
        "duration": TOTAL_DURATION,
        "background": "#091326",
        "lazyScenes": True,
        "scenes": scenes,
    }


# ---------------------------------------------------------------------------
# Synced Dialogue Captions & Top Hook Banner (.ass, Shorts Safe Zone)
# ---------------------------------------------------------------------------

def fmt_ass_time(sec: float) -> str:
    cs = max(0, round(sec * 100))
    h = cs // 360000
    m = (cs % 360000) // 6000
    s = (cs % 6000) // 100
    frac = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{frac:02d}"


def build_ass_captions() -> str:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookBox,Arial Black,50,&H00FFFFFF,&H0000E5FF,&H00000000,&HC0000000,-1,0,0,0,100,100,0,0,3,16,0,8,75,75,145,1
Style: Dialogue,Arial Black,58,&H00FFFFFF,&H0000D7FF,&H000B1220,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,2,70,70,340,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # Top hook banner for the first 4.5s (scroll-stopper matching the original reel's meme caption!)
    events = [
        (0.00, 4.50, "HookBox", "The moment we realized Jeffrey\\Nwas never going to be a real gangster"),
        (0.55, 4.25, "Dialogue", "Hey, it ain't Jeffrey no more.\\NIt's {\\c&H0000E5FF&}OG Loc!"),
        (4.35, 6.00, "Dialogue", "{\\c&H0000E5FF&}OG Loc?"),
        (6.10, 7.95, "Dialogue", "Oh yeah, he's a {\\c&H004ADE80&}real gangster{\\c&H00FFFFFF&} now."),
        (8.10, 10.10, "Dialogue", "I see. And what'd he do?"),
        (10.20, 13.70, "Dialogue", "Anything he could to get thrown\\Nin jail for. For his career."),
        (13.85, 17.55, "Dialogue", "Joyriding, parking fines\\Nor some other bullshit."),
        (18.25, 19.85, "Dialogue", "Hey, there that fool go!"),
        (20.20, 22.25, "Dialogue", "Look at this fool, man..."),
        (22.55, 23.95, "Dialogue", "Perpetrating like he bangin'!"),
        (24.00, 24.95, "Dialogue", "Think he hard..."),
        (25.75, 27.30, "Dialogue", "Boy, I tell you..."),
        (27.55, 29.95, "Dialogue", "I know that fool can't be serious."),
        (31.15, 34.50, "Dialogue", "Hey, what's happening with you,\\N{\\c&H0000E5FF&}Jeffrey?"),
        (34.65, 38.05, "Dialogue", "Hey, man, it's {\\c&H0000E5FF&}OG Loc{\\c&H00FFFFFF&}, homie —\\N{\\c&H0000E5FF&}OG LOC!!"),
        (38.18, 39.95, "Dialogue", "Ah, ah, my bad!"),
    ]
    lines = [header]
    for st, en, style, text in events:
        lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},{style},,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tex = build_custom_textures()
    plan = build_scene_plan(tex)
    (OUT_DIR / "scene_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (OUT_DIR / "captions.ass").write_text(build_ass_captions(), encoding="utf-8")
    cur = 0.0
    for sc in plan["scenes"]:
        assert abs(sc["start"] - cur) < 0.01, f"Gap at {sc['label']}: {sc['start']} vs {cur}"
        cur = sc["start"] + sc["duration"]
    assert abs(cur - TOTAL_DURATION) < 0.02, f"End mismatch: {cur} vs {TOTAL_DURATION}"
    print(f"Built {len(plan['scenes'])} scenes ({cur:.3f}s) -> {OUT_DIR}")


if __name__ == "__main__":
    main()
