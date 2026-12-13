"""Rebuild the unpublished slate with story-specific places and actions.

This is an authoring migration only: it never renders, approves, or publishes.
Each beat owns a physical prop consequence so Luna's files remain small while
the renderer receives concrete choreography.
"""
from __future__ import annotations
import copy, hashlib, json, shutil
from datetime import datetime
from pathlib import Path

from storyboard_objects import box, sign, obj, move, vanish, appear, track

ROOT = Path(__file__).resolve().parents[1]

ARCS = {
    "powers": {"names": ("Nova", "Rook"), "hook": "YOUR POWER HAS A PRICE", "title": "The Power That Ages the Town", "theme": "truth", "color": "#ef4444"},
    "gods": {"names": ("Ivo", "Mara"), "hook": "THE GODS ANSWER LITERALLY", "title": "The Gods Heard Everything", "theme": "door", "color": "#8b5cf6"},
    "horror": {"names": ("Vera", "Kian"), "hook": "DON'T BLINK AT THE DOOR", "title": "The Monster Behind the Red Door", "theme": "door", "color": "#991b1b"},
    "curses": {"names": ("Cleo", "Juno"), "hook": "EVERY LIE BECOMES REAL", "title": "The Town That Grows Your Lies", "theme": "truth", "color": "#f59e0b"},
    "monsters": {"names": ("Sable", "Oren"), "hook": "MONSTERS COLLECT MEMORIES", "title": "The Monster That Charged Rent", "theme": "sleep", "color": "#0f766e"},
    "time": {"names": ("Tess", "Bram"), "hook": "TOMORROW ARRIVED FIRST", "title": "The Day That Ran Backward", "theme": "rain", "color": "#2563eb"},
}

SLATE = {
    "005-bread-tomorrow-p1": ("powers", 1), "006-bread-tomorrow-p2": ("powers", 2),
    "007-sleep-loan-p1": ("gods", 1), "008-sleep-loan-p2": ("gods", 2),
    "009-truth-crossing-p1": ("horror", 1), "010-truth-crossing-p2": ("horror", 2),
    "011-door-owner-p1": ("curses", 1), "012-door-owner-p2": ("curses", 2),
    "013-rain-returns-p1": ("monsters", 1), "014-rain-returns-p2": ("monsters", 2),
    "015-robot-rehearsal-p1": ("time", 1), "016-robot-rehearsal-p2": ("time", 2),
}

PAIRS = {}
for _slug, (_arc, _part) in SLATE.items():
    PAIRS.setdefault(_arc, {})[_part] = _slug

CAMERAS = ["wide_town", "medium_follow", "closeup_face", "lowAngle", "overhead", "dramatic_zoom", "medium_follow", "wide_town", "closeup_face", "lowAngle", "dramatic_zoom", "wide_town"]

def scene_ground(theme, index=0):
    palettes = {"truth": "#a9c7d2", "door": "#b9c9d8", "sleep": "#b2c8d6", "rain": "#87b9c8"}
    base = [box("ground", (0,-.17,0), (36,.3,32), palettes.get(theme, "#b8c7d5")),
            box("rear-left", (-7,3.5,-6), (5,7,1.2), "#8db5c5"),
            box("rear-right", (7,3.5,-6), (5,7,1.2), "#e8ba8c")]
    setpiece = index % 4
    if setpiece == 0:
        base.append(obj("town", "landmark-town", (0, 0, -5), scale=.9))
    elif setpiece == 1:
        base.extend([obj("desk", "landmark-desk", (-2.5, 0, -2.5), scale=.7), obj("shelf", "landmark-shelf", (3, 0, -3), scale=.7)])
    elif setpiece == 2:
        base.extend([obj("door", "landmark-door", (2.5, 0, -3), scale=.75), obj("frame", "landmark-frame", (-2.5, 0, -3), scale=.75)])
    else:
        base.extend([obj("gate", "landmark-gate", (0, 0, -3), scale=.8), obj("signal", "landmark-signal", (-3, 0, -3), scale=.65)])
    return base

def actor(name, x, face, animation, color):
    return dict(id=name, role="citizen", color=color, pants="#1e293b", skin="#f3bd83", hair="#292524", hairStyle="short", face=face, position=[x, 0, .8], rotation=0, animation=animation)

def physical(arc, i, part):
    c = ARCS[arc]["color"]
    if arc == "powers":
        core = box(f"power-core-{i}", (0, 1.2, -1.5), (2.4, 2.1, .8), c)
        sparks = [box(f"spark-{i}-{j}", (x, 2.7 + j*.25, -1.3), (.16, 1.2, .16), "#facc15") for j, x in enumerate((-1.3, 1.3))]
        if i in (1, 4, 7, 10): track(core, "scale", [1, 1, 1], [2.1, 2.1, 2.1])
        if i in (2, 5, 8, 11): move(core, [2.4, 1.2, -1.5])
        return [core, *sparks, sign(f"power-sign-{i}", "POWER CORE" if i % 3 == 0 else "ONE USE = ONE YEAR", (0, 6.5, -3))]
    if arc == "gods":
        altar = box(f"altar-{i}", (0, .3, -1.5), (4, .5, 2.5), "#6d28d9")
        coin = obj("coin", f"prayer-coin-{i}", (0, 1.5, .8))
        halo = box(f"halo-{i}", (0, 4.0, -1.5), (3.4, .18, .18), "#f5d0fe")
        if i in (1, 4, 7, 10): move(coin, [2.2, 2.4, -1.0])
        if i in (2, 5, 8, 11): track(halo, "scale", [1, 1, 1], [2.5, 2.5, 2.5])
        return [altar, coin, halo, sign(f"god-sign-{i}", "PRAY CAREFULLY" if i % 3 else "ALTAR OF LITERAL ANSWERS", (0, 6.5, -3))]
    if arc == "horror":
        door = obj("door", f"red-door-{i}", (0, 0, -2))
        eye = box(f"red-eye-{i}", (0, 3.1, -1.75), (.55, .25, .1), "#ef4444")
        shadow = box(f"shadow-{i}", (0, .2, .7), (2.2, .08, 1.5), "#172033")
        if i in (1, 4, 7, 10):
            from storyboard_objects import opened
            opened(door)
        if i in (2, 5, 8, 11): vanish(eye)
        if i in (3, 6, 9): move(shadow, [2.6, .2, .7])
        return [door, eye, shadow, sign(f"horror-sign-{i}", "DO NOT BLINK" if i % 3 else "RED DOOR", (0, 6.5, -3))]
    if arc == "curses":
        ledger = obj("notebook", f"lie-ledger-{i}", (0, 2.0, .6), text="LIE LEDGER")
        scratch = box(f"scar-{i}", (0, 2.0, -1.7), (.18, 2.8, .14), c)
        statue = box(f"lie-statue-{i}", (2.0, 1.2, -1.2), (1.2, 2.4, 1.0), "#b45309")
        if i in (1, 4, 7, 10): track(scratch, "scale", [1, .1, 1], [1, 2.8, 1])
        if i in (2, 5, 8, 11): move(ledger, [-2.2, 2.0, .6])
        if i in (3, 6, 9): track(statue, "scale", [1, 1, 1], [2, 2, 2])
        return [ledger, scratch, statue, sign(f"curse-sign-{i}", "EVERY LIE LEAVES A SCAR", (0, 6.5, -3))]
    if arc == "monsters":
        jar = obj("can", f"memory-jar-{i}", (0, 2.0, .6), text="MEMORY")
        claw = box(f"claw-{i}", (2.0, 1.2, -1.3), (.35, 2.8, .25), c)
        bed = obj("bed", f"rent-bed-{i}", (-2.0, 0, -1.2))
        if i in (1, 4, 7, 10): move(jar, [2.2, 2.0, .6])
        if i in (2, 5, 8, 11): track(claw, "position", [2.0, 1.2, -1.3], [0, 1.2, -1.3])
        if i in (3, 6, 9): vanish(bed)
        return [jar, claw, bed, sign(f"monster-sign-{i}", "RENT: ONE MEMORY", (0, 6.5, -3))]
    # time
    clock = box(f"clock-face-{i}", (0, 2.0, -1.4), (2.5, 2.5, .25), c)
    hand = box(f"clock-hand-{i}", (0, 2.0, -1.7), (.16, 2.0, .12), "#dbeafe")
    calendar = obj("paper", f"calendar-{i}", (2.0, 2.0, .6), text="TOMORROW")
    if i in (1, 4, 7, 10): track(hand, "rotation", [0, 0, 0], [0, 0, -2.8])
    if i in (2, 5, 8, 11): move(calendar, [-2.2, 2.0, .6])
    if i in (3, 6, 9): track(clock, "scale", [1, 1, 1], [.6, .6, .6])
    return [clock, hand, calendar, sign(f"time-sign-{i}", "TOMORROW FIRST", (0, 6.5, -3))]

def lines(arc, part):
    a, b = ARCS[arc]["names"]
    if arc == "powers" and part == 1:
        return [
            f"In this town, every superpower lasts exactly one year, and Nova just stole one from the town's red power core.",
            f"The first spark hits {b}: his shadow tears loose and starts running ahead of him.",
            f"Nova tries to put it back, but the core fires a red beam through the market and freezes every clock.",
            f"A delivery cart launches into the sky, while the loose shadow points toward the old power station.",
            f"They chase it through the street, and every lamp they pass changes color from blue to warning red.",
            f"At the station, {b} finds the receipt: one stolen power costs one year of somebody else's life.",
            f"Nova refuses to choose a victim, so the core splits the charge and starts draining the entire block.",
            f"The pavement cracks open; behind it sits a second core, already glowing with Nova's name.",
            f"{b} grabs the first core and throws it into the second, creating a storm above the rooftops.",
            f"For one second the town gets its powers back, but Nova's hands turn old and gray.",
            f"Then the shadow returns, wearing Nova's face, and says the theft was never an accident.",
            f"Nova opens the station door as the second core wakes up. Part two starts when it chooses its owner.",
        ]
    if arc == "powers" and part == 2:
        return [
            f"In this town, the second power core chooses its owner at midnight—and it has chosen Nova.",
            f"{b} cuts the cable, but the core reroutes the charge through every streetlight in town.",
            f"Nova's shadow attacks first, copying every move and making each one twice as dangerous.",
            f"They lure it into the market, where the frozen clocks suddenly begin counting backward.",
            f"The old power station opens like a mouth and reveals a room packed with stolen years.",
            f"{b} finds his missing year inside a glass battery, still screaming when he touches it.",
            f"Nova breaks the battery, and the released year slams into the core like a lightning bolt.",
            f"The storm stops—but the shadow steps out wearing Nova's face and claims the town's last power.",
            f"Nova chooses to lose the power instead of sacrificing anyone, and the core finally cracks.",
            f"Every stolen year rushes home, aging the buildings while the people stay young.",
            f"The shadow vanishes, leaving one glowing fingerprint on the door for the next owner.",
            f"The town survives without powers—until the fingerprint moves by itself and points back to the core.",
        ]
    if part == 1:
        return [
            f"In this town, the rule is simple: {arc} controls every street, and {a} is the only person who notices.",
            f"{a} tests the rule with the town's central object, and {b} sees the first impossible consequence.",
            f"A harmless shortcut becomes the first disaster when the object changes state in front of everyone.",
            f"They try to reverse it, but the consequence jumps from one person to the entire block.",
            f"Then the town landmark reacts, proving the rule has been waiting for {a} to make one mistake.",
            f"{b} finds a hidden instruction that promises safety but demands a terrible price.",
            f"The pair follows it through a second place where every prop confirms the rule is real.",
            f"A stranger arrives and repeats {a}'s private thought before the next object moves by itself.",
            f"{a} chooses the risky solution, and the town physically rearranges around the decision.",
            f"The crowd escapes, but the central object keeps counting down after the street goes quiet.",
            f"{b} admits the first test was deliberate and points toward the place nobody enters.",
            f"{a} opens it, and something wakes up just before the town can answer.",
        ]
    return [
        f"In this town, {arc} controls every street, but {a} and {b} have already triggered its final consequence.",
        f"The danger arrives physically, while the central object starts counting down in plain sight.",
        f"{b} grabs the old evidence, and the town makes the original mistake twice as large.",
        f"{a} sacrifices the obvious escape, but the rule takes something much more personal instead.",
        f"They follow a hidden mark into the landmark and find proof the town planned this years ago.",
        f"A stranger offers help, then repeats the exact sentence {a} said before the disaster began.",
        f"{a} and {b} turn the rule against itself by choosing the one action it cannot predict.",
        f"The first attempt fails, and the central object cracks open to reveal a second countdown.",
        f"They make the impossible choice together while every window in town turns toward them.",
        f"For one breath the rule breaks, then something older steps through the opening.",
        f"{b} pulls {a} away before the new threat can finish the sentence written across the street.",
        f"The town survives, but its final sign names the next victim and points back to the opening rule.",
    ]

def build_plan(slug, arc, part, old_episode):
    meta = ARCS[arc]; A, B = meta["names"]; text = lines(arc, part); script = "\n".join(text) + "\n"
    scenes=[]; cursor=0
    for i, narration in enumerate(text):
        n=len(narration.split()); action_nodes=physical(arc,i,part)
        faces = "shocked" if i in (2,4,7,9,11) else ("angry" if i in (6,8) else "neutral")
        scenes.append(dict(start=round(i*3.2,3),duration=3.2,narration=narration,narration_words=[cursor,cursor+n],shot_intent=f"One physical {arc} action changes the named prop and causes the narrated consequence.",actors=[actor(A,-2.4,faces,["idle","walk","point","panic","run","jump","point","panic","run","point","panic","spin"][i],"#f97316"),actor(B,2.4,"panicked" if i in (4,7,10,11) else "neutral","idle","#2563eb")],camera=CAMERAS[i],environment="story",sunEnergy=2.7,fillEnergy=.9,sfx="boom" if i in (2,4,7,10,11) else "none",props=[dict(type="story_stage",nodes=scene_ground(meta["theme"], i)+action_nodes)],story_evidence=dict(status="authored_not_visually_approved",objects=[n["id"] for n in action_nodes],expected=f"The named {arc} prop visibly changes during this beat.")))
        cursor += n
    plan=dict(title=f"{meta['title']} | Part {part}",duration=38.4,background="#83d9f3",storyboard_version=2,requires_story_review=True,script_sha256=hashlib.sha256(script.encode()).hexdigest(),scenes=scenes)
    return plan, script

def main():
    stamp=datetime.now().strftime("%Y%m%d-%H%M%S"); backup=ROOT/"queue_backups"/f"quality-rebuild-{stamp}"; backup.mkdir(parents=True)
    changed=[]
    for slug,(arc,part) in SLATE.items():
        d=next((ROOT/p/slug for p in ("queue","queue/_done") if (ROOT/p/slug).exists()),None)
        if not d: raise FileNotFoundError(slug)
        shutil.copytree(d,backup/slug)
        old=json.loads((d/"episode.json").read_text()); plan,script=build_plan(slug,arc,part,old)
        (d/"script.txt").write_text(script); (d/"scene_plan.json").write_text(json.dumps(plan,indent=2)+"\n")
        old.update(hook=ARCS[arc]["hook"],arc_id=arc,part=part,total_parts=2,question=("What will they do next? Part 2 at 6 AM." if part==1 else "Which town rule should they face next?"),ending=("cliffhanger" if part==1 else "payoff_loop"))
        old["episode_id"] = slug
        old["previous_episode"] = None if part == 1 else PAIRS[arc][1]
        old["next_episode"] = PAIRS[arc][2] if part == 1 else None
        desc=f"{script.splitlines()[0]} {script.splitlines()[1]}\n\nPart {part} of 2. {old['question']}\n\n#InThisTown #3DAnimation #BlockClip"
        old["platforms"]={"youtube":{"title":plan["title"],"description":desc+"#shorts"},"facebook":{"title":plan["title"],"description":desc+"#Reels"}}
        (d/"episode.json").write_text(json.dumps(old,indent=2)+"\n")
        out=ROOT/"output/batch"/slug
        if (out/"story_review.json").exists(): (out/"story_review.json").unlink()
        state_path = out/"state.json"
        if state_path.exists():
            state = json.loads(state_path.read_text())
            if not state.get("published"):
                state.update(produced=False, review_pending=False, stale_source=True)
                state_path.write_text(json.dumps(state, indent=2)+"\n")
        changed.append(slug)
    holds={"reason":"Quality rebuild: every unpublished episode requires final-video visual review before release.","episodes":changed}
    (ROOT/"output/story_quality_holds.json").write_text(json.dumps(holds,indent=2)+"\n")
    print(json.dumps({"backup":str(backup),"changed":changed,"published_preserved":["002-shadows-have-jobs","003-elevator-debt-p1","004-elevator-debt-p2"]},indent=2))

if __name__ == "__main__": main()
