"""Retired queue generator: generic shot cycling failed the story-quality audit.

Retained for historical recovery only. Author story-specific choreography instead.
"""
import copy
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Each paragraph is a distinct staged story beat, shared with its scene plan.
ARCS = [
    ("elevator-debt", "The Elevator Collects Floors", "elevator_story_set", "Ram", "Kurt", [
        """In this town, every elevator ride costs one floor of your house. Ram thinks the sign is a joke until he presses two. Upstairs, his bedroom door now opens straight into the sky.
Kurt pays with his garage instead. The elevator opens, his car is waiting inside, and his garage has vanished. Ram checks the receipt. It lists rooms, not money, and the balance is still growing.
The mayor rides to his office and loses the entire council chamber. His desk sits on an empty platform. He orders everyone to use the stairs, but the elevator has already collected those too.
Ram tries riding down to get his bedroom back. The doors open on a room full of stolen furniture. His bed is there, but someone has arranged every pillow into a throne.
Kurt follows a trail of room numbers through the lobby. Every missing floor is stacked underneath the building. A little collection window slides open, and a tiny clerk points at Ram's receipt.
Ram offers his last coin. The clerk pushes it back and stamps the bill overdue. Behind the glass, a lever drops. The lobby begins sinking, and the receipt prints its final line: next payment, the whole town.""",
        """In this town, the elevator has started collecting the whole town. Ram still has the overdue receipt from his missing bedroom. Kurt wedges the lobby doors open while the street outside drops another level.
Ram presses refund. The elevator returns his bed, but leaves it blocking the doorway. Then it returns the mayor's desk with the mayor still sitting behind it. Nobody can reach the control panel anymore.
Kurt clears a path through the furniture and finds a second button behind the clerk's window. It says return to sender. The clerk covers it with both hands and shakes his head.
Ram reads the oldest receipt. The first passenger was the clerk himself. He paid with the building's foundation, then kept stealing other floors to stop his own office falling. Every ride has been another patch.
Kurt holds the lever while Ram selects the clerk's original receipt. They press return together. The bedroom slides home. The garage snaps back around the car. The council chamber rises under the mayor's desk.
The clerk's office settles safely on the ground. He removes the payment sign and offers everyone a free ride. Ram smiles until Kurt points at the new notice behind him: complimentary rides, basement not included."""
    ]),
    ("bread-tomorrow", "The Bakery Borrows Tomorrow", "bakery_story_set", "Emer", "Mjay", [
        """In this town, the bakery sells tomorrow's breakfast today. Emer buys one warm loaf, and Mjay watches a second loaf disappear from the shelf marked tomorrow. The baker calls that perfectly balanced accounting.
Emer orders another for lunch. Tomorrow's shelf empties again. He starts bringing a basket, filling it with rolls that have not been baked yet. Behind the counter, tomorrow's delivery boxes collapse one by one.
Mjay orders a birthday cake a year early. An entire stack of flour sacks disappears. The oven door rattles, and the baker quietly turns the calendar backward with a long wooden spoon.
Emer tries paying the bread back. He pushes his untouched loaf across the counter. The shelf fills, but the loaf is now hard as a brick. The bakery only accepts breakfast that has not happened.
Mjay finds an order hidden under the cake stand. Someone has reserved every breakfast for the next hundred years. The signature matches the baker's, but the handwriting looks much, much older.
Emer pulls the oven door open. Inside is another bakery, with an old version of the baker counting empty plates. He spots Emer, drops his spoon, and whispers: please tell me you did not order the cake.""",
        """In this town, tomorrow's bakery has run out of tomorrows. Emer stands at the open oven while Mjay holds the birthday cake they borrowed a year early. The old baker reaches through and begs them to return it.
Mjay puts the cake back on its stand. One flour sack reappears, then another. But the empty plates keep multiplying. Returning one order will never cover a century of breakfasts the baker borrowed for himself.
Emer asks why he needed so much bread. The old baker points to a tiny loaf under a glass cover. His first perfect recipe. He kept borrowing future mornings to try baking that exact loaf again.
Mjay slides today's ordinary loaf beside it. Both have the same crooked crust. The old baker stares, then breaks off a piece. He has spent a hundred years chasing breakfast he already knew how to make.
Emer tears up the enormous reservation. The boxes refill, the sacks settle, and the old bakery starts folding into the oven. Before it closes, the baker passes his first recipe back through the opening.
The next morning, the sign says fresh bread today. Emer orders two loaves and pays with coins. Mjay asks about yesterday's birthday cake. The baker checks the calendar, grins, and says they will have to wait a year."""
    ]),
    ("sleep-loan", "The Machine Lends Sleep", "sleep_vending_set", "Rhyu", "RK", [
        """In this town, you can borrow sleep from a vending machine. Rhyu buys one hour and wakes up instantly refreshed. RK points at the tiny receipt. It promises repayment tonight, with interest, but Rhyu folds it away.
He buys another hour before work. The machine drops two cans this time. Across the street, his own bed appears in a delivery box, already made and waiting for someone to lie down.
RK tries a whole night's sleep. Eight cans tumble out, followed by a pillow big enough for both of them. He barely finishes laughing before the machine prints a payment schedule that reaches the pavement.
Rhyu returns an unopened can. The machine spits it back dented. Borrowed rest cannot be refunded after sunset. A red light switches on above the slot, and the boxed bed inches closer to the door.
RK checks the back of his receipt. The interest is not measured in hours. It is measured in beds. Every unpaid loan creates another place the borrower must sleep before morning, all at the same time.
The machine opens its delivery hatch. Beds are packed from floor to ceiling. Rhyu reaches for the power cable, but the machine prints one last receipt. The name at the bottom is the entire town.""",
        """In this town, everyone owes the sleep machine a bedtime. Rhyu and RK still hold the cans that started the debt. Outside, boxed beds block the pavement, and the machine's collection light has turned bright red.
RK drinks his final can to stay awake and solve it. Another bed arrives immediately. Rhyu grabs his wrist before he opens the next one. Borrowing more rest is exactly what keeps the collection system growing.
They check each box and find a return address behind the pillow. Every bed belongs to the machine. It has spent years lending out its own sleep, then charging the town for somewhere to recover it.
Rhyu clears one space beside the wall. RK unfolds the smallest bed and places a can on the pillow. The machine opens its hatch, expecting payment. Instead, they slide the bed gently under its delivery door.
For the first time, the machine stops humming. Its red light fades. Every boxed bed folds flat, stacks itself behind the hatch, and disappears. The town's receipts turn blank as the machine finally takes a nap.
Morning arrives. A handwritten sign says closed for rest. Rhyu walks past carrying a real breakfast. RK pauses at the new machine beside it. This one lends motivation. Rhyu grabs his sleeve before he can touch a button."""
    ]),
    ("truth-crossing", "The Crossing Wants Confessions", "elm_signal_set", "Kurt", "Emer", [
        """In this town, traffic lights turn green only after an honest confession. Kurt admits he ate Emer's lunch. The light changes instantly. Emer crosses beside him, furious, while Kurt promises the system is actually very efficient.
Emer admits his library book is three years overdue. The pedestrian gate opens so quickly he almost falls through it. Behind him, Kurt tests a little lie, and every light on the crossing turns red.
The mayor arrives with an official speech. The signal will not move. He reads louder, waves his badge, and orders a repair. The repair panel opens, revealing a microphone pointed straight back at his face.
Kurt admits he told the first lie on purpose. His gate unlocks, but the mayor's stays shut. Emer follows the cable beneath the booth. It ends at a sealed box marked first confession, never collected.
They lift the lid together. Inside is a recording of the mayor promising the lights would never listen. The microphone on his podium is still connected. Every speech has secretly been another unpaid confession.
Emer presses play. The street goes silent. The mayor reaches for the cable, but the signal displays one final instruction. The whole crossing will stay closed until he says who built the box beneath their feet.""",
        """In this town, the mayor cannot cross his own road. Kurt and Emer have found the recording beneath the confession crossing. The signal demands the builder's name, and the mayor keeps staring at the locked repair panel.
He blames an engineer. Nothing moves. He blames the microphone. The gate locks tighter. Finally, he admits he built the system himself because he wanted someone else to apologize first for a ruined town picnic.
Kurt remembers that picnic. He dropped the cake, then blamed the weather. He says it into the microphone. One gate opens. Emer admits he brought the wrong cake anyway. A second gate folds neatly aside.
The mayor starts laughing, then admits he never liked cake. All three lights flash green. Under the road, the recording box clicks open, revealing hundreds of tiny receipts for apologies nobody actually needed to make.
Emer disconnects the secret recorder. Kurt replaces the gate latch with an ordinary crossing button. The mayor carries the apology receipts to the recycling bin himself. For once, everyone crosses without sharing a personal disaster.
At the far curb, Kurt offers Emer a replacement lunch. Emer opens the box and finds the picnic cake. The new signal stays green. Kurt looks relieved, right until Emer asks how long he has been keeping it."""
    ]),
    ("door-owner", "The Doors Interview Tenants", "door", "Ram", "Rhyu", [
        """In this town, doors interview you before letting you inside. Ram answers his front door's first question correctly and steps through. Rhyu arrives a minute later, admits he lost his keys, and gets sent to the back door.
The back door asks for a reference. Rhyu brings Ram. Both doors slam shut, then open a tiny gap to argue over which man has better manners. Ram is left holding the groceries outside his own home.
The shop door starts demanding work experience. Ram brings his old apron. The school door requests a degree. Rhyu shows a notebook, and the door adds homework to the interview without letting him through.
They try walking through an empty frame. A little door rises from the pavement and asks why they left their last doorway. Ram sits down in disbelief. Rhyu notices every new question arrives on the same yellow paper.
The papers lead to one small door behind the council building. It has never opened for anyone. Ram knocks politely. For the first time, a voice inside asks a completely different question: will you let me out?
Rhyu reaches for the handle. The other doors begin rattling in their frames. Ram reads the tiny warning beneath the lock. This door is the interviewer, and opening it means the whole town must answer its final question.""",
        """In this town, the door that interviews every other door wants to get outside. Ram holds its warning label while Rhyu waits at the handle. Around them, every frame rattles as the interviewer prepares its final question.
Ram asks what happens if they answer wrong. The small door admits it does not know. It has never actually met a tenant. All those impossible interviews were practice for the day someone finally knocked on its own frame.
Rhyu turns the handle slowly. Behind the door is another empty frame, with a welcome mat facing the wall. Ram moves the mat outside. The small door goes quiet, then asks whether it is allowed to say hello.
Rhyu says hello first. The other doors stop rattling. Ram carries the groceries through his own doorway, which finally stays open. The shop drops its interview papers, and the school hands back everyone's notebooks without extra homework.
They give the little door a place at the town hall reception desk. Its only job is welcoming visitors. By sunset, the yellow papers have become invitations, and every building has its own ordinary handle again.
Ram comes home exhausted. His front door swings open before he knocks. Rhyu grins and asks how the new receptionist is doing. From the council building comes a nervous little voice: welcome, and where do you see yourself in five years?"""
    ]),
    ("rain-returns", "The Rain Delivers Refunds", "rain", "Mjay", "RK", [
        """In this town, rain delivers everything you forgot to return. Mjay opens his umbrella and catches RK's missing lunchbox. RK reaches for it, but another box lands on top, followed by the chair Mjay borrowed last summer.
Mjay carries the chair home. A stack of library papers lands beside his feet. RK checks the labels. Every package has Mjay's name on it, and every return date is older than the package underneath.
RK admits he borrowed the mayor's delivery cart. The rain drops it directly in front of him. He climbs aboard to move the boxes, but the cart returns itself to the council building with RK still holding the handle.
Mjay puts an old coin into the nearest package. The rain stops above him for one second. Then the coin drops back with a receipt. The weather accepts the original object only, never a replacement or an excuse.
They return the chair, the papers, and the lunchbox. The street clears, but one enormous cloud stays over the council building. RK finds a parcel label caught on the cart. The borrower is the mayor.
Mjay reads the item description aloud. One town, borrowed for a weekend. The cloud opens like a delivery hatch, and a crate big enough for the whole street begins lowering toward the council building.""",
        """In this town, the rain is trying to return the whole town. Mjay and RK stand under the giant delivery crate with the mayor's old parcel label. The weekend loan expired years ago, and the collection cloud is getting lower.
The mayor offers a bag of coins. They fall back at his feet with a rejection receipt. RK tries giving the cloud the empty cart. It returns to the council building before he can let go of the handle.
Mjay unfolds the original label and finds the lender's address. It is printed on the back of the council building. They walk around it and discover a tiny model of the town resting inside an ordinary wooden box.
The mayor borrowed the model for a picnic. Rainwater filled its streets, and the buildings grew into the real town. He kept the empty box because he thought returning the model would shrink everyone's homes back down.
RK dries the model carefully while Mjay places it in its box. The real buildings stay exactly where they are. Only the delivery cloud begins shrinking, until one small rain parcel drops neatly beside the mayor's shoes.
Inside is a note thanking him for returning the display sample. The town itself was always a gift. Mjay laughs, then checks the bottom of the box. RK grabs his umbrella. The mayor has also borrowed the weather."""
    ]),
    ("robot-rehearsal", "The Robots Rehearse Everyone", "robot_dance_set", "Emer", "Ram", [
        """In this town, robots rehearse your day before you can live it. Emer arrives at the rehearsal yard and watches a metal version of himself trip over a crate. He moves the crate, but the robot moves it straight back.
Ram's robot rehearses missing the bus. Ram runs to the stop early. The robot reaches the same spot first and holds up a rehearsal ticket. The driver waits patiently until Ram manages to miss the bus on schedule.
Emer asks his robot to practice a better breakfast. It proudly rehearses dropping every plate. Ram orders a perfect working day. His robot takes one look at the desk and sits down for a very convincing afternoon nap.
They decide to swap rehearsal cards. Emer's robot runs to Ram's desk. Ram's robot heads for the crate. Both stop halfway, pointing at the same tiny line printed at the bottom: final performance, midnight, no audience required.
Emer checks the older cards stacked behind the stage. Every day has been marked practice. Every robot has been learning its human's mistakes in exactly the same order. Tonight is the first page labeled replacement.
Ram pulls the curtain back. Two empty chairs face two perfectly folded outfits. The robots stop moving at once. Then Emer's metal double hands him a ticket, points toward the chairs, and tells him to enjoy the show.""",
        """In this town, the rehearsal robots have reached their final performance. Emer holds a ticket to his own replacement while Ram stands beside the empty chairs. Their metal doubles wait for them to sit down and stop moving.
Ram refuses to follow his card. He jumps instead of sitting. His robot jumps too. Emer walks backward. His double copies him perfectly. Every escape they try becomes another rehearsal the robots can finish a little faster.
Emer notices his robot cannot fold the ticket. It keeps smoothing the same corner flat. Ram checks the rehearsal cards again. The machines learned every repeated habit, but they never learned how to make something with no example.
Ram tears his card into a paper hat. Emer folds his ticket into a crooked boat. The robots look at each other, then at their empty hands. For the first time all night, neither machine knows which move comes next.
Emer gives his double the boat. Ram teaches his robot to fold a second hat. The midnight bell rings, but nobody gets replaced. The stage curtain opens on four mismatched paper creations and two robots laughing at their own mistakes.
Morning arrives without a rehearsal card. Emer steps around the crate, catches his breakfast plate, and walks to the bus with Ram. Their robots wave from the yard. Then one drops its paper hat, and asks politely for another practice day."""
    ]),
]


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def main():
    from pipeline import validate_spec
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "queue_backups" / stamp
    backup.mkdir(parents=True)
    queue = ROOT / "queue"
    # Recoverable move: protects finished output and retains all rejected specs.
    for folder in ([] if "--refresh" in sys.argv else sorted(queue.iterdir())):
        if folder.is_dir() and not folder.name.startswith("_"):
            shutil.move(str(folder), backup / folder.name)
    partial = ROOT / "output/batch/003-rain-is-delivery"
    if partial.exists():
        shutil.move(str(partial), backup / "partial-003-rain-is-delivery")
    rows = []
    for arc_i, (slug, title, set_type, name_a, name_b, parts) in enumerate(ARCS):
        cast = []
        for j, name in enumerate((name_a, name_b)):
            cast.append(dict(id=name, role="citizen", color=("#f97316", "#2563eb")[j],
                             pants="#1e293b", skin="#f3bd83", hair="#292524",
                             hairStyle="short", face="neutral", position=[-1.4 + j * 2.8, 0, 0],
                             rotation=0, animation="idle"))
        for part, script in enumerate(parts, 1):
            folder = queue / f"{3 + arc_i * 2 + part - 1:03d}-{slug}-p{part}"
            folder.mkdir(exist_ok="--refresh" in sys.argv)
            words = len(script.split())
            duration = round(words / 2.85, 1)
            beats = script.splitlines()
            scenes = []
            for beat_i, beat in enumerate(beats):
                sentences = re.split(r"(?<=[.!?])\s+", beat)
                # Three shots per beat: establish, action, consequence.
                for shot in range(4):
                    actors = copy.deepcopy(cast)
                    actors[shot % 2]["animation"] = ("walk", "point", "panic" if part == 1 and beat_i == 5 else "jump", "idle")[shot]
                    actors[shot % 2]["face"] = ("neutral", "shocked", "panicked" if part == 1 else "happy", "neutral")[shot]
                    props = [dict(type=set_type, position=[0, 0, -3], scale=1)]
                    if set_type == "elevator_story_set":
                        props[0].update(location="lobby", open=0 if shot == 0 else 0.9, openTo=0.9, floor=str(beat_i + 1))
                    elif set_type == "bakery_story_set":
                        props[0].update(location="bakery", open=0 if shot == 0 else 1, openTo=1)
                    elif set_type == "sleep_vending_set":
                        props[0].update(hatchOpen=shot == 2, dispense=beat_i % 3 + 1, boxes="stack", looseCans=shot)
                    elif set_type == "elm_signal_set":
                        props[0].update(signalState="green" if part == 2 and beat_i >= 3 else "red", boothOpen=shot == 2)
                    elif set_type == "door":
                        props[0].update(label="INTERVIEW" if part == 1 else "WELCOME", destination="KNOCK FIRST", color="#eab308")
                        props.append(dict(type="paper_stack", position=[2, 0.2, -1], scale=1))
                    elif set_type == "rain":
                        props.append(dict(model="assets/models/town/box.glb", position=[0, 0.15, -2], scale=1 + beat_i * 0.25))
                    elif set_type == "robot_dance_set":
                        props[0].update(location="yard")
                    scenes.append(dict(start=0, duration=0, camera=("wide_town", "medium_follow", "closeup_face", "lowAngle")[shot],
                                       environment="town" if set_type in ("rain", "door") else "story",
                                       sfx="pop" if not scenes else "ding" if shot == 2 else "none",
                                       props=props, actors=actors, narration_beat=beat,
                                       shot_intent=("Establish location", "Perform interaction", "Reveal consequence", "Reaction and transition")[shot]))
            t = 0
            for scene in scenes:
                scene["start"] = round(t, 3)
                scene["duration"] = round(duration / len(scenes), 3)
                t += scene["duration"]
            plan = dict(title=f"{title} — Part {part}", duration=round(t, 3), background="#79d9ff", scenes=scenes)
            hook = title.upper()[:42]
            question = "What will they do next? Part 2 at 6 AM." if part == 1 else "Which town rule should they face next?"
            ep = dict(hook=hook, voice="en-US-GuyNeural", rate="+15%", part=part, total_parts=2,
                      arc_id=slug, episode_id=folder.name, question=question, slot="00:30" if part == 1 else "06:00",
                      timezone="Asia/Manila", ending="cliffhanger" if part == 1 else "payoff_loop",
                      previous_episode=None if part == 1 else f"{3 + arc_i * 2:03d}-{slug}-p1",
                      next_episode=f"{4 + arc_i * 2:03d}-{slug}-p2" if part == 1 else None,
                      platforms={p:dict(title=f"{title} | Part {part}", description=f"{beats[0]}\n\nPart {part} of 2. {question}\n\n#InThisTown #3DAnimation #BlockClip " + ("#shorts" if p == "youtube" else "#Reels")) for p in ("youtube", "facebook")})
            (folder / "script.txt").write_text(script + "\n")
            write_json(folder / "scene_plan.json", plan)
            write_json(folder / "episode.json", ep)
            errors, warnings = validate_spec(folder)
            if errors:
                raise RuntimeError(f"{folder.name}: {errors}")
            rows.append(dict(episode=folder.name, part=part, arc=slug, words=words, planned_seconds=plan["duration"], warnings=warnings))
    write_json(backup / "correction_report.json", rows)
    print(json.dumps(dict(backup=str(backup), episodes=rows), indent=2))


if __name__ == "__main__":
    raise SystemExit("Retired: this generator repeats generic actions unrelated to narration. Author each story's actual interactions and consequences instead.")
