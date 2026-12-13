"""Extract final-video action frames for AI/human review. Does not approve anything."""
import argparse
import json
import subprocess
import math,shutil
from pathlib import Path
from PIL import Image,ImageDraw
from storyboard_checks import sha


def prepare(out):
    from pipeline import FFMPEG,read_json,write_json,probe
    out=Path(out).resolve()
    if not read_json(out/'state.json',{}).get('produced'):
        raise RuntimeError('Episode has not finished production')
    if not read_json(out/'qa_report.json',{}).get('passed'):
        raise RuntimeError('Technical QA must pass before story review')
    source=out/'spec/scene_plan.json';script=out/'spec/script.txt';video=out/'final_video.mp4'
    hashes=dict(video_sha256=sha(video),plan_sha256=sha(source),script_sha256=sha(script))
    plan=read_json(out/'scene_plan.fitted.json');folder=out/'story_inspection';folder.mkdir(exist_ok=True)
    frames=[]
    for index,scene in enumerate(plan['scenes']):
        for phase in (.05,.5,.9):
            time=scene['start']+scene['duration']*phase
            dest=folder/f'{index:02d}-{int(phase*100):02d}.png'
            frames.append(dict(scene=index,phase=phase,time=time,file=str(dest),
                               narration=scene.get('narration',''),expected=scene.get('shot_intent','')))
    # Decode once instead of seeking/re-decoding the same video for each frame.
    stream=next(s for s in probe(video)['streams'] if s['codec_type']=='video')
    num,den=map(int,stream['avg_frame_rate'].split('/'));fps=num/den
    last=int(stream.get('nb_frames') or math.ceil(plan['duration']*fps))-1
    indices=[min(last,max(0,math.ceil(f['time']*fps-1e-6))) for f in frames]
    unique=sorted(set(indices));expression='select='+ '+'.join(f'eq(n\\,{i})' for i in unique)
    for old in folder.glob('batch-*.png'):old.unlink()
    subprocess.run([FFMPEG,'-y','-loglevel','error','-threads','2','-i',str(video),'-an','-vf',expression,
                    '-fps_mode','vfr','-frames:v',str(len(unique)),'-threads','2',str(folder/'batch-%03d.png')],check=True)
    selected={index:folder/f'batch-{j+1:03d}.png' for j,index in enumerate(unique)}
    for f,index in zip(frames,indices):shutil.copy2(selected[index],f['file'])
    for file in selected.values():file.unlink()
    contacts=[]
    for page in range((len(frames)+11)//12):
        canvas=Image.new('RGB',(1080,1560),'#172033');draw=ImageDraw.Draw(canvas)
        for i,f in enumerate(frames[page*12:(page+1)*12]):
            x,y=i%4*270,i//4*520
            with Image.open(f['file']) as im:canvas.paste(im.convert('RGB').resize((270,480)),(x,y+40))
            draw.text((x+5,y+5),f"Scene {f['scene']:02d} / {f['phase']:.0%} / {f['time']:.2f}s",fill='white')
        dest=folder/f'contact-{page+1:02d}.jpg';canvas.save(dest,quality=92);contacts.append(str(dest))
    if hashes!=dict(video_sha256=sha(video),plan_sha256=sha(source),script_sha256=sha(script)):
        raise RuntimeError('Artifacts changed during frame extraction; rerun review preparation')
    manifest=dict(status='pending',**hashes,contacts=contacts,frames=frames)
    write_json(folder/'review_manifest.json',manifest)
    print(json.dumps(dict(manifest=str(folder/'review_manifest.json'),contacts=contacts,status='pending'),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output')
    prepare(parser.parse_args().output)
