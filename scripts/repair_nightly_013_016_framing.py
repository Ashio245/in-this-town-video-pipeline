"""Second-pass framing repair after visual review of the first repair."""
import json, shutil
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SLUGS=('013-rain-returns-p1','014-rain-returns-p2','015-robot-rehearsal-p1','016-robot-rehearsal-p2')

def repair(slug, backup):
    src=ROOT/'queue'/'_done'/slug
    p=src/'scene_plan.json'; data=json.loads(p.read_text())
    shutil.copytree(src, backup/slug)
    action={1:[0.7,1.9,0.7],2:[0.5,1.7,-1.2],3:[-1.0,1.5,-1.1],5:[0.7,1.9,0.7],7:[0.5,1.7,-1.2],8:[0.5,1.8,0.7],10:[0.5,1.9,0.7],11:[0.5,1.8,0.7]}
    aid='Tess' if slug.startswith(('015-','016-')) else 'Sable'
    for i,s in enumerate(data['scenes']):
        if i in action:
            # Keep the subject and endpoint within a readable articulated reach.
            t=action[i]
            for a in s.get('actors',[]):
                if a.get('id')==aid:
                    a['position']=[t[0]-0.9,0,t[2]+0.7]
                    a['hand_targets']={'right':{'keys':[[0.12,t],[0.42,t],[0.72,t],[1.0,t]]}}
                    a['gaze_target']=t
                    if i in (8,11): a['hand_targets']['left']=t
            s['cameraPosition']=[0.8,5.8,16.5]
            s['cameraTarget']=[0,2.0,-0.4]
            s['fov']=45
        elif i in (0,4,6,9):
            s['cameraPosition']=[1.0,6.8,18.5]
            s['cameraTarget']=[0,2.2,-0.7]
            s['fov']=45
    p.write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S')
    b=ROOT/'queue_backups'/('nightly-framing-repair-'+stamp); b.mkdir(parents=True)
    for s in SLUGS: repair(s,b)
    print(b)
