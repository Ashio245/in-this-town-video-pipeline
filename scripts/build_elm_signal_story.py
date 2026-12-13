"""Build 'In This Town: The Confession Crosswalk' with rapid 1.4-3.1s measured narration cuts."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
FFPROBE = "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe"


def to_sec(s: str) -> float:
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def main() -> None:
    events = [
        line.split(",", 9)
        for line in (OUT / "captions.ass").read_text(encoding="utf-8").splitlines()
        if line.startswith("Dialogue: 0,")
    ]
    duration = float(
        subprocess.check_output(
            [
                FFPROBE,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(OUT / "voiceover.mp3"),
            ],
            text=True,
        ).strip()
    )

    cut_word_indices = [
        0, 5, 12, 18, 28, 35, 41, 46, 52, 60, 64, 70, 75, 78, 85, 90, 94,
        102, 107, 111, 120, 127, 133, 138, 148, 152, 158, 163, 170, 175
    ]
    starts = [0.0 if idx == 0 else to_sec(events[idx][1]) for idx in cut_word_indices]
    ends = starts[1:] + [duration]

    def char(name: str, **changes) -> dict:
        designs = {
            "Ram": dict(
                id="ram",
                role="citizen",
                color="#10b981",
                pants="#1e293b",
                skin="#e2a878",
                hair="#181414",
                hairStyle="short",
                capColor="#f97316",
                position=[-1.75, 0.14, -0.25],
            ),
            "Rhyu": dict(
                id="rhyu",
                role="citizen",
                color="#be123c",
                pants="#78716c",
                skin="#f1c49a",
                hair="#292524",
                hairStyle="short",
                glasses=True,
                position=[-1.6, 0.14, -0.25],
            ),
            "RK": dict(
                id="rk",
                role="operator",
                color="#4338ca",
                pants="#1f2937",
                skin="#b67b52",
                hair="#1c1917",
                hairStyle="short",
                headphones=True,
                headphoneColor="#facc15",
                scale=0.88,
                position=[1.8, 0.14, -1.9],
            ),
        }
        d = dict(face="neutral", rotation=0.0, animation="idle", **designs[name])
        d.update(changes)
        return d

    scenes = []
    for i, (start, end) in enumerate(zip(starts, ends)):
        length = round(end - start, 3)
        stage = dict(
            type="elm_signal_set",
            signalState="red",
            signalTitle="WAIT: CONFESS",
            signalSub="SPEAK INTO MIC",
            signalBg="#7f1d1d",
            signalBorder="#f87171",
            boothOpen=False,
            dusk=False,
            deliveryVan=False,
            mailbox=False,
        )
        bg = "#70d6ff"
        bg_strength = 0.48
        sun_energy = 2.7
        sun_color = "#fff4de"
        sun_pos = [12, 22, 16]
        fill_energy = 0.78
        rim_energy = 520.0
        camera = [-1.4, 5.2, 16.5]
        target = [0.2, 4.2, -1.4]
        fov = 44
        shake = 0.0
        sfx = "none"
        actors = []

        if i == 0:
            sfx = "pop"
            actors = [char("Ram", position=[-2.6, 0.14, 0.1], rotation=1.2, animation="walk", speed=0.8, face="angry")]
            camera, target, fov = [-1.6, 5.5, 19.2], [-0.2, 5.1, -1.2], 46
        elif i == 1:
            stage["signalSub"] = "NO TIMER"
            actors = [char("Ram", position=[-1.8, 0.14, 0.0], rotation=1.35, animation="point", face="angry")]
            camera, target, fov = [-2.2, 4.8, 12.2], [0.6, 5.2, -1.4], 43
        elif i == 2:
            sfx = "whoosh"
            actors = [char("Ram", position=[-1.65, 0.14, -0.25], rotation=1.45, animation="inspect", face="shocked")]
            camera, target, fov = [-2.8, 4.2, 8.6], [0.1, 3.9, -0.8], 40
        elif i == 3:
            actors = [char("Ram", position=[-1.55, 0.14, -0.25], rotation=1.45, animation="speak", face="neutral")]
            camera, target, fov = [0.4, 3.8, 5.8], [-1.0, 3.5, -0.25], 37
        elif i == 4:
            sfx = "whoosh"
            actors = [
                char(
                    "Ram",
                    position=[-4.6, 0.14, -0.25],
                    rotation=1.55,
                    animation="run",
                    face="panicked",
                    motion={"from": [-4.6, 0.14, -0.25], "to": [-1.65, 0.14, -0.25], "seconds": max(1.0, length - 0.15)},
                )
            ]
            camera, target, fov = [-4.5, 3.6, 9.2], [-2.2, 3.2, -0.3], 42
        elif i == 5:
            actors = [char("Ram", position=[-1.65, 0.14, -0.25], rotation=1.3, animation="refuse", face="angry")]
            camera, target, fov = [-2.6, 2.3, 8.2], [0.5, 5.8, -1.2], 45
        elif i == 6:
            actors = [char("Ram", position=[-1.45, 0.14, -0.25], rotation=1.45, animation="apologize", face="panicked")]
            camera, target, fov = [-2.2, 4.4, 4.5], [-0.95, 4.1, -0.25], 35
        elif i == 7:
            actors = [char("Ram", position=[-1.45, 0.14, -0.25], rotation=1.45, animation="speak", face="panicked")]
            camera, target, fov = [0.2, 4.4, 4.7], [-1.2, 4.1, -0.25], 35
        elif i == 8:
            sfx = "ding"
            stage.update(signalState="green", signalTitle="+3s GREEN", signalSub="CONFESSION OK", signalBg="#065f46", signalBorder="#4ade80")
            actors = [char("Ram", position=[-1.4, 0.14, 0.4], rotation=0.45, animation="cheer", face="happy")]
            camera, target, fov = [2.6, 4.5, 11.4], [0.3, 4.9, -0.8], 43
        elif i == 9:
            stage.update(signalState="green", signalTitle="+3s GREEN", signalSub="GO NOW!", signalBg="#065f46", signalBorder="#4ade80")
            actors = [
                char(
                    "Ram",
                    position=[-1.1, 0.0, 2.8],
                    rotation=0.35,
                    animation="run",
                    face="happy",
                    motion={"from": [-1.1, 0.0, 2.8], "to": [1.4, 0.0, 7.6], "seconds": max(0.8, length)},
                )
            ]
            camera, target, fov = [4.4, 4.2, 13.8], [0.2, 2.8, 4.6], 42
        elif i == 10:
            sfx = "whoosh"
            sun_pos = [4, 24, 14]
            actors = [
                char(
                    "Rhyu",
                    holding="groceries",
                    position=[-4.6, 0.14, -0.2],
                    rotation=1.5,
                    animation="carry",
                    face="angry",
                    motion={"from": [-4.6, 0.14, -0.2], "to": [-2.15, 0.14, -0.25], "seconds": max(1.0, length - 0.1)},
                )
            ]
            camera, target, fov = [-3.6, 4.0, 10.2], [-1.9, 3.2, -0.3], 41
        elif i == 11:
            sun_pos = [4, 24, 14]
            actors = [char("Rhyu", holding="groceries", position=[-2.15, 0.14, -0.25], rotation=1.25, animation="carry", face="angry")]
            camera, target, fov = [-2.6, 3.8, 12.0], [0.0, 4.8, -1.1], 44
        elif i == 12:
            sun_pos = [4, 24, 14]
            actors = [char("Rhyu", holding="groceries", position=[-2.05, 0.14, -0.25], rotation=1.45, animation="idle", face="happy")]
            camera, target, fov = [-2.5, 4.4, 6.2], [-1.2, 4.1, -0.25], 38
        elif i == 13:
            sun_pos = [4, 24, 14]
            actors = [char("Rhyu", holding="groceries", position=[-2.05, 0.14, -0.25], rotation=1.45, animation="speak", face="happy")]
            camera, target, fov = [0.4, 4.3, 6.0], [-1.3, 4.0, -0.25], 38
        elif i == 14:
            sfx = "boom"
            shake = 0.72
            stage.update(signalState="alarm", signalTitle="LIE! +60s", signalSub="PENALTY ADDED", signalBg="#991b1b", signalBorder="#fef08a")
            actors = [char("Rhyu", holding="groceries", position=[-2.0, 0.14, -0.25], rotation=1.1, animation="panic", face="shocked")]
            camera, target, fov = [-2.6, 2.8, 9.6], [0.7, 5.9, -1.2], 45
        elif i == 15:
            shake = 0.3
            stage.update(signalState="alarm", signalTitle="LIE! +60s", signalSub="PENALTY ADDED", signalBg="#991b1b", signalBorder="#fef08a")
            actors = [char("Rhyu", holding="groceries", position=[-1.8, 0.14, -0.25], rotation=1.25, animation="shiver", face="panicked")]
            camera, target, fov = [1.0, 5.4, 8.6], [1.4, 6.2, -1.2], 39
        elif i == 16:
            stage.update(signalState="red", signalTitle="LIE! +60s", signalSub="SPEAK TRUTH", signalBg="#7f1d1d", signalBorder="#f87171")
            actors = [char("Rhyu", position=[-1.45, 0.14, -0.25], rotation=1.45, animation="panic", face="panicked")]
            camera, target, fov = [0.2, 4.4, 4.6], [-1.2, 4.1, -0.25], 35
        elif i == 17:
            stage.update(signalState="red", signalTitle="LIE! +60s", signalSub="CONFESSING...", signalBg="#7f1d1d", signalBorder="#f87171")
            actors = [char("Rhyu", position=[-1.45, 0.14, -0.25], rotation=1.45, animation="apologize", face="panicked")]
            camera, target, fov = [-2.3, 4.3, 5.2], [-0.9, 4.0, -0.25], 36
        elif i == 18:
            sfx = "ding"
            stage.update(signalState="green", signalTitle="+3s GREEN", signalSub="CROSSWALK CLEAR", signalBg="#065f46", signalBorder="#4ade80")
            actors = [
                char(
                    "Rhyu",
                    holding="groceries",
                    position=[-1.0, 0.0, 2.6],
                    rotation=0.35,
                    animation="run",
                    face="happy",
                    motion={"from": [-1.0, 0.0, 2.6], "to": [1.3, 0.0, 7.2], "seconds": max(0.8, length)},
                )
            ]
            camera, target, fov = [3.6, 4.5, 13.0], [0.2, 3.0, 3.8], 43
        elif i == 19:
            sfx = "whoosh"
            bg, bg_strength = "#ea580c", 0.34
            sun_energy, sun_color, sun_pos = 1.6, "#fb923c", [-14, 7, 10]
            fill_energy, rim_energy = 0.52, 640.0
            stage.update(dusk=True, deliveryVan=True, mailbox=True, signalTitle="BIGGER SECRET", signalSub="VAN WAITING")
            actors = [
                char("Ram", position=[-1.85, 0.14, -0.25], rotation=1.25, animation="idle", face="panicked"),
                char("Rhyu", position=[-3.95, 0.14, 0.45], rotation=0.95, animation="shiver", face="shocked"),
            ]
            camera, target, fov = [0.6, 5.4, 21.8], [-1.8, 3.8, 0.8], 47
        elif i == 20:
            bg, bg_strength = "#c2410c", 0.30
            sun_energy, sun_color, sun_pos = 1.4, "#fb923c", [-14, 6, 10]
            fill_energy, rim_energy = 0.50, 640.0
            stage.update(dusk=True, deliveryVan=True, mailbox=True, signalTitle="BIGGER SECRET", signalSub="SMALL LIES FAIL")
            actors = [
                char("Ram", position=[-1.85, 0.14, -0.25], rotation=1.3, animation="point", face="shocked"),
                char("Rhyu", position=[-3.95, 0.14, 0.45], rotation=1.0, animation="idle", face="panicked"),
            ]
            camera, target, fov = [-0.6, 5.0, 18.8], [-0.8, 4.4, -0.6], 46
        elif i == 21:
            bg, bg_strength = "#9a3412", 0.26
            sun_energy, sun_color, sun_pos = 1.15, "#f97316", [-14, 5, 10]
            fill_energy, rim_energy = 0.48, 660.0
            stage.update(dusk=True, deliveryVan=True, mailbox=True, signalTitle="NOT ENOUGH", signalSub="STILL RED")
            actors = [
                char("Ram", position=[-1.85, 0.14, -0.25], rotation=1.45, animation="apologize", face="panicked"),
                char("Rhyu", position=[-3.95, 0.14, 0.45], rotation=1.1, animation="idle", face="shocked"),
            ]
            camera, target, fov = [-0.8, 4.9, 18.2], [-1.0, 4.3, -0.6], 46
        elif i == 22:
            bg, bg_strength = "#9a3412", 0.26
            sun_energy, sun_color, sun_pos = 1.10, "#f97316", [-14, 5, 10]
            fill_energy, rim_energy = 0.48, 660.0
            stage.update(dusk=True, deliveryVan=True, mailbox=True, signalTitle="NOT ENOUGH", signalSub="STILL RED")
            actors = [
                char("Ram", position=[-1.85, 0.14, -0.25], rotation=1.45, animation="refuse", face="angry"),
                char("Rhyu", position=[-3.95, 0.14, 0.45], rotation=1.1, animation="panic", face="shocked"),
            ]
            camera, target, fov = [-0.4, 4.9, 18.4], [-0.7, 4.7, -0.8], 46
        elif i == 23:
            bg, bg_strength = "#7c2d12", 0.22
            sun_energy, sun_color, sun_pos = 0.95, "#f97316", [-14, 5, 10]
            fill_energy, rim_energy = 0.46, 680.0
            stage.update(dusk=True, deliveryVan=True, mailbox=True, signalTitle="JUICY...", signalSub="KEEP TALKING")
            actors = [
                char("Rhyu", position=[-1.85, 0.14, -0.25], rotation=1.45, animation="speak", face="panicked"),
                char("Ram", position=[-3.95, 0.14, 0.45], rotation=1.1, animation="idle", face="shocked"),
            ]
            camera, target, fov = [-0.2, 4.5, 11.6], [-2.3, 4.0, -0.1], 41
        elif i == 24:
            sfx = "boom"
            shake = 0.35
            bg, bg_strength = "#1e293b", 0.22
            sun_energy, sun_color, sun_pos = 0.75, "#93c5fd", [-10, 8, 12]
            fill_energy, rim_energy = 0.55, 720.0
            stage.update(dusk=True, boothOpen=True, signalTitle="MANUAL MODE", signalSub="DOOR OPEN")
            actors = [char("RK", animation="idle", face="happy")]
            camera, target, fov = [1.5, 4.0, 9.2], [1.8, 3.7, -1.4], 41
        elif i == 25:
            bg, bg_strength = "#1e293b", 0.22
            sun_energy, sun_color, sun_pos = 0.75, "#93c5fd", [-10, 8, 12]
            fill_energy, rim_energy = 0.55, 720.0
            stage.update(dusk=True, boothOpen=True, signalTitle="MANUAL MODE", signalSub="DOOR OPEN")
            actors = [char("RK", animation="wave", face="happy")]
            camera, target, fov = [2.2, 3.8, 7.0], [1.8, 3.5, -1.4], 39
        elif i == 26:
            sfx = "pop"
            bg, bg_strength = "#0f172a", 0.20
            sun_energy, sun_color, sun_pos = 0.70, "#93c5fd", [-8, 10, 14]
            fill_energy, rim_energy = 0.60, 740.0
            stage.update(dusk=True, boothOpen=True, signalTitle="SECRETS: 412", signalSub="GOSSIP POWERED")
            actors = [char("RK", animation="idle", face="happy")]
            camera, target, fov = [1.8, 3.9, 5.2], [1.8, 3.4, -1.5], 37
        elif i == 27:
            bg, bg_strength = "#0f172a", 0.20
            sun_energy, sun_color, sun_pos = 0.70, "#93c5fd", [-8, 10, 14]
            fill_energy, rim_energy = 0.60, 740.0
            stage.update(dusk=True, boothOpen=True, signalTitle="SECRETS: 412", signalSub="GOSSIP POWERED")
            actors = [char("RK", animation="point", face="happy")]
            camera, target, fov = [1.5, 3.6, 4.9], [1.8, 3.1, -1.3], 37
        elif i == 28:
            sfx = "ding"
            bg, bg_strength = "#0f172a", 0.20
            sun_energy, sun_color, sun_pos = 0.75, "#86efac", [-8, 10, 14]
            fill_energy, rim_energy = 0.60, 760.0
            stage.update(
                dusk=True,
                boothOpen=True,
                signalState="green",
                signalTitle="GOSSIP LOGGED",
                signalSub="MANUAL GREEN",
                signalBg="#065f46",
                signalBorder="#4ade80",
            )
            actors = [char("RK", animation="laugh", face="happy")]
            camera, target, fov = [2.0, 4.2, 7.6], [1.7, 3.8, -1.4], 40
        else:
            bg, bg_strength = "#0f172a", 0.20
            sun_energy, sun_color, sun_pos = 0.75, "#86efac", [-8, 10, 14]
            fill_energy, rim_energy = 0.60, 760.0
            stage.update(
                dusk=True,
                boothOpen=True,
                deliveryVan=True,
                signalState="green",
                signalTitle="GOSSIP LOGGED",
                signalSub="SEE YOU NEXT LIGHT",
                signalBg="#065f46",
                signalBorder="#4ade80",
            )
            actors = [char("RK", animation="laugh", face="happy")]
            camera, target, fov = [2.4, 5.0, 12.2], [1.0, 4.6, -1.2], 43

        scenes.append(
            {
                "start": round(start, 3),
                "duration": length,
                "camera": "custom",
                "cameraPosition": camera,
                "cameraTarget": target,
                "fov": fov,
                "environment": "story",
                "background": bg,
                "backgroundStrength": bg_strength,
                "sunEnergy": sun_energy,
                "sunColor": sun_color,
                "sunPosition": sun_pos,
                "fillEnergy": fill_energy,
                "rimEnergy": rim_energy,
                "sfx": sfx,
                "shake": shake,
                "zoom": 1.0,
                "props": [stage],
                "actors": actors,
            }
        )

    plan = {
        "title": "In This Town: The Confession Crosswalk",
        "duration": round(duration, 3),
        "background": "#70d6ff",
        "scenes": scenes,
    }
    (ROOT / "scene_plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    lens = [s["duration"] for s in scenes]
    print(f"Wrote scene_plan.json with {len(scenes)} scenes, min={min(lens):.2f}s max={max(lens):.2f}s total={duration:.3f}s")


if __name__ == "__main__":
    main()
