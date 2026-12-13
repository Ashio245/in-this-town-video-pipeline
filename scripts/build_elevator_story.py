"""Narration-aligned elevator story about recognizing and stopping racist bullying."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path
from generate_audio import generate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'


def main():
    # Episode-specific casting requested by the owner.
    hero, friend = 'Rhyu', 'Ram'
    beats = [
        f'In this town, {hero} kept calling his cruelty a joke.',
        'He laughed whenever he saw a Black man. His friends encouraged him.',
        f'One evening, he and {friend} stepped into their condo elevator.',
        'The doors opened. A Black neighbor walked inside.',
        f'{hero} pressed his lips together, trying to hold his laughter.',
        'He pulled out his phone and started scrolling reels.',
        'Then he looked at his friend. Their eyes met.',
        'A snicker escaped. Their neighbor heard it.',
        'He turned toward them. Neither friend could meet his eyes.',
        'He said, I am a person. Not your punchline.',
        'The elevator went quiet. The phone lowered.',
        f'{hero} finally looked up. There was nothing funny about the hurt he had caused.',
        'I was laughing at you. It was wrong. I am sorry.',
        f'{friend} stopped hiding behind him. I joined in. I am sorry too.',
        'Their neighbor nodded, then stepped out at his floor.',
        'But an apology was only the beginning.',
        'The next morning, they saw him again. This time, they held the door.',
        'Good morning, they said. No whispers. No snickers. Just respect.',
    ]
    OUT.mkdir(exist_ok=True)
    (ROOT/'script.txt').write_text('\n\n'.join(beats)+'\n')
    if '--reuse-audio' not in sys.argv:
        asyncio.run(generate(' '.join(beats), 'en-US-GuyNeural', '+15%', '+0Hz', OUT/'voiceover.mp3', OUT/'captions.ass'))
    events=[line.split(',',9) for line in (OUT/'captions.ass').read_text().splitlines() if line.startswith('Dialogue:')]
    def seconds(s):
        h,m,t=s.split(':'); return int(h)*3600+int(m)*60+float(t)
    starts=[0.0]; n=0
    for b in beats[:-1]:
        n+=len(b.split()); starts.append(seconds(events[n][1]))
    duration=float(subprocess.check_output(['/opt/homebrew/opt/ffmpeg-full/bin/ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(OUT/'voiceover.mp3')]))
    def person(who, **changes):
        designs={hero:dict(color='#3b6f91',skin='#d4a170',hair='#201d22',pants='#263345',position=[-3.6,.14,.2]),friend:dict(color='#8c6943',skin='#ecc59b',hair='#46342b',pants='#353d4d',position=[3.6,.14,.2]),'neighbor':dict(color='#e1e5dd',skin='#754a32',hair='#211c1b',pants='#324c5b',position=[0,.14,-.9])}
        d=dict(id=who.lower(),role='neighbor',face='serious',rotation=0,animation='idle',**designs[who]); d.update(changes); return d
    scenes=[]
    for i,(start,end) in enumerate(zip(starts,starts[1:]+[duration])):
        length=end-start
        stage=dict(type='elevator_story_set',open=0,floor='08')
        camera=[0,4.6,24]; target=[0,3.2,-1]
        actors=[person(hero),person(friend)]
        if i==0:
            stage.update(location='lobby'); actors=[person(hero,face='happy',animation='suppress')]
        elif i==1:
            stage.update(location='lobby'); actors=[person(hero,face='happy',animation='suppress'),person(friend,face='happy',lookAtX=-.4)]
        elif i==2:
            stage.update(open=1,openTo=0,delay=length*.65,seconds=length*.25)
            for a in actors:
                a.update(animation='walk',motion={'from':[a['position'][0],.14,2.5],'to':a['position'],'seconds':length*.6})
        elif i==3:
            stage.update(openTo=1,seconds=1.0)
            actors+=[person('neighbor',animation='walk',motion={'from':[0,.14,-6.5],'to':[0,.14,-.9],'seconds':max(1,length-1),'delay':1})]
        elif i==4:
            actors=[person(hero,face='restrained',animation='suppress')]
            camera=[-3.6,4.3,14];target=[-3.6,3.7,.2]
        elif i==5:
            actors=[person(hero,face='restrained',phone=True,animation='scroll')]
            camera=[-3.3,4.4,14];target=[-3.3,3.2,.2]
        elif i==6:
            actors=[person(hero,face='restrained',phone=True,animation='scroll',lookAtX=1.1),person(friend,face='restrained',lookAtX=-1.1)]
        elif i==7:
            actors=[person(hero,face='restrained',animation='suppress'),person(friend,face='restrained',animation='suppress')]
        elif i in (8,9):
            actors=[person('neighbor',face='serious',rotation=-.25,animation='speak' if i==9 else 'idle')]
            camera=[0,4.3,14];target=[0,3.4,-.9]
        elif i==10:
            actors=[person(hero,animation='apologize',face='remorseful',phone=True),person(friend,animation='apologize',face='remorseful')]
        elif i in (11,12):
            actors=[person(hero,face='remorseful',animation='apologize',lookAtX=.4)]
            camera=[-3.2,4.3,15];target=[-3.2,3.5,.2]
        elif i==13:
            actors=[person(friend,face='remorseful',animation='apologize',lookAtX=-.4)]
            camera=[3.2,4.3,15];target=[3.2,3.5,.2]
        elif i==14:
            stage.update(openTo=1,floor='12',seconds=.8)
            actors=[person('neighbor',rotation=3.14,animation='walk',motion={'from':[0,.14,-.9],'to':[0,.14,-7],'seconds':max(1,length-.9),'delay':.9})]
        elif i==15:
            stage.update(floor='12')
            actors=[person(hero,face='remorseful',animation='apologize'),person(friend,face='remorseful',animation='apologize')]
        elif i>=16:
            stage.update(location='lobby',floor='01',open=1)
            actors=[person(hero,face='serious',animation='hold_door',position=[-3.6,.14,-2.4]),person('neighbor',position=[.4,.14,-.9])]
            if i==17:
                actors=[person(hero,face='serious'),person(friend,face='serious')]
        scenes.append(dict(start=round(start,3),duration=round(length,3),narration=beats[i],environment='story',background='#e7dfcf' if stage.get('location')=='lobby' else '#bac6cf',camera='wide_town',cameraPosition=camera,cameraTarget=target,actors=actors,props=[stage],sfx='none',shake=0,zoom=1,sfxEvents=([dict(type='ding',offset=.1,volume=.12)] if i in (3,14) else [])))
    plan=dict(title='In This Town: Not Your Punchline',duration=duration,background='#e7dfcf',cast=[hero,friend,'neighbor'],scenes=scenes)
    (ROOT/'scene_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(f'Ready: {duration:.2f}s, {hero} and {friend}, {len(scenes)} timed shots.',flush=True)


if __name__=='__main__':
    main()
