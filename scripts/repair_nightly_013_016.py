"""Repair 013-016 with readable cameras and physical actor/prop contact.

This is intentionally episode-specific: it preserves the narration and staged
objects, but replaces the generic framing/stock-gesture presentation that made
the first renders fail story review.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUGS = (
    "013-rain-returns-p1",
    "014-rain-returns-p2",
    "015-robot-rehearsal-p1",
    "016-robot-rehearsal-p2",
)


def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node.get("children", []))


def node_map(scene):
    out = {}
    for prop in scene.get("props", []):
        if prop.get("type") == "story_stage":
            for node in walk(prop.get("nodes", [])):
                if node.get("id"):
                    out[node["id"]] = node
    return out


def contact(actor, target, side="right"):
    actor.setdefault("hand_targets", {})[side] = {
        "keys": [[0.12, target], [0.42, target], [0.72, target], [1.0, target]]
    }
    actor["gaze_target"] = target


def repair(slug, stamp):
    src = ROOT / "queue" / "_done" / slug
    plan_path = src / "scene_plan.json"
    backup = ROOT / "queue_backups" / ("nightly-repair-013-016-" + stamp)
    backup.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, backup / slug)
    plan = json.loads(plan_path.read_text())
    is_time = slug.startswith(("015-", "016-"))
    actor_id = "Tess" if is_time else "Sable"

    # Camera coverage keeps the active prop and the contacting actor in frame.
    coverage = {
        0: ([1.0, 6.5, 18.0], [0.0, 2.7, -0.8], 44),
        1: ([-0.6, 4.1, 12.0], [0.0, 2.4, 0.0], 42),
        2: ([1.0, 3.9, 11.5], [0.0, 2.3, -0.5], 40),
        3: ([-1.0, 4.2, 12.5], [-0.8, 2.2, -0.8], 42),
        4: ([0.0, 7.5, 15.5], [0.0, 1.8, -1.5], 46),
        5: ([-0.8, 4.3, 11.5], [0.0, 2.5, 0.0], 40),
        6: ([1.0, 4.0, 13.5], [0.0, 2.5, -1.0], 42),
        7: ([0.0, 4.5, 11.0], [0.0, 2.5, 0.0], 39),
        8: ([0.0, 7.0, 14.5], [0.0, 1.8, -0.5], 45),
        9: ([1.0, 4.3, 12.0], [0.0, 2.2, 0.0], 41),
        10: ([-0.8, 4.0, 12.0], [0.0, 2.4, -1.0], 41),
        11: ([0.0, 4.2, 10.5], [0.0, 2.3, -0.5], 38),
    }
    if is_time:
        # The time pair's central object is the clock/calendar set.
        targets = {
            1: [0.8, 2.6, 0.5], 2: [1.2, 2.3, 0.6], 3: [0.0, 2.5, -1.3],
            5: [1.0, 2.3, 0.6], 7: [0.0, 2.5, -1.3], 8: [0.5, 2.0, 0.5],
            10: [0.3, 2.2, 0.5], 11: [0.5, 2.0, 0.5],
        }
    else:
        targets = {
            1: [0.7, 2.5, 0.7], 2: [0.5, 2.1, -1.2], 3: [-1.0, 1.5, -1.1],
            5: [0.7, 2.5, 0.7], 7: [0.5, 2.1, -1.2], 8: [0.5, 2.0, 0.7],
            10: [0.5, 2.2, 0.7], 11: [0.5, 2.0, 0.7],
        }

    for index, scene in enumerate(plan["scenes"]):
        scene["environment"] = "story"
        scene["cameraPosition"], scene["cameraTarget"], scene["fov"] = coverage[index]
        scene["camera"] = "wide_town" if index == 0 else scene.get("camera", "medium_follow")
        actors = {a.get("id"): a for a in scene.get("actors", [])}
        actor = actors.get(actor_id)
        if actor and index in targets:
            actor["animation"] = "story_reach" if index in (1, 5, 10, 11) else "story_point"
            contact(actor, targets[index])
            if index in (8, 11):
                contact(actor, targets[index], "left")
        if actor and index in (3, 7, 9):
            actor["face"] = "panicked"
        ids = [n["id"] for n in node_map(scene).values()]
        evidence = scene.get("story_evidence", {})
        evidence["status"] = "repaired_pending_render_review"
        evidence["objects"] = [x for x in evidence.get("objects", []) if x in ids] or ids[-1:]
        evidence["expected"] = scene["narration"] + " Visible actor contact and a tracked prop consequence are both required."
        scene["story_evidence"] = evidence
        scene["shot_intent"] = scene["narration"] + " Actor physically contacts the named prop and the tracked consequence remains visible."

    script = (src / "script.txt").read_text()
    plan["script_sha256"] = hashlib.sha256(script.encode()).hexdigest()
    plan["storyboard_version"] = 2
    plan["requires_story_review"] = True
    plan["lazyScenes"] = True
    plan_path.write_text(json.dumps(plan, indent=2) + "\n")
    print(f"repaired {slug}; backup={backup}")


if __name__ == "__main__":
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for slug in SLUGS:
        repair(slug, stamp)
