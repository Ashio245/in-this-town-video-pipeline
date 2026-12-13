"""Build a deliberately staged short story and align cuts to spoken phrases."""
import asyncio
import json
import random
import subprocess
import sys
from pathlib import Path

from generate_audio import generate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'
FFPROBE = '/opt/homebrew/opt/ffmpeg-full/bin/ffprobe'


def main():
    names = random.Random('bakery-rebuild-2026-12-02').sample(['Ram', 'Rhyu', 'Mjay', 'Kurt', 'Emer', 'RK'], 2)
    hero, friend = names
    beats = [
        'In this town, doors sometimes forget where they lead.',
        f'{hero} went to the bakery for one loaf of bread.',
        'He opened the door. There was an ocean inside.',
        'He stepped through. Warm sand. Palm trees. No bakery.',
        'He stepped back out and pulled the door shut.',
        f'{friend} pointed at the sand trailing from his shoes.',
        'So he opened it again. The tide had come closer.',
        'Water spilled across the pavement. They backed away.',
        'He slammed it shut. The water stopped.',
        'Then someone knocked. From the ocean side.',
    ]
    OUT.mkdir(exist_ok=True)
    (ROOT / 'script.txt').write_text('\n\n'.join(beats) + '\n')
    if '--reuse-audio' not in sys.argv:
        asyncio.run(generate(' '.join(beats), 'en-US-GuyNeural', '+15%', '+0Hz', OUT / 'voiceover.mp3', OUT / 'captions.ass'))
    events = [line.split(',', 9) for line in (OUT / 'captions.ass').read_text().splitlines() if line.startswith('Dialogue:')]
    def seconds(s):
        h, m, sec = s.split(':')
        return int(h) * 3600 + int(m) * 60 + float(sec)
    starts, word = [0.0], 0
    for text in beats[:-1]:
        word += len(text.split())
        starts.append(seconds(events[word][1]))
    duration = float(subprocess.check_output([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(OUT / 'voiceover.mp3')]))
    ends = starts[1:] + [duration]
    def actor(name, x=-2.3, z=0.2, **more):
        return dict(id=name.lower(), role='neighbor', color='#207d91' if name == hero else '#b86a39', pants='#28374c', skin='#d9a16d' if name == hero else '#f0c391', face='neutral', position=[x, 0.14, z], rotation=0, animation='idle', **more)
    scenes = []
    for i, (start, end) in enumerate(zip(starts, ends)):
        d = end - start
        door = dict(type='bakery_story_set', open=0)
        actors = [actor(hero)]
        camera = [0, 4.6, 20]
        target = [0, 2.9, -1.5]
        if i == 0:
            actors = []
            camera = [0, 5, 24]
        elif i == 1:
            actors[0]['animation'] = 'walk'
            actors[0]['motion'] = {'from': [-4.8, .14, .2], 'to': [-2.3, .14, .2], 'seconds': d * .85}
        elif i == 2:
            door.update(openTo=1, delay=.25, seconds=min(1.7, d * .5))
            actors[0].update(animation='walk', rotation=2.5)
            actors[0]['motion'] = {'from': [-2.3, .14, .2], 'to': [1.7, .14, -2.4], 'seconds': d*.95}
        elif i == 3:
            door.update(location='beach', open=1)
            actors[0].update(face='shocked', rotation=.3)
            actors[0]['motion'] = {'from': [-.3, .14, -.8], 'to': [-2.3, .14, 1.0], 'seconds': d * .7}
            actors[0]['animation'] = 'walk'
            camera = [0, 5.5, 22]
        elif i == 4:
            door.update(open=1, openTo=0, delay=d*.45, seconds=d*.4, sand=True)
            actors[0]['animation'] = 'walk'
            actors[0]['motion'] = {'from': [1.7, .14, -2], 'to': [-2.3, .14, .2], 'seconds': d*.5}
        elif i == 5:
            door.update(sand=True)
            actors += [actor(friend, -5.4, -.2)]
            actors[1].update(animation='point', rotation=.7)
            camera = [-2, 4.5, 28]
            target = [-2, 2.9, -1.5]
        elif i == 6:
            door.update(openTo=1, sand=True, tide=True, seconds=1.2)
            actors[0].update(animation='point', face='shocked')
        elif i == 7:
            door.update(open=1, flood=True, sand=True)
            actors[0].update(face='shocked', animation='walk')
            actors[0]['motion'] = {'from': [-2.3, .14, .2], 'to': [-4, .14, 1.1], 'seconds': d*.8}
            actors += [actor(friend, -6.8, .3)]
            camera = [-2.2, 5.5, 32]
            target = [-2.2, 2.9, -1.5]
        elif i == 8:
            door.update(open=1, openTo=0, seconds=.45, flood=False, sand=True)
            actors[0].update(animation='point', rotation=-.5)
        elif i == 9:
            door.update(sand=True, knock=True)
            actors[0].update(face='shocked')
            camera = [1.2, 4.2, 17]
        scenes.append(dict(start=round(start, 3), duration=round(d, 3), narration=beats[i], camera='wide_town', environment='story', cameraPosition=camera, cameraTarget=target, props=[door], actors=actors, sfx='none', sfxEvents=([{'type': 'pop', 'offset': 1.55, 'volume': .15}, {'type': 'pop', 'offset': 1.85, 'volume': .15}] if i == 9 else []), zoom=1, shake=0))
    plan = dict(title='In This Town: The Bakery Door', duration=duration, background='#a8dfea', cast=names, scenes=scenes)
    (ROOT / 'scene_plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    print(f'Staged story ready: {duration:.2f}s; cast: {names}', flush=True)


if __name__ == '__main__':
    main()
