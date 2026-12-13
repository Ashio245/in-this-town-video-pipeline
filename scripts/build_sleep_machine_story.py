"""Build 'In This Town: The Sleep Machine' with measured narration cuts and physical staging."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

from generate_audio import generate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
FFPROBE = "/opt/homebrew/opt/ffmpeg-full/bin/ffprobe"


def main() -> None:
    beats = [
        "In this town, a bright blue vending machine on Oak Corner sells extra hours of sleep.",
        "One silver coin buys sixty fresh minutes of rest.",
        "Nobody ever bothers to read the sticker on the side.",
        "On Monday morning, Kurt dragged himself outside after pulling an all-nighter.",
        "He dropped one coin into the slot and caught an ice-cold silver can.",
        "The second he took a sip, his eyes snapped wide open.",
        "He felt amazing. Behind him, the morning sky clicked one shade darker.",
        "By lunchtime, Kurt's friend Mjay could barely lift his delivery boxes.",
        "Kurt tossed him a coin and pointed straight at the machine.",
        "Mjay didn't stop at one. He dropped in three coins back to back.",
        "Three hours of borrowed sleep dropped straight into his hands.",
        "Above their heads, the noon sun lurched into a deep orange dusk.",
        "Mjay froze, staring at the sky while his box hit the ground.",
        "By evening, a looming deadline pushed Kurt right back to Oak Corner.",
        "This time, he didn't bring one coin. He brought his whole jar.",
        "One by one, he fed six coins into the hungry slot.",
        "On the sixth can, the sun vanished from the sky completely.",
        "Every streetlight snapped on in the middle of the afternoon.",
        "Kurt and Mjay stood shivering under the lamp, wide awake in total darkness.",
        "Mjay aimed his phone light at the side panel and read the fine print.",
        "Every hour of sleep inside those cans was stolen straight from the town's sky.",
        "Kurt scrambled behind the cabinet to yank the power cord.",
        "There was no cord. Only a small brass keyhole in the back.",
        "Then calm footsteps echoed down the silent sidewalk.",
        "Emer walked up in his night-shift jacket, holding a brass key and smiling.",
        "He didn't buy a single can. He unlocked the back hatch himself.",
        "Inside, the cabinet glowed with jars of bottled daylight.",
        "Emer worked the night shift, and he could never sleep with the sun in his eyes.",
        "So he built a machine that tricked the town into turning off the sky.",
        "He stretched out peacefully on the bench, and in this town, nobody dared wake him up.",
    ]

    OUT.mkdir(exist_ok=True)
    (ROOT / "script.txt").write_text("\n\n".join(beats) + "\n", encoding="utf-8")

    if "--reuse-audio" not in sys.argv:
        asyncio.run(
            generate(
                " ".join(beats),
                "en-US-GuyNeural",
                "+15%",
                "+0Hz",
                OUT / "voiceover.mp3",
                OUT / "captions.ass",
            )
        )

    events = [
        line.split(",", 9)
        for line in (OUT / "captions.ass").read_text(encoding="utf-8").splitlines()
        if line.startswith("Dialogue:")
    ]

    def to_sec(s: str) -> float:
        h, m, sec = s.split(":")
        return int(h) * 3600 + int(m) * 60 + float(sec)

    starts = [0.0]
    word_idx = 0
    for b in beats[:-1]:
        word_idx += len(b.split())
        starts.append(to_sec(events[word_idx][1]))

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

    def char(name: str, **changes) -> dict:
        designs = {
            "Kurt": dict(
                id="kurt",
                role="citizen",
                color="#0284c7",
                pants="#1e293b",
                skin="#e2a878",
                hair="#1c1917",
                hairStyle="spiky",
                glasses=True,
                position=[-0.6, 0.14, 0.2],
            ),
            "Mjay": dict(
                id="mjay",
                role="worker",
                color="#ea580c",
                pants="#3f4e3a",
                skin="#a66b43",
                hair="#1c1917",
                capColor="#ca8a04",
                position=[-2.8, 0.14, 0.4],
            ),
            "Emer": dict(
                id="emer",
                role="night_worker",
                color="#7c3aed",
                pants="#1f2937",
                skin="#f1c49a",
                hair="#292524",
                hairStyle="short",
                capColor="#4c1d95",
                position=[-5.8, 0.14, 0.2],
            ),
        }
        d = dict(face="neutral", rotation=0.0, animation="idle", **designs[name])
        d.update(changes)
        return d

    scenes = []
    ends = starts[1:] + [duration]

    for i, (start, end) in enumerate(zip(starts, ends)):
        length = end - start
        stage = dict(
            type="sleep_vending_set",
            lampOn=False,
            windowsLit=False,
            marqueeSub="SKY: 12H LEFT",
            dispense=0,
            looseCans=0,
            hatchOpen=False,
            thankYouNote=False,
            coinJar=False,
            boxes="none",
            stars=False,
        )
        bg = "#70d6ff"
        bg_strength = 0.48
        sun_energy = 2.7
        sun_color = "#fff4de"
        sun_pos = [12, 22, 16]
        fill_energy = 0.78
        rim_energy = 520.0
        camera = [-1.2, 4.8, 19.5]
        target = [-0.6, 2.8, -1.8]
        actors = []
        sfx_events = []

        if i == 0:
            # Wide establishing shot of Oak Corner + glowing SLEEP +1H machine
            camera = [-1.4, 5.2, 20.5]
            target = [-0.6, 2.9, -2.0]
            sfx_events = [dict(type="pop", offset=0.08, volume=0.16)]
        elif i == 1:
            # Medium shot on the vending machine gold coin slot & glowing cans
            camera = [2.6, 3.8, 6.2]
            target = [1.8, 3.1, -1.6]
        elif i == 2:
            # Side angle highlighting FINE PRINT: PAID IN DAYLIGHT sticker
            camera = [-2.2, 3.6, 2.8]
            target = [0.6, 3.2, -2.2]
        elif i == 3:
            # Kurt drags himself out yawning on Monday morning
            actors = [
                char(
                    "Kurt",
                    face="remorseful",
                    animation="walk",
                    motion={"from": [-6.4, 0.14, 0.6], "to": [-1.4, 0.14, 0.4], "seconds": max(1.0, length * 0.85)},
                )
            ]
            camera = [-2.2, 4.1, 13.0]
            target = [-2.2, 2.8, -0.4]
        elif i == 4:
            # Kurt drops coin & machine dispenses glowing cyan can
            stage.update(dispense=1, dispenseDelay=max(0.2, length * 0.35), marqueeSub="SKY: 11H LEFT")
            actors = [char("Kurt", position=[0.2, 0.14, -0.3], rotation=0.45, holding="coin", animation="inspect")]
            camera = [1.8, 3.6, 8.2]
            target = [1.1, 2.7, -1.4]
            sfx_events = [dict(type="pop", offset=max(0.2, length * 0.42), volume=0.18)]
        elif i == 5:
            # Close-up: Kurt takes a sip, eyes wide open & energized
            stage.update(marqueeSub="SKY: 11H LEFT")
            actors = [char("Kurt", position=[0.0, 0.14, 0.0], face="shocked", holding="can", animation="drink")]
            camera = [0.4, 4.3, 6.6]
            target = [0.0, 3.8, 0.0]
            sfx_events = [dict(type="ding", offset=0.25, volume=0.16)]
        elif i == 6:
            # Morning sky clicks one shade darker behind happy Kurt
            bg = "#4ca7db"
            bg_strength = 0.38
            sun_energy = 2.0
            sun_color = "#ffe8c4"
            stage.update(marqueeSub="SKY: 11H LEFT")
            actors = [
                char(
                    "Kurt",
                    face="happy",
                    holding="can",
                    animation="walk",
                    motion={"from": [0.0, 0.14, 0.4], "to": [4.5, 0.14, 0.4], "seconds": max(1.0, length * 0.85)},
                )
            ]
            camera = [0.2, 4.8, 17.5]
            target = [0.4, 2.9, -1.8]
        elif i == 7:
            # Lunchtime: Mjay struggling with heavy delivery boxes
            bg = "#59b5e6"
            bg_strength = 0.40
            sun_energy = 2.1
            stage.update(marqueeSub="SKY: 11H LEFT", boxes="stacked")
            actors = [
                char(
                    "Mjay",
                    face="restrained",
                    holding="box",
                    animation="carry",
                    motion={"from": [-5.2, 0.14, 0.4], "to": [-2.6, 0.14, 0.4], "seconds": max(1.0, length * 0.8)},
                )
            ]
            camera = [-2.4, 4.2, 13.5]
            target = [-2.6, 2.7, -0.6]
        elif i == 8:
            # Kurt tosses coin and points straight at the machine
            bg = "#59b5e6"
            bg_strength = 0.40
            sun_energy = 2.1
            stage.update(marqueeSub="SKY: 11H LEFT", boxes="stacked")
            actors = [
                char("Kurt", position=[-0.6, 0.14, 0.2], rotation=0.55, face="happy", animation="point"),
                char("Mjay", position=[-3.0, 0.14, 0.3], rotation=0.35, face="neutral", holding="coin", animation="idle"),
            ]
            camera = [-0.8, 4.2, 13.0]
            target = [-0.6, 2.8, -1.0]
        elif i == 9:
            # Mjay drops in three coins back to back
            bg = "#619cc4"
            bg_strength = 0.34
            sun_energy = 1.8
            stage.update(marqueeSub="SKY: 08H LEFT", dispense=1, dispenseDelay=0.3, looseCans=2)
            actors = [char("Mjay", position=[0.4, 0.14, -0.4], rotation=0.45, face="happy", holding="coin", animation="inspect")]
            camera = [2.2, 3.8, 8.6]
            target = [1.2, 2.7, -1.5]
            sfx_events = [
                dict(type="pop", offset=0.35, volume=0.15),
                dict(type="pop", offset=1.15, volume=0.15),
                dict(type="pop", offset=1.95, volume=0.15),
            ]
        elif i == 10:
            # Mjay holds glowing can, loose cans beside machine
            bg = "#7892b5"
            bg_strength = 0.32
            sun_energy = 1.6
            stage.update(marqueeSub="SKY: 08H LEFT", looseCans=3)
            actors = [char("Mjay", position=[0.1, 0.14, 0.1], face="happy", holding="can", animation="cheer")]
            camera = [0.6, 4.2, 8.2]
            target = [0.3, 3.1, -0.8]
        elif i == 11:
            # Noon sun lurches into deep orange dusk; streetlamp snaps on
            bg = "#d96b27"
            bg_strength = 0.38
            sun_energy = 1.45
            sun_color = "#ffb36b"
            sun_pos = [-18, 9, 12]
            fill_energy = 0.60
            stage.update(marqueeSub="SKY: 08H LEFT", lampOn=True, windowsLit=True, looseCans=3)
            actors = [
                char("Kurt", position=[-2.0, 0.14, 0.5], face="shocked", lookAtX=0.2),
                char("Mjay", position=[0.5, 0.14, 0.3], face="shocked", animation="idle"),
            ]
            camera = [-1.4, 5.4, 21.0]
            target = [-1.0, 3.4, -2.0]
            sfx_events = [dict(type="whoosh", offset=0.1, volume=0.20)]
        elif i == 12:
            # Mjay drops box on the sidewalk, staring up shocked
            bg = "#b8502c"
            bg_strength = 0.34
            sun_energy = 1.25
            sun_color = "#ff9d5c"
            sun_pos = [-18, 8, 12]
            fill_energy = 0.55
            stage.update(marqueeSub="SKY: 08H LEFT", lampOn=True, windowsLit=True, boxes="dropped")
            actors = [char("Mjay", position=[-2.4, 0.14, 0.2], face="shocked", animation="panic")]
            camera = [-2.0, 3.8, 10.2]
            target = [-2.1, 2.4, 0.2]
        elif i == 13:
            # Evening deadline pushes Kurt back to Oak Corner (purple twilight)
            bg = "#3b1d6e"
            bg_strength = 0.30
            sun_energy = 0.55
            sun_color = "#c084fc"
            fill_energy = 0.36
            stage.update(marqueeSub="SKY: 06H LEFT", lampOn=True, windowsLit=True, stars=True)
            actors = [
                char(
                    "Kurt",
                    face="panicked",
                    animation="run",
                    motion={"from": [-6.5, 0.14, 0.5], "to": [-0.4, 0.14, -0.2], "seconds": max(1.0, length * 0.85)},
                )
            ]
            camera = [-1.5, 4.6, 15.5]
            target = [-1.0, 2.7, -1.2]
        elif i == 14:
            # Kurt brings his whole jar of coins
            bg = "#2e1659"
            bg_strength = 0.28
            sun_energy = 0.45
            sun_color = "#a855f7"
            fill_energy = 0.34
            stage.update(marqueeSub="SKY: 06H LEFT", lampOn=True, windowsLit=True, coinJar=True, stars=True)
            actors = [char("Kurt", position=[-0.3, 0.14, -0.3], rotation=0.45, face="serious", holding="jar", animation="inspect")]
            camera = [-0.2, 3.9, 8.2]
            target = [0.2, 2.9, -1.2]
        elif i == 15:
            # Feeds six coins one by one into the slot
            bg = "#1e1042"
            bg_strength = 0.26
            sun_energy = 0.35
            fill_energy = 0.30
            stage.update(marqueeSub="SKY: 01H LEFT", lampOn=True, windowsLit=True, dispense=1, dispenseDelay=0.25, looseCans=5, stars=True)
            actors = [char("Kurt", position=[0.4, 0.14, -0.4], rotation=0.48, face="panicked", holding="coin", animation="inspect")]
            camera = [2.4, 3.7, 7.8]
            target = [1.3, 2.8, -1.6]
            sfx_events = [dict(type="pop", offset=0.4, volume=0.14), dict(type="pop", offset=1.1, volume=0.14)]
        elif i == 16:
            # Sixth can: sun vanishes completely! Total starry midnight
            bg = "#070b1e"
            bg_strength = 0.22
            sun_energy = 0.18
            sun_color = "#93c5fd"
            fill_energy = 0.28
            rim_energy = 360.0
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, looseCans=6, stars=True)
            actors = [char("Kurt", position=[0.2, 0.14, -0.2], face="shocked", holding="can", animation="panic")]
            camera = [-0.8, 5.4, 21.5]
            target = [-0.6, 3.2, -2.2]
            sfx_events = [dict(type="boom", offset=0.12, volume=0.22)]
        elif i == 17:
            # Low angle looking up at blazing streetlamp & starry midnight sky
            bg = "#060919"
            bg_strength = 0.22
            sun_energy = 0.22
            sun_color = "#93c5fd"
            fill_energy = 0.32
            rim_energy = 360.0
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, stars=True)
            actors = [char("Kurt", position=[-2.4, 0.14, 0.2], face="shocked", animation="idle")]
            camera = [-0.6, 2.1, 11.0]
            target = [-2.2, 5.2, -2.2]
        elif i == 18:
            # Kurt and Mjay shivering under the lamp in total darkness
            bg = "#060919"
            bg_strength = 0.22
            sun_energy = 0.22
            sun_color = "#93c5fd"
            fill_energy = 0.34
            rim_energy = 360.0
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, looseCans=6, stars=True)
            actors = [
                char("Kurt", position=[-3.4, 0.14, 0.2], face="panicked", animation="shiver"),
                char("Mjay", position=[-1.2, 0.14, 0.4], face="panicked", animation="shiver"),
            ]
            camera = [-2.3, 4.1, 10.8]
            target = [-2.3, 2.7, 0.1]
        elif i == 19:
            # Mjay aims phone light at side panel & reads FINE PRINT: PAID IN DAYLIGHT
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.24
            sun_color = "#93c5fd"
            fill_energy = 0.36
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, stars=True)
            actors = [
                char("Mjay", position=[-1.6, 0.14, -2.0], rotation=1.45, face="shocked", phone=True, animation="inspect")
            ]
            camera = [-1.4, 3.8, 3.0]
            target = [-0.2, 3.2, -2.0]
            sfx_events = [dict(type="ding", offset=0.6, volume=0.16)]
        elif i == 20:
            # Dramatic zoom on machine + starry sky above
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.18
            sun_color = "#93c5fd"
            fill_energy = 0.30
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, looseCans=6, stars=True)
            actors = [
                char("Kurt", position=[-1.6, 0.14, -0.4], rotation=0.6, face="shocked"),
                char("Mjay", position=[-3.0, 0.14, 0.2], rotation=0.4, face="shocked"),
            ]
            camera = [-0.5, 4.2, 13.5]
            target = [0.4, 3.2, -2.0]
        elif i == 21:
            # Kurt scrambles behind cabinet to yank power cord
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.20
            sun_color = "#93c5fd"
            fill_energy = 0.32
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, stars=True)
            actors = [
                char(
                    "Kurt",
                    face="panicked",
                    animation="run",
                    rotation=2.6,
                    motion={"from": [-0.5, 0.14, -0.5], "to": [1.8, 0.14, -3.9], "seconds": max(1.0, length * 0.85)},
                )
            ]
            camera = [5.2, 4.4, -0.2]
            target = [1.6, 2.7, -2.6]
        elif i == 22:
            # Close-up behind machine: NO cord, only small brass keyhole in back! (camera clear of mid-wall at z=-9.0)
            bg = "#070b1e"
            bg_strength = 0.26
            sun_energy = 0.26
            sun_color = "#93c5fd"
            fill_energy = 0.42
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, stars=True)
            actors = [char("Kurt", position=[-0.6, 0.14, -3.6], rotation=1.1, face="shocked", animation="inspect")]
            camera = [3.6, 3.6, -7.2]
            target = [1.4, 2.6, -2.9]
            sfx_events = [dict(type="ding", offset=0.4, volume=0.14)]
        elif i == 23:
            # Calm footsteps down the silent sidewalk
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.24
            sun_color = "#93c5fd"
            fill_energy = 0.36
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, stars=True)
            actors = [
                char("Kurt", position=[-1.8, 0.14, -0.4], rotation=-0.6, face="shocked"),
                char(
                    "Emer",
                    face="happy",
                    holding="key",
                    animation="walk",
                    rotation=1.1,
                    motion={"from": [-8.2, 0.14, 0.4], "to": [-4.4, 0.14, 0.2], "seconds": max(1.0, length * 0.9)},
                ),
            ]
            camera = [-3.6, 4.4, 15.0]
            target = [-3.6, 2.7, -0.8]
        elif i == 24:
            # Medium close-up: Emer smiling in night-shift jacket holding brass key
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.26
            sun_color = "#93c5fd"
            fill_energy = 0.40
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, stars=True)
            actors = [char("Emer", position=[-1.8, 0.14, 0.1], rotation=0.25, face="happy", holding="key", animation="wave")]
            camera = [-1.4, 4.3, 7.6]
            target = [-1.7, 3.3, 0.1]
        elif i == 25:
            # Emer unlocks the back hatch himself (camera clear at z=-7.4)
            bg = "#070b1e"
            bg_strength = 0.26
            sun_energy = 0.26
            sun_color = "#93c5fd"
            fill_energy = 0.42
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, hatchOpen=True, stars=True)
            actors = [
                char("Emer", position=[3.6, 0.14, -4.3], rotation=-2.4, face="happy", holding="key", animation="inspect"),
                char("Kurt", position=[-1.0, 0.14, -3.5], rotation=0.9, face="shocked"),
            ]
            camera = [0.6, 3.9, -7.8]
            target = [1.4, 2.7, -3.0]
            sfx_events = [dict(type="ding", offset=0.35, volume=0.18)]
        elif i == 26:
            # Inside the cabinet: jars of glowing bottled daylight! (camera clear at z=-7.2)
            bg = "#070b1e"
            bg_strength = 0.26
            sun_energy = 0.26
            sun_color = "#93c5fd"
            fill_energy = 0.42
            stage.update(marqueeSub="SKY: 00H LEFT", lampOn=True, windowsLit=True, hatchOpen=True, stars=True)
            actors = [char("Kurt", position=[-1.2, 0.14, -3.6], rotation=1.0, face="shocked")]
            camera = [0.8, 3.4, -7.4]
            target = [1.6, 2.6, -3.1]
        elif i == 27:
            # Emer sticks THANK YOU note & stretches happily
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.26
            sun_color = "#93c5fd"
            fill_energy = 0.38
            stage.update(marqueeSub="NIGHT SHIFT", lampOn=True, windowsLit=True, thankYouNote=True, stars=True)
            actors = [
                char("Emer", position=[0.1, 0.14, 0.1], rotation=0.25, face="happy", animation="cheer"),
                char("Mjay", position=[-2.8, 0.14, 0.4], rotation=0.45, face="shocked"),
            ]
            camera = [0.0, 4.1, 11.2]
            target = [-0.2, 2.7, -1.2]
        elif i == 28:
            # Wide shot: Emer climbs onto the bench while Kurt looks stunned
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.26
            sun_color = "#93c5fd"
            fill_energy = 0.38
            stage.update(marqueeSub="NIGHT SHIFT", lampOn=True, windowsLit=True, thankYouNote=True, stars=True)
            actors = [
                char("Emer", face="happy", animation="bench_sleep"),
                char("Kurt", position=[0.1, 0.14, 0.5], rotation=-0.85, face="shocked"),
            ]
            camera = [-2.4, 5.2, 20.5]
            target = [-2.1, 2.8, -1.6]
        elif i == 29:
            # Final closing wide shot: Emer sleeping peacefully on bench, Mjay frozen quietly
            bg = "#070b1e"
            bg_strength = 0.24
            sun_energy = 0.26
            sun_color = "#93c5fd"
            fill_energy = 0.38
            stage.update(marqueeSub="DO NOT DISTURB", lampOn=True, windowsLit=True, thankYouNote=True, stars=True)
            actors = [
                char("Emer", face="happy", animation="bench_sleep"),
                char("Mjay", position=[0.5, 0.14, 0.5], rotation=-0.95, face="restrained"),
            ]
            camera = [-2.4, 5.2, 21.5]
            target = [-2.1, 2.8, -1.6]
            sfx_events = [dict(type="ding", offset=0.4, volume=0.14)]

        scenes.append(
            dict(
                start=round(start, 3),
                duration=round(length, 3),
                narration=beats[i],
                environment="story",
                background=bg,
                bgStrength=bg_strength,
                sunEnergy=sun_energy,
                sunColor=sun_color,
                sunPos=sun_pos,
                fillEnergy=fill_energy,
                rimEnergy=rim_energy,
                camera="wide_town",
                cameraPosition=camera,
                cameraTarget=target,
                actors=actors,
                props=[stage],
                sfx="none",
                shake=0,
                zoom=1,
                sfxEvents=sfx_events,
            )
        )

    plan = dict(
        title="In This Town: The Sleep Machine",
        duration=round(duration, 3),
        background="#70d6ff",
        cast=["Kurt", "Mjay", "Emer"],
        scenes=scenes,
    )
    (ROOT / "scene_plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(f"Ready: {duration:.2f}s, cast=[Kurt, Mjay, Emer], {len(scenes)} timed shots.", flush=True)


if __name__ == "__main__":
    main()
