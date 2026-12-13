#!/usr/bin/env python3
"""Build scene_plan.json, custom textures, and synced captions.ass for the
Roblox-style 3D remake of 'Kaon sa taba' (Kapares Mami TV, 56.77s)."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "kaon_sa_taba_roblox"
TEX_DIR = OUT_DIR / "custom_tex"
TOTAL_DURATION = 56.77


# ---------------------------------------------------------------------------
# Custom Pillow Textures (Sticker wall collage matching the real stall)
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


def build_sticker_wall_texture(path: Path) -> str:
    """Create a vibrant Roblox-style street-food sticker wall panel blending into the grey wall."""
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), "#8c96a2")
    draw = ImageDraw.Draw(img)

    # Subtle concrete panel seam lines
    for x in (256, 512, 768):
        draw.line([(x, 0), (x, h)], fill="#7b8591", width=3)
    draw.line([(0, 256), (w, 256)], fill="#7b8591", width=2)

    rng = random.Random(42)
    palette = [
        ("#ef4444", "#ffffff"), ("#facc15", "#111827"), ("#3b82f6", "#ffffff"),
        ("#22c55e", "#111827"), ("#f97316", "#ffffff"), ("#ec4899", "#ffffff"),
        ("#14b8a6", "#ffffff"), ("#a855f7", "#ffffff"), ("#ffffff", "#1e293b"),
        ("#111827", "#facc15"),
    ]
    labels = [
        "PARES", "MAMI", "TABA!", "SOLID", "UNLI", "SHEESH", "VIP",
        "20KG", "HOT", "GOAT", "YUM", "BEEP", "MOTO", "OK!", "TOP 1",
        "BROTH", "BEEF", "FOOD", "PH", "TV", "STAR", "100%", "WOW", "PRO",
    ]
    font_sm = _load_font(20)
    font_md = _load_font(26)

    for i in range(60):
        col = i % 10
        row = i // 10
        cx = 92 + col * 86 + rng.randint(-18, 18)
        cy = 56 + row * 72 + rng.randint(-14, 14)
        bg, fg = palette[i % len(palette)]
        kind = i % 3
        if kind == 0:
            r = rng.randint(22, 32)
            draw.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3], fill="#f8fafc")
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg)
            txt = labels[i % len(labels)][:4]
            tb = draw.textbbox((0, 0), txt, font=font_sm)
            draw.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2 - 2), txt, fill=fg, font=font_sm)
        elif kind == 1:
            rw = rng.randint(34, 48)
            rh = rng.randint(17, 23)
            draw.rounded_rectangle([cx - rw - 3, cy - rh - 3, cx + rw + 3, cy + rh + 3], radius=6, fill="#f8fafc")
            draw.rounded_rectangle([cx - rw, cy - rh, cx + rw, cy + rh], radius=5, fill=bg)
            txt = labels[i % len(labels)]
            tb = draw.textbbox((0, 0), txt, font=font_sm)
            draw.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2 - 2), txt, fill=fg, font=font_sm)
        else:
            s = rng.randint(18, 26)
            draw.rectangle([cx - s - 3, cy - s - 3, cx + s + 3, cy + s + 3], fill="#ffffff")
            draw.rectangle([cx - s, cy - s, cx + s, cy + s], fill=bg)
            draw.ellipse([cx - s + 7, cy - s + 7, cx + s - 7, cy + s - 7], fill=fg)

    bx, by = 450, 145
    draw.rounded_rectangle([bx - 114, by - 34, bx + 114, by + 34], radius=10, fill="#ffffff")
    draw.rounded_rectangle([bx - 108, by - 28, bx + 108, by + 28], radius=8, fill="#111827")
    txt = "KAPARES MAMI"
    tb = draw.textbbox((0, 0), txt, font=font_md)
    draw.text((bx - (tb[2] - tb[0]) / 2, by - (tb[3] - tb[1]) / 2 - 2), txt, fill="#facc15", font=font_md)

    img.save(path)
    return str(path.resolve())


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


def hollow_rim_ring(prefix: str, y: float, radius: float, thickness: float, height: float, color: str, segs: int = 16) -> list[dict]:
    """Build a crisp hollow circular metallic rim from radial segments so pot interior is never occluded!"""
    out = []
    seg_w = (2.0 * math.pi * radius / segs) * 1.18
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        rx = math.cos(ang) * radius
        rz = math.sin(ang) * radius
        out.append(box(
            f"{prefix}-rim-{i}",
            (rx, y, rz),
            (thickness, height, seg_w),
            color,
            rotation=[0.0, -ang, 0.0],
        ))
    return out


# ---------------------------------------------------------------------------
# Waist-High Stall Dimensions (matches real Filipino pares cart proportions!)
# Vendor stands behind counter (Y=0..5.86 at scale 1.10 -> torso Y=2.2..4.3, head Y=5.1)
# Countertop is Y=1.88, left pot rim=2.82, giant pot rim=2.98 -> entire olive shirt visible!
# ---------------------------------------------------------------------------

COUNTER_Y = 1.88
LEFT_POT_POS = (-2.60, COUNTER_Y, 0.45)    # Medium pot of 20kg beef laman
RIGHT_POT_POS = (1.35, COUNTER_Y, 0.95)    # GIANT wide cauldron of unli taba
LEFT_POT_H = 0.94
RIGHT_POT_H = 1.08


def build_stall_shell(sticker_tex: str) -> list[dict]:
    nodes: list[dict] = []

    # Ground floor
    nodes.append(box("floor", (0, -0.15, 0), (28, 0.3, 24), "#383e46"))

    # Back industrial grey concrete wall + side walls
    nodes.append(box("wall-back", (0, 6.2, -4.15), (26, 13.5, 0.4), "#8c96a2"))
    nodes.append(box("wall-left", (-10.5, 6.2, 1.5), (0.4, 13.5, 16.0), "#7b8591"))
    nodes.append(box("wall-right", (10.5, 6.2, 1.5), (0.4, 13.5, 16.0), "#7b8591"))

    # Sticker wall collage panel mounted flush behind the vendor (visible above his shoulders!)
    nodes.append({
        "id": "sticker-collage",
        "shape": "sign",
        "image_path": sticker_tex,
        "position": [0.25, 5.45, -3.91],
        "size": [6.4, 3.2, 0.06],
    })

    # Hanging dark apron/jacket on wall hook (just right of sticker cluster)
    nodes.append(group("wall-jacket", [
        box("jkt-body", (0, 0, 0), (0.85, 2.45, 0.32), "#181c22"),
        box("jkt-fold", (0.24, -0.15, 0.12), (0.44, 2.00, 0.22), "#242a34"),
        box("jkt-hook", (0, 1.32, -0.05), (0.14, 0.18, 0.22), "#cbd5e1"),
    ], pos=(3.35, 5.85, -3.78)))

    # Wooden wall shelf on upper right holding the black dual-speaker karaoke boombox!
    nodes.append(group("wall-shelf-speaker", [
        box("shelf-back", (0, 0.85, -0.56), (2.55, 2.35, 0.12), "#d6c396"),
        box("shelf-bot", (0, -0.28, 0), (2.55, 0.14, 1.20), "#c9b382"),
        box("shelf-mid", (0, 0.92, 0), (2.55, 0.12, 1.18), "#c9b382"),
        box("shelf-top", (0, 2.02, 0), (2.55, 0.14, 1.20), "#c9b382"),
        box("shelf-side-l", (-1.24, 0.88, 0), (0.12, 2.35, 1.20), "#b59d6c"),
        box("shelf-side-r", (1.24, 0.88, 0), (0.12, 2.35, 1.20), "#b59d6c"),
        # Black dual-woofer speaker
        box("spk-body", (0.04, 0.30, 0.08), (1.95, 0.98, 0.88), "#141820"),
        cyl("spk-woofer-l", (-0.46, 0.30, 0.52), 0.66, 0.08, "#2c3545", rotation=[1.5708, 0, 0]),
        cyl("spk-cone-l", (-0.46, 0.30, 0.54), 0.38, 0.06, "#0b0f14", rotation=[1.5708, 0, 0]),
        cyl("spk-woofer-r", (0.46, 0.30, 0.52), 0.66, 0.08, "#2c3545", rotation=[1.5708, 0, 0]),
        cyl("spk-cone-r", (0.46, 0.30, 0.54), 0.38, 0.06, "#0b0f14", rotation=[1.5708, 0, 0]),
        box("spk-led", (0.04, 0.70, 0.52), (0.44, 0.10, 0.04), "#38bdf8"),
        cyl("shelf-cup", (-0.50, 1.22, 0.10), 0.48, 0.44, "#e2e8f0"),
        box("shelf-box", (0.44, 1.24, 0.05), (0.76, 0.48, 0.62), "#334155"),
    ], pos=(4.65, 5.55, -3.35)))

    # Stainless-steel modular food cart counter
    nodes.append(group("stainless-counter", [
        box("top-left", (-3.95, COUNTER_Y - 0.10, 1.05), (5.55, 0.20, 4.70), "#bac6d3"),
        box("top-mid", (1.60, COUNTER_Y - 0.10, 1.05), (5.45, 0.20, 4.70), "#c4d0dc"),
        box("top-right", (6.55, COUNTER_Y - 0.10, 1.05), (4.45, 0.20, 4.70), "#b8c4d1"),
        # Crisp stainless panel seam lines
        box("seam-1", (-1.15, COUNTER_Y + 0.005, 1.05), (0.07, 0.02, 4.72), "#334155"),
        box("seam-2", (4.35, COUNTER_Y + 0.005, 1.05), (0.07, 0.02, 4.72), "#334155"),
        box("seam-front", (1.2, COUNTER_Y + 0.005, 3.22), (17.0, 0.02, 0.06), "#475569"),
        # Lower stainless cabinet base
        box("cab-body", (1.2, COUNTER_Y / 2 - 0.08, 1.00), (16.8, COUNTER_Y - 0.16, 4.50), "#8e9ba9"),
        box("cab-lip", (1.2, COUNTER_Y - 0.22, 3.38), (17.0, 0.16, 0.12), "#7a8897"),
    ]))

    # Countertop accessories matching the real stall: tongs, brown rag, pink cloth, condiments, extra right pot
    nodes.append(group("tongs-and-rag", [
        box("rag-main", (-2.65, COUNTER_Y + 0.04, 2.70), (1.15, 0.08, 0.85), "#6b4432", rotation=[0, 0.22, 0]),
        box("tongs-arm1", (-3.15, COUNTER_Y + 0.05, 2.12), (0.92, 0.06, 0.11), "#cbd5e1", rotation=[0, 0.65, 0]),
        box("tongs-arm2", (-3.06, COUNTER_Y + 0.05, 2.22), (0.92, 0.06, 0.11), "#cbd5e1", rotation=[0, 0.48, 0]),
        box("pink-cloth", (-5.05, COUNTER_Y + 0.06, 2.05), (0.95, 0.12, 1.05), "#db2777", rotation=[0, -0.35, 0]),
    ]))

    nodes.append(group("stall-clutter", [
        box("condiment-tub", (-0.85, COUNTER_Y + 0.32, -0.45), (0.85, 0.64, 0.72), "#e2e8f0"),
        box("condiment-fill", (-0.85, COUNTER_Y + 0.62, -0.45), (0.76, 0.10, 0.62), "#d4b259"),
        cyl("jar-red", (-0.05, COUNTER_Y + 0.40, -0.68), 0.62, 0.80, "#b91c1c"),
        cyl("jar-red-cap", (-0.05, COUNTER_Y + 0.84, -0.68), 0.68, 0.14, "#f8fafc"),
        box("pink-tray", (4.15, COUNTER_Y + 0.34, -0.78), (1.10, 0.68, 0.90), "#ec4899"),
        # Stacked extra silver pot on far right edge
        cyl("extra-pot-bot", (4.95, COUNTER_Y + 0.58, 0.95), 2.40, 1.16, "#b8c5d3"),
        cyl("extra-pot-rim", (4.95, COUNTER_Y + 1.18, 0.95), 2.54, 0.12, "#d8e2ec"),
        cyl("extra-pot-lid1", (4.95, COUNTER_Y + 1.34, 0.95), 2.25, 0.24, "#ced8e3"),
        cyl("extra-pot-lid2", (4.95, COUNTER_Y + 1.52, 0.95), 1.45, 0.20, "#dce5ef"),
        box("extra-pot-hdl", (4.95, COUNTER_Y + 1.70, 0.95), (0.44, 0.14, 0.12), "#94a3b8"),
    ]))

    return nodes


def build_laman_pot(lid_mode: str = "off") -> list[dict]:
    """Left medium aluminum pot filled with dense 3D blocky beef chunks ('laman' - 20 kilos)."""
    px, py, pz = LEFT_POT_POS
    pot_h = LEFT_POT_H
    pot_d = 2.38

    kids = [
        # Main lower cylinder stops slightly below top so dark interior + beef sit cleanly inside hollow rim!
        cyl("laman-pot-body", (0, (pot_h - 0.12) / 2, 0), pot_d, pot_h - 0.12, "#bcc8d6"),
        cyl("laman-pot-base-fill", (0, pot_h - 0.08, 0), pot_d - 0.18, 0.12, "#4a3826"),
        # Side handles
        box("laman-hdl-l", (-pot_d / 2 - 0.14, pot_h - 0.24, 0), (0.28, 0.14, 0.56), "#94a3b8"),
        box("laman-hdl-r", (pot_d / 2 + 0.14, pot_h - 0.24, 0), (0.28, 0.14, 0.56), "#94a3b8"),
    ]
    kids.extend(hollow_rim_ring("laman", pot_h - 0.02, pot_d / 2 - 0.02, 0.14, 0.22, "#dbe4ee", segs=16))

    # Dense mound of 48 blocky 3D cooked beef chunks (laman)
    rng = random.Random(101)
    beef_cols = ["#9e8565", "#866d4f", "#b29a79", "#745c40", "#a68d6c", "#907658"]
    for i in range(48):
        ang = i * 2.39996
        rad = math.sqrt((i + 0.4) / 48.0) * (pot_d * 0.42)
        bx = math.cos(ang) * rad
        bz = math.sin(ang) * rad
        mound = (1.0 - (rad / (pot_d * 0.46)) ** 2) * 0.20
        sx = rng.uniform(0.24, 0.38)
        sy = rng.uniform(0.18, 0.26)
        sz = rng.uniform(0.24, 0.38)
        kids.append(box(
            f"beef-{i}",
            (bx, pot_h + 0.02 + mound, bz),
            (sx, sy, sz),
            beef_cols[i % len(beef_cols)],
            rotation=[rng.uniform(-0.22, 0.22), rng.uniform(0, 3.14), rng.uniform(-0.22, 0.22)],
        ))

    nodes = [group("laman-pot", kids, pos=(px, py, pz))]

    lid_kids = [
        cyl("llid-base", (0, 0.08, 0), pot_d + 0.08, 0.14, "#ced8e3"),
        cyl("llid-dome", (0, 0.24, 0), pot_d * 0.78, 0.22, "#dce5ef"),
        box("llid-hdl", (0, 0.44, 0), (0.46, 0.14, 0.12), "#94a3b8"),
    ]
    if lid_mode == "opening":
        lid_g = group("laman-lid", lid_kids, pos=(px, py + pot_h + 0.08, pz))
        track(lid_g, "position", (px, py + pot_h + 0.08, pz), (px - 0.65, py + pot_h + 1.35, pz + 0.10), start=0.20, end=0.58)
        track(lid_g, "position", (px - 0.65, py + pot_h + 1.35, pz + 0.10), (px - 2.25, py + 0.06, pz + 0.45), start=0.58, end=0.92)
        track(lid_g, "rotation", (0, 0, 0), (0.28, 0.15, 0.52), start=0.20, end=0.58)
        track(lid_g, "rotation", (0.28, 0.15, 0.52), (0.0, 0.0, 0.0), start=0.65, end=0.92)
        nodes.append(lid_g)
        strap_g = group("laman-strap", [
            box("lstrap-bar", (0, 0.30, 0), (pot_d + 0.24, 0.07, 0.12), "#18181b"),
        ], pos=(px, py + pot_h + 0.10, pz), visible=[0.0, 0.26])
        track(strap_g, "position", (px, py + pot_h + 0.10, pz), (px - 1.2, py + pot_h + 1.5, pz - 0.3), start=0.05, end=0.24)
        nodes.append(strap_g)
    else:
        nodes.append(group("laman-lid", lid_kids, pos=(px - 2.25, py + 0.04, pz + 0.45)))

    return nodes


def build_giant_taba_pot(
    lid_state: str = "strapped",   # strapped | unstrapping | patting | lifting | off
    plastic_state: str = "none",   # none | covering | peeling
    fat_state: str = "packed",     # packed | stirring_part1 | stirring_part2 | stirred_broth
    stir_phase: float = 0.0,
) -> list[dict]:
    """GIANT wide aluminum kaldero with hollow metallic rim, rich glossy dark pares broth,
    and 96 blocky 3D pale-yellow beef fat cubes ('taba') that dynamically part when stirred!"""
    px, py, pz = RIGHT_POT_POS
    pot_h = RIGHT_POT_H
    pot_d = 3.92

    # Outer cylindrical body stops BELOW broth level so broth & taba cubes are 100% VISIBLE inside the hollow rim!
    body_h = pot_h - 0.18
    broth_y = pot_h - 0.10  # top surface of dark pares broth = broth_y + 0.08 = pot_h - 0.02

    pot_kids = [
        cyl("taba-pot-body", (0, body_h / 2, 0), pot_d, body_h, "#bcc8d6"),
        # Thick aluminum side handles
        box("taba-hdl-l", (-pot_d / 2 - 0.18, pot_h - 0.24, 0), (0.34, 0.16, 0.72), "#94a3b8"),
        box("taba-hdl-r", (pot_d / 2 + 0.18, pot_h - 0.24, 0), (0.34, 0.16, 0.72), "#94a3b8"),
    ]
    # Hollow silver rim ring rising cleanly above broth level!
    pot_kids.extend(hollow_rim_ring("taba", pot_h - 0.04, pot_d / 2 - 0.02, 0.18, 0.28, "#dce5ef", segs=20))
    pot_kids.extend(hollow_rim_ring("taba-lip", pot_h + 0.08, pot_d / 2 + 0.04, 0.14, 0.08, "#edf2f7", segs=20))

    # RICH DARK GLOSSY PARES BROTH SURFACE — 100% visible, sitting cleanly ABOVE body_h and BELOW rim lip!
    broth_col = "#3f2208" if fat_state != "packed" else "#54300e"
    pot_kids.append(cyl("pares-broth", (0, broth_y, 0), pot_d - 0.22, 0.16, broth_col))

    # Build 96 densely packed blocky 3D pale-yellow/cream beef fat cubes ("taba")!
    rng = random.Random(2026)
    fat_cols = ["#f4e4a2", "#ead27b", "#faf0c2", "#ddc265", "#efe098", "#e5cb72"]
    fat_nodes: list[dict] = []
    n_cubes = 96
    y_float = broth_y + 0.11     # clearly ABOVE the dark pares broth surface (broth top = broth_y + 0.08)
    y_sunk = broth_y - 0.09      # completely submerged under the dark broth surface when parted!

    for i in range(n_cubes):
        ang = i * 2.39996
        rad = math.sqrt((i + 0.35) / float(n_cubes)) * (pot_d * 0.435)
        fx = math.cos(ang) * rad
        fz = math.sin(ang) * rad
        sx = rng.uniform(0.34, 0.48)
        sy = rng.uniform(0.14, 0.20)
        sz = rng.uniform(0.32, 0.46)
        rot_y = rng.uniform(0, 3.14)
        col = fat_cols[i % len(fat_cols)]

        is_right_side = (fx > -0.10)
        # Keep ~38% floating scattered golden chunks after stirring (exact match to frames 38s-56s!)
        stays_floating = (i % 5 in (0, 2)) or (rad > pot_d * 0.37 and i % 2 == 0)

        if fat_state == "packed":
            c = box(f"taba-{i}", (fx, y_float + rng.uniform(-0.01, 0.03), fz), (sx, sy, sz), col, rotation=[0, rot_y, 0])
        elif fat_state == "stirring_part1":
            # Right half parts & sinks under the dark brown pares broth during the stir!
            c = box(f"taba-{i}", (fx, y_float, fz), (sx, sy, sz), col, rotation=[0, rot_y, 0])
            if is_right_side and not stays_floating:
                ang2 = ang + 0.85
                r2 = min(pot_d * 0.42, rad * 1.04)
                track(c, "position", (fx, y_float, fz), (math.cos(ang2) * r2, y_sunk, math.sin(ang2) * r2), start=0.10 + (i % 7) * 0.08, end=0.80)
            elif is_right_side:
                ang2 = ang + 0.70
                r2 = min(pot_d * 0.42, rad * 1.04)
                track(c, "position", (fx, y_float, fz), (math.cos(ang2) * r2, y_float - 0.01, math.sin(ang2) * r2), start=0.10, end=0.92)
        elif fat_state == "stirring_part2":
            # Left & center also part & swirl into the full rich dark pares broth!
            ang1 = ang + (0.75 if is_right_side else 0.0)
            r1 = min(pot_d * 0.42, rad * (1.04 if is_right_side else 1.0))
            p1 = (math.cos(ang1) * r1, y_sunk if (is_right_side and not stays_floating) else y_float, math.sin(ang1) * r1)
            ang2 = ang1 + 1.25
            r2 = min(pot_d * 0.42, rad * 1.02)
            p2 = (math.cos(ang2) * r2, y_sunk if not stays_floating else y_float - 0.01, math.sin(ang2) * r2)
            c = box(f"taba-{i}", p1, (sx, sy, sz), col, rotation=[0, rot_y, 0])
            track(c, "position", p1, p2, start=0.04 + (i % 6) * 0.06, end=0.88)
        else:
            # Simmering stirred dark pares broth studded with floating golden-yellow taba cubes!
            ang1 = ang + 2.0 + stir_phase
            p1 = (math.cos(ang1) * rad * 0.96, y_float - 0.01 if stays_floating else y_sunk, math.sin(ang1) * rad * 0.96)
            ang2 = ang1 + 0.32
            p2 = (math.cos(ang2) * rad * 0.96, y_float - 0.01 if stays_floating else y_sunk, math.sin(ang2) * rad * 0.96)
            c = box(f"taba-{i}", p1, (sx * 0.88, sy * 0.9, sz * 0.88), col, rotation=[0, rot_y, 0])
            if stays_floating:
                track(c, "position", p1, p2, start=0.0, end=1.0, ease="linear")
        fat_nodes.append(c)

    pot_kids.append(group("taba-layer", fat_nodes))
    nodes: list[dict] = [group("giant-taba-pot", pot_kids, pos=(px, py, pz))]

    # Translucent crinkled white plastic sheet covering the top of the taba!
    if plastic_state in ("covering", "peeling"):
        plast_kids = [
            box("plast-fold-1", (0.0, 0.06, 0.0), (2.75, 0.05, 2.55), "#f8fafc", alpha=0.52, rotation=[0.02, 0.35, -0.02]),
            box("plast-fold-2", (-0.42, 0.11, 0.25), (1.85, 0.06, 1.95), "#ffffff", alpha=0.48, rotation=[-0.04, -0.45, 0.05]),
            box("plast-fold-3", (0.48, 0.10, -0.22), (1.75, 0.05, 1.85), "#e2e8f0", alpha=0.45, rotation=[0.05, 0.85, -0.04]),
            box("plast-peak", (0.10, 0.16, 0.05), (0.85, 0.14, 0.85), "#ffffff", alpha=0.55, rotation=[0.08, 0.2, 0.06]),
        ]
        plast_g = group("plastic-sheet", plast_kids, pos=(px, py + pot_h + 0.08, pz))
        if plastic_state == "peeling":
            # Vendor grabs center & pulls the crinkled plastic sheet cleanly upward & out of frame!
            track(plast_g, "position", (px, py + pot_h + 0.08, pz), (px + 0.25, py + pot_h + 1.55, pz - 0.15), start=0.08, end=0.48)
            track(plast_g, "position", (px + 0.25, py + pot_h + 1.55, pz - 0.15), (px + 0.90, py + pot_h + 4.45, pz - 0.45), start=0.48, end=0.92)
            track(plast_g, "scale", (1.0, 1.0, 1.0), (0.55, 2.20, 0.55), start=0.10, end=0.52)
            track(plast_g, "scale", (0.55, 2.20, 0.55), (0.35, 2.80, 0.35), start=0.52, end=0.92)
            track(plast_g, "rotation", (0, 0, 0), (0.28, 0.45, -0.25), start=0.10, end=0.88)
        nodes.append(plast_g)

    # Giant domed silver lid
    if lid_state != "off":
        glid_kids = [
            cyl("glid-rim", (0, 0.09, 0), pot_d + 0.16, 0.16, "#ced8e3"),
            cyl("glid-dome1", (0, 0.28, 0), pot_d * 0.84, 0.24, "#d8e2ec"),
            cyl("glid-dome2", (0, 0.46, 0), pot_d * 0.54, 0.18, "#e3ebf3"),
            box("glid-hdl-top", (0, 0.68, 0), (0.64, 0.11, 0.14), "#94a3b8"),
            box("glid-hdl-l", (-0.27, 0.58, 0), (0.10, 0.20, 0.14), "#94a3b8"),
            box("glid-hdl-r", (0.27, 0.58, 0), (0.10, 0.20, 0.14), "#94a3b8"),
        ]
        glid_g = group("giant-lid", glid_kids, pos=(px, py + pot_h + 0.08, pz))
        if lid_state == "patting":
            track(glid_g, "position", (px, py + pot_h + 0.08, pz), (px, py + pot_h + 0.22, pz), start=0.25, end=0.45)
            track(glid_g, "position", (px, py + pot_h + 0.22, pz), (px, py + pot_h + 0.08, pz), start=0.45, end=0.65)
            track(glid_g, "position", (px, py + pot_h + 0.08, pz), (px, py + pot_h + 0.28, pz), start=0.78, end=0.98)
        elif lid_state == "lifting":
            track(glid_g, "position", (px, py + pot_h + 0.26, pz), (px - 1.55, py + pot_h + 1.85, pz - 0.15), start=0.04, end=0.52)
            track(glid_g, "position", (px - 1.55, py + pot_h + 1.85, pz - 0.15), (px - 4.80, py + pot_h + 2.30, pz - 0.75), start=0.52, end=0.96)
            track(glid_g, "rotation", (0, 0, 0), (0.35, 0.15, 0.62), start=0.04, end=0.60)
            track(glid_g, "rotation", (0.35, 0.15, 0.62), (0.55, 0.25, 0.95), start=0.60, end=0.96)
        nodes.append(glid_g)

    # Black rubber strap across giant lid
    if lid_state in ("strapped", "unstrapping"):
        strap_kids = [
            box("gstrap-top", (0, 0.54, 0), (pot_d + 0.30, 0.08, 0.15), "#14161b"),
            box("gstrap-l", (-pot_d / 2 - 0.12, 0.14, 0), (0.10, 0.84, 0.15), "#14161b"),
            box("gstrap-r", (pot_d / 2 + 0.12, 0.14, 0), (0.10, 0.84, 0.15), "#14161b"),
        ]
        strap_g = group("giant-strap", strap_kids, pos=(px, py + pot_h + 0.10, pz))
        if lid_state == "unstrapping":
            track(strap_g, "position", (px, py + pot_h + 0.10, pz), (px - 0.15, py + pot_h + 0.95, pz - 0.25), start=0.35, end=0.62)
            track(strap_g, "position", (px - 0.15, py + pot_h + 0.95, pz - 0.25), (px + 2.65, py + pot_h + 3.60, pz - 0.80), start=0.62, end=0.94)
            track(strap_g, "rotation", (0, 0, 0), (0.25, 0.40, -0.55), start=0.35, end=0.90)
            strap_g["visible"] = [0.0, 0.96]
        nodes.append(strap_g)

    return nodes


def build_ladle(mode: str = "plunge") -> dict:
    """Long stainless-steel ladle ('sandok') sized cleanly to waist-high counter, with heaping 3D taba mound on scoops!"""
    px, py, pz = RIGHT_POT_POS
    rim_y = py + RIGHT_POT_H  # 2.96

    # Top grip at Y=0, shaft goes down 1.85 units, cup at Y=-1.92
    ladle_kids = [
        cyl("ladle-shaft", (0, -0.92, 0), 0.11, 1.86, "#d7e1eb"),
        box("ladle-hook", (0, 0.05, -0.05), (0.13, 0.14, 0.18), "#94a3b8"),
        cyl("ladle-cup-outer", (0, -1.92, 0.14), 0.96, 0.26, "#cdd7e3"),
        cyl("ladle-cup-rim", (0, -1.79, 0.14), 1.02, 0.07, "#edf2f7"),
        cyl("ladle-cup-inner", (0, -1.86, 0.14), 0.84, 0.12, "#593414"),
    ]

    if mode in ("hero_scoop", "second_scoop"):
        rng = random.Random(777)
        scoop_cols = ["#f6e8aa", "#ebd480", "#faf2ca", "#e2c76a", "#f1e096"]
        scoop_kids = []
        for i in range(18):
            ang = i * 2.39996
            rad = math.sqrt((i + 0.25) / 18.0) * 0.36
            mound = (1.0 - (rad / 0.40) ** 2) * 0.30
            scoop_kids.append(box(
                f"scoop-taba-{i}",
                (math.cos(ang) * rad, -1.72 + mound, 0.14 + math.sin(ang) * rad),
                (rng.uniform(0.18, 0.27), rng.uniform(0.15, 0.22), rng.uniform(0.18, 0.26)),
                scoop_cols[i % len(scoop_cols)],
                rotation=[rng.uniform(-0.3, 0.3), rng.uniform(0, 3.14), rng.uniform(-0.3, 0.3)],
            ))
        scoop_g = group("ladle-taba-mound", scoop_kids)
        scoop_g["visible"] = [0.14, 0.94] if mode == "hero_scoop" else [0.20, 0.86]
        ladle_kids.append(scoop_g)

    ladle = group("steel-ladle", ladle_kids, pos=(px - 0.15, rim_y + 1.40, pz - 0.10))

    if mode == "fetch":
        ladle["position"] = [px + 2.15, rim_y + 2.25, pz - 0.65]
        track(ladle, "position", (px + 2.15, rim_y + 2.25, pz - 0.65), (px + 0.25, rim_y + 1.95, pz - 0.25), start=0.52, end=0.95)
        track(ladle, "rotation", (0.18, 0, -0.35), (0.12, 0, -0.10), start=0.52, end=0.95)
        ladle["visible"] = [0.48, 1.01]
    elif mode == "plunge":
        p0 = (px + 0.25, rim_y + 1.95, pz - 0.25)
        p1 = (px - 0.20, rim_y + 1.90, pz - 0.05)
        p2 = (px - 0.25, rim_y + 1.25, pz - 0.05)
        ladle["position"] = list(p0)
        track(ladle, "position", p0, p1, start=0.0, end=0.35)
        track(ladle, "position", p1, p2, start=0.45, end=0.92)
        track(ladle, "rotation", (0.12, 0, -0.10), (0.20, 0, 0.06), start=0.0, end=0.92)
    elif mode == "stir1":
        pts = [
            (px - 0.25, rim_y + 1.25, pz - 0.05),
            (px + 0.65, rim_y + 1.30, pz + 0.20),
            (px + 0.30, rim_y + 1.28, pz + 0.68),
            (px - 0.55, rim_y + 1.32, pz + 0.28),
            (px + 0.18, rim_y + 1.28, pz - 0.22),
            (px + 0.68, rim_y + 1.32, pz + 0.25),
        ]
        ladle["position"] = list(pts[0])
        ladle["rotation"] = [0.22, 0, 0.08]
        for j in range(len(pts) - 1):
            track(ladle, "position", pts[j], pts[j + 1], start=j / 5.0, end=(j + 1) / 5.0)
        track(ladle, "rotation", (0.22, 0, 0.08), (0.28, 0, -0.14), start=0.0, end=0.5)
        track(ladle, "rotation", (0.28, 0, -0.14), (0.20, 0, 0.14), start=0.5, end=1.0)
    elif mode == "stir2":
        pts = [
            (px + 0.68, rim_y + 1.32, pz + 0.25),
            (px - 0.20, rim_y + 1.26, pz + 0.72),
            (px - 0.85, rim_y + 1.32, pz + 0.18),
            (px - 0.25, rim_y + 1.28, pz - 0.30),
            (px + 0.48, rim_y + 1.30, pz + 0.08),
            (px - 0.45, rim_y + 1.42, pz + 0.20),
        ]
        ladle["position"] = list(pts[0])
        ladle["rotation"] = [0.20, 0, 0.14]
        for j in range(len(pts) - 1):
            track(ladle, "position", pts[j], pts[j + 1], start=j / 5.0, end=(j + 1) / 5.0)
        track(ladle, "rotation", (0.20, 0, 0.14), (0.26, 0, -0.16), start=0.0, end=0.6)
        track(ladle, "rotation", (0.26, 0, -0.16), (0.18, 0, 0.16), start=0.6, end=1.0)
    elif mode == "hero_scoop":
        # Held off to viewer's LEFT of his face so BOTH his proud Roblox face AND the heaping ladle of taba shine side-by-side!
        p_dip = (px - 0.45, rim_y + 1.35, pz + 0.20)
        p_lift = (px - 0.85, rim_y + 2.75, pz + 0.55)
        p_show = (px - 0.90, rim_y + 2.88, pz + 0.82)
        p_drop = (px - 0.45, rim_y + 1.55, pz + 0.15)
        ladle["position"] = list(p_dip)
        track(ladle, "position", p_dip, p_lift, start=0.06, end=0.30)
        track(ladle, "position", p_lift, p_show, start=0.30, end=0.70)
        track(ladle, "position", p_show, p_drop, start=0.76, end=0.98)
        track(ladle, "rotation", (0.18, 0, 0.16), (0.34, 0, 0.32), start=0.06, end=0.36)
        track(ladle, "rotation", (0.34, 0, 0.32), (0.36, 0, 0.30), start=0.36, end=0.72)
        track(ladle, "rotation", (0.36, 0, 0.30), (0.16, 0, 0.12), start=0.76, end=0.98)
    elif mode == "second_scoop":
        p0 = (px - 0.45, rim_y + 1.40, pz + 0.15)
        p1 = (px - 0.85, rim_y + 2.60, pz + 0.32)
        p2 = (px - 0.78, rim_y + 2.45, pz + 0.28)
        p3 = (px - 0.40, rim_y + 1.42, pz + 0.08)
        ladle["position"] = list(p0)
        track(ladle, "position", p0, p1, start=0.10, end=0.45)
        track(ladle, "position", p1, p2, start=0.45, end=0.70)
        track(ladle, "position", p2, p3, start=0.70, end=0.96)
        track(ladle, "rotation", (0.16, 0, 0.12), (0.28, 0, 0.28), start=0.10, end=0.52)
        track(ladle, "rotation", (0.28, 0, 0.28), (0.18, 0, 0.10), start=0.68, end=0.96)
    elif mode == "resting":
        ladle["position"] = [px - 0.85, rim_y + 1.45, pz + 0.05]
        ladle["rotation"] = [0.22, 0, 0.26]
        track(ladle, "position", (px - 0.85, rim_y + 1.45, pz + 0.05), (px - 0.82, rim_y + 1.48, pz + 0.08), start=0.2, end=0.8)

    return ladle


# ---------------------------------------------------------------------------
# Roblox Vendor Character Factory (scale 1.10 -> shoulders at Y=4.18, head at Y=5.13!)
# ---------------------------------------------------------------------------

def make_vendor(
    pos=(1.35, 0.0, -1.55),
    rot_y: float = 0.0,
    face: str = "roblox_talk",
    anim: str = "idle",
    hand_targets: dict | None = None,
    move: dict | None = None,
    head_yaw: float = 0.0,
) -> dict:
    actor = {
        "id": "vendor",
        "role": "vendor",
        "robloxHead": True,
        "shortSleeves": True,
        "color": "#6f8d35",       # Iconic olive-green t-shirt!
        "pants": "#1e293b",
        "skin": "#c68d65",        # Warm Filipino tan skin
        "hair": "#1b1716",        # Short black fade buzzcut
        "hairStyle": "short",
        "face": face,
        "position": list(pos),
        "rotation": rot_y,
        "scale": 1.10,
        "animation": anim,
    }
    if hand_targets:
        actor["hand_targets"] = hand_targets
    if move:
        actor["move"] = move
    if head_yaw:
        actor["headYaw"] = head_yaw
    return actor


def make_helper() -> dict:
    return {
        "id": "helper",
        "role": "helper",
        "robloxHead": True,
        "shortSleeves": True,
        "color": "#1e293b",
        "pants": "#334155",
        "skin": "#be855e",
        "hair": "#18181b",
        "hairStyle": "short",
        "face": "roblox_chill",
        "position": [-4.90, -0.55, -0.55],
        "rotation": 0.45,
        "scale": 0.98,
        "animation": "idle",
        "move": {"from": [-4.90, -0.55, -0.55], "to": [-6.50, -0.55, -1.05], "start": 0.35, "end": 0.95},
    }


def base_scene_env(start: float, duration: float, label: str, cam_p, cam_t, cam_ep=None, cam_et=None, fov: float = 48.0) -> dict:
    sc = {
        "label": label,
        "start": round(start, 3),
        "duration": round(duration, 3),
        "environment": "story",
        "background": "#56606b",
        "bgStrength": 0.58,
        "sunEnergy": 2.50,
        "sunColor": "#f4f8ff",
        "sunPos": [2.5, 14.5, 10.0],
        "fillEnergy": 1.45,
        "rimEnergy": 260.0,
        "camera": "story",
        "cameraPosition": list(cam_p),
        "cameraTarget": list(cam_t),
        "fov": fov,
        "handheld": True,
    }
    if cam_ep is not None:
        sc["cameraEndPosition"] = list(cam_ep)
    if cam_et is not None:
        sc["cameraEndTarget"] = list(cam_et)
    return sc


# ---------------------------------------------------------------------------
# Full 15-Scene Beat-Accurate Storyboard (0.00s -> 56.77s)
# Framing closely matches real Kapares Mami TV vertical reel!
# ---------------------------------------------------------------------------

def build_scene_plan(sticker_tex: str) -> dict:
    lx, ly, lz = LEFT_POT_POS
    rx, ry, rz = RIGHT_POT_POS
    rim_l = ly + LEFT_POT_H     # 2.82
    rim_r = ry + RIGHT_POT_H    # 2.96

    def stage_prop(nodes: list[dict]) -> list[dict]:
        return [{"type": "story_stage", "nodes": nodes}]

    scenes: list[dict] = []

    # 1. 0.00 - 2.50: Opening on Laman pot ("So ayan, ito yung..."), uncovering lid
    s1 = base_scene_env(
        0.00, 2.50, "01_open_laman_pot",
        cam_p=[-2.50, 7.65, 6.85], cam_t=[-2.50, 3.65, -0.10],
        cam_ep=[-2.55, 7.20, 5.75], cam_et=[-2.55, 3.45, 0.20],
        fov=49,
    )
    s1["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="opening")
        + build_giant_taba_pot(lid_state="strapped", fat_state="packed")
    )
    s1["actors"] = [
        make_vendor(
            pos=(-2.55, 0.0, -1.55), face="roblox_talk",
            hand_targets={
                "left": {"keys": [
                    [0.0, [lx - 1.15, rim_l + 0.05, lz]],
                    [0.25, [lx - 0.15, rim_l + 0.50, lz]],
                    [0.58, [lx - 0.70, rim_l + 1.50, lz + 0.10]],
                    [0.95, [lx - 1.55, rim_l + 0.25, lz + 0.25]],
                ]},
                "right": {"keys": [
                    [0.0, [lx + 1.15, rim_l + 0.05, lz]],
                    [0.50, [lx + 1.18, rim_l + 0.15, lz - 0.05]],
                    [1.0, [lx + 1.12, rim_l + 0.05, lz]],
                ]},
            },
        ),
        make_helper(),
    ]
    scenes.append(s1)

    # 2. 2.50 - 6.50: Close-up zoom into 20 kilos of beef laman + vendor pointing down cleanly from above!
    s2 = base_scene_env(
        2.50, 4.00, "02_closeup_20kg_laman",
        cam_p=[-2.60, 6.45, 4.10], cam_t=[-2.60, 3.10, 0.40],
        cam_ep=[-2.58, 5.85, 3.15], cam_et=[-2.60, 2.98, 0.45],
        fov=45,
    )
    s2["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="strapped", fat_state="packed")
    )
    s2["actors"] = [
        make_vendor(
            pos=(-2.55, 0.0, -1.55), face="roblox_chill",
            hand_targets={
                "left": {"keys": [
                    [0.0, [lx - 1.05, rim_l + 0.10, lz - 0.35]],
                    [0.45, [lx - 0.45, rim_l + 0.85, lz - 0.10]],
                    [0.65, [lx - 0.25, rim_l + 0.55, lz + 0.05]],
                    [1.0, [lx - 0.95, rim_l + 0.15, lz - 0.25]],
                ]},
                "right": {"from": [lx + 1.15, rim_l + 0.08, lz - 0.20], "to": [lx + 1.18, rim_l + 0.12, lz - 0.15], "start": 0.1, "end": 0.9},
            },
        ),
    ]
    scenes.append(s2)

    # 3. 6.50 - 9.20: Pull back from Laman & pan right to the GIANT strapped Taba pot ("Dito naman tayo sa taba!")
    s3 = base_scene_env(
        6.50, 2.70, "03_pan_to_giant_taba_pot",
        cam_p=[-2.10, 7.65, 6.65], cam_t=[-2.05, 3.55, 0.25],
        cam_ep=[1.25, 8.20, 7.65], cam_et=[1.25, 3.70, 0.35],
        fov=49,
    )
    s3["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="strapped", fat_state="packed")
    )
    s3["actors"] = [
        make_vendor(
            pos=(-2.20, 0.0, -1.55), face="roblox_talk",
            move={"from": [-2.20, 0.0, -1.55], "to": [1.35, 0.0, -1.55], "start": 0.22, "end": 0.92},
            hand_targets={
                "left": {"from": [lx - 0.95, rim_l + 0.08, lz], "to": [rx - 1.45, rim_r + 0.15, rz - 0.35], "start": 0.25, "end": 0.92},
                "right": {"from": [lx + 1.15, rim_l + 0.08, lz], "to": [rx + 1.35, rim_r + 0.15, rz - 0.40], "start": 0.25, "end": 0.92},
            },
        ),
    ]
    scenes.append(s3)

    # 4. 9.20 - 13.00: Unstrapping the black rubber strap off the giant silver lid
    s4 = base_scene_env(
        9.20, 3.80, "04_unstrap_giant_lid",
        cam_p=[1.25, 8.20, 7.65], cam_t=[1.25, 3.70, 0.35],
        cam_ep=[1.30, 8.05, 7.45], cam_et=[1.30, 3.75, 0.35],
        fov=49,
    )
    s4["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="unstrapping", fat_state="packed")
    )
    s4["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.55), face="roblox_chill",
            hand_targets={
                "left": {"keys": [
                    [0.0, [rx - 1.75, rim_r + 0.15, rz - 0.10]],
                    [0.35, [rx - 0.35, rim_r + 0.65, rz - 0.05]],
                    [0.62, [rx - 0.15, rim_r + 1.45, rz - 0.25]],
                    [0.95, [rx + 0.60, rim_r + 2.25, rz - 0.55]],
                ]},
                "right": {"keys": [
                    [0.0, [rx + 1.55, rim_r + 0.18, rz - 0.15]],
                    [0.35, [rx + 1.85, rim_r + 0.32, rz - 0.05]],
                    [0.70, [rx + 1.45, rim_r + 0.72, rz - 0.35]],
                    [1.0, [rx + 1.15, rim_r + 0.35, rz - 0.50]],
                ]},
            },
        ),
    ]
    scenes.append(s4)

    # 5. 13.00 - 17.50: Dramatic hype holding the giant lid handle ("Aldong taba... Unli taba... Magic!")
    s5 = base_scene_env(
        13.00, 4.50, "05_aldong_taba_magic_hype",
        cam_p=[1.30, 8.05, 7.45], cam_t=[1.30, 3.75, 0.35],
        cam_ep=[1.35, 7.75, 6.95], cam_et=[1.35, 3.80, 0.30],
        fov=48,
    )
    s5["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="patting", plastic_state="covering", fat_state="packed")
    )
    s5["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.52), face="roblox_talk",
            hand_targets={
                "left": {"keys": [
                    [0.0, [rx - 0.32, rim_r + 0.78, rz - 0.05]],
                    [0.35, [rx - 0.28, rim_r + 0.92, rz - 0.05]],
                    [0.55, [rx - 0.28, rim_r + 0.78, rz - 0.05]],
                    [0.85, [rx - 0.25, rim_r + 0.98, rz - 0.05]],
                    [1.0, [rx - 0.25, rim_r + 0.98, rz - 0.05]],
                ]},
                "right": {"keys": [
                    [0.0, [rx + 0.42, rim_r + 0.75, rz - 0.08]],
                    [0.45, [rx + 0.35, rim_r + 0.84, rz - 0.05]],
                    [0.85, [rx + 0.65, rim_r + 0.55, rz - 0.12]],
                    [1.0, [rx + 0.95, rim_r + 0.35, rz - 0.10]],
                ]},
            },
        ),
    ]
    scenes.append(s5)

    # 6. 17.50 - 19.20: Lifting giant silver lid off -> revealing crinkled translucent white plastic sheet!
    s6 = base_scene_env(
        17.50, 1.70, "06_lift_giant_lid",
        cam_p=[1.35, 7.75, 6.95], cam_t=[1.35, 3.72, 0.40],
        cam_ep=[1.35, 7.90, 7.15], cam_et=[1.35, 3.62, 0.55],
        fov=49,
    )
    s6["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="lifting", plastic_state="covering", fat_state="packed")
    )
    s6["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.52), face="roblox_smile",
            hand_targets={
                "left": {"from": [rx - 0.25, rim_r + 0.98, rz - 0.05], "to": [rx - 2.25, rim_r + 2.25, rz - 0.55], "start": 0.05, "end": 0.90},
                "right": {"from": [rx + 0.95, rim_r + 0.35, rz - 0.10], "to": [rx + 0.22, rim_r + 0.20, rz + 0.05], "start": 0.15, "end": 0.92},
            },
        ),
    ]
    scenes.append(s6)

    # 7. 19.20 - 21.20: Peeling & lifting the crinkled white plastic sheet ("Yun oh, magic!!")
    s7 = base_scene_env(
        19.20, 2.00, "07_peel_plastic_magic",
        cam_p=[1.35, 7.90, 7.15], cam_t=[1.35, 3.62, 0.55],
        cam_ep=[1.35, 7.35, 5.95], cam_et=[1.35, 3.40, 0.78],
        fov=48,
    )
    s7["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", plastic_state="peeling", fat_state="packed")
    )
    s7["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.52), face="roblox_talk",
            hand_targets={
                "left": {"from": [rx - 1.45, rim_r + 0.45, rz - 0.50], "to": [rx - 1.25, rim_r + 0.35, rz - 0.45], "start": 0.0, "end": 1.0},
                "right": {"keys": [
                    [0.0, [rx + 0.18, rim_r + 0.22, rz + 0.05]],
                    [0.48, [rx + 0.35, rim_r + 1.65, rz - 0.15]],
                    [0.95, [rx + 0.85, rim_r + 2.95, rz - 0.45]],
                ]},
            },
        ),
    ]
    scenes.append(s7)

    # 8. 21.20 - 24.50: Macro close-up dive into the wall-to-wall ocean of chunky yellow taba! ("Grabe oh! Woah!")
    s8 = base_scene_env(
        21.20, 3.30, "08_macro_sea_of_taba",
        cam_p=[1.35, 6.75, 4.95], cam_t=[1.35, 3.05, 0.95],
        cam_ep=[1.35, 6.15, 3.95], cam_et=[1.35, 3.02, 0.95],
        fov=45,
    )
    s8["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="packed")
    )
    s8["actors"] = [
        make_vendor(pos=(1.35, 0.0, -1.55), face="roblox_smile", anim="idle"),
    ]
    scenes.append(s8)

    # 9. 24.50 - 27.50: Pull back over gleaming cauldron; vendor fetches giant stainless ladle ("Sakit sa batok niyan pare! May mami pa!")
    s9 = base_scene_env(
        24.50, 3.00, "09_fetch_giant_ladle",
        cam_p=[1.35, 7.80, 6.95], cam_t=[1.35, 3.55, 0.65],
        cam_ep=[1.30, 8.20, 7.65], cam_et=[1.30, 3.70, 0.50],
        fov=50,
    )
    s9["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="packed")
        + [build_ladle("fetch")]
    )
    s9["actors"] = [
        make_vendor(
            pos=(1.85, 0.0, -1.55), rot_y=-0.35, face="roblox_chill",
            move={"from": [2.25, 0.0, -1.65], "to": [1.35, 0.0, -1.50], "start": 0.45, "end": 0.95},
            hand_targets={
                "left": {"from": [rx + 2.15, rim_r + 2.25, rz - 0.65], "to": [rx + 0.25, rim_r + 1.95, rz - 0.25], "start": 0.52, "end": 0.95},
            },
        ),
    ]
    scenes.append(s9)

    # 10. 27.50 - 31.20: Plunging the ladle straight into the dense yellow taba! ("Ang bigat! Pa-baby!")
    s10 = base_scene_env(
        27.50, 3.70, "10_plunge_ladle",
        cam_p=[1.30, 8.20, 7.65], cam_t=[1.30, 3.70, 0.50],
        cam_ep=[1.32, 7.95, 7.05], cam_et=[1.32, 3.60, 0.65],
        fov=49,
    )
    s10["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="packed")
        + [build_ladle("plunge")]
    )
    s10["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.50), face="roblox_talk",
            hand_targets={
                "left": {"keys": [
                    [0.0, [rx + 0.25, rim_r + 1.90, rz - 0.25]],
                    [0.35, [rx - 0.20, rim_r + 1.85, rz - 0.05]],
                    [0.92, [rx - 0.25, rim_r + 1.25, rz - 0.05]],
                    [1.0, [rx - 0.25, rim_r + 1.25, rz - 0.05]],
                ]},
                "right": {"from": [rx + 1.15, rim_r + 0.40, rz - 0.65], "to": [rx + 0.95, rim_r + 0.55, rz - 0.50], "start": 0.1, "end": 0.9},
            },
        ),
    ]
    scenes.append(s10)

    # 11. 31.20 - 36.20: First Big Stir — yellow fat chunks part on the right, revealing RICH DARK PARES BROTH!
    s11 = base_scene_env(
        31.20, 5.00, "11_stir_reveal_broth_part1",
        cam_p=[1.32, 7.95, 7.05], cam_t=[1.32, 3.60, 0.65],
        cam_ep=[1.34, 7.80, 6.85], cam_et=[1.34, 3.55, 0.72],
        fov=48,
    )
    s11["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="stirring_part1")
        + [build_ladle("stir1")]
    )
    s11["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.50), face="roblox_chill",
            hand_targets={
                "left": {"keys": [
                    [0.00, [rx - 0.25, rim_r + 1.25, rz - 0.05]],
                    [0.20, [rx + 0.65, rim_r + 1.30, rz + 0.20]],
                    [0.40, [rx + 0.30, rim_r + 1.28, rz + 0.68]],
                    [0.60, [rx - 0.55, rim_r + 1.32, rz + 0.28]],
                    [0.80, [rx + 0.18, rim_r + 1.28, rz - 0.22]],
                    [1.00, [rx + 0.68, rim_r + 1.32, rz + 0.25]],
                ]},
                "right": {"from": [rx + 1.05, rim_r + 0.45, rz - 0.60], "to": [rx + 1.25, rim_r + 0.35, rz - 0.55], "start": 0.0, "end": 1.0},
            },
        ),
    ]
    scenes.append(s11)

    # 12. 36.20 - 41.20: Full Swirl ("Yeeah!") — entire cauldron transforms into glossy dark pares broth + floating taba!
    s12 = base_scene_env(
        36.20, 5.00, "12_full_swirl_dark_broth",
        cam_p=[1.34, 7.80, 6.85], cam_t=[1.34, 3.55, 0.72],
        cam_ep=[1.30, 8.25, 7.75], cam_et=[1.30, 3.72, 0.45],
        fov=50,
    )
    s12["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="stirring_part2")
        + [build_ladle("stir2")]
    )
    s12["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.50), face="roblox_smile",
            hand_targets={
                "left": {"keys": [
                    [0.00, [rx + 0.68, rim_r + 1.32, rz + 0.25]],
                    [0.20, [rx - 0.20, rim_r + 1.26, rz + 0.72]],
                    [0.40, [rx - 0.85, rim_r + 1.32, rz + 0.18]],
                    [0.60, [rx - 0.25, rim_r + 1.28, rz - 0.30]],
                    [0.80, [rx + 0.48, rim_r + 1.30, rz + 0.08]],
                    [1.00, [rx - 0.45, rim_r + 1.42, rz + 0.20]],
                ]},
                "right": {"from": [rx + 1.25, rim_r + 0.35, rz - 0.55], "to": [rx + 1.18, rim_r + 0.22, rz - 0.55], "start": 0.0, "end": 1.0},
            },
        ),
    ]
    scenes.append(s12)

    # 13. 41.20 - 45.80: THE HERO SCOOP!! ("Grabe oh! Isang sandok pa lang oh, solid na oh!")
    # Camera pushes in cleanly framing BOTH the heaping ladle of taba AND the vendor's proud face!
    s13 = base_scene_env(
        41.20, 4.60, "13_hero_ladle_scoop",
        cam_p=[1.30, 8.25, 7.75], cam_t=[1.30, 3.72, 0.45],
        cam_ep=[1.10, 6.75, 5.45], cam_et=[1.05, 4.10, 0.85],
        fov=47,
    )
    s13["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="stirred_broth", stir_phase=0.0)
        + [build_ladle("hero_scoop")]
    )
    s13["actors"] = [
        make_vendor(
            pos=(1.55, 0.0, -1.50), face="roblox_talk",
            hand_targets={
                "left": {"keys": [
                    [0.00, [rx - 0.45, rim_r + 1.35, rz + 0.20]],
                    [0.30, [rx - 0.85, rim_r + 2.75, rz + 0.55]],
                    [0.70, [rx - 0.90, rim_r + 2.88, rz + 0.82]],
                    [0.98, [rx - 0.45, rim_r + 1.55, rz + 0.15]],
                ]},
                "right": {"from": [rx + 1.35, rim_r + 0.25, rz - 0.55], "to": [rx + 1.30, rim_r + 0.30, rz - 0.50], "start": 0.0, "end": 1.0},
            },
        ),
    ]
    scenes.append(s13)

    # 14. 45.80 - 49.50: Second Big Scoop & Pour ("Baning Kapares Mami!")
    s14 = base_scene_env(
        45.80, 3.70, "14_second_scoop_baning",
        cam_p=[1.30, 8.15, 7.65], cam_t=[1.30, 3.78, 0.40],
        cam_ep=[1.35, 8.35, 7.95], cam_et=[1.35, 3.85, 0.35],
        fov=50,
    )
    s14["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="stirred_broth", stir_phase=0.35)
        + [build_ladle("second_scoop")]
    )
    s14["actors"] = [
        make_vendor(
            pos=(1.45, 0.0, -1.50), face="roblox_talk",
            hand_targets={
                "left": {"keys": [
                    [0.00, [rx - 0.45, rim_r + 1.40, rz + 0.15]],
                    [0.45, [rx - 0.85, rim_r + 2.60, rz + 0.32]],
                    [0.70, [rx - 0.78, rim_r + 2.45, rz + 0.28]],
                    [0.96, [rx - 0.40, rim_r + 1.42, rz + 0.08]],
                ]},
                "right": {"from": [rx + 1.25, rim_r + 0.30, rz - 0.50], "to": [rx + 1.35, rim_r + 0.45, rz - 0.40], "start": 0.0, "end": 1.0},
            },
        ),
    ]
    scenes.append(s14)

    # 15. 49.50 - 56.77: "Sheesh! Ayun oh!" Victory Hype Gestures & Laughing Finale!
    s15 = base_scene_env(
        49.50, round(TOTAL_DURATION - 49.50, 3), "15_sheesh_ayun_oh_finale",
        cam_p=[1.35, 8.35, 7.95], cam_t=[1.35, 3.85, 0.35],
        cam_ep=[1.30, 8.20, 7.80], cam_et=[1.35, 3.80, 0.25],
        fov=51,
    )
    s15["props"] = stage_prop(
        build_stall_shell(sticker_tex)
        + build_laman_pot(lid_mode="off")
        + build_giant_taba_pot(lid_state="off", fat_state="stirred_broth", stir_phase=0.70)
        + [build_ladle("resting")]
    )
    s15["actors"] = [
        make_vendor(
            pos=(1.35, 0.0, -1.50), face="roblox_smile",
            hand_targets={
                "left": {"keys": [
                    [0.00, [rx - 1.15, rim_r + 1.45, rz - 0.15]],
                    [0.24, [rx - 1.55, rim_r + 1.30, rz - 0.35]],
                    [0.50, [rx - 1.25, rim_r + 1.65, rz - 0.20]],
                    [0.75, [rx - 1.50, rim_r + 1.35, rz - 0.35]],
                    [1.00, [rx - 1.15, rim_r + 1.05, rz - 0.50]],
                ]},
                "right": {"keys": [
                    [0.00, [rx + 1.35, rim_r + 1.10, rz - 0.45]],
                    [0.25, [rx + 1.65, rim_r + 1.55, rz - 0.25]],
                    [0.52, [rx + 1.20, rim_r + 1.30, rz - 0.20]],
                    [0.78, [rx + 1.60, rim_r + 1.60, rz - 0.30]],
                    [1.00, [rx + 1.05, rim_r + 0.95, rz - 0.50]],
                ]},
            },
            head_yaw=0.22,
        ),
    ]
    scenes.append(s15)

    return {
        "title": "Kaon sa Taba — Kapares Mami TV (Roblox Style)",
        "duration": TOTAL_DURATION,
        "background": "#56606b",
        "scenes": scenes,
    }


# ---------------------------------------------------------------------------
# Synced Tagalog/Filipino Dialogue Captions (.ass, Shorts safe zone)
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
Style: Hook,Arial Black,56,&H0000E5FF,&H0000E5FF,&H000F172A,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,8,60,60,155,1
Style: Dialogue,Arial Black,62,&H00FFFFFF,&H0000D7FF,&H000F172A,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,70,70,350,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = [
        (0.00, 3.00, "Hook", "KAON SA TABA!"),
        (0.50, 3.40, "Dialogue", "So ayan, ito yung\\Nmalakasang laman!"),
        (3.40, 4.90, "Dialogue", "{\\c&H0000E5FF&}SHEESH!"),
        (4.90, 6.80, "Dialogue", "{\\c&H0038BDF8&}20 kilos!"),
        (6.80, 9.50, "Dialogue", "Dito naman tayo sa taba!"),
        (12.20, 14.30, "Dialogue", "Aldong taba..."),
        (14.30, 16.50, "Dialogue", "{\\c&H0000E5FF&}Unli taba!"),
        (16.60, 18.20, "Dialogue", "Magic!"),
        (18.20, 20.60, "Dialogue", "{\\c&H0000E5FF&}Yun oh, magic!!"),
        (20.60, 22.80, "Dialogue", "Grabe oh... {\\c&H0000E5FF&}WOAH!"),
        (23.50, 26.20, "Dialogue", "Sakit sa batok niyan pare!"),
        (27.20, 29.50, "Dialogue", "May mami pa!"),
        (29.50, 31.80, "Dialogue", "Kaya mo naman yan!"),
        (32.00, 34.80, "Dialogue", "Ang bigat! Pa-baby!"),
        (37.40, 39.60, "Dialogue", "{\\c&H0000E5FF&}Yeeeah!"),
        (41.20, 43.20, "Dialogue", "Grabe oh!"),
        (43.20, 46.20, "Dialogue", "Isang sandok pa lang oh,\\N{\\c&H0000E5FF&}solid na oh!"),
        (47.20, 49.80, "Dialogue", "Baning Kapares Mami!"),
        (50.00, 52.00, "Dialogue", "{\\c&H0000E5FF&}SHEEEESH!"),
        (52.10, 54.60, "Dialogue", "Ayun oh!!"),
        (54.70, 56.70, "Dialogue", "{\\c&H0000E5FF&}HAHAHA!!"),
    ]
    lines = [header]
    for st, en, style, text in events:
        lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},{style},,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sticker_tex = build_sticker_wall_texture(TEX_DIR / "sticker_wall.png")
    plan = build_scene_plan(sticker_tex)
    (OUT_DIR / "scene_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (OUT_DIR / "captions.ass").write_text(build_ass_captions(), encoding="utf-8")
    cur = 0.0
    for sc in plan["scenes"]:
        assert abs(sc["start"] - cur) < 0.01, f"Gap at {sc['label']}: {sc['start']} vs {cur}"
        cur = sc["start"] + sc["duration"]
    assert abs(cur - TOTAL_DURATION) < 0.02, f"End mismatch: {cur} vs {TOTAL_DURATION}"
    print(f"Built {len(plan['scenes'])} scenes ({cur:.2f}s) -> {OUT_DIR}")


if __name__ == "__main__":
    main()
