#!/usr/bin/env python3
"""Extract hash-bound source/final comparison evidence; never approves or publishes."""
import concurrent.futures
import hashlib
import json
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'output/marvel_details_roblox'
OUT = WORK / 'source_review'
FFMPEG = '/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
SOURCE = ROOT / 'input/fb_reel_2/reel.mp4'
VIDEO = WORK / 'final_video.mp4'

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    OUT.mkdir(exist_ok=True)
    cuts = [0.] + [float(x) for x in re.findall(r'pts_time:([0-9.]+)', (WORK/'source_cut_detection.log').read_text())]
    # Retain rapid edits too. A threshold detector proposes cuts, not approval.
    cuts.append(860.65)
    shots = [dict(index=i, start=a, end=b, sample=(a+b)/2) for i,(a,b) in enumerate(zip(cuts,cuts[1:]))]
    plan = json.loads((WORK/'scene_plan.json').read_text())
    def extract(shot):
        t=shot['sample']; i=shot['index']
        pair=Image.new('RGB',(640,350),'#111827'); d=ImageDraw.Draw(pair)
        for j,f in enumerate([SOURCE,VIDEO]):
            path=OUT/f'shot-{i:03d}-{j}.jpg'
            if not path.exists():
                subprocess.run([FFMPEG,'-v','error','-y','-ss',str(t),'-i',str(f),'-frames:v','1','-vf','scale=320:300:force_original_aspect_ratio=decrease',str(path)],check=True)
            im=Image.open(path);pair.paste(im,(j*320+(320-im.width)//2,35+(300-im.height)//2))
        si=next(i for i,s in enumerate(plan['scenes']) if s['start']<=t<s['start']+s['duration']+.001)
        shot['render_scene']=si
        d.text((5,4),f"{i:03d} {shot['start']:.3f}-{shot['end']:.3f}s | render scene {si}",fill='white')
        d.text((5,19),'SOURCE                         FINISHED RENDER',fill='white')
        return pair
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        panels=list(pool.map(extract,shots))
    for n in range(0,len(panels),18):
        sheet=Image.new('RGB',(1920,2100),'#111827')
        for k,im in enumerate(panels[n:n+18]):sheet.paste(im,((k%3)*640,(k//3)*350))
        sheet.save(OUT/f'comparison-{n//18:02d}.jpg',quality=90)
    record=dict(source_sha256=sha(SOURCE),video_sha256=sha(VIDEO),plan_sha256=sha(WORK/'scene_plan.json'),status='evidence_only_not_approval',shots=shots)
    (OUT/'manifest.json').write_text(json.dumps(record,indent=2))
    print(f'Extracted {len(shots)} candidate source shots; {len(panels)} comparison panels',flush=True)

if __name__=='__main__':main()
