#!/usr/bin/env python3
"""Repair the 017-019 final-video staging defects found in nightly review.

The authored story-stage objects existed, but the stock camera targets were
above the action and the reaching actors had no physical contact targets.  This
patch keeps narration and cast intact while making the named object and the
cause/effect readable in the final portrait frame.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ("017-name-tax-p1", "018-name-tax-p2", "019-memory-rain-p1")


def nodes(prop):
    if prop.get("type") != "story_stage":
        return []
    out = []
    def walk(items):
        for n in items:
            out.append(n)
            walk(n.get("children", []))
    walk(prop.get("nodes", []))
    return out


def main():
    for slug in SLUGS:
        p = ROOT / "queue" / "_done" / slug / "scene_plan.json"
        plan = json.loads(p.read_text())
        for sc in plan["scenes"]:
            stage = [n for prop in sc.get("props", []) for n in nodes(prop)]
            if not stage:
                continue
            # Keep the object/action in the central phone-safe region.  The
            # original presets targeted faces at y~4, cropping small props.
            xs = [float(n.get("position", [0, 1.5, 0])[0]) for n in stage]
            ys = [float(n.get("position", [0, 1.5, 0])[1]) for n in stage]
            tx = max(-1.0, min(1.0, sum(xs) / len(xs)))
            ty = max(1.55, min(2.75, sum(ys) / len(ys) + 0.35))
            # A wider, near-centred portrait keeps both the actor's head/feet
            # and the causal prop visible instead of letting the actor occlude
            # it from the earlier side angle.
            sc["cameraPosition"] = [round(tx * 0.35, 3), 4.7, 14.5]
            sc["cameraTarget"] = [round(tx, 3), 2.8, 0]
            sc["fov"] = 46

            # Make every narrated reach/inspection/point resolve to a physical
            # hand contact.  The target follows the first visible stage node.
            for actor in sc.get("actors", []):
                if actor.get("animation") not in {"story_reach", "story_inspect", "story_point"}:
                    continue
                ax = float(actor.get("position", [0, 0, 0])[0])
                target = stage[0].get("position", [0, 1.5, 0])
                p0 = [ax + (0.45 if ax <= target[0] else -0.45), 2.15, 0]
                p1 = [float(target[0]), max(1.25, float(target[1])), 0]
                actor["hand_targets"] = {
                    "right": {"keys": [[0.05, p0], [0.62, p1], [1.0, p1]]}
                }
        p.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
        print(p)


if __name__ == "__main__":
    main()
