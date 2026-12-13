#!/usr/bin/env python3
"""Generate crisp PNG textures (signs, holo screens, fallback faces, patterns) for Blender."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def fit_text(draw: ImageDraw.ImageDraw, text: str, max_width: int, start_size: int, min_size: int = 18) -> ImageFont.ImageFont:
    for size in range(start_size, min_size - 1, -2):
        font = load_font(size, bold=True)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width:
            return font
    return load_font(min_size, bold=True)


def make_sign_png(path: Path, main_text: str, sub_text: str = "", bg: str = "#d91e36", border: str = "#ffd60a") -> None:
    w, h = 512, 192
    img = Image.new("RGBA", (w, h), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([4, 4, w - 5, h - 5], outline=border, width=12)
    main_font = fit_text(draw, main_text, 456, 56)
    mb = draw.textbbox((0, 0), main_text, font=main_font)
    mw, mh = mb[2] - mb[0], mb[3] - mb[1]
    if sub_text:
        sub_font = fit_text(draw, sub_text, 456, 30, 14)
        sb = draw.textbbox((0, 0), sub_text, font=sub_font)
        sw = sb[2] - sb[0]
        draw.text(((w - mw) / 2, 42), main_text, fill="#ffffff", font=main_font)
        draw.text(((w - sw) / 2, 118), sub_text, fill=border, font=sub_font)
    else:
        draw.text(((w - mw) / 2, (h - mh) / 2 - 4), main_text, fill="#ffffff", font=main_font)
    img.save(path)


def make_holo_png(path: Path, title: str, lines: list[str], accent: str = "#22d3ee", with_code: bool = False) -> None:
    w, h = 640, 400
    img = Image.new("RGBA", (w, h), (8, 30, 52, 215))
    draw = ImageDraw.Draw(img)
    draw.rectangle([4, 4, w - 5, h - 5], outline=accent, width=10)
    draw.rectangle([6, 6, w - 7, 74], fill=accent)
    t_font = fit_text(draw, title, 580, 44)
    tb = draw.textbbox((0, 0), title, font=t_font)
    draw.text(((w - (tb[2] - tb[0])) / 2, 16), title, fill="#04111f", font=t_font)
    if with_code:
        seed = len(title) * 31 + 5
        palette = ["#38bdf8", "#a78bfa", "#4ade80", "#facc15", "#f472b6"]
        for y in range(100, 370, 30):
            seed = (seed * 9301 + 49297) % 233280
            x = 34 + int((seed / 233280) * 3) * 30
            for _ in range(3):
                if x >= 590:
                    break
                seed = (seed * 9301 + 49297) % 233280
                bw = 40 + (seed / 233280) * 120
                seed = (seed * 9301 + 49297) % 233280
                col = palette[int((seed / 233280) * len(palette)) % len(palette)]
                draw.rectangle([x, y, min(x + bw, 600), y + 14], fill=col)
                x += int(bw) + 18
    l_font = load_font(40, bold=True)
    for i, line in enumerate(lines):
        draw.text((36, 118 + i * 70), line, fill="#ffffff", font=l_font)
    img.save(path)


def make_code_png(path: Path, seed_val: int = 3) -> None:
    w, h = 512, 512
    img = Image.new("RGBA", (w, h), "#0b1220")
    draw = ImageDraw.Draw(img)
    seed = seed_val
    palette = ["#38bdf8", "#a78bfa", "#4ade80", "#facc15", "#f472b6", "#e2e8f0"]
    for y in range(18, 512, 26):
        seed = (seed * 9301 + 49297) % 233280
        x = 20 + int((seed / 233280) * 4) * 26
        seed = (seed * 9301 + 49297) % 233280
        tokens = 2 + int((seed / 233280) * 4)
        for _ in range(tokens):
            if x >= 480:
                break
            seed = (seed * 9301 + 49297) % 233280
            bw = 30 + (seed / 233280) * 90
            seed = (seed * 9301 + 49297) % 233280
            col = palette[int((seed / 233280) * len(palette)) % len(palette)]
            draw.rectangle([x, y, min(x + bw, 492), y + 11], fill=col)
            x += int(bw) + 14
    img.save(path)


def make_stripe_png(path: Path, base: str = "#f8e49c", stripe: str = "#e6c96a") -> None:
    img = Image.new("RGBA", (128, 128), base)
    draw = ImageDraw.Draw(img)
    for x in range(4, 128, 12):
        draw.rectangle([x, 0, x + 2, 127], fill=stripe)
    img.save(path)


def make_fallback_face_png(path: Path, expression: str) -> None:
    img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    col = "#141826"
    if expression.startswith("roblox_"):
        # Classic Roblox-style face decal: crisp oval eyes, brows, and expressive mouth
        draw.ellipse([156, 178, 198, 242], fill=col)
        draw.ellipse([314, 178, 356, 242], fill=col)
        # Eye shine
        draw.ellipse([166, 190, 182, 208], fill="#ffffff")
        draw.ellipse([324, 190, 340, 208], fill="#ffffff")
        if expression == "roblox_chill":
            draw.arc([140, 146, 214, 182], start=195, end=340, fill=col, width=10)
            draw.arc([298, 146, 372, 182], start=200, end=345, fill=col, width=10)
            draw.arc([196, 286, 326, 350], start=15, end=145, fill=col, width=16)
        elif expression == "roblox_talk":
            draw.arc([142, 140, 214, 178], start=190, end=350, fill=col, width=10)
            draw.arc([298, 140, 370, 178], start=190, end=350, fill=col, width=10)
            draw.ellipse([114, 244, 168, 282], fill=(255, 165, 180, 160))
            draw.ellipse([344, 244, 398, 282], fill=(255, 165, 180, 160))
            draw.pieslice([184, 266, 328, 388], start=0, end=180, fill=col)
            draw.ellipse([218, 336, 294, 376], fill="#fb7185")
            draw.rectangle([206, 314, 306, 332], fill="#ffffff")
        else:  # roblox_smile
            draw.arc([142, 144, 214, 180], start=190, end=345, fill=col, width=10)
            draw.arc([298, 144, 370, 180], start=195, end=350, fill=col, width=10)
            draw.arc([176, 250, 336, 368], start=15, end=165, fill=col, width=18)
        img.save(path)
        return

    draw.ellipse([144, 178, 208, 242], fill=col)
    draw.ellipse([304, 178, 368, 242], fill=col)
    if expression in ("shocked", "panicked"):
        draw.ellipse([208, 296, 304, 392], fill=col)
    elif expression in ("angry", "serious", "restrained", "remorseful"):
        draw.line([(184, 350), (328, 350)], fill=col, width=20)
        if expression == "restrained":
            for x in range(200, 330, 28):
                draw.line([(x, 334), (x, 366)], fill=col, width=8)
        if expression == "angry":
            draw.line([(134, 152), (218, 174)], fill=col, width=16)
            draw.line([(378, 152), (294, 174)], fill=col, width=16)
        elif expression == "remorseful":
            draw.line([(136, 172), (214, 154)], fill=col, width=14)
            draw.line([(376, 172), (298, 154)], fill=col, width=14)
    else:
        draw.arc([188, 242, 324, 378], start=25, end=155, fill=col, width=20)
    img.save(path)


def make_kerwin_jersey_png(path: Path) -> None:
    w, h = 512, 512
    img = Image.new("RGBA", (w, h), "#172554")
    draw = ImageDraw.Draw(img)
    # Yellow/gold side stripes & neck/armhole trim
    draw.rectangle([0, 0, 28, h], fill="#facc15")
    draw.rectangle([w - 28, 0, w, h], fill="#facc15")
    draw.ellipse([140, -110, 372, 115], fill="#b9815c", outline="#facc15", width=18)
    # Bold yellow basketball lettering + #2
    f_team = fit_text(draw, "BATIRBOWL", 390, 56)
    tb = draw.textbbox((0, 0), "BATIRBOWL", font=f_team)
    draw.text(((w - (tb[2] - tb[0])) / 2, 160), "BATIRBOWL", fill="#facc15", font=f_team)
    f_num = load_font(155, bold=True)
    nb = draw.textbbox((0, 0), "2", font=f_num)
    draw.text(((w - (nb[2] - nb[0])) / 2, 245), "2", fill="#facc15", font=f_num)
    img.save(path)


def make_tita_shirt_png(path: Path) -> None:
    w, h = 512, 512
    img = Image.new("RGBA", (w, h), "#38c9db")
    draw = ImageDraw.Draw(img)
    draw.arc([152, -55, 360, 70], start=0, end=180, fill="#22a6b8", width=16)
    f_top = fit_text(draw, "ALL BRAND NEW", 320, 30)
    tb = draw.textbbox((0, 0), "ALL BRAND NEW", font=f_top)
    draw.text(((w - (tb[2] - tb[0])) / 2, 168), "ALL BRAND NEW", fill="#0f3d4c", font=f_top)
    f_big = fit_text(draw, "Roxy", 340, 112)
    bb = draw.textbbox((0, 0), "Roxy", font=f_big)
    draw.text(((w - (bb[2] - bb[0])) / 2, 224), "Roxy", fill="#164e63", font=f_big)
    img.save(path)


def make_altar_photo_png(path: Path, shirt_col: str) -> None:
    w, h = 256, 320
    img = Image.new("RGBA", (w, h), "#e2e8f0")
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 16, w - 16, h - 16], fill="#dbeafe", outline="#94a3b8", width=6)
    # Blocky portrait silhouette
    draw.rectangle([72, 175, 184, 304], fill=shirt_col)
    draw.ellipse([90, 74, 166, 158], fill="#d4a373")
    draw.arc([90, 68, 166, 118], start=180, end=360, fill="#1e293b", width=18)
    img.save(path)


def generate_for_plan(plan: dict, out_dir: Path) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, str] = {}

    def sign_key(main_text: str, sub_text: str, bg: str, border: str) -> str:
        raw = json.dumps([main_text, sub_text, bg, border], sort_keys=True)
        h = hashlib.md5(raw.encode()).hexdigest()[:12]
        p = out_dir / f"sign_{h}.png"
        if not p.exists():
            make_sign_png(p, main_text, sub_text, bg, border)
        manifest[f"sign:{raw}"] = str(p)
        return str(p)

    # Pre-generate standard fallback faces
    for expr in ("serious", "restrained", "remorseful", "roblox_chill", "roblox_talk", "roblox_smile"):
        fp = out_dir / f"face_{expr}.png"
        make_fallback_face_png(fp, expr)
        manifest[f"face:{expr}"] = str(fp)

    # Custom Roblox apparel & altar photo textures if referenced
    for sc in plan.get("scenes", []):
        for act in sc.get("actors", []):
            stex = act.get("shirtTex")
            if stex == "kerwin_jersey" and "shirt:kerwin_jersey" not in manifest:
                jp = out_dir / "shirt_kerwin_jersey.png"
                make_kerwin_jersey_png(jp)
                manifest["shirt:kerwin_jersey"] = str(jp)
            elif stex == "tita_cyan" and "shirt:tita_cyan" not in manifest:
                tp = out_dir / "shirt_tita_cyan.png"
                make_tita_shirt_png(tp)
                manifest["shirt:tita_cyan"] = str(tp)

    # Pattern for Upamate shirt + default code screen
    sp = out_dir / "stripe_upamate.png"
    make_stripe_png(sp)
    manifest["stripe_upamate"] = str(sp)
    cp = out_dir / "code_default.png"
    make_code_png(cp, 3)
    manifest["code:3"] = str(cp)

    for sc in plan.get("scenes", []):
        for prop in sc.get("props", []):
            ptype = prop.get("type")
            if ptype == 'story_stage':
                def stage_signs(nodes):
                    for node in nodes:
                        if node.get('shape') == 'sign':
                            sign_key(node.get('text',''),node.get('subtext',''),node.get('bg','#234766'),node.get('border','#ffe29b'))
                        stage_signs(node.get('children', []))
                stage_signs(prop['nodes'])
            elif ptype == "banner":
                sign_key(prop.get("text", "BANNER"), prop.get("subtext", ""), prop.get("bg", "#1d4ed8"), prop.get("border", "#facc15"))
            elif ptype == "shop_stall":
                sign_key(prop.get("text", "SHOP"), prop.get("subtext", ""), prop.get("signBg", prop.get("counter", "#f59e0b")), prop.get("signBorder", "#ffffff"))
            elif ptype == "halcon_stall":
                sign_key("HALCON PARES", "BEEF PARES & GARLIC RICE", "#b91c1c", "#facc15")
            elif ptype == "halcon_banner":
                sign_key("HALCON PARES", "FAMOUS BEEF PARES", "#b91c1c", "#facc15")
            elif ptype == "wheelchair_ramp":
                sign_key(prop.get("text", "PWD RAMP"), prop.get("subtext", "KEEP CLEAR"), "#0369a1", "#facc15")
            elif ptype == "door":
                sign_key(prop.get("label", "DOOR"), prop.get("destination", "WRONG PLACE"), prop.get("color", "#ffcc29"), "#facc15")
            elif ptype == "folded_town":
                sign_key("TOWN IN A BOX", "DO NOT OPEN", "#7c2d12", "#facc15")
            elif ptype == "bakery_story_set":
                sign_key("BAKERY", "FRESH BREAD", "#6b3425", "#f2c894")
            elif ptype == "elevator_story_set":
                lobby = prop.get("location") == "lobby"
                label = "CONDO LOBBY" if lobby else f"FLOOR {prop.get('floor', '08')}"
                sign_key(label, "", "#1a2533", "#e2e8f0")
            elif ptype == "sleep_vending_set":
                sign_key("OAK CORNER", "APARTMENTS", "#1e293b", "#facc15")
                sign_key("SLEEP +1H", prop.get("marqueeSub", "1 COIN = 60 MIN"), "#0369a1", "#38bdf8")
                sign_key("FINE PRINT", "PAID IN DAYLIGHT", "#7c2d12", "#facc15")
                sign_key("THANK YOU!", "NIGHT SHIFT", "#ca8a04", "#fef08a")
            elif ptype == "elm_signal_set":
                sign_key("ELM ST CAFE", "OPEN DAILY", "#7c2d12", "#facc15")
                sign_key("CITY PRESS", "NEWSSTAND", "#1e3a8a", "#93c5fd")
                sign_key(
                    prop.get("signalTitle", "WAIT: CONFESS"),
                    prop.get("signalSub", "SPEAK INTO MIC"),
                    prop.get("signalBg", "#7f1d1d"),
                    prop.get("signalBorder", "#f87171"),
                )
                sign_key("SECRETS: 412", "GOSSIP LEDGER", "#064e3b", "#4ade80")
            elif ptype == "hospital_bed":
                raw = json.dumps(["VITALS: OK", ["HR: 78 BPM", "RECOVERY"], "#22c55e", False])
                hp = out_dir / f"holo_{hashlib.md5(raw.encode()).hexdigest()[:12]}.png"
                if not hp.exists():
                    make_holo_png(hp, "VITALS: OK", ["HR: 78 BPM", "RECOVERY"], "#22c55e", False)
                manifest[f"holo:{raw}"] = str(hp)
            elif ptype == "holo_screen":
                raw = json.dumps([prop.get("text", "SYSTEM"), prop.get("lines", []), prop.get("color", "#22d3ee"), bool(prop.get("code"))])
                hp = out_dir / f"holo_{hashlib.md5(raw.encode()).hexdigest()[:12]}.png"
                if not hp.exists():
                    make_holo_png(hp, prop.get("text", "SYSTEM"), prop.get("lines", []), prop.get("color", "#22d3ee"), bool(prop.get("code")))
                manifest[f"holo:{raw}"] = str(hp)
            elif ptype == "laptop":
                seed_val = int(prop.get("seed", 3))
                lp = out_dir / f"code_{seed_val}.png"
                if not lp.exists():
                    make_code_png(lp, seed_val)
                manifest[f"code:{seed_val}"] = str(lp)
            elif ptype == "vigil_tent_set":
                for idx_p, scol in ((1, "#2563eb"), (2, "#dc2626")):
                    ap = out_dir / f"altar_photo_{idx_p}.png"
                    if not ap.exists():
                        make_altar_photo_png(ap, scol)
                    manifest[f"altar_photo:{idx_p}"] = str(ap)

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()
    plan = json.loads(args.scene.read_text(encoding="utf-8"))
    generate_for_plan(plan, args.out_dir)


if __name__ == "__main__":
    main()
