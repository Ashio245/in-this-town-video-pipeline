#!/usr/bin/env python3
"""Build scene_plan.json and captions.ass for the Roblox-style remake of Facebook Reel 2249179032572848."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "output" / "roblox_remake"


def make_actors(kerwin_anim: str, tita_anim: str, kerwin_yaw: float = 0.0, tita_face: str = "roblox_talk") -> list[dict]:
    return [
        {
            "id": "kerwin",
            "role": "young_man",
            "robloxHead": True,
            "sleeveless": True,
            "shirtTex": "kerwin_jersey",
            "color": "#172554",
            "pants": "#111827",
            "skin": "#b9815c",
            "hair": "#ff5a1f",
            "hairStyle": "orange_fade",
            "face": "roblox_chill",
            "position": [-0.92, 0.0, -0.35],
            "rotation": 0.14,
            "scale": 1.07,
            "animation": kerwin_anim,
            "headYaw": kerwin_yaw,
        },
        {
            "id": "tita",
            "role": "host",
            "robloxHead": True,
            "shortSleeves": True,
            "shirtTex": "tita_cyan",
            "color": "#38c9db",
            "pants": "#1e293b",
            "skin": "#c78f6a",
            "hair": "#231c1a",
            "hairStyle": "bun",
            "glasses": True,
            "glassesColor": "#e2e8f0",
            "face": tita_face,
            "position": [0.95, 0.0, 1.15],
            "rotation": -0.18,
            "scale": 0.96,
            "animation": tita_anim,
        },
    ]


def build_scene_plan() -> dict:
    # Continuous 14.21s selfie-style vigil tent scene matching every beat of the original reel
    base_props = [{"type": "vigil_tent_set"}]
    cam_start = [0.18, 4.25, 8.20]
    cam_mid = [0.14, 4.22, 8.00]
    cam_end = [0.22, 4.20, 7.50]
    tgt_main = [-0.04, 4.38, -0.35]
    tgt_end = [0.04, 4.34, -0.15]

    scenes = [
        # 0.00 - 2.60: "Ah, uncle ni Rene, kapatid ni Rubilyn..."
        {
            "start": 0.0,
            "duration": 2.6,
            "environment": "story",
            "background": "#0b132b",
            "bgStrength": 0.25,
            "sunEnergy": 0.85,
            "sunColor": "#dbeafe",
            "fillEnergy": 0.95,
            "rimEnergy": 360.0,
            "camera": "selfie",
            "cameraPosition": cam_start,
            "cameraTarget": tgt_main,
            "fov": 52,
            "handheld": True,
            "props": base_props,
            "actors": make_actors("chill_nod", "selfie_wave", kerwin_yaw=-0.05, tita_face="roblox_talk"),
        },
        # 2.60 - 5.30: "...ah... Paki-follow guys..." -> Kerwin fixes his orange hair!
        {
            "start": 2.6,
            "duration": 2.7,
            "environment": "story",
            "background": "#0b132b",
            "bgStrength": 0.25,
            "sunEnergy": 0.85,
            "sunColor": "#dbeafe",
            "fillEnergy": 0.95,
            "rimEnergy": 360.0,
            "camera": "selfie",
            "cameraPosition": cam_start,
            "cameraEndPosition": cam_mid,
            "cameraTarget": tgt_main,
            "fov": 52,
            "handheld": True,
            "props": base_props,
            "actors": make_actors("hair_fix", "selfie_wave", tita_face="roblox_talk"),
        },
        # 5.30 - 7.75: "...si... Pangalan mo?" -> Tita points/turns toward Kerwin
        {
            "start": 5.3,
            "duration": 2.45,
            "environment": "story",
            "background": "#0b132b",
            "bgStrength": 0.25,
            "sunEnergy": 0.85,
            "sunColor": "#dbeafe",
            "fillEnergy": 0.95,
            "rimEnergy": 360.0,
            "camera": "selfie",
            "cameraPosition": cam_mid,
            "cameraTarget": tgt_main,
            "fov": 52,
            "handheld": True,
            "props": base_props,
            "actors": make_actors("hair_fix", "selfie_point", tita_face="roblox_talk"),
        },
        # 7.75 - 9.20: "Kerwin." -> Kerwin lowers arm and nods to camera
        {
            "start": 7.75,
            "duration": 1.45,
            "environment": "story",
            "background": "#0b132b",
            "bgStrength": 0.25,
            "sunEnergy": 0.85,
            "sunColor": "#dbeafe",
            "fillEnergy": 0.95,
            "rimEnergy": 360.0,
            "camera": "selfie",
            "cameraPosition": cam_mid,
            "cameraTarget": tgt_main,
            "fov": 52,
            "handheld": True,
            "props": base_props,
            "actors": make_actors("chill_nod", "selfie_point", kerwin_yaw=0.04, tita_face="roblox_smile"),
        },
        # 9.20 - 14.21: "Si Kerwin o, ha. Kapatid ni Rubilyn, uncle ni Bobet." -> selfie lean-in
        {
            "start": 9.2,
            "duration": 5.01,
            "environment": "story",
            "background": "#0b132b",
            "bgStrength": 0.25,
            "sunEnergy": 0.85,
            "sunColor": "#dbeafe",
            "fillEnergy": 0.95,
            "rimEnergy": 360.0,
            "camera": "selfie",
            "cameraPosition": cam_mid,
            "cameraEndPosition": cam_end,
            "cameraTarget": tgt_main,
            "cameraEndTarget": tgt_end,
            "fov": 52,
            "handheld": True,
            "props": base_props,
            "actors": make_actors("chill_nod", "selfie_wave", kerwin_yaw=0.0, tita_face="roblox_talk"),
        },
    ]

    return {
        "title": "Kapatid sa Mama ni Rene (Roblox Style)",
        "duration": 14.21,
        "background": "#0b132b",
        "scenes": scenes,
    }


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
Style: Sticker,Arial Rounded MT Bold,42,&H00141826,&H00141826,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,18,0,4,56,420,90,1
Style: Dialogue,Arial Black,62,&H00FFFFFF,&H0000D7FF,&H000F172A,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,80,80,360,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = [
        # Original reel white sticker on mid-left
        (0.00, 14.21, "Sticker", "Kapatid sa mama ni\\Nrene"),
        # Beat-synced dialogue captions
        (0.05, 2.55, "Dialogue", "Ah, uncle ni Rene,"),
        (2.55, 4.45, "Dialogue", "kapatid ni Rubilyn, ah..."),
        (4.45, 6.55, "Dialogue", "Paki-follow guys si..."),
        (6.55, 7.65, "Dialogue", "Pangalan mo?"),
        (7.65, 8.90, "Dialogue", "{\\c&H0038BDF8&}Kerwin."),
        (8.90, 11.40, "Dialogue", "Si Kerwin o, ha."),
        (11.40, 14.21, "Dialogue", "Kapatid ni Rubilyn, uncle ni Bobet."),
    ]
    lines = [header]
    for st, en, style, text in events:
        lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},{style},,0,0,0,,{text}")
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plan = build_scene_plan()
    (OUT_DIR / "scene_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (OUT_DIR / "captions.ass").write_text(build_ass_captions(), encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'scene_plan.json'} and {OUT_DIR / 'captions.ass'}")


if __name__ == "__main__":
    main()
