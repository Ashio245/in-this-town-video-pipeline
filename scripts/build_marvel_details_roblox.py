#!/usr/bin/env python3
"""Build full 14m20s lively, non-stiff Roblox 3D storyboard (120 dynamic shots) & synced captions
for '30 Marvel Small Details To Watch Before Doomsday'."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "marvel_details_roblox"
SRT_PATH = ROOT / "input" / "fb_reel_2" / "audio_16k.srt"
TOTAL_DURATION = 860.65


# ---------------------------------------------------------------------------
# Geometry & animation track helpers
# ---------------------------------------------------------------------------

def box(id_: str, pos, size, color="#cbd5e1", **kw) -> dict:
    d = {"id": id_, "shape": "box", "position": list(pos), "size": list(size), "color": color}
    d.update(kw)
    return d


def cyl(id_: str, pos, d_xz: float, h: float, color="#94a3b8", **kw) -> dict:
    d = {"id": id_, "shape": "cylinder", "position": list(pos), "size": [d_xz, h, d_xz], "color": color}
    d.update(kw)
    return d


def sign(id_: str, text: str, pos, size=(3.8, 0.90, 0.10), subtext="", bg="#1e293b", border="#fde047", **kw) -> dict:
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


def track(node: dict, channel: str, a, b, start=0.05, end=0.92, ease="smooth") -> dict:
    node.setdefault("tracks", []).append({
        "channel": channel, "from": list(a), "to": list(b),
        "start": start, "end": end, "ease": ease,
    })
    return node


# ---------------------------------------------------------------------------
# Iconic Blocky Superhero Props
# ---------------------------------------------------------------------------

def cap_shield(id_: str, pos, rot=(1.57, 0, 0), broken=False) -> dict:
    kids = [
        cyl(f"{id_}-outer", (0, 0, 0), 1.45, 0.14, "#dc2626"),
        cyl(f"{id_}-white", (0, 0.02, 0), 1.10, 0.15, "#f8fafc"),
        cyl(f"{id_}-red2", (0, 0.04, 0), 0.78, 0.16, "#dc2626"),
        cyl(f"{id_}-blue", (0, 0.06, 0), 0.48, 0.17, "#1d4ed8"),
        box(f"{id_}-star", (0, 0.15, 0), (0.26, 0.03, 0.26), "#ffffff", rotation=[0, 0.78, 0]),
    ]
    if broken:
        kids.append(box(f"{id_}-crack", (0.35, 0.10, 0.1), (0.85, 0.22, 0.25), "#0f172a", rotation=[0, 0.4, 0]))
    return group(id_, kids, pos, rotation=list(rot))


def mjolnir(id_: str, pos, rot=(0, 0, 0), glowing=False) -> dict:
    head_col = "#93c5fd" if glowing else "#94a3b8"
    return group(id_, [
        cyl(f"{id_}-handle", (0, -0.55, 0), 0.14, 1.1, "#78350f"),
        box(f"{id_}-head", (0, 0.22, 0), (0.95, 0.56, 0.56), head_col),
        box(f"{id_}-band", (0, 0.22, 0), (0.18, 0.58, 0.58), "#38bdf8" if glowing else "#cbd5e1"),
    ], pos, rotation=list(rot))


def stormbreaker(id_: str, pos, rot=(0, 0, 0)) -> dict:
    return group(id_, [
        cyl(f"{id_}-haft", (0, 0.0, 0), 0.16, 2.3, "#6b4c35"),
        box(f"{id_}-blade", (0.42, 0.85, 0), (0.75, 0.95, 0.16), "#94a3b8"),
        box(f"{id_}-back", (-0.32, 0.85, 0), (0.48, 0.58, 0.36), "#64748b"),
    ], pos, rotation=list(rot))


def thanos_blade(id_: str, pos, rot=(0, 0, 0), snapped=False) -> dict:
    if snapped:
        return group(id_, [
            box(f"{id_}-l", (-1.1, 0.2, 0), (1.4, 0.28, 0.10), "#94a3b8", rotation=[0, 0, 0.35]),
            box(f"{id_}-r", (1.1, -0.1, 0), (1.4, 0.28, 0.10), "#94a3b8", rotation=[0, 0, -0.45]),
            box(f"{id_}-spark", (0, 0.1, 0), (0.55, 0.55, 0.55), "#ef4444"),
        ], pos, rotation=list(rot))
    return group(id_, [
        cyl(f"{id_}-grip", (0, 0, 0), 0.18, 0.7, "#b45309", rotation=[0, 0, 1.57]),
        box(f"{id_}-b1", (-1.35, 0, 0), (2.2, 0.34, 0.08), "#cbd5e1"),
        box(f"{id_}-b2", (1.35, 0, 0), (2.2, 0.34, 0.08), "#cbd5e1"),
        box(f"{id_}-edge", (0, 0, 0), (4.6, 0.10, 0.10), "#f59e0b"),
    ], pos, rotation=list(rot))


def magic_mandala(id_: str, pos, color="#f97316") -> dict:
    return group(id_, [
        cyl(f"{id_}-ring1", (0, 0, 0), 2.4, 0.06, color, rotation=[1.57, 0, 0]),
        box(f"{id_}-sq1", (0, 0, 0.04), (1.75, 1.75, 0.05), "#fde047", rotation=[0, 0, 0.0]),
        box(f"{id_}-sq2", (0, 0, 0.05), (1.75, 1.75, 0.05), color, rotation=[0, 0, 0.785]),
    ], pos)


def laser_beam(id_: str, pos, length=4.5, color="#38bdf8", rot=(0, 0, 1.57)) -> dict:
    return group(id_, [
        cyl(f"{id_}-outer", (0, 0, 0), 0.44, length, color),
        cyl(f"{id_}-core", (0, 0, 0), 0.22, length + 0.1, "#ffffff"),
    ], pos, rotation=list(rot))


def hotdog_suit(id_: str, pos) -> dict:
    """Hilarious blocky Roblox hotdog bun + sausage + mustard zig-zag!"""
    return group(id_, [
        box(f"{id_}-bun-l", (-0.52, 2.95, 0), (0.62, 2.8, 1.25), "#d99b52"),
        box(f"{id_}-bun-r", (0.52, 2.95, 0), (0.62, 2.8, 1.25), "#d99b52"),
        box(f"{id_}-dog", (0, 3.05, 0.12), (0.76, 3.2, 1.15), "#b91c1c"),
        box(f"{id_}-must1", (-0.12, 3.55, 0.72), (0.36, 0.12, 0.06), "#facc15", rotation=[0, 0, 0.4]),
        box(f"{id_}-must2", (0.12, 3.05, 0.72), (0.36, 0.12, 0.06), "#facc15", rotation=[0, 0, -0.4]),
        box(f"{id_}-must3", (-0.12, 2.55, 0.72), (0.36, 0.12, 0.06), "#facc15", rotation=[0, 0, 0.4]),
    ], pos)


def blocky_raven(id_: str, pos, rot=(0, 0, 0)) -> dict:
    return group(id_, [
        box(f"{id_}-body", (0, 0.35, 0), (0.45, 0.55, 0.65), "#18181b"),
        box(f"{id_}-head", (0, 0.72, 0.22), (0.36, 0.34, 0.38), "#18181b"),
        box(f"{id_}-beak", (0, 0.68, 0.48), (0.12, 0.10, 0.24), "#f59e0b"),
        box(f"{id_}-wingL", (-0.28, 0.36, -0.05), (0.12, 0.45, 0.55), "#27272a"),
        box(f"{id_}-wingR", (0.28, 0.36, -0.05), (0.12, 0.45, 0.55), "#27272a"),
    ], pos, rotation=list(rot))


# ---------------------------------------------------------------------------
# 16 Distinct Blocky Marvel Environments
# ---------------------------------------------------------------------------

def env_omnipotence(extra=None) -> list[dict]:
    nodes = [
        box("omni-fl", (0, -0.2, -2), (40, 0.4, 38), "#e5c16c"),
        box("omni-back", (0, 5.5, -8.5), (28, 12, 0.5), "#fef08a"),
        cyl("omni-col1", (-4.2, 4.5, -5.5), 1.0, 9.0, "#f5d77f"),
        cyl("omni-col2", (4.2, 4.5, -5.5), 1.0, 9.0, "#f5d77f"),
        cyl("omni-col3", (-2.0, 4.5, -7.2), 0.9, 9.0, "#eab308"),
        cyl("omni-col4", (2.0, 4.5, -7.2), 0.9, 9.0, "#eab308"),
        box("omni-throne", (1.6, 1.3, -2.6), (2.2, 2.6, 1.8), "#b45309"),
        box("omni-throne-b", (1.6, 3.2, -3.3), (2.2, 2.8, 0.35), "#eab308"),
    ]
    return nodes + (extra or [])


def env_wakanda_savanna(night=False, extra=None) -> list[dict]:
    gr = "#1e1b4b" if night else "#65a30d"
    sky = "#0f172a" if night else "#7dd3fc"
    hill = "#312e81" if night else "#4d7c0f"
    tree_top = "#4c1d95" if night else "#365314"
    nodes = [
        box("wak-fl", (0, -0.2, -3), (50, 0.4, 50), gr),
        box("wak-sky", (0, 8, -18), (50, 18, 0.5), sky),
        box("wak-hill1", (-7, 2.0, -11), (12, 4.2, 5), hill),
        box("wak-hill2", (7, 2.5, -12), (14, 5.0, 5), hill),
        # Acacia trees
        cyl("aca-t1", (-4.8, 2.4, -5.5), 0.55, 4.8, "#57534e"),
        box("aca-c1", (-4.8, 5.1, -5.5), (4.6, 0.85, 3.6), tree_top),
        cyl("aca-t2", (5.2, 2.6, -6.5), 0.55, 5.2, "#57534e"),
        box("aca-c2", (5.2, 5.5, -6.5), (4.8, 0.9, 3.8), tree_top),
    ]
    if night:
        for i, (sx, sy) in enumerate([(-4, 7.5), (-1.5, 8.2), (1.2, 7.8), (3.8, 8.5), (0, 6.8)]):
            nodes.append(box(f"star-{i}", (sx, sy, -14), (0.35, 0.35, 0.1), "#e879f9"))
    else:
        nodes.append(cyl("wak-sun", (0, 7.2, -15), 4.0, 0.2, "#fde047", rotation=[1.57, 0, 0]))
    return nodes + (extra or [])


def env_stark_mansion(christmas=False, extra=None) -> list[dict]:
    nodes = [
        box("st-fl", (0, -0.15, -1), (26, 0.3, 22), "#cbd5e1"),
        box("st-back", (0, 5.2, -6.2), (24, 11.0, 0.4), "#e2e8f0"),
        box("st-win", (0, 5.0, -5.9), (12, 6.0, 0.1), "#38bdf8"),
        # Fireplace / Mantle or armor bay
        box("st-mantle", (0, 2.0, -4.6), (5.6, 4.0, 1.4), "#475569"),
        box("st-hearth", (0, 1.1, -3.95), (2.8, 2.0, 0.2), "#f97316" if christmas else "#0ea5e9"),
    ]
    if christmas:
        # Christmas tree + stockings!
        nodes.extend([
            cyl("xmas-tr", (-3.2, 1.0, -3.8), 0.45, 2.0, "#78350f"),
            box("xmas-l1", (-3.2, 2.5, -3.8), (2.6, 1.4, 2.6), "#15803d"),
            box("xmas-l2", (-3.2, 3.9, -3.8), (1.9, 1.4, 1.9), "#16a34a"),
            box("xmas-l3", (-3.2, 5.1, -3.8), (1.1, 1.2, 1.1), "#22c55e"),
            box("xmas-star", (-3.2, 6.0, -3.8), (0.55, 0.55, 0.55), "#fde047"),
            # Stockings on mantle
            box("stock-j", (-1.1, 3.1, -3.8), (0.55, 0.95, 0.22), "#dc2626"),
            box("stock-j-top", (-1.1, 3.6, -3.8), (0.62, 0.22, 0.25), "#ffffff"),
            box("stock-d", (1.1, 3.1, -3.8), (0.55, 0.95, 0.22), "#dc2626"),
            box("stock-d-top", (1.1, 3.6, -3.8), (0.62, 0.22, 0.25), "#ffffff"),
        ])
    return nodes + (extra or [])


def env_hall_of_armor(extra=None) -> list[dict]:
    nodes = [
        box("hoa-fl", (0, -0.15, -1), (26, 0.3, 22), "#334155"),
        box("hoa-back", (0, 5.2, -6.2), (24, 11, 0.4), "#1e293b"),
    ]
    for i, bx in enumerate((-4.2, -1.4, 1.4, 4.2)):
        nodes.append(box(f"bay-bg-{i}", (bx, 3.8, -5.2), (2.2, 6.6, 1.4), "#0f172a"))
        nodes.append(box(f"bay-glow-{i}", (bx, 6.8, -4.6), (1.8, 0.25, 0.4), "#38bdf8"))
        nodes.append(box(f"bay-ped-{i}", (bx, 0.25, -4.5), (2.0, 0.5, 1.6), "#64748b"))
    return nodes + (extra or [])


def env_apartment(extra=None) -> list[dict]:
    nodes = [
        box("apt-fl", (0, -0.15, -1), (22, 0.3, 18), "#856245"),
        box("apt-back", (0, 5.0, -5.5), (20, 10.5, 0.4), "#cbd5e1"),
        box("apt-win", (0, 5.4, -5.2), (4.6, 3.8, 0.1), "#93c5fd"),
        # Work desk
        box("apt-desk", (0, 1.1, -0.9), (4.6, 2.2, 1.8), "#6b4c35"),
        box("apt-top", (0, 2.26, -0.9), (4.9, 0.16, 2.0), "#8c6244"),
    ]
    return nodes + (extra or [])


def env_battlefield_ruins(orange_titan=False, extra=None) -> list[dict]:
    fl = "#9a4b26" if orange_titan else "#4b4a48"
    sky = "#c2410c" if orange_titan else "#334155"
    rk = "#7c2d12" if orange_titan else "#3f3f46"
    nodes = [
        box("bat-fl", (0, -0.2, -3), (50, 0.4, 48), fl),
        box("bat-sky", (0, 8, -17), (50, 18, 0.5), sky),
        box("bat-r1", (-5.5, 1.8, -6.5), (4.5, 3.6, 3.5), rk, rotation=[0.1, 0.3, -0.2]),
        box("bat-r2", (5.8, 2.2, -7.2), (5.0, 4.4, 3.8), rk, rotation=[-0.1, -0.2, 0.25]),
        box("bat-r3", (0.2, 1.4, -10.0), (8.5, 2.8, 3.0), rk),
        box("bat-fire1", (-3.5, 0.8, -4.5), (1.0, 1.5, 1.0), "#f97316"),
        box("bat-fire2", (4.0, 0.9, -5.5), (1.1, 1.7, 1.1), "#fb923c"),
    ]
    return nodes + (extra or [])


def env_city_street(extra=None) -> list[dict]:
    nodes = [
        box("cty-rd", (0, -0.2, -3), (46, 0.4, 44), "#475569"),
        box("cty-sw", (0, 0.05, -5.5), (46, 0.25, 6.0), "#94a3b8"),
        box("cty-b1", (-6.2, 5.5, -10.5), (6.5, 11.0, 5.0), "#64748b"),
        box("cty-b2", (0.5, 7.0, -11.5), (6.0, 14.0, 5.0), "#475569"),
        box("cty-b3", (7.0, 5.8, -10.5), (6.5, 11.6, 5.0), "#78716c"),
        box("cty-w1", (-6.2, 6.5, -7.9), (4.2, 1.4, 0.1), "#bae6fd"),
        box("cty-w2", (0.5, 8.2, -8.9), (4.0, 1.6, 0.1), "#fde68a"),
        box("cty-w3", (7.0, 6.8, -7.9), (4.2, 1.4, 0.1), "#bae6fd"),
    ]
    return nodes + (extra or [])


def env_cosmic_space(extra=None) -> list[dict]:
    nodes = [
        box("spc-bg", (0, 5, -16), (48, 28, 0.5), "#0f172a"),
        box("spc-fl", (0, -0.5, -2), (40, 0.3, 36), "#1e1b4b"),
        # Swirling purple/cyan nebula blocks
        box("neb1", (-5, 6.5, -12), (7, 5, 1), "#4c1d95", rotation=[0, 0, 0.3]),
        box("neb2", (5, 7.0, -13), (8, 5, 1), "#0e7490", rotation=[0, 0, -0.25]),
        box("neb3", (0, 3.8, -11), (6, 4, 1), "#7e22ce", rotation=[0, 0, 0.5]),
    ]
    for i, (sx, sy, col) in enumerate([(-6, 9, "#ffffff"), (-3, 7.5, "#38bdf8"), (0, 9.5, "#fde047"), (3.5, 8, "#f472b6"), (6, 9, "#ffffff")]):
        nodes.append(box(f"sp-st-{i}", (sx, sy, -14), (0.35, 0.35, 0.35), col))
    return nodes + (extra or [])


def env_helicarrier(extra=None) -> list[dict]:
    nodes = [
        box("hel-fl", (0, -0.15, -1), (26, 0.3, 22), "#334155"),
        box("hel-back", (0, 5.2, -6.2), (24, 11, 0.4), "#1e293b"),
        box("hel-win", (0, 5.8, -5.9), (14, 4.4, 0.1), "#7dd3fc"),
        # Console desk + glowing monitors
        box("hel-cons", (0, 1.15, -1.2), (6.5, 2.3, 1.7), "#475569"),
        box("hel-mon1", (-1.5, 3.0, -1.6), (1.8, 1.2, 0.12), "#0ea5e9"),
        box("hel-mon2", (1.5, 3.0, -1.6), (1.8, 1.2, 0.12), "#22c55e"),
    ]
    return nodes + (extra or [])


def env_kamar_taj(extra=None) -> list[dict]:
    nodes = [
        box("kt-fl", (0, -0.2, -2), (38, 0.4, 36), "#a8a29e"),
        box("kt-wall", (0, 4.8, -8.5), (26, 9.6, 1.5), "#b45309"),
        box("kt-roof", (0, 10.0, -8.5), (28, 1.2, 3.5), "#78350f"),
        box("kt-arch", (0, 3.0, -7.7), (4.2, 6.0, 0.4), "#451a03"),
    ]
    return nodes + (extra or [])


def env_mansion_xmen(extra=None) -> list[dict]:
    nodes = [
        box("xm-fl", (0, -0.15, -1), (26, 0.3, 22), "#784c2a"),
        box("xm-back", (0, 5.2, -6.0), (24, 11, 0.4), "#925e36"),
        box("xm-stair", (0, 1.6, -4.5), (6.5, 3.2, 2.2), "#5c391f"),
        box("xm-railL", (-3.2, 3.6, -4.0), (0.35, 2.4, 3.2), "#452915"),
        box("xm-railR", (3.2, 3.6, -4.0), (0.35, 2.4, 3.2), "#452915"),
    ]
    return nodes + (extra or [])


def env_kyln_prison(extra=None) -> list[dict]:
    nodes = [
        box("ky-fl", (0, -0.15, -1), (28, 0.3, 24), "#475569"),
        box("ky-back", (0, 5.5, -6.5), (26, 11.5, 0.4), "#334155"),
        box("ky-bar1", (-3.2, 4.5, -5.0), (0.25, 9.0, 0.25), "#94a3b8"),
        box("ky-bar2", (-1.1, 4.5, -5.0), (0.25, 9.0, 0.25), "#94a3b8"),
        box("ky-bar3", (1.1, 4.5, -5.0), (0.25, 9.0, 0.25), "#94a3b8"),
        box("ky-bar4", (3.2, 4.5, -5.0), (0.25, 9.0, 0.25), "#94a3b8"),
        box("ky-light", (0, 7.6, -4.5), (8.0, 0.35, 0.5), "#fef08a"),
    ]
    return nodes + (extra or [])


def env_morag_temple(extra=None) -> list[dict]:
    nodes = [
        box("mr-fl", (0, -0.2, -2), (34, 0.4, 32), "#3f3f46"),
        box("mr-back", (0, 5.5, -6.8), (24, 11.5, 0.8), "#27272a"),
        # Glowing carved cosmic medallion mural on back wall!
        cyl("mr-mural", (0, 4.8, -6.2), 4.6, 0.25, "#15803d", rotation=[1.57, 0, 0]),
        cyl("mr-ring", (0, 4.8, -6.05), 3.6, 0.22, "#fde047", rotation=[1.57, 0, 0]),
        # Pedestal with glowing purple Power Stone Orb!
        cyl("mr-ped", (0, 1.1, -1.8), 1.3, 2.2, "#52525b"),
        box("mr-orb", (0, 2.65, -1.8), (0.65, 0.65, 0.65), "#a855f7"),
    ]
    return nodes + (extra or [])


def env_asgard_throne(extra=None) -> list[dict]:
    nodes = [
        box("asg-fl", (0, -0.2, -2), (34, 0.4, 32), "#ca8a04"),
        box("asg-rug", (0, 0.02, 0), (3.8, 0.06, 18), "#991b1b"),
        box("asg-back", (0, 5.8, -7.8), (26, 12, 0.5), "#eab308"),
        box("asg-step", (0, 0.45, -3.2), (6.5, 0.9, 3.8), "#b45309"),
        box("asg-chair", (0, 2.2, -3.5), (2.6, 2.8, 1.8), "#f59e0b"),
        box("asg-backr", (0, 4.4, -4.3), (2.8, 3.8, 0.4), "#fde047"),
        blocky_raven("huginn", (-1.55, 2.8, -3.2), rot=(0, 0.25, 0)),
        blocky_raven("muninn", (1.55, 2.8, -3.2), rot=(0, -0.25, 0)),
    ]
    return nodes + (extra or [])


def env_sakaar_junkyard(extra=None) -> list[dict]:
    nodes = [
        box("sak-fl", (0, -0.2, -2), (42, 0.4, 40), "#a16207"),
        box("sak-j1", (-4.8, 1.8, -5.5), (4.5, 3.6, 3.2), "#dc2626", rotation=[0.1, 0.4, -0.2]),
        box("sak-j2", (4.8, 2.0, -6.0), (5.2, 4.0, 3.6), "#2563eb", rotation=[-0.2, -0.3, 0.15]),
        box("sak-j3", (0.0, 1.5, -8.5), (7.5, 3.0, 3.5), "#94a3b8"),
        # Blocky horned Bilgesnipe creature on ground!
        group("bilgesnipe", [
            box("bs-body", (0, 1.1, 0), (3.4, 1.8, 2.0), "#78716c"),
            box("bs-head", (1.9, 1.3, 0), (1.3, 1.1, 1.2), "#57534e"),
            box("bs-horn1", (2.3, 2.1, -0.45), (0.35, 1.1, 0.35), "#f5f5f4", rotation=[0.4, 0, -0.4]),
            box("bs-horn2", (2.3, 2.1, 0.45), (0.35, 1.1, 0.35), "#f5f5f4", rotation=[-0.4, 0, -0.4]),
        ], (-0.4, 0.0, -2.2)),
    ]
    return nodes + (extra or [])


def env_wakanda_throne(extra=None) -> list[dict]:
    nodes = [
        box("wt-fl", (0, -0.2, -2), (34, 0.4, 32), "#57534e"),
        box("wt-back", (0, 5.5, -7.2), (24, 11.5, 0.5), "#3f3f46"),
        box("wt-gold", (0, 4.8, -6.9), (8.0, 4.5, 0.1), "#ca8a04"),
        box("wt-throne", (0, 1.4, -3.2), (2.4, 2.8, 1.8), "#292524"),
        box("wt-backr", (0, 3.6, -4.0), (2.4, 3.2, 0.35), "#eab308"),
    ]
    return nodes + (extra or [])


# ---------------------------------------------------------------------------
# Expressive Blocky Superhero Cast (all robloxHead=True)
# ---------------------------------------------------------------------------

def hero(id_: str, color, pants, skin="#e6bd98", hair="#261c16", pos=(0, 0, 0), rot=0.0, anim="hero_pose", face="serious", **kw) -> dict:
    d = {
        "id": id_, "role": kw.pop("role", "hero"), "robloxHead": True,
        "color": color, "pants": pants, "skin": skin, "hair": hair,
        "hairStyle": kw.pop("hairStyle", "short"),
        "face": face, "position": list(pos), "rotation": rot, "animation": anim,
    }
    d.update(kw)
    return d


def thor(pos=(0, 0, 0), rot=0.0, anim="hammer_swing", face="serious", **kw):
    return hero("thor", "#1e3a8a", "#1e293b", "#f0c8a4", "#d9a441", pos, rot, anim, face, **kw)


def iron_man(pos=(0, 0, 0), rot=0.0, anim="energy_blast", face="serious", suit=True, **kw):
    if suit:
        return hero("ironman", "#b91c1c", "#991b1b", "#facc15", "#b91c1c", pos, rot, anim, face, capColor="#b91c1c", **kw)
    return hero("tony", "#1f2937", "#111827", "#e6b992", "#261c16", pos, rot, anim, face, **kw)


def cap_america(pos=(0, 0, 0), rot=0.0, anim="combat_fight", face="serious", scaled=False, **kw):
    col = "#2563eb" if scaled else "#1e3a8a"
    return hero("cap", col, "#1e293b", "#f0c8a4", "#b48342", pos, rot, anim, face, capColor="#1d4ed8", shirtStripes=scaled, stripeColor="#93c5fd", **kw)


def spiderman(pos=(0, 0, 0), rot=0.0, anim="hero_pose", face="happy", masked=True, **kw):
    if masked:
        return hero("spidey", "#dc2626", "#1d4ed8", "#dc2626", "#dc2626", pos, rot, anim, face, capColor="#b91c1c", **kw)
    return hero("peter", "#475569", "#1e293b", "#f0c8a4", "#4a3222", pos, rot, anim, face, **kw)


def thanos(pos=(0, 0, 0), rot=0.0, anim="hammer_swing", face="angry", **kw):
    return hero("thanos", "#ca8a04", "#78350f", "#9333ea", "#7e22ce", pos, rot, anim, face, scale=1.22, capColor="#eab308", **kw)


def loki(pos=(0, 0, 0), rot=0.0, anim="dynamic_talk", face="roblox_smile", **kw):
    return hero("loki", "#15803d", "#14532d", "#f1cdb0", "#111827", pos, rot, anim, face, capColor="#eab308", **kw)


def wanda(pos=(0, 0, 0), rot=0.0, anim="energy_blast", face="angry", **kw):
    return hero("wanda", "#991b1b", "#450a0a", "#f2cbb0", "#7c2d12", pos, rot, anim, face, hairStyle="bun", **kw)


def strange(pos=(0, 0, 0), rot=0.0, anim="energy_blast", face="serious", **kw):
    return hero("strange", "#1e3a8a", "#0f172a", "#ecc2a0", "#27272a", pos, rot, anim, face, **kw)


def black_panther(pos=(0, 0, 0), rot=0.0, anim="hero_pose", face="serious", suit=True, **kw):
    if suit:
        return hero("panther", "#18181b", "#09090b", "#27272a", "#18181b", pos, rot, anim, face, capColor="#581c87", **kw)
    return hero("tchalla", "#f8fafc", "#e2e8f0", "#7c4a2d", "#111827", pos, rot, anim, face, **kw)


def starlord(pos=(0, 0, 0), rot=0.0, anim="dynamic_talk", face="happy", prison=False, **kw):
    col = "#eab308" if prison else "#7f1d1d"
    pts = "#ca8a04" if prison else "#1e293b"
    return hero("starlord", col, pts, "#ecc2a0", "#784c2a", pos, rot, anim, face, shirtStripes=prison, stripeColor="#334155", **kw)


def mantis(pos=(0, 0, 0), rot=0.0, anim="sneak", face="shocked", **kw):
    return hero("mantis", "#166534", "#14532d", "#f1ccb0", "#18181b", pos, rot, anim, face, hairStyle="spiky", **kw)


def deadpool(pos=(0, 0, 0), rot=0.0, anim="wheelchair_dance", face="happy", **kw):
    return hero("deadpool", "#f8fafc", "#18181b", "#b91c1c", "#991b1b", pos, rot, anim, face,
                wheelchair=True, wheelchairColor="#eab308", **kw)


def capt_marvel(pos=(0, 0, 0), rot=0.0, anim="hero_pose", face="serious", **kw):
    return hero("marvel", "#dc2626", "#1d4ed8", "#f3cba8", "#eab308", pos, rot, anim, face, **kw)


def jane_thor(pos=(0, 0, 0), rot=0.0, anim="hero_pose", face="serious", **kw):
    return hero("jane", "#b91c1c", "#475569", "#f4cfb4", "#d9a441", pos, rot, anim, face, capColor="#cbd5e1", **kw)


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
    fov=45,
    bg="#38bdf8",
    bg_strength=0.58,
    sun_energy=2.9,
    sun_color="#fff4e0",
    fill_energy=1.15,
    rim_energy=540.0,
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


def split_beats(t0: float, t1: float, weights: list[float]) -> list[tuple[float, float]]:
    tot = sum(weights)
    out = []
    cur = t0
    for i, w in enumerate(weights):
        nxt = t1 if i == len(weights) - 1 else round(cur + (t1 - t0) * (w / tot), 3)
        out.append((round(cur, 3), nxt))
        cur = nxt
    return out


# ---------------------------------------------------------------------------
# Build all 30 Marvel Details (~105 lively, fast-cut, fluidly animated shots!)
# ---------------------------------------------------------------------------

def build_scenes() -> list[dict]:
    scenes: list[dict] = []

    L_GOLD = dict(bg="#f5d77f", bg_strength=0.62, sun_energy=3.1, sun_color="#fff4cc", fill_energy=1.2, rim_energy=560)
    L_DAY = dict(bg="#7dd3fc", bg_strength=0.60, sun_energy=3.0, sun_color="#fff6e5", fill_energy=1.18, rim_energy=540)
    L_LAB = dict(bg="#1e293b", bg_strength=0.52, sun_energy=2.8, sun_color="#dbeafe", fill_energy=1.25, rim_energy=580)
    L_RUINS = dict(bg="#475569", bg_strength=0.50, sun_energy=2.8, sun_color="#fed7aa", fill_energy=1.15, rim_energy=600)
    L_TITAN = dict(bg="#ea580c", bg_strength=0.58, sun_energy=3.2, sun_color="#ffedd5", fill_energy=1.2, rim_energy=600)
    L_SPACE = dict(bg="#1e1b4b", bg_strength=0.48, sun_energy=2.6, sun_color="#c4b5fd", fill_energy=1.25, rim_energy=620)
    L_NIGHT = dict(bg="#1e1b4b", bg_strength=0.45, sun_energy=2.4, sun_color="#ddd6fe", fill_energy=1.15, rim_energy=560)
    L_WARM = dict(bg="#9a6b48", bg_strength=0.55, sun_energy=2.9, sun_color="#ffefc9", fill_energy=1.2, rim_energy=520)

    # === #1 (0.00 - 21.92): Bast in Omnipotence City + Wakanda ===
    b = split_beats(0.00, 21.92, [0.35, 0.35, 0.30])
    scenes.append(make_scene(
        *b[0],
        env_omnipotence([sign("d1-s1", "#1 BAST IN OMNIPOTENCE", (0, 6.8, -5.0), (4.4, 0.9, 0.1), subtext="THOR: LOVE & THUNDER", bg="#78350f", border="#fde047")]),
        [
            thor((-1.5, 0, 1.0), rot=0.45, anim="dynamic_talk", face="happy",
                 keyframes=[{"t": 0.0, "pos": [-2.4, 0, 2.2], "rot": 0.5}, {"t": 1.0, "pos": [-1.2, 0, 0.6], "rot": 0.25}]),
            hero("bast", "#eab308", "#18181b", "#6b3e26", "#111827", (1.6, 0.7, -2.2), rot=-0.25, anim="sit_talk", face="serious", capColor="#18181b"),
        ],
        [0.4, 4.8, 11.4], [0.1, 3.8, -0.8], cam_end=[-0.2, 4.6, 9.6], label="d01_omnipotence_thor", **L_GOLD,
    ))
    scenes.append(make_scene(
        *b[1],
        env_omnipotence([sign("d1-s2", "BAST — WAKANDA GODDESS", (1.2, 6.2, -3.4), (4.2, 0.85, 0.1), subtext="SPOTTED IN BACKGROUND", bg="#4c1d95", border="#fde047")]),
        [hero("bast2", "#eab308", "#18181b", "#6b3e26", "#111827", (1.4, 0.7, -2.0), rot=-0.15, anim="dramatic_reveal", face="happy", capColor="#18181b")],
        [1.4, 4.6, 7.6], [1.4, 4.0, -2.0], cam_end=[1.2, 4.5, 5.8], label="d01_bast_reveal", **L_GOLD,
    ))
    scenes.append(make_scene(
        *b[2],
        env_wakanda_savanna(False, [sign("d1-s3", "WAKANDA FOREVER!", (0, 6.6, -5.0), (4.2, 0.88, 0.1), subtext="WORSHIPPING BAST", bg="#312e81", border="#c084fc")]),
        [
            black_panther((0.0, 0, 0.6), rot=0.0, anim="dramatic_reveal", face="serious",
                          keyframes=[{"t": 0.0, "pos": [-0.8, 0, 1.4], "rot": 0.3}, {"t": 1.0, "pos": [0.2, 0, 0.3], "rot": -0.1}]),
            hero("wak1", "#b91c1c", "#78350f", "#7c4a2d", "#111827", (-2.0, 0, -0.8), rot=0.4, anim="cheer", face="happy"),
            hero("wak2", "#ca8a04", "#78350f", "#6b3e26", "#111827", (2.0, 0, -0.8), rot=-0.4, anim="cheer", face="happy"),
        ],
        [0.0, 4.6, 11.4], [0.0, 3.8, -0.4], cam_end=[0.3, 4.8, 9.6], label="d01_wakanda_panther", **L_DAY,
    ))

    # === #2 (21.92 - 42.48): Tony's Christmas Stockings for JARVIS & Dum-E ===
    b = split_beats(21.92, 42.48, [0.35, 0.35, 0.30])
    dume_bot = track(group("dume", [
        cyl("dm-base", (0, 0.4, 0), 1.0, 0.8, "#64748b"),
        box("dm-arm", (0, 1.4, 0.2), (0.35, 1.4, 0.35), "#cbd5e1", rotation=[0.4, 0, 0]),
        box("dm-claw", (0, 2.2, 0.55), (0.65, 0.35, 0.45), "#f59e0b"),
    ], (1.7, 0, 0.2)), "rotation", [0, -0.4, 0], [0, 0.5, 0], 0.05, 0.95)
    scenes.append(make_scene(
        *b[0],
        env_stark_mansion(True, [dume_bot, sign("d2-s1", "#2 STARK CHRISTMAS", (0, 6.7, -4.6), (4.2, 0.88, 0.1), subtext="IRON MAN 3 — MIAMI", bg="#991b1b", border="#fde047")]),
        [iron_man((-0.8, 0, 0.4), rot=0.35, anim="dynamic_talk", face="happy", suit=False,
                  keyframes=[{"t": 0.0, "pos": [-1.8, 0, 1.2], "rot": 0.5}, {"t": 1.0, "pos": [-0.4, 0, 0.2], "rot": 0.2}])],
        [0.0, 4.6, 11.2], [0.0, 3.6, -1.2], cam_end=[0.4, 4.5, 9.4], label="d02_stark_christmas", **L_DAY,
    ))
    scenes.append(make_scene(
        *b[1],
        env_stark_mansion(True, [
            sign("st-j-lbl", "JARVIS", (-1.1, 4.5, -3.5), (1.8, 0.65, 0.08), bg="#1e3a5f", border="#38bdf8"),
            sign("st-d-lbl", "DUM-E", (1.1, 4.5, -3.5), (1.8, 0.65, 0.08), bg="#78350f", border="#fde047"),
        ]),
        [iron_man((-0.1, 0, 0.8), rot=-0.1, anim="point", face="roblox_smile", suit=False)],
        [0.0, 4.4, 9.6], [0.0, 3.8, -3.2], cam_end=[0.0, 4.3, 7.6], label="d02_stockings_closeup", **L_DAY,
    ))
    scenes.append(make_scene(
        *b[2],
        env_stark_mansion(True, [dume_bot]),
        [iron_man((-0.9, 0, 0.4), rot=0.65, anim="cheer", face="happy", suit=False)],
        [0.4, 4.4, 9.8], [0.2, 3.5, 0.0], cam_end=[-0.4, 4.5, 8.6], label="d02_tony_loves_dume", **L_DAY,
    ))

    # === #3 (42.48 - 70.80): Mark 46 Helicopter Suit Roman Numerals ("XLVI") ===
    b = split_beats(42.48, 70.80, [0.33, 0.34, 0.33])
    heli = group("heli-cab", [
        box("hc-fl", (0, 0.2, 0), (5.5, 0.3, 5.5), "#334155"),
        box("hc-back", (0, 3.2, -2.5), (5.5, 6.0, 0.3), "#1e293b"),
        box("hc-seat", (0, 1.0, -0.8), (2.2, 1.4, 1.6), "#475569"),
        box("hc-btn", (1.2, 2.0, 0.1), (0.5, 0.25, 0.5), "#ef4444"),
    ], (0, 0, 0))
    scenes.append(make_scene(
        *b[0],
        [box("sky-bg", (0, 4, -12), (40, 26, 0.5), "#60a5fa"), heli,
         sign("d3-s1", "#3 HELICOPTER SUIT", (0, 6.4, -2.2), (4.2, 0.88, 0.1), subtext="CAPTAIN AMERICA: CIVIL WAR", bg="#1e3a5f", border="#fde047")],
        [iron_man((0.0, 0.5, -0.3), rot=0.1, anim="sit_talk", face="serious", suit=False,
                  hand_targets={"right": {"from": [0.9, 2.6, 0.1], "to": [1.2, 2.15, 0.1], "start": 0.3, "end": 0.75}})],
        [0.4, 4.2, 9.2], [0.1, 3.4, -0.3], cam_end=[-0.3, 4.0, 7.6], handheld=True, label="d03_tony_heli_button", **L_DAY,
    ))
    xlvi = track(sign("xlvi-holo", "X L V I", (0, 6.25, -1.6), (3.8, 0.95, 0.08), subtext="ROMAN NUMERAL = 46", bg="#0c4a6e", border="#38bdf8"),
                 "scale", [0.65, 0.65, 0.65], [1.05, 1.05, 1.05], 0.1, 0.75)
    scenes.append(make_scene(
        *b[1],
        env_hall_of_armor([xlvi]),
        [iron_man((0.0, 0, 0.4), rot=0.0, anim="dramatic_reveal", face="happy", suit=True)],
        [0.0, 4.6, 10.6], [0.0, 4.2, -0.2], cam_end=[0.0, 4.6, 9.0], label="d03_roman_xlvi", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[2],
        env_city_street([sign("d3-s3", "MARK 46 DEPLOYED!", (0, 6.8, -5.5), (4.2, 0.88, 0.1), subtext="SUIT UP IN SECONDS", bg="#991b1b", border="#fde047")]),
        [iron_man((0.0, 0, 0.2), rot=0.15, anim="hero_fly", face="serious", suit=True,
                  keyframes=[{"t": 0.0, "pos": [-1.8, 0, 0.6], "rot": 0.4}, {"t": 1.0, "pos": [1.6, 1.2, -1.2], "rot": -0.2}])],
        [0.0, 4.8, 11.4], [0.0, 4.2, 0.0], cam_end=[0.5, 5.2, 9.8], label="d03_mark46_flight", **L_DAY,
    ))

    # === #4 (70.80 - 90.72): Peter Sewing Suit (Tobey Front + Andrew Back) ===
    b = split_beats(70.80, 90.72, [0.35, 0.35, 0.30])
    sew_mach = group("sew-mach", [
        box("sm-base", (-0.5, 2.5, -0.8), (1.4, 0.3, 0.7), "#f5f5f4"),
        box("sm-body", (-0.9, 3.0, -0.8), (0.55, 1.0, 0.6), "#e7e5e4"),
        box("sm-arm", (-0.4, 3.35, -0.8), (1.1, 0.35, 0.45), "#f5f5f4"),
        cyl("coffee-cup", (1.2, 2.65, -0.5), 0.42, 0.62, "#f8fafc"),
        box("blue-cloth", (0.2, 2.42, -0.7), (1.2, 0.12, 0.9), "#2563eb"),
        box("red-cloth", (0.4, 2.48, -0.6), (0.8, 0.10, 0.6), "#dc2626"),
    ], (0, 0, 0))
    scenes.append(make_scene(
        *b[0],
        env_apartment([sew_mach, sign("d4-s1", "#4 NEW HOMEMADE SUIT", (0, 6.6, -4.6), (4.4, 0.88, 0.1), subtext="SPIDER-MAN: NO WAY HOME", bg="#991b1b", border="#38bdf8")]),
        [spiderman((0.0, 0, -2.2), rot=0.05, anim="type", face="happy", masked=False)],
        [0.3, 4.4, 9.0], [0.0, 3.5, -1.2], cam_end=[-0.2, 4.3, 7.6], label="d04_peter_sewing", **L_WARM,
    ))
    scenes.append(make_scene(
        *b[1],
        env_city_street([sign("d4-s2", "FRONT: TOBEY  |  BACK: ANDREW", (0, 6.8, -5.5), (4.8, 0.9, 0.1), subtext="TWO UNIVERSES COMBINED", bg="#1e3a8a", border="#fde047")]),
        [
            spiderman((-1.6, 0, 0.2), rot=0.35, anim="hero_pose", face="happy", masked=True),
            spiderman((0.0, 0, 0.6), rot=0.0, anim="spin", face="happy", masked=True),
            spiderman((1.6, 0, 0.2), rot=-0.35, anim="hero_pose", face="happy", masked=True),
        ],
        [0.0, 4.6, 12.0], [0.0, 3.8, 0.2], cam_end=[0.0, 4.5, 10.2], label="d04_three_spideys_logo", **L_DAY,
    ))
    scenes.append(make_scene(
        *b[2],
        env_city_street(),
        [spiderman((0.0, 0, 0.4), rot=0.1, anim="hero_fly", face="happy", masked=True,
                   keyframes=[{"t": 0.0, "pos": [-2.2, 0.2, 0.8], "rot": 0.5}, {"t": 1.0, "pos": [2.0, 1.5, -0.5], "rot": -0.3}])],
        [0.0, 4.8, 11.4], [0.0, 4.4, 0.0], cam_end=[0.6, 5.2, 9.6], label="d04_spidey_swing", **L_DAY,
    ))

    # === #5 (90.72 - 113.50): Principal's Howling Commando Portrait ===
    b = split_beats(90.72, 113.50, [0.45, 0.55])
    portrait = group("hc-portrait", [
        box("pt-frame", (0, 5.4, -5.1), (2.6, 3.0, 0.18), "#78350f"),
        sign("pt-img", "HOWLING COMMANDO", (0, 5.4, -4.98), (2.3, 2.6, 0.06), subtext="1940s HERO", bg="#3f3f46", border="#fde047"),
    ], (0, 0, 0))
    scenes.append(make_scene(
        *b[0],
        env_apartment([portrait, sign("d5-s1", "#5 PRINCIPAL'S GRANDPA", (0, 7.4, -5.0), (4.4, 0.85, 0.1), subtext="SPIDER-MAN: HOMECOMING", bg="#1e3a5f", border="#fde047")]),
        [
            hero("principal", "#334155", "#1e293b", "#e8be98", "#27272a", (-1.1, 0, -2.1), rot=0.35, anim="point", face="angry"),
            spiderman((1.2, 0, 0.6), rot=-0.45, anim="sit_talk", face="shocked", masked=False),
        ],
        [0.2, 4.7, 10.6], [0.0, 4.0, -1.2], cam_end=[0.0, 4.9, 8.8], label="d05_detention_portrait", **L_WARM,
    ))
    scenes.append(make_scene(
        *b[1],
        env_battlefield_ruins(False, [sign("d5-s2", "1940s HOWLING COMMANDOS", (0, 6.8, -6.0), (4.6, 0.9, 0.1), subtext="MARCHING WITH CAPTAIN AMERICA", bg="#14532d", border="#fde047")]),
        [
            cap_america((0.0, 0, 0.4), rot=0.0, anim="walk", face="serious",
                        keyframes=[{"t": 0.0, "pos": [0.0, 0, -2.0], "rot": 0.0}, {"t": 1.0, "pos": [0.0, 0, 1.5], "rot": 0.0}]),
            hero("hc1", "#3f4d3b", "#273025", "#e8be98", "#27272a", (-1.9, 0, -0.4), rot=0.1, anim="walk", face="serious", capColor="#273025",
                 keyframes=[{"t": 0.0, "pos": [-1.9, 0, -2.6], "rot": 0.1}, {"t": 1.0, "pos": [-1.9, 0, 0.8], "rot": 0.1}]),
            hero("hc2", "#4b4a3b", "#27272a", "#7c4a2d", "#111827", (1.9, 0, -0.4), rot=-0.1, anim="walk", face="serious", capColor="#27272a",
                 keyframes=[{"t": 0.0, "pos": [1.9, 0, -2.6], "rot": -0.1}, {"t": 1.0, "pos": [1.9, 0, 0.8], "rot": -0.1}]),
        ],
        [0.0, 4.6, 12.0], [0.0, 3.6, 0.0], cam_end=[0.4, 4.4, 10.0], label="d05_howling_commandos", **L_RUINS,
    ))

    # === #6 (113.50 - 144.20): Cap "Man Out of Time" vs Loki -> Endgame Past ===
    b = split_beats(113.50, 144.20, [0.35, 0.35, 0.30])
    sh6 = track(cap_shield("sh6", (-0.6, 3.1, 0.6)), "position", [-0.8, 3.0, 0.6], [0.3, 3.3, 0.4], 0.1, 0.85)
    scep = track(cyl("scepter", (1.0, 3.0, 0.4), 0.16, 2.8, "#eab308", rotation=[0.4, 0, -0.4]), "position", [1.1, 3.0, 0.4], [0.2, 3.2, 0.6], 0.15, 0.85)
    scenes.append(make_scene(
        *b[0],
        env_city_street([sh6, scep, sign("d6-s1", "#6 'MAN OUT OF TIME'", (0, 6.9, -5.5), (4.4, 0.9, 0.1), subtext="CAPTAIN AMERICA VS LOKI", bg="#14532d", border="#fde047")]),
        [
            cap_america((-1.6, 0, 0.4), rot=1.0, anim="combat_fight", face="angry",
                        keyframes=[{"t": 0.0, "pos": [-2.2, 0, 0.5], "rot": 1.0}, {"t": 0.5, "pos": [-1.35, 0, 0.4], "rot": 1.05}, {"t": 1.0, "pos": [-1.8, 0, 0.5], "rot": 0.95}]),
            loki((1.6, 0, 0.4), rot=-1.0, anim="combat_fight", face="roblox_smile",
                 keyframes=[{"t": 0.0, "pos": [2.2, 0, 0.5], "rot": -1.0}, {"t": 0.5, "pos": [1.35, 0, 0.4], "rot": -1.05}, {"t": 1.0, "pos": [1.8, 0, 0.5], "rot": -0.95}]),
        ],
        [0.0, 4.7, 12.6], [0.0, 3.7, 0.3], cam_end=[0.3, 4.5, 11.0], shake=0.14, label="d06_cap_vs_loki", **L_DAY,
    ))
    scenes.append(make_scene(
        *b[1],
        env_city_street([sign("d6-s2", "HE TOOK LOKI'S WORDS TO HEART", (0, 6.8, -5.5), (4.6, 0.88, 0.1), subtext="EVERYONE HE KNEW WAS GONE", bg="#1e293b", border="#38bdf8")]),
        [cap_america((0.0, 0, 0.6), rot=0.1, anim="apologize", face="remorseful")],
        [0.2, 4.6, 9.2], [0.0, 4.0, 0.4], cam_end=[-0.2, 4.5, 7.6], label="d06_cap_reflects", **L_RUINS,
    ))
    scenes.append(make_scene(
        *b[2],
        env_apartment([sign("d6-s3", "STAYING IN THE PAST", (0, 6.6, -4.6), (4.2, 0.88, 0.1), subtext="AVENGERS: ENDGAME", bg="#78350f", border="#fde047")]),
        [
            cap_america((-0.85, 0, 0.6), rot=0.85, anim="dynamic_talk", face="happy", scaled=False),
            hero("peggy", "#b91c1c", "#7f1d1d", "#f4cfb4", "#5c3a21", (0.85, 0, 0.6), rot=-0.85, anim="cheer", face="happy", hairStyle="bun"),
        ],
        [0.0, 4.5, 10.0], [0.0, 3.8, 0.4], cam_end=[0.0, 4.6, 8.6], label="d06_cap_peggy_reunion", **L_WARM,
    ))

    # === #7 (144.20 - 175.52): Thanos Blade Blocking Thor+IronMan Laser vs Wanda ===
    b = split_beats(144.20, 175.52, [0.33, 0.34, 0.33])
    blade7 = track(thanos_blade("tb7", (0.9, 3.2, 0.3), rot=(0, 0, 0.2)), "rotation", [0, 0, 0.0], [0, 0, 6.28], 0.05, 0.95)
    sh7 = cap_shield("sh7", (-1.1, 3.1, 0.4), broken=True)
    scenes.append(make_scene(
        *b[0],
        env_battlefield_ruins(False, [blade7, sh7, sign("d7-s1", "#7 THANOS'S URU BLADE", (0, 6.9, -5.8), (4.4, 0.88, 0.1), subtext="SLICES VIBRANIUM LIKE PAPER", bg="#7f1d1d", border="#fde047")]),
        [
            cap_america((-1.5, 0, 0.5), rot=0.95, anim="shock_recoil", face="shocked"),
            thanos((1.3, 0, 0.2), rot=-0.95, anim="hammer_swing", face="angry"),
        ],
        [0.0, 4.7, 11.6], [0.0, 3.7, 0.2], cam_end=[0.3, 4.5, 9.8], shake=0.22, label="d07_thanos_slices_shield", **L_RUINS,
    ))
    beam7 = track(laser_beam("lb7", (-0.1, 3.4, 0.5), length=3.6, color="#38bdf8"), "scale", [0.8, 0.6, 0.8], [1.25, 1.1, 1.25], 0.1, 0.9)
    scenes.append(make_scene(
        *b[1],
        env_battlefield_ruins(False, [beam7, blade7, stormbreaker("sb7", (-0.6, 3.6, -0.4)), sign("d7-s2", "BARELY EVEN BENDS!", (0, 7.1, -5.8), (4.2, 0.88, 0.1), subtext="IRON MAN + THOR COMBINED LASER", bg="#1e3a8a", border="#38bdf8")]),
        [
            iron_man((-2.2, 0, 0.9), rot=1.0, anim="energy_blast", face="angry", suit=True),
            thor((-0.6, 0, -1.2), rot=0.75, anim="hammer_swing", face="angry"),
            thanos((1.7, 0, 0.3), rot=-1.0, anim="hero_pose", face="angry"),
        ],
        [0.0, 4.9, 14.2], [0.0, 3.8, 0.1], cam_end=[-0.2, 4.7, 12.6], shake=0.22, label="d07_combined_laser_block", **L_RUINS,
    ))
    scenes.append(make_scene(
        *b[2],
        env_battlefield_ruins(False, [
            thanos_blade("tb7-snap", (0.2, 3.4, 0.5), snapped=True),
            laser_beam("wanda-hex", (-0.5, 3.4, 0.6), length=2.8, color="#ef4444"),
            sign("d7-s3", "WANDA SNAPS IT IN HALF!", (0, 6.9, -5.8), (4.4, 0.88, 0.1), subtext="CHAOS MAGIC POWER", bg="#991b1b", border="#fca5a5"),
        ]),
        [
            wanda((-1.7, 0, 0.6), rot=1.0, anim="energy_blast", face="angry"),
            thanos((1.6, 0, 0.3), rot=-1.0, anim="shock_recoil", face="shocked"),
        ],
        [0.0, 4.7, 11.6], [0.0, 3.8, 0.3], cam_end=[0.0, 4.6, 9.8], shake=0.22, label="d07_wanda_snaps_blade", **L_RUINS,
    ))

    # === #8 (175.52 - 206.96): Mark III Two Helmets (Iron Monger Crushed Helmet) ===
    b = split_beats(175.52, 206.96, [0.50, 0.50])
    crushed_helm = group("crushed-helm", [
        box("ch-top", (0.8, 0.35, -1.6), (0.95, 0.42, 0.90), "#b91c1c", rotation=[0.2, 0.3, -0.3]),
        box("ch-face", (0.8, 0.38, -1.14), (0.65, 0.32, 0.08), "#facc15", rotation=[0.2, 0.3, -0.3]),
    ], (0, 0, 0))
    scenes.append(make_scene(
        *b[0],
        env_hall_of_armor([crushed_helm, sign("d8-s1", "#8 MARK III TWO HELMETS", (0, 6.8, -4.6), (4.4, 0.88, 0.1), subtext="CRUSHED HELMET ON FLOOR", bg="#991b1b", border="#fde047")]),
        [
            iron_man((-1.4, 0.5, -3.5), rot=0.1, anim="hero_pose", face="serious", suit=True),
            iron_man((1.2, 0, 0.8), rot=-0.45, anim="inspect", face="serious", suit=False,
                     keyframes=[{"t": 0.0, "pos": [1.8, 0, 1.4], "rot": -0.5}, {"t": 1.0, "pos": [0.9, 0, 0.4], "rot": -0.35}]),
        ],
        [0.2, 4.5, 10.8], [0.0, 3.4, -1.5], cam_end=[0.4, 3.8, 8.8], label="d08_mark3_two_helmets", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_city_street([sign("d8-s2", "CRUSHED BY IRON MONGER!", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="IRON MAN 1 FINAL BATTLE", bg="#334155", border="#38bdf8")]),
        [
            iron_man((-1.3, 0, 0.5), rot=1.0, anim="combat_fight", face="panicked", suit=True),
            hero("monger", "#64748b", "#475569", "#94a3b8", "#64748b", (1.4, 0, 0.3), rot=-1.0, anim="combat_fight", face="angry", scale=1.28, capColor="#475569"),
        ],
        [0.0, 4.8, 11.8], [0.0, 3.9, 0.3], cam_end=[0.3, 4.5, 10.0], shake=0.20, label="d08_iron_monger_fight", **L_RUINS,
    ))

    # === #9 (206.96 - 242.80): Thanos Luring Tony to Titan (Fearing Iron Legion) ===
    b = split_beats(206.96, 242.80, [0.35, 0.35, 0.30])
    scenes.append(make_scene(
        *b[0],
        env_hall_of_armor([sign("d9-s1", "#9 IRON LEGION ARMY", (0, 7.2, -4.6), (4.4, 0.88, 0.1), subtext="SUITS THAT FLY BY THEMSELVES", bg="#991b1b", border="#fde047")]),
        [
            iron_man((-1.9, 0.4, 0.2), rot=0.2, anim="hero_fly", face="serious", suit=True,
                     keyframes=[{"t": 0.0, "pos": [-1.9, 0.1, -1.5], "rot": 0.2}, {"t": 1.0, "pos": [-1.9, 1.5, 0.6], "rot": 0.1}]),
            iron_man((0.0, 0.6, 0.5), rot=0.0, anim="hero_fly", face="serious", suit=True,
                     keyframes=[{"t": 0.0, "pos": [0.0, 0.2, -1.2], "rot": 0.0}, {"t": 1.0, "pos": [0.0, 1.8, 0.8], "rot": 0.0}]),
            iron_man((1.9, 0.4, 0.2), rot=-0.2, anim="hero_fly", face="serious", suit=True,
                     keyframes=[{"t": 0.0, "pos": [1.9, 0.1, -1.5], "rot": -0.2}, {"t": 1.0, "pos": [1.9, 1.5, 0.6], "rot": -0.1}]),
        ],
        [0.0, 5.2, 14.0], [0.0, 4.5, 0.0], cam_end=[0.0, 5.6, 12.6], label="d09_iron_legion_launch", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_battlefield_ruins(True, [sign("d9-s2", "BAITED ONTO TITAN", (0, 6.9, -5.8), (4.2, 0.88, 0.1), subtext="THANOS FEARED TONY'S ARMY", bg="#7c2d12", border="#fde047")]),
        [
            thanos((-1.4, 0, 0.2), rot=0.95, anim="dramatic_reveal", face="roblox_smile"),
            iron_man((1.5, 0, 0.5), rot=-0.95, anim="energy_blast", face="angry", suit=True),
        ],
        [0.0, 4.8, 11.8], [0.0, 3.8, 0.2], cam_end=[0.4, 4.5, 10.0], label="d09_thanos_baits_tony", **L_TITAN,
    ))
    scenes.append(make_scene(
        *b[2],
        env_wakanda_savanna(False, [sign("d9-s3", "ARMY SENT TO WAKANDA", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="WHILE TONY WAS OFF-WORLD", bg="#14532d", border="#fde047")]),
        [
            cap_america((-1.5, 0, 0.6), rot=0.1, anim="run", face="angry",
                        keyframes=[{"t": 0.0, "pos": [-1.5, 0, -1.5], "rot": 0.1}, {"t": 1.0, "pos": [-1.5, 0, 1.8], "rot": 0.0}]),
            black_panther((0.0, 0, 0.6), rot=0.0, anim="run", face="angry",
                          keyframes=[{"t": 0.0, "pos": [0.0, 0, -1.5], "rot": 0.0}, {"t": 1.0, "pos": [0.0, 0, 2.0], "rot": 0.0}]),
            hero("bucky", "#1e293b", "#0f172a", "#e8be98", "#27272a", (1.5, 0, 0.6), rot=-0.1, anim="run", face="serious",
                 keyframes=[{"t": 0.0, "pos": [1.5, 0, -1.5], "rot": -0.1}, {"t": 1.0, "pos": [1.5, 0, 1.8], "rot": 0.0}]),
        ],
        [0.0, 4.7, 12.0], [0.0, 3.6, 0.2], cam_end=[0.0, 4.5, 10.2], shake=0.12, label="d09_wakanda_charge", **L_DAY,
    ))

    # === #10 (242.80 - 275.36): Spider-Man's Curving Webs on Falling Elevator ===
    b = split_beats(242.80, 275.36, [0.48, 0.52])
    elev = track(group("fall-elev", [
        box("el-box", (0, 0, 0), (2.4, 3.0, 2.0), "#64748b"),
        box("el-win", (0, 0.3, 1.02), (1.6, 1.3, 0.08), "#bae6fd"),
    ], (1.3, 3.5, -1.2)), "position", [1.3, 4.2, -1.2], [1.3, 1.8, -1.2], 0.05, 0.85)
    web1 = track(cyl("web-c1", (-0.3, 3.8, -0.2), 0.14, 2.8, "#f8fafc", rotation=[0.2, 0, 1.15]), "scale", [1, 0.1, 1], [1, 1.1, 1], 0.25, 0.75)
    web2 = track(cyl("web-c2", (0.5, 3.0, -0.7), 0.14, 2.2, "#f8fafc", rotation=[0.1, 0, 0.65]), "scale", [1, 0.1, 1], [1, 1.1, 1], 0.40, 0.85)
    scenes.append(make_scene(
        *b[0],
        env_city_street([sign("d10-s1", "#10 CURVING WEB SHOTS", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="BEST WEB CONTROL IN MCU", bg="#991b1b", border="#38bdf8")]),
        [spiderman((0.0, 0, 0.5), rot=0.15, anim="energy_blast", face="happy", masked=True)],
        [0.4, 4.6, 10.0], [0.0, 3.8, 0.3], cam_end=[-0.4, 4.4, 8.6], label="d10_spidey_web_modes", **L_DAY,
    ))
    scenes.append(make_scene(
        *b[1],
        env_city_street([elev, web1, web2, sign("d10-s2", "CURVES TOWARD ELEVATOR!", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="WASHINGTON MONUMENT SAVE", bg="#1e3a8a", border="#fde047")]),
        [spiderman((-1.6, 0.8, 0.4), rot=0.85, anim="energy_blast", face="shocked", masked=True)],
        [0.0, 4.8, 12.2], [0.0, 3.6, -0.4], cam_end=[0.3, 4.4, 10.6], shake=0.14, label="d10_curving_web_save", **L_DAY,
    ))

    # === #11 (275.36 - 301.92): Captain America's Comic Scale Armor ===
    b = split_beats(275.36, 301.92, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_wakanda_savanna(False, [sign("d11-s1", "#11 HIDDEN SCALE ARMOR", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="INFINITY WAR BATTLE DAMAGE", bg="#1e3a8a", border="#93c5fd")]),
        [cap_america((0.0, 0, 0.6), rot=0.1, anim="hero_pose", face="serious", scaled=False,
                     keyframes=[{"t": 0.0, "pos": [-0.8, 0, 1.0], "rot": 0.25}, {"t": 1.0, "pos": [0.3, 0, 0.5], "rot": -0.15}])],
        [0.2, 4.5, 9.8], [0.0, 3.8, 0.5], cam_end=[0.0, 4.4, 8.0], label="d11_cap_iw_damage", **L_DAY,
    ))
    scenes.append(make_scene(
        *b[1],
        env_battlefield_ruins(False, [cap_shield("sh11", (-1.1, 3.0, 0.9)), sign("d11-s2", "FULL COMIC SCALE SUIT!", (0, 6.9, -5.8), (4.4, 0.88, 0.1), subtext="REVEALED IN ENDGAME", bg="#1d4ed8", border="#fde047")]),
        [cap_america((0.0, 0, 0.5), rot=0.0, anim="dramatic_reveal", face="happy", scaled=True)],
        [0.0, 4.6, 9.6], [0.0, 3.9, 0.4], cam_end=[0.0, 4.5, 7.8], label="d11_cap_scale_reveal", **L_RUINS,
    ))

    # === #12 (301.92 - 328.20): Loki Falling Into Wormhole -> Meets Thanos ===
    b = split_beats(301.92, 328.20, [0.50, 0.50])
    worm = track(cyl("wormhole", (0, 3.2, -3.5), 4.6, 0.2, "#a855f7", rotation=[1.57, 0, 0]), "rotation", [1.57, 0, 0], [1.57, 6.28, 0], 0.0, 1.0)
    worm_in = cyl("worm-core", (0, 3.2, -3.3), 2.4, 0.22, "#38bdf8", rotation=[1.57, 0, 0])
    scenes.append(make_scene(
        *b[0],
        env_cosmic_space([worm, worm_in, sign("d12-s1", "#12 LOKI'S WORMHOLE", (0, 7.4, -5.2), (4.4, 0.88, 0.1), subtext="HOW HE SURVIVED THOR 1", bg="#4c1d95", border="#38bdf8")]),
        [loki((0.0, 1.2, 0.5), rot=0.0, anim="spin", face="panicked",
              keyframes=[{"t": 0.0, "pos": [0.0, 1.8, 1.4], "rot": 0.0}, {"t": 1.0, "pos": [0.0, 0.4, -2.5], "rot": 3.1}])],
        [0.0, 4.6, 12.0], [0.0, 3.8, -0.5], cam_end=[0.0, 4.2, 10.2], label="d12_loki_wormhole", **L_SPACE,
    ))
    scenes.append(make_scene(
        *b[1],
        env_cosmic_space([sign("d12-s2", "TRANSPORTED TO THANOS", (0, 7.2, -5.2), (4.4, 0.88, 0.1), subtext="THE DEAL THAT STARTED AVENGERS", bg="#7e22ce", border="#fde047")]),
        [
            loki((-1.4, 0, 0.8), rot=0.9, anim="apologize", face="shocked"),
            thanos((1.3, 0, -0.4), rot=-0.85, anim="dramatic_reveal", face="roblox_smile"),
        ],
        [0.0, 4.7, 11.6], [0.0, 3.8, 0.0], cam_end=[0.3, 4.6, 9.8], label="d12_loki_meets_thanos", **L_SPACE,
    ))

    # === #13 (328.20 - 367.60): Strongest MCU Shield (Vibranium < Uru < Kamar-Taj Magic) ===
    b = split_beats(328.20, 367.60, [0.33, 0.33, 0.34])
    scenes.append(make_scene(
        *b[0],
        env_battlefield_ruins(False, [cap_shield("sh13", (-0.4, 3.2, 0.7), broken=True), thanos_blade("tb13", (0.8, 3.3, 0.5)),
                                      sign("d13-s1", "#13 STRONGEST SHIELD?", (0, 6.9, -5.8), (4.4, 0.88, 0.1), subtext="URU METAL > VIBRANIUM", bg="#991b1b", border="#fde047")]),
        [
            cap_america((-1.4, 0, 0.6), rot=0.95, anim="shock_recoil", face="shocked"),
            thanos((1.4, 0, 0.3), rot=-0.95, anim="hammer_swing", face="angry"),
        ],
        [0.0, 4.7, 11.6], [0.0, 3.7, 0.3], cam_end=[0.0, 4.5, 9.8], shake=0.18, label="d13_vibranium_vs_uru", **L_RUINS,
    ))
    mand1 = track(magic_mandala("mand1", (-0.6, 3.4, 0.8), "#f97316"), "rotation", [0, 0, 0], [0, 0, 3.14], 0.0, 1.0)
    mand2 = track(magic_mandala("mand2", (1.2, 3.4, 0.6), "#f97316"), "rotation", [0, 0, 0], [0, 0, -3.14], 0.0, 1.0)
    scenes.append(make_scene(
        *b[1],
        env_kamar_taj([mand1, mand2, laser_beam("sw-b", (0.0, 3.6, 1.8), length=3.2, color="#ef4444", rot=[1.57, 0, 0]),
                       sign("d13-s2", "KAMAR-TAJ BARRIERS HOLD!", (0, 6.8, -5.8), (4.5, 0.88, 0.1), subtext="DEFENDING AGAINST SCARLET WITCH", bg="#b45309", border="#fde047")]),
        [
            strange((-1.3, 0, -0.3), rot=0.35, anim="energy_blast", face="serious"),
            hero("wong", "#78350f", "#451a03", "#e6ba94", "#18181b", (1.4, 0, -0.3), rot=-0.35, anim="energy_blast", face="angry"),
        ],
        [0.0, 4.7, 11.8], [0.0, 3.7, 0.2], cam_end=[0.2, 4.5, 10.0], shake=0.16, label="d13_kamartaj_shields", **L_WARM,
    ))
    scenes.append(make_scene(
        *b[2],
        env_kamar_taj([mand1, sign("d13-s3", "SORCERY = STRONGEST DEFENSE", (0, 6.8, -5.8), (4.6, 0.88, 0.1), subtext="DOCTOR STRANGE WINS", bg="#9a3412", border="#fde047")]),
        [
            strange((-1.3, 0, 0.4), rot=0.85, anim="hero_pose", face="serious"),
            wanda((1.5, 0, 0.4), rot=-0.95, anim="energy_blast", face="angry"),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.8, 0.3], cam_end=[-0.3, 4.5, 9.6], label="d13_strange_vs_wanda", **L_WARM,
    ))

    # === #14 (367.60 - 388.24): Mantis's Praying-Mantis Battle Stance ===
    b = split_beats(367.60, 388.24, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_cosmic_space([sign("d14-s1", "#14 MANTIS BATTLE STANCE", (0, 7.0, -5.2), (4.4, 0.88, 0.1), subtext="INFINITY WAR — KNOWHERE", bg="#14532d", border="#86efac")]),
        [
            mantis((-0.8, 0, 0.6), rot=0.45, anim="sneak", face="angry",
                   keyframes=[{"t": 0.0, "pos": [-2.0, 0, 0.6], "rot": 0.7}, {"t": 1.0, "pos": [0.2, 0, 0.6], "rot": 0.35}]),
            starlord((1.6, 0, -0.3), rot=-0.65, anim="dynamic_talk", face="shocked"),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.6, 0.2], cam_end=[0.2, 4.4, 9.4], label="d14_mantis_sneak", **L_SPACE,
    ))
    scenes.append(make_scene(
        *b[1],
        env_cosmic_space([sign("d14-s2", "REAL PRAYING MANTIS POSE!", (0, 7.0, -5.2), (4.6, 0.88, 0.1), subtext="SHE NEVER EVEN SAW ONE ON EARTH", bg="#166534", border="#fde047")]),
        [
            mantis((0.0, 0, 0.6), rot=0.1, anim="combat_fight", face="happy",
                   keyframes=[{"t": 0.0, "pos": [-0.6, 0, 0.6], "rot": 0.3}, {"t": 1.0, "pos": [0.6, 0, 0.6], "rot": -0.3}]),
        ],
        [0.0, 4.5, 9.2], [0.0, 3.8, 0.5], cam_end=[0.0, 4.4, 7.8], label="d14_mantis_funny_stance", **L_SPACE,
    ))

    # === #15 (388.24 - 423.80): "That Man Is Playing Galaga!" ===
    b = split_beats(388.24, 423.80, [0.33, 0.34, 0.33])
    galaga_scr = sign("galaga-scr", "GALAGA  HI-SCORE", (0.8, 5.4, -4.4), (3.6, 1.15, 0.1), subtext="999,950 PTS!", bg="#09090b", border="#22c55e")
    scenes.append(make_scene(
        *b[0],
        env_helicarrier([sign("d15-s1", "#15 PLAYING GALAGA!", (0, 6.8, -5.0), (4.4, 0.88, 0.1), subtext="IMPROVISED BY RDJ!", bg="#1e3a8a", border="#fde047")]),
        [
            iron_man((-1.3, 0, 0.6), rot=0.75, anim="point", face="happy", suit=False),
            hero("agent-g", "#1e293b", "#0f172a", "#ecc2a0", "#4b3828", (1.2, 0, -2.1), rot=-0.2, anim="type", face="panicked", glasses=True),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.7, -0.6], cam_end=[0.4, 4.5, 9.4], label="d15_tony_calls_out_galaga", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_helicarrier([galaga_scr]),
        [hero("agent-g2", "#1e293b", "#0f172a", "#ecc2a0", "#4b3828", (-0.6, 0, -2.0), rot=0.25, anim="type", face="happy", glasses=True)],
        [0.0, 4.6, 9.8], [0.1, 4.0, -2.0], cam_end=[0.2, 4.5, 8.2], label="d15_galaga_highscore", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[2],
        env_helicarrier([galaga_scr, sign("d15-s3", "ADDED IN POST-PRODUCTION!", (0, 6.8, -5.0), (4.5, 0.88, 0.1), subtext="COULDN'T LOSE HIS HIGH SCORE", bg="#14532d", border="#fde047")]),
        [
            iron_man((-1.5, 0, 0.8), rot=0.55, anim="laugh", face="happy", suit=False),
            hero("agent-g3", "#1e293b", "#0f172a", "#ecc2a0", "#4b3828", (1.1, 0, -2.0), rot=-0.1, anim="type", face="shocked", glasses=True),
        ],
        [0.0, 4.6, 11.0], [0.0, 3.7, -0.6], cam_end=[-0.3, 4.5, 9.6], label="d15_rdj_improv", **L_LAB,
    ))

    # === #16 (423.80 - 449.50): Thor Summoning Stormbreaker Past Captain Marvel ===
    b = split_beats(423.80, 449.50, [0.50, 0.50])
    axe16 = track(stormbreaker("sb16", (2.6, 4.2, -1.2), rot=(0, 0, 1.57)), "position", [2.8, 4.2, -1.2], [-1.0, 3.8, 0.6], 0.15, 0.65)
    scenes.append(make_scene(
        *b[0],
        env_helicarrier([axe16, sign("d16-s1", "#16 'I LIKE THIS ONE'", (0, 6.8, -5.0), (4.4, 0.88, 0.1), subtext="DIDN'T EVEN FLINCH!", bg="#1e3a8a", border="#fde047")]),
        [
            thor((-1.5, 0, 0.5), rot=0.85, anim="dramatic_reveal", face="happy"),
            capt_marvel((1.3, 0, 0.4), rot=-0.85, anim="hero_pose", face="serious"),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.8, 0.3], cam_end=[0.2, 4.5, 9.4], label="d16_thor_capt_marvel", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_asgard_throne([track(mjolnir("mj16", (2.4, 4.2, -1.0)), "position", [2.6, 4.2, -1.0], [-1.0, 3.8, 0.6], 0.15, 0.65),
                           sign("d16-s2", "REMINDS HIM OF LOKI!", (0, 6.9, -5.8), (4.4, 0.88, 0.1), subtext="SAME TRICK IN THOR: RAGNAROK", bg="#14532d", border="#fde047")]),
        [
            thor((-1.5, 0, 0.5), rot=0.85, anim="dynamic_talk", face="remorseful"),
            loki((1.3, 0, 0.4), rot=-0.85, anim="hero_pose", face="roblox_smile"),
        ],
        [0.0, 4.6, 11.4], [0.0, 3.8, 0.2], cam_end=[-0.2, 4.5, 9.6], label="d16_thor_misses_loki", **L_GOLD,
    ))

    # === #17 (449.50 - 473.36): Deadpool's Taylor Swift Cats Shirt in Professor X's Wheelchair ===
    b = split_beats(449.50, 473.36, [0.50, 0.50])
    cat_sign = sign("cat-shirt", "OLIVIA & MEREDITH", (0, 6.7, -4.8), (4.4, 0.9, 0.1), subtext="TAYLOR SWIFT'S CATS SHIRT!", bg="#9d174d", border="#fde047")
    scenes.append(make_scene(
        *b[0],
        env_mansion_xmen([sign("d17-s1", "#17 DEADPOOL'S CAT SHIRT", (0, 6.7, -4.8), (4.4, 0.88, 0.1), subtext="ROLLING IN PROF. X'S CHAIR", bg="#991b1b", border="#fde047")]),
        [deadpool((0.0, 0, 0.6), rot=0.1, anim="wheelchair_dance", face="happy",
                  keyframes=[{"t": 0.0, "pos": [-1.8, 0, 1.0], "rot": 0.6}, {"t": 0.5, "pos": [0.2, 0, 0.4], "rot": -0.2}, {"t": 1.0, "pos": [1.5, 0, 0.8], "rot": -0.5}])],
        [0.0, 4.4, 10.6], [0.0, 3.4, 0.5], cam_end=[0.3, 4.3, 8.8], label="d17_deadpool_wheelchair", **L_WARM,
    ))
    scenes.append(make_scene(
        *b[1],
        env_mansion_xmen([cat_sign]),
        [deadpool((0.0, 0, 0.7), rot=0.0, anim="wheelchair_dance", face="roblox_smile")],
        [0.0, 4.2, 8.6], [0.0, 3.5, 0.5], cam_end=[0.0, 4.4, 7.6], label="d17_taylor_swift_cats", **L_WARM,
    ))

    # === #18 (473.36 - 503.84): Guardians Prison Pants Crime Stripes ===
    b = split_beats(473.36, 503.84, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_kyln_prison([sign("d18-s1", "#18 PRISON CRIME STRIPES", (0, 6.8, -4.8), (4.4, 0.88, 0.1), subtext="GUARDIANS OF THE GALAXY", bg="#b45309", border="#fde047")]),
        [
            starlord((-1.7, 0, 0.4), rot=0.25, anim="dynamic_talk", face="happy", prison=True),
            hero("gamora", "#eab308", "#ca8a04", "#22c55e", "#18181b", (0.0, 0, 0.3), rot=0.0, anim="hero_pose", face="angry", shirtStripes=True, stripeColor="#111827"),
            hero("drax", "#eab308", "#ca8a04", "#64748b", "#475569", (1.7, 0, 0.4), rot=-0.25, anim="hero_pose", face="serious", scale=1.12, shirtStripes=True, stripeColor="#111827"),
        ],
        [0.0, 4.6, 12.2], [0.0, 3.5, 0.2], cam_end=[0.0, 4.4, 10.6], label="d18_kyln_lineup", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_kyln_prison([sign("d18-s2", "FEWEST STRIPES = FEWEST CRIMES", (0, 6.8, -4.8), (4.6, 0.88, 0.1), subtext="STAR-LORD'S RECORD MATCHES!", bg="#1e3a8a", border="#fde047")]),
        [
            starlord((0.0, 0, 0.6), rot=0.0, anim="dramatic_reveal", face="roblox_smile", prison=True,
                     keyframes=[{"t": 0.0, "pos": [-0.8, 0, 0.8], "rot": 0.3}, {"t": 1.0, "pos": [0.4, 0, 0.5], "rot": -0.2}]),
        ],
        [0.0, 4.4, 9.6], [0.0, 3.2, 0.5], cam_end=[0.0, 3.4, 7.8], label="d18_starlord_stripes", **L_LAB,
    ))

    # === #19 (503.84 - 532.16): Star-Lord's Red DNA Error -> Half-Celestial Ego ===
    b = split_beats(503.84, 532.16, [0.50, 0.50])
    dna_err = track(sign("dna-err", "DNA ERROR: UNKNOWN", (0, 5.8, -2.5), (4.2, 0.92, 0.1), subtext="NOT 100% HUMAN!", bg="#991b1b", border="#fca5a5"),
                    "scale", [0.85, 0.85, 0.85], [1.1, 1.1, 1.1], 0.1, 0.8)
    scenes.append(make_scene(
        *b[0],
        env_kyln_prison([dna_err]),
        [starlord((0.0, 0, 0.6), rot=0.0, anim="shock_recoil", face="shocked", prison=True)],
        [0.0, 4.5, 10.2], [0.0, 4.0, -0.4], cam_end=[0.0, 4.6, 8.6], label="d19_dna_error_scan", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_cosmic_space([cyl("ego-mosaic", (0, 0.05, 0), 8.5, 0.12, "#2563eb"),
                          sign("d19-s2", "HALF-CELESTIAL — SON OF EGO!", (0, 7.0, -5.2), (4.6, 0.88, 0.1), subtext="THE LIVING PLANET", bg="#1e3a8a", border="#fde047")]),
        [
            hero("ego", "#475569", "#1e293b", "#f0c8a4", "#cbd5e1", (-1.1, 0, 0.2), rot=0.65, anim="dramatic_reveal", face="happy"),
            starlord((1.3, 0, 0.5), rot=-0.75, anim="dynamic_talk", face="shocked", prison=False),
        ],
        [0.0, 4.7, 11.4], [0.0, 3.8, 0.2], cam_end=[0.3, 4.5, 9.6], label="d19_ego_celestial", **L_SPACE,
    ))

    # === #20 (532.16 - 562.08): Morag Temple Four Cosmic Entities ===
    b = split_beats(532.16, 562.08, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_morag_temple([sign("d20-s1", "#20 MORAG TEMPLE WALL", (0, 7.2, -5.5), (4.4, 0.88, 0.1), subtext="WAR MACHINE & NEBULA", bg="#14532d", border="#fde047")]),
        [
            hero("warmachine", "#475569", "#334155", "#64748b", "#475569", (-1.4, 0, 0.8), rot=0.5, anim="sneak", face="serious", capColor="#334155",
                 keyframes=[{"t": 0.0, "pos": [-2.2, 0, 1.8], "rot": 0.5}, {"t": 1.0, "pos": [-1.1, 0, 0.0], "rot": 0.3}]),
            hero("nebula", "#581c87", "#3b0764", "#38bdf8", "#1e3a8a", (1.4, 0, 0.8), rot=-0.5, anim="sneak", face="angry",
                 keyframes=[{"t": 0.0, "pos": [2.2, 0, 1.8], "rot": -0.5}, {"t": 1.0, "pos": [1.1, 0, 0.0], "rot": -0.3}]),
        ],
        [0.0, 4.7, 11.6], [0.0, 3.6, -1.2], cam_end=[0.0, 4.5, 9.6], label="d20_morag_sneak", **L_SPACE,
    ))
    scenes.append(make_scene(
        *b[1],
        env_morag_temple([sign("d20-s2", "ENTROPY • DEATH • ETERNITY • INFINITY", (0, 7.2, -5.5), (4.8, 0.9, 0.1), subtext="THE FOUR COSMIC ENTITIES", bg="#064e3b", border="#fde047")]),
        [thor((0.0, 0, 0.8), rot=0.0, anim="inspect", face="shocked")],
        [0.0, 4.9, 10.6], [0.0, 4.4, -4.0], cam_end=[0.0, 5.0, 8.6], label="d20_four_cosmic_entities", **L_SPACE,
    ))

    # === #21 (562.08 - 592.50): Cap Goodbye to Peggy & Tony Goodbye to Pepper ===
    b = split_beats(562.08, 592.50, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_helicarrier([sign("d21-s1", "#21 SAME GOODBYE THEME", (0, 6.8, -5.0), (4.4, 0.88, 0.1), subtext="CAP CALLS PEGGY BEFORE CRASH", bg="#1e3a8a", border="#93c5fd")]),
        [cap_america((0.0, 0, 0.4), rot=0.1, anim="sit_talk", face="remorseful")],
        [0.3, 4.5, 9.4], [0.0, 3.7, 0.2], cam_end=[-0.2, 4.4, 7.8], handheld=True, label="d21_cap_goodbye_peggy", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_cosmic_space([sign("d21-s2", "TONY CALLS PEPPER IN SPACE", (0, 7.0, -5.2), (4.6, 0.88, 0.1), subtext="SAME MUSIC — NO GUARANTEED RETURN", bg="#991b1b", border="#fde047")]),
        [iron_man((0.0, 0, 0.5), rot=-0.1, anim="sit_talk", face="remorseful", suit=True)],
        [-0.3, 4.5, 9.4], [0.0, 3.7, 0.3], cam_end=[0.2, 4.4, 7.8], handheld=True, label="d21_tony_goodbye_pepper", **L_SPACE,
    ))

    # === #22 (592.50 - 620.00): The Watchers & Stan Lee Informant ===
    b = split_beats(592.50, 620.00, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_city_street([sign("d22-s1", "#22 THE WATCHERS ON XANDAR", (0, 6.9, -5.5), (4.5, 0.88, 0.1), subtext="OBSERVING THE MULTIVERSE", bg="#1e3a8a", border="#38bdf8")]),
        [
            hero("watcher1", "#1d4ed8", "#1e3a8a", "#93c5fd", "#93c5fd", (-1.5, 0, 0.2), rot=0.35, anim="hero_pose", face="serious", scale=1.22),
            hero("watcher2", "#1d4ed8", "#1e3a8a", "#93c5fd", "#93c5fd", (1.5, 0, 0.2), rot=-0.35, anim="inspect", face="serious", scale=1.22),
        ],
        [0.0, 4.8, 11.8], [0.0, 4.0, 0.1], cam_end=[0.0, 4.7, 10.0], label="d22_watchers_xandar", **L_DAY,
    ))
    scenes.append(make_scene(
        *b[1],
        env_city_street([sign("d22-s2", "STAN LEE: WATCHER INFORMANT!", (0, 6.9, -5.5), (4.6, 0.88, 0.1), subtext="EXPLAINS ALL HIS MCU CAMEOS", bg="#78350f", border="#fde047")]),
        [
            hero("stanlee", "#475569", "#1e293b", "#f0c8a4", "#e2e8f0", (0.0, 0, 0.6), rot=0.1, anim="dynamic_talk", face="happy", glasses=True, capColor="#1e3a8a"),
            hero("watcher3", "#1d4ed8", "#1e3a8a", "#93c5fd", "#93c5fd", (-1.9, 0, -0.5), rot=0.65, anim="chill_nod", face="serious", scale=1.20),
            hero("watcher4", "#1d4ed8", "#1e3a8a", "#93c5fd", "#93c5fd", (1.9, 0, -0.5), rot=-0.65, anim="chill_nod", face="serious", scale=1.20),
        ],
        [0.0, 4.7, 12.2], [0.0, 3.8, 0.2], cam_end=[0.3, 4.6, 10.4], label="d22_stan_lee_informant", **L_DAY,
    ))

    # === #23 (620.00 - 652.64): Cap's "Bucky" Distraction (Crossbones -> Endgame Cap vs Cap) ===
    b = split_beats(620.00, 652.64, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_city_street([cap_shield("sh23", (-0.8, 3.1, 0.8)), sign("d23-s1", "#23 THE 'BUCKY' DISTRACTION", (0, 6.8, -5.5), (4.5, 0.88, 0.1), subtext="RUMBLOW IN CIVIL WAR", bg="#7f1d1d", border="#fde047")]),
        [
            cap_america((-1.3, 0, 0.5), rot=0.95, anim="shock_recoil", face="shocked"),
            hero("crossbones", "#18181b", "#09090b", "#d4a682", "#18181b", (1.3, 0, 0.4), rot=-0.95, anim="combat_fight", face="angry", shirtStripes=True, stripeColor="#f8fafc"),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.7, 0.3], cam_end=[0.3, 4.5, 9.4], shake=0.20, label="d23_crossbones_bucky", **L_RUINS,
    ))
    scenes.append(make_scene(
        *b[1],
        env_helicarrier([cap_shield("sh23b", (0.0, 3.2, 0.8)), sign("d23-s2", "'BUCKY IS ALIVE!'", (0, 6.8, -5.0), (4.4, 0.88, 0.1), subtext="USED IT ON HIS OWN PAST SELF!", bg="#1e3a8a", border="#fde047")]),
        [
            cap_america((-1.3, 0, 0.5), rot=0.95, anim="combat_fight", face="serious", scaled=True),
            hero("cap2012", "#2563eb", "#1d4ed8", "#f0c8a4", "#b48342", (1.3, 0, 0.5), rot=-0.95, anim="shock_recoil", face="shocked", capColor="#2563eb"),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.7, 0.4], cam_end=[-0.3, 4.5, 9.4], shake=0.16, label="d23_cap_vs_cap", **L_LAB,
    ))

    # === #24 (652.64 - 675.50): Abidjan Mission Real-World Map Coordinates ===
    b = split_beats(652.64, 675.50, [0.50, 0.50])
    map_scr = sign("map-scr", "5.3600 N, 4.0083 W", (0, 5.4, -4.6), (4.5, 1.0, 0.1), subtext="EXACT COORDS: ABIDJAN, AFRICA!", bg="#064e3b", border="#4ade80")
    scenes.append(make_scene(
        *b[0],
        env_helicarrier([sign("d24-s1", "#24 REAL MAP COORDINATES", (0, 6.9, -5.0), (4.4, 0.88, 0.1), subtext="BLACK WIDOW & HAWKEYE FILE", bg="#1e293b", border="#38bdf8")]),
        [
            hero("widow", "#18181b", "#09090b", "#f4cfb4", "#b91c1c", (-1.2, 0, 0.4), rot=0.55, anim="dynamic_talk", face="serious", hairStyle="bun"),
            hero("hawkeye", "#312e81", "#1e1b4b", "#ecc2a0", "#5c3d28", (1.2, 0, 0.4), rot=-0.55, anim="inspect", face="serious"),
        ],
        [0.0, 4.6, 11.0], [0.0, 3.8, 0.2], cam_end=[0.0, 4.5, 9.4], label="d24_widow_hawkeye", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_helicarrier([map_scr]),
        [hero("agent-map", "#1e293b", "#0f172a", "#ecc2a0", "#27272a", (0.0, 0, -0.4), rot=0.0, anim="point", face="happy")],
        [0.0, 4.7, 9.6], [0.0, 4.3, -2.5], cam_end=[0.0, 4.8, 7.8], label="d24_abidjan_coords", **L_LAB,
    ))

    # === #25 (675.50 - 705.20): Okoye Refusing to Bow to Killmonger ===
    b = split_beats(675.50, 705.20, [0.50, 0.50])
    spear = cyl("okoye-spear", (-1.1, 3.0, 0.8), 0.14, 4.2, "#eab308")
    scenes.append(make_scene(
        *b[0],
        env_wakanda_throne([spear, sign("d25-s1", "#25 OKOYE REFUSES TO BOW", (0, 6.8, -5.6), (4.4, 0.88, 0.1), subtext="ONLY ONE LEFT STANDING!", bg="#991b1b", border="#fde047")]),
        [
            hero("killmonger", "#1e3a5f", "#18181b", "#7c4a2d", "#18181b", (0.0, 0.4, -2.6), rot=0.0, anim="dramatic_reveal", face="angry"),
            hero("okoye", "#b91c1c", "#7f1d1d", "#6b3e26", "#6b3e26", (-1.6, 0, 0.7), rot=0.45, anim="hero_pose", face="angry"),
            hero("eld1", "#ca8a04", "#78350f", "#7c4a2d", "#cbd5e1", (1.6, 0, 0.7), rot=-0.45, anim="apologize", face="remorseful"),
        ],
        [0.0, 4.7, 12.0], [0.0, 3.7, -0.4], cam_end=[-0.4, 4.5, 10.0], label="d25_okoye_stands_tall", **L_WARM,
    ))
    scenes.append(make_scene(
        *b[1],
        env_wakanda_savanna(False, [sign("d25-s2", "T'CHALLA SURVIVED!", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="THE DUEL WASN'T OVER", bg="#4c1d95", border="#e879f9")]),
        [black_panther((0.0, 0, 0.6), rot=0.0, anim="dramatic_reveal", face="serious", suit=True,
                       keyframes=[{"t": 0.0, "pos": [0.0, 0, -1.2], "rot": 0.0}, {"t": 1.0, "pos": [0.0, 0, 1.0], "rot": 0.0}])],
        [0.0, 4.6, 10.4], [0.0, 3.8, 0.2], cam_end=[0.0, 4.5, 8.6], label="d25_tchalla_returns", **L_DAY,
    ))

    # === #26 (705.20 - 737.20): Bilgesnipe Monster Mentioned by Thor -> Seen on Sakaar ===
    b = split_beats(705.20, 737.20, [0.45, 0.55])
    scenes.append(make_scene(
        *b[0],
        env_helicarrier([sign("d26-s1", "#26 THE BILGESNIPE", (0, 6.8, -5.0), (4.4, 0.88, 0.1), subtext="MENTIONED IN AVENGERS 1", bg="#1e3a8a", border="#fde047")]),
        [
            thor((-1.2, 0, 0.5), rot=0.75, anim="dynamic_talk", face="happy"),
            hero("coulson", "#1f2937", "#111827", "#f0c8a4", "#5c4a3a", (1.2, 0, 0.5), rot=-0.75, anim="sit_talk", face="shocked"),
        ],
        [0.0, 4.6, 11.0], [0.0, 3.8, 0.4], cam_end=[0.2, 4.5, 9.4], label="d26_thor_coulson_talk", **L_LAB,
    ))
    scenes.append(make_scene(
        *b[1],
        env_sakaar_junkyard([sign("d26-s2", "FOUND ON SAKAAR!", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="HUGE HORNED MONSTER IN RAGNAROK", bg="#b45309", border="#fde047")]),
        [thor((1.6, 0, 0.8), rot=-0.65, anim="point", face="shocked",
              keyframes=[{"t": 0.0, "pos": [2.4, 0, 1.6], "rot": -0.75}, {"t": 1.0, "pos": [1.3, 0, 0.5], "rot": -0.55}])],
        [0.4, 4.7, 11.8], [0.2, 3.2, -0.8], cam_end=[-0.2, 4.4, 9.8], label="d26_sakaar_bilgesnipe", **L_DAY,
    ))

    # === #27 (737.20 - 768.20): Odin's Two Ravens on Asgard Throne ===
    b = split_beats(737.20, 768.20, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_asgard_throne([sign("d27-s1", "#27 ODIN'S TWO RAVENS", (0, 7.1, -5.5), (4.4, 0.88, 0.1), subtext="HUGINN & MUNINN IN ASGARD", bg="#78350f", border="#fde047")]),
        [hero("odin", "#ca8a04", "#78350f", "#f0c8a4", "#e2e8f0", (0.0, 0.9, -2.9), rot=0.0, anim="sit_talk", face="serious", scale=1.10)],
        [0.0, 4.8, 10.6], [0.0, 3.8, -2.5], cam_end=[0.0, 4.5, 8.6], label="d27_odin_throne_ravens", **L_GOLD,
    ))
    scenes.append(make_scene(
        *b[1],
        env_asgard_throne([
            track(blocky_raven("rav-fly1", (-1.5, 4.0, -1.5)), "position", [-1.6, 3.5, -2.5], [-0.8, 5.2, 0.5], 0.05, 0.9),
            track(blocky_raven("rav-fly2", (1.5, 4.0, -1.5)), "position", [1.6, 3.5, -2.5], [0.8, 5.2, 0.5], 0.05, 0.9),
            sign("d27-s2", "EYES ACROSS THE REALMS!", (0, 7.1, -5.5), (4.4, 0.88, 0.1), subtext="JUST LIKE NORSE MYTHOLOGY", bg="#1e293b", border="#fde047"),
        ]),
        [hero("odin2", "#ca8a04", "#78350f", "#f0c8a4", "#e2e8f0", (0.0, 0.9, -2.9), rot=0.0, anim="dramatic_reveal", face="serious", scale=1.10)],
        [0.0, 4.8, 11.4], [0.0, 4.1, -1.8], cam_end=[0.4, 4.6, 9.6], label="d27_ravens_flight", **L_GOLD,
    ))

    # === #28 (768.20 - 799.92): Peter's "Quit Band" Text to Happy ===
    b = split_beats(768.20, 799.92, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_city_street([sign("d28-s1", "#28 'HAPPY TOLD ME'", (0, 6.8, -5.5), (4.4, 0.88, 0.1), subtext="SPIDER-MAN: HOMECOMING", bg="#991b1b", border="#fde047")]),
        [
            iron_man((-1.3, 0, 0.5), rot=0.85, anim="point", face="angry", suit=False),
            spiderman((1.3, 0, 0.5), rot=-0.85, anim="shock_recoil", face="panicked", masked=False),
        ],
        [0.0, 4.6, 11.0], [0.0, 3.8, 0.4], cam_end=[0.3, 4.5, 9.2], label="d28_tony_calls_out_peter", **L_DAY,
    ))
    giant_phone = group("big-phone", [
        box("ph-frame", (0, 3.6, -1.2), (3.4, 5.4, 0.25), "#18181b"),
        sign("ph-msg1", "TO HAPPY:", (0, 5.0, -1.04), (3.0, 0.85, 0.06), subtext="PETER PARKER", bg="#1e3a8a", border="#38bdf8"),
        sign("ph-msg2", "'I QUIT BAND!'", (0, 3.5, -1.04), (3.0, 1.15, 0.06), subtext="SENT EARLIER IN THE FILM!", bg="#14532d", border="#86efac"),
    ], (0, 0, 0))
    scenes.append(make_scene(
        *b[1],
        env_apartment([giant_phone]),
        [spiderman((1.8, 0, 0.6), rot=-0.65, anim="dynamic_talk", face="happy", masked=False, phone=True)],
        [0.0, 4.3, 9.6], [0.1, 3.8, -0.8], cam_end=[-0.2, 4.2, 8.2], label="d28_peter_text_happy", **L_WARM,
    ))

    # === #29 (799.92 - 830.00): Black Panther Ancestral Plane Night -> Bright Day ===
    b = split_beats(799.92, 830.00, [0.50, 0.50])
    scenes.append(make_scene(
        *b[0],
        env_wakanda_savanna(True, [sign("d29-s1", "#29 ANCESTRAL PLANE: NIGHT", (0, 6.8, -5.5), (4.6, 0.88, 0.1), subtext="DARKENED BY PAST SINS", bg="#312e81", border="#c084fc")]),
        [
            black_panther((-1.1, 0, 0.5), rot=0.75, anim="apologize", face="remorseful", suit=False),
            hero("tchaka", "#4c1d95", "#312e81", "#6b3e26", "#cbd5e1", (1.3, 0, 0.2), rot=-0.85, anim="dynamic_talk", face="remorseful"),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.8, 0.2], cam_end=[0.0, 4.5, 9.4], label="d29_ancestral_night", **L_NIGHT,
    ))
    scenes.append(make_scene(
        *b[1],
        env_wakanda_savanna(False, [sign("d29-s2", "ANCESTRAL PLANE: BRIGHT DAY!", (0, 6.8, -5.5), (4.6, 0.88, 0.1), subtext="AFTER T'CHALLA HEALS WAKANDA", bg="#78350f", border="#fde047")]),
        [
            black_panther((0.0, 0, 0.6), rot=0.0, anim="dramatic_reveal", face="happy", suit=False,
                          keyframes=[{"t": 0.0, "pos": [0.0, 0, -1.0], "rot": 0.0}, {"t": 1.0, "pos": [0.0, 0, 1.0], "rot": 0.0}]),
            hero("anc1", "#eab308", "#78350f", "#7c4a2d", "#cbd5e1", (-2.1, 0, -0.8), rot=0.45, anim="cheer", face="happy"),
            hero("anc2", "#b91c1c", "#7f1d1d", "#6b3e26", "#111827", (2.1, 0, -0.8), rot=-0.45, anim="cheer", face="happy"),
        ],
        [0.0, 4.7, 11.8], [0.0, 3.9, 0.0], cam_end=[0.0, 5.0, 10.0], label="d29_ancestral_daylight", **L_GOLD,
    ))

    # === #30 (830.00 - 860.65): Mjolnir Protecting Jane Foster (+ Hotdog Thor!) ===
    b = split_beats(830.00, TOTAL_DURATION, [0.34, 0.33, 0.33])
    mj_stay = track(mjolnir("mj30-stay", (1.2, 2.2, 0.6), glowing=True), "rotation", [0, 0, -0.15], [0, 0, 0.15], 0.1, 0.9)
    scenes.append(make_scene(
        *b[0],
        env_omnipotence([hotdog_suit("hd-suit", (-1.1, 0, 0.65)), mj_stay,
                         sign("d30-s1", "#30 WHY MJOLNIR WON'T FLY", (0, 6.9, -5.0), (4.6, 0.88, 0.1), subtext="THOR IS STILL WORTHY — SO WHY?!", bg="#1e3a8a", border="#fde047")]),
        [thor((-1.1, 0, 0.5), rot=0.25, anim="dynamic_talk", face="shocked")],
        [0.0, 4.6, 11.0], [0.0, 3.6, 0.4], cam_end=[0.2, 4.5, 9.4], label="d30_hotdog_thor_mjolnir", **L_GOLD,
    ))
    mj_jane = track(mjolnir("mj30-jane", (0.2, 3.2, 0.7), glowing=True), "position", [0.2, 3.0, 0.7], [0.2, 3.6, 0.7], 0.05, 0.95)
    scenes.append(make_scene(
        *b[1],
        env_omnipotence([mj_jane, sign("d30-s2", "KEEPING JANE ALIVE", (0, 6.9, -5.0), (4.4, 0.88, 0.1), subtext="THOR'S ENCHANTMENT: PROTECT HER", bg="#991b1b", border="#38bdf8")]),
        [
            jane_thor((0.9, 0, 0.4), rot=-0.45, anim="hero_pose", face="remorseful"),
            thor((-1.6, 0, 0.5), rot=0.75, anim="apologize", face="remorseful"),
        ],
        [0.0, 4.6, 11.2], [0.0, 3.8, 0.3], cam_end=[0.0, 4.5, 9.4], label="d30_mjolnir_protects_jane", **L_GOLD,
    ))
    scenes.append(make_scene(
        *b[2],
        env_omnipotence([mj_jane, sign("d30-s3", "ALWAYS BY JANE'S SIDE", (0, 6.9, -5.0), (4.4, 0.88, 0.1), subtext="30 MARVEL DETAILS — COMPLETE!", bg="#14532d", border="#fde047")]),
        [
            jane_thor((0.9, 0, 0.4), rot=-0.45, anim="dramatic_reveal", face="happy"),
            thor((-1.5, 0, 0.5), rot=0.75, anim="cheer", face="happy"),
        ],
        [0.0, 4.6, 11.2], [0.0, 4.0, 0.2], cam_end=[0.0, 5.0, 12.6], label="d30_finale_tribute", **L_GOLD,
    ))

    # Verify contiguity & total duration
    for i in range(len(scenes) - 1):
        end_i = round(scenes[i]["start"] + scenes[i]["duration"], 3)
        nxt = round(scenes[i + 1]["start"], 3)
        assert abs(end_i - nxt) < 0.015, f"Gap at scene {i}: {end_i} vs {nxt}"
    assert abs(scenes[-1]["start"] + scenes[-1]["duration"] - TOTAL_DURATION) < 0.05
    return scenes


# ---------------------------------------------------------------------------
# Proofread ASS Subtitles from SRT
# ---------------------------------------------------------------------------

TYPO_FIXES = [
    (r"\bThor Leaven Thunder\b", "Thor: Love and Thunder"),
    (r"\bLeaven Thunder\b", "Love and Thunder"),
    (r"\bChachalla\b", "T'Challa"),
    (r"\bKilmonger\b", "Killmonger"),
    (r"\bAbbie John\b", "Abidjan"),
    (r"\bbuild snipes\b", "Bilgesnipes"),
    (r"\bbuild snipe\b", "Bilgesnipe"),
    (r"\bbuild-snipe\b", "Bilgesnipe"),
    (r"\bSikar\b", "Sakaar"),
    (r"\bIron Munger\b", "Iron Monger"),
    (r"\bX-Manch\b", "X-Mansion"),
    (r"\bX-Match\b", "X-Mansion"),
    (r"\bMantis playing Galaga\b", "man is playing Galaga"),
    (r"\brumloe\b", "Rumlow"),
    (r"\bRumlo\b", "Rumlow"),
    (r"\bColson\b", "Coulson"),
    (r"\bcroability\b", "crow ability"),
    (r"\bZandar\b", "Xandar"),
    (r"\bMorrag\b", "Morag"),
    (r"\bToby's\b", "Tobey's"),
    (r"\bin Chantman\b", "enchantment"),
    (r"\bChantman\b", "enchantment"),
    (r"\bstage for cancer\b", "stage 4 cancer"),
    (r"\bStarlord\b", "Star-Lord"),
    (r"\bHawkeye is the only one who doesn't bow\b", "Okoye is the only one who doesn't bow"),
    (r"\bprinciple\b", "principal"),
    (r"\bDummy\b", "Dum-E"),
]


def clean_caption_text(text: str) -> str:
    s = " ".join(text.strip().split())
    for pat, repl in TYPO_FIXES:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    if len(s) > 34:
        words = s.split()
        mid = len(s) // 2
        best_idx, best_diff, acc = 1, 999, 0
        for idx in range(1, len(words)):
            acc += len(words[idx - 1]) + (1 if idx > 1 else 0)
            if abs(acc - mid) < best_diff:
                best_diff, best_idx = abs(acc - mid), idx
        s = " ".join(words[:best_idx]) + r"\N" + " ".join(words[best_idx:])
    return s


def srt_ts_to_ass(ts: str) -> str:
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
Style: Hook,Arial Black,58,&H0000D7FF,&H00FFFFFF,&H000F172A,&HA0000000,-1,0,0,0,100,100,0,0,1,6,2,8,70,70,170,1
Style: Sub,Arial Black,48,&H00FFFFFF,&H0000D7FF,&H000F172A,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,72,72,245,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    raw = srt_path.read_text(encoding="utf-8")
    blocks = re.split(r"\n\s*\n", raw.strip())
    lines = [
        header,
        "Dialogue: 1,0:00:00.00,0:00:04.00,Hook,,0,0,0,,30 MARVEL DETAILS (ROBLOX 3D)",
    ]
    for blk in blocks:
        parts = blk.strip().splitlines()
        if len(parts) < 3 or "-->" not in parts[1]:
            continue
        t_start, t_end = parts[1].split("-->")
        txt = clean_caption_text(" ".join(parts[2:]))
        if txt:
            lines.append(f"Dialogue: 0,{srt_ts_to_ass(t_start)},{srt_ts_to_ass(t_end)},Sub,,0,0,0,,{txt}")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scenes = build_scenes()
    plan = {
        "title": "30 Marvel Small Details Before Doomsday — Roblox 3D",
        "duration": TOTAL_DURATION,
        "background": "#38bdf8",
        "storyboard_version": 2,
        "requires_story_review": True,
        "source_reel": "input/fb_reel_2/reel.mp4",
        "audio_source": "source_reel",
        "lazyScenes": True,
        "scenes": scenes,
    }
    plan_path = OUT_DIR / "scene_plan.json"
    plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    ass_path = OUT_DIR / "captions.ass"
    ass_path.write_text(build_ass_from_srt(SRT_PATH), encoding="utf-8")
    note = (
        "Full 14m 20s lively Roblox-style 3D adaptation of '30 Marvel Small Details To Watch Before Doomsday'.\n"
        f"Features {len(scenes)} rapid-cut fluidly animated scenes with upgraded non-stiff torso/head/limb animation curves,\n"
        "actor keyframes, custom blocky superhero props, original audio, and proofread vertical captions.\n"
    )
    (OUT_DIR / "script.txt").write_text(note, encoding="utf-8")
    print(f"Built {len(scenes)} dynamic scenes totaling {TOTAL_DURATION:.2f}s -> {plan_path}")
    print(f"Built captions -> {ass_path}")


if __name__ == "__main__":
    main()
