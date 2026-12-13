"""Replace the unpublished queue with a mixed-genre, action-backed story slate."""
from __future__ import annotations
import hashlib, json, re, shutil
from datetime import datetime
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent))
from storyboard_objects import box, sign, track

ROOT = Path(__file__).resolve().parents[1]

ARCS = {
  "powers": dict(names=("Nova", "Rook"), hook="YOUR POWER HAS A PRICE", title="The Power That Ages the Town", rule="everyone is born with one power, but every use steals a year from the town", object="POWER CORE", danger="the street forgets its own name", color="#ef4444"),
  "gods": dict(names=("Ivo", "Mara"), hook="THE GODS ANSWER LITERALLY", title="The Gods Heard Everything", rule="the gods answer every prayer literally", object="PRAYER COIN", danger="a forgotten god comes down to collect", color="#8b5cf6"),
  "horror": dict(names=("Vera", "Kian"), hook="DON'T BLINK AT THE DOOR", title="The Monster Behind the Red Door", rule="the monster only moves when nobody is watching", object="RED DOOR", danger="the camera light blinks by itself", color="#991b1b"),
  "curses": dict(names=("Cleo", "Juno"), hook="EVERY LIE BECOMES REAL", title="The Town That Grows Your Lies", rule="every lie becomes a physical scar on the town", object="LIE LEDGER", danger="the town repeats their voices", color="#f59e0b"),
  "monsters": dict(names=("Sable", "Oren"), hook="MONSTERS COLLECT MEMORIES", title="The Monster That Charged Rent", rule="monsters pay rent in memories", object="MEMORY JAR", danger="the town forgets who owns the sunrise", color="#0f766e"),
  "time": dict(names=("Tess", "Bram"), hook="TOMORROW ARRIVED FIRST", title="The Day That Ran Backward", rule="tomorrow arrives before today", object="BROKEN CLOCK", danger="their childhood walks into the street", color="#2563eb"),
  "apocalypse": dict(names=("Zuri", "Nash"), hook="THE SKY SENT THE LAST WARNING", title="The Warning Nobody Believed", rule="the sky sends one warning before every disaster", object="LAST WARNING", danger="the sky writes the final warning", color="#dc2626"),
}

EPISODES = {
 # 004 is already public as the old elevator Part 2.  The replacement is
 # retained as a held artifact, but the new release slate starts at 005.
 "004-elevator-debt-p2": ("powers", 2),
 "005-bread-tomorrow-p1": ("powers", 1), "006-bread-tomorrow-p2": ("powers", 2),
 "007-sleep-loan-p1": ("gods", 1), "008-sleep-loan-p2": ("gods", 2),
 "009-truth-crossing-p1": ("horror", 1), "010-truth-crossing-p2": ("horror", 2),
 "011-door-owner-p1": ("curses", 1), "012-door-owner-p2": ("curses", 2),
 "013-rain-returns-p1": ("monsters", 1), "014-rain-returns-p2": ("monsters", 2),
 "015-robot-rehearsal-p1": ("time", 1), "016-robot-rehearsal-p2": ("time", 2),
}

def locate(slug):
    for p in (ROOT/'queue', ROOT/'queue'/'_done'):
        if (p/slug).exists(): return p/slug
    raise FileNotFoundError(slug)

def sentences(a, part, A, B):
    if part == 1:
        return [
          f"In this town, {a['rule']}, and {A} is the only person who can break it.",
          f"{A} tests the rule with the {a['object'].lower()}, and the whole street reacts at once.",
          f"{B} laughs until the first consequence hits their house and leaves a warning in the wall.",
          f"They try the smallest version, but the effect jumps to every stranger watching them.",
          f"Then {A} pushes harder, and the danger appears behind the town hall: {a['danger']}.",
          f"The crowd runs, but the two of them discover the rule has followed their shadows.",
          f"{B} finds one escape written on the {a['object'].lower()}, in handwriting neither of them recognizes.",
          f"At sunset, the warning changes by itself and names {B} as the next person to pay.",
          f"{A} tries to protect the town, but the power answers by choosing a much larger target.",
          f"The streets split open around the {a['object'].lower()} while everyone watches in silence.",
          f"{B} finally admits the first test was not an accident and points at the darkening sky.",
          f"{A} reaches for it, and the town goes silent before the next impossible thing wakes up."
        ]
    return [
          f"In this town, {a['rule']}, but {A} and {B} have already triggered the final consequence.",
          f"The danger arrives: {a['danger']}. Meanwhile, the {a['object'].lower()} counts down in plain sight.",
          f"{B} tries to undo the first mistake, and the town answers by making it twice as large.",
          f"{A} sacrifices the obvious solution, but the rule takes something far more personal instead.",
          f"They follow the hidden mark beneath the {a['object'].lower()} and find proof the town planned this.",
          f"A stranger offers help, then repeats the exact sentence {A} said before the disaster began.",
          f"{A} and {B} turn the rule against itself by choosing the one action it cannot predict.",
          f"The first attempt fails, and the {a['object'].lower()} cracks open to reveal a second countdown.",
          f"They make the impossible choice together while the town watches from every window.",
          f"For one breath the rule breaks, then something older steps through the opening.",
          f"{B} grabs {A} before the new threat can finish the sentence written in the street.",
          f"The street survives, but the final sign says the next victim has already been chosen."
        ]

def actor(i, name, color, face, anim):
    return dict(id=name, role='citizen', color=color, pants='#1e293b', skin='#f3bd83', hair='#292524', hairStyle='short', face=face, position=[-2.3 if i==0 else 2.3,0,.8], rotation=0, animation=anim)

def plan_for(slug, arc, part, old):
    a=ARCS[arc]; A,B=a['names']; lines=sentences(a,part,A,B)
    cameras=['wide_town','medium_follow','closeup_face','dramatic_zoom','overhead','lowAngle','medium_follow','wide_town','closeup_face','dramatic_zoom','overhead','wide_town','medium_follow']
    scenes=[]
    for i,line in enumerate(lines):
        oid=f'{arc}-action-{i}'
        nodes=[box(f'{arc}-ground-{i}',(0,-.17,0),(36,.3,32),'#b8c7d5'),
               box(f'{arc}-back-{i}',(0,3.5,-6),(15,7,1.2),'#8db5c5'),
               sign(f'{arc}-sign-{i}', a['object'] if i in (0,2,5) else a['title'].upper(), (0,6.7,-3), (7,1.2,.1)),
               box(oid,(0,1.0,-1.5),(2.2,2.0,.7),a['color'])]
        # Give every genre a recognizable physical silhouette instead of one
        # interchangeable cube. These simple stage objects render reliably in
        # EEVEE and make the narrated consequence readable without sound.
        accent = {
          'powers': [box(f'{arc}-spark-a-{i}',(-1.5,2.1,-1.4),(.18,1.4,.18),'#facc15'), box(f'{arc}-spark-b-{i}',(1.5,2.3,-1.4),(.18,1.8,.18),'#fde047')],
          'gods': [box(f'{arc}-altar-{i}',(0,.15,-1.5),(4,.3,2.5),'#6d28d9'), box(f'{arc}-halo-{i}',(0,3.2,-1.5),(3.2,.18,.18),'#f5d0fe')],
          'horror': [box(f'{arc}-doorframe-{i}',(0,3,-1.6),(4,6,.25),'#450a0a'), box(f'{arc}-eye-{i}',(0,2.8,-1.9),(.5,.25,.1),'#ef4444')],
          'curses': [box(f'{arc}-scratch-a-{i}',(-1.2,2.2,-1.4),(.15,2,.12),'#fbbf24'), box(f'{arc}-scratch-b-{i}',(1.2,2.6,-1.4),(.15,2.8,.12),'#f59e0b')],
          'monsters': [box(f'{arc}-claw-a-{i}',(-1.5,1.3,-1.4),(.3,2.4,.2),'#14b8a6'), box(f'{arc}-claw-b-{i}',(1.5,1.3,-1.4),(.3,2.4,.2),'#0d9488')],
          'time': [box(f'{arc}-hand-a-{i}',(0,2.1,-1.9),(.18,2.2,.12),'#dbeafe'), box(f'{arc}-hand-b-{i}',(.8,1.5,-1.9),(1.5,.16,.12),'#bfdbfe')],
          'apocalypse': [box(f'{arc}-beacon-a-{i}',(-1.4,2.5,-1.4),(.3,3.2,.3),'#f87171'), box(f'{arc}-beacon-b-{i}',(1.4,2.5,-1.4),(.3,3.2,.3),'#ef4444')]
        }[arc]
        nodes.extend(accent)
        if i in (2,4,6,9): track(nodes[-1],'position', [0,1,-1.5], [2.5,2,-1.5], .2,.8)
        if i in (3,7,10): track(nodes[-1],'scale',[1,1,1],[2.4,2.4,2.4],.2,.8)
        face='shocked' if i in (2,4,7,10,12) else ('angry' if i in (6,9) else 'neutral')
        anim=['idle','walk','point','panic','run','jump','point','panic','run','point','panic','spin','panic'][i]
        cam_pos=[-5+((i*3)%4)*3, 5.5+(i%3)*1.1, 16+(i%2)*4]
        scenes.append(dict(start=round(i*3.2,3),duration=3.2,narration=line,shot_intent=f'Visible {a["object"].lower()} action causes the narrated consequence in the same frame.',actors=[actor(0,A,'#f97316',face,anim),actor(1,B,'#2563eb','panicked' if i in (4,7,10,12) else 'neutral','idle')],camera=cameras[i],environment='story',cameraPosition=cam_pos,cameraTarget=[0,2+(i%2),-1],fov=44+(i%3)*3,sunEnergy=2.7,fillEnergy=.9,sfx='boom' if i in (2,4,7,10,12) else 'none',props=[dict(type='story_stage',nodes=nodes)],story_evidence=dict(status='authored_not_visually_approved',objects=[oid],expected=f'Visible {a["object"].lower()} action causes the narrated consequence in the same frame.')))
    script='\n'.join(lines)+'\n'; words=script.split(); cursor=0
    for sc in scenes:
        n=len(sc['narration'].split()); sc['narration_words']=[cursor,cursor+n]; cursor+=n
    return dict(title=a['title']+(' | Part 2' if part==2 else ' | Part 1'),duration=38.4,background='#83d9f3',storyboard_version=2,requires_story_review=True,script_sha256=hashlib.sha256(script.encode()).hexdigest(),scenes=scenes),script

def main():
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S'); backup=ROOT/'queue_backups'/f'genre-replacement-{stamp}'; backup.mkdir(parents=True)
    changed=[]
    for slug,(arc,part) in EPISODES.items():
        d=locate(slug); shutil.copytree(d,backup/slug)
        old=json.loads((d/'scene_plan.json').read_text()); plan,script=plan_for(slug,arc,part,old)
        (d/'script.txt').write_text(script); (d/'scene_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        meta=json.loads((d/'episode.json').read_text()); A,B=ARCS[arc]['names']; meta.update(hook=ARCS[arc]['hook'],arc_id=arc)
        plats={}
        for k,v in meta.get('platforms',{}).items():
            tag = 'shorts' if k == 'youtube' else 'Reels'
            plats[k]=dict(v,title=f"{ARCS[arc]['title']} | Part {part}",description=f"{script.splitlines()[0]} {script.splitlines()[1]}\n\nPart {part} of 2. {meta.get('question','')}\n\n#InThisTown #3DAnimation #BlockClip#{tag}")
        meta['platforms']=plats
        (d/'episode.json').write_text(json.dumps(meta,indent=2)+'\n')
        out=ROOT/'output'/'batch'/slug
        if (out/'story_review.json').exists(): (out/'story_review.json').unlink()
        changed.append(slug)
    (ROOT/'output'/'story_quality_holds.json').write_text(json.dumps({'reason':'Genre replacement changed every unpublished script and storyboard; render and visually review before release.','episodes':changed},indent=2)+'\n')
    print(json.dumps({'backup':str(backup),'changed':changed,'published_preserved':'003-elevator-debt-p1'},indent=2))

if __name__=='__main__': main()
