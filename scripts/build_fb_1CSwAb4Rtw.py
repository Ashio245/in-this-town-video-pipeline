"""Generate stylized Roblox textures and frozen motion/choreography plan for fb_1CSwAb4Rtw."""
from pathlib import Path
import json
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "input/fb_1CSwAb4Rtw"
O = ROOT / "output/fb_1CSwAb4Rtw_roblox"
TEX = O / "tex"
TEX.mkdir(parents=True, exist_ok=True)


def make_textures():
    rng = random.Random(42)

    # 1. Eyes (neutral & happy smile eyes) + animated mouth
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x in [176, 336]:
        # Classic sharp expressive Roblox eyes with subtle white glint
        d.ellipse((x - 24, 200, x + 24, 260), fill=(20, 22, 26, 255))
        d.ellipse((x - 10, 210, x + 2, 224), fill=(245, 248, 255, 230))
        d.line((x - 32, 174, x + 28, 170), fill=(24, 22, 20, 255), width=11)
    im.save(TEX / "eyes_neutral.png")

    im_h = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    dh = ImageDraw.Draw(im_h)
    for x in [176, 336]:
        dh.ellipse((x - 24, 198, x + 24, 256), fill=(20, 22, 26, 255))
        dh.ellipse((x - 9, 208, x + 3, 222), fill=(248, 250, 255, 235))
        dh.line((x - 32, 168, x + 28, 165), fill=(24, 22, 20, 255), width=10)
    # Warm wide smile for the thumbs-up finale
    dh.arc((186, 290, 326, 376), start=12, end=168, fill=(24, 22, 24, 255), width=14)
    im_h.save(TEX / "eyes_happy.png")

    im_m = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    dm = ImageDraw.Draw(im_m)
    dm.rounded_rectangle((12, 10, 244, 118), radius=46, fill=(38, 24, 28, 255))
    dm.rounded_rectangle((46, 18, 210, 44), radius=10, fill=(238, 236, 230, 255))
    im_m.save(TEX / "mouth.png")

    # 2. Fiery Anime Flame Graphic T-Shirt Texture (orange/red/gold flames + purple energy + yellow lower graphic)
    W, H = 512, 512
    shirt = Image.new("RGB", (W, H), (30, 22, 34))
    ds = ImageDraw.Draw(shirt)
    # Purple cosmic swirls upper/sides
    for _ in range(42):
        cx = rng.randint(-20, W + 20)
        cy = rng.randint(0, int(H * 0.72))
        rx = rng.randint(24, 88)
        ry = rng.randint(24, 96)
        col = rng.choice([(106, 42, 152), (144, 62, 186), (72, 32, 116), (218, 184, 238)])
        ds.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=col)
    # Bright white/cream anime central figure/cloud burst
    ds.ellipse((150, 40, 365, 265), fill=(240, 232, 228))
    ds.ellipse((180, 68, 336, 228), fill=(224, 154, 108))
    ds.ellipse((165, 110, 265, 200), fill=(248, 242, 236))
    # Blazing orange, red, and yellow flame tongues across chest & lower torso
    for _ in range(75):
        fx = rng.randint(0, W)
        fy = rng.randint(110, H - 30)
        fw = rng.randint(18, 64)
        fh = rng.randint(40, 140)
        col = rng.choice([
            (236, 94, 24), (250, 148, 28), (212, 46, 22),
            (255, 198, 42), (168, 32, 18), (255, 230, 112),
        ])
        pts = [(fx, fy - fh // 2), (fx - fw // 2, fy + fh // 2), (fx + fw // 2, fy + fh // 2)]
        ds.polygon(pts, fill=col)
    # Bold blocky yellow-gold graphic band near bottom hem (evoking source's yellow graphic lettering)
    ds.rectangle((70, 396, 442, 434), fill=(248, 202, 42))
    ds.rectangle((105, 442, 408, 480), fill=(252, 214, 52))
    for gx in range(88, 425, 36):
        ds.rectangle((gx, 404, gx + 12, 428), fill=(40, 20, 16))
    for gx in range(122, 395, 42):
        ds.rectangle((gx, 450, gx + 14, 474), fill=(40, 20, 16))
    shirt = shirt.filter(ImageFilter.GaussianBlur(radius=1.1))
    shirt.save(TEX / "luffy_shirt.png")

    # 3. Galvanized Wall Stickers Cluster Decal (transparent background)
    st = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    dst = ImageDraw.Draw(st)
    sticker_cols = [
        (242, 242, 238, 240), (242, 196, 56, 240), (222, 68, 62, 240),
        (58, 148, 218, 240), (68, 184, 108, 240), (235, 132, 168, 240),
        (46, 52, 62, 235), (248, 235, 192, 240),
    ]
    for _ in range(52):
        sx = rng.randint(18, 460)
        sy = rng.randint(24, 450)
        sw = rng.randint(16, 44)
        sh = rng.randint(16, 42)
        c = rng.choice(sticker_cols)
        dst.rounded_rectangle((sx, sy, sx + sw, sy + sh), radius=4, fill=c, outline=(50, 56, 62, 200), width=2)
        inner = rng.choice(sticker_cols)
        dst.rectangle((sx + 5, sy + 5, sx + sw - 5, sy + sh - 5), fill=inner)
    st.save(TEX / "wall_stickers.png")

    # 4. Chicharon / Crispy Chopped Toppings Base Texture
    ch = Image.new("RGB", (512, 512), (104, 86, 52))
    dch = ImageDraw.Draw(ch)
    for _ in range(950):
        x = rng.randint(0, 512)
        y = rng.randint(0, 512)
        rw = rng.randint(8, 24)
        rh = rng.randint(8, 22)
        c = rng.choice([
            (182, 158, 102), (162, 136, 84), (202, 178, 118),
            (132, 108, 66), (92, 74, 44), (214, 190, 132),
        ])
        dch.rounded_rectangle((x - rw // 2, y - rh // 2, x + rw // 2, y + rh // 2), radius=3, fill=c, outline=(74, 58, 34))
    ch.save(TEX / "chicharon_tex.png")

    # 5. Pares / Taba (Glistening Golden-Cream Pork Fat Cubes) Base Texture
    tb = Image.new("RGB", (512, 512), (146, 116, 56))
    dtb = ImageDraw.Draw(tb)
    for _ in range(1100):
        x = rng.randint(0, 512)
        y = rng.randint(0, 512)
        rw = rng.randint(10, 26)
        rh = rng.randint(10, 24)
        c = rng.choice([
            (226, 206, 146), (212, 186, 122), (238, 224, 174),
            (192, 162, 98), (168, 134, 72), (242, 232, 188),
        ])
        dtb.rounded_rectangle((x - rw // 2, y - rh // 2, x + rw // 2, y + rh // 2), radius=4, fill=c, outline=(126, 94, 44))
    tb.save(TEX / "taba_tex.png")

    # 6. Rich Dark Amber-Brown Pares Broth Texture (with glistening oil droplets & floating bits)
    br = Image.new("RGB", (512, 512), (108, 64, 16))
    dbr = ImageDraw.Draw(br)
    for _ in range(320):
        x = rng.randint(0, 512)
        y = rng.randint(0, 512)
        r = rng.randint(6, 36)
        c = rng.choice([(126, 78, 20), (92, 52, 12), (148, 94, 24), (78, 44, 10)])
        dbr.ellipse((x - r, y - r, x + r, y + r), fill=c)
    for _ in range(90):
        x = rng.randint(24, 488)
        y = rng.randint(24, 488)
        r = rng.randint(4, 11)
        dbr.rounded_rectangle((x - r, y - r, x + r, y + r), radius=3, fill=(216, 188, 122))
    br = br.filter(ImageFilter.GaussianBlur(radius=0.8))
    br.save(TEX / "broth_tex.png")

    # 7. Fluffy White Steamed Rice Texture
    rc = Image.new("RGB", (512, 512), (238, 236, 222))
    drc = ImageDraw.Draw(rc)
    for _ in range(4500):
        x = rng.randint(0, 512)
        y = rng.randint(0, 512)
        dx = rng.randint(-5, 5)
        dy = rng.randint(-5, 5)
        c = rng.choice([(248, 247, 238), (226, 222, 204), (242, 240, 228), (216, 210, 190)])
        drc.line((x, y, x + dx, y + dy), fill=c, width=2)
    rc.save(TEX / "rice_tex.png")


def build_plan():
    j = json.loads((P / "motion.json").read_text())
    rows = j["frames"]
    fps = float(j["fps"])
    duration = len(rows) / fps

    # Compute smooth broth reveal progress [0..1] for 40..53s based on source progression
    broth_keys = [
        (0.0, 0.0), (41.9, 0.0), (42.6, 0.14), (43.5, 0.34),
        (44.5, 0.54), (45.8, 0.78), (47.2, 0.94), (48.5, 0.96),
        (52.8, 0.96), (53.6, 0.0), (duration + 0.5, 0.0),
    ]
    bt = [k[0] for k in broth_keys]
    bv = [k[1] for k in broth_keys]

    # Vendor visibility spans (hidden during pot0 close-up, yellow-table close-up, and 3-frame black dips)
    for r in rows:
        t = r["t"]
        vis = (
            (4.15 <= t <= 8.70)
            or (11.15 <= t <= 12.15)
            or (12.25 <= t <= 39.78)
            or (39.88 <= t <= duration + 0.1)
        )
        r["vendor_visible"] = bool(vis)
        r["black_dip"] = bool((12.16 <= t <= 12.24) or (39.79 <= t <= 39.87))
        r["broth_open"] = round(float(np.interp(t, bt, bv)), 4)

    # Smooth vendor visual scale track (in ortho units where ~3.2 is standard mid-shot)
    # Measured directly from vendor head/torso size across the 61.5s source video
    scale_keys = [
        (0.0, 3.0), (4.2, 2.7), (5.5, 2.8), (7.0, 3.3), (8.2, 4.3), (8.7, 4.4),
        (11.2, 4.6), (12.1, 3.8),
        (12.3, 3.4), (14.5, 3.0), (17.0, 2.8), (19.5, 2.6), (20.5, 3.2), (21.5, 2.8), (24.0, 2.9),
        (25.0, 2.8), (27.5, 2.8), (29.5, 3.8), (31.0, 3.6), (32.5, 2.9), (36.0, 2.9), (38.5, 2.8), (39.7, 3.1),
        (39.9, 3.8), (42.5, 3.9), (45.0, 3.7), (48.0, 3.6), (50.0, 4.0), (52.0, 2.9), (53.2, 2.7),
        (54.5, 4.3), (57.0, 4.2), (59.5, 3.6), (61.5, 3.6),
    ]

    # Pot 0 (initial chicharon pot 0.0-4.15s) screen track: [t, nx, ny, scale]
    pot0_keys = [
        (0.0, 0.50, 0.72, 2.20),
        (0.7, 0.52, 0.68, 2.15),
        (1.5, 0.50, 0.62, 2.35),
        (2.4, 0.52, 0.60, 2.05),
        (3.1, 0.66, 0.62, 1.18),
        (3.8, 0.65, 0.62, 1.15),
        (4.15, 0.66, 0.64, 1.10),
    ]

    # Yellow table (8.7-12.15s) screen track: [t, nx, ny, scale]
    ytable_keys = [
        (8.70, 0.62, 0.58, 0.95),
        (9.20, 0.60, 0.56, 1.05),
        (10.00, 0.46, 0.60, 1.58),
        (10.55, 0.46, 0.60, 1.60),
        (11.10, 0.62, 0.62, 1.05),
        (11.50, 0.88, 0.82, 0.78),
        (12.15, 0.96, 0.88, 0.72),
    ]

    # Main counter stage track (12.23-61.47s): [t, pan_x, pan_y, zoom]
    # pan_x = 0 centers Pot 1 (pares/taba); pan_x = -6.2 centers Pot 2 (white rice)
    main_stage_keys = [
        (12.23, 0.0, 0.0, 1.00),
        (16.50, 0.0, 0.0, 1.00),
        (19.50, 0.0, 0.1, 1.05),
        (20.45, 0.0, 2.5, 1.68),
        (20.85, 0.0, 1.8, 1.48),
        (21.40, 0.0, 0.0, 1.02),
        (23.80, -0.4, 0.0, 1.00),
        (24.60, -4.0, 0.0, 1.02),
        (25.40, -6.2, 0.0, 1.04),
        (27.80, -6.2, 0.0, 1.04),
        (29.30, -6.2, 0.9, 1.28),
        (31.20, -6.2, 0.8, 1.24),
        (32.50, -6.2, 0.2, 1.08),
        (37.50, -6.2, -0.1, 1.02),
        (39.75, -6.2, -0.3, 1.00),
        # Black dip -> back to Pot 1 (pares/taba) closer overhead view
        (39.88, 0.0, 0.6, 1.22),
        (42.50, 0.0, 0.6, 1.22),
        (45.00, 0.0, 0.4, 1.14),
        (48.00, 0.0, 0.3, 1.10),
        (51.50, 0.0, 0.2, 1.06),
        (52.80, -0.4, -0.2, 0.96),
        (53.60, -0.6, -2.5, 0.95),
        (54.50, -0.2, -4.2, 1.04),
        (58.00, -0.2, -4.2, 1.04),
        (60.00, -4.0, -3.9, 1.00),
        (61.50, -4.8, -3.9, 1.00),
    ]

    # Walkthrough background pan (4.15-8.7s & 11.2-12.15s): [t, pan_x, pan_y, zoom]
    walk_stage_keys = [
        (4.15, -5.2, -1.6, 0.95),
        (5.50, -4.8, -1.8, 0.98),
        (7.00, -4.5, -1.9, 1.02),
        (8.20, -4.2, -2.0, 1.08),
        (8.70, -4.0, -2.0, 1.10),
        (11.20, -4.8, -1.8, 1.05),
        (12.15, -5.2, -1.8, 1.05),
    ]

    plan = {
        "title": "Street food stall pot tour — Roblox remake",
        "duration": round(duration, 6),
        "source": "input/fb_1CSwAb4Rtw/source.mp4",
        "fps": fps,
        "frames_count": len(rows),
        "scale_keys": scale_keys,
        "pot0_keys": pot0_keys,
        "ytable_keys": ytable_keys,
        "main_stage_keys": main_stage_keys,
        "walk_stage_keys": walk_stage_keys,
        "motion_capture": {"fps": fps, "frames": rows},
    }
    (O / "scene_plan.json").write_text(json.dumps(plan))

    action_map = {
        "source": "input/fb_1CSwAb4Rtw/source.mp4",
        "duration": round(duration, 6),
        "renderer": "scripts/render_fb_1CSwAb4Rtw.py",
        "beats": [
            {"time": [0.0, 4.15], "source_action": "Close-up of aluminum pot lid lifted by ringed hand revealing crispy golden chicharon cubes, zoom-in, pull-back showing counter/cup/pink fan, lid replaced."},
            {"time": [4.15, 8.70], "source_action": "Vendor in fiery anime flame tee & olive crossbody sling stands behind stall counter with speaker shelf and wall stickers, talking and gesturing toward yellow table."},
            {"time": [8.70, 11.20], "source_action": "Overhead view of bright yellow side table with smaller chicharon pot + upright white plastic spoon, calculator, orange bowl, glasses, scissors, and tub of yellow noodles."},
            {"time": [11.20, 12.16], "source_action": "Camera tilts up to vendor talking & gesturing close to camera before 3-frame black dip."},
            {"time": [12.16, 12.24], "source_action": "3-frame black dip transition."},
            {"time": [12.24, 24.30], "source_action": "Main stainless counter Pot 1 (pares/taba): vendor lifts aluminum lid, peels & bunches translucent plastic sheet off pork fat cubes, close-up zoom on cubes, replaces lid."},
            {"time": [24.30, 39.80], "source_action": "Pan right to Pot 2 (giant rice kaldero): vendor gestures, lifts lid revealing massive steamed white rice mound, zooms in, presses/scoops with inverted bright yellow bowl and leaves it on top, closes lid."},
            {"time": [39.80, 39.87], "source_action": "3-frame black dip transition."},
            {"time": [39.87, 53.50], "source_action": "Back to open Pot 1: vendor dips long silver ladle and stirs floating pork cubes outward, revealing expanding dark amber-brown pares broth pool; lifts heaping scoop high (47.5-48.7s), stirs again, closes lid with left hand."},
            {"time": [53.50, 61.47], "source_action": "Camera frames vendor behind closed pots holding ladle in right hand, gesturing enthusiastically with left hand while speaking, finishing with a smiling thumbs-up (60.9-61.47s)."},
        ],
        "review_status": "pending preview and full render inspection",
    }
    (O / "source_action_map.json").write_text(json.dumps(action_map, indent=2))
    print(f"Built textures and scene_plan.json ({len(rows)} frames, {duration:.3f}s)")


if __name__ == "__main__":
    make_textures()
    build_plan()
