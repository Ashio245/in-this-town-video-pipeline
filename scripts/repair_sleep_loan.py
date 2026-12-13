"""Repair the sleep-loan pair with explicit prop contact and readable acting."""
import json, shutil
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]

def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n.get("children", []))

def nodes(scene):
    out = {}
    for prop in scene.get("props", []):
        if prop.get("type") == "story_stage":
            for n in walk(prop.get("nodes", [])):
                if n.get("id"): out[n["id"]] = n
    return out

def target(actor, side, xyz):
    actor.setdefault("hand_targets", {})[side] = xyz

def track(node, channel, start, end, a, b):
    node.setdefault("tracks", []).append({"channel": channel, "start": start, "end": end, "from": a, "to": b})

def repair(slug):
    src = ROOT / "queue" / slug
    if not src.exists(): src = ROOT / "queue" / "_done" / slug
    plan_path = src / "scene_plan.json"
    plan = json.loads(plan_path.read_text())
    backup = ROOT / "queue_backups" / ("sleep-repair-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copy2(plan_path, backup / (slug + ".json"))
    for i, scene in enumerate(plan["scenes"]):
        ns = nodes(scene)
        actors = {a["id"]: a for a in scene.get("actors", [])}
        scene["shot_intent"] = scene.get("shot_intent", "") + " Readable single action with visible prop contact and consequence."
        # Deliberate coverage: each beat gets a camera that explains the action.
        coverage = {
            0: ("wide_town", [0.5, 6, 24], [0, 3, 0]),
            1: ("closeup_face", [-1.0, 3.4, 14], [-1.0, 2.5, 0]),
            2: ("medium_follow", [0, 3.8, 15], [0, 2.8, 0]),
            3: ("dramatic_zoom", [-1.2, 3.8, 14], [-1, 2.8, 1]),
            4: ("lowAngle", [0, 2.5, 14], [0, 2.2, 0]),
            5: ("overhead", [0, 8, 16], [0, 1, 0]),
            6: ("medium_follow", [0, 4, 16], [0, 2.4, 0]),
            7: ("dramatic_zoom", [0, 4.2, 13], [0, 2.8, 0]),
            8: ("overhead", [0, 8, 15], [0, 1.2, 0]),
            9: ("closeup_face", [0, 3.5, 13], [0, 2.8, 1]),
            10: ("medium_follow", [-1, 3.6, 14], [0, 1.8, 0]),
            11: ("dramatic_zoom", [0, 3.5, 12], [0, 1.2, 0]),
            12: ("closeup_face", [0, 3.8, 13], [0, 3, 0]),
            13: ("medium_follow", [0, 4, 16], [0, 1.8, 0]),
            14: ("closeup_face", [0, 4, 13], [0, 3, 0]),
            15: ("dramatic_zoom", [0, 4.2, 12], [0, 3.2, 1]),
            16: ("lowAngle", [0, 3, 14], [0, 2.4, 0]),
            17: ("wide_town", [0, 6, 20], [0, 2, 0]),
            18: ("dramatic_zoom", [0, 4, 13], [0, 2.2, 0]),
            19: ("overhead", [0, 8, 16], [0, 2.2, 0]),
            20: ("medium_follow", [1, 3.8, 14], [1, 1.8, 0]),
            21: ("closeup_face", [0, 4, 13], [0, 3.2, 0]),
        }
        scene["camera"], scene["cameraPosition"], scene["cameraTarget"] = coverage.get(i, coverage[0])
        if i == 1 and "Rhyu" in actors and "can" in ns:
            target(actors["Rhyu"], "right", [-1.7, 3.7, 1.0]); track(ns["can"], "position", .15, .8, [-1.7, 2.5, 1], [-1.7, 3.7, 1])
        elif i == 2 and "RK" in actors and "receipt" in ns:
            target(actors["RK"], "right", [0, 2.8, 1]); track(ns["receipt"], "position", .15, .8, [0, 1.8, 0], [0, 2.8, 1])
        elif i == 3 and "Rhyu" in actors and "receipt" in ns:
            target(actors["Rhyu"], "right", [-1.0, 2.8, 1]); target(actors["Rhyu"], "left", [-1.6, 2.5, 1])
        elif i in (4, 7) and "Rhyu" in actors and "coin" in ns:
            target(actors["Rhyu"], "right", [-.2, 2.8, 1]); track(ns["coin"], "position", .15, .8, [-1, 3, 1], [.8, 2.8, -1])
        elif i == 5:
            scene["camera"] = "dramatic_zoom"
        elif i == 8 and "RK" in actors and "pillow" in ns:
            target(actors["RK"], "both", [2, 1.8, 1]); track(ns["pillow"], "position", .05, .65, [2, 5, 1], [2, .8, 1])
        elif i == 10 and "Rhyu" in actors and "can" in ns:
            target(actors["Rhyu"], "right", [-.1, 1.7, -1]); track(ns["can"], "position", .15, .8, [-1, 2.6, 1], [0, 1.6, -1])
        elif i == 11 and "Rhyu" in actors and "can" in ns:
            target(actors["Rhyu"], "right", [0, 1.0, 1]); scene["camera"] = "closeup_face"
        elif i == 14 and "RK" in actors and "receipt" in ns:
            target(actors["RK"], "right", [0, 3, 1])
        elif i in (15, 16) and "RK" in actors:
            target(actors["RK"], "right", [0, 3.2, 1])
        elif i == 20 and "Rhyu" in actors:
            target(actors["Rhyu"], "right", [1.9, .85, 1]); target(actors["Rhyu"], "left", [0, 3, 1])
        elif i == 21 and "RK" in actors:
            target(actors["RK"], "right", [1.6, 4.1, 1]); scene["camera"] = "closeup_face"
    plan_path.write_text(json.dumps(plan, indent=2) + "\n")
    print(f"repaired {slug}; backup={backup}")

if __name__ == "__main__":
    repair("007-sleep-loan-p1")
    repair("008-sleep-loan-p2")
