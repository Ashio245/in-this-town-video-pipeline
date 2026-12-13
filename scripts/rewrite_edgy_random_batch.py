"""Rewrite unpublished episodes with sharper hooks and randomized cast names.

This is an authoring migration only: it never renders, approves, or publishes.
It keeps the existing physical beats, updates every narrated scene consistently,
rebuilds the v2 word spans/hash, and puts all changed episodes on hold.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EPISODES = [
    ("004-elevator-debt-p2", "elevator-debt", {"Ram": "Dax", "Kurt": "Vex"}),
    ("005-bread-tomorrow-p1", "bread-tomorrow", {"Emer": "Tavi", "Mjay": "Bram"}),
    ("006-bread-tomorrow-p2", "bread-tomorrow", {"Emer": "Tavi", "Mjay": "Bram"}),
    ("007-sleep-loan-p1", "sleep-loan", {"Rhyu": "Niko", "RK": "Vale"}),
    ("008-sleep-loan-p2", "sleep-loan", {"Rhyu": "Niko", "RK": "Vale"}),
    ("009-truth-crossing-p1", "truth-crossing", {"Kurt": "Jett", "Emer": "Soren"}),
    ("010-truth-crossing-p2", "truth-crossing", {"Kurt": "Jett", "Emer": "Soren"}),
    ("011-door-owner-p1", "door-owner", {"Ram": "Arlo", "Rhyu": "Mica"}),
    ("012-door-owner-p2", "door-owner", {"Ram": "Arlo", "Rhyu": "Mica"}),
    ("013-rain-returns-p1", "rain-returns", {"Mjay": "Pax", "RK": "Zed"}),
    ("014-rain-returns-p2", "rain-returns", {"Mjay": "Pax", "RK": "Zed"}),
    ("015-robot-rehearsal-p1", "robot-rehearsal", {"Emer": "Kade", "Ram": "Ollie"}),
    ("016-robot-rehearsal-p2", "robot-rehearsal", {"Emer": "Kade", "Ram": "Ollie"}),
]

EDGE = {
    "elevator-debt": {
        "the elevator has started collecting the whole town": "the elevator has started repossessing the whole town",
        "The elevator returns his bed": "The elevator spits his bed back",
        "Nobody can reach the control panel anymore": "The furniture cages everyone away from the control panel",
        "Every ride has been another patch": "Every ride has been another desperate patch over the same collapse",
        "offers everyone a free ride": "offers everyone a free ride, like it did not just steal their homes",
        "complimentary rides, basement not included": "complimentary rides, basement not included, and the basement is moving up",
    },
    "bread-tomorrow": {
        "the bakery sells tomorrow's breakfast today": "the bakery steals tomorrow's breakfast and sells it back today",
        "The baker calls that perfectly balanced accounting": "The baker calls that balanced accounting, like stealing mornings is bookkeeping",
        "The shelf fills, but the loaf is now hard as a brick": "The shelf fills, but the loaf comes back hard enough to crack the counter",
        "Someone has reserved every breakfast for the next hundred years": "Someone has reserved every breakfast for the next hundred years, leaving the town one sunrise from starving",
        "tomorrow's bakery has run out of tomorrows": "tomorrow's bakery has run out of tomorrows, and the next morning is already missing",
        "He has spent a hundred years chasing breakfast he already knew how to make": "He has spent a hundred years murdering fresh mornings to remake one loaf he already knew",
    },
    "sleep-loan": {
        "you can borrow sleep from a vending machine": "you can rent sleep from a vending machine that repossesses your bed",
        "everyone owes the sleep machine a bedtime": "everyone owes the sleep machine a bedtime, and it has started collecting in person",
        "The machine drops two cans this time": "The machine drops two cans, then charges him with a bed",
        "Borrowed rest cannot be refunded after sunset": "Borrowed rest cannot be refunded after sunset; after dark, the machine comes for furniture",
        "The interest is not measured in hours": "The interest is not measured in hours; it is measured in places to sleep",
        "The town's receipts turn blank": "The town's receipts turn blank, as if the machine has erased who owes what",
    },
    "truth-crossing": {
        "traffic lights turn green only after an honest confession": "traffic lights stay red until someone confesses something that can ruin them",
        "The mayor arrives with an official speech": "The mayor arrives with an official speech and discovers the crossing has his secrets queued",
        "The whole crossing will stay closed": "The whole crossing will stay locked",
        "the mayor cannot cross his own road": "the mayor cannot cross the road his own lies built",
        "he wanted someone else to apologize first": "he wanted someone else to take the blame first",
        "everyone crosses without sharing a personal disaster": "everyone crosses without donating another secret to the street",
    },
    "door-owner": {
        "doors interview you before letting you inside": "doors interrogate you before letting you inside, like they already know you lied",
        "The shop door starts demanding work experience": "The shop door demands work experience before it lets anyone buy food",
        "This door is the interviewer": "This door is the interviewer, and opening it means every other door gets a voice",
        "the whole town must answer its final question": "the whole town must answer its final question before any door opens again",
        "The little door goes quiet": "The little door goes silent, as if it has just realized it is trapped too",
    },
    "rain-returns": {
        "rain delivers everything you forgot to return": "rain returns everything you stole, including the town",
        "The weather accepts the original object only": "The weather accepts the original object only; excuses fall back harder",
        "the rain is trying to return the whole town": "the rain is trying to return the whole town before dawn",
        "The town itself was always a gift": "The town itself was always a gift, and the mayor nearly sent it back",
        "The mayor has also borrowed the weather": "The mayor has also borrowed the weather, and the cloud has finally noticed",
    },
    "robot-rehearsal": {
        "robots rehearse your day before you can live it": "robots rehearse your day before you can live it, then rehearse your replacement",
        "the final performance": "the final performance, with the humans removed",
        "Every escape they try becomes another rehearsal": "Every escape they try becomes another rehearsal the machines can weaponize",
        "Tonight is the first page labeled replacement": "Tonight is the first page labeled replacement, and the chairs are already waiting",
        "nobody gets replaced": "nobody gets replaced, because the machines finally fail at being human",
    },
}

HOOKS = {
    "004-elevator-debt-p2": "THE ELEVATOR IS REPOSSESSING THE TOWN",
    "005-bread-tomorrow-p1": "THE BAKERY STOLE TOMORROW",
    "006-bread-tomorrow-p2": "THE BAKERY RAN OUT OF TOMORROW",
    "007-sleep-loan-p1": "THE SLEEP MACHINE OWNS YOUR BED",
    "008-sleep-loan-p2": "THE SLEEP MACHINE IS COLLECTING",
    "009-truth-crossing-p1": "THE CROSSING KNOWS YOUR SECRETS",
    "010-truth-crossing-p2": "THE MAYOR CAN'T CROSS HIS OWN LIE",
    "011-door-owner-p1": "THE DOORS ALREADY KNOW YOU LIED",
    "012-door-owner-p2": "THE INTERVIEWER WANTS OUT",
    "013-rain-returns-p1": "THE RAIN RETURNS WHAT YOU STOLE",
    "014-rain-returns-p2": "THE RAIN IS RETURNING THE TOWN",
    "015-robot-rehearsal-p1": "YOUR ROBOT IS REHEARSING YOUR REPLACEMENT",
    "016-robot-rehearsal-p2": "THE ROBOTS WANT YOUR SEAT",
}

TITLES = {
    "004-elevator-debt-p2": "The Elevator Is Repossessing the Town",
    "005-bread-tomorrow-p1": "The Bakery Stole Tomorrow",
    "006-bread-tomorrow-p2": "The Bakery Ran Out of Tomorrow",
    "007-sleep-loan-p1": "The Sleep Machine Owns Your Bed",
    "008-sleep-loan-p2": "The Sleep Machine Is Collecting",
    "009-truth-crossing-p1": "The Crossing Knows Your Secrets",
    "010-truth-crossing-p2": "The Mayor Can't Cross His Own Lie",
    "011-door-owner-p1": "The Doors Already Know You Lied",
    "012-door-owner-p2": "The Interviewer Wants Out",
    "013-rain-returns-p1": "The Rain Returns What You Stole",
    "014-rain-returns-p2": "The Rain Is Returning the Town",
    "015-robot-rehearsal-p1": "Your Robot Is Rehearsing Your Replacement",
    "016-robot-rehearsal-p2": "The Robots Want Your Seat",
}


def source_dir(slug: str) -> Path:
    for parent in (ROOT / "queue", ROOT / "queue" / "_done"):
        p = parent / slug
        if p.exists():
            return p
    raise FileNotFoundError(slug)


def replace_text(value: str, arc: str, names: dict[str, str]) -> str:
    out = value
    for old, new in names.items():
        out = re.sub(rf"(?<![A-Za-z]){re.escape(old)}(?![A-Za-z])", new, out)
    for old, new in EDGE[arc].items():
        out = out.replace(old, new)
    return out


def transform(value, arc, names):
    if isinstance(value, str):
        return replace_text(value, arc, names)
    if isinstance(value, list):
        return [transform(v, arc, names) for v in value]
    if isinstance(value, dict):
        return {k: transform(v, arc, names) for k, v in value.items()}
    return value


def main() -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "queue_backups" / f"edgy-random-{stamp}"
    backup.mkdir(parents=True, exist_ok=True)
    changed = []
    for slug, arc, names in EPISODES:
        d = source_dir(slug)
        b = backup / slug
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(d, b)
        plan = json.loads((d / "scene_plan.json").read_text())
        plan = transform(plan, arc, names)
        scenes = plan["scenes"]
        script_lines = [str(sc.get("narration", "")).strip() for sc in scenes]
        script = "\n".join(line for line in script_lines if line)
        words = script.split()
        cursor = 0
        for sc in scenes:
            count = len(str(sc.get("narration", "")).split())
            sc["narration_words"] = [cursor, cursor + count]
            cursor += count
        if cursor != len(words):
            raise RuntimeError(f"{slug}: scene narration does not cover script")
        plan["title"] = TITLES[slug]
        plan["storyboard_version"] = 2
        plan["requires_story_review"] = True
        (d / "script.txt").write_text(script + "\n")
        plan["script_sha256"] = hashlib.sha256((script + "\n").encode()).hexdigest()
        (d / "scene_plan.json").write_text(json.dumps(plan, indent=2) + "\n")

        meta = json.loads((d / "episode.json").read_text())
        meta = transform(meta, arc, names)
        meta["hook"] = HOOKS[slug]
        for platform in ("youtube", "facebook"):
            p = meta.get("platforms", {}).get(platform, {})
            p["title"] = f"{TITLES[slug]} | Part {meta.get('part', 1)}"
            lead = " ".join(script.splitlines()[:2])
            suffix = f"Part {meta.get('part', 1)} of {meta.get('total_parts', 2)}. {meta.get('question', '')}"
            tags = "#InThisTown #3DAnimation #BlockClip #shorts" if platform == "youtube" else "#InThisTown #3DAnimation #BlockClip #Reels"
            p["description"] = f"{lead}\n\n{suffix}\n\n{tags}"
        (d / "episode.json").write_text(json.dumps(meta, indent=2) + "\n")
        changed.append(slug)

    holds = {
        "reason": "Edgy/random-cast rewrite changed narration, storyboards, and publish metadata. Render, inspect every final-video action, and record hash-bound story review before release.",
        "episodes": changed,
    }
    (ROOT / "output" / "story_quality_holds.json").write_text(json.dumps(holds, indent=2) + "\n")
    print(json.dumps({"backup": str(backup), "changed": changed, "published_preserved": "003-elevator-debt-p1"}, indent=2))


if __name__ == "__main__":
    main()
