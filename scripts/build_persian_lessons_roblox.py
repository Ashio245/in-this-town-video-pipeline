#!/usr/bin/env python3
"""Build full 12m47s Roblox-style 3D storyboard and synced captions for the Persian Lessons Facebook reel."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "persian_lessons_roblox"
SRT_PATH = ROOT / "input" / "fb_reel" / "audio_16k.srt"
TOTAL_DURATION = 767.20


# ---------------------------------------------------------------------------
# Geometry helpers for story_stage
# ---------------------------------------------------------------------------

def box(id_: str, pos, size, color="#cbd5e1", **kw) -> dict:
    d = {"id": id_, "shape": "box", "position": list(pos), "size": list(size), "color": color}
    d.update(kw)
    return d


def cyl(id_: str, pos, d_xz: float, h: float, color="#94a3b8", **kw) -> dict:
    d = {"id": id_, "shape": "cylinder", "position": list(pos), "size": [d_xz, h, d_xz], "color": color}
    d.update(kw)
    return d


def sign(id_: str, text: str, pos, size=(3.8, 1.0, 0.1), subtext="", bg="#1e293b", border="#f59e0b", **kw) -> dict:
    d = {
        "id": id_, "shape": "sign", "text": text, "subtext": subtext,
        "position": list(pos), "size": list(size), "bg": bg, "border": border,
    }
    d.update(kw)
    return d


def group(id_: str, children: list[dict], pos=(0, 0, 0), **kw) -> dict:
    d = {"id": id_, "shape": "group", "position": list(pos), "children": children}
    d.update(kw)
    return d


def track(node: dict, channel: str, a, b, start=0.1, end=0.85, ease="smooth") -> dict:
    node.setdefault("tracks", []).append({
        "channel": channel, "from": list(a), "to": list(b),
        "start": start, "end": end, "ease": ease,
    })
    return node


def persian_book(id_: str, pos, rot=(0, 0, 0), open_page=False) -> dict:
    """Ornate crimson-and-gold Persian myths book."""
    if open_page:
        return group(id_, [
            box(f"{id_}-cov-l", (-0.52, 0.04, 0), (1.0, 0.08, 1.35), "#7f1d1d"),
            box(f"{id_}-cov-r", (0.52, 0.04, 0), (1.0, 0.08, 1.35), "#7f1d1d"),
            box(f"{id_}-pg-l", (-0.48, 0.10, 0), (0.90, 0.05, 1.24), "#f5e6c8"),
            box(f"{id_}-pg-r", (0.48, 0.10, 0), (0.90, 0.05, 1.24), "#f5e6c8"),
            sign(f"{id_}-title", "REZA", (0.48, 0.15, 0.0), (0.82, 0.42, 0.04),
                 subtext="PERSIAN MYTHS", bg="#5c1116", border="#fde047", rotation=[-1.57, 0, 0]),
        ], pos, rotation=list(rot))
    return group(id_, [
        box(f"{id_}-cover", (0, 0, 0), (0.86, 0.20, 1.15), "#8b1e24"),
        box(f"{id_}-pages", (0.02, 0, 0), (0.80, 0.15, 1.07), "#f3e3be"),
        box(f"{id_}-gold", (0, 0.11, 0), (0.58, 0.02, 0.80), "#eab308"),
        box(f"{id_}-spine", (-0.42, 0, 0), (0.06, 0.22, 1.16), "#5c1116"),
    ], pos, rotation=list(rot))


def bread_loaf(id_: str, pos, half=False) -> dict:
    w = 0.65 if half else 1.25
    return group(id_, [
        box(f"{id_}-body", (0, 0.16, 0), (w, 0.34, 0.56), "#c68642"),
        box(f"{id_}-top", (0, 0.33, 0), (w * 0.86, 0.08, 0.46), "#dfaa68"),
    ], pos)


def meat_can(id_: str, pos, opened=False) -> dict:
    kids = [
        cyl(f"{id_}-tin", (0, 0.24, 0), 0.38, 0.48, "#94a3b8"),
        cyl(f"{id_}-label", (0, 0.24, 0), 0.40, 0.30, "#b91c1c"),
        cyl(f"{id_}-rim", (0, 0.49, 0), 0.40, 0.04, "#cbd5e1"),
    ]
    if opened:
        kids.append(box(f"{id_}-lid", (0.14, 0.60, 0), (0.34, 0.03, 0.34), "#cbd5e1", rotation=[0, 0, 0.9]))
    return group(id_, kids, pos)


def archive_ledger(id_: str, pos, rot=(0, 0, 0)) -> dict:
    return group(id_, [
        box(f"{id_}-cov", (0, 0.06, 0), (1.45, 0.12, 1.05), "#3b2f2f"),
        box(f"{id_}-pg", (0, 0.14, 0), (1.35, 0.06, 0.96), "#ece2cc"),
        box(f"{id_}-line1", (-0.32, 0.18, -0.22), (0.45, 0.02, 0.05), "#475569"),
        box(f"{id_}-line2", (-0.32, 0.18, 0.0), (0.45, 0.02, 0.05), "#475569"),
        box(f"{id_}-line3", (-0.32, 0.18, 0.22), (0.45, 0.02, 0.05), "#475569"),
        box(f"{id_}-line4", (0.32, 0.18, -0.15), (0.45, 0.02, 0.05), "#475569"),
        box(f"{id_}-line5", (0.32, 0.18, 0.12), (0.45, 0.02, 0.05), "#475569"),
    ], pos, rotation=list(rot))


def wooden_desk(id_: str, pos=(0, 0, -0.6), w=4.4, d=1.8, color="#6d4c33") -> dict:
    dark = "#4a3322"
    return group(id_, [
        box(f"{id_}-top", (0, 2.25, 0), (w, 0.22, d), color),
        box(f"{id_}-front", (0, 1.35, d / 2 - 0.12), (w - 0.4, 1.65, 0.12), dark),
        box(f"{id_}-legL", (-w / 2 + 0.22, 1.1, 0), (0.28, 2.2, d - 0.18), dark),
        box(f"{id_}-legR", (w / 2 - 0.22, 1.1, 0), (0.28, 2.2, d - 0.18), dark),
    ], pos)


def pine_tree(id_: str, pos, h=14.0, snow=False) -> dict:
    trunk_col = "#3e2f24"
    leaf_col = "#2b4a3e" if not snow else "#dce7f0"
    kids = [cyl(f"{id_}-trunk", (0, h / 2, 0), 0.72, h, trunk_col)]
    for j, (ry, rad, lh) in enumerate([(h * 0.55, 2.6, 2.2), (h * 0.72, 2.1, 2.0), (h * 0.88, 1.5, 1.8)]):
        kids.append(box(f"{id_}-fol{j}", (0, ry, 0), (rad * 2, lh, rad * 2), leaf_col))
        if snow:
            kids.append(box(f"{id_}-cap{j}", (0, ry + lh * 0.45, 0), (rad * 2.05, 0.35, rad * 2.05), "#f8fafc"))
    return group(id_, kids, pos)


# ---------------------------------------------------------------------------
# 13 Modular Roblox 3D Sets (all grounded cleanly at y = 0.0)
# ---------------------------------------------------------------------------

def set_forest_clearing(extra_nodes=None) -> list[dict]:
    nodes = [
        box("forest-ground", (0, -0.2, -3), (44, 0.4, 42), "#4c5947"),
        box("forest-moss1", (-2.5, 0.02, 1.5), (5.5, 0.06, 4.0), "#58684d"),
        box("forest-moss2", (2.8, 0.02, -2.0), (5.0, 0.06, 4.5), "#45523f"),
        box("forest-mist-wall", (0, 8, -17), (44, 18, 0.4), "#5b7d87"),
    ]
    tree_spots = [
        (-5.6, -2.5, 15.0), (5.4, -2.2, 14.5), (-3.8, -6.5, 16.0), (3.9, -6.8, 15.5),
        (-7.5, -8.5, 16.0), (0.4, -9.8, 16.5), (7.6, -9.0, 15.5), (-2.0, -12.5, 16.0),
        (3.2, -13.0, 15.0),
    ]
    for i, (tx, tz, th) in enumerate(tree_spots):
        nodes.append(pine_tree(f"pine-{i}", (tx, 0, tz), h=th))
    # Fallen mossy logs for depth
    nodes.append(cyl("log-1", (-3.8, 0.28, 2.4), 0.52, 3.6, "#4a3829", rotation=[0, 0.4, 1.57]))
    nodes.append(cyl("log-2", (3.6, 0.24, -4.2), 0.46, 3.2, "#4a3829", rotation=[0, -0.3, 1.57]))
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_transport_truck(extra_nodes=None) -> list[dict]:
    nodes = [
        box("truck-floor", (0, -0.15, 0), (10.0, 0.3, 12.0), "#6b513c"),
        box("truck-wall-l", (-4.2, 3.4, -1), (0.35, 7.0, 12.0), "#543e2d"),
        box("truck-wall-r", (4.2, 3.4, -1), (0.35, 7.0, 12.0), "#543e2d"),
        box("truck-back", (0, 3.4, -5.2), (8.6, 7.0, 0.35), "#453224"),
        # Open-top canvas ribs instead of solid roof so warm light illuminates faces cleanly
        box("truck-rib1", (0, 6.8, -3.5), (8.6, 0.25, 0.35), "#3b2c20"),
        box("truck-rib2", (0, 6.8, -0.5), (8.6, 0.25, 0.35), "#3b2c20"),
        # Wooden bench slats
        box("truck-bench-l", (-2.9, 1.25, -0.8), (1.5, 0.22, 8.5), "#805f46"),
        box("truck-bench-r", (2.9, 1.25, -0.8), (1.5, 0.22, 8.5), "#805f46"),
        # Warm glowing lantern hanging near top
        box("truck-lantern", (0, 5.9, -2.8), (0.48, 0.65, 0.48), "#fde047"),
        # Slatted openings showing daylight strips
        box("truck-slit1", (0, 4.9, -5.0), (5.2, 0.24, 0.08), "#bae6fd"),
        box("truck-slit2", (0, 4.3, -5.0), (5.2, 0.24, 0.08), "#bae6fd"),
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_koch_office(extra_nodes=None, reward_cans=True) -> list[dict]:
    nodes = [
        box("off-floor", (0, -0.15, -1), (22, 0.3, 18), "#6e533c"),
        box("off-rug", (0, 0.02, 0.2), (7.5, 0.04, 5.2), "#5e302c"),
        box("off-back", (0, 5.0, -5.5), (20, 10.5, 0.4), "#968572"),
        box("off-wainscot", (0, 1.8, -5.28), (20, 3.6, 0.08), "#5a412d"),
        box("off-left", (-7.5, 5.0, 0), (0.4, 10.5, 16), "#8a7a68"),
        box("off-right", (7.5, 5.0, 0), (0.4, 10.5, 16), "#8a7a68"),
        # Tall bright paned office window on back-left
        box("win-glass", (-2.6, 5.4, -5.24), (3.4, 4.4, 0.08), "#dbeafe"),
        box("win-f-l", (-4.3, 5.4, -5.18), (0.18, 4.6, 0.14), "#3f2e21"),
        box("win-f-r", (-0.9, 5.4, -5.18), (0.18, 4.6, 0.14), "#3f2e21"),
        box("win-f-t", (-2.6, 7.6, -5.18), (3.6, 0.18, 0.14), "#3f2e21"),
        box("win-f-b", (-2.6, 3.2, -5.18), (3.6, 0.22, 0.18), "#3f2e21"),
        box("win-mull-v", (-2.6, 5.4, -5.18), (0.12, 4.4, 0.12), "#3f2e21"),
        box("win-mull-h", (-2.6, 5.4, -5.18), (3.4, 0.12, 0.12), "#3f2e21"),
        # Wooden shelf on back-right with archive binders & cans
        box("shelf-back", (3.2, 4.2, -5.0), (3.8, 4.6, 0.6), "#4f3724"),
        box("shelf-p1", (3.2, 3.0, -4.85), (3.6, 0.14, 0.85), "#6b4b32"),
        box("shelf-p2", (3.2, 4.3, -4.85), (3.6, 0.14, 0.85), "#6b4b32"),
        box("shelf-p3", (3.2, 5.6, -4.85), (3.6, 0.14, 0.85), "#6b4b32"),
        wooden_desk("koch-desk", (0, 0, -1.2), w=4.8, d=1.9),
        # Desk lamp
        cyl("lamp-base", (1.85, 2.42, -1.55), 0.42, 0.12, "#334155"),
        cyl("lamp-stem", (1.85, 2.88, -1.55), 0.10, 0.85, "#475569"),
        box("lamp-shade", (1.85, 3.35, -1.55), (0.68, 0.36, 0.68), "#15803d"),
    ]
    if reward_cans:
        for i in range(5):
            nodes.append(meat_can(f"sh-can-a{i}", (2.0 + i * 0.56, 3.10, -4.75)))
            nodes.append(meat_can(f"sh-can-b{i}", (2.0 + i * 0.56, 4.40, -4.75)))
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_camp_kitchen(extra_nodes=None) -> list[dict]:
    nodes = [
        box("kit-floor", (0, -0.15, -1), (24, 0.3, 20), "#94a3b8"),
        box("kit-back", (0, 5.0, -5.6), (22, 10.5, 0.4), "#cbd5e1"),
        box("kit-tile-band", (0, 2.4, -5.36), (22, 3.6, 0.08), "#e2e8f0"),
        box("kit-left", (-7.5, 5.0, 0), (0.4, 10.5, 16), "#b8c4cf"),
        box("kit-right", (7.5, 5.0, 0), (0.4, 10.5, 16), "#b8c4cf"),
        # Serving counter
        box("kit-counter", (0, 1.15, -0.2), (7.6, 2.3, 1.65), "#64748b"),
        box("kit-ctop", (0, 2.36, -0.2), (7.9, 0.16, 1.85), "#e2e8f0"),
        # Giant soup cauldron
        cyl("soup-pot", (-1.1, 2.95, -0.2), 1.45, 1.10, "#475569"),
        cyl("soup-broth", (-1.1, 3.42, -0.2), 1.30, 0.12, "#ca8a04"),
        # Back stove & hood
        box("kit-stove", (0, 1.3, -4.3), (5.5, 2.6, 1.5), "#334155"),
        box("kit-hood", (0, 6.2, -4.3), (5.8, 1.2, 1.8), "#94a3b8"),
        # Stack of bowls & bread on counter
        cyl("bowl-stack", (1.6, 2.65, -0.15), 0.72, 0.45, "#f1f5f9"),
        bread_loaf("kit-bread1", (2.6, 2.44, -0.35)),
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_barracks_bunks(extra_nodes=None) -> list[dict]:
    nodes = [
        box("bar-floor", (0, -0.15, -1), (24, 0.3, 20), "#4a3b2c"),
        box("bar-back", (0, 5.0, -5.8), (22, 10.5, 0.4), "#594838"),
        box("bar-left", (-7.2, 5.0, 0), (0.4, 10.5, 16), "#4f3f31"),
        box("bar-right", (7.2, 5.0, 0), (0.4, 10.5, 16), "#4f3f31"),
        # Timber rafters
        box("bar-beam1", (0, 7.6, -2.0), (16, 0.35, 0.35), "#3b2e23"),
        box("bar-beam2", (0, 7.6, -4.5), (16, 0.35, 0.35), "#3b2e23"),
        # Hanging dim bulb/lantern
        box("bar-lamp", (0, 6.9, -2.0), (0.42, 0.45, 0.42), "#fde68a"),
    ]
    # Left & Right Double Bunk Beds
    for side, bx in [("L", -3.4), ("R", 3.4)]:
        for px in (-1.2, 1.2):
            for pz in (-2.0, 0.6):
                nodes.append(box(f"bunk-{side}-post-{px}-{pz}", (bx + px, 2.7, pz), (0.20, 5.4, 0.20), "#5c432d"))
        for level, by in [(1.1, 1.15), (2, 3.65)]:
            nodes.append(box(f"bunk-{side}-frame-{level}", (bx, by, -0.7), (2.5, 0.22, 2.8), "#6e5137"))
            nodes.append(box(f"bunk-{side}-mat-{level}", (bx, by + 0.26, -0.7), (2.25, 0.32, 2.55), "#8b8173"))
            nodes.append(box(f"bunk-{side}-pil-{level}", (bx, by + 0.46, -1.65), (1.4, 0.22, 0.55), "#cbd5e1"))
    # Center low wooden bunk (for close-up delirium / bunk scenes)
    nodes.append(box("bunk-mid-frame", (0, 1.1, -2.5), (3.4, 0.24, 2.1), "#6b4d33"))
    nodes.append(box("bunk-mid-mat", (0, 1.38, -2.5), (3.15, 0.34, 1.85), "#948c7e"))
    nodes.append(box("bunk-mid-blanket", (0.35, 1.58, -2.5), (2.1, 0.14, 1.75), "#57534e"))
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_officers_banquet(extra_nodes=None) -> list[dict]:
    nodes = [
        box("banq-floor", (0, -0.15, -1), (24, 0.3, 20), "#5c3d28"),
        box("banq-back", (0, 5.0, -5.8), (22, 10.5, 0.4), "#785842"),
        box("banq-panel", (0, 2.0, -5.56), (22, 4.0, 0.08), "#4f3626"),
        # Long white-clothed banquet table
        box("banq-table", (0, 1.2, -0.8), (7.6, 2.4, 2.4), "#4a3222"),
        box("banq-cloth", (0, 2.44, -0.8), (7.8, 0.14, 2.6), "#f1f5f9"),
        # Plates & bottles
        cyl("banq-p1", (-2.2, 2.56, -0.4), 0.72, 0.08, "#ffffff"),
        cyl("banq-p2", (0.0, 2.56, -0.4), 0.72, 0.08, "#ffffff"),
        cyl("banq-p3", (2.2, 2.56, -0.4), 0.72, 0.08, "#ffffff"),
        cyl("banq-bot1", (-1.1, 2.95, -0.9), 0.26, 0.90, "#14532d"),
        cyl("banq-bot2", (1.2, 2.95, -0.9), 0.26, 0.90, "#14532d"),
        # Warm chandelier blocks
        box("banq-ch1", (-1.8, 6.8, -1.0), (0.35, 0.55, 0.35), "#fde047"),
        box("banq-ch2", (0.0, 6.8, -1.0), (0.35, 0.55, 0.35), "#fde047"),
        box("banq-ch3", (1.8, 6.8, -1.0), (0.35, 0.55, 0.35), "#fde047"),
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_stone_quarry(extra_nodes=None) -> list[dict]:
    nodes = [
        box("quarry-ground", (0, -0.2, -2), (40, 0.4, 38), "#78716c"),
        # Stepped blocky limestone quarry walls
        box("cliff-1", (-6.5, 2.0, -6.5), (9.0, 4.0, 6.0), "#8a827b"),
        box("cliff-2", (6.5, 2.5, -7.0), (9.5, 5.0, 6.0), "#7c756e"),
        box("cliff-3", (0.0, 4.2, -10.5), (24.0, 8.4, 5.0), "#6b655f"),
        box("cliff-4", (-3.5, 6.2, -12.5), (12.0, 6.0, 4.0), "#57534e"),
        # Scattered heavy quarry stones
        box("rubble-1", (-3.0, 0.55, -1.5), (1.6, 1.1, 1.4), "#9c948c"),
        box("rubble-2", (3.2, 0.65, -2.2), (1.9, 1.3, 1.5), "#8f8880"),
        box("rubble-3", (1.8, 0.35, 1.6), (1.1, 0.7, 1.0), "#a8a29e"),
        box("rubble-4", (-2.2, 0.40, 2.2), (1.2, 0.8, 1.1), "#857e77"),
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_infirmary(extra_nodes=None) -> list[dict]:
    nodes = [
        box("inf-floor", (0, -0.15, -1), (22, 0.3, 18), "#cbd5e1"),
        box("inf-back", (0, 5.0, -5.5), (20, 10.5, 0.4), "#f1f5f9"),
        box("inf-left", (-7.2, 5.0, 0), (0.4, 10.5, 16), "#e2e8f0"),
        box("inf-right", (7.2, 5.0, 0), (0.4, 10.5, 16), "#e2e8f0"),
        # Medical cabinet with clean red cross
        box("med-cab", (-2.6, 5.2, -5.1), (1.9, 2.1, 0.55), "#ffffff"),
        box("med-cross-v", (-2.6, 5.2, -4.80), (0.28, 0.95, 0.05), "#dc2626"),
        box("med-cross-h", (-2.6, 5.2, -4.80), (0.95, 0.28, 0.05), "#dc2626"),
        # Bright window on right
        box("inf-win", (2.6, 5.3, -5.24), (3.4, 4.0, 0.08), "#e0f2fe"),
        # Clean iron hospital cot
        box("cot-frame", (-0.8, 1.15, -1.8), (3.6, 0.22, 2.0), "#475569"),
        box("cot-mat", (-0.8, 1.44, -1.8), (3.4, 0.38, 1.85), "#ffffff"),
        box("cot-blanket", (-0.2, 1.66, -1.8), (2.2, 0.12, 1.80), "#bae6fd"),
        box("cot-pil", (-2.0, 1.72, -1.8), (0.75, 0.24, 1.3), "#f8fafc"),
        box("cot-head", (-2.6, 2.0, -1.8), (0.14, 2.0, 2.0), "#334155"),
        box("cot-foot", (1.0, 1.6, -1.8), (0.14, 1.2, 2.0), "#334155"),
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_camp_yard(extra_nodes=None) -> list[dict]:
    nodes = [
        box("yard-ground", (0, -0.2, -3), (44, 0.4, 42), "#7a7670"),
        # Brick barracks building facade in background
        box("yard-bldg", (0, 4.8, -9.2), (24, 9.6, 3.6), "#6d5247"),
        box("yard-roof", (0, 9.9, -9.2), (25, 0.8, 4.2), "#3f3834"),
        box("yard-door", (0, 2.3, -7.32), (2.4, 4.6, 0.16), "#3a2d24"),
    ]
    for wx in (-7.5, -4.0, 4.0, 7.5):
        nodes.append(box(f"yard-win1-{wx}", (wx, 3.4, -7.35), (1.5, 1.8, 0.12), "#94a3b8"))
        nodes.append(box(f"yard-win2-{wx}", (wx, 6.8, -7.35), (1.5, 1.8, 0.12), "#94a3b8"))
    # Timber perimeter posts
    for fx in range(-12, 13, 3):
        nodes.append(box(f"fence-p-{fx}", (fx, 2.2, -5.8), (0.22, 4.4, 0.22), "#4b3f35"))
    nodes.append(box("fence-rail1", (0, 3.6, -5.8), (26, 0.12, 0.12), "#57534e"))
    nodes.append(box("fence-rail2", (0, 2.2, -5.8), (26, 0.12, 0.12), "#57534e"))
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_evacuation_fire(extra_nodes=None) -> list[dict]:
    nodes = set_camp_yard([
        # Blazing archive bonfire pit in courtyard
        box("fire-ash-pit", (0.2, 0.15, -2.6), (3.8, 0.3, 3.0), "#292524"),
        box("fire-paper1", (-0.4, 0.40, -2.5), (1.4, 0.28, 1.1), "#e7e5e4", rotation=[0.2, 0.4, 0.1]),
        box("fire-paper2", (0.8, 0.42, -2.7), (1.3, 0.25, 1.0), "#d6d3d1", rotation=[-0.1, -0.5, 0.2]),
        # Stylized blocky Roblox fire layers
        track(box("flame-core", (0.2, 1.1, -2.6), (1.6, 1.8, 1.4), "#f97316"), "scale", [0.92, 0.85, 0.92], [1.12, 1.25, 1.08], 0.0, 1.0),
        track(box("flame-inner", (0.2, 1.5, -2.5), (1.0, 1.5, 0.9), "#facc15"), "scale", [1.05, 1.15, 1.0], [0.85, 0.92, 0.95], 0.0, 1.0),
        track(box("flame-tip", (0.3, 2.3, -2.6), (0.65, 1.1, 0.65), "#ef4444"), "position", [0.2, 2.1, -2.6], [0.35, 2.7, -2.5], 0.0, 1.0),
        # Rising glowing ash/paper embers
        track(box("ember-1", (-0.6, 2.4, -2.3), (0.22, 0.22, 0.06), "#fb923c"), "position", [-0.6, 2.0, -2.3], [-1.2, 6.2, -2.1], 0.0, 1.0),
        track(box("ember-2", (0.9, 2.8, -2.6), (0.24, 0.18, 0.06), "#fde047"), "position", [0.9, 2.2, -2.6], [1.5, 6.8, -2.4], 0.0, 1.0),
        track(box("ember-3", (0.0, 3.0, -2.2), (0.20, 0.24, 0.06), "#fed7aa"), "position", [0.0, 2.4, -2.2], [-0.4, 7.0, -1.9], 0.0, 1.0),
    ])
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_snowy_forest(extra_nodes=None) -> list[dict]:
    nodes = [
        box("snow-ground", (0, -0.2, -4), (48, 0.4, 48), "#eef4fa"),
        box("snow-drift1", (-4.2, 0.15, -3.5), (6.5, 0.35, 4.5), "#e2ecf5"),
        box("snow-drift2", (4.5, 0.18, -5.0), (7.0, 0.40, 5.0), "#f8fafc"),
    ]
    spots = [
        (-5.2, -3.0, 15.0), (5.0, -3.2, 14.5), (-3.2, -7.8, 16.0), (3.5, -8.2, 15.5),
        (-7.2, -10.5, 16.0), (0.2, -12.5, 16.5), (7.0, -11.0, 15.5),
    ]
    for i, (tx, tz, th) in enumerate(spots):
        nodes.append(pine_tree(f"sp-{i}", (tx, 0, tz), h=th, snow=True))
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_airport_customs(extra_nodes=None) -> list[dict]:
    nodes = [
        box("air-floor", (0, -0.15, -1), (26, 0.3, 22), "#d6cfc2"),
        box("air-back", (0, 5.2, -6.2), (24, 11.0, 0.4), "#9e8e78"),
        box("air-win", (0, 6.0, -5.94), (10.5, 3.4, 0.08), "#bae6fd"),
        # Customs booth counter
        box("booth-base", (0.2, 1.25, -1.5), (4.6, 2.5, 1.6), "#4b3828"),
        box("booth-top", (0.2, 2.58, -1.5), (4.9, 0.16, 1.85), "#785a40"),
        box("booth-glass-l", (-1.9, 3.9, -1.5), (0.14, 2.6, 1.4), "#334155"),
        box("booth-glass-r", (2.3, 3.9, -1.5), (0.14, 2.6, 1.4), "#334155"),
        box("booth-roof", (0.2, 5.25, -1.5), (4.8, 0.24, 1.8), "#334155"),
        sign("customs-sign", "PASSPORT CONTROL", (0.2, 5.85, -1.35), (3.6, 0.78, 0.12),
             subtext="TEHRAN AIRPORT", bg="#1e3a5f", border="#fbbf24"),
        # Suitcases on floor
        box("case-1", (-2.6, 0.55, 0.6), (1.3, 1.1, 0.55), "#7c4a26"),
        box("case-2", (-2.6, 1.16, 0.6), (0.45, 0.14, 0.14), "#3f2614"),
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


def set_allied_tent(extra_nodes=None, dawn_glow=False) -> list[dict]:
    wall_col = "#646c4c" if not dawn_glow else "#7c7b52"
    sky_col = "#fde68a" if dawn_glow else "#e0f2fe"
    nodes = [
        box("tent-ground", (0, -0.15, -1), (28, 0.3, 24), "#786e58"),
        # Sloped canvas walls left/right + open dawn back flap
        box("tent-l", (-5.4, 4.2, -1), (0.35, 8.6, 16), wall_col, rotation=[0, 0, -0.12]),
        box("tent-r", (5.4, 4.2, -1), (0.35, 8.6, 16), wall_col, rotation=[0, 0, 0.12]),
        box("tent-roof-l", (-2.8, 8.2, -1), (6.0, 0.28, 16), "#52593e", rotation=[0, 0, 0.28]),
        box("tent-roof-r", (2.8, 8.2, -1), (6.0, 0.28, 16), "#52593e", rotation=[0, 0, -0.28]),
        # Open sunlit tent backdrop
        box("tent-sky", (0, 5.2, -8.5), (18, 11.0, 0.2), sky_col),
        box("tent-flap-l", (-3.9, 4.2, -5.8), (3.4, 8.4, 0.2), "#585f42"),
        box("tent-flap-r", (3.9, 4.2, -5.8), (3.4, 8.4, 0.2), "#585f42"),
        # Registration table
        wooden_desk("allied-desk", (0, 0, -1.0), w=4.4, d=1.7, color="#7d6648"),
        sign("relief-sign", "ALLIED RELIEF", (0, 7.25, -5.5), (4.2, 0.82, 0.1),
             subtext="LIBERATION REGISTRY", bg="#365314", border="#fde047"),
    ]
    if extra_nodes:
        nodes.extend(extra_nodes)
    return nodes


# ---------------------------------------------------------------------------
# Consistent Cast Builders (all robloxHead=True, neutral uniforms, zero insignia)
# ---------------------------------------------------------------------------

def actor_gilles(pos=(0, 0, 0), rot=0.0, anim="idle", face="serious", outfit="prisoner", **kw) -> dict:
    if outfit == "chef":
        style = {"role": "chef", "color": "#e5e7eb", "pants": "#2f3238"}
    elif outfit == "clean":
        style = {"role": "clerk", "color": "#b5a080", "pants": "#2e3640"}
    elif outfit == "jacob_swap":
        style = {"role": "prisoner", "color": "#7b756a", "pants": "#33312e"}
    else:  # prisoner worn coat
        style = {"role": "prisoner", "color": "#695c4b", "pants": "#2c2926"}
    d = {
        "id": "gilles",
        "robloxHead": True,
        "skin": "#deb18a",
        "hair": "#211815",
        "hairStyle": "short",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "animation": anim,
        **style,
    }
    d.update(kw)
    return d


def actor_koch(pos=(0, 0, 0), rot=0.0, anim="idle", face="serious", outfit="officer", **kw) -> dict:
    if outfit == "kitchen":
        style = {"role": "commander", "color": "#e2e8f0", "pants": "#262f36"}
    elif outfit == "civilian":
        # Charcoal overcoat + warm tan fedora-style cap (no insignia)
        style = {"role": "traveler", "color": "#334155", "pants": "#1e293b", "capColor": "#b4813c"}
    else:
        # Neutral dark slate-grey uniform — strictly zero Nazi/SS insignia
        style = {"role": "commander", "color": "#3c4850", "pants": "#252e35"}
    d = {
        "id": "koch",
        "robloxHead": True,
        "skin": "#e6bfa0",
        "hair": "#4b3b2f",
        "hairStyle": "short",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "scale": 1.05,
        "animation": anim,
        **style,
    }
    d.update(kw)
    return d


def actor_max(pos=(0, 0, 0), rot=0.0, anim="idle", face="angry", **kw) -> dict:
    d = {
        "id": "max",
        "role": "security",
        "robloxHead": True,
        "color": "#36443f",
        "pants": "#222927",
        "skin": "#e0b896",
        "hair": "#2b241e",
        "hairStyle": "short",
        "capColor": "#2a3531",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "animation": anim,
    }
    d.update(kw)
    return d


def actor_elsa(pos=(0, 0, 0), rot=0.0, anim="idle", face="angry", **kw) -> dict:
    d = {
        "id": "elsa",
        "role": "clerk",
        "robloxHead": True,
        "color": "#4c5f75",
        "pants": "#263140",
        "skin": "#ecc7aa",
        "hair": "#5a3d28",
        "hairStyle": "bun",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "scale": 0.95,
        "animation": anim,
    }
    d.update(kw)
    return d


def actor_marco(pos=(0, 0, 0), rot=0.0, anim="idle", face="serious", **kw) -> dict:
    d = {
        "id": "marco",
        "role": "prisoner",
        "robloxHead": True,
        "color": "#5c493b",
        "pants": "#2b2724",
        "skin": "#d9ab84",
        "hair": "#1f1916",
        "hairStyle": "short",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "animation": anim,
    }
    d.update(kw)
    return d


def actor_jacob(pos=(0, 0, 0), rot=0.0, anim="idle", face="remorseful", outfit="prisoner", **kw) -> dict:
    col = "#b5a080" if outfit == "clean_swap" else "#7b756a"
    d = {
        "id": "jacob",
        "role": "prisoner",
        "robloxHead": True,
        "color": col,
        "pants": "#33312e",
        "skin": "#e5bfa0",
        "hair": "#3a2d24",
        "hairStyle": "short",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "scale": 0.90,
        "animation": anim,
    }
    d.update(kw)
    return d


def actor_guard(id_: str, pos=(0, 0, 0), rot=0.0, anim="idle", face="serious", **kw) -> dict:
    d = {
        "id": id_,
        "role": "sentry",
        "robloxHead": True,
        "color": "#43524d",
        "pants": "#2b3532",
        "skin": "#e3be9e",
        "hair": "#332922",
        "hairStyle": "short",
        "capColor": "#2f3b37",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "animation": anim,
    }
    d.update(kw)
    return d


def actor_prisoner(id_: str, pos=(0, 0, 0), rot=0.0, anim="idle", face="remorseful", color="#524b44", skin="#d8ad88", **kw) -> dict:
    d = {
        "id": id_,
        "role": "prisoner",
        "robloxHead": True,
        "color": color,
        "pants": "#2b2927",
        "skin": skin,
        "hair": "#241d19",
        "hairStyle": "short",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "animation": anim,
    }
    d.update(kw)
    return d


def actor_allied_officer(pos=(0, 0, 0), rot=0.0, anim="inspect", face="serious", **kw) -> dict:
    d = {
        "id": "allied",
        "role": "allied_officer",
        "robloxHead": True,
        "color": "#6d6844",
        "pants": "#4c4930",
        "skin": "#eac3a2",
        "hair": "#cbd5e1",
        "hairStyle": "short",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "animation": anim,
    }
    d.update(kw)
    return d


def actor_customs(id_: str, pos=(0, 0, 0), rot=0.0, anim="inspect", face="serious", **kw) -> dict:
    d = {
        "id": id_,
        "role": "inspector",
        "robloxHead": True,
        "color": "#2f455c",
        "pants": "#1e2e40",
        "skin": "#c68d66",
        "hair": "#1c1917",
        "hairStyle": "short",
        "capColor": "#1e3145",
        "face": face,
        "position": list(pos),
        "rotation": rot,
        "animation": anim,
    }
    d.update(kw)
    return d


# ---------------------------------------------------------------------------
# Scene builder helper
# ---------------------------------------------------------------------------

def make_scene(
    start: float,
    end: float,
    nodes: list[dict],
    actors: list[dict],
    cam_pos,
    cam_tgt,
    cam_end=None,
    tgt_end=None,
    fov=44,
    bg="#5b7d87",
    bg_strength=0.48,
    sun_energy=2.5,
    sun_color="#fff2db",
    fill_energy=0.85,
    rim_energy=480.0,
    handheld=False,
    shake=0.0,
    label="",
) -> dict:
    sc = {
        "start": round(start, 3),
        "duration": round(end - start, 3),
        "label": label,
        "environment": "story",
        "camera": "medium_follow",
        "cameraPosition": list(cam_pos),
        "cameraTarget": list(cam_tgt),
        "fov": fov,
        "background": bg,
        "bgStrength": bg_strength,
        "sunEnergy": sun_energy,
        "sunColor": sun_color,
        "fillEnergy": fill_energy,
        "rimEnergy": rim_energy,
        "handheld": handheld,
        "shake": shake,
        "sfx": "none",
        "actors": actors,
        "props": [{"type": "story_stage", "nodes": nodes}],
    }
    if cam_end is not None:
        sc["cameraEndPosition"] = list(cam_end)
    if tgt_end is not None:
        sc["cameraEndTarget"] = list(tgt_end)
    return sc


def build_scenes() -> list[dict]:
    # Lighting presets
    L_FOREST = dict(bg="#638b96", bg_strength=0.58, sun_energy=2.8, sun_color="#e2f1ff", fill_energy=1.10, rim_energy=540)
    L_TRUCK = dict(bg="#3b2c20", bg_strength=0.52, sun_energy=2.5, sun_color="#ffe2ad", fill_energy=1.35, rim_energy=480)
    L_OFFICE = dict(bg="#c8d6e0", bg_strength=0.52, sun_energy=2.9, sun_color="#fff3dc", fill_energy=1.10, rim_energy=500)
    L_KITCHEN = dict(bg="#dce6ee", bg_strength=0.58, sun_energy=3.0, sun_color="#f8fafc", fill_energy=1.20, rim_energy=520)
    L_BARRACKS = dict(bg="#27364d", bg_strength=0.48, sun_energy=2.25, sun_color="#c9e0ff", fill_energy=1.20, rim_energy=480)
    L_BANQUET = dict(bg="#452e20", bg_strength=0.45, sun_energy=2.6, sun_color="#ffe4b5", fill_energy=1.10, rim_energy=500)
    L_QUARRY = dict(bg="#949da6", bg_strength=0.58, sun_energy=2.6, sun_color="#eef2f6", fill_energy=1.10, rim_energy=480)
    L_INFIRM = dict(bg="#e0f2fe", bg_strength=0.62, sun_energy=3.1, sun_color="#ffffff", fill_energy=1.20, rim_energy=560)
    L_YARD = dict(bg="#8fa1b0", bg_strength=0.56, sun_energy=2.6, sun_color="#f1f5f9", fill_energy=1.05, rim_energy=480)
    L_FIRE = dict(bg="#361f18", bg_strength=0.42, sun_energy=2.4, sun_color="#ffb570", fill_energy=0.95, rim_energy=540)
    L_SNOW = dict(bg="#b3cfe6", bg_strength=0.65, sun_energy=2.8, sun_color="#f0f8ff", fill_energy=1.20, rim_energy=540)
    L_AIRPORT = dict(bg="#b8c9d9", bg_strength=0.55, sun_energy=2.8, sun_color="#fff1d6", fill_energy=1.10, rim_energy=500)
    L_TENT = dict(bg="#cfe4f0", bg_strength=0.58, sun_energy=2.9, sun_color="#fff2cf", fill_energy=1.15, rim_energy=520)
    L_DAWN = dict(bg="#f5b969", bg_strength=0.75, sun_energy=3.4, sun_color="#ffda8f", fill_energy=1.30, rim_energy=660)

    scenes: list[dict] = []

    # =========================================================================
    # ACT 1: THE FOREST & THE LIE (0.00 - 116.24)
    # =========================================================================

    # 1. 0.00 - 8.16: Hook - Gilles in misty forest holding the Persian book
    bk1 = track(persian_book("hook-book", (0.55, 2.75, 0.72), rot=(0.3, -0.2, 0.1)), "position", [0.55, 2.65, 0.72], [0.55, 2.95, 0.80], 0.1, 0.9)
    scenes.append(make_scene(
        0.00, 8.16,
        set_forest_clearing([bk1]),
        [actor_gilles((0.0, 0, 0.2), rot=0.08, anim="speak", face="serious",
                      hand_targets={"right": [0.65, 2.85, 0.76], "left": [-0.30, 2.75, 0.65]})],
        cam_pos=[0.3, 4.3, 8.2], cam_end=[0.1, 4.4, 6.8],
        cam_tgt=[0.0, 3.8, 0.2], tgt_end=[0.0, 4.0, 0.2],
        fov=40, handheld=True, label="hook_forest_gilles", **L_FOREST,
    ))

    # 2. 8.16 - 15.44: Playing dead early in the forest clearing; guards spot him
    scenes.append(make_scene(
        8.16, 15.44,
        set_forest_clearing(),
        [
            actor_gilles((-0.4, 0, 0.4), rot=0.2, anim="story_trip", face="panicked"),
            actor_guard("g1", (-2.6, 0, -1.6), rot=0.55, anim="walk", face="serious",
                        motion={"from": [-3.0, 0, -2.5], "to": [-1.8, 0, -0.5], "seconds": 5.0}),
            actor_guard("g2", (2.4, 0, -1.4), rot=-0.55, anim="point", face="angry",
                        motion={"from": [2.8, 0, -2.2], "to": [1.7, 0, -0.4], "seconds": 5.0}),
        ],
        cam_pos=[0.0, 4.5, 11.8], cam_end=[0.4, 4.1, 10.0],
        cam_tgt=[0.0, 2.4, 0.0], fov=45, handheld=True, label="forest_playing_dead", **L_FOREST,
    ))

    # 3. 15.44 - 20.24: Desperate lie — "I'm not Jewish, I'm Persian!"
    scenes.append(make_scene(
        15.44, 20.24,
        set_forest_clearing(),
        [
            actor_gilles((-0.1, 0, 0.6), rot=0.1, anim="panic", face="panicked"),
            actor_guard("g1", (-2.0, 0, -0.6), rot=0.85, anim="point", face="angry"),
            actor_guard("g2", (2.0, 0, -0.6), rot=-0.85, anim="inspect", face="serious"),
        ],
        cam_pos=[0.2, 3.6, 8.8], cam_end=[0.0, 4.0, 7.6],
        cam_tgt=[0.0, 3.5, 0.4], fov=42, shake=0.18, label="forest_desperate_lie", **L_FOREST,
    ))

    # 4. 20.24 - 27.52: Pulling out the ornate Persian book; guards pause
    bk4 = track(persian_book("forest-book", (0.1, 2.2, 1.15), rot=(0.45, 0, 0)),
                "position", [0.1, 2.0, 0.9], [0.1, 3.45, 1.35], 0.08, 0.55)
    scenes.append(make_scene(
        20.24, 27.52,
        set_forest_clearing([bk4]),
        [
            actor_gilles((0.0, 0, 0.5), rot=0.0, anim="offer", face="shocked",
                         hand_targets={
                             "left": {"from": [-0.35, 2.0, 0.9], "to": [-0.35, 3.45, 1.35], "start": 0.08, "end": 0.55},
                             "right": {"from": [0.45, 2.0, 0.9], "to": [0.45, 3.45, 1.35], "start": 0.08, "end": 0.55},
                         }),
            actor_guard("g1", (-2.1, 0, -0.4), rot=0.9, anim="inspect", face="shocked"),
            actor_guard("g2", (2.1, 0, -0.4), rot=-0.9, anim="inspect", face="shocked"),
        ],
        cam_pos=[0.3, 4.3, 12.2], cam_end=[-0.1, 4.3, 10.6],
        cam_tgt=[0.0, 3.5, 0.2], fov=45, label="forest_shows_book", **L_FOREST,
    ))

    # 5. 27.52 - 33.68: Commander Koch & the 10-cans-of-meat reward
    rew_sign = sign("reward-sign", "REWARD: 10 CANS", (0.6, 6.45, -4.6), (3.4, 0.85, 0.1),
                    subtext="FIND A PERSIAN", bg="#7f1d1d", border="#fde047")
    scenes.append(make_scene(
        27.52, 33.68,
        set_koch_office([rew_sign, meat_can("desk-can1", (0.8, 2.36, -0.9)), meat_can("desk-can2", (1.35, 2.36, -1.0))], reward_cans=True),
        [actor_koch((-0.7, 0, -2.5), rot=0.25, anim="inspect", face="serious")],
        cam_pos=[0.8, 4.5, 10.0], cam_end=[0.3, 4.4, 8.8],
        cam_tgt=[0.3, 3.9, -2.4], fov=44, label="koch_reward_cans", **L_OFFICE,
    ))

    # 6. 33.68 - 38.08: Soldiers bring Gilles before Koch ("Du heißt Reza?")
    scenes.append(make_scene(
        33.68, 38.08,
        set_koch_office([persian_book("off-bk6", (0.2, 2.46, -1.0), rot=(0, 0.3, 0))]),
        [
            actor_koch((-0.2, 0, -2.5), rot=0.05, anim="speak", face="serious"),
            actor_gilles((-0.4, 0, 1.3), rot=2.95, anim="walk", face="panicked",
                         motion={"from": [-1.2, 0, 2.8], "to": [-0.2, 0, 1.1], "seconds": 2.6}),
            actor_guard("g1", (1.6, 0, 1.6), rot=-2.6, anim="point", face="serious"),
        ],
        cam_pos=[2.6, 4.7, 10.8], cam_end=[1.8, 4.5, 9.6],
        cam_tgt=[0.0, 3.5, -0.5], fov=45, label="brought_before_koch", **L_OFFICE,
    ))

    # 7. 38.08 - 47.12: Flashback — Prisoner transport truck, trading book for half a loaf of bread
    tr_book = track(persian_book("tr-book", (-1.0, 2.85, 0.2), rot=(0.2, 0.2, 0)),
                    "position", [-1.0, 2.85, 0.2], [0.75, 2.85, 0.2], 0.20, 0.72)
    tr_bread = track(bread_loaf("tr-bread", (0.85, 2.65, 0.55), half=True),
                     "position", [0.85, 2.65, 0.55], [-0.95, 2.65, 0.55], 0.20, 0.72)
    scenes.append(make_scene(
        38.08, 47.12,
        set_transport_truck([tr_book, tr_bread]),
        [
            actor_prisoner("p-owner", (-1.45, 0, 0.0), rot=1.05, anim="story_sit", face="remorseful",
                           hand_targets={"right": {"from": [-0.95, 2.85, 0.2], "to": [0.1, 2.85, 0.2], "start": 0.20, "end": 0.60}}),
            actor_gilles((1.40, 0, 0.1), rot=-1.05, anim="story_sit", face="serious",
                         hand_targets={"left": {"from": [0.80, 2.75, 0.5], "to": [-0.15, 2.75, 0.5], "start": 0.20, "end": 0.60}}),
        ],
        cam_pos=[0.0, 3.8, 9.4], cam_end=[0.0, 3.7, 8.2],
        cam_tgt=[0.0, 3.0, 0.1], fov=46, handheld=True, label="transport_trade_bread", **L_TRUCK,
    ))

    # 8. 47.12 - 51.36: Title page written "REZA"
    reza_card = sign("reza-page-card", "REZA", (0.0, 3.35, -0.85), (2.4, 1.15, 0.08),
                     subtext="PERSIAN MYTHS", bg="#7f1d1d", border="#fde047", rotation=[-0.45, 0, 0])
    scenes.append(make_scene(
        47.12, 51.36,
        set_koch_office([persian_book("open-reza", (0.0, 2.38, -0.9), open_page=True), reza_card]),
        [
            actor_koch((-1.15, 0, -2.5), rot=0.35, anim="point", face="serious"),
            actor_gilles((1.45, 0, -2.2), rot=-0.45, anim="chill_nod", face="serious"),
        ],
        cam_pos=[0.0, 4.7, 7.6], cam_end=[0.0, 4.5, 6.2],
        cam_tgt=[0.0, 3.5, -1.1], fov=42, label="title_page_reza", **L_OFFICE,
    ))

    # 9. 51.36 - 64.24: "Baba" — the only Persian word Gilles knew
    word_baba = sign("w-baba", "BABA = FATHER", (0.0, 6.45, -4.6), (4.2, 0.9, 0.1),
                     subtext="THE ONLY WORD HE KNEW", bg="#1e3a5f", border="#fbbf24")
    scenes.append(make_scene(
        51.36, 64.24,
        set_koch_office([persian_book("bk9", (-0.3, 2.46, -1.0)), word_baba]),
        [
            actor_koch((-1.25, 0, -2.35), rot=0.45, anim="point", face="serious"),
            actor_gilles((1.25, 0, 0.55), rot=-0.55, anim="speak", face="serious"),
        ],
        cam_pos=[0.2, 4.4, 8.8], cam_end=[-0.1, 4.4, 7.6],
        cam_tgt=[0.0, 3.8, -0.9], fov=42, label="first_word_baba", **L_OFFICE,
    ))

    # 10. 64.24 - 77.60: "How do you say mother?" — Mind goes blank, invents a word
    scenes.append(make_scene(
        64.24, 77.60,
        set_koch_office([persian_book("bk10", (-0.3, 2.46, -1.0))]),
        [
            actor_koch((-1.35, 0, -2.35), rot=0.55, anim="point", face="angry"),
            actor_gilles((1.15, 0, 0.65), rot=-0.45, anim="shiver", face="panicked"),
        ],
        cam_pos=[0.9, 4.6, 7.6], cam_end=[1.05, 4.6, 6.2],
        cam_tgt=[0.9, 4.3, 0.4], fov=38, handheld=True, label="mother_blank_mind", **L_OFFICE,
    ))

    # 11. 77.60 - 87.12: Koch slides book across desk — "Read aloud!" — Gilles claims illiteracy
    bk11 = track(persian_book("bk11", (-0.2, 2.46, -1.6)), "position", [-0.2, 2.46, -1.6], [0.2, 2.46, -0.45], 0.12, 0.55)
    scenes.append(make_scene(
        77.60, 87.12,
        set_koch_office([bk11]),
        [
            actor_koch((-0.9, 0, -2.4), rot=0.3, anim="offer", face="angry",
                       hand_targets={"right": {"from": [-0.2, 2.55, -1.6], "to": [0.2, 2.55, -0.55], "start": 0.12, "end": 0.55}}),
            actor_gilles((1.05, 0, 0.85), rot=-0.4, anim="refuse", face="panicked"),
        ],
        cam_pos=[1.8, 4.5, 8.6], cam_end=[1.0, 4.4, 7.8],
        cam_tgt=[0.1, 3.6, -0.6], fov=43, label="illiterate_bluff", **L_OFFICE,
    ))

    # 12. 87.12 - 106.08: Gilles improvises fake Persian; Koch smiles, completely fooled!
    scenes.append(make_scene(
        87.12, 106.08,
        set_koch_office([persian_book("bk12", (0.2, 2.46, -0.7))]),
        [
            actor_gilles((1.15, 0, 0.75), rot=-0.50, anim="speak", face="serious"),
            actor_koch((-1.15, 0, -2.35), rot=0.45, anim="chill_nod", face="happy"),
        ],
        cam_pos=[-0.4, 4.5, 8.4], cam_end=[-0.9, 4.5, 7.0],
        cam_tgt=[-0.3, 4.0, -1.2], fov=41, label="koch_fooled_smile", **L_OFFICE,
    ))

    # 13. 106.08 - 116.24: Assigned to camp kitchen + daily evening lessons
    scenes.append(make_scene(
        106.08, 116.24,
        set_camp_kitchen(),
        [
            actor_gilles((-0.7, 0, -1.6), rot=0.15, anim="inspect", face="serious", outfit="chef"),
            actor_koch((1.55, 0, 1.4), rot=-0.75, anim="point", face="serious"),
        ],
        cam_pos=[0.4, 4.5, 9.6], cam_end=[0.0, 4.4, 8.4],
        cam_tgt=[0.2, 3.6, -0.4], fov=44, label="assigned_camp_kitchen", **L_KITCHEN,
    ))

    # =========================================================================
    # ACT 2: FOUR WORDS A DAY & ELSA/MAX'S RIVALRY (116.24 - 246.72)
    # =========================================================================

    # 14. 116.24 - 134.56: Koch's plan — 4 words a day, restaurant in Tehran after the war
    plan_sign = sign("plan-sign", "4 WORDS / DAY", (0.0, 6.45, -4.6), (4.4, 0.95, 0.1),
                     subtext="2,000 WORDS IN 2 YEARS", bg="#1e293b", border="#38bdf8")
    scenes.append(make_scene(
        116.24, 134.56,
        set_koch_office([archive_ledger("koch-nb14", (-0.2, 2.38, -1.1)), plan_sign]),
        [
            actor_koch((-0.5, 0, -2.35), rot=0.15, anim="type", face="roblox_smile"),
            actor_gilles((1.45, 0, 0.75), rot=-0.65, anim="idle", face="shocked"),
        ],
        cam_pos=[-0.6, 4.5, 8.6], cam_end=[-0.2, 4.4, 7.4],
        cam_tgt=[-0.1, 3.9, -1.2], fov=42, label="four_words_a_day", **L_OFFICE,
    ))

    # 15. 134.56 - 154.24: Gilles panicked — Koch can forget, Gilles can NEVER make one mistake
    scenes.append(make_scene(
        134.56, 154.24,
        set_koch_office([archive_ledger("koch-nb15", (-0.2, 2.38, -1.1))]),
        [
            actor_gilles((0.35, 0, 0.75), rot=-0.20, anim="shiver", face="panicked"),
            actor_koch((-1.35, 0, -2.4), rot=0.45, anim="inspect", face="serious"),
        ],
        cam_pos=[0.5, 4.6, 7.2], cam_end=[0.4, 4.65, 5.8],
        cam_tgt=[0.35, 4.35, 0.75], fov=38, handheld=True, label="gilles_cannot_mistake", **L_OFFICE,
    ))

    # 16. 154.24 - 174.08: Naming objects around the room & the terrifying "Schwein/Pig" test
    pig_sign = sign("pig-sign", "WHAT IS 'PIG'?", (0.0, 6.45, -4.6), (4.2, 0.90, 0.1),
                    subtext="ONE HESITATION = DEATH", bg="#7f1d1d", border="#fbbf24")
    scenes.append(make_scene(
        154.24, 174.08,
        set_koch_office([archive_ledger("nb16", (-0.4, 2.38, -1.1)), bread_loaf("obj-bread", (1.2, 2.38, -0.8), half=True), pig_sign]),
        [
            actor_koch((-1.15, 0, -2.35), rot=0.40, anim="point", face="angry"),
            actor_gilles((1.15, 0, 0.65), rot=-0.50, anim="speak", face="shocked"),
        ],
        cam_pos=[0.2, 4.4, 8.6], cam_end=[0.0, 4.4, 7.3],
        cam_tgt=[0.0, 3.8, -0.8], fov=42, shake=0.10, label="naming_objects_schwein", **L_OFFICE,
    ))

    # 17. 174.08 - 185.76: Late night memorizing on the wooden bunk plank
    scenes.append(make_scene(
        174.08, 185.76,
        set_barracks_bunks(),
        [
            actor_gilles((0.0, 0.85, -1.75), rot=0.0, anim="story_sit", face="panicked",
                         hand_targets={"right": {"from": [0.2, 1.75, -1.2], "to": [0.7, 1.75, -1.2], "start": 0.1, "end": 0.9}}),
        ],
        cam_pos=[0.3, 4.2, 6.8], cam_end=[0.0, 4.3, 5.4],
        cam_tgt=[0.0, 3.8, -1.6], fov=40, handheld=True, label="midnight_memorizing_bunk", **L_BARRACKS,
    ))

    # 18. 185.76 - 198.48: Koch scolds Elsa for messy handwriting, fires her, hands ledger to Gilles
    led18 = track(archive_ledger("led18", (-0.8, 2.40, -1.1)), "position", [-0.8, 2.40, -1.1], [1.1, 2.55, 0.25], 0.45, 0.88)
    scenes.append(make_scene(
        185.76, 198.48,
        set_koch_office([led18]),
        [
            actor_koch((-0.2, 0, -2.4), rot=0.1, anim="point", face="angry"),
            actor_elsa((-1.65, 0, 0.7), rot=0.65, anim="apologize", face="angry"),
            actor_gilles((1.45, 0, 0.75), rot=-0.55, anim="chill_nod", face="serious"),
        ],
        cam_pos=[0.0, 4.6, 9.8], cam_end=[0.3, 4.5, 8.6],
        cam_tgt=[0.0, 3.6, -0.5], fov=45, label="elsa_fired_gilles_clerk", **L_OFFICE,
    ))

    # 19. 198.48 - 210.24: Infuriated Elsa vents to Max in the camp yard
    scenes.append(make_scene(
        198.48, 210.24,
        set_camp_yard(),
        [
            actor_elsa((-1.15, 0, 0.4), rot=0.95, anim="point", face="angry"),
            actor_max((1.15, 0, 0.4), rot=-0.95, anim="speak", face="angry",
                      motion={"from": [1.15, 0, 0.4], "to": [1.6, 0, -0.8], "delay": 7.5, "seconds": 3.5}),
        ],
        cam_pos=[0.0, 4.4, 9.2], cam_end=[0.2, 4.4, 8.0],
        cam_tgt=[0.0, 3.7, 0.2], fov=43, label="elsa_and_max_plot", **L_YARD,
    ))

    # 20. 210.24 - 225.28: Max reports Reza to Koch — Koch dismisses him, but suspicion takes root
    scenes.append(make_scene(
        210.24, 225.28,
        set_koch_office(),
        [
            actor_max((1.15, 0, 0.75), rot=-0.65, anim="point", face="angry",
                      motion={"from": [1.15, 0, 0.75], "to": [3.2, 0, 1.8], "delay": 9.5, "seconds": 3.5}),
            actor_koch((-0.7, 0, -2.35), rot=0.30, anim="refuse", face="angry"),
        ],
        cam_pos=[-0.4, 4.5, 8.8], cam_end=[-0.7, 4.5, 7.2],
        cam_tgt=[-0.3, 3.9, -1.2], fov=42, label="max_reports_suspicion", **L_OFFICE,
    ))

    # 21. 225.28 - 246.72: The 40-Word Ultimatum — no writing tools, memorize 40 words by tonight!
    slip21 = track(sign("slip-40", "40 WORDS", (0.0, 2.55, -1.4), (1.8, 1.0, 0.08),
                        subtext="BY TONIGHT", bg="#7f1d1d", border="#fde047", rotation=[-1.2, 0, 0]),
                   "position", [0.0, 2.55, -1.4], [0.85, 3.05, 0.15], 0.18, 0.65)
    wall40 = sign("wall-40", "40 NEW WORDS", (0.0, 6.45, -4.6), (4.4, 0.95, 0.1),
                  subtext="NO PEN. NO PAPER.", bg="#7f1d1d", border="#fde047")
    scenes.append(make_scene(
        225.28, 246.72,
        set_koch_office([slip21, wall40]),
        [
            actor_koch((-1.0, 0, -2.35), rot=0.35, anim="point", face="angry"),
            actor_gilles((1.05, 0, 0.75), rot=-0.45, anim="shiver", face="panicked",
                         hand_targets={"left": [0.85, 3.05, 0.15]}),
        ],
        cam_pos=[0.3, 4.5, 8.6], cam_end=[0.7, 4.5, 7.0],
        cam_tgt=[0.3, 3.8, -0.4], fov=42, handheld=True, label="forty_word_ultimatum", **L_OFFICE,
    ))

    # =========================================================================
    # ACT 3: THE BREAKTHROUGH — THE ROSTER OF NAMES (246.72 - 329.44)
    # =========================================================================

    # 22. 246.72 - 260.32: Koch drops the prisoner roster; Gilles starts copying names
    ros22 = track(archive_ledger("roster-22", (0.0, 3.3, -1.0)), "position", [0.0, 3.3, -1.0], [0.0, 2.38, -1.0], 0.05, 0.25)
    scenes.append(make_scene(
        246.72, 260.32,
        set_koch_office([ros22]),
        [
            actor_gilles((0.0, 0, -2.35), rot=0.0, anim="type", face="serious"),
            actor_koch((2.0, 0, 0.8), rot=-0.85, anim="inspect", face="serious"),
        ],
        cam_pos=[0.0, 4.6, 8.4], cam_end=[0.0, 4.4, 6.8],
        cam_tgt=[0.0, 3.6, -1.4], fov=41, label="copying_prisoner_roster", **L_OFFICE,
    ))

    # 23. 260.32 - 280.96: EUREKA! Turning prisoner names into mountains, rivers, trees & skies!
    c1 = track(sign("e-mtn", "MOUNTAIN", (-1.35, 5.5, -3.5), (2.1, 0.78, 0.1), subtext="FROM A NAME", bg="#1e3a5f", border="#fde047"),
               "position", [-1.35, 4.9, -3.5], [-1.35, 5.75, -3.5], 0.12, 0.45)
    c2 = track(sign("e-riv", "RIVER", (1.35, 5.5, -3.5), (2.1, 0.78, 0.1), subtext="FROM A NAME", bg="#0f4c5c", border="#38bdf8"),
               "position", [1.35, 4.9, -3.5], [1.35, 5.75, -3.5], 0.28, 0.60)
    c3 = track(sign("e-sky", "TREE & SKY", (0.0, 6.8, -3.5), (3.1, 0.85, 0.1), subtext="EVERY SYLLABLE LIVES", bg="#14532d", border="#86efac"),
               "position", [0.0, 6.3, -3.5], [0.0, 7.05, -3.5], 0.45, 0.80)
    scenes.append(make_scene(
        260.32, 280.96,
        set_koch_office([archive_ledger("roster-23", (0.0, 2.38, -1.0)), c1, c2, c3]),
        [actor_gilles((0.0, 0, -2.3), rot=0.0, anim="speak", face="shocked")],
        cam_pos=[0.0, 4.6, 10.2], cam_end=[0.0, 4.8, 9.0],
        cam_tgt=[0.0, 4.5, -2.2], fov=45, sun_energy=3.3, sun_color="#ffefc2",
        bg="#d9e7f0", bg_strength=0.58, fill_energy=1.15, rim_energy=600, label="eureka_names_to_words",
    ))

    # 24. 280.96 - 294.48: Passing Koch's pop quiz by sneaking glances at the open roster!
    scenes.append(make_scene(
        280.96, 294.48,
        set_koch_office([archive_ledger("roster-24", (0.85, 2.38, -0.85)), archive_ledger("nb-24", (-1.1, 2.38, -1.1))]),
        [
            actor_koch((-1.15, 0, -2.35), rot=0.45, anim="inspect", face="serious"),
            actor_gilles((1.10, 0, 0.65), rot=-0.45, anim="speak", face="roblox_chill", lookAtX=-0.18),
        ],
        cam_pos=[0.2, 4.4, 8.6], cam_end=[0.4, 4.4, 7.4],
        cam_tgt=[0.1, 3.8, -0.8], fov=42, label="passing_forty_word_quiz", **L_OFFICE,
    ))

    # 25. 294.48 - 314.64: Memory Palace in the kitchen — ladling soup and gazing into compatriots' eyes
    ladle = track(group("ladle", [
        cyl("ladle-h", (0, 0.5, 0), 0.10, 1.2, "#94a3b8"),
        cyl("ladle-cup", (0, -0.1, 0), 0.36, 0.24, "#cbd5e1"),
    ], (-0.6, 3.2, -0.2)), "position", [-0.9, 3.4, -0.2], [0.3, 3.1, 0.1], 0.15, 0.75)
    scenes.append(make_scene(
        294.48, 314.64,
        set_camp_kitchen([ladle]),
        [
            actor_gilles((-0.4, 0, -1.6), rot=0.12, anim="speak", face="remorseful", outfit="chef",
                         hand_targets={"right": {"from": [-0.9, 3.5, -0.2], "to": [0.3, 3.2, 0.1], "start": 0.15, "end": 0.75}}),
            actor_prisoner("p-line1", (0.5, 0, 1.35), rot=2.95, anim="idle", face="remorseful"),
            actor_prisoner("p-line2", (2.3, 0, 1.75), rot=-2.6, anim="idle", face="serious", color="#48423d"),
        ],
        cam_pos=[-1.6, 4.5, 8.8], cam_end=[-0.6, 4.4, 7.4],
        cam_tgt=[0.0, 3.8, -0.4], fov=42, label="memory_palace_kitchen", **L_KITCHEN,
    ))

    # 26. 314.64 - 329.44: Six months later — 570 words mastered!
    s570 = sign("s-570", "570 WORDS", (0.0, 6.45, -4.6), (4.2, 0.95, 0.1),
                subtext="6 MONTHS LATER", bg="#14532d", border="#fde047")
    scenes.append(make_scene(
        314.64, 329.44,
        set_koch_office([archive_ledger("nb-570", (-0.3, 2.38, -1.0)), s570]),
        [
            actor_koch((-1.15, 0, -2.35), rot=0.40, anim="speak", face="happy"),
            actor_gilles((1.15, 0, 0.65), rot=-0.45, anim="chill_nod", face="serious", outfit="chef"),
        ],
        cam_pos=[0.0, 4.5, 8.8], cam_end=[0.0, 4.4, 7.6],
        cam_tgt=[0.0, 3.9, -1.0], fov=43, label="six_months_570_words", **L_OFFICE,
    ))

    # =========================================================================
    # ACT 4: THE BANQUET SLIP, THE QUARRY, AND DELIRIUM (329.44 - 425.60)
    # =========================================================================

    # 27. 329.44 - 349.68: Officers' banquet — "Tree" and "Bread" duplicate slip!
    tree_sign = sign("tree-sign", "TREE = BREAD?!", (0.0, 6.55, -5.2), (4.0, 0.88, 0.1),
                     subtext="DUPLICATE WORD SLIP", bg="#7f1d1d", border="#fbbf24")
    scenes.append(make_scene(
        329.44, 349.68,
        set_officers_banquet([tree_sign]),
        [
            actor_koch((-0.7, 0, -2.35), rot=0.25, anim="speak", face="happy"),
            actor_guard("off-guest1", (-2.45, 0, -2.35), rot=0.45, anim="laugh", face="happy"),
            actor_guard("off-guest2", (0.95, 0, -2.35), rot=-0.25, anim="laugh", face="happy"),
            actor_gilles((1.65, 0, 0.85), rot=-0.85, anim="shiver", face="shocked", outfit="chef"),
        ],
        cam_pos=[0.2, 4.7, 12.2], cam_end=[0.1, 4.6, 10.8],
        cam_tgt=[0.0, 3.8, -0.9], fov=46, label="banquet_tree_and_bread", **L_BANQUET,
    ))

    # 28. 349.68 - 359.12: Koch humiliated — sends Gilles straight to the quarry!
    scenes.append(make_scene(
        349.68, 359.12,
        set_officers_banquet(),
        [
            actor_koch((-0.5, 0, -2.35), rot=0.25, anim="point", face="angry"),
            actor_gilles((1.1, 0, 1.0), rot=-0.55, anim="shiver", face="panicked", outfit="chef"),
            actor_guard("off-g3", (2.5, 0, 0.8), rot=-0.9, anim="walk", face="serious"),
        ],
        cam_pos=[-0.2, 4.5, 10.4], cam_end=[-0.5, 4.5, 9.0],
        cam_tgt=[0.1, 3.9, -0.8], fov=44, shake=0.20, label="koch_humiliated_quarry_order", **L_BANQUET,
    ))

    # 29. 359.12 - 371.20: Stone quarry — heavy stone destroys frail Gilles, collapses into coma
    stone = track(box("heavy-stone", (0.9, 0.48, 0.85), (1.15, 0.95, 0.95), "#a8a29e"),
                  "position", [0.4, 1.9, 0.65], [1.1, 0.48, 1.15], 0.08, 0.25)
    scenes.append(make_scene(
        359.12, 371.20,
        set_stone_quarry([stone]),
        [
            actor_gilles((-0.3, 0, 0.1), rot=0.1, anim="story_trip", face="panicked"),
            actor_guard("q-guard", (2.1, 0, -1.6), rot=-0.75, anim="point", face="angry"),
        ],
        cam_pos=[0.8, 5.2, 11.8], cam_end=[0.4, 4.6, 10.2],
        cam_tgt=[0.2, 2.2, 0.0], fov=46, handheld=True, label="stone_quarry_collapse", **L_QUARRY,
    ))

    # 30. 371.20 - 383.20: Barracks coma — mechanically muttering fake Persian all night
    scenes.append(make_scene(
        371.20, 383.20,
        set_barracks_bunks(),
        [
            actor_gilles((-0.4, 0.85, -1.85), rot=0.15, anim="story_sit_sleep", face="panicked"),
            actor_guard("b-guard", (1.6, 0, 0.4), rot=-0.75, anim="inspect", face="shocked",
                        motion={"from": [2.2, 0, 1.4], "to": [1.35, 0, -0.3], "seconds": 4.5}),
        ],
        cam_pos=[0.3, 4.4, 9.6], cam_end=[0.1, 4.2, 8.2],
        cam_tgt=[0.2, 3.3, -1.4], fov=44, label="barracks_coma_muttering", **L_BARRACKS,
    ))

    # 31. 383.20 - 397.44: Koch hears unconscious Gilles whispering fake Persian — all doubt vanishes!
    delir_sign = sign("delir-sign", "SUBCONSCIOUS INSTINCT", (0.0, 6.75, -5.2), (4.4, 0.88, 0.1),
                      subtext="KOCH'S DOUBTS COLLAPSE", bg="#1e3a5f", border="#38bdf8")
    scenes.append(make_scene(
        383.20, 397.44,
        set_barracks_bunks([delir_sign]),
        [
            actor_gilles((-0.65, 0.85, -1.85), rot=0.25, anim="story_sit_sleep", face="panicked"),
            actor_koch((1.45, 0, -0.9), rot=-0.95, anim="inspect", face="shocked"),
        ],
        cam_pos=[0.3, 4.8, 10.8], cam_end=[0.1, 4.5, 9.4],
        cam_tgt=[0.1, 3.6, -1.5], fov=45, label="koch_hears_delirium", **L_BARRACKS,
    ))

    # 32. 397.44 - 408.88: Infirmary — Gilles recovers with best medical care
    scenes.append(make_scene(
        397.44, 408.88,
        set_infirmary(),
        [
            actor_gilles((-0.7, 0.85, -1.2), rot=0.25, anim="story_sit", face="serious"),
        ],
        cam_pos=[0.8, 4.3, 8.2], cam_end=[0.2, 4.2, 6.8],
        cam_tgt=[-0.5, 3.5, -1.4], fov=42, label="infirmary_recovery", **L_INFIRM,
    ))

    # 33. 408.88 - 425.60: Remorseful Koch brings clean clothes; strange deep bond forms
    clothes = track(group("clean-clothes", [
        box("cl-fold1", (0, 0.12, 0), (1.15, 0.24, 0.85), "#b5a080"),
        box("cl-fold2", (0, 0.32, 0), (1.05, 0.18, 0.76), "#e5e7eb"),
    ], (0.85, 2.85, -0.4)), "position", [0.85, 2.85, -0.4], [-0.45, 2.85, -0.4], 0.22, 0.72)
    scenes.append(make_scene(
        408.88, 425.60,
        set_infirmary([clothes]),
        [
            actor_gilles((-1.25, 0, -0.2), rot=0.80, anim="chill_nod", face="serious", outfit="clean"),
            actor_koch((1.35, 0, -0.2), rot=-0.85, anim="apologize", face="remorseful",
                       hand_targets={"left": {"from": [0.85, 2.9, -0.4], "to": [-0.2, 2.9, -0.4], "start": 0.22, "end": 0.72}}),
        ],
        cam_pos=[0.0, 4.4, 10.4], cam_end=[0.0, 4.3, 9.2],
        cam_tgt=[0.0, 3.6, -0.3], fov=45, label="koch_remorse_clean_clothes", **L_INFIRM,
    ))

    # =========================================================================
    # ACT 5: THE TWO BROTHERS, THE POEM, AND THE DAGGER (425.60 - 531.68)
    # =========================================================================

    # 34. 425.60 - 444.32: Two years pass — Gilles logs waves of prisoners in silent guilt
    scenes.append(make_scene(
        425.60, 444.32,
        set_camp_yard([wooden_desk("yd-desk", (-1.5, 0, 0.2), w=2.8, d=1.3), archive_ledger("yd-led", (-1.5, 2.38, 0.2))]),
        [
            actor_gilles((-1.5, 0, -1.0), rot=0.35, anim="type", face="remorseful", outfit="clean"),
            actor_prisoner("wave1", (1.6, 0, 0.6), rot=-1.4, anim="walk", face="remorseful",
                           motion={"from": [3.5, 0, 0.6], "to": [-0.5, 0, 2.0], "seconds": 14.0}),
            actor_prisoner("wave2", (2.8, 0, -0.8), rot=-1.4, anim="walk", face="serious", color="#4a443e",
                           motion={"from": [4.5, 0, -0.8], "to": [0.8, 0, 0.6], "seconds": 14.0}),
        ],
        cam_pos=[0.4, 4.6, 10.6], cam_end=[-0.4, 4.4, 9.2],
        cam_tgt=[-0.3, 3.5, -0.2], fov=44, label="two_years_silent_guilt", **L_YARD,
    ))

    # 35. 444.32 - 465.20: Two French brothers — deaf-mute Jacob stumbles, Marco shields him!
    crate = track(box("j-crate", (-0.6, 1.9, 0.3), (1.0, 0.85, 0.85), "#8b6944"),
                  "position", [-0.6, 1.9, 0.3], [-0.4, 0.45, 0.9], 0.20, 0.45)
    scenes.append(make_scene(
        444.32, 465.20,
        set_camp_yard([crate]),
        [
            actor_jacob((-0.6, 0, 0.0), rot=0.2, anim="story_stumble", face="panicked"),
            actor_marco((0.75, 0, 0.4), rot=-0.55, anim="refuse", face="angry",
                        motion={"from": [2.2, 0, 0.6], "to": [0.45, 0, 0.55], "delay": 4.0, "seconds": 3.0}),
            actor_guard("yard-g", (-2.1, 0, 0.6), rot=1.05, anim="point", face="angry"),
            actor_gilles((2.4, 0, -2.0), rot=-0.55, anim="idle", face="shocked", outfit="clean"),
        ],
        cam_pos=[0.0, 4.6, 13.0], cam_end=[0.0, 4.4, 11.4],
        cam_tgt=[0.0, 3.2, 0.1], fov=46, handheld=True, label="marco_protects_jacob", **L_YARD,
    ))

    # 36. 465.20 - 486.40: Chilling irony — Koch recites a poem of "love and peace" in fake Persian!
    poem_pg = track(sign("poem-pg", "POEM OF PEACE", (-0.85, 3.55, -1.45), (1.75, 1.05, 0.06),
                         subtext="WRITTEN FROM NAMES", bg="#451a03", border="#fde047"),
                    "position", [-0.85, 3.45, -1.45], [-0.85, 3.75, -1.40], 0.1, 0.9)
    scenes.append(make_scene(
        465.20, 486.40,
        set_koch_office([poem_pg]),
        [
            actor_koch((-0.9, 0, -2.35), rot=0.30, anim="speak", face="happy",
                       hand_targets={"left": [-1.65, 3.35, -1.45], "right": [-0.05, 3.35, -1.45]}),
            actor_gilles((1.45, 0, 0.65), rot=-0.50, anim="chill_nod", face="remorseful", outfit="clean"),
        ],
        cam_pos=[0.2, 4.6, 10.6], cam_end=[0.0, 4.5, 9.4],
        cam_tgt=[0.1, 3.9, -0.9], fov=44, label="koch_poem_irony", **L_OFFICE,
    ))

    # 37. 486.40 - 502.24: Koch serves Gilles a fine meal; Gilles asks to bring it to the barracks
    meal = track(group("fine-meal", [
        cyl("meal-pl", (0, 0.05, 0), 1.15, 0.10, "#ffffff"),
        box("meal-food1", (-0.2, 0.18, 0), (0.45, 0.22, 0.38), "#92400e"),
        box("meal-food2", (0.25, 0.16, 0.1), (0.35, 0.18, 0.35), "#eab308"),
    ], (-0.2, 2.38, -1.3)), "position", [-0.2, 2.38, -1.3], [0.35, 2.38, -0.55], 0.12, 0.55)
    scenes.append(make_scene(
        486.40, 502.24,
        set_koch_office([meal]),
        [
            actor_gilles((0.95, 0, 0.75), rot=-0.45, anim="speak", face="remorseful", outfit="clean"),
            actor_koch((-1.05, 0, -2.35), rot=0.45, anim="offer", face="roblox_smile"),
        ],
        cam_pos=[0.5, 4.5, 8.2], cam_end=[0.7, 4.3, 6.8],
        cam_tgt=[0.4, 3.6, -0.4], fov=41, label="plate_of_food_courage", **L_OFFICE,
    ))

    # 38. 502.24 - 517.28: Koch gives canned meat & bread and personally escorts Gilles across the yard
    gift_pkg = track(group("gift-food", [
        meat_can("g-can", (-0.25, 0, 0), opened=True),
        bread_loaf("g-brd", (0.35, 0.05, 0), half=True),
    ], (-1.4, 2.75, 0.85)), "position", [-1.4, 2.75, 0.85], [0.6, 2.75, 0.85], 0.05, 0.92)
    scenes.append(make_scene(
        502.24, 517.28,
        set_camp_yard([gift_pkg]),
        [
            actor_gilles((-1.4, 0, 0.2), rot=1.25, anim="carry", face="serious", outfit="clean",
                         motion={"from": [-1.8, 0, 0.2], "to": [0.6, 0, 0.2], "seconds": 12.0}),
            actor_koch((-2.7, 0, -0.6), rot=1.25, anim="walk", face="serious",
                       motion={"from": [-3.1, 0, -0.6], "to": [-0.7, 0, -0.6], "seconds": 12.0}),
            actor_guard("patrol-g", (2.4, 0, -1.6), rot=-0.6, anim="idle", face="serious"),
        ],
        cam_pos=[0.0, 4.6, 11.2], cam_end=[0.4, 4.5, 9.8],
        cam_tgt=[-0.3, 3.5, 0.0], fov=44, label="koch_escorts_food", **L_YARD,
    ))

    # 39. 517.28 - 531.68: Barracks — Gilles hands opened can to Marco; Marco hides his dagger
    can39 = track(meat_can("b-can", (-0.9, 2.7, -0.2), opened=True),
                  "position", [-0.9, 2.7, -0.2], [0.55, 2.35, -0.2], 0.10, 0.45)
    dagger = track(group("hidden-dagger", [
        box("dag-hilt", (0, 0, 0), (0.14, 0.14, 0.40), "#5c3d28"),
        box("dag-blade", (0, 0, 0.42), (0.08, 0.14, 0.52), "#cbd5e1"),
    ], (1.0, 1.35, -0.8)), "position", [1.0, 1.35, -0.8], [0.85, 2.15, -0.1], 0.48, 0.78)
    scenes.append(make_scene(
        517.28, 531.68,
        set_barracks_bunks([can39, dagger]),
        [
            actor_gilles((-1.25, 0, 0.1), rot=0.95, anim="offer", face="serious", outfit="clean"),
            actor_marco((1.10, 0, 0.0), rot=-0.95, anim="inspect", face="shocked"),
            actor_jacob((-0.1, 0.85, -1.9), rot=0.1, anim="story_sit_sleep", face="remorseful"),
        ],
        cam_pos=[0.0, 4.2, 8.4], cam_end=[0.2, 4.0, 7.0],
        cam_tgt=[0.0, 3.1, -0.4], fov=42, label="barracks_marco_dagger", **L_BARRACKS,
    ))

    # =========================================================================
    # ACT 6: THE REAL PERSIAN & MARCO'S SACRIFICE (531.68 - 598.72)
    # =========================================================================

    # 40. 531.68 - 542.80: Max discovers a REAL Persian among the new arrivals!
    rp_sign = sign("rp-sign", "A REAL PERSIAN!", (0.0, 6.2, -5.2), (4.4, 0.92, 0.1),
                   subtext="MAX FINDS THE PROOF", bg="#7f1d1d", border="#fde047")
    scenes.append(make_scene(
        531.68, 542.80,
        set_camp_yard([rp_sign]),
        [
            actor_max((-1.15, 0, 0.5), rot=0.85, anim="point", face="happy"),
            actor_prisoner("real-persian", (1.15, 0, 0.2), rot=-0.85, anim="idle", face="serious",
                           color="#453f3a", skin="#c28c65"),
            actor_guard("arr-g", (2.6, 0, -1.0), rot=-0.7, anim="idle", face="serious"),
        ],
        cam_pos=[0.0, 4.5, 9.6], cam_end=[-0.3, 4.5, 8.2],
        cam_tgt=[0.0, 3.7, 0.2], fov=43, label="max_finds_real_persian", **L_YARD,
    ))

    # 41. 542.80 - 551.28: Max drags Gilles from the kitchen for a confrontation!
    scenes.append(make_scene(
        542.80, 551.28,
        set_camp_kitchen(),
        [
            actor_max((-0.6, 0, 0.9), rot=1.2, anim="run", face="angry",
                      motion={"from": [-2.2, 0, 1.0], "to": [1.5, 0, 1.2], "seconds": 6.5}),
            actor_gilles((0.4, 0, 0.9), rot=1.1, anim="panic", face="panicked", outfit="chef",
                         motion={"from": [-1.1, 0, 1.0], "to": [2.5, 0, 1.2], "seconds": 6.5}),
        ],
        cam_pos=[0.0, 4.5, 9.8], cam_end=[0.8, 4.4, 8.6],
        cam_tgt=[0.2, 3.6, 0.8], fov=44, shake=0.22, label="max_drags_gilles", **L_KITCHEN,
    ))

    # 42. 551.28 - 562.96: Barracks standoff — the real Persian is gone, Max furiously confronts Gilles!
    scenes.append(make_scene(
        551.28, 562.96,
        set_barracks_bunks(),
        [
            actor_max((-0.95, 0, 0.5), rot=1.1, anim="point", face="angry"),
            actor_gilles((0.95, 0, 0.5), rot=-1.1, anim="shiver", face="panicked", outfit="chef"),
        ],
        cam_pos=[0.0, 4.3, 8.0], cam_end=[0.0, 4.3, 6.6],
        cam_tgt=[0.0, 3.8, 0.4], fov=41, shake=0.25, label="barracks_max_confronts", **L_BARRACKS,
    ))

    # 43. 562.96 - 580.56: Marco steps forward calmly to protect Gilles's secret!
    scenes.append(make_scene(
        562.96, 580.56,
        set_barracks_bunks(),
        [
            actor_marco((0.0, 0, -0.3), rot=0.0, anim="speak", face="serious",
                        motion={"from": [0.0, 0, -2.4], "to": [0.0, 0, 0.0], "seconds": 5.5}),
            actor_max((-2.25, 0, 0.75), rot=0.65, anim="refuse", face="shocked"),
            actor_gilles((2.20, 0, 0.75), rot=-0.65, anim="idle", face="remorseful", outfit="chef"),
        ],
        cam_pos=[0.0, 4.5, 12.2], cam_end=[0.0, 4.4, 10.8],
        cam_tgt=[0.0, 3.7, 0.1], fov=46, label="marco_steps_forward", **L_BARRACKS,
    ))

    # 44. 580.56 - 598.72: Next day — Koch gives inside tip & bets 20 cans of meat he'll save Reza!
    bet_sign = sign("bet-20", "BET: 20 CANS", (0.0, 6.45, -4.6), (4.2, 0.92, 0.1),
                    subtext="I WILL KEEP YOU ALIVE", bg="#1e3a5f", border="#fbbf24")
    scenes.append(make_scene(
        580.56, 598.72,
        set_koch_office([archive_ledger("led-44", (0.2, 2.38, -1.0)), bet_sign]),
        [
            actor_gilles((0.95, 0, 0.65), rot=-0.45, anim="apologize", face="remorseful", outfit="clean"),
            actor_koch((-1.0, 0, -2.35), rot=0.45, anim="speak", face="serious"),
        ],
        cam_pos=[0.2, 4.4, 8.6], cam_end=[-0.1, 4.4, 7.4],
        cam_tgt=[0.0, 3.8, -0.8], fov=42, label="koch_twenty_can_bet", **L_OFFICE,
    ))

    # =========================================================================
    # ACT 7: SWAPPING COATS, THE MARCH, AND EVACUATION (598.72 - 682.16)
    # =========================================================================

    # 45. 598.72 - 606.48: Night — Gilles swaps clothes with Jacob to take his place
    coat_sw = track(box("swap-coat", (0.0, 2.75, 0.1), (1.0, 0.35, 0.8), "#b5a080"),
                    "position", [-0.6, 2.75, 0.1], [0.6, 2.75, 0.1], 0.18, 0.75)
    scenes.append(make_scene(
        598.72, 606.48,
        set_barracks_bunks([coat_sw]),
        [
            actor_gilles((-1.15, 0, 0.1), rot=0.95, anim="offer", face="remorseful", outfit="jacob_swap"),
            actor_jacob((1.15, 0, 0.1), rot=-0.95, anim="chill_nod", face="shocked", outfit="clean_swap"),
        ],
        cam_pos=[0.0, 4.3, 8.2], cam_end=[0.0, 4.2, 7.0],
        cam_tgt=[0.0, 3.5, 0.1], fov=42, label="gilles_swaps_coats_jacob", **L_BARRACKS,
    ))

    # 46. 606.48 - 618.80: Morning march — Koch spots Gilles in line and drags him out!
    scenes.append(make_scene(
        606.48, 618.80,
        set_camp_yard(),
        [
            actor_gilles((0.0, 0, 0.6), rot=1.2, anim="walk", face="remorseful", outfit="jacob_swap",
                         motion={"from": [-1.8, 0, 0.6], "to": [0.2, 0, 0.6], "seconds": 6.0}),
            actor_prisoner("march1", (-1.5, 0, 0.6), rot=1.2, anim="walk", face="remorseful",
                           motion={"from": [-3.4, 0, 0.6], "to": [-0.5, 0, 0.6], "seconds": 10.0}),
            actor_koch((2.2, 0, -0.6), rot=-1.1, anim="run", face="angry",
                       motion={"from": [3.4, 0, -1.6], "to": [1.0, 0, 0.4], "delay": 3.5, "seconds": 4.0}),
        ],
        cam_pos=[0.2, 4.6, 11.2], cam_end=[0.5, 4.4, 9.0],
        cam_tgt=[0.2, 3.5, 0.4], fov=44, shake=0.14, label="koch_drags_gilles_out", **L_YARD,
    ))

    # 47. 618.80 - 633.36: Showdown — "They're only nameless because YOU don't know their names!"
    name_sign = sign("nameless-sign", "YOU NEVER KNEW", (0.0, 6.2, -5.2), (4.6, 0.92, 0.1),
                     subtext="THEIR NAMES", bg="#1e293b", border="#f8fafc")
    scenes.append(make_scene(
        618.80, 633.36,
        set_camp_yard([name_sign]),
        [
            actor_koch((-1.15, 0, 0.4), rot=1.05, anim="point", face="remorseful"),
            actor_gilles((1.15, 0, 0.4), rot=-1.05, anim="speak", face="angry", outfit="jacob_swap"),
        ],
        cam_pos=[0.0, 4.5, 8.4], cam_end=[0.2, 4.5, 6.8],
        cam_tgt=[0.0, 4.0, 0.4], fov=41, label="showdown_their_names", **L_YARD,
    ))

    # 48. 633.36 - 657.60: Allied advance! Camp evacuation — burning every paper archive!
    burn_sign = sign("burn-sign", "ARCHIVES BURNED", (0.0, 6.4, -5.2), (4.6, 0.92, 0.1),
                     subtext="CAMP EVACUATION", bg="#7f1d1d", border="#fb923c")
    scenes.append(make_scene(
        633.36, 657.60,
        set_evacuation_fire([burn_sign]),
        [
            actor_guard("ev-g1", (-2.2, 0, -0.8), rot=0.75, anim="offer", face="panicked",
                        motion={"from": [-3.0, 0, -0.5], "to": [-1.5, 0, -1.6], "seconds": 6.0}),
            actor_guard("ev-g2", (2.4, 0, -0.6), rot=-0.85, anim="run", face="panicked",
                        motion={"from": [3.2, 0, -0.4], "to": [1.4, 0, -1.8], "seconds": 7.0}),
        ],
        cam_pos=[0.0, 4.7, 11.0], cam_end=[0.2, 4.3, 9.0],
        cam_tgt=[0.2, 3.0, -2.0], fov=45, shake=0.18, label="evacuation_burning_archives", **L_FIRE,
    ))

    # 49. 657.60 - 666.08: Koch packs suitcase & forged pass, escorts Gilles out through the chaos!
    suit = track(box("koch-suit", (-1.9, 1.35, 0.6), (0.35, 0.95, 1.25), "#7c4a26"),
                 "position", [-2.4, 1.35, 0.6], [1.6, 1.35, 0.6], 0.05, 0.92)
    scenes.append(make_scene(
        657.60, 666.08,
        set_evacuation_fire([suit]),
        [
            actor_koch((-1.4, 0, 0.6), rot=1.25, anim="walk", face="serious", outfit="civilian",
                       motion={"from": [-2.2, 0, 0.6], "to": [1.8, 0, 0.6], "seconds": 7.8}),
            actor_gilles((-2.6, 0, 0.4), rot=1.25, anim="walk", face="serious", outfit="clean",
                         motion={"from": [-3.4, 0, 0.4], "to": [0.6, 0, 0.4], "seconds": 7.8}),
        ],
        cam_pos=[0.0, 4.5, 10.6], cam_end=[0.6, 4.4, 9.4],
        cam_tgt=[0.0, 3.4, 0.4], fov=44, label="koch_escorts_escape", **L_FIRE,
    ))

    # 50. 666.08 - 682.16: Snowy forest farewell — "I didn't want to lose 20 cans" — Gilles walks away
    scenes.append(make_scene(
        666.08, 682.16,
        set_snowy_forest(),
        [
            actor_koch((-1.15, 0, 0.6), rot=0.95, anim="speak", face="remorseful", outfit="civilian"),
            actor_gilles((1.05, 0, 0.4), rot=-0.95, anim="walk", face="serious", outfit="clean",
                         motion={"from": [1.05, 0, 0.4], "to": [1.8, 0, -7.2], "delay": 7.2, "seconds": 8.5}),
        ],
        cam_pos=[0.0, 4.5, 11.2], cam_end=[-0.1, 4.7, 9.8],
        cam_tgt=[0.1, 3.6, -1.2], fov=45, label="snowy_forest_farewell", **L_SNOW,
    ))

    # =========================================================================
    # ACT 8: AIRPORT ARREST & 2,840 NAMES AT DAWN (682.16 - 767.20)
    # =========================================================================

    # 51. 682.16 - 694.48: Airport customs — confident Koch hands over his forged passport
    passp = track(box("forged-pass", (0.2, 2.72, 0.1), (0.55, 0.08, 0.72), "#1e3a8a"),
                  "position", [0.2, 2.72, 0.25], [0.2, 2.72, -0.95], 0.22, 0.65)
    scenes.append(make_scene(
        682.16, 694.48,
        set_airport_customs([passp]),
        [
            actor_customs("insp1", (0.2, 0, -2.55), rot=0.0, anim="inspect", face="serious"),
            actor_koch((0.2, 0, 0.85), rot=3.0, anim="offer", face="happy", outfit="civilian",
                       hand_targets={"right": {"from": [0.4, 2.8, 0.25], "to": [0.4, 2.8, -0.8], "start": 0.22, "end": 0.65}}),
        ],
        cam_pos=[2.6, 4.7, 9.2], cam_end=[1.8, 4.6, 8.0],
        cam_tgt=[0.2, 3.8, -0.8], fov=43, label="airport_confident_koch", **L_AIRPORT,
    ))

    # 52. 694.48 - 705.36: Koch speaks 2 years of "Persian" — total gibberish to the real Persian inspector!
    gib_sign = sign("gib-sign", "2,800 FAKE WORDS", (0.2, 6.9, -1.35), (3.8, 0.80, 0.1),
                    subtext="PURE GIBBERISH!", bg="#7f1d1d", border="#fde047")
    scenes.append(make_scene(
        694.48, 705.36,
        set_airport_customs([gib_sign]),
        [
            actor_customs("insp2", (-0.95, 0, -2.5), rot=0.35, anim="refuse", face="shocked"),
            actor_koch((0.95, 0, 0.75), rot=-0.45, anim="speak", face="shocked", outfit="civilian"),
        ],
        cam_pos=[0.2, 4.6, 11.2], cam_end=[0.3, 4.6, 9.8],
        cam_tgt=[0.2, 4.2, -0.8], fov=45, label="airport_gibberish_stunned", **L_AIRPORT,
    ))

    # 53. 705.36 - 714.88: Furious Koch arrested on the spot at the airport!
    arr_sign = sign("arr-sign", "ARRESTED!", (0.2, 6.9, -1.35), (3.8, 0.85, 0.1),
                    subtext="EXPOSED AT CUSTOMS", bg="#991b1b", border="#ffffff")
    scenes.append(make_scene(
        705.36, 714.88,
        set_airport_customs([arr_sign]),
        [
            actor_koch((0.2, 0, 0.7), rot=0.0, anim="panic", face="angry", outfit="civilian"),
            actor_customs("cop-l", (-1.55, 0, 0.7), rot=1.1, anim="point", face="angry",
                          motion={"from": [-3.0, 0, 0.9], "to": [-1.25, 0, 0.7], "seconds": 3.5}),
            actor_customs("cop-r", (1.95, 0, 0.7), rot=-1.1, anim="point", face="angry",
                          motion={"from": [3.4, 0, 0.9], "to": [1.65, 0, 0.7], "seconds": 3.5}),
        ],
        cam_pos=[0.2, 4.6, 11.4], cam_end=[0.2, 4.5, 10.0],
        cam_tgt=[0.2, 3.9, 0.2], fov=45, shake=0.22, label="koch_arrested_airport", **L_AIRPORT,
    ))

    # 54. 714.88 - 724.88: Allied Relief Camp — Gilles reclaims his true name & identity
    scenes.append(make_scene(
        714.88, 724.88,
        set_allied_tent([archive_ledger("allied-led54", (0.0, 2.38, -0.9))]),
        [
            actor_allied_officer((-1.05, 0, -2.25), rot=0.40, anim="type", face="serious"),
            actor_gilles((1.05, 0, 0.65), rot=-0.45, anim="story_sit", face="serious", outfit="clean"),
        ],
        cam_pos=[0.2, 4.5, 10.2], cam_end=[0.0, 4.5, 9.0],
        cam_tgt=[0.0, 3.8, -0.8], fov=44, label="allied_camp_gilles_identity", **L_TENT,
    ))

    # 55. 724.88 - 743.36: Scorched earth — all records destroyed, impossible to know their names
    lost_sign = sign("lost-sign", "ALL RECORDS LOST", (0.0, 5.4, -4.6), (4.0, 0.85, 0.1),
                     subtext="NO NAMES SURVIVED", bg="#334155", border="#cbd5e1")
    scenes.append(make_scene(
        724.88, 743.36,
        set_allied_tent([archive_ledger("allied-led55", (-0.3, 2.38, -0.9)), lost_sign]),
        [
            actor_allied_officer((-1.05, 0, -2.25), rot=0.40, anim="refuse", face="remorseful"),
            actor_gilles((1.05, 0, 0.65), rot=-0.45, anim="story_sit", face="remorseful", outfit="clean"),
        ],
        cam_pos=[-0.3, 4.5, 10.2], cam_end=[-0.5, 4.4, 9.0],
        cam_tgt=[-0.2, 3.8, -1.0], fov=44, label="allied_scorched_earth", **L_TENT,
    ))

    # 56. 743.36 - 754.72: "I can give you 2,840 people."
    n2840 = sign("n-2840", "2,840 NAMES", (0.0, 5.6, -4.6), (4.0, 0.90, 0.1),
                 subtext="EVERY ONE REMEMBERED", bg="#14532d", border="#fde047")
    scenes.append(make_scene(
        743.36, 754.72,
        set_allied_tent([archive_ledger("allied-led56", (0.0, 2.38, -0.9)), n2840], dawn_glow=True),
        [
            actor_gilles((0.85, 0, 0.65), rot=-0.35, anim="speak", face="serious", outfit="clean"),
            actor_allied_officer((-1.15, 0, -2.25), rot=0.45, anim="inspect", face="shocked"),
        ],
        cam_pos=[0.3, 4.6, 10.2], cam_end=[0.4, 4.6, 8.8],
        cam_tgt=[0.2, 4.0, -0.6], fov=44, label="i_can_give_2840_names", **L_DAWN,
    ))

    # 57. 754.72 - 767.20: Finale at Dawn — Reciting through day and night; rising golden lights of remembrance
    dawn_nodes = [
        archive_ledger("allied-led57", (0.0, 2.38, -0.9)),
        sign("dawn-sign", "2,840 NAMES", (0.0, 6.2, -4.8), (4.2, 0.92, 0.1),
             subtext="AWAKENED IN THE DAWN", bg="#78350f", border="#fef08a"),
    ]
    # Gentle rising golden memorial lights (symbolic invisible tombstones rising into the dawn)
    for i, (lx, lz, st, en) in enumerate([
        (-2.2, -3.5, 0.05, 0.95), (-1.1, -4.2, 0.15, 0.98), (0.0, -4.0, 0.08, 0.92),
        (1.2, -4.2, 0.20, 0.98), (2.3, -3.5, 0.10, 0.95), (-0.6, -3.2, 0.30, 1.0), (0.7, -3.2, 0.25, 1.0),
    ]):
        pillar = track(box(f"mem-light-{i}", (lx, 2.2, lz), (0.34, 0.90, 0.34), "#fde047"),
                       "position", [lx, 1.6, lz], [lx, 6.8 + (i % 3) * 0.6, lz], st, en)
        dawn_nodes.append(pillar)
    scenes.append(make_scene(
        754.72, TOTAL_DURATION,
        set_allied_tent(dawn_nodes, dawn_glow=True),
        [
            actor_gilles((0.65, 0, 0.55), rot=-0.25, anim="speak", face="serious", outfit="clean"),
            actor_allied_officer((-1.25, 0, -2.25), rot=0.45, anim="type", face="remorseful"),
        ],
        cam_pos=[0.0, 4.6, 10.2], cam_end=[0.0, 5.0, 12.2],
        cam_tgt=[0.0, 4.1, -1.2], tgt_end=[0.0, 4.6, -2.2],
        fov=45, label="dawn_remembrance_finale", **L_DAWN,
    ))

    # Sanity-check contiguity
    for i in range(len(scenes) - 1):
        end_i = round(scenes[i]["start"] + scenes[i]["duration"], 3)
        next_s = round(scenes[i + 1]["start"], 3)
        assert abs(end_i - next_s) < 0.01, f"Gap at scene {i}: {end_i} vs {next_s}"
    assert abs(scenes[-1]["start"] + scenes[-1]["duration"] - TOTAL_DURATION) < 0.02
    return scenes


# ---------------------------------------------------------------------------
# Proofread ASS Captions from Whisper SRT
# ---------------------------------------------------------------------------

TYPO_FIXES = [
    (r"\bKoke's\b", "Koch's"),
    (r"\bKoke\b", "Koch"),
    (r"\bGillis's\b", "Gilles's"),
    (r"\bGillis\b", "Gilles"),
    (r"\bGo ahead, Scraza\.", "Your name is Reza?"),
    (r"\bScraza\?", "Reza?"),
    (r"\bYafiz\.", "Yes."),
    (r"\bBav-bav\.", "Baba."),
    (r"\bdeath and mute\b", "deaf and mute"),
    (r"\bTime float on\b", "Time flowed on"),
    (r"\bfate Persian\b", "fake Persian"),
    (r"\bbashed in his own poetry\b", "basked in his own poetry"),
    (r"\bwith the flu in Persian\b", "with the fluent Persian"),
    (r"\bplain ticket\b", "plane ticket"),
    (r"\bseat of suspicion\b", "seed of suspicion"),
    (r"\bevery name that was hurt\b", "every name that was heard"),
    (r"\bDe person\?", "2,840 people?"),
    (r"\bgathering off camp officers\b", "gathering of camp officers"),
    (r"\bAt crooked, ugly handwriting\.", "had crooked, ugly handwriting."),
    (r"\bmid-exhausting work\b", "amid exhausting work"),
    (r"\bReza told\b", "Reza told"),
    (r"\bKoke told Reza and the inside tip\b", "Koch gave Reza an inside tip"),
    (r"\bKoch told Reza and the inside tip\b", "Koch gave Reza an inside tip"),
    (r"\bsaid not a word in turn\b", "said not a word and turned"),
    (r"\bfake documents\b", "forged documents"),
    (r"\bThis is Erzus Maladat's kind\.", "Answer right now!"),
    (r"\bI can see she's for Koch\.", "He is definitely Jewish!"),
    (r"\bWhy do you want to meet the number\?", "Why did you save me?"),
    (r"\bIf you want to save the value of the 20 bottles,", "Because of the 20 cans of meat —"),
]


def clean_caption_text(text: str) -> str:
    s = " ".join(text.strip().split())
    for pat, repl in TYPO_FIXES:
        s = re.sub(pat, repl, s)
    # Wrap long lines nicely (~32 chars max per line for crisp vertical readability)
    if len(s) > 34:
        words = s.split()
        mid = len(s) // 2
        best_idx = 1
        best_diff = 999
        acc = 0
        for idx in range(1, len(words)):
            acc += len(words[idx - 1]) + (1 if idx > 1 else 0)
            diff = abs(acc - mid)
            if diff < best_diff:
                best_diff = diff
                best_idx = idx
        s = " ".join(words[:best_idx]) + r"\N" + " ".join(words[best_idx:])
    return s


def srt_ts_to_ass(ts: str) -> str:
    # 00:00:04,160 -> 0:00:04.16
    h, m, rest = ts.strip().split(":")
    sec, ms = rest.split(",")
    return f"{int(h)}:{int(m):02d}:{int(sec):02d}.{int(ms) // 10:02d}"


def build_ass_from_srt(srt_path: Path) -> str:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Arial Black,60,&H0000D7FF,&H00FFFFFF,&H000F172A,&HA0000000,-1,0,0,0,100,100,0,0,1,6,2,8,70,70,175,1
Style: Sub,Arial Black,50,&H00FFFFFF,&H0000D7FF,&H000F172A,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,72,72,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    raw = srt_path.read_text(encoding="utf-8")
    blocks = re.split(r"\n\s*\n", raw.strip())
    lines = [
        header,
        "Dialogue: 1,0:00:00.00,0:00:03.60,Hook,,0,0,0,,PERSIAN LESSONS (ROBLOX EDITION)",
    ]
    for blk in blocks:
        parts = blk.strip().splitlines()
        if len(parts) < 3 or "-->" not in parts[1]:
            continue
        t_start, t_end = parts[1].split("-->")
        txt = clean_caption_text(" ".join(parts[2:]))
        if not txt:
            continue
        lines.append(f"Dialogue: 0,{srt_ts_to_ass(t_start)},{srt_ts_to_ass(t_end)},Sub,,0,0,0,,{txt}")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scenes = build_scenes()
    plan = {
        "title": "Persian Lessons — Roblox 3D Adaptation",
        "duration": TOTAL_DURATION,
        "background": "#587c86",
        "storyboard_version": 2,
        "requires_story_review": True,
        "source_reel": "input/fb_reel/reel.mp4",
        "audio_source": "source_reel",
        "lazyScenes": True,
        "scenes": scenes,
    }
    plan_path = OUT_DIR / "scene_plan.json"
    plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    ass_path = OUT_DIR / "captions.ass"
    ass_path.write_text(build_ass_from_srt(SRT_PATH), encoding="utf-8")

    script_note = (
        "Full 12m 47s Roblox-style 3D adaptation of the supplied Facebook Reel (Persian Lessons movie recap).\n"
        "Preserves original reel audio with proofread vertical captions, 57 choreographed scenes across 13 custom blocky sets,\n"
        "neutral dark-grey officer uniforms with zero hate insignia, and respectful non-graphic dramatic staging.\n"
    )
    (OUT_DIR / "script.txt").write_text(script_note, encoding="utf-8")
    (ROOT / "script.txt").write_text(script_note, encoding="utf-8")
    (ROOT / "scene_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")

    print(f"Built {len(scenes)} scenes totaling {TOTAL_DURATION:.2f}s -> {plan_path}")
    print(f"Built captions -> {ass_path}")


if __name__ == "__main__":
    main()
