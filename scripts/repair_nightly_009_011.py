"""Repair the first three nightly story-review failures with explicit causal stages."""
from __future__ import annotations
import hashlib, json, shutil
from datetime import datetime
from pathlib import Path
from storyboard_objects import box, sign, group, obj, move, opened, track

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ('009-truth-crossing-p1', '010-truth-crossing-p2', '011-door-owner-p1', '012-door-owner-p2')

def ground(theme):
    colors = {'truth': '#899eae', 'door': '#c9d9b5'}
    return [box('ground',(0,-.17,0),(36,.3,32),colors[theme]),
            box('rear-left',(-7,3.5,-6),(5,7,1.2),'#a7cbd9'),
            box('rear-right',(7,3.5,-6),(5,7,1.2),'#e8ba8c')]

def truth_stage(i, part2=False):
    nodes = ground('truth')
    crossing = obj('gate', 'truth-gate', (0,0,-2))
    crossing['children'][1]['color'] = '#d34f54'
    nodes.append(crossing)
    nodes.append(obj('signal', 'truth-signal', (-3,0,-1), green=False))
    nodes.append(sign('rule-sign', 'CONFESS TO CROSS', (0,6.4,-3), (5.5,1,.1)))
    if i == 0:
        nodes.append(obj('notebook','secret-notebook',(-1.6,0,1), text='PRIVATE SECRET'))
        move(nodes[-1],[-.3,1.2,1],.2,.7)
    elif i == 1:
        nodes.append(obj('microphone','confession-mic',(-1.5,0,1)))
        nodes.append(sign('queued-secret','SECRETS QUEUED',(1.8,4.4,-2.7),(3,.7,.1)))
    elif i == 2:
        nodes.append(obj('ticket','crossing-ticket',(-1.5,0,1),text='SHORTCUT'))
        nodes.append(sign('scar-sign','LIE SCAR',(2.2,3.2,-2.5),(2.5,.7,.1)))
    elif i == 3:
        nodes.append(obj('signal','block-signal',(3,0,-1),green=False))
        nodes.append(sign('block-sign','BLOCK LOCKED',(0,5.2,-3),(3,.7,.1)))
    elif i == 4:
        nodes.append(obj('town','reacting-landmark',(0,0,-6)))
        nodes.append(sign('mistake-sign','ONE MISTAKE',(0,5.6,-3),(3,.7,.1)))
    elif i == 5:
        nodes.append(obj('paper','hidden-instruction',(-1.5,0,1),text='PAY THE PRICE'))
        nodes.append(obj('coin','price-coin',(1.3,0,1)))
    elif i == 6:
        nodes.append(obj('room','proof-room',(0,0,-5)))
        nodes.append(sign('proof-sign','EVERY PROP AGREES',(0,5.5,-3),(4,.7,.1)))
    elif i == 7:
        nodes.append(obj('microphone','stranger-mic',(1.8,0,1)))
        nodes.append(sign('thought-sign','I KNOW YOUR THOUGHT',(0,5.4,-3),(4,.7,.1)))
    elif i == 8:
        nodes.append(obj('gate','risky-gate',(0,0,-2)))
        track(nodes[-1]['children'][1],'rotation',[0,0,0],[0,0,-1.4],.25,.75)
        nodes.append(obj('town','rearranging-town',(0,0,-6)))
    elif i == 9:
        nodes.append(obj('paper','countdown',(-1.6,0,1),text='00:10'))
        nodes.append(sign('count-sign','COUNTDOWN',(1.5,4.8,-3),(2.8,.7,.1)))
    elif i == 10:
        nodes.append(obj('ticket','deliberate-test',(-1.5,0,1),text='FIRST TEST'))
        nodes.append(obj('door','forbidden-place',(2.3,0,-3)))
    else:
        door = obj('door','awakening-door',(0,0,-2))
        opened(door,.9,.35,.85)
        nodes.append(door)
        nodes.append(sign('wake-sign','DO NOT ENTER',(0,6.2,-3),(3.5,.8,.1)))
    return nodes

def door_stage(i):
    nodes = ground('door')
    d = obj('door','interview-door',(0,0,-2))
    nodes.append(d)
    nodes.append(sign('rule-sign','EVERY LIE LEAVES A SCAR',(0,6.4,-3),(6,.9,.1)))
    if i == 0:
        nodes.append(obj('notebook','lie-notebook',(-1.6,0,1),text='LIE LEDGER'))
    elif i == 1:
        nodes.append(obj('ticket','test-ticket',(-1.5,0,1),text='HARMLESS SHORTCUT'))
        track(nodes[-1],'position',[-1.5,0,1],[0,1.2,-1.2],.2,.7)
    elif i == 2:
        nodes.append(sign('scar','NEW SCAR',(2.2,3.2,-2.5),(2.2,.7,.1)))
        track(d['children'][1],'rotation',[0,0,0],[0,-1.2,0],.3,.8)
    elif i == 3:
        nodes.append(obj('signal','block-signal',(3,0,-1)))
        nodes.append(sign('block','WHOLE BLOCK',(0,5.3,-3),(3,.7,.1)))
    elif i == 4:
        nodes.append(obj('town','reacting-town',(0,0,-6)))
        nodes.append(sign('mistake','WAITING FOR YOU',(0,5.4,-3),(3,.7,.1)))
    elif i == 5:
        nodes.append(obj('paper','safety-instruction',(-1.5,0,1),text='SAFETY: PAY'))
        nodes.append(obj('coin','terrible-price',(1.4,0,1)))
    elif i == 6:
        nodes.append(obj('room','second-place',(0,0,-5)))
        nodes.append(sign('proof','ALL PROPS CONFIRM',(0,5.4,-3),(4,.7,.1)))
    elif i == 7:
        nodes.append(obj('microphone','stranger-voice',(1.8,0,1)))
        nodes.append(sign('thought','I HEARD THAT',(0,5.4,-3),(3,.7,.1)))
    elif i == 8:
        nodes.append(obj('door','rearranged-door',(3,0,-2)))
        track(nodes[-1],'position',[3,0,-2],[-2,0,-2],.25,.8)
    elif i == 9:
        nodes.append(obj('paper','countdown',(-1.6,0,1),text='COUNTING DOWN'))
        nodes.append(sign('count','NEXT QUESTION',(1.6,4.8,-3),(3,.7,.1)))
    elif i == 10:
        nodes.append(obj('ticket','deliberate-test',(-1.5,0,1),text='I TESTED IT'))
        nodes.append(obj('door','forbidden-door',(2.3,0,-3)))
    else:
        opened(d,.9,.35,.85)
        nodes.append(sign('wake','SOMETHING WAKES',(0,5.5,-3),(3.5,.8,.1)))
    return nodes

def add_contact_targets(scene, slug, index):
    """Make narrated grabs/opens/reversals visibly contact the staged prop."""
    is_truth = slug.startswith(('009-', '010-'))
    actor_id = 'Vera' if is_truth else 'Cleo'
    # Keep the hand endpoint near the actor's shoulder-to-prop reach; distant
    # endpoints create stretched limbs instead of readable contact.
    target = [-0.65, 1.65, -1.35] if is_truth else [-0.65, 1.65, -1.55]
    if index in (2, 3, 8, 11):
        target = [0.65, 1.65, -1.55] if not is_truth else [0.65, 1.65, -1.35]
    if index in (5, 10):
        target = [-1.15, 1.55, 0.65]
    for actor in scene.get('actors', []):
        if actor.get('id') == actor_id and index not in (0, 4, 6, 7, 9):
            actor['hand_targets'] = {'right': {'keys': [[0.18, target], [0.72, target]]}}
            actor['gaze_target'] = target

def main():
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = ROOT/'queue_backups'/('nightly-repair-'+stamp)
    for slug in SLUGS:
        src = ROOT/'queue'/'_done'/slug
        shutil.copytree(src, backup/slug)
        plan_path = src/'scene_plan.json'
        plan = json.loads(plan_path.read_text())
        for i, sc in enumerate(plan['scenes']):
            # The original preset sequence cropped the very objects whose
            # state changes are narrated. Keep the establishing/overhead
            # variety, but use a readable wide shot for every contact beat.
            if i in (1, 2, 3, 5, 8, 9, 10, 11):
                sc['camera'] = 'wide_town'
                sc.pop('cameraPosition', None)
                sc.pop('cameraTarget', None)
            sc['environment'] = 'story'
            sc['props'] = [{'type':'story_stage','nodes': truth_stage(i, slug.startswith('010')) if slug.startswith(('009','010')) else door_stage(i)}]
            add_contact_targets(sc, slug, i)
            names = ['truth-gate','truth-signal','secret-notebook','confession-mic','interview-door','lie-notebook']
            objects = []
            def collect(ns):
                for n in ns:
                    objects.append(n['id'])
                    collect(n.get('children',[]))
            collect(sc['props'][0]['nodes'])
            if slug.startswith(('009','010')):
                expected = next(x for x in ('truth-gate','truth-signal','secret-notebook','confession-mic','countdown','awakening-door') if x in objects)
            else:
                expected = next(x for x in ('interview-door','lie-notebook','safety-instruction','countdown') if x in objects)
            sc['story_evidence'] = {'status':'repaired_pending_render_review','objects':[expected], 'expected': sc.get('shot_intent','')+' Visible object '+expected+' changes state or causes the consequence.'}
            sc['shot_intent'] = sc['narration'].strip() + ' Physical action and consequence are staged by '+expected+'.'
        script = (src/'script.txt').read_text()
        plan['script_sha256'] = hashlib.sha256(script.encode()).hexdigest()
        plan['storyboard_version'] = 2
        plan['requires_story_review'] = True
        plan['lazyScenes'] = True
        plan_path.write_text(json.dumps(plan,indent=2)+'\n')
        print(slug, plan_path)

if __name__ == '__main__': main()
