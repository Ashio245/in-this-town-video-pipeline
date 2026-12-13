"""Build narration-timed, shot-specific replacement; preserve the original published artifacts."""
import copy
import json
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'output/batch/002-shadows-have-jobs'
OUT=ROOT/'output/replacements/002-shadows-story-fix'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    spec=OUT/'spec'; spec.mkdir(exist_ok=True)
    for name in ('voiceover.mp3','captions.ass'):
        shutil.copy2(OLD/name,OUT/name)
    shutil.copy2(OLD/'spec/script.txt',spec/'script.txt')
    events=[l.split(',',9) for l in (OUT/'captions.ass').read_text().splitlines() if l.startswith('Dialogue: 0,')]
    words=(spec/'script.txt').read_text().split()
    assert len(events)==len(words)
    def sec(v):
        h,m,s=map(float,v.split(':')); return h*3600+m*60+s
    def human(name='Milo',**kw):
        d=dict(id=name,role='citizen',color='#ef6548',pants='#27374d',skin='#efbc86',hair='#292524',hairStyle='short',
               position=[-2,0,0],rotation=0,animation='idle',face='shocked')
        if name=='Baker': d.update(role='chef',color='#fff4e0',pants='#64748b')
        if name=='Mayor': d.update(role='mayor',color='#7c3aed',pants='#27374d')
        d.update(kw);return d
    def shadow(job='idle',**kw):
        d=dict(type='shadow_worker',job=job,position=[1,0,0]);d.update(kw);return d
    def sign(text,sub='',pos=(0,6,-3),**kw):
        d=dict(type='banner',text=text,subtext=sub,position=list(pos),scale=.85,bg='#234766',border='#ffe29b');d.update(kw);return d
    def site(job,**kw):
        d=dict(type='shadow_worksite',job=job,position=[0,0,0]);d.update(kw);return d
    def floor(**kw):
        d=dict(type='shadow_floor',position=[0,0,0],width=3,length=3);d.update(kw);return d
    scenes=[]
    def shot(start,end,intent,actors,props,camera=None,target=None,sfx='none'):
        a=0 if start==0 else sec(events[start][1]);z=41.54 if end is None else sec(events[end][1])
        camera=list(camera or [0,5.7,18]); camera[2]=max(18,camera[2])
        scenes.append(dict(start=round(a,3),duration=round(z-a,3),camera='wide_town',environment='story',
                           cameraPosition=camera,cameraTarget=target or [0,3,-.3],fov=43,
                           background='#83d9f3',sunEnergy=2.7,fillEnergy=.9,
                           actors=actors,props=[site('plaza')]+props,sfx=sfx,narration=' '.join(words[start:end]),
                           shot_intent=intent,story_action_verified=True))
    shot(0,8,'A detached living shadow clocks in while Milo watches, establishing the rule.',
         [human()], [shadow('walk',motion=dict(**{'from':[1,0,-.8],'to':[1,0,.1],'seconds':2})),floor(position=[-.5,0,0],width=3.5),sign('SHADOW SHIFT','OWNERS MAY WATCH')],sfx='pop')
    shot(8,13,'Attendance card visibly stamped by shadow; owner has no job.',[human(position=[-2.1,0,0])],
         [shadow('sign'),site('tickets',position=[1,0,0]),sign('PRESENT','SHADOW ATTENDANCE')],camera=[1,5.4,14],target=[.5,3,0],sfx='ding')
    shot(13,23,'Yellow hardhat on black shadow; Milo walks ahead leaving worker behind.',
         [human(animation='walk',speed=.5,motion={'from':[-2,0,0],'to':[-2,0,1.8],'seconds':2.5})],
         [shadow('repair',hat='hardhat',position=[1,0,0]),site('repair',waiting=True),sign('ROAD CREW','MILO\'S SHADOW')])
    shot(23,28,'Hammer strikes next to pothole; asphalt patch expands to fill the hole.',
         [human(position=[-2.4,0,-.8],face='happy')],
         [shadow('repair',hat='hardhat',position=[1,0,0]),site('repair'),sign('POTHOLE REPAIRED')],camera=[.5,6.5,13],target=[.4,2,1],sfx='ding')
    shot(28,34,'Shadow presses dough with both hands on a real kneading table.',
         [human('Baker',position=[-2.6,0,0])],
         [shadow('knead',position=[.8,0,0]),site('bakery',position=[.8,0,0]),sign('BAKERY','SHADOW DOES THE WORK')])
    shot(34,39,'Baker stands still watching shadow knead; dough visibly squashes.',
         [human('Baker',position=[-2.3,0,0],animation='inspect')],
         [shadow('knead',position=[.7,0,0]),site('bakery',position=[.7,0,0]),sign('STILL WORKING')],camera=[-.6,5.2,14],target=[0,3,0])
    shot(39,45,'Cyclist owner turns left while a separate black bicycle shadow continues right.',
         [human('Cyclist',color='#16a085',position=[-1.8,0,-.7],animation='pedal',rotation=0,
                motion={'from':[-1.8,0,-.7],'to':[-3.5,0,.8],'seconds':1.5})],
         [shadow('cycle',bikeOnly=True,position=[-1.8,0,-.7],motion={'from':[-1.8,0,-.7],'to':[-3.5,0,.8],'seconds':1.5}),shadow('cycle',position=[1,0,0]),site('library',position=[2,0,-2]),sign('LIBRARY','QUIET PLEASE',pos=(2,6,-4))],camera=[0,6.2,24],target=[0,3,-.4])
    shot(45,54,'Pedaling shadow travels through the open library doorway while owner exits left.',[],
         [shadow('cycle',position=[1,0,0],motion={'from':[1,0,0],'to':[2,0,-3.8],'seconds':2}),
          site('library',position=[2,0,-2]),sign('LIBRARY','NO BICYCLES',pos=(2,6,-4))],camera=[1,5.5,18],target=[1,3,-2],sfx='whoosh')
    shot(54,62,'Mayor stands offstage; his hat-wearing black shadow speaks into podium microphone.',
         [human('Mayor',position=[-2.7,0,0])],
         [shadow('speech',hat='mayor',position=[.8,0,-.4]),site('speech',position=[.8,0,-.4]),sign('TOWN HALL','THE SHADOW HAS THE FLOOR')])
    shot(62,64,'Citizens cheer the shadow at the podium.',
         [human(position=[-2.8,0,1],animation='cheer',face='happy'),human('Baker',position=[2.8,0,1],animation='cheer',face='happy')],
         [shadow('speech',hat='mayor',position=[0,0,-1.2]),site('speech',position=[0,0,-1.2]),sign('APPLAUSE')],camera=[0,6.5,23],target=[0,3,0],sfx='ding')
    shot(64,69,'Close shot of shadow arm signing tickets on desk; red stamp bounces on paper.',[],
         [shadow('sign',hat='mayor'),site('tickets',position=[1,0,0]),sign('PARKING TICKETS','SIGNED BY YOUR SHADOW')],camera=[1,5,12],target=[1,2.8,.5])
    shot(69,77,'One huge silhouette spreads across the square and dwarfs the human mayor.',
         [human('Mayor',position=[-2.3,0,1])],
         [shadow('point',hat='mayor',position=[1,0,-2.3],scale=1.6),floor(width=15,length=12,grow=True),sign('SHIFT OVER',pos=(0,9,-4))],camera=[0,8,27],target=[0,4.5,-1],sfx='boom')
    shot(77,82,'Shadow points citizens toward HOME exit; citizens visibly walk away.',
         [human(animation='walk',motion={'from':[-1.5,0,1],'to':[-4,0,3],'seconds':2}),human('Baker',position=[2,0,1],animation='walk',motion={'from':[2,0,1],'to':[4,0,3],'seconds':2})],
         [shadow('point',hat='mayor',position=[0,0,-2],scale=1.5),floor(width=12,length=9),sign('HOME EARLY','BY ORDER OF THE SHADOW',pos=(0,8.4,-3))],camera=[0,8,26],target=[0,4,-.4])
    shot(82,91,'Human mayor panics and looks for owner beside giant shadow.',
         [human('Mayor',position=[-1.8,0,.6],animation='panic',face='panicked')],
         [shadow('idle',hat='mayor',position=[1,0,-2],scale=1.45),floor(width=11,length=8),sign('WHO OWNS THIS SHADOW?',pos=(0,8,-3))],camera=[0,7,24],target=[0,4,-.5])
    shot(91,96,'Low golden sun and a dark tether visibly connect mayor\'s shoes to giant shadow.',
         [human('Mayor',position=[-1.8,0,1])],
         [shadow('idle',hat='mayor',position=[1,0,-2],scale=1.45),floor(position=[-.4,0,-.5],width=3.4,length=4),sign('SUNSET REVEAL',pos=(0,8,-3))],camera=[0,9,23],target=[0,3.5,-.5])
    shot(96,104,'Giant shadow extends an arm toward the human mayor; tether still joins them.',
         [human('Mayor',position=[-2,0,1],animation='inspect')],
         [shadow('point',hat='mayor',position=[1,0,-2],scale=1.45),floor(position=[-.4,0,-.5],width=3.4,length=4),sign('YOU. REPORT TOMORROW.',pos=(0,8,-3))],camera=[0,7,24],target=[0,4,-.5],sfx='ding')
    shot(104,111,'Matching mayor hats and sash reveal the shadow\'s owner; shadow takes mayor\'s desk.',
         [human('Mayor',position=[-2.2,0,.6],face='panicked')],
         [shadow('sign',hat='mayor',position=[1,0,0]),site('office',position=[1,0,0]),floor(width=4,length=3),sign('NEW MAYOR','THE MAYOR\'S OWN SHADOW')])
    shot(111,121,'Human mayor reports to his own seated-office shadow boss; shadow stamps attendance.',
         [human('Mayor',position=[-2,0,.6],animation='apologize',face='panicked')],
         [shadow('sign',hat='mayor',position=[1,0,0]),site('tickets',position=[1,0,0]),sign('REPORT TO YOURSELF','EMPLOYEE: THE MAYOR')],camera=[0,5.7,18],target=[0,3,0],sfx='pop')
    shot(121,None,'Return to shadow attendance counter, closing the visual loop.',
         [human()], [shadow('walk',motion={'from':[1,0,-.8],'to':[1,0,.1],'seconds':1.5}),floor(width=3.5),sign('SHADOW SHIFT','OWNERS MAY WATCH')],sfx='ding')
    plan=dict(title='The Town Where Shadows Work — Story Rebuild',duration=41.54,background='#83d9f3',scenes=scenes)
    ep=dict(hook='THE SHADOWS CLOCK IN',voice='en-US-GuyNeural',rate='+15%',part=None,
            episode_id='002-shadows-story-fix',question='Would you work for your own shadow?',
            replaces_episode='002-shadows-have-jobs',manual_story_review_required=True,
            platforms={p:dict(title='Your Shadow Just Became Your Boss | In This Town',
                            description='Every shadow has a job. Then the mayor\'s shadow earns a promotion.\n\nWould you work for your own shadow?\n\n#InThisTown #3DAnimation #BlockClip '+('#shorts' if p=='youtube' else '#Reels')) for p in ('youtube','facebook')})
    for name,data in (('scene_plan.json',plan),('episode.json',ep)):
        (spec/name).write_text(json.dumps(data,indent=2)+'\n')
    (OUT/'scene_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(f'{len(scenes)} narration-timed shots ready: {OUT}')


if __name__=='__main__':main()
