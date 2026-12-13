#!/usr/bin/env python3
"""Generate a daily In This Town episode and optionally hand it to publishers.

The generation path is fully local. Publishing is deliberately opt-in: platform
sessions/API credentials must be configured by the account owner before a
publisher adapter is allowed to post.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script.txt"
PLAN = ROOT / "scene_plan.json"
OUTPUT = ROOT / "output"

from publishers import publish_all


def episode_script() -> str:
    return """In this town, every ridiculous lie becomes real before you can take it back.
Ram discovered this when he yelled, “My shadow is richer than me!” and his shadow immediately opened a bank.
The shadow charged him rent for standing near it.

Then Ram shouted, “This town has too many pigeons!”
Every rooftop exploded into pigeons wearing tiny helmets.
They formed a parliament, fined Ram for littering, and elected a traffic cone as mayor.

Ram panicked and screamed, “Fine! The traffic cone can drive!”
The cone jumped into a taxi, passed the driving test, and started giving everyone emotional advice.
It told a crying baker, “You are more than your bread.”
The baker burst into tears and baked a loaf shaped like a therapist.

By lunchtime, Ram was desperate.
He tried whispering, “Nothing weird is going to happen now.”
The entire town froze.
The sun stopped blinking.
The river held its breath.
Even the pigeons paused in midair.

Ram took one careful step.
The traffic cone leaned over and whispered, “You just made stillness real.”
Then the frozen town began sliding across the street like a giant paused video.
Buildings drifted. Cars floated. The bank-shadow demanded a late fee for time.

Ram finally admitted, “I don’t know what I’m doing.”
That lie became real too.
Every version of Ram from every possible tomorrow appeared around him, all wearing apology hats.
One Ram was a chef. One was a detective. One was just a sock.

The sock-Ram pointed at the camera and said, “The only safe thing in this town is telling the truth.”
So Ram tried it.
“I am scared, I caused this, and I need help.”
The town unfroze.
The pigeons applauded.
The cone retired.
And Ram’s shadow finally sent him a receipt.

It said: “Payment accepted. One honest sentence.”
Then Ram smiled and whispered, “In this town...”"""


def scene_plan() -> dict:
    # 36 fast cuts cover the full two-minute canvas while narration determines
    # the final encoded duration. All props are supported by the local renderer.
    durations = [3.2] * 35 + [3.1]
    cameras = [
        "wide_town", "dramatic_zoom", "medium_follow", "closeup_face",
        "lowAngle", "overhead", "street", "dramatic_zoom", "wide_town",
    ]
    scenes = []
    start = 0.0
    for i, duration in enumerate(durations):
        phase = i % 12
        ram_face = "happy" if i < 12 else ("shocked" if i < 24 else "panicked")
        ram_anim = ["walk", "laugh", "point", "panic", "run", "jump"][i % 6]
        props = []
        if i == 0:
            props.append({"type": "banner", "text": "IN THIS TOWN", "subtext": "EVERY LIE IS REAL", "bg": "#7c3aed", "border": "#facc15", "posts": True, "position": [0, 8.6, -5.0], "scale": 1.05})
        elif phase in (1, 7):
            props.append({"type": "sparkles", "count": 18, "radius": 2.8, "position": [0, 2.3, -1.2], "scale": 1.1})
        elif phase in (2, 8):
            props.append({"type": "floating_taxi", "position": [1.5, 3.8, -3.5], "scale": 0.9, "rotation": 0.2})
        elif phase in (3, 9):
            props.append({"type": "banner", "text": "HONESTY CHECKPOINT", "subtext": "SAY IT OUT LOUD", "bg": "#0369a1", "border": "#facc15", "posts": True, "position": [0, 7.8, -4.5], "scale": 0.92})
        elif phase == 4:
            props.append({"type": "crate_pile", "position": [1.2, 0.14, -2.6], "scale": 1.0})
        elif phase == 5:
            props.append({"type": "wheelchair_ramp", "text": "TRUTH RAMP", "subtext": "KEEP CLEAR", "position": [-1.0, 0.14, -2.0], "scale": 0.85})
        elif phase == 6:
            props.append({"type": "tear_puddle", "position": [0.4, 0.18, -1.4], "scale": 0.85})
        elif phase == 10:
            props.append({"type": "flying_papers", "count": 14, "spread": 2.5, "rise": 4.2, "position": [0, 2.0, -1.6], "scale": 1.1})
        else:
            props.append({"type": "checkmark", "color": "#22c55e", "position": [1.7, 2.8, -2.4], "scale": 1.0})
        actors = [
            {"id": "ram", "role": "ram", "color": "#ef4444", "pants": "#1e3a5f", "skin": "#d99b66", "face": ram_face, "position": [-1.0 + (i % 3) * 0.35, 0.14, 0.55], "rotation": 0.22, "animation": ram_anim},
            {"id": "cone", "role": "tourist", "color": "#f97316", "pants": "#334155", "skin": "#f3bd83", "face": "shocked" if i % 2 else "happy", "position": [1.45, 0.14, -0.2], "rotation": -0.38, "animation": "point" if i % 3 == 0 else "idle"},
        ]
        if i in (6, 7, 8, 20, 21, 22, 33, 34):
            actors.append({"id": "shadow", "role": "mail", "color": "#111827", "pants": "#0f172a", "skin": "#374151", "face": "angry", "position": [2.5, 0.14, -1.2], "rotation": -0.6, "animation": "spin"})
        scenes.append({"start": round(start, 3), "duration": duration, "camera": cameras[i % len(cameras)], "cameraPosition": [1.2 + (i % 3) * 0.6, 4.8 + (i % 2) * 0.7, 14.5 - (i % 4) * 0.5], "cameraTarget": [0, 3.0, -0.6], "sfx": "pop" if i == 0 else ("boom" if phase in (3, 9) else "whoosh"), "shake": 0.7 if phase in (3, 9) else 0, "zoom": 1.0, "props": props, "actors": actors})
        start += duration
    return {"title": "In This Town: The Truth Glitch", "duration": round(start, 3), "background": "#67e8f9", "scenes": scenes}


def episode_script_v2() -> str:
    return """In this town, every building moves to a new address at sunset.
At six o'clock, the bakery climbs onto the courthouse, the school slides under the bridge, and the hospital rolls into the bus station.
Nobody panics because everyone is too busy commuting sideways.

Rhyu, the mayor, chases town hall downhill with a giant key.
Mjay serves soup from a rooftop swimming pool.
Kurt delivers letters to buildings that have not been invented yet.
Even Emer's town dog knows which streets are moving and barks directions like a traffic cop.

Then the market square unfolds into a carnival.
Fruit stalls become bumper cars.
The fountain launches tourists into the sky.
And every person wins the same prize: a suspiciously warm brick.

The train station grows legs and walks to the ocean.
The taxi follows it, dragging the road behind like spaghetti.
People climb in anyway because the sign still says, “Two minutes late.”

Underground, the library sinks beneath the street.
Its books float up as glowing birds and fly into every house.
By breakfast, the furniture has been rearranged according to the plot.

At midnight, the mayor gathers everyone in the stadium.
Ram finally shouts, “Stop moving!”
For one second, the whole town listens.
Then the ground lifts like a stage, revealing a gigantic suitcase underneath.

The town was never a town.
It is a traveling emergency kit packed by the universe for places that need a little chaos.
The mayor slams the suitcase shut.
A kid sits on the latch.
Everyone cheers.

At sunrise, the buildings return to their addresses.
Mostly.
The bakery is still on the courthouse.
The mayor calls it a cultural landmark.
And somewhere below the streets, the suitcase clicks open again.
In this town..."""


def scene_plan_v2() -> dict:
    durations = [3.0] * 30
    districts = [("town", "wide_town", [0, 3.0, -0.4]), ("town", "overhead", [0, 2.5, -0.8]), ("interior", "interior", [0, 2.2, -1.0]), ("town", "street", [0, 2.8, -0.6]), ("town", "lowAngle", [0, 3.2, -0.8]), ("space", "space", [0, 3.4, -1.0])]
    designs = [("ram", "ram", "#ef4444", "#1e3a5f", "#d99b66", [-2.7, 0.14, 0.8]), ("rhyu", "mayor", "#2563eb", "#172554", "#f3bd83", [2.4, 0.14, -1.1]), ("mjay", "chef", "#f59e0b", "#7c2d12", "#c08457", [-0.2, 0.14, -2.0]), ("kurt", "mail", "#22c55e", "#14532d", "#eab07e", [3.3, 0.14, -3.2]), ("emer", "tourist", "#a855f7", "#581c87", "#f3bd83", [-4.0, 0.14, -2.8]), ("rk", "kid", "#06b6d4", "#164e63", "#d99b66", [1.1, 0.14, -4.0])]
    extras = [("neighbor", "tourist", "#f97316", "#7c2d12", "#f3bd83", [-3.6, 0.14, -2.8]), ("vendor", "chef", "#84cc16", "#365314", "#c08457", [0.4, 0.14, -3.6]), ("guard", "mail", "#64748b", "#1e293b", "#d99b66", [3.8, 0.14, -2.4])]
    rng = random.Random(date.today().isoformat())
    active_designs = [designs[0], *rng.sample(designs[1:], 2), rng.choice(extras)]
    scenes, start = [], 0.0
    for i, duration in enumerate(durations):
        phase = i % 10
        environment, camera, target = districts[i % len(districts)]
        props = [{"model": "assets/models/town/building-a.glb", "position": [-4.8, 0.0, -6.0], "scale": 2.4, "rotation": 0.12}, {"model": "assets/models/town/building-f.glb", "position": [4.6, 0.0, -7.0], "scale": 2.7, "rotation": -0.18}]
        if i == 0:
            props.append({"type": "banner", "text": "IN THIS TOWN", "subtext": "THE STREETS HAVE LEGS", "bg": "#7c3aed", "border": "#facc15", "posts": True, "position": [0, 8.0, -5.0], "scale": 1.1})
        elif phase in (1, 6):
            props += [{"model": "assets/models/town/taxi.glb", "position": [2.5, 0.18, -3.5], "scale": 1.5, "rotation": 0.4}, {"type": "sparkles", "count": 24, "radius": 3.5, "position": [0, 3.0, -2.0], "scale": 1.3}]
        elif phase in (2, 7):
            props += [{"model": "assets/models/town/road-crossing.glb", "position": [0, 0.04, -3.0], "scale": 2.0, "rotation": 0}, {"type": "floating_taxi", "position": [0.5, 4.2, -4.5], "scale": 1.1, "rotation": -0.2}]
        elif phase in (3, 8):
            props += [{"type": "banner", "text": "MARKET SQUARE", "subtext": "NOW A CARNIVAL", "bg": "#db2777", "border": "#fde047", "posts": True, "position": [0, 7.0, -4.8], "scale": 0.9}, {"type": "crate_pile", "position": [2.2, 0.14, -2.4], "scale": 1.4}]
        elif phase == 4:
            props += [{"model": "assets/models/town/delivery.glb", "position": [-1.8, 0.15, -4.2], "scale": 1.8, "rotation": 0.3}, {"type": "flying_papers", "count": 20, "spread": 4.0, "rise": 5.2, "position": [0, 3.0, -2.0], "scale": 1.3}]
        else:
            props.append({"type": "sparkles", "count": 14, "radius": 2.5, "position": [-1.5, 2.8, -2.8], "scale": 1.0})
        actors = []
        for j, (actor_id, role, color, pants, skin, position) in enumerate(active_designs):
            actors.append({"id": actor_id, "role": role, "color": color, "pants": pants, "skin": skin, "face": "shocked" if phase in (2, 7) else ("happy" if j % 2 else "panicked"), "position": position, "rotation": (j - 2) * 0.18, "animation": ["walk", "point", "run", "jump", "idle"][((i + j) % 5)]})
        scenes.append({"start": round(start, 3), "duration": duration, "camera": camera, "environment": environment, "cameraPosition": [0, 5.8 if camera in ("wide_town", "overhead", "space") else 3.8, 16.5], "cameraTarget": target, "sfx": "pop" if i == 0 else ("boom" if phase in (3, 8) else "whoosh"), "shake": 0.8 if phase in (3, 8) else 0, "zoom": 1.0, "props": props, "actors": actors})
        start += duration
    return {"title": "In This Town: The Town That Packed Itself", "duration": round(start, 3), "background": "#60a5fa", "scenes": scenes}


def episode_script_v3() -> str:
    return """In this town, every doorway opens to the wrong place.
The bakery door opens onto a beach.
The school door opens three floors above the school.
And the mayor's office opens straight into the town swimming pool.

Nobody knows who built the doors.
They only know one rule: never open the same door twice.

Ram forgets the rule before breakfast.
He opens the red door beside the town hall.
It leads to the market square, but the market square is completely empty.
No shops. No people. Just one chair facing the camera.

Across town, the chef opens a blue door and finds yesterday waiting inside.
The same soup is still boiling.
The same pigeon is still flying.
Even the clock is stuck at seven minutes past noon.

The mayor sends a note through a yellow door.
The note comes back older.
Then it comes back as a tree.
Then the tree grows a tiny door.

By sunset, every doorway in town points to the empty market square.
The streets are quiet.
The shops are dark.
And that lonely chair has moved closer to the fountain.

Ram walks toward it alone.
He opens one final door.
Behind it is the entire town, seen from above, folded inside a cardboard box.

The mayor finally understands.
The doors are not sending people somewhere else.
They are trying to find a way out.

Ram closes the door gently.
The town stays still.
For one peaceful night, every building keeps its address.
Then the chair opens its own door.
In this town..."""


def scene_plan_v3() -> dict:
    durations = [3.0] * 28
    districts = [("town", "wide_town", [0, 2.5, -1.0]), ("town", "street", [-1.0, 1.8, -1.5]), ("interior", "interior", [0, 1.8, -1.4]), ("town", "overhead", [0, 2.2, -1.2]), ("town", "lowAngle", [0, 2.0, -1.4])]
    named = [("ram", "ram", "#ef4444", "#1e3a5f", "#d99b66", [-1.7, 0.14, 0.4]), ("rhyu", "mayor", "#2563eb", "#172554", "#f3bd83", [1.8, 0.14, -1.4]), ("mjay", "chef", "#f59e0b", "#7c2d12", "#c08457", [-1.0, 0.14, -2.2]), ("kurt", "mail", "#22c55e", "#14532d", "#eab07e", [2.0, 0.14, -2.8]), ("emer", "tourist", "#a855f7", "#581c87", "#f3bd83", [-3.2, 0.14, -2.4]), ("rk", "kid", "#06b6d4", "#164e63", "#d99b66", [1.0, 0.14, -3.0])]
    rng = random.Random(date.today().isoformat())
    cast = [named[0], *rng.sample(named[1:], 2)]
    scenes, start = [], 0.0
    for i, duration in enumerate(durations):
        environment, camera, target = districts[i % len(districts)]
        phase = i % 7
        props = [] if i in (18, 19, 20, 21, 22, 23, 24, 25, 26, 27) else [{"model": "assets/models/town/building-a.glb", "position": [-4.8, 0.0, -6.0], "scale": 2.2, "rotation": 0.12}, {"model": "assets/models/town/building-f.glb", "position": [4.5, 0.0, -7.0], "scale": 2.4, "rotation": -0.18}]
        if i in (0, 1):
            props += [{"type": "banner", "text": "IN THIS TOWN", "subtext": "EVERY DOOR IS WRONG", "bg": "#7c3aed", "border": "#facc15", "posts": True, "position": [0, 7.4, -5.0], "scale": 1.0}, {"type": "door", "label": "TOWN HALL", "destination": "SWIMMING POOL", "color": "#dc2626", "position": [0, 0.0, -3.8], "scale": 1.15}]
        elif i in (2, 3, 6, 7):
            props.append({"type": "door", "label": "BAKERY", "destination": "BEACH", "color": "#f97316", "position": [0, 0.0, -3.6], "scale": 1.15})
        elif i in (8, 9, 10, 11):
            props.append({"type": "door", "label": "SCHOOL", "destination": "YESTERDAY", "color": "#2563eb", "position": [0, 0.0, -3.5], "scale": 1.1})
        elif i in (4, 5, 12, 13):
            props += [{"type": "door", "label": "MARKET", "destination": "EMPTY", "color": "#16a34a", "position": [-1.8, 0.0, -3.4], "scale": 0.9}, {"type": "floating_taxi", "position": [2.2, 3.0, -4.0], "scale": 0.8, "rotation": 0.25}]
        elif i in (14, 15, 16, 17):
            props += [{"type": "door", "label": "YELLOW DOOR", "destination": "TREE", "color": "#eab308", "position": [0, 0.0, -3.4], "scale": 1.0}, {"type": "flying_papers", "count": 8, "spread": 2.0, "rise": 3.0, "position": [0, 2.4, -2.5], "scale": 0.8}]
        elif i in (18, 19, 20, 21, 22, 23):
            props += [{"type": "banner", "text": "EMPTY MARKET SQUARE", "subtext": "EVERY DOOR LEADS HERE", "bg": "#0f766e", "border": "#facc15", "posts": True, "position": [0, 6.8, -4.5], "scale": 0.9}, {"type": "chair", "position": [0.9, 0.0, -2.5], "scale": 0.95}]
        elif i in (24, 25, 26, 27):
            props += [{"type": "folded_town", "position": [0, 0.0, -3.0], "scale": 1.0}]
        else:
            props.append({"type": "sparkles", "count": 6, "radius": 1.4, "position": [0.8, 2.0, -2.8], "scale": 0.8})
        visible = [cast[0]] if i % 4 == 0 else [cast[i % len(cast)]]
        if i in (3, 10, 18, 24):
            visible = [cast[0], cast[(i // 3) % len(cast)]]
        actors = [{"id": actor_id, "role": role, "color": color, "pants": pants, "skin": skin, "face": "shocked" if phase in (2, 5) else ("happy" if phase == 0 else "panicked"), "position": position, "rotation": (j - 0.5) * 0.2, "animation": ["idle", "walk", "point", "run", "panic"][((i + j) % 5)]} for j, (actor_id, role, color, pants, skin, position) in enumerate(visible)]
        scenes.append({"start": round(start, 3), "duration": duration, "camera": camera, "environment": environment, "cameraPosition": [0, 4.4 if camera == "wide_town" else 3.2, 18.5], "cameraTarget": target, "sfx": "pop" if i == 0 else ("boom" if i in (10, 20, 27) else "whoosh"), "shake": 0.35 if i in (10, 20) else 0, "zoom": 1.0, "props": props, "actors": actors})
        start += duration
    return {"title": "In This Town: Every Door Is Wrong", "duration": round(start, 3), "background": "#72d6ff", "scenes": scenes}


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, cwd=ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true", help="invoke configured publisher adapters after rendering")
    args = parser.parse_args()
    today = date.today().isoformat()
    day_dir = OUTPUT / "daily" / today
    day_dir.mkdir(parents=True, exist_ok=True)
    plan_data = scene_plan_v3()
    SCRIPT.write_text(episode_script_v3() + "\n", encoding="utf-8")
    PLAN.write_text(json.dumps(plan_data, indent=2) + "\n", encoding="utf-8")
    run([str(ROOT / ".venv/bin/python"), "scripts/generate_audio.py", "script.txt", "--voice", "en-US-GuyNeural", "--rate", "+15%", "--hook", plan_data["title"].replace("In This Town: ", ""), "--output", "output/voiceover.mp3", "--captions", "output/captions.ass"])
    run(["node", "scripts/render_video.js", "--scene", "scene_plan.json", "--audio", "output/voiceover.mp3", "--captions", "output/captions.ass", "--output", "output/final_video.mp4", "--inspect"])
    run([str(ROOT / ".venv/bin/python"), "scripts/build_publish_package.py", "--script", "script.txt", "--scene", "scene_plan.json", "--video", "output/final_video.mp4", "--out-dir", str(OUTPUT)])
    for name in ("script.txt", "scene_plan.json", "voiceover.mp3", "captions.ass", "final_video.mp4", "publish_package.json", "post_copy.txt", "cover.png", "cover_text.png"):
        src = ROOT / name if name in {"script.txt", "scene_plan.json"} else ROOT / "output" / name
        if src.exists():
            shutil.copy2(src, day_dir / name)
    inspection = OUTPUT / "inspection"
    if inspection.exists():
        target = day_dir / "inspection"
        target.mkdir(exist_ok=True)
        for frame in inspection.glob("frame-*.png"):
            shutil.copy2(frame, target / frame.name)
    print(f"Daily episode ready: {day_dir / 'final_video.mp4'}")
    if args.publish:
        pkg = json.loads((day_dir / "publish_package.json").read_text(encoding="utf-8"))
        results = publish_all(
            day_dir / "final_video.mp4",
            pkg["platforms"]["youtube"]["title"],
            pkg["platforms"]["tiktok"]["caption"],
        )
        for result in results:
            suffix = f" ({result.url})" if result.url else ""
            print(f"Publish {result.platform}: {result.status} — {result.detail}{suffix}")


if __name__ == "__main__":
    main()
