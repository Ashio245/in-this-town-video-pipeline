#!/usr/bin/env python3
"""Build full 177.152s source-replicated blocky Roblox 3D storyboard (83 exact cuts)
and word-synced karaoke captions for 'He lived as a coward—but fought bravely in his final moments'."""

from __future__ import annotations

import copy
import json
import math
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
IN_DIR = ROOT / "input" / "fb_reel_3"
OUT_DIR = ROOT / "output" / "coward_teacher_roblox"
ASSETS_DIR = OUT_DIR / "assets"
CUTS_PATH = IN_DIR / "cuts.json"
WHISPER_JSON = IN_DIR / "audio_16k.json"
TOTAL_DURATION = 177.152


# ---------------------------------------------------------------------------
# Procedural Texture Assets (Portraits, Chalkboard, Sniper Scope Reticle)
# ---------------------------------------------------------------------------

def generate_assets() -> dict[str, str]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}

    # 1. Pushkin portrait (intact & shot versions)
    def draw_pushkin(path: Path, shot: bool = False) -> None:
        w, h = 384, 480
        img = Image.new("RGBA", (w, h), "#2f241c")
        d = ImageDraw.Draw(img)
        # Wooden outer frame + beveled gold inner trim
        d.rectangle([0, 0, w - 1, h - 1], fill="#3e2c20", outline="#241811", width=12)
        d.rectangle([22, 22, w - 23, h - 23], fill="#7a6d62", outline="#b09461", width=6)
        # Painterly backdrop gradient
        for y in range(28, h - 28):
            frac = (y - 28) / (h - 56)
            r = int(138 - frac * 42)
            g = int(124 - frac * 38)
            b = int(116 - frac * 32)
            d.line([(28, y), (w - 29, y)], fill=(r, g, b, 255))
        # Dark cloak / coat shoulders
        d.polygon([(52, h - 28), (108, 300), (276, 300), (332, h - 28)], fill="#231f24")
        d.polygon([(156, 304), (192, 396), (228, 304)], fill="#e6dfd3")  # white cravat
        d.polygon([(142, 296), (174, 344), (192, 318), (210, 344), (242, 296)], fill="#f2ece0")
        # Curly dark brown hair & iconic sideburns
        hair = "#3b281d"
        for cx, cy, rad in [
            (192, 118, 66), (132, 146, 44), (252, 146, 44),
            (122, 194, 34), (262, 194, 34), (138, 232, 28), (246, 232, 28),
            (156, 98, 40), (228, 98, 40), (192, 88, 46),
        ]:
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=hair)
        # Neck & face
        d.rectangle([168, 252, 216, 312], fill="#deb899")
        d.ellipse([136, 134, 248, 274], fill="#e7c3a5")
        # Sideburns overlapping cheeks
        d.ellipse([126, 198, 158, 254], fill=hair)
        d.ellipse([226, 198, 258, 254], fill=hair)
        # Eyes, brows, nose, calm mouth
        d.line([(154, 184), (180, 180)], fill="#3b281d", width=5)
        d.line([(204, 180), (230, 184)], fill="#3b281d", width=5)
        d.ellipse([160, 192, 174, 206], fill="#241b16")
        d.ellipse([210, 192, 224, 206], fill="#241b16")
        d.line([(192, 192), (188, 224), (198, 226)], fill="#b58d72", width=4)
        d.arc([172, 234, 212, 252], start=10, end=170, fill="#8a5a4a", width=4)
        if shot:
            # Bullet hole & glass crack spiderweb
            hx, hy = 194, 216
            d.ellipse([hx - 18, hy - 18, hx + 18, hy + 18], fill="#141110", outline="#6e655c", width=4)
            for ang in [0.2, 0.9, 1.7, 2.5, 3.4, 4.3, 5.1, 5.8]:
                d.line(
                    [(hx + math.cos(ang) * 16, hy + math.sin(ang) * 16),
                     (hx + math.cos(ang) * 120, hy + math.sin(ang) * 120)],
                    fill=(235, 238, 242, 190), width=3,
                )
        img.save(path)

    p_pushkin = ASSETS_DIR / "pushkin_portrait.png"
    draw_pushkin(p_pushkin, shot=False)
    paths["pushkin"] = str(p_pushkin)

    p_pushkin_shot = ASSETS_DIR / "pushkin_portrait_shot.png"
    draw_pushkin(p_pushkin_shot, shot=True)
    paths["pushkin_shot"] = str(p_pushkin_shot)

    # 2. Respectful neutral vintage framed portrait (ZERO swastikas / Nazi emblems / likeness)
    p_neutral = ASSETS_DIR / "neutral_portrait.png"
    w, h = 384, 480
    img = Image.new("RGBA", (w, h), "#2b221b")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], fill="#38291e", outline="#1e150f", width=12)
    d.rectangle([22, 22, w - 23, h - 23], fill="#8f8779", outline="#a8936a", width=6)
    d.rectangle([30, 30, w - 31, h - 31], fill="#9e9688")
    # Neutral abstract grey-olive uniform bust silhouette
    d.polygon([(64, h - 30), (112, 308), (272, 308), (320, h - 30)], fill="#4a4e46")
    d.polygon([(164, 308), (192, 384), (220, 308)], fill="#c8c2b6")
    d.rectangle([184, 314, 200, 384], fill="#30332e")
    d.ellipse([142, 134, 242, 268], fill="#c7b59e")
    d.pieslice([138, 118, 246, 204], start=180, end=360, fill="#3b352f")
    d.ellipse([162, 192, 174, 204], fill="#2b2723")
    d.ellipse([210, 192, 222, 204], fill="#2b2723")
    d.line([(174, 238), (210, 238)], fill="#5c4d42", width=4)
    img.save(p_neutral)
    paths["neutral_portrait"] = str(p_neutral)

    # 3. Classroom chalkboard with Cyrillic chalk dust texture
    p_board = ASSETS_DIR / "chalkboard.png"
    bw, bh = 768, 480
    img = Image.new("RGBA", (bw, bh), "#232524")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, bw - 1, bh - 1], fill="#252725", outline="#5a4330", width=18)
    # Soft chalk dust smudges
    for x, y, rx, ry in [(180, 140, 110, 50), (490, 220, 150, 70), (340, 340, 180, 55)]:
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=(60, 64, 62, 70))
    # Stylized handwritten chalk lesson lines (generic history lesson, zero hate symbols)
    try:
        font_lg = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Italic.ttf", 48)
        font_md = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Italic.ttf", 38)
    except OSError:
        font_lg = ImageFont.load_default()
        font_md = font_lg
    d.text((130, 88), "Тема урока:", fill=(224, 228, 222, 225), font=font_lg)
    d.text((112, 170), "Литература и история", fill=(212, 218, 210, 210), font=font_md)
    # Chalk underlines & notes
    d.line([(125, 148), (430, 145)], fill=(200, 205, 198, 170), width=4)
    for yy, x0, x1 in [(255, 130, 560), (310, 150, 490), (365, 130, 420)]:
        d.line([(x0, yy), (x1, yy - 4)], fill=(195, 200, 192, 145), width=4)
    img.save(p_board)
    paths["chalkboard"] = str(p_board)

    # 4. Crisp WWII German T-post sniper scope reticle overlay (1080x810 transparent PNG)
    p_reticle = ASSETS_DIR / "sniper_reticle.png"
    rw, rh = 1080, 810
    ret = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ret)
    cx, cy = rw // 2, rh // 2
    # Subtle circular scope corner darkening
    mask = Image.new("L", (rw, rh), 220)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - 560, cy - 560, cx + 560, cy + 560], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=42))
    vig = Image.new("RGBA", (rw, rh), (0, 0, 0, 255))
    vig.putalpha(mask)
    ret = Image.alpha_composite(ret, vig)
    rd = ImageDraw.Draw(ret)
    # Thick horizontal side bars stopping just outside center gap
    rd.rectangle([0, cy - 12, cx - 54, cy + 12], fill=(8, 8, 8, 250))
    rd.rectangle([cx + 54, cy - 12, rw, cy + 12], fill=(8, 8, 8, 250))
    # Fine horizontal hairline bridging the center
    rd.line([(cx - 56, cy), (cx + 56, cy)], fill=(12, 12, 12, 235), width=4)
    # Thick bottom vertical post tapering to sharp point at exact center
    rd.polygon(
        [(cx - 14, rh), (cx + 14, rh), (cx + 10, cy + 44), (cx, cy), (cx - 10, cy + 44)],
        fill=(8, 8, 8, 250),
    )
    ret.save(p_reticle)
    paths["sniper_reticle"] = str(p_reticle)

    return paths


# ---------------------------------------------------------------------------
# Stage & Actor Helpers (compatible with render_blender + marvel_source_rig)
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


def img_card(id_: str, image_path: str, pos, size=(1.6, 2.0, 0.08), rotation=None, **kw) -> dict:
    d = {
        "id": id_, "shape": "sign", "image_path": image_path,
        "position": list(pos), "size": list(size),
    }
    if rotation:
        d["rotation"] = list(rotation)
    d.update(kw)
    return d


def track(node: dict, channel: str, a, b, start=0.05, end=0.95, ease="smooth") -> dict:
    node.setdefault("tracks", []).append({
        "channel": channel, "from": list(a), "to": list(b),
        "start": start, "end": end, "ease": ease,
    })
    return node


def part(id_: str, pos, size, color, bone="root", rotation=None, shape="box", **kw) -> dict:
    d = {"id": id_, "shape": shape, "position": list(pos), "size": list(size), "color": color, "bone": bone}
    if rotation:
        d["rotation"] = list(rotation)
    d.update(kw)
    return d


def cyl_part(id_: str, pos, d_xz: float, h: float, color, bone="root", rotation=None, **kw) -> dict:
    return part(id_, pos, [d_xz, h, d_xz], color, bone=bone, rotation=rotation, shape="cylinder", **kw)


def make_actor(
    id_: str,
    color: str,
    pants: str,
    skin: str,
    hair: str,
    pos=(0, 0, 0),
    yaw=0.0,
    face="serious",
    pose=None,
    keys=None,
    hand_targets=None,
    stride=None,
    parts=None,
    scale=1.0,
    no_hair=True,
    visible_bones=None,
) -> dict:
    sp = {"base": copy.deepcopy(pose) if pose else {}, "keys": copy.deepcopy(keys) if keys else {}}
    if hand_targets:
        sp["handTargets"] = copy.deepcopy(hand_targets)
    if stride:
        sp["stride"] = copy.deepcopy(stride)
    actor = {
        "id": id_,
        "color": color,
        "pants": pants,
        "skin": skin,
        "hair": hair,
        "hairStyle": "short",
        "robloxHead": True,
        "face": face,
        "position": list(pos),
        "rotation": yaw,
        "animation": "idle",
        "scale": scale,
        "sourceNoHair": no_hair,
        "sourcePose": sp,
        "costumeParts": copy.deepcopy(parts) if parts else [],
    }
    if visible_bones:
        actor["sourceVisibleBones"] = list(visible_bones)
    return actor


# ---------------------------------------------------------------------------
# Recurring Character Builders (Exact Movie Cast & Wardrobe Continuity)
# ---------------------------------------------------------------------------

def sit_pose() -> dict:
    return {"leftLeg": [-1.45, 0, 0], "rightLeg": [-1.45, 0, 0], "leftArm": [-0.3, 0, -0.1], "rightArm": [-0.3, 0, 0.1]}


def make_teacher(
    id_="teacher",
    pos=(0, 0, 0),
    yaw=0.0,
    outfit="suit",       # suit | shirt | vest | overcoat | checked
    hat=False,
    face="serious",
    pose=None,
    keys=None,
    hand_targets=None,
    stride=None,
    extra_parts=None,
    visible_bones=None,
) -> dict:
    skin = "#e7be9c"
    hair = "#694e3a"
    ps = [
        # Receding balding brown hair tufts on sides & back (matches the balding teacher!)
        part("t-hair-l", (-0.64, 0.12, -0.05), (0.18, 0.72, 0.92), hair, "head"),
        part("t-hair-r", (0.64, 0.12, -0.05), (0.18, 0.72, 0.92), hair, "head"),
        part("t-hair-b", (0.0, 0.08, -0.60), (1.30, 0.85, 0.24), hair, "head"),
        part("t-hair-top-thin", (0.0, 0.62, -0.22), (1.05, 0.14, 0.75), hair, "head"),
        # Light mustache
        part("t-stache", (0.0, -0.18, 0.67), (0.52, 0.11, 0.06), "#7a5b44", "head"),
    ]
    if hat:
        ps += [
            # Dark charcoal-brown fedora hat
            part("t-fedora-brim", (0.0, 0.66, 0.02), (2.15, 0.12, 2.05), "#2b2724", "head"),
            part("t-fedora-crown", (0.0, 1.02, 0.0), (1.42, 0.68, 1.46), "#332e2a", "head"),
            part("t-fedora-band", (0.0, 0.78, 0.0), (1.46, 0.14, 1.50), "#191716", "head"),
        ]

    if outfit == "suit":
        col, pants = "#3e2f27", "#261f1b"
        ps += [
            part("t-shirt-v", (0.0, 3.22, 0.48), (0.56, 1.12, 0.08), "#e8e4dc"),
            part("t-tie", (0.0, 3.12, 0.54), (0.18, 0.96, 0.06), "#1e1b19"),
            part("t-lapel-l", (-0.36, 3.22, 0.50), (0.24, 1.15, 0.08), "#33261f"),
            part("t-lapel-r", (0.36, 3.22, 0.50), (0.24, 1.15, 0.08), "#33261f"),
        ]
    elif outfit == "shirt":
        col, pants = "#e2dfd6", "#2a2826"
        ps += [
            part("t-susp-l", (-0.38, 2.95, 0.48), (0.12, 1.65, 0.08), "#595550"),
            part("t-susp-r", (0.38, 2.95, 0.48), (0.12, 1.65, 0.08), "#595550"),
            part("t-susp-bl", (-0.38, 2.95, -0.48), (0.12, 1.65, 0.08), "#595550"),
            part("t-susp-br", (0.38, 2.95, -0.48), (0.12, 1.65, 0.08), "#595550"),
        ]
    elif outfit == "vest":
        col, pants = "#e2dfd6", "#252424"
        ps += [
            part("t-vest-l", (-0.42, 2.92, 0.49), (0.58, 1.62, 0.10), "#25262a"),
            part("t-vest-r", (0.42, 2.92, 0.49), (0.58, 1.62, 0.10), "#25262a"),
            part("t-vest-b", (0.0, 2.92, -0.48), (1.50, 1.62, 0.10), "#25262a"),
            part("t-tie2", (0.0, 3.05, 0.54), (0.16, 0.90, 0.05), "#1d1b1a"),
        ]
    elif outfit == "overcoat":
        col, pants = "#9a8267", "#2e2824"
        ps += [
            part("t-coat-skirt", (0.0, 1.68, 0.0), (1.72, 1.18, 1.06), "#9a8267"),
            part("t-coat-collar-l", (-0.42, 3.45, 0.49), (0.38, 0.85, 0.12), "#846f57"),
            part("t-coat-collar-r", (0.42, 3.45, 0.49), (0.38, 0.85, 0.12), "#846f57"),
            part("t-inner-shirt", (0.0, 3.25, 0.47), (0.44, 0.95, 0.08), "#e6e2d8"),
            part("t-inner-tie", (0.0, 3.16, 0.52), (0.16, 0.82, 0.05), "#26211e"),
        ]
    else:  # checked shirt (final heroic sniper shots #76, #78, #81)
        col, pants = "#5a4d62", "#262529"
        for i in range(-2, 3):
            ps.append(part(f"t-chk-v{i}", (i * 0.30, 2.95, 0.49), (0.06, 1.62, 0.04), "#9e4848"))
        for j in range(4):
            ps.append(part(f"t-chk-h{j}", (0.0, 2.30 + j * 0.42, 0.50), (1.46, 0.06, 0.04), "#c8c3d0"))

    if extra_parts:
        ps.extend(extra_parts)
    return make_actor(
        id_, col, pants, skin, hair, pos=pos, yaw=yaw, face=face,
        pose=pose, keys=keys, hand_targets=hand_targets, stride=stride, parts=ps,
        visible_bones=visible_bones,
    )


def make_officer(
    id_="officer",
    pos=(0, 0, 0),
    yaw=0.0,
    face="serious",
    pose=None,
    keys=None,
    hand_targets=None,
    stride=None,
    extra_parts=None,
    is_guard=False,
    visible_bones=None,
) -> dict:
    """Respectful WWII neutral olive-grey uniform officer/guard — ZERO Nazi/swastika/SS insignia."""
    col = "#565d51" if not is_guard else "#4e554a"
    pants = "#434940"
    skin = "#e8c5aa"
    hair = "#3b3028"
    ps = [
        # Neutral peaked uniform cap (dark visor + silver cap cord, zero emblems)
        part("o-cap-crown", (0.0, 0.82, -0.04), (1.56, 0.52, 1.56), "#4f564b", "head"),
        part("o-cap-band", (0.0, 0.58, 0.0), (1.44, 0.24, 1.44), "#2c332d", "head"),
        part("o-cap-cord", (0.0, 0.64, 0.72), (1.28, 0.07, 0.08), "#cbd2ce", "head"),
        part("o-cap-visor", (0.0, 0.46, 0.82), (1.38, 0.10, 0.56), "#1d201f", "head", rotation=[0.22, 0, 0]),
        # Neutral dark belt & buckle + shoulder boards
        part("o-belt", (0.0, 2.15, 0.0), (1.62, 0.22, 0.98), "#221e1b"),
        part("o-buckle", (0.0, 2.15, 0.51), (0.30, 0.24, 0.06), "#b7bec2"),
        part("o-sh-l", (-0.64, 3.74, 0.0), (0.48, 0.10, 0.52), "#7a8278"),
        part("o-sh-r", (0.64, 3.74, 0.0), (0.48, 0.10, 0.52), "#7a8278"),
        part("o-collar", (0.0, 3.64, 0.47), (0.92, 0.28, 0.10), "#2f3831"),
        part("o-tunic-skirt", (0.0, 1.72, 0.0), (1.58, 0.74, 0.94), col),
    ]
    if not is_guard:
        # Cross-chest leather Sam Browne strap (classic neutral officer look)
        ps.append(part("o-strap", (0.0, 2.95, 0.49), (0.16, 1.78, 0.06), "#2b2019", rotation=[0, 0, 0.46]))
    if extra_parts:
        ps.extend(extra_parts)
    return make_actor(
        id_, col, pants, skin, hair, pos=pos, yaw=yaw, face=face,
        pose=pose, keys=keys, hand_targets=hand_targets, stride=stride, parts=ps,
        visible_bones=visible_bones,
    )


def make_soldier(
    id_="soldier",
    pos=(0, 0, 0),
    yaw=0.0,
    shirtless=False,
    face="angry",
    pose=None,
    keys=None,
    hand_targets=None,
    stride=None,
    extra_parts=None,
    visible_bones=None,
) -> dict:
    """Wounded Soviet partisan/soldier with short dark wet hair & bruised brow."""
    skin = "#d6a382"
    hair = "#251e1a"
    col = skin if shirtless else "#626046"
    pants = "#4c4a39"
    ps = [
        part("s-hair-top", (0.0, 0.64, -0.02), (1.38, 0.30, 1.38), hair, "head"),
        part("s-hair-b", (0.0, 0.14, -0.60), (1.36, 0.96, 0.24), hair, "head"),
        part("s-hair-l", (-0.64, 0.22, -0.08), (0.16, 0.68, 0.88), hair, "head"),
        part("s-hair-r", (0.64, 0.22, -0.08), (0.16, 0.68, 0.88), hair, "head"),
        # Subtle dark bruise mark on temple/cheek
        part("s-bruise", (0.34, 0.14, 0.66), (0.28, 0.18, 0.04), "#7c4743", "head"),
    ]
    if shirtless:
        ps += [
            part("s-wound-band", (0.26, 3.02, 0.47), (0.58, 0.42, 0.08), "#c8c2b6"),
            part("s-wound-mark", (0.28, 3.04, 0.52), (0.26, 0.16, 0.04), "#7d312e"),
        ]
    else:
        ps += [
            part("s-belt", (0.0, 2.15, 0.0), (1.60, 0.22, 0.96), "#3a2b20"),
            part("s-collar", (0.0, 3.60, 0.47), (0.76, 0.26, 0.08), "#504e39"),
        ]
    if extra_parts:
        ps.extend(extra_parts)
    return make_actor(
        id_, col, pants, skin, hair, pos=pos, yaw=yaw, face=face,
        pose=pose, keys=keys, hand_targets=hand_targets, stride=stride, parts=ps,
        visible_bones=visible_bones,
    )


def make_wife(
    id_="wife",
    pos=(0, 0, 0),
    yaw=0.0,
    face="remorseful",
    pose=None,
    keys=None,
    hand_targets=None,
    stride=None,
) -> dict:
    """Teacher's blonde wife in dark blouse/dress with white lace collar."""
    skin = "#f0ccb4"
    hair = "#d8be82"
    ps = [
        part("w-hair-top", (0.0, 0.64, -0.02), (1.40, 0.34, 1.38), hair, "head"),
        part("w-hair-b", (0.0, 0.10, -0.62), (1.36, 1.05, 0.28), hair, "head"),
        part("w-bun", (0.0, 0.18, -0.84), (0.64, 0.64, 0.44), hair, "head"),
        part("w-hair-l", (-0.64, 0.18, -0.05), (0.18, 0.82, 0.92), hair, "head"),
        part("w-hair-r", (0.64, 0.18, -0.05), (0.18, 0.82, 0.92), hair, "head"),
        # Crisp white lace collar + skirt
        part("w-collar", (0.0, 3.42, 0.48), (1.10, 0.56, 0.10), "#eceae4"),
        part("w-skirt", (0.0, 1.50, 0.0), (1.68, 1.25, 1.04), "#1f1d22"),
    ]
    return make_actor(
        id_, "#232127", "#1c1a1f", skin, hair, pos=pos, yaw=yaw, face=face,
        pose=pose, keys=keys, hand_targets=hand_targets, stride=stride, parts=ps, scale=0.95,
    )


def make_student(id_: str, pos, yaw=0.0, shirt="#283548", hair="#4b382a", face="serious", pose=None, keys=None, hand_targets=None, parts=None) -> dict:
    ps = [
        part(f"{id_}-h-top", (0.0, 0.64, 0.0), (1.42, 0.34, 1.42), hair, "head"),
        part(f"{id_}-h-b", (0.0, 0.16, -0.60), (1.38, 0.95, 0.24), hair, "head"),
        part(f"{id_}-h-l", (-0.64, 0.24, -0.04), (0.18, 0.65, 0.90), hair, "head"),
        part(f"{id_}-h-r", (0.64, 0.24, -0.04), (0.18, 0.65, 0.90), hair, "head"),
    ]
    if parts:
        ps.extend(parts)
    return make_actor(
        id_, shirt, "#222630", "#ecc5a7", hair, pos=pos, yaw=yaw, face=face,
        pose=pose, keys=keys, hand_targets=hand_targets, parts=ps, scale=0.72,
    )


def make_villager(id_: str, pos, yaw=0.0, coat="#584c45", scarf="#e4dfd4", face="remorseful") -> dict:
    ps = [
        part(f"{id_}-sc-top", (0.0, 0.68, -0.02), (1.50, 0.30, 1.46), scarf, "head"),
        part(f"{id_}-sc-l", (-0.70, 0.04, -0.04), (0.20, 1.24, 1.15), scarf, "head"),
        part(f"{id_}-sc-r", (0.70, 0.04, -0.04), (0.20, 1.24, 1.15), scarf, "head"),
        part(f"{id_}-sc-b", (0.0, 0.08, -0.66), (1.48, 1.24, 0.24), scarf, "head"),
        part(f"{id_}-skirt", (0.0, 1.52, 0.0), (1.72, 1.28, 1.08), coat),
    ]
    return make_actor(id_, coat, "#352e2a", "#e5be9f", "#5c4838", pos=pos, yaw=yaw, face=face, parts=ps, scale=0.94)


# ---------------------------------------------------------------------------
# Handheld Weapon & Prop Attachments (attached to bone='rightArm'/'leftArm')
# ---------------------------------------------------------------------------

def pistol_parts(bone="rightArm") -> list[dict]:
    # In arm-local coords: -Y points forward along the outstretched arm; +Z points UP when raised forward.
    return [
        part("pistol-grip", (0.0, -1.52, -0.05), (0.16, 0.24, 0.42), "#2a2522", bone),
        part("pistol-barrel", (0.0, -1.86, 0.14), (0.16, 0.82, 0.22), "#3a3d42", bone),
    ]


def rifle_parts(bone="rightArm", scope=True) -> list[dict]:
    # Aligned along local -Y so when arm points forward (rx=-1.55), rifle aims straight ahead (+Z) with scope on top (+Z local -> +Y world)!
    ps = [
        part("rifle-stock", (0.0, -1.05, 0.05), (0.20, 1.35, 0.34), "#6e472b", bone),
        part("rifle-body", (0.0, -2.05, 0.10), (0.18, 1.25, 0.26), "#593b25", bone),
        cyl_part("rifle-barrel", (0.0, -3.35, 0.14), 0.12, 2.05, "#2f3338", bone),
    ]
    if scope:
        ps += [
            cyl_part("rifle-scope", (0.0, -2.05, 0.42), 0.20, 1.15, "#1f2328", bone),
            part("rifle-scope-m1", (0.0, -1.80, 0.28), (0.09, 0.10, 0.20), "#2c3138", bone),
            part("rifle-scope-m2", (0.0, -2.30, 0.28), (0.09, 0.10, 0.20), "#2c3138", bone),
        ]
    return ps


def cane_parts(bone="rightArm") -> list[dict]:
    return [
        cyl_part("officer-cane", (0.0, -2.45, 0.04), 0.09, 2.55, "#2c1e16", bone),
        part("officer-cane-tip", (0.0, -3.72, 0.04), (0.11, 0.18, 0.11), "#c8b37b", bone),
    ]


def camera_parts(bone="rightArm") -> list[dict]:
    # Compact handheld cine-camera sitting right in front of officer's eye, lens pointing straight forward (-Y)!
    return [
        part("cine-cam-body", (-0.55, -1.62, 0.30), (0.58, 0.88, 0.72), "#2b2f34", bone),
        cyl_part("cine-cam-lens", (-0.55, -2.22, 0.30), 0.36, 0.48, "#15181c", bone),
        cyl_part("cine-cam-glass", (-0.55, -2.47, 0.30), 0.28, 0.06, "#5a7c99", bone),
        cyl_part("cine-cam-reel1", (-0.55, -1.45, 0.78), 0.44, 0.18, "#3e434a", bone, rotation=[0, 0, math.pi / 2]),
        cyl_part("cine-cam-reel2", (-0.55, -1.84, 0.78), 0.44, 0.18, "#3e434a", bone, rotation=[0, 0, math.pi / 2]),
    ]


def dagger_parts(bone="rightArm") -> list[dict]:
    # Blade extends straight forward along local -Y!
    return [
        part("dagger-hilt", (0.0, -1.56, 0.0), (0.14, 0.44, 0.16), "#3b291d", bone),
        part("dagger-guard", (0.0, -1.80, 0.0), (0.44, 0.08, 0.16), "#4c5056", bone),
        part("dagger-blade", (0.0, -2.32, 0.0), (0.14, 1.02, 0.06), "#d8e2ee", bone),
    ]


def slingshot_parts(bone="leftArm") -> list[dict]:
    # Upright Y-fork (+Z local -> +Y world when arm raised forward) + black elastic bands pulling back (+Y local)
    return [
        part("sling-stem", (0.0, -1.58, 0.22), (0.14, 0.14, 0.52), "#7a5332", bone),
        part("sling-fork-l", (-0.24, -1.58, 0.64), (0.12, 0.12, 0.56), "#7a5332", bone, rotation=[0, -0.45, 0]),
        part("sling-fork-r", (0.24, -1.58, 0.64), (0.12, 0.12, 0.56), "#7a5332", bone, rotation=[0, 0.45, 0]),
        part("sling-band-l", (-0.20, -1.20, 0.72), (0.06, 0.84, 0.06), "#1c1a19", bone, rotation=[0, 0, -0.25]),
        part("sling-band-r", (0.20, -1.20, 0.72), (0.06, 0.84, 0.06), "#1c1a19", bone, rotation=[0, 0, 0.25]),
    ]


def bucket_parts(bone="rightArm") -> list[dict]:
    return [
        cyl_part("metal-bucket", (0.0, -2.05, 0.0), 0.92, 0.96, "#889199", bone),
        cyl_part("bucket-water", (0.0, -1.66, 0.0), 0.80, 0.06, "#6ea3c7", bone),
        part("bucket-handle", (0.0, -1.55, 0.0), (0.94, 0.06, 0.06), "#474d54", bone),
    ]


def shovel_parts(bone="rightArm") -> list[dict]:
    return [
        cyl_part("shovel-shaft", (0.0, -2.15, 0.0), 0.11, 2.7, "#7e5e3d", bone),
        part("shovel-blade", (0.0, -3.55, 0.0), (0.76, 0.92, 0.08), "#5a6066", bone),
    ]


# ---------------------------------------------------------------------------
# Modular 3D Movie Environments
# ---------------------------------------------------------------------------

def env_classroom(assets: dict[str, str], with_top_portrait=True, bullet_holes=False, with_desks=True, with_board=True, extra=None) -> list[dict]:
    nodes = [
        box("cr-floor", (0, -0.2, 0), (26, 0.4, 24), "#4b392b"),
        # Iconic light teal-blue peeling plaster walls matching the movie classroom!
        box("cr-wall-back", (0, 5.2, -5.5), (26, 11, 0.5), "#869ca1"),
        box("cr-plaster-patch1", (-5.5, 4.4, -5.22), (3.4, 3.2, 0.06), "#c7c8be"),
        box("cr-plaster-patch2", (5.8, 3.2, -5.22), (2.8, 3.6, 0.06), "#c7c8be"),
        box("cr-wall-left", (-10, 5.2, 1), (0.5, 11, 24), "#7e9398"),
        box("cr-wall-right", (10, 5.2, 1), (0.5, 11, 24), "#7e9398"),
        box("cr-ceiling", (0, 10.4, 0), (26, 0.4, 24), "#a8a9a0"),
        # Teacher desk on right-front
        box("cr-tdesk-top", (4.6, 2.2, -1.8), (3.4, 0.18, 1.9), "#5d432f"),
        box("cr-tdesk-body", (4.6, 1.1, -1.8), (3.1, 2.1, 1.6), "#473324"),
        # Wooden doorway on left wall
        box("cr-door-frame", (-9.68, 3.6, -1.6), (0.35, 7.2, 3.2), "#473324"),
        box("cr-door-leaf", (-9.55, 3.6, -1.6), (0.14, 6.8, 2.8), "#3a291e"),
    ]
    if with_board:
        nodes.append(img_card("cr-chalkboard", assets["chalkboard"], (0, 4.2, -5.18), (6.4, 3.9, 0.12)))
        nodes.append(box("cr-chalk-ledge", (0, 2.15, -4.98), (6.5, 0.16, 0.36), "#5d432e"))
    if with_top_portrait:
        nodes.append(img_card("cr-top-portrait", assets["neutral_portrait"], (0, 7.2, -5.18), (1.65, 2.1, 0.10)))
    if bullet_holes:
        for i, (bx, by) in enumerate([(-2.8, 5.8), (-1.4, 4.7), (1.8, 5.5), (2.9, 4.2), (0.4, 6.2), (-3.5, 3.8)]):
            nodes.append(box(f"cr-bullet-{i}", (bx, by, -5.12), (0.32, 0.32, 0.08), "#cfd0c8"))
            nodes.append(box(f"cr-bullet-c{i}", (bx, by, -5.08), (0.14, 0.14, 0.08), "#36383a"))
    if with_desks:
        # School wooden benches / desks in foreground
        for row in range(2):
            for col_x in [-3.4, 0.0, 3.4]:
                z = 2.6 + row * 3.4
                nodes.append(box(f"cr-desk-{row}-{col_x}", (col_x, 1.75, z), (2.4, 0.16, 1.1), "#6b4f37"))
                nodes.append(box(f"cr-desk-l-{row}-{col_x}", (col_x - 1.0, 0.85, z), (0.16, 1.7, 0.9), "#4c3827"))
                nodes.append(box(f"cr-desk-r-{row}-{col_x}", (col_x + 1.0, 0.85, z), (0.16, 1.7, 0.9), "#4c3827"))
    if extra:
        nodes.extend(extra)
    return nodes


def env_classroom_window(extra=None) -> list[dict]:
    """Schoolhouse window interior/exterior view with wooden mullions & lush trees outside."""
    nodes = [
        box("cw-wall-top", (0, 8.2, 0), (22, 3.8, 0.8), "#83999e"),
        box("cw-wall-bot", (0, 1.2, 0), (22, 2.4, 0.8), "#83999e"),
        box("cw-wall-l", (-6.8, 4.5, 0), (7.6, 5.4, 0.8), "#83999e"),
        box("cw-wall-r", (6.8, 4.5, 0), (7.6, 5.4, 0.8), "#83999e"),
        box("cw-sill", (0, 2.42, 0.1), (6.4, 0.24, 1.3), "#5b412d"),
        # Window wood frame & mullions
        box("cw-frame-t", (0, 6.3, 0.0), (6.2, 0.26, 0.45), "#543b28"),
        box("cw-frame-l", (-3.0, 4.35, 0.0), (0.26, 4.1, 0.45), "#543b28"),
        box("cw-frame-r", (3.0, 4.35, 0.0), (0.26, 4.1, 0.45), "#543b28"),
        box("cw-mull-v", (0.0, 4.35, 0.0), (0.18, 4.0, 0.35), "#543b28"),
        box("cw-mull-h", (0.0, 4.55, 0.0), (6.0, 0.16, 0.35), "#543b28"),
        # Exterior grass & trees visible outside window
        box("cw-ext-ground", (0, -0.3, -12), (40, 0.5, 24), "#4b693c"),
        box("cw-ext-foliage1", (-4.5, 5.5, -8), (6.5, 7.5, 4.0), "#2e4829"),
        box("cw-ext-foliage2", (4.8, 6.2, -9), (7.0, 8.2, 4.5), "#375530"),
        box("cw-ext-foliage3", (0.0, 7.4, -14), (16.0, 9.0, 4.0), "#415f38"),
    ]
    if extra:
        nodes.extend(extra)
    return nodes


def env_school_yard(with_monument=True, with_schoolhouse=True, extra=None) -> list[dict]:
    """Green yard outside white stucco schoolhouse with picket fence & stone pedestal monument."""
    nodes = [
        box("sy-ground", (0, -0.25, 0), (90, 0.5, 90), "#536e42"),
        box("sy-path", (0, 0.02, 5.5), (4.6, 0.05, 16), "#9d9a8c"),
    ]
    # White picket fence along z = -4.2
    nodes += [
        box("sy-rail-t", (0, 2.1, -4.2), (34, 0.16, 0.14), "#cfd1c8"),
        box("sy-rail-b", (0, 0.9, -4.2), (34, 0.16, 0.14), "#cfd1c8"),
    ]
    for i in range(-15, 16):
        nodes.append(box(f"sy-picket-{i}", (i * 1.1, 1.5, -4.1), (0.28, 2.9, 0.10), "#d7d9d0"))
    # Dense green foliage treeline behind fence (keeping x=-22..-4 clear so schoolhouse windows are unobstructed!)
    tree_list = [(-27, -13, 8.2), (2, -13, 9.2), (10, -11, 8.0), (17, -10, 7.8)] if with_schoolhouse else [(-14, -10, 7.5), (-7, -11, 8.5), (0, -13, 9.2), (8, -11, 8.0), (15, -10, 7.8)]
    for i, (tx, tz, sz) in enumerate(tree_list):
        nodes.append(cyl(f"sy-tr-{i}", (tx, 3.0, tz), 0.75, 6.0, "#4c392a"))
        nodes.append(box(f"sy-can-{i}", (tx, 7.5, tz), (sz, 6.2, sz * 0.8), "#3a5632" if i % 2 == 0 else "#46653b"))
    if with_monument:
        # Stepped grey stone monument pedestal matching #11, #15, #22, #23
        nodes += [
            box("mon-step1", (0, 0.35, -2.5), (3.4, 0.7, 2.8), "#8f948e"),
            box("mon-step2", (0, 1.0, -2.5), (2.8, 0.6, 2.2), "#989d97"),
            box("mon-plinth", (0, 3.1, -2.5), (2.2, 3.8, 1.7), "#8b908a"),
            box("mon-cap", (0, 5.15, -2.5), (2.5, 0.35, 1.95), "#9ea39d"),
            # Stylized statue legs/base atop pedestal
            box("mon-statue-b", (0, 6.4, -2.5), (1.35, 2.2, 1.1), "#a5aaa4"),
        ]
    if with_schoolhouse:
        # White stucco schoolhouse building to rear-left / background
        nodes += [
            box("sh-wall", (-12.5, 4.8, -16), (22, 9.6, 10), "#d7d6ce"),
            box("sh-roof", (-12.5, 10.6, -16), (23.4, 2.2, 11.4), "#5b483d"),
            box("sh-win1", (-17.5, 5.0, -10.95), (2.6, 3.4, 0.16), "#282c30"),
            box("sh-win2", (-12.5, 5.0, -10.95), (2.6, 3.4, 0.16), "#282c30"),
            box("sh-win3", (-7.5, 5.0, -10.95), (2.6, 3.4, 0.16), "#282c30"),
            box("sh-door", (-4.2, 3.1, -10.95), (2.2, 5.6, 0.22), "#49372a"),
        ]
    if extra:
        nodes.extend(extra)
    return nodes


def env_home_yard(extra=None) -> list[dict]:
    """Sunny peasant cottage yard with wooden well, stone storage shed & plank door."""
    nodes = [
        box("hy-ground", (0, -0.25, 0), (70, 0.5, 70), "#6b794e"),
        box("hy-dirt", (0, 0.02, 1.5), (12, 0.05, 10), "#8e826c"),
        # Stone & plaster storage-room shed wall
        box("hy-shed-wall", (0, 4.4, -4.5), (18, 8.8, 1.2), "#bcb6a6"),
        box("hy-shed-roof", (0, 9.4, -5.0), (19.5, 1.4, 5.5), "#59483b"),
        # Recessed dark doorway + weathered wooden plank door
        box("hy-door-void", (0, 3.1, -4.05), (2.6, 6.2, 0.4), "#151210"),
        box("hy-door-frame-l", (-1.45, 3.1, -3.82), (0.28, 6.4, 0.36), "#4f3c2d"),
        box("hy-door-frame-r", (1.45, 3.1, -3.82), (0.28, 6.4, 0.36), "#4f3c2d"),
        box("hy-door-frame-t", (0.0, 6.3, -3.82), (3.18, 0.30, 0.36), "#4f3c2d"),
        box("hy-small-win", (-4.8, 5.2, -3.85), (1.3, 1.1, 0.24), "#211d19"),
        # Wooden well to the right
        box("hy-well-base", (5.6, 1.1, 0.5), (2.4, 2.2, 2.4), "#6d553f"),
        box("hy-well-p1", (4.5, 3.1, 0.5), (0.24, 3.8, 0.24), "#5b4431"),
        box("hy-well-p2", (6.7, 3.1, 0.5), (0.24, 3.8, 0.24), "#5b4431"),
        box("hy-well-roof", (5.6, 5.2, 0.5), (3.0, 0.55, 2.8), "#4c3829"),
        # Garden foliage
        box("hy-bush1", (-8.5, 2.6, -2.5), (4.5, 5.2, 3.8), "#3a572f"),
        box("hy-bush2", (9.5, 3.2, -3.0), (5.5, 6.4, 4.2), "#416134"),
    ]
    if extra:
        nodes.extend(extra)
    return nodes


def blocky_dog(id_="dog", pos=(0, 0, 0), rot=(0, 0, 0)) -> dict:
    """Custom animated blocky black German Shepherd dog barking at shed door (#29)."""
    head = group(f"{id_}-head", [
        box(f"{id_}-skull", (0, 0.2, 0.2), (0.58, 0.54, 0.68), "#1c1c1e"),
        box(f"{id_}-snout", (0, 0.08, 0.68), (0.34, 0.30, 0.52), "#242428"),
        box(f"{id_}-ear-l", (-0.22, 0.64, 0.08), (0.14, 0.40, 0.16), "#18181a"),
        box(f"{id_}-ear-r", (0.22, 0.64, 0.08), (0.14, 0.40, 0.16), "#18181a"),
        box(f"{id_}-jaw", (0, -0.10, 0.60), (0.26, 0.12, 0.42), "#3a2224"),
    ], (0, 1.48, 0.85))
    track(head, "rotation", [-0.15, 0, 0], [-0.48, 0.12, 0], 0.1, 0.35)
    track(head, "rotation", [-0.48, 0.12, 0], [-0.10, -0.08, 0], 0.35, 0.6)
    track(head, "rotation", [-0.10, -0.08, 0], [-0.46, 0.10, 0], 0.6, 0.85)
    tail = box(f"{id_}-tail", (0, 1.45, -1.05), (0.16, 0.16, 0.95), "#1c1c1e", rotation=[0.45, 0, 0])
    track(tail, "rotation", [0.45, -0.25, 0], [0.55, 0.25, 0], 0.1, 0.9)
    return group(id_, [
        box(f"{id_}-body", (0, 1.18, 0), (0.76, 0.78, 1.75), "#1d1d20"),
        box(f"{id_}-chest", (0, 1.12, 0.68), (0.68, 0.66, 0.46), "#3c3228"),
        box(f"{id_}-fl", (-0.26, 0.52, 0.58), (0.22, 1.04, 0.22), "#232120"),
        box(f"{id_}-fr", (0.26, 0.52, 0.58), (0.22, 1.04, 0.22), "#232120"),
        box(f"{id_}-bl", (-0.26, 0.52, -0.58), (0.22, 1.04, 0.22), "#232120"),
        box(f"{id_}-br", (0.26, 0.52, -0.58), (0.22, 1.04, 0.22), "#232120"),
        head,
        tail,
    ], pos, rotation=list(rot))


def env_dim_barn(extra=None) -> list[dict]:
    """Dark weathered stone & timber storage room where the wounded Soviet soldier hides."""
    nodes = [
        box("bn-floor", (0, -0.2, 0), (18, 0.4, 18), "#3a3228"),
        box("bn-back", (0, 4.5, -5.2), (18, 9.5, 0.6), "#4f463c"),
        box("bn-left", (-7.5, 4.5, 0), (0.6, 9.5, 18), "#443c34"),
        box("bn-right", (7.5, 4.5, 0), (0.6, 9.5, 18), "#443c34"),
        box("bn-ceil", (0, 9.0, 0), (18, 0.5, 18), "#2c251f"),
        # Timber beams & leaning ladder
        box("bn-beam1", (-3.5, 4.5, -4.7), (0.45, 9.0, 0.45), "#38281c"),
        box("bn-beam2", (3.8, 4.5, -4.7), (0.45, 9.0, 0.45), "#38281c"),
        box("bn-ladder-l", (4.5, 3.2, -3.2), (0.16, 6.8, 0.16), "#5d4631", rotation=[0, 0, -0.45]),
        box("bn-ladder-r", (5.5, 2.7, -3.2), (0.16, 6.8, 0.16), "#5d4631", rotation=[0, 0, -0.45]),
        # Wooden crate & hay
        box("bn-crate", (-4.8, 0.9, -3.4), (2.2, 1.8, 1.8), "#4c3b2b"),
        box("bn-straw", (1.2, 0.16, -3.2), (3.4, 0.32, 2.2), "#7a6b48"),
    ]
    if extra:
        nodes.extend(extra)
    return nodes


def env_night_bedroom(extra=None) -> list[dict]:
    """Cool moonlit bedroom where teacher sits in silent fear while wife senses trouble."""
    nodes = [
        box("nb-floor", (0, -0.2, 0), (18, 0.4, 18), "#272930"),
        box("nb-back", (0, 4.5, -5.0), (18, 9.2, 0.5), "#3e4656"),
        box("nb-left", (-7.5, 4.5, 0), (0.5, 9.2, 18), "#343b49"),
        box("nb-right", (7.5, 4.5, 0), (0.5, 9.2, 18), "#343b49"),
        # Wooden bedframe, blanket, pillow
        box("nb-bed-base", (0, 0.9, -1.2), (5.8, 1.6, 4.2), "#3a2e28"),
        box("nb-blanket", (0, 1.75, -1.1), (5.6, 0.55, 3.9), "#4c5a70"),
        box("nb-pillow", (-1.8, 2.15, -2.2), (1.8, 0.45, 1.2), "#b8c4d6"),
        box("nb-headboard", (-2.9, 2.5, -1.2), (0.28, 3.2, 4.2), "#2f241f"),
        # Moonlit bedroom window
        box("nb-win", (2.8, 5.2, -4.68), (2.8, 3.2, 0.14), "#6d89b3"),
        box("nb-win-m1", (2.8, 5.2, -4.58), (0.14, 3.2, 0.16), "#272d38"),
        box("nb-win-m2", (2.8, 5.2, -4.58), (2.8, 0.14, 0.16), "#272d38"),
    ]
    if extra:
        nodes.extend(extra)
    return nodes


def env_lantern_cellar(extra=None) -> list[dict]:
    """Dark timbered night ruins illuminated by warm glowing amber oil lantern (#45, #46)."""
    nodes = [
        box("lc-floor", (0, -0.2, 0), (20, 0.4, 20), "#25201c"),
        box("lc-back", (0, 4.5, -5.5), (20, 9.5, 0.6), "#342c24"),
        box("lc-left", (-8.0, 4.5, 0), (0.6, 9.5, 20), "#2d251e"),
        # Diagonal charred timber beam across cellar (iconic composition in #45!)
        box("lc-diag-beam", (-0.5, 2.8, 0.2), (0.65, 9.8, 0.65), "#543b24", rotation=[0, 0, -0.68]),
        box("lc-rubble1", (-3.8, 0.6, -2.5), (2.4, 1.2, 1.8), "#3e3730"),
        box("lc-rubble2", (4.2, 0.8, -3.2), (2.8, 1.6, 2.2), "#3a332c"),
    ]
    if extra:
        nodes.extend(extra)
    return nodes


def oil_lantern(id_="lantern", pos=(0, 2.8, 0.8)) -> dict:
    return group(id_, [
        cyl(f"{id_}-base", (0, -0.42, 0), 0.56, 0.32, "#4a3e32"),
        cyl("glow-lantern-glass", (0, 0.0, 0), 0.42, 0.68, "#ffb732"),
        cyl(f"{id_}-top", (0, 0.44, 0), 0.52, 0.20, "#3b3229"),
    ], pos)


def env_meadow(sunset=False, with_horse=False, extra=None) -> list[dict]:
    """Open twilight / sunset Russian meadow (#47, #65)."""
    sky_col = "#84687a" if sunset else "#4f6573"
    hill_col = "#2f474d" if sunset else "#3b4f4a"
    ground_col = "#364c3d" if sunset else "#3f533c"
    nodes = [
        box("md-ground", (0, -0.25, 0), (140, 0.5, 140), ground_col),
        box("md-track", (-5.5, 0.02, 0), (4.2, 0.06, 90), "#6b7365"),
        box("md-sky-band", (0, 14, -55), (160, 26, 0.5), sky_col),
        box("md-horizon-glow", (0, 5.5, -54), (160, 7.5, 0.5), "#c97e73" if sunset else "#6d8491"),
        box("md-hills", (0, 2.2, -46), (140, 5.2, 6.0), hill_col),
    ]
    if with_horse:
        # Distant pale blocky horse grazing in sunset meadow (#65!)
        nodes.append(group("md-horse", [
            box("h-body", (0, 2.1, 0), (1.1, 1.2, 2.7), "#b5c0c9"),
            box("h-neck", (0, 2.8, 1.3), (0.65, 1.3, 0.75), "#b5c0c9", rotation=[0.45, 0, 0]),
            box("h-head", (0, 3.3, 1.85), (0.55, 0.58, 1.05), "#a8b4be"),
            box("h-l1", (-0.36, 0.9, 0.95), (0.28, 1.8, 0.28), "#9eaab4"),
            box("h-l2", (0.36, 0.9, 0.95), (0.28, 1.8, 0.28), "#9eaab4"),
            box("h-l3", (-0.36, 0.9, -0.95), (0.28, 1.8, 0.28), "#9eaab4"),
            box("h-l4", (0.36, 0.9, -0.95), (0.28, 1.8, 0.28), "#9eaab4"),
        ], (-6.5, 0, -14.0), rotation=[0, 0.75, 0]))
    if extra:
        nodes.extend(extra)
    return nodes


def env_warplane_cabin(extra=None) -> list[dict]:
    """Abandoned green-grey wrecked warplane cabin with curved metallic ribs & straw floor."""
    nodes = [
        box("wp-floor", (0, -0.2, 0), (12, 0.4, 24), "#6e6858"),
        # Scattered straw layer across fuselage floor (iconic in #60, #62!)
        box("wp-straw-base", (0, 0.04, 0), (9.6, 0.12, 18), "#a5966a"),
        box("wp-wall-l", (-5.2, 3.8, 0), (0.4, 8.2, 24), "#51574c"),
        box("wp-wall-r", (5.2, 3.8, 0), (0.4, 8.2, 24), "#51574c"),
        box("wp-back", (0, 3.8, -9.5), (11, 8.2, 0.5), "#474d43"),
        box("wp-ceil", (0, 7.8, 0), (11, 0.4, 24), "#464c42"),
    ]
    # Structural metal fuselage ribs
    for z in [-7.5, -4.5, -1.5, 1.5, 4.5, 7.5]:
        nodes.append(box(f"wp-rib-l-{z}", (-4.9, 3.8, z), (0.38, 8.0, 0.36), "#3a3f37"))
        nodes.append(box(f"wp-rib-r-{z}", (4.9, 3.8, z), (0.38, 8.0, 0.36), "#3a3f37"))
        nodes.append(box(f"wp-rib-t-{z}", (0.0, 7.5, z), (10.2, 0.38, 0.36), "#3a3f37"))
    # Bright open hatch doorway glow on right-back
    nodes.append(box("wp-hatch-frame", (4.95, 3.4, -2.5), (0.28, 5.4, 3.2), "#30342e"))
    nodes.append(box("wp-hatch-sky", (5.12, 3.4, -2.5), (0.10, 4.8, 2.7), "#b9c5c9"))
    # Straw clumps
    for i, (sx, sz) in enumerate([(-2.8, -2.0), (2.2, 1.4), (-1.4, 3.2), (1.8, -3.5), (0.2, 0.8)]):
        nodes.append(box(f"wp-hay-{i}", (sx, 0.14, sz), (1.8, 0.14, 0.9), "#b6a574", rotation=[0, i * 0.6, 0]))
    if extra:
        nodes.extend(extra)
    return nodes


def staff_car(id_="staff-car", pos=(0, 0, 0), rot=(0, 0, 0)) -> dict:
    """Vintage 1940s glossy black officer staff car (#52, #53, #61, #80)."""
    return group(id_, [
        box(f"{id_}-body", (0, 1.25, 0), (3.1, 1.25, 7.2), "#1b1d22"),
        box(f"{id_}-cabin", (0, 2.38, -0.4), (2.8, 1.15, 3.6), "#1f2228"),
        box(f"{id_}-glass", (0, 2.40, -0.4), (2.88, 0.72, 3.1), "#758899"),
        box(f"{id_}-hood", (0, 1.55, 2.3), (2.5, 0.85, 2.3), "#181a1f"),
        box(f"{id_}-grille", (0, 1.38, 3.56), (1.3, 0.95, 0.14), "#9ba3ab"),
        cyl(f"{id_}-w1", (-1.55, 0.72, 2.2), 1.35, 0.36, "#141416", rotation=[0, 0, math.pi / 2]),
        cyl(f"{id_}-w2", (1.55, 0.72, 2.2), 1.35, 0.36, "#141416", rotation=[0, 0, math.pi / 2]),
        cyl(f"{id_}-w3", (-1.55, 0.72, -2.2), 1.35, 0.36, "#141416", rotation=[0, 0, math.pi / 2]),
        cyl(f"{id_}-w4", (1.55, 0.72, -2.2), 1.35, 0.36, "#141416", rotation=[0, 0, math.pi / 2]),
    ], pos, rotation=list(rot))


def transport_plane(id_="plane", pos=(0, 0, -14), rot=(0, 0.25, 0)) -> dict:
    """Vintage twin-engine transport aircraft on the airfield (#52)."""
    return group(id_, [
        cyl(f"{id_}-fuse", (0, 3.4, 0), 2.8, 16.5, "#9ea8ae", rotation=[0, 0, math.pi / 2]),
        box(f"{id_}-wing", (0, 3.0, 0), (3.4, 0.45, 22.0), "#8d979e"),
        box(f"{id_}-tail-v", (-7.6, 5.2, 0), (2.2, 3.6, 0.35), "#8d979e"),
        box(f"{id_}-tail-h", (-7.4, 3.8, 0), (1.8, 0.30, 6.8), "#8d979e"),
        cyl(f"{id_}-eng1", (1.4, 2.9, 4.2), 1.2, 2.2, "#626a70", rotation=[0, 0, math.pi / 2]),
        cyl(f"{id_}-eng2", (1.4, 2.9, -4.2), 1.2, 2.2, "#626a70", rotation=[0, 0, math.pi / 2]),
    ], pos, rotation=list(rot))


def env_airfield(with_plane=False, with_car=True, extra=None) -> list[dict]:
    """Open grassy/dusty WWII airfield apron under pale blue sky (#50, #52, #53, #56, #61)."""
    nodes = [
        box("af-ground", (0, -0.25, 0), (160, 0.5, 160), "#7b8572"),
        box("af-runway", (0, 0.02, -6), (140, 0.05, 22), "#919186"),
        box("af-treeline", (0, 2.4, -42), (160, 5.0, 4.0), "#4b5c49"),
    ]
    if with_plane:
        nodes.append(transport_plane("af-plane", (4.0, 0.0, -16.0), (0, 0.15, 0)))
    if with_car:
        nodes.append(staff_car("af-car", (2.8, 0.0, -3.2), (0, 1.32, 0)))
    if extra:
        nodes.extend(extra)
    return nodes


def env_ruined_burial(extra=None) -> list[dict]:
    """Crumbling plaster ruined building where teacher buries rifle and soldier (#73)."""
    nodes = [
        box("rb-floor", (0, -0.25, 0), (30, 0.5, 30), "#685c4e"),
        box("rb-wall-back", (0, 4.8, -5.5), (22, 9.6, 0.7), "#c5bfb2"),
        box("rb-brick-gap", (4.5, 3.2, -5.05), (4.2, 5.4, 0.2), "#8c6954"),
        box("rb-wall-l", (-8.5, 4.8, 0), (0.7, 9.6, 18), "#bab3a5"),
        # Dug earth burial trench & dirt mound
        box("rb-trench", (-1.2, 0.08, 0.6), (5.2, 0.25, 2.4), "#382d22"),
        box("rb-mound", (-2.6, 0.62, 1.9), (3.8, 1.2, 2.1), "#5b4a3a"),
        box("rb-rubble", (5.5, 0.7, -2.5), (3.2, 1.4, 2.6), "#9b9384"),
    ]
    if extra:
        nodes.extend(extra)
    return nodes


# ---------------------------------------------------------------------------
# Scene Factory Helper
# ---------------------------------------------------------------------------

def make_scene(
    idx: int,
    start: float,
    end: float,
    nodes: list[dict],
    actors: list[dict],
    cam,
    target,
    label: str,
    cam_end=None,
    tgt_end=None,
    fov=32,
    bg="#9eb6c4",
    bg_strength=0.55,
    sun_energy=2.8,
    sun_color="#fff4e2",
    fill_energy=1.15,
    rim_energy=480.0,
    shake=0.0,
) -> dict:
    sc = {
        "cut_index": idx,
        "start": round(start, 3),
        "duration": round(end - start, 3),
        "label": label,
        "environment": "story",
        "camera": "medium_follow",
        "cameraPosition": list(cam),
        "cameraTarget": list(target),
        "fov": fov,
        "background": bg,
        "bgStrength": bg_strength,
        "sunEnergy": sun_energy,
        "sunColor": sun_color,
        "fillEnergy": fill_energy,
        "rimEnergy": rim_energy,
        "handheld": False,
        "shake": shake,
        "sfx": "none",
        "actors": actors,
        "props": [{"type": "story_stage", "nodes": nodes}],
        "source_interval": [round(start, 3), round(end, 3)],
        "source_evidence": {
            "source_video": "input/fb_reel_3/reel.mp4",
            "expected_action": label,
            "review_status": "unreviewed_candidate",
        },
    }
    if cam_end is not None:
        sc["cameraEndPosition"] = list(cam_end)
    if tgt_end is not None:
        sc["cameraEndTarget"] = list(tgt_end)
    return sc


# ---------------------------------------------------------------------------
# All 83 Exact-Cut Source-Replicated Scenes (0.000s -> 177.152s)
# ---------------------------------------------------------------------------

def build_all_83_scenes(cuts: list[list[float]], assets: dict[str, str]) -> list[dict]:
    L_CLASS = dict(bg="#7e949a", bg_strength=0.54, sun_energy=2.5, sun_color="#edf4f7", fill_energy=1.25, rim_energy=440)
    L_YARD = dict(bg="#9ec1d4", bg_strength=0.62, sun_energy=3.0, sun_color="#fff7e6", fill_energy=1.25, rim_energy=520)
    L_BW = dict(bg="#989898", bg_strength=0.58, sun_energy=2.7, sun_color="#f5f5f5", fill_energy=1.15, rim_energy=460)
    L_DIM = dict(bg="#26221e", bg_strength=0.35, sun_energy=1.9, sun_color="#e8dcc8", fill_energy=1.05, rim_energy=420)
    L_NIGHT = dict(bg="#1c2436", bg_strength=0.38, sun_energy=1.8, sun_color="#b8d0f2", fill_energy=1.0, rim_energy=420)
    L_LANTERN = dict(bg="#1a1410", bg_strength=0.32, sun_energy=2.1, sun_color="#ffbf66", fill_energy=0.95, rim_energy=460)
    L_DUSK = dict(bg="#516675", bg_strength=0.52, sun_energy=2.2, sun_color="#c6d8e6", fill_energy=1.1, rim_energy=440)
    L_SUNSET = dict(bg="#88687a", bg_strength=0.55, sun_energy=2.4, sun_color="#f7b999", fill_energy=1.1, rim_energy=480)
    L_PLANE = dict(bg="#3c4239", bg_strength=0.42, sun_energy=2.2, sun_color="#e2e8dc", fill_energy=1.15, rim_energy=440)
    L_AIR = dict(bg="#a5bdd0", bg_strength=0.64, sun_energy=3.0, sun_color="#fff7e8", fill_energy=1.2, rim_energy=500)

    scenes: list[dict] = []

    def add(i: int, nodes, actors, cam, tgt, label, **kw):
        _, s0, s1 = cuts[i]
        scenes.append(make_scene(i, s0, s1, nodes, actors, cam, tgt, label, **kw))

    # --- #00 (0.0-1.7s): Schoolboy cocking wooden Y-slingshot aiming up-right ---
    boy0 = make_student(
        "boy-sling", (0.2, 0.0, 2.2), yaw=0.15, shirt="#222a3a", hair="#4d3929", face="angry",
        pose={"head": [-0.10, 0.12, 0], "leftArm": [-1.72, 0.25, 0.1], "rightArm": [-1.52, -0.35, -0.1]},
        keys={
            "rightArm": [[0, [-1.52, -0.30, -0.1]], [0.55, [-1.32, -0.45, -0.1]], [1, [-1.25, -0.48, -0.1]]],
            "leftArm": [[0, [-1.72, 0.25, 0.1]], [1, [-1.78, 0.30, 0.1]]],
        },
        parts=slingshot_parts("leftArm"),
    )
    peer0 = make_student("boy-peer", (-2.1, 0.0, 1.8), yaw=0.3, shirt="#3b414c", hair="#5c4734", face="serious")
    add(0, env_classroom(assets, with_desks=False), [boy0, peer0], [0.5, 3.1, 7.1], [0.1, 2.75, 2.0],
        "s00_boy_cocks_slingshot", cam_end=[0.4, 3.05, 6.6], fov=28, **L_CLASS)

    # --- #01 (1.7-3.3s): Classroom chalkboard, seated kids, framed portrait above board ---
    kids1 = [
        make_student("kid1", (-3.2, -0.4, 3.6), yaw=math.pi, shirt="#334155", pose=sit_pose()),
        make_student("kid2", (-0.8, -0.4, 3.6), yaw=math.pi, shirt="#7c5058", hair="#695238", pose=sit_pose()),
        make_student("kid3", (1.6, -0.4, 3.6), yaw=math.pi, shirt="#3e4c3f", pose=sit_pose()),
        make_student("kid4", (3.6, -0.4, 3.6), yaw=math.pi, shirt="#4b3f5c", hair="#856948", pose=sit_pose()),
    ]
    add(1, env_classroom(assets, with_top_portrait=True), kids1, [0.0, 4.4, 9.6], [0.0, 4.6, -5.0],
        "s01_classroom_chalkboard_and_portrait", cam_end=[0.0, 4.7, 8.6], fov=38, **L_CLASS)

    # --- #02 (3.3-5.8s): Teacher crouching on floor picking up Pushkin portrait ---
    p_card2 = img_card("floor-pushkin", assets["pushkin"], (0.0, 0.72, 1.35), (1.7, 2.15, 0.08), rotation=[-0.55, 0, 0])
    track(p_card2, "position", [0.0, 0.65, 1.35], [0.0, 1.90, 1.25], 0.15, 0.90)
    track(p_card2, "rotation", [-0.75, 0, 0], [-0.22, 0, 0], 0.15, 0.90)
    t2 = make_teacher(
        pos=(0.0, -0.7, 0.0), yaw=0.0, outfit="suit", face="shocked",
        pose={"rootRotation": [0.42, 0, 0], "head": [0.35, 0, 0], "leftLeg": [-0.8, 0, 0], "rightLeg": [-0.6, 0, 0]},
        keys={
            "position": [[0, [0.0, -0.75, 0.0]], [1, [0.0, -0.25, 0.0]]],
            "rootRotation": [[0, [0.48, 0, 0]], [1, [0.22, 0, 0]]],
        },
        hand_targets={
            "left": {"keys": [[0, [-0.65, 0.72, 1.25]], [1, [-0.65, 1.85, 1.15]]]},
            "right": {"keys": [[0, [0.65, 0.72, 1.25]], [1, [0.65, 1.85, 1.15]]]},
        },
    )
    add(2, env_classroom(assets, with_top_portrait=False, with_desks=False, extra=[p_card2]), [t2],
        [0.4, 4.1, 6.2], [0.0, 1.8, 0.9], "s02_teacher_picks_up_pushkin", fov=34, **L_CLASS)

    # --- #03 (5.8-7.4s): Teacher holding framed portrait against blue plaster wall ---
    p_card3 = img_card("held-pushkin-3", assets["pushkin"], (-1.15, 2.55, 1.05), (1.65, 2.1, 0.08), rotation=[0, 0.75, 0])
    t3 = make_teacher(
        pos=(0.55, 0.0, 0.0), yaw=-0.55, outfit="suit", face="shocked",
        pose={"head": [0.05, -0.22, 0]},
        keys={"head": [[0, [0.05, -0.15, 0]], [0.6, [0.0, -0.45, 0]], [1, [0.0, -0.45, 0]]]},
        hand_targets={"left": [-0.85, 2.65, 0.95], "right": [-0.55, 2.35, 1.15]},
    )
    add(3, env_classroom(assets, with_top_portrait=False, extra=[p_card3]), [t3],
        [0.0, 4.2, 6.4], [-0.1, 3.5, 0.2], "s03_teacher_holds_portrait_by_wall", fov=30, **L_CLASS)

    # --- #04 (7.4-8.5s): Stern officer bursts through classroom doorway ---
    o4 = make_officer(
        pos=(-2.0, 0.0, -1.0), yaw=0.25, face="angry",
        pose={"leftArm": [-0.25, 0, -0.08], "rightArm": [-0.35, 0, 0.08]},
        keys={"position": [[0, [-2.4, 0.0, -2.2]], [1, [-0.3, 0.0, 0.2]]]},
        stride={"rate": 9, "amplitude": 0.65},
    )
    add(4, env_classroom(assets, with_top_portrait=False), [o4],
        [0.4, 4.3, 6.4], [-0.5, 3.8, -0.2], "s04_officer_bursts_into_classroom", fov=28, **L_CLASS)

    # --- #05 (8.5-10.1s): Over-shoulder of officer facing startled teacher by chalkboard ---
    o5 = make_officer(pos=(-1.8, 0.0, 2.8), yaw=2.55, face="serious")
    t5 = make_teacher(
        pos=(1.2, 0.0, -1.6), yaw=-0.35, outfit="suit", face="panicked",
        pose={"leftArm": [-0.55, 0, -0.12], "rightArm": [-0.55, 0, 0.12]},
        keys={"head": [[0, [0, -0.1, 0]], [0.5, [0.06, -0.25, 0]], [1, [0.04, -0.2, 0]]]},
    )
    add(5, env_classroom(assets, with_top_portrait=False), [o5, t5],
        [-2.8, 4.4, 6.2], [0.7, 3.8, -1.2], "s05_officer_confronts_teacher", fov=30, **L_CLASS)

    # --- #06 (10.1-11.9s): Close-up officer looking sternly down at fallen portrait ---
    o6 = make_officer(
        pos=(0.0, 0.0, 0.0), yaw=0.05, face="angry",
        pose={"head": [0.22, -0.12, 0]},
        keys={"head": [[0, [0.05, 0.0, 0]], [0.55, [0.32, -0.18, 0]], [1, [0.28, -0.15, 0]]]},
    )
    add(6, env_classroom(assets, with_top_portrait=False), [o6],
        [0.2, 4.65, 4.6], [0.0, 4.35, 0.0], "s06_officer_sees_portrait_on_floor", fov=24, **L_CLASS)

    # --- #07 (11.9-16.9s): Wide classroom — teacher nervously holds portrait & lies to officer ---
    p_card7 = img_card("floor-held-7", assets["neutral_portrait"], (1.2, 2.55, -0.7), (1.45, 1.85, 0.08), rotation=[0, -1.15, 0])
    track(p_card7, "position", [1.3, 2.25, -0.7], [0.8, 2.65, -0.5], 0.1, 0.6)
    o7 = make_officer(
        pos=(-2.1, 0.0, -1.2), yaw=1.15, face="serious",
        pose={"rightArm": [-0.65, 0, 0.12]},
        keys={"head": [[0, [0, 0.1, 0]], [0.5, [0.08, -0.05, 0]], [1, [0, 0.08, 0]]]},
        extra_parts=cane_parts("rightArm"),
    )
    t7 = make_teacher(
        pos=(2.3, 0.0, -1.2), yaw=-1.25, outfit="suit", face="panicked",
        pose={"rootRotation": [0.08, -1.25, 0]},
        keys={
            "head": [[0, [0, 0.05, 0]], [0.35, [-0.06, -0.15, 0]], [0.7, [0.05, 0.12, 0]], [1, [0, 0, 0]]],
            "rootRotation": [[0, [0.14, -1.25, 0]], [0.5, [0.06, -1.18, 0]], [1, [0.12, -1.28, 0]]],
        },
        hand_targets={"left": [1.35, 2.6, -0.55], "right": [1.35, 2.45, -1.05]},
    )
    add(7, env_classroom(assets, with_top_portrait=False, extra=[p_card7]), [o7, t7],
        [0.0, 4.3, 8.6], [0.0, 3.2, -1.4], "s07_teacher_lies_to_officer", fov=36, **L_CLASS)

    # --- #08 (16.9-18.6s): Officer's cane tapping Pushkin portrait on teacher's desk ---
    p_desk8 = img_card("desk-pushkin-8", assets["pushkin"], (3.4, 3.15, -1.4), (1.55, 1.95, 0.08), rotation=[-0.12, -0.35, 0])
    o8 = make_officer(
        pos=(-1.0, 0.0, 1.4), yaw=1.95, face="angry",
        pose={"rightArm": [-1.25, 0.25, 0.1]},
        keys={"rightArm": [[0, [-1.18, 0.22, 0.1]], [0.5, [-1.36, 0.28, 0.08]], [1, [-1.24, 0.25, 0.1]]]},
        extra_parts=cane_parts("rightArm"),
    )
    t8 = make_teacher(pos=(0.4, 0.0, -2.0), yaw=0.25, outfit="suit", face="shocked")
    add(8, env_classroom(assets, with_top_portrait=False, extra=[p_desk8]), [o8, t8],
        [1.2, 4.1, 5.2], [1.6, 3.3, -1.5], "s08_cane_points_at_pushkin", fov=32, **L_CLASS)

    # --- #09 (18.6-20.8s): Officer grabbing Pushkin portrait from teacher's desk ---
    p_grab9 = img_card("grab-pushkin-9", assets["pushkin"], (1.4, 2.9, -0.6), (1.55, 1.95, 0.08), rotation=[0, -0.35, 0])
    track(p_grab9, "position", [1.7, 2.8, -0.8], [0.2, 3.2, 0.1], 0.15, 0.85)
    o9 = make_officer(
        pos=(-1.2, 0.0, 0.2), yaw=1.35, face="angry",
        hand_targets={"right": {"keys": [[0, [0.5, 3.1, -0.5]], [0.5, [0.9, 3.2, -0.4]], [1, [0.1, 3.25, 0.15]]]}},
    )
    t9 = make_teacher(
        pos=(1.9, 0.0, -0.9), yaw=-1.15, outfit="suit", face="panicked",
        pose={"leftArm": [-0.7, 0, -0.1], "rightArm": [-0.7, 0, 0.1]},
    )
    add(9, env_classroom(assets, with_top_portrait=False, extra=[p_grab9]), [o9, t9],
        [0.4, 4.1, 6.2], [0.4, 3.3, -0.5], "s09_officer_seizes_pushkin_portrait", fov=30, **L_CLASS)

    # --- #10 (20.8-22.6s): Outdoors outside schoolhouse — guards escort fedora-wearing teacher ---
    p_carry10 = img_card("carry-pushkin-10", assets["pushkin"], (-1.5, 2.7, 2.2), (1.35, 1.75, 0.08), rotation=[0, 0.15, 0])
    track(p_carry10, "position", [-1.5, 2.7, 0.6], [-1.5, 2.7, 3.0], 0.0, 1.0)
    t10 = make_teacher(
        pos=(0.2, 0.0, 0.0), yaw=0.05, outfit="suit", hat=True, face="remorseful",
        keys={"position": [[0, [0.2, 0.0, -1.2]], [1, [0.2, 0.0, 1.4]]]},
        stride={"rate": 7.5, "amplitude": 0.52},
    )
    g10a = make_officer(
        "guard-10a", pos=(-1.8, 0.0, -0.4), yaw=0.05, is_guard=True, face="serious",
        keys={"position": [[0, [-1.8, 0.0, -1.6]], [1, [-1.8, 0.0, 1.0]]]},
        pose={"leftArm": [-0.95, 0, -0.1]},
        stride={"rate": 7.5, "amplitude": 0.52},
    )
    g10b = make_officer(
        "guard-10b", pos=(2.1, 0.0, -0.9), yaw=0.0, is_guard=True, face="serious",
        keys={"position": [[0, [2.1, 0.0, -2.1]], [1, [2.1, 0.0, 0.5]]]},
        stride={"rate": 7.5, "amplitude": 0.52},
    )
    add(10, env_school_yard(with_monument=False, with_schoolhouse=True, extra=[p_carry10]), [t10, g10a, g10b],
        [0.4, 4.2, 11.2], [0.0, 3.2, 0.0], "s10_guards_lead_teacher_outside", fov=34, **L_YARD)

    # --- #11 (22.6-28.0s): Green yard by monument — portrait placed, officer loads pistol ---
    p_mon11 = img_card("mon-pushkin-11", assets["pushkin"], (-1.6, 1.95, -1.35), (1.45, 1.85, 0.08), rotation=[-0.12, 0.1, 0])
    o11 = make_officer(
        pos=(1.5, 0.0, -0.4), yaw=-0.35, face="serious",
        pose={"leftArm": [-1.05, 0.35, -0.1], "rightArm": [-1.05, -0.35, 0.1]},
        keys={
            "rightArm": [[0, [-1.05, -0.35, 0.1]], [0.55, [-1.15, -0.25, 0.1]], [1, [-1.35, -0.1, 0.08]]],
            "head": [[0, [0.22, 0, 0]], [0.65, [0.12, -0.1, 0]], [1, [0.0, -0.18, 0]]],
        },
        extra_parts=pistol_parts("rightArm"),
    )
    add(11, env_school_yard(with_monument=True, with_schoolhouse=False, extra=[p_mon11]), [o11],
        [0.2, 4.1, 8.8], [0.2, 2.8, -1.2], "s11_officer_loads_pistol_by_monument", cam_end=[0.3, 4.0, 7.8], fov=32, **L_YARD)

    # --- #12 (28.0-29.6s): Close-up officer peering through handheld vintage cine camera ---
    o12 = make_officer(
        pos=(0.0, 0.0, 0.0), yaw=0.0, face="serious",
        pose={"head": [0.04, 0, 0], "rightArm": [-1.85, -0.22, 0.0], "leftArm": [-1.62, 0.35, 0.0]},
        extra_parts=camera_parts("rightArm"),
    )
    add(12, env_school_yard(with_monument=False, with_schoolhouse=False), [o12],
        [0.0, 4.45, 5.2], [0.0, 4.25, 0.2], "s12_officer_films_with_camera", fov=25, **L_YARD)

    # --- #13 (29.6-31.9s): B&W viewfinder shot of fedora-wearing teacher hesitating ---
    t13 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.05, outfit="suit", hat=True, face="remorseful",
        pose={"head": [0.08, -0.05, 0]},
        keys={"head": [[0, [0.08, -0.08, 0]], [0.6, [0.12, 0.10, 0]], [1, [0.06, 0.05, 0]]]},
    )
    add(13, env_school_yard(with_monument=False, with_schoolhouse=False), [t13],
        [0.0, 4.7, 4.8], [0.0, 4.45, 0.0], "s13_bw_viewfinder_teacher_hesitates", fov=22, **L_BW)

    # --- #14 (31.9-33.4s): Color medium shot — teacher hesitating, camera arm on right ---
    t14 = make_teacher(
        pos=(-0.3, 0.0, 0.0), yaw=0.05, outfit="suit", hat=True, face="panicked",
        pose={"rightArm": [-0.95, 0, 0.08], "head": [0.05, -0.1, 0]},
        extra_parts=pistol_parts("rightArm"),
    )
    cam_man14 = make_officer(
        "cam-14", pos=(2.4, 0.0, 2.2), yaw=-1.1, is_guard=True,
        pose={"rightArm": [-1.95, -0.3, 0]}, extra_parts=camera_parts("rightArm"),
    )
    add(14, env_school_yard(with_monument=False, with_schoolhouse=True), [t14, cam_man14],
        [0.1, 4.5, 6.8], [0.0, 4.0, 0.2], "s14_teacher_holds_pistol_being_filmed", fov=28, **L_YARD)

    # --- #15 (33.4-34.5s): Pushkin portrait resting against stone monument by picket fence ---
    p_mon15 = img_card("mon-pushkin-15", assets["pushkin"], (0.0, 1.95, -1.35), (1.65, 2.1, 0.08), rotation=[-0.10, 0, 0])
    add(15, env_school_yard(with_monument=True, with_schoolhouse=False, extra=[p_mon15]), [],
        [0.0, 2.9, 5.2], [0.0, 2.2, -1.6], "s15_pushkin_portrait_at_monument", cam_end=[0.0, 2.85, 4.7], fov=30, **L_YARD)

    # --- #16 (34.5-35.5s): Teacher turning head aside toward schoolhouse window ---
    t16 = make_teacher(
        pos=(-0.2, 0.0, 0.0), yaw=0.05, outfit="suit", hat=True, face="shocked",
        keys={"head": [[0, [0.02, 0.05, 0]], [0.65, [0.02, 0.45, 0]], [1, [0.04, 0.42, 0]]]},
        pose={"rightArm": [-0.85, 0, 0.08]},
        extra_parts=pistol_parts("rightArm"),
    )
    add(16, env_school_yard(with_monument=False, with_schoolhouse=True), [t16],
        [0.0, 4.55, 6.2], [-0.1, 4.1, 0.0], "s16_teacher_glances_toward_window", fov=26, **L_YARD)

    # --- #17 (35.5-37.3s): Students peering anxiously through schoolhouse window ---
    st17a = make_student("st17a", (-1.1, 1.3, -1.4), yaw=0.05, shirt="#334155", face="shocked")
    st17b = make_student("st17b", (1.1, 1.3, -1.4), yaw=-0.08, shirt="#4b3f54", hair="#6a523c", face="remorseful")
    st17c = make_student("st17c", (0.1, 1.2, -2.5), yaw=0.0, shirt="#3d4b3c", face="shocked")
    add(17, env_classroom_window(), [st17a, st17b, st17c],
        [0.0, 4.4, 6.2], [0.0, 4.2, -1.2], "s17_students_watching_from_window", fov=30, **L_YARD)

    # --- #18 (37.3-38.6s): Teacher pleading with officer to move the students away ---
    t18 = make_teacher(
        pos=(-0.2, 0.0, 0.0), yaw=0.0, outfit="suit", hat=True, face="panicked",
        pose={"leftArm": [-1.15, 0.25, -0.1], "rightArm": [-0.75, 0, 0.08]},
        keys={"leftArm": [[0, [-1.0, 0.2, -0.1]], [0.5, [-1.35, 0.35, -0.1]], [1, [-1.1, 0.25, -0.1]]]},
        extra_parts=pistol_parts("rightArm"),
    )
    add(18, env_school_yard(with_monument=False, with_schoolhouse=True), [t18],
        [0.0, 4.55, 6.0], [-0.1, 4.15, 0.0], "s18_teacher_begs_move_students", fov=26, **L_YARD)

    # --- #19 (38.6-40.1s): B&W viewfinder close-up of pleading teacher ---
    t19 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.0, outfit="suit", hat=True, face="panicked",
        keys={"head": [[0, [0.05, -0.12, 0]], [0.5, [-0.04, 0.14, 0]], [1, [0.02, -0.05, 0]]]},
    )
    add(19, env_school_yard(with_monument=False, with_schoolhouse=False), [t19],
        [0.0, 4.7, 4.4], [0.0, 4.45, 0.0], "s19_bw_viewfinder_pleading_teacher", fov=22, **L_BW)

    # --- #20 (40.1-41.7s): Tight close-up officer's furious face losing patience ---
    o20 = make_officer(
        pos=(0.0, 0.0, 0.0), yaw=0.0, face="angry",
        keys={"head": [[0, [0.0, 0.05, 0]], [0.6, [0.06, -0.08, 0]], [1, [0.08, -0.05, 0]]]},
    )
    add(20, env_school_yard(with_monument=False, with_schoolhouse=False), [o20],
        [0.0, 4.65, 3.8], [0.0, 4.48, 0.0], "s20_officer_loses_patience_closeup", fov=20, **L_YARD)

    # --- #21 (41.7-43.0s): Wide yard — officer pins teacher to the grass beside guard ---
    t21 = make_teacher(
        pos=(0.0, 0.45, 0.0), yaw=1.4, outfit="suit", hat=False, face="panicked",
        pose={"rootRotation": [1.35, 1.4, 0], "leftArm": [-1.2, 0, -0.2], "rightArm": [-1.2, 0, 0.2]},
    )
    o21 = make_officer(
        pos=(-1.6, 0.0, 0.1), yaw=1.5, face="angry",
        pose={"rootRotation": [0.45, 1.5, 0], "rightArm": [-1.2, 0, 0.1]},
        keys={"rightArm": [[0, [-1.6, 0, 0.1]], [0.5, [-0.8, 0, 0.1]], [1, [-1.5, 0, 0.1]]]},
    )
    g21 = make_officer("g21", pos=(2.1, 0.0, -0.3), yaw=-1.4, is_guard=True, face="serious")
    add(21, env_school_yard(with_monument=False, with_schoolhouse=False), [t21, o21, g21],
        [0.0, 5.2, 13.5], [0.0, 2.2, 0.0], "s21_officer_pins_teacher_on_grass", fov=34, **L_YARD)

    # --- #22 (43.0-44.2s): Medium shot — officer leaning over downed teacher by monument ---
    t22 = make_teacher(
        pos=(-0.3, 0.42, 0.4), yaw=1.55, outfit="suit", hat=False, face="panicked",
        pose={"rootRotation": [-1.45, 1.55, 0], "leftArm": [-1.4, 0, -0.2], "rightArm": [-1.4, 0, 0.2]},
    )
    o22 = make_officer(
        pos=(1.5, 0.0, 0.3), yaw=-1.55, face="angry",
        pose={"rootRotation": [0.68, -1.55, 0]},
        keys={"rightArm": [[0, [-1.65, 0, 0.1]], [0.45, [-0.85, 0, 0.1]], [1, [-1.55, 0, 0.1]]]},
    )
    add(22, env_school_yard(with_monument=True, with_schoolhouse=False), [t22, o22],
        [0.4, 4.2, 8.6], [0.3, 2.0, 0.0], "s22_officer_beats_downed_teacher", fov=32, **L_YARD)

    # --- #23 (44.2-46.0s): Pushkin portrait against monument as trembling gun fires! ---
    p_mon23a = img_card("mon-pushkin-23a", assets["pushkin"], (0.2, 1.95, -1.35), (1.65, 2.1, 0.08), rotation=[-0.10, 0, 0], visible=[0.0, 0.56])
    p_mon23b = img_card("mon-pushkin-23b", assets["pushkin_shot"], (0.2, 1.95, -1.35), (1.65, 2.1, 0.08), rotation=[-0.10, 0, 0], visible=[0.55, 1.01])
    muzzle23 = box("glow-muzzle-23", (-0.85, 2.15, 0.8), (0.38, 0.38, 0.38), "#ffca45", visible=[0.52, 0.62])
    smoke23 = box("smoke-23", (0.2, 2.1, -0.9), (1.5, 1.5, 0.4), "#d8dad4", alpha=0.45, visible=[0.56, 1.01])
    track(smoke23, "scale", [0.4, 0.4, 0.4], [1.6, 1.6, 1.1], 0.56, 1.0)
    t23 = make_teacher(
        pos=(-1.8, -0.9, 3.0), yaw=2.85, outfit="suit", hat=False,
        pose={"rightArm": [-1.52, 0.25, 0.0]},
        keys={"rightArm": [[0, [-1.52, 0.25, 0]], [0.54, [-1.52, 0.25, 0]], [0.64, [-1.85, 0.25, 0]], [1, [-1.58, 0.25, 0]]]},
        extra_parts=pistol_parts("rightArm"),
        visible_bones=["rightArm"],
    )
    add(23, env_school_yard(with_monument=True, with_schoolhouse=False, extra=[p_mon23a, p_mon23b, muzzle23, smoke23]),
        [t23], [0.2, 2.9, 5.4], [0.0, 2.1, -1.4], "s23_pistol_fires_at_pushkin_portrait", shake=0.06, fov=30, **L_YARD)

    # --- #24 (46.0-47.7s): B&W viewfinder shot of shot Pushkin portrait through smoke ---
    p_mon24 = img_card("mon-pushkin-24", assets["pushkin_shot"], (0.0, 1.95, -1.35), (1.65, 2.1, 0.08), rotation=[-0.10, 0, 0])
    smoke24 = box("smoke-24", (0.0, 2.2, -0.6), (2.8, 2.4, 0.6), "#d6d6d6", alpha=0.35)
    track(smoke24, "position", [-0.4, 2.0, -0.6], [0.8, 3.2, -0.6], 0.0, 1.0)
    add(24, env_school_yard(with_monument=True, with_schoolhouse=False, extra=[p_mon24, smoke24]), [],
        [0.0, 2.5, 4.0], [0.0, 2.0, -1.4], "s24_bw_viewfinder_shot_portrait_smoke", fov=28, **L_BW)

    # --- #25 (47.7-49.6s): Disappointed student turning away behind dark foliage & window ---
    st25 = make_student(
        "st25", (0.0, 1.3, -1.2), yaw=0.25, shirt="#3c4654", face="remorseful",
        keys={"head": [[0, [0.05, 0.1, 0]], [0.65, [0.22, -0.75, 0]], [1, [0.25, -0.85, 0]]]},
    )
    add(25, env_classroom_window(), [st25], [0.4, 4.3, 4.6], [0.0, 4.0, -1.2],
        "s25_disappointed_student_turns_away", fov=26, **L_DIM)

    # --- #26 (49.6-51.4s): Satisfied officer holsters pistol & walks away with guard ---
    o26 = make_officer(
        pos=(0.6, 0.0, 0.0), yaw=-0.1, face="happy",
        keys={"position": [[0, [0.6, 0.0, -1.2]], [1, [0.4, 0.0, 1.6]]]},
        stride={"rate": 7.5, "amplitude": 0.55},
        extra_parts=pistol_parts("rightArm"),
    )
    g26 = make_officer(
        "g26", pos=(-1.6, 0.0, -0.6), yaw=0.05, is_guard=True, face="serious",
        keys={"position": [[0, [-1.6, 0.0, -1.8]], [1, [-1.6, 0.0, 0.8]]]},
        stride={"rate": 7.5, "amplitude": 0.55},
    )
    add(26, env_school_yard(with_monument=False, with_schoolhouse=False), [o26, g26],
        [0.0, 4.1, 7.6], [0.0, 3.4, 0.2], "s26_officer_leaves_satisfied", fov=30, **L_YARD)

    # --- #27 (51.4-53.9s): Disheveled teacher scrambling to his feet in grass & picking up fedora ---
    dropped_hat = group("dropped-hat-27", [
        box("dh-brim", (0, 0.08, 0), (1.4, 0.10, 1.35), "#2b2724"),
        box("dh-crown", (0, 0.36, 0), (0.95, 0.48, 0.98), "#332e2a"),
    ], (1.2, 0.02, 0.8))
    track(dropped_hat, "position", [1.2, 0.02, 0.8], [0.7, 1.6, 0.6], 0.5, 0.95)
    t27 = make_teacher(
        pos=(0.0, -0.5, 0.0), yaw=0.15, outfit="suit", hat=False, face="remorseful",
        pose={"rootRotation": [0.55, 0.15, 0], "head": [0.35, 0, 0]},
        keys={
            "position": [[0, [0.0, -0.95, 0.0]], [0.6, [0.0, -0.35, 0.1]], [1, [0.0, 0.0, 0.2]]],
            "rootRotation": [[0, [0.75, 0.15, 0]], [1, [0.18, 0.1, 0]]],
            "rightArm": [[0, [-1.1, 0, 0.1]], [0.6, [-1.45, -0.2, 0.1]], [1, [-0.8, 0, 0.1]]],
        },
    )
    add(27, env_school_yard(with_monument=True, with_schoolhouse=False, extra=[dropped_hat]), [t27],
        [0.4, 4.2, 7.2], [0.2, 2.4, 0.2], "s27_teacher_scrambles_to_feet", fov=30, **L_YARD)

    # --- #28 (53.9-55.8s): Sunny home yard — teacher in white shirt & suspenders washing at well ---
    t28 = make_teacher(
        pos=(3.6, 0.0, 0.6), yaw=0.75, outfit="shirt", hat=False, face="remorseful",
        pose={"head": [0.16, 0.15, 0], "leftArm": [-1.05, 0.2, -0.1], "rightArm": [-1.15, -0.2, 0.1]},
        keys={"rightArm": [[0, [-0.95, -0.1, 0.1]], [0.5, [-1.35, -0.1, 0.1]], [1, [-0.95, -0.1, 0.1]]]},
    )
    add(28, env_home_yard(), [t28], [0.8, 4.1, 7.8], [3.9, 3.3, 0.5],
        "s28_teacher_washes_at_home_well", fov=30, **L_YARD)

    # --- #29 (55.8-57.2s): Black dog barking frantically at wooden storage-room shed door ---
    door29 = box("hy-door-29", (0, 3.1, -3.72), (2.6, 6.1, 0.18), "#5f4936")
    dog29 = blocky_dog("yard-dog", pos=(0.4, 0.0, -1.6), rot=(0, -2.85, 0))
    add(29, env_home_yard(extra=[door29, dog29]), [], [-1.5, 3.4, 6.2], [0.2, 2.2, -2.5],
        "s29_dog_barking_at_storage_shed", fov=34, **L_YARD)

    # --- #30 (57.2-59.0s): Teacher looking over toward the barking dog in surprise ---
    t30 = make_teacher(
        pos=(3.6, 0.0, 0.6), yaw=-0.2, outfit="shirt", hat=False, face="shocked",
        keys={"head": [[0, [0.08, 0.35, 0]], [0.5, [0.02, -0.45, 0]], [1, [0.0, -0.48, 0]]]},
    )
    add(30, env_home_yard(), [t30], [3.6, 4.5, 5.2], [3.6, 4.1, 0.6],
        "s30_teacher_notices_barking_dog", fov=26, **L_YARD)

    # --- #31 (59.0-60.3s): Back view of teacher opening dark shed door & stepping inside ---
    door31 = group("shed-door-pivot", [box("sd-plank", (1.3, 3.05, 0.0), (2.6, 6.1, 0.18), "#5f4936")], (-1.3, 0.0, -3.72))
    track(door31, "rotation", [0, 0, 0], [0, -1.15, 0], 0.1, 0.85)
    t31 = make_teacher(
        pos=(0.0, 0.0, -2.0), yaw=math.pi, outfit="shirt", hat=False, face="serious",
        keys={"position": [[0, [0.0, 0.0, -1.6]], [1, [0.0, 0.0, -3.6]]]},
        stride={"rate": 6.5, "amplitude": 0.45},
    )
    add(31, env_home_yard(extra=[door31]), [t31], [0.2, 4.2, 4.4], [0.0, 3.2, -3.2],
        "s31_teacher_opens_shed_door", fov=32, **L_YARD)

    # --- #32 (60.3-61.2s): Teacher stepping into dim shed, freezing in shock ---
    t32 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.05, outfit="shirt", hat=False, face="shocked",
        pose={"leftArm": [-0.35, 0, -0.15], "rightArm": [-0.35, 0, 0.15]},
    )
    add(32, env_dim_barn(), [t32], [0.0, 4.5, 4.6], [0.0, 4.15, 0.0],
        "s32_teacher_freezes_in_dim_shed", fov=24, **L_DIM)

    # --- #33 (61.2-63.0s): Dark shed POV — pistol barrel pointed straight at camera from shadow ---
    s33 = make_soldier(
        pos=(-0.45, 0.0, -1.6), yaw=0.05, shirtless=False, face="angry",
        pose={"rightArm": [-1.57, -0.05, 0.0], "head": [0.04, 0, 0]},
        extra_parts=pistol_parts("rightArm"),
    )
    add(33, env_dim_barn(), [s33], [0.55, 3.62, 3.6], [0.25, 3.55, -1.5],
        "s33_pistol_barrel_aimed_from_shadow", cam_end=[0.50, 3.62, 3.1], fov=28, **L_DIM)

    # --- #34 (63.0-65.7s): Dim stone shed — wounded Soviet soldier revealed aiming pistol ---
    s34 = make_soldier(
        pos=(0.2, 0.0, -1.5), yaw=-0.12, shirtless=False, face="angry",
        pose={"rightArm": [-1.55, -0.12, 0.0], "leftArm": [-0.45, 0.25, -0.1]},
        keys={"head": [[0, [0.04, 0.05, 0]], [0.5, [0.0, -0.1, 0]], [1, [0.04, -0.04, 0]]]},
        extra_parts=pistol_parts("rightArm"),
    )
    add(34, env_dim_barn(), [s34], [-0.2, 4.3, 4.2], [0.2, 3.9, -1.4],
        "s34_wounded_soviet_soldier_revealed", fov=26, **L_DIM)

    # --- #35 (65.7-69.0s): Teacher carrying metal bucket of water into stone barn ---
    t35 = make_teacher(
        pos=(-1.2, 0.0, -2.5), yaw=0.25, outfit="shirt", hat=False, face="remorseful",
        keys={"position": [[0, [-1.8, 0.0, -3.5]], [1, [0.2, 0.0, -0.4]]]},
        stride={"rate": 6.5, "amplitude": 0.45},
        extra_parts=bucket_parts("rightArm"),
    )
    add(35, env_dim_barn(), [t35], [0.8, 4.2, 5.6], [-0.3, 3.0, -1.5],
        "s35_teacher_brings_water_bucket", fov=34, **L_DIM)

    # --- #36 (69.0-74.5s): Dim barn — shirtless wounded soldier seated leaning on stone wall ---
    s36 = make_soldier(
        pos=(0.6, -0.5, -2.4), yaw=-0.35, shirtless=True, face="remorseful",
        pose={"leftLeg": [-1.2, 0, -0.15], "rightLeg": [-1.2, 0, 0.15], "head": [-0.08, -0.25, 0]},
        keys={"head": [[0, [-0.08, -0.25, 0]], [0.5, [-0.14, 0.12, 0]], [1, [-0.05, -0.18, 0]]]},
    )
    t36 = make_teacher(
        pos=(-1.4, -0.35, -1.4), yaw=1.15, outfit="shirt", hat=False, face="serious",
        pose={"rootRotation": [0.25, 1.15, 0]},
        hand_targets={"right": {"keys": [[0, [0.2, 2.6, -2.1]], [0.5, [0.45, 2.75, -2.0]], [1, [0.15, 2.55, -2.1]]]}},
    )
    bucket36 = cyl("barn-bucket-36", (-1.5, 0.48, -0.3), 0.92, 0.96, "#889199")
    add(36, env_dim_barn(extra=[bucket36]), [s36, t36], [0.2, 3.6, 4.4], [0.0, 2.6, -2.0],
        "s36_teacher_cleans_soldier_wounds", fov=30, **L_DIM)

    # --- #37 (74.5-78.8s): Night bedroom — teacher sitting on edge of bed facing away in fear ---
    t37 = make_teacher(
        pos=(0.2, 0.05, -0.4), yaw=math.pi, outfit="shirt", hat=False, face="remorseful",
        pose={**sit_pose(), "rootRotation": [0.14, math.pi, 0], "head": [0.24, 0, 0]},
        keys={"head": [[0, [0.22, -0.05, 0]], [0.6, [0.26, 0.08, 0]], [1, [0.22, 0.0, 0]]]},
    )
    add(37, env_night_bedroom(), [t37], [0.2, 4.0, 5.2], [0.2, 3.3, -0.6],
        "s37_teacher_sits_in_fear_bedroom", fov=30, **L_NIGHT)

    # --- #38 (78.8-80.6s): Blue-lit night bedroom — blonde wife looks worriedly at teacher ---
    w38 = make_wife(
        pos=(0.0, 0.0, 0.0), yaw=0.25, face="remorseful",
        pose={"head": [-0.04, 0.22, 0]},
        keys={"head": [[0, [-0.04, 0.15, 0]], [0.7, [-0.02, 0.30, 0]], [1, [-0.02, 0.28, 0]]]},
    )
    add(38, env_night_bedroom(), [w38], [0.3, 4.35, 4.4], [0.0, 4.15, 0.0],
        "s38_wife_senses_something_wrong", fov=24, **L_NIGHT)

    # --- #39 (80.6-87.4s): Dim barn next day — fedora-wearing teacher urges soldier to leave ---
    t39 = make_teacher(
        pos=(0.3, 0.0, -0.5), yaw=-0.15, outfit="suit", hat=True, face="panicked",
        pose={"leftArm": [-0.75, 0.2, -0.1], "rightArm": [-0.85, -0.15, 0.1]},
        keys={
            "head": [[0, [0.04, -0.12, 0]], [0.4, [-0.04, 0.18, 0]], [0.75, [0.05, -0.18, 0]], [1, [0.02, 0.05, 0]]],
            "leftArm": [[0, [-0.65, 0.2, -0.1]], [0.5, [-1.15, 0.35, -0.1]], [1, [-0.72, 0.18, -0.1]]],
        },
    )
    s39 = make_soldier(pos=(-2.1, -0.4, -2.2), yaw=0.95, shirtless=False, face="serious", pose=sit_pose())
    add(39, env_dim_barn(), [t39, s39], [0.4, 4.4, 4.8], [0.1, 3.9, -0.8],
        "s39_teacher_begs_soldier_to_leave", fov=26, **L_DIM)

    # --- #40 (87.4-90.4s): Outdoors by barn — terrified teacher props shed door shut with stick ---
    door40 = box("hy-door-40", (0, 3.1, -3.72), (2.6, 6.1, 0.18), "#5f4936")
    stick40 = cyl("prop-stick-40", (-0.8, 2.2, -2.5), 0.16, 4.0, "#6a4d32", rotation=[0.62, 0.0, -0.42])
    track(stick40, "position", [-1.5, 2.5, -1.8], [-0.5, 2.1, -2.85], 0.15, 0.85)
    t40 = make_teacher(
        pos=(-2.2, 0.0, -1.6), yaw=1.18, outfit="suit", hat=True, face="panicked",
        pose={"leftArm": [-1.25, 0.1, -0.08], "rightArm": [-1.25, -0.1, 0.08]},
        keys={"position": [[0, [-2.4, 0.0, -1.5]], [0.85, [-1.8, 0.0, -1.9]], [1, [-1.8, 0.0, -1.9]]]},
    )
    add(40, env_home_yard(extra=[door40, stick40]), [t40], [1.4, 4.1, 5.8], [-0.8, 3.1, -2.6],
        "s40_teacher_props_door_with_stick", fov=34, **L_YARD)

    # --- #41 (90.4-92.6s): Teacher hurrying past whitewashed courtyard wall to report soldier ---
    t41 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=-0.35, outfit="suit", hat=True, face="panicked",
        keys={"position": [[0, [1.8, 0.0, -1.0]], [1, [-1.4, 0.0, 0.8]]]},
        stride={"rate": 9.5, "amplitude": 0.65},
    )
    add(41, env_school_yard(with_monument=False, with_schoolhouse=True), [t41],
        [0.0, 4.3, 7.6], [0.0, 3.6, 0.0], "s41_teacher_hurries_to_report", fov=28, **L_YARD)

    # --- #42 (92.6-93.6s): Close-up shocked teacher freezing mid-step ---
    t42 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.0, outfit="suit", hat=True, face="shocked",
        pose={"head": [-0.04, 0.08, 0]},
    )
    add(42, env_school_yard(with_monument=False, with_schoolhouse=True), [t42],
        [0.0, 4.65, 4.0], [0.0, 4.45, 0.0], "s42_teacher_freezes_in_shock", fov=20, **L_YARD)

    # --- #43 (93.6-96.3s): Wife in black dress with white collar emerging upset from officer's office ---
    w43 = make_wife(
        pos=(0.0, 0.0, -1.8), yaw=0.0, face="remorseful",
        pose={"leftArm": [-1.05, 0.45, -0.15], "rightArm": [-1.05, -0.45, 0.15], "head": [0.18, -0.12, 0]},
        keys={"position": [[0, [0.0, 0.0, -3.0]], [1, [0.0, 0.0, -0.2]]]},
        stride={"rate": 6.5, "amplitude": 0.4},
    )
    office_nodes = [
        box("of-ground", (0, -0.25, 0), (40, 0.5, 40), "#6d7066"),
        box("of-wall", (0, 4.8, -4.5), (22, 9.6, 0.8), "#d2cfc5"),
        box("of-door-void", (0, 3.2, -4.0), (2.8, 6.4, 0.4), "#1f1a16"),
        box("of-door-leaf", (2.1, 3.2, -3.5), (2.2, 6.2, 0.18), "#5a4230", rotation=[0, 0.65, 0]),
    ]
    add(43, office_nodes, [w43], [0.2, 4.4, 5.8], [0.0, 3.9, -1.0],
        "s43_wife_emerges_from_officers_office", fov=28, **L_YARD)

    # --- #44 (96.3-98.4s): Teacher rushing beside his silent wife across village yard ---
    w44 = make_wife(
        pos=(0.9, 0.0, 0.0), yaw=-0.1, face="remorseful",
        pose={"leftArm": [-1.0, 0.42, -0.1], "rightArm": [-1.0, -0.42, 0.1]},
        keys={"position": [[0, [0.9, 0.0, -1.5]], [1, [0.9, 0.0, 1.5]]]},
        stride={"rate": 8.0, "amplitude": 0.5},
    )
    t44 = make_teacher(
        pos=(-1.1, 0.0, -0.4), yaw=0.35, outfit="suit", hat=True, face="panicked",
        keys={"position": [[0, [-1.4, 0.0, -2.0]], [1, [-0.8, 0.0, 1.2]]]},
        stride={"rate": 8.5, "amplitude": 0.58},
    )
    g44 = make_officer("g44", pos=(4.2, 0.0, -4.5), yaw=-0.4, is_guard=True, face="serious")
    add(44, env_school_yard(with_monument=False, with_schoolhouse=True), [w44, t44, g44],
        [0.0, 4.4, 8.2], [0.0, 3.6, 0.0], "s44_teacher_rushes_beside_silent_wife", fov=30, **L_YARD)

    # --- #45 (98.4-104.2s): Night cellar lit by oil lantern — teacher finds armed soldier ---
    lan45 = oil_lantern("lan-45", (0.8, 2.7, 0.5))
    track(lan45, "position", [2.6, 2.7, 1.5], [0.6, 2.7, 0.3], 0.0, 0.8)
    s45 = make_soldier(
        pos=(-2.1, -0.35, -1.4), yaw=0.85, shirtless=False, face="angry",
        pose={**sit_pose(), "rightArm": [-1.35, 0.15, 0.1], "leftArm": [-1.25, 0.35, -0.1]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    t45 = make_teacher(
        pos=(2.2, 0.0, 0.4), yaw=-1.15, outfit="suit", hat=True, face="angry",
        keys={"position": [[0, [3.4, 0.0, 1.2]], [0.8, [1.6, 0.0, 0.2]], [1, [1.6, 0.0, 0.2]]]},
        stride={"rate": 6.0, "amplitude": 0.35},
    )
    add(45, env_lantern_cellar(extra=[lan45]), [s45, t45], [0.8, 6.2, 7.6], [-0.2, 2.6, -0.5],
        "s45_night_cellar_teacher_finds_soldier", fov=34, **L_LANTERN)

    # --- #46 (104.2-106.6s): Close-up glowing oil lantern lighting furious teacher making deal ---
    lan46 = oil_lantern("lan-46", (-1.1, 3.4, 1.2))
    t46 = make_teacher(
        pos=(0.3, 0.0, 0.0), yaw=-0.15, outfit="suit", hat=True, face="angry",
        keys={"head": [[0, [0.02, -0.08, 0]], [0.5, [-0.04, 0.12, 0]], [1, [0.02, -0.05, 0]]]},
    )
    add(46, env_lantern_cellar(extra=[lan46]), [t46], [0.0, 4.45, 4.6], [0.0, 4.1, 0.2],
        "s46_lantern_lit_teacher_makes_deal", fov=24, **L_LANTERN)

    # --- #47 (106.6-109.5s): Wide twilight meadow — silhouetted teacher supporting wounded soldier ---
    t47 = make_teacher(
        pos=(-0.65, 0.0, 0.0), yaw=math.pi, outfit="overcoat", hat=True, face="serious",
        pose={"leftArm": [-0.35, 0, 0.18], "rightArm": [0.08, 0, 0.05]},
        keys={"position": [[0, [-0.65, 0.0, 2.0]], [1, [-0.65, 0.0, -2.4]]]},
        stride={"rate": 5.5, "amplitude": 0.42},
    )
    s47 = make_soldier(
        pos=(0.65, 0.0, 0.0), yaw=math.pi, shirtless=False, face="remorseful",
        pose={"rightArm": [-0.35, 0, -0.18], "leftArm": [0.08, 0, -0.05], "rootRotation": [0.16, math.pi, -0.08]},
        keys={"position": [[0, [0.65, 0.0, 2.0]], [1, [0.65, 0.0, -2.4]]]},
        stride={"rate": 5.5, "amplitude": 0.32},
    )
    add(47, env_meadow(sunset=False), [t47, s47], [0.0, 3.8, 16.5], [0.0, 2.8, 0.0],
        "s47_twilight_meadow_supporting_soldier", fov=34, **L_DUSK)

    # --- #48 (109.5-111.1s): Inside wrecked warplane — soldier & overcoat teacher unwrap sniper rifle ---
    s48 = make_soldier(
        pos=(-1.6, 0.0, 0.4), yaw=1.35, shirtless=False, face="serious",
        pose={"rightArm": [-1.2, 0.1, 0.1], "leftArm": [-1.1, 0.2, -0.1]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    t48 = make_teacher(
        pos=(1.5, 0.0, -0.4), yaw=-1.15, outfit="overcoat", hat=True, face="serious",
        hand_targets={"left": [0.1, 3.1, 0.1], "right": [0.2, 2.9, -0.2]},
    )
    add(48, env_warplane_cabin(), [s48, t48], [0.0, 4.4, 7.6], [0.0, 3.3, 0.0],
        "s48_warplane_unwrap_sniper_rifle", fov=34, **L_PLANE)

    # --- #49 (111.1-113.5s): Teacher at plane doorway adjusting coat about to leave, freezing ---
    t49 = make_teacher(
        pos=(0.6, 0.0, -0.6), yaw=-0.1, outfit="overcoat", hat=True, face="shocked",
        pose={"leftArm": [-0.95, 0.35, -0.1], "rightArm": [-0.95, -0.35, 0.1]},
        keys={"head": [[0, [0.15, 0.0, 0]], [0.55, [0.0, 0.55, 0]], [1, [0.0, 0.55, 0]]]},
    )
    add(49, env_warplane_cabin(), [t49], [0.2, 4.3, 6.2], [0.6, 3.7, -0.6],
        "s49_teacher_at_plane_doorway_freezes", fov=30, **L_PLANE)

    # --- #50 (113.5-115.2s): View out plane porthole of German patrol approaching outside ---
    g50a = make_officer("pat50a", pos=(-2.0, 0.0, -8.0), yaw=0.35, is_guard=True,
                        keys={"position": [[0, [-4.0, 0.0, -9.5]], [1, [-0.8, 0.0, -6.8]]]},
                        stride={"rate": 7.5, "amplitude": 0.55})
    g50b = make_officer("pat50b", pos=(1.2, 0.0, -9.2), yaw=0.35, is_guard=True,
                        keys={"position": [[0, [-0.8, 0.0, -10.7]], [1, [2.4, 0.0, -8.0]]]},
                        stride={"rate": 7.5, "amplitude": 0.55})
    frame50 = [
        box("porthole-l", (-4.8, 4.0, 2.2), (5.5, 9.0, 0.4), "#232722"),
        box("porthole-r", (4.8, 4.0, 2.2), (5.5, 9.0, 0.4), "#232722"),
        box("porthole-t", (0.0, 7.6, 2.2), (10.0, 2.6, 0.4), "#232722"),
    ]
    add(50, env_airfield(with_plane=False, with_car=False, extra=frame50), [g50a, g50b],
        [0.0, 4.4, 6.8], [0.0, 2.6, -8.5], "s50_patrol_approaching_outside_plane", fov=34, **L_AIR)

    # --- #51 (115.2-116.6s): Tight close-up tense teacher forced to stay inside plane ---
    t51 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.1, outfit="overcoat", hat=True, face="panicked",
        keys={"head": [[0, [0.04, 0.12, 0]], [1, [0.06, -0.08, 0]]]},
    )
    add(51, env_warplane_cabin(), [t51], [0.0, 4.65, 4.2], [0.0, 4.4, 0.0],
        "s51_teacher_forced_to_stay_closeup", fov=22, **L_PLANE)

    # --- #52 (116.6-118.6s): Airfield view from plane interior — twin-engine plane & dark car ---
    frame52 = [box("p52-edge-r", (5.8, 4.5, 4.5), (4.2, 9.5, 0.4), "#1f231e", rotation=[0, 0, 0.25])]
    add(52, env_airfield(with_plane=True, with_car=True, extra=frame52), [],
        [0.0, 3.8, 12.5], [2.5, 3.0, -14.0], "s52_transport_plane_arrives_airfield", cam_end=[0.5, 3.8, 11.5], fov=34, **L_AIR)

    # --- #53 (118.6-120.6s): Airfield apron — officer & guards by black staff car ---
    car53 = staff_car("af-car-53", (3.0, 0.0, -0.2), (0, 1.38, 0))
    o53 = make_officer(pos=(0.8, 0.0, 1.2), yaw=-0.55, face="serious",
                       keys={"position": [[0, [1.5, 0.0, 1.0]], [1, [0.1, 0.0, 1.3]]]},
                       stride={"rate": 6.5, "amplitude": 0.45})
    g53a = make_officer("g53a", pos=(-2.8, 0.0, -0.6), yaw=0.25, is_guard=True)
    g53b = make_officer("g53b", pos=(-5.0, 0.0, -1.0), yaw=0.35, is_guard=True)
    add(53, env_airfield(with_plane=False, with_car=False, extra=[car53]), [o53, g53a, g53b],
        [0.0, 4.1, 13.8], [0.2, 2.9, -0.2], "s53_officer_arrives_by_staff_car", fov=34, **L_AIR)

    # --- #54 (120.6-121.8s): Teacher in fedora & tan coat hesitating inside plane shadow ---
    t54 = make_teacher(pos=(0.0, 0.0, 0.0), yaw=-0.1, outfit="overcoat", hat=True, face="remorseful",
                       pose={"head": [0.12, -0.1, 0]})
    add(54, env_warplane_cabin(), [t54], [0.0, 4.75, 4.8], [0.0, 4.3, 0.0],
        "s54_teacher_hesitates_in_plane", fov=24, **L_PLANE)

    # --- #55 (121.8-123.6s): Extreme close-up soldier's intense eye peering through sniper scope ---
    s55 = make_soldier(
        pos=(0.0, 0.0, 0.0), yaw=0.0, shirtless=False, face="angry",
        pose={"head": [0.12, -0.05, 0], "rightArm": [-1.52, -0.25, 0.0], "leftArm": [-1.45, 0.35, 0.0]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    add(55, env_warplane_cabin(), [s55], [0.2, 4.45, 3.8], [0.0, 4.2, 0.2],
        "s55_soldier_aims_through_scope", fov=20, **L_PLANE)

    # --- #56 (123.6-124.7s): SNIPER SCOPE CROSSHAIR POV framing officer's back on airfield! ---
    o56 = make_officer(pos=(0.2, 0.0, 0.0), yaw=2.85, face="serious")
    g56 = make_officer("g56", pos=(-1.2, 0.0, -0.6), yaw=0.3, is_guard=True)
    add(56, env_airfield(with_plane=False, with_car=False), [o56, g56],
        [0.0, 4.35, 9.6], [0.0, 4.05, 0.0], "s56_sniper_scope_pov_airfield",
        cam_end=[0.18, 4.30, 9.2], fov=24, **L_AIR)

    # --- #57 (124.7-126.1s): Close-up sweating, conflicted teacher staring at soldier ---
    t57 = make_teacher(pos=(0.0, 0.0, 0.0), yaw=0.15, outfit="overcoat", hat=True, face="panicked",
                       keys={"head": [[0, [0.02, 0.12, 0]], [1, [0.06, 0.25, 0]]]})
    add(57, env_warplane_cabin(), [t57], [0.0, 4.6, 4.3], [0.0, 4.35, 0.0],
        "s57_conflicted_teacher_stares", fov=22, **L_PLANE)

    # --- #58 (126.1-127.3s): Close-up soldier's intense eyes at scope about to squeeze trigger ---
    s58 = make_soldier(
        pos=(0.0, 0.0, 0.0), yaw=0.0, shirtless=False, face="angry",
        pose={"head": [0.10, -0.04, 0], "rightArm": [-1.54, -0.25, 0]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    add(58, env_warplane_cabin(), [s58], [0.1, 4.5, 3.5], [0.0, 4.3, 0.2],
        "s58_soldier_ready_to_pull_trigger", fov=19, **L_PLANE)

    # --- #59 (127.3-128.4s): Teacher lunging forward to stop the shot ---
    t59 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.1, outfit="overcoat", hat=True, face="panicked",
        keys={
            "position": [[0, [0.0, 0.0, -0.8]], [1, [0.0, 0.0, 1.5]]],
            "rootRotation": [[0, [0.05, 0.1, 0]], [1, [0.42, 0.1, 0]]],
            "leftArm": [[0, [-0.4, 0, -0.1]], [1, [-1.65, 0.1, -0.1]]],
            "rightArm": [[0, [-0.4, 0, 0.1]], [1, [-1.65, -0.1, 0.1]]],
        },
    )
    add(59, env_warplane_cabin(), [t59], [0.2, 4.5, 4.8], [0.0, 4.1, 0.4],
        "s59_teacher_lunges_forward", fov=26, **L_PLANE)

    # --- #60 (128.4-131.0s): High-angle straw-strewn cabin — teacher tackles soldier to floor! ---
    s60 = make_soldier(
        pos=(-0.2, 0.45, 0.0), yaw=1.4, shirtless=False, face="shocked",
        pose={"rootRotation": [-1.45, 1.4, 0], "leftArm": [-1.3, 0, -0.2], "rightArm": [-1.5, 0, 0.1]},
        keys={"position": [[0, [0.6, 0.45, 0.2]], [0.5, [-0.3, 0.45, 0.0]], [1, [-0.6, 0.45, -0.2]]]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    t60 = make_teacher(
        pos=(0.1, 1.15, 0.3), yaw=-1.4, outfit="overcoat", hat=False, face="panicked",
        pose={"rootRotation": [1.35, -1.4, 0], "leftArm": [-1.4, 0, -0.1], "rightArm": [-1.4, 0, 0.1]},
        keys={"position": [[0, [1.2, 1.4, 0.5]], [0.5, [0.1, 1.15, 0.2]], [1, [-0.2, 1.1, 0.0]]]},
    )
    L_PLANE_HI = {**L_PLANE, "sun_energy": 2.8, "fill_energy": 1.45}
    add(60, env_warplane_cabin(), [s60, t60], [0.0, 6.8, 6.2], [0.0, 1.0, 0.0],
        "s60_teacher_tackles_soldier_in_straw", shake=0.05, fov=40, **L_PLANE_HI)

    # --- #61 (131.0-132.7s): Dusty airfield — black staff car speeding away into distance ---
    car61 = staff_car("escape-car-61", (0.0, 0.0, -4.0), (0, -2.55, 0))
    track(car61, "position", [-3.5, 0.0, 1.0], [4.5, 0.0, -18.0], 0.0, 1.0, ease="linear")
    dust61 = box("dust-61", (-2.0, 1.1, -1.5), (4.5, 2.2, 4.0), "#b8b6a8", alpha=0.38)
    track(dust61, "position", [-4.5, 1.0, 1.5], [1.5, 1.6, -13.0], 0.0, 1.0)
    add(61, env_airfield(with_plane=False, with_car=False, extra=[car61, dust61]), [],
        [0.0, 3.6, 12.5], [0.5, 2.0, -8.0], "s61_staff_car_speeds_away", fov=34, **L_AIR)

    # --- #62 (132.7-135.2s): High-angle cabin — soldier pins teacher down in straw ---
    t62 = make_teacher(
        pos=(-1.2, 0.45, 0.4), yaw=0.3, outfit="overcoat", hat=False, face="panicked",
        pose={"rootRotation": [-1.48, 0.3, 0], "leftArm": [-1.3, 0, -0.3], "rightArm": [-1.3, 0, 0.3]},
    )
    s62 = make_soldier(
        pos=(1.0, 0.4, -0.2), yaw=-1.35, shirtless=False, face="angry",
        pose={"rootRotation": [0.65, -1.35, 0]},
        keys={"position": [[0, [1.8, 0.3, -0.8]], [0.6, [0.4, 0.55, 0.1]], [1, [0.1, 0.55, 0.2]]]},
        extra_parts=dagger_parts("rightArm"),
    )
    add(62, env_warplane_cabin(), [t62, s62], [0.0, 7.1, 4.8], [0.0, 0.9, 0.0],
        "s62_soldier_breaks_free_draws_dagger", fov=38, **L_PLANE)

    # --- #63 (135.2-137.4s): Close-up furious soldier pressing dagger toward teacher ---
    s63 = make_soldier(
        pos=(-0.3, 0.0, 0.0), yaw=0.35, shirtless=False, face="angry",
        pose={"head": [0.15, 0.1, 0], "rightArm": [-1.45, 0.25, 0.0]},
        keys={"rightArm": [[0, [-1.25, 0.15, 0]], [0.6, [-1.55, 0.32, 0]], [1, [-1.52, 0.30, 0]]]},
        extra_parts=dagger_parts("rightArm"),
    )
    add(63, env_warplane_cabin(), [s63], [0.6, 4.3, 4.5], [-0.1, 3.9, 0.2],
        "s63_soldier_draws_dagger_angrily", fov=24, **L_PLANE)

    # --- #64 (137.4-141.6s): Soldier holding dagger tip near pleading teacher's eye ---
    t64 = make_teacher(
        pos=(1.1, -0.3, 0.0), yaw=-0.65, outfit="overcoat", hat=False, face="panicked",
        pose={"head": [-0.18, -0.25, 0.12]},
        keys={"head": [[0, [-0.18, -0.25, 0.12]], [0.5, [-0.12, -0.18, 0.08]], [1, [-0.18, -0.25, 0.12]]]},
    )
    s64 = make_soldier(
        pos=(-1.8, 0.1, 0.2), yaw=1.35, shirtless=False, face="angry",
        pose={"rightArm": [-1.52, 0.05, 0.0]},
        extra_parts=dagger_parts("rightArm"),
    )
    add(64, env_warplane_cabin(), [t64, s64], [0.2, 4.2, 5.2], [0.1, 3.85, 0.1],
        "s64_dagger_held_at_teachers_eye", fov=26, **L_PLANE)

    # --- #65 (141.6-143.4s): Sunset meadow with pale horse — teacher leads soldier back to town ---
    t65 = make_teacher(
        pos=(0.68, 0.0, 0.0), yaw=0.05, outfit="overcoat", hat=True, face="serious",
        pose={"leftArm": [-0.35, 0, 0.15], "rightArm": [0.08, 0, -0.05]},
        keys={"position": [[0, [0.68, 0.0, -2.2]], [1, [0.68, 0.0, 1.2]]]},
        stride={"rate": 5.5, "amplitude": 0.42},
    )
    s65 = make_soldier(
        pos=(-0.68, 0.0, 0.2), yaw=0.05, shirtless=False, face="remorseful",
        pose={"rightArm": [-0.35, 0, -0.15], "leftArm": [0.08, 0, 0.05], "rootRotation": [0.20, 0.05, 0.08]},
        keys={"position": [[0, [-0.68, 0.0, -2.0]], [1, [-0.68, 0.0, 1.4]]]},
        stride={"rate": 5.5, "amplitude": 0.30},
    )
    add(65, env_meadow(sunset=True, with_horse=True), [t65, s65], [0.0, 3.9, 10.5], [-0.4, 3.1, -1.5],
        "s65_sunset_meadow_return_to_town", fov=34, **L_SUNSET)

    # --- #66 (143.4-148.6s): Outside schoolhouse — stern officer flanked by guards & villagers ---
    o66 = make_officer(pos=(0.0, 0.0, 0.2), yaw=-0.1, face="angry",
                       keys={"head": [[0, [0, -0.15, 0]], [0.5, [0, 0.18, 0]], [1, [0, -0.1, 0]]]})
    g66 = make_officer("g66", pos=(2.1, 0.0, -0.6), yaw=-0.25, is_guard=True)
    v66a = make_villager("v66a", (-2.1, 0.0, 0.5), yaw=0.2, coat="#655a53", scarf="#e6e1d5")
    v66b = make_villager("v66b", (2.3, 0.0, 1.0), yaw=-0.35, coat="#524143", scarf="#dcd5c6")
    add(66, env_school_yard(with_monument=False, with_schoolhouse=True), [o66, g66, v66a, v66b],
        [0.0, 4.3, 7.6], [0.0, 3.8, 0.2], "s66_officer_outside_school_with_villagers", fov=28, **L_YARD)

    # --- #67 (148.6-150.4s): Dark classroom — gravely wounded exhausted soldier slumped by window ---
    s67 = make_soldier(
        pos=(0.0, -0.5, 0.0), yaw=0.1, shirtless=False, face="remorseful",
        pose={**sit_pose(), "rootRotation": [0.22, 0.1, -0.14], "head": [0.18, 0.05, -0.12]},
        keys={"head": [[0, [0.14, 0.05, -0.1]], [1, [0.26, 0.02, -0.18]]]},
    )
    add(67, env_classroom(assets, with_top_portrait=False), [s67],
        [0.0, 3.8, 5.2], [0.0, 3.3, 0.0], "s67_gravely_wounded_soldier_slumped", fov=26, **L_DIM)

    # --- #68 (150.4-153.4s): Classroom by chalkboard — teacher holds sniper rifle while dying soldier instructs ---
    t68 = make_teacher(
        pos=(-1.3, 0.0, -0.8), yaw=0.45, outfit="suit", hat=True, face="panicked",
        pose={"rightArm": [-1.25, -0.15, 0.0], "leftArm": [-1.15, 0.3, 0.0]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    s68 = make_soldier(
        pos=(1.4, -0.85, 0.2), yaw=-1.1, shirtless=False, face="remorseful",
        pose={**sit_pose(), "rootRotation": [0.35, -1.1, 0.1], "leftArm": [-1.35, 0.2, 0.0]},
        keys={"leftArm": [[0, [-1.15, 0.2, 0]], [0.5, [-1.45, 0.15, 0]], [1, [-1.25, 0.2, 0]]]},
    )
    add(68, env_classroom(assets, with_top_portrait=False, with_desks=False), [t68, s68],
        [0.2, 3.9, 8.2], [0.0, 3.3, -0.4], "s68_dying_soldier_instructs_teacher", fov=34, **L_DIM)

    # --- #69 (153.4-155.0s): Tight shot of terrified teacher peering over sniper scope barrel ---
    t69 = make_teacher(
        pos=(0.0, -0.2, 0.0), yaw=0.0, outfit="suit", hat=True, face="panicked",
        pose={"head": [0.15, 0.05, 0], "rightArm": [-1.52, -0.22, 0.0], "leftArm": [-1.45, 0.3, 0.0]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    add(69, env_classroom(assets, with_top_portrait=False), [t69],
        [-0.3, 4.2, 3.8], [0.0, 3.95, 0.2], "s69_terrified_teacher_behind_scope", shake=0.03, fov=22, **L_DIM)

    # --- #70 (155.0-156.4s): SNIPER SCOPE CROSSHAIR POV over officer amidst villagers outside school! ---
    o70 = make_officer(pos=(0.4, 0.0, 0.0), yaw=-0.35, face="serious")
    v70a = make_villager("v70a", (-1.4, 0.0, 0.6), yaw=0.15, scarf="#ebe6da")
    v70b = make_villager("v70b", (1.6, 0.0, 1.2), yaw=-0.25, scarf="#d5ccb8")
    add(70, env_school_yard(with_monument=False, with_schoolhouse=False), [o70, v70a, v70b],
        [0.0, 4.3, 7.8], [0.1, 4.0, 0.0], "s70_sniper_scope_pov_school_crowd",
        cam_end=[-0.25, 4.18, 7.6], shake=0.04, fov=22, **L_YARD)

    # --- #71 (156.4-158.9s): Close-up fallen soldier collapsing motionless on floor, dead ---
    s71 = make_soldier(
        pos=(0.0, 0.48, 0.0), yaw=0.45, shirtless=False, face="remorseful",
        pose={"rootRotation": [-1.52, 0.45, 0.15], "head": [0.12, 0.35, 0.25], "leftArm": [-0.4, 0, -0.4], "rightArm": [-0.3, 0, 0.35]},
    )
    add(71, env_classroom(assets, with_top_portrait=False, with_desks=False), [s71],
        [0.6, 3.3, 4.5], [0.0, 0.65, 0.0], "s71_soldier_collapses_motionless", fov=28, **L_DIM)

    # --- #72 (158.9-161.1s): Despondent teacher in white shirt & dark vest lowering head ---
    t72 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.0, outfit="vest", hat=False, face="remorseful",
        pose={"head": [0.28, 0.0, 0.0]},
        keys={"head": [[0, [0.15, 0.0, 0]], [0.7, [0.38, -0.05, 0]], [1, [0.38, -0.05, 0]]]},
    )
    add(72, env_classroom(assets, with_top_portrait=False), [t72],
        [0.0, 4.5, 4.6], [0.0, 4.15, 0.0], "s72_despondent_teacher_calls_off", fov=24, **L_CLASS)

    # --- #73 (161.1-162.9s): Ruined plaster building — teacher with shovel burying rifle & soldier ---
    t73 = make_teacher(
        pos=(0.6, 0.0, 0.5), yaw=-1.15, outfit="suit", hat=True, face="remorseful",
        pose={"rootRotation": [0.28, -1.15, 0], "rightArm": [-1.15, 0, 0.1], "leftArm": [-1.15, 0.2, -0.1]},
        keys={
            "rootRotation": [[0, [0.38, -1.15, 0]], [0.5, [0.15, -1.05, 0]], [1, [0.35, -1.18, 0]]],
            "rightArm": [[0, [-1.35, 0, 0.1]], [0.5, [-0.85, -0.2, 0.1]], [1, [-1.35, 0, 0.1]]],
        },
        extra_parts=shovel_parts("rightArm"),
    )
    buried_rifle = box("buried-rifle-73", (-1.1, 0.25, 0.6), (2.2, 0.22, 0.24), "#4c3523", rotation=[0, 0.2, 0])
    add(73, env_ruined_burial(extra=[buried_rifle]), [t73],
        [0.0, 4.4, 11.2], [0.0, 2.4, 0.0], "s73_teacher_buries_soldier_and_rifle", fov=34, **L_YARD)

    # --- #74 (162.9-165.9s): Sunny yard outside empty white house — teacher rushes home ---
    t74 = make_teacher(
        pos=(-1.2, 0.0, 1.0), yaw=-2.65, outfit="suit", hat=True, face="panicked",
        keys={"position": [[0, [1.4, 0.0, 3.2]], [0.7, [-0.4, 0.0, -1.6]], [1, [-0.2, 0.0, -3.5]]]},
        stride={"rate": 9.5, "amplitude": 0.65},
    )
    add(74, env_home_yard(), [t74], [2.4, 4.2, 9.2], [-0.2, 3.0, -1.8],
        "s74_teacher_rushes_home_empty_house", fov=34, **L_YARD)

    # --- #75 (165.9-167.5s): Close-up devastated, determined teacher realizing wife was taken ---
    t75 = make_teacher(
        pos=(0.0, 0.0, 0.0), yaw=0.0, outfit="suit", hat=True, face="angry",
        pose={"head": [0.02, 0.0, 0]},
        keys={"head": [[0, [0.10, -0.05, 0]], [0.6, [-0.02, 0.0, 0]], [1, [-0.04, 0.0, 0]]]},
    )
    add(75, env_home_yard(), [t75], [0.0, 4.65, 4.2], [0.0, 4.42, 0.0],
        "s75_teacher_realizes_wife_taken", fov=22, **L_YARD)

    # --- #76 (167.5-168.5s): Classroom window — checked-shirt teacher aiming sniper rifle calmly! ---
    t76 = make_teacher(
        pos=(0.2, -0.25, -0.6), yaw=0.05, outfit="checked", hat=False, face="angry",
        pose={"rootRotation": [0.12, 0.05, 0], "head": [0.06, 0.0, 0], "rightArm": [-1.68, -0.45, 0.0], "leftArm": [-1.60, 0.32, 0.0]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    add(76, env_classroom(assets, with_top_portrait=False, with_board=False, with_desks=False), [t76],
        [0.65, 4.1, 5.4], [0.2, 3.8, 0.6], "s76_heroic_teacher_aims_sniper_rifle", fov=29, **L_CLASS)

    # --- #77 (168.5-170.1s): SNIPER SCOPE CROSSHAIR POV centered cleanly on officer's profile! ---
    o77 = make_officer(
        pos=(0.0, 0.0, 0.0), yaw=-1.35, face="serious",
        keys={"position": [[0, [0.25, 0.0, 0.0]], [0.6, [0.0, 0.0, 0.0]], [1, [0.0, 0.0, 0.0]]]},
    )
    add(77, env_school_yard(with_monument=False, with_schoolhouse=False), [o77],
        [0.0, 4.5, 5.8], [0.0, 4.35, 0.0], "s77_sniper_scope_pov_officer_profile", fov=22, **L_YARD)

    # --- #78 (170.1-172.2s): Extreme close-up fierce, resolved eyes of teacher pulling trigger ---
    t78 = make_teacher(
        pos=(0.2, -0.2, 0.0), yaw=0.0, outfit="checked", hat=False, face="angry",
        pose={"head": [0.06, 0.0, 0], "rightArm": [-1.68, -0.45, 0.0]},
        keys={"rightArm": [[0, [-1.68, -0.45, 0]], [0.75, [-1.68, -0.45, 0]], [0.88, [-1.84, -0.45, 0]], [1, [-1.70, -0.45, 0]]]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    add(78, env_classroom(assets, with_top_portrait=False, with_board=False, with_desks=False), [t78],
        [0.5, 4.25, 4.4], [0.15, 4.0, 0.8], "s78_resolved_teacher_pulls_trigger", fov=24, **L_CLASS)

    # --- #79 (172.2-172.8s): Shattering window glass & muzzle smoke burst through schoolhouse window! ---
    burst79 = [
        box("glow-shot-79", (0.0, 4.4, 0.3), (1.1, 1.1, 0.5), "#fff2b2", visible=[0.0, 0.35]),
        box("smoke-burst-79", (0.0, 4.4, 0.5), (1.8, 1.7, 0.7), "#dde2e5", alpha=0.58),
    ]
    track(burst79[1], "scale", [0.4, 0.4, 0.4], [1.4, 1.3, 1.1], 0.0, 1.0)
    for k, (sx, sy, rotz) in enumerate([(-1.4, 5.1, 0.5), (1.3, 5.2, -0.6), (-1.1, 3.6, -0.4), (1.5, 3.7, 0.7), (0.2, 5.5, 0.3), (-0.4, 3.3, -0.8)]):
        sh = box(f"shard-{k}", (sx * 0.4, sy, 0.4), (0.55, 0.38, 0.06), "#95c7dc", alpha=0.82, rotation=[0.3, 0.2, rotz])
        track(sh, "position", [sx * 0.3, sy, 0.2], [sx * 1.8, sy + (k % 3 - 1) * 0.9, 2.8], 0.0, 1.0)
        burst79.append(sh)
    add(79, env_classroom_window(extra=burst79), [], [0.0, 4.4, 7.6], [0.0, 4.4, 0.0],
        "s79_window_shatters_gunshot_smoke", shake=0.09, fov=36, **L_CLASS)

    # --- #80 (172.8-173.7s): Stark B&W reaction by black staff car — officer falls, guards whirl! ---
    o80 = make_officer(
        pos=(1.4, 0.0, 0.6), yaw=-0.8, face="shocked",
        keys={
            "position": [[0, [1.4, 0.0, 0.6]], [1, [1.7, -0.45, 0.6]]],
            "rootRotation": [[0, [0.15, -0.8, 0]], [1, [1.05, -0.8, 0.25]]],
        },
    )
    g80a = make_officer(
        "g80a", pos=(-1.2, 0.0, 0.2), yaw=0.4, is_guard=True, face="shocked",
        keys={"rootRotation": [[0, [0, 0.4, 0]], [0.6, [0, -1.6, 0]], [1, [0, -2.2, 0]]]},
        pose={"rightArm": [-1.45, 0, 0.1]},
        extra_parts=rifle_parts("rightArm", scope=False),
    )
    car80 = staff_car("car-80", (-3.8, 0.0, 0.4), (0, 0.15, 0))
    add(80, env_school_yard(with_monument=False, with_schoolhouse=False, extra=[car80]), [o80, g80a],
        [0.0, 4.2, 9.6], [0.0, 3.2, 0.4], "s80_bw_officer_falls_guards_react", shake=0.06, fov=32, **L_BW)

    # --- #81 (173.7-175.3s): Teacher behind rifle in bullet-pocked classroom standing his ground! ---
    dust81a = box("plaster-puff-1", (-2.6, 5.5, -4.6), (1.2, 1.2, 0.6), "#d9dcd6", alpha=0.55, visible=[0.2, 0.95])
    track(dust81a, "scale", [0.3, 0.3, 0.3], [1.6, 1.6, 1.2], 0.2, 0.95)
    dust81b = box("plaster-puff-2", (2.2, 4.8, -4.6), (1.1, 1.1, 0.6), "#d9dcd6", alpha=0.55, visible=[0.5, 1.01])
    track(dust81b, "scale", [0.3, 0.3, 0.3], [1.5, 1.5, 1.2], 0.5, 1.0)
    t81 = make_teacher(
        pos=(0.0, -0.25, -0.4), yaw=0.05, outfit="checked", hat=False, face="angry",
        pose={"rootRotation": [0.12, 0.05, 0], "head": [0.06, 0.0, 0], "rightArm": [-1.68, -0.45, 0.0], "leftArm": [-1.60, 0.30, 0.0]},
        keys={"rightArm": [[0, [-1.68, -0.45, 0]], [0.45, [-1.84, -0.45, 0]], [0.6, [-1.68, -0.45, 0]], [1, [-1.68, -0.45, 0]]]},
        extra_parts=rifle_parts("rightArm", scope=True),
    )
    add(81, env_classroom(assets, with_top_portrait=False, with_board=False, with_desks=False, bullet_holes=True, extra=[dust81a, dust81b]),
        [t81], [0.6, 4.1, 5.4], [0.05, 3.8, 0.6], "s81_teacher_stands_ground_under_fire", shake=0.07, fov=29, **L_CLASS)

    # --- #82 (175.3-177.2s): Exterior white stucco schoolhouse with smoke billowing from windows! ---
    sm82a = box("win-smoke-1", (-17.2, 5.2, -10.2), (2.4, 3.0, 1.2), "#d8dde0", alpha=0.62)
    track(sm82a, "position", [-17.2, 4.8, -10.2], [-16.6, 6.4, -9.2], 0.0, 1.0)
    track(sm82a, "scale", [0.8, 0.8, 0.8], [1.5, 1.6, 1.5], 0.0, 1.0)
    sm82b = box("win-smoke-2", (-12.2, 5.3, -10.2), (2.2, 2.8, 1.2), "#dce0e3", alpha=0.58)
    track(sm82b, "position", [-12.2, 4.9, -10.2], [-11.5, 6.5, -9.2], 0.0, 1.0)
    track(sm82b, "scale", [0.7, 0.7, 0.7], [1.45, 1.55, 1.45], 0.0, 1.0)
    add(82, env_school_yard(with_monument=False, with_schoolhouse=True, extra=[sm82a, sm82b]), [],
        [-14.8, 4.6, 2.4], [-14.8, 5.0, -11.0], "s82_schoolhouse_windows_billowing_smoke",
        cam_end=[-14.8, 4.8, 3.4], fov=34, **L_YARD)

    # Validate exact contiguity & full duration
    assert len(scenes) == len(cuts), f"Expected {len(cuts)} scenes, got {len(scenes)}"
    for i in range(len(scenes) - 1):
        end_i = round(scenes[i]["start"] + scenes[i]["duration"], 3)
        nxt = round(scenes[i + 1]["start"], 3)
        assert abs(end_i - nxt) < 0.015, f"Gap at scene {i}: {end_i} vs {nxt}"
    final_end = scenes[-1]["start"] + scenes[-1]["duration"]
    assert abs(final_end - TOTAL_DURATION) < 0.05, f"Final end {final_end} != {TOTAL_DURATION}"
    return scenes


# ---------------------------------------------------------------------------
# Proofread Word-Synced Karaoke Captions from Whisper JSON
# ---------------------------------------------------------------------------

def sec_to_ass(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    cs = int(round((t - math.floor(t)) * 100))
    if cs >= 100:
        cs = 0
        s += 1
        if s >= 60:
            s = 0
            m += 1
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_word_karaoke_ass(whisper_json_path: Path) -> tuple[str, str]:
    data = json.loads(whisper_json_path.read_text(encoding="utf-8"))
    raw_words: list[dict] = []
    for seg in data.get("segments", []):
        for w in seg.get("words", []):
            txt = w.get("word", "").strip()
            if txt:
                raw_words.append({
                    "word": txt,
                    "start": float(w["start"]),
                    "end": float(w["end"]),
                })

    # Merge & fix known Whisper multi-word typos while preserving exact timestamps
    fixed: list[dict] = []
    i = 0
    while i < len(raw_words):
        w0 = raw_words[i]["word"]
        w1 = raw_words[i + 1]["word"] if i + 1 < len(raw_words) else ""
        w2 = raw_words[i + 2]["word"] if i + 2 < len(raw_words) else ""
        low0 = re.sub(r"[^a-z]", "", w0.lower())
        low1 = re.sub(r"[^a-z]", "", w1.lower())
        low2 = re.sub(r"[^a-z]", "", w2.lower())

        # "sling shot" -> "slingshot"
        if low0 == "sling" and low1 == "shot":
            fixed.append({"word": "slingshot", "start": raw_words[i]["start"], "end": raw_words[i + 1]["end"]})
            i += 2
            continue
        # "war plane" -> "warplane"
        if low0 == "war" and low1 == "plane":
            fixed.append({"word": "warplane", "start": raw_words[i]["start"], "end": raw_words[i + 1]["end"]})
            i += 2
            continue
        # "about the Hitler," -> "about Hitler,"
        if low0 == "about" and low1 == "the" and low2 == "hitler":
            fixed.append(raw_words[i])
            fixed.append({"word": raw_words[i + 2]["word"], "start": raw_words[i + 1]["start"], "end": raw_words[i + 2]["end"]})
            i += 3
            continue
        # "looking to shovel." -> "looking disheveled."
        if low0 == "looking" and low1 == "to" and low2 == "shovel":
            fixed.append(raw_words[i])
            fixed.append({"word": "disheveled.", "start": raw_words[i + 1]["start"], "end": raw_words[i + 2]["end"]})
            i += 3
            continue
        # "sent something" -> "sensed something"
        if low0 == "sent" and low1 == "something":
            fixed.append({"word": "sensed", "start": raw_words[i]["start"], "end": raw_words[i]["end"]})
            i += 1
            continue
        # "afraid to." -> "afraid too."
        if low0 == "afraid" and low1 == "to":
            fixed.append(raw_words[i])
            punct = "." if "." in w1 else ""
            fixed.append({"word": "too" + punct, "start": raw_words[i + 1]["start"], "end": raw_words[i + 1]["end"]})
            i += 2
            continue

        item = dict(raw_words[i])
        if i == 0 and item["word"].lower() == "a":
            item["word"] = "A"
        fixed.append(item)
        i += 1

    # Group into crisp 3-4 word karaoke phrases sitting cleanly below the 1080x810 movie frame
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kara,Arial Black,56,&H0000D7FF,&H00FFFFFF,&H000F172A,&HA0000000,-1,0,0,0,100,100,0,0,1,6,2,2,64,64,330,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    chunk: list[dict] = []

    def flush_chunk(ch: list[dict]) -> None:
        if not ch:
            return
        t0 = ch[0]["start"]
        t1 = max(t0 + 0.15, ch[-1]["end"])
        parts = []
        cursor = t0
        for w in ch:
            gap = max(0.0, w["start"] - cursor)
            dur = max(0.05, w["end"] - max(cursor, w["start"]))
            cs = max(5, int(round((gap + dur) * 100)))
            parts.append(f"{{\\k{cs}}}{w['word']}")
            cursor = max(cursor, w["end"])
        lines.append(f"Dialogue: 0,{sec_to_ass(t0)},{sec_to_ass(t1)},Kara,,0,0,0,,{' '.join(parts)}")

    for w in fixed:
        if chunk:
            prev_end = chunk[-1]["end"]
            char_len = sum(len(x["word"]) + 1 for x in chunk) + len(w["word"])
            if (
                len(chunk) >= 4
                or char_len > 26
                or (w["start"] - prev_end) > 0.45
                or chunk[-1]["word"].endswith((".", "!", "?"))
            ):
                flush_chunk(chunk)
                chunk = []
        chunk.append(w)
    flush_chunk(chunk)

    clean_transcript = " ".join(w["word"] for w in fixed)
    return "\n".join(lines) + "\n", clean_transcript


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cuts = json.loads(CUTS_PATH.read_text(encoding="utf-8"))
    assets = generate_assets()
    scenes = build_all_83_scenes(cuts, assets)

    plan = {
        "title": "He Lived as a Coward, Fought Bravely in His Final Moments — Roblox 3D",
        "duration": TOTAL_DURATION,
        "background": "#7e949a",
        "storyboard_version": 2,
        "requires_story_review": True,
        "source_reel": "input/fb_reel_3/reel.mp4",
        "audio_source": "source_reel",
        "lazyScenes": True,
        "scenes": scenes,
    }
    plan_path = OUT_DIR / "scene_plan.json"
    plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    ass_text, clean_transcript = build_word_karaoke_ass(WHISPER_JSON)
    ass_path = OUT_DIR / "captions.ass"
    ass_path.write_text(ass_text, encoding="utf-8")
    (OUT_DIR / "script.txt").write_text(clean_transcript + "\n", encoding="utf-8")

    # Sync root scene_plan.json & script.txt per AGENTS.md
    (ROOT / "scene_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (ROOT / "script.txt").write_text(clean_transcript + "\n", encoding="utf-8")

    print(f"Built {len(scenes)} exact-cut source-replicated scenes totaling {TOTAL_DURATION:.3f}s -> {plan_path}")
    print(f"Generated assets: {list(assets.keys())}")
    print(f"Built word-synced karaoke captions -> {ass_path}")


if __name__ == "__main__":
    main()
