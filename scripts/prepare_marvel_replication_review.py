#!/usr/bin/env python3
"""Freeze candidate inputs and render paired action evidence. Never approves."""
import concurrent.futures
import hashlib
import json
import subprocess
from pathlib import Path
from PIL import Image,ImageDraw
import render_marvel_details as render

ROOT=render.ROOT;WORK=render.WORK_DIR

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    plan_sha=sha(render.PLAN_PATH);rig_sha=sha(ROOT/'scripts/marvel_source_rig.py')
    out=WORK/'candidate_review'/f'{plan_sha[:12]}-{rig_sha[:12]}'
    out.mkdir(parents=True,exist_ok=True)
    plan_path=out/'scene_plan.json';plan_path.write_bytes(render.PLAN_PATH.read_bytes())
    plan=json.loads(plan_path.read_text());frames=[]
    for i,s in enumerate(plan['scenes']):
        for phase in [.2,.8]:frames.append(dict(scene=i,phase=phase,time=round(s['start']+s['duration']*phase,5),label=s['label']))
    render.build_tex(plan_path,WORK/'tex');wrapper=out/'wrapper.py';render.write_wrapper(wrapper)
    manifest=dict(status='preview_evidence_only_not_approval',source_sha256=sha(render.SOURCE_REEL),plan_sha256=plan_sha,rig_sha256=rig_sha,frames=frames)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    with (out/'render.log').open('w') as log:
        subprocess.run([render.BLENDER,'-b','-P',str(wrapper),'--','--scene',str(plan_path),'--tex-dir',str(WORK/'tex'),'--times',','.join(str(f['time']) for f in frames),'--out-prefix',str(out/'render'),'--samples','8','--preview-scale','50'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
    def panel(item):
        t=item['time'];p=out/f"source-{t}.jpg"
        subprocess.run([render.FFMPEG,'-v','error','-y','-ss',str(t),'-i',str(render.SOURCE_REEL),'-frames:v','1','-vf','scale=320:300:force_original_aspect_ratio=decrease',str(p)],check=True)
        images=[Image.open(p),Image.open(out/f'render-{t}.png')]
        im=Image.new('RGB',(640,350),'#111827');d=ImageDraw.Draw(im)
        for j,src in enumerate(images):
            src.thumbnail((320,300));im.paste(src,(j*320+(320-src.width)//2,35+(300-src.height)//2))
        d.text((4,3),f"{item['scene']:03d} {item['phase']:.0%} {t:.3f}s SOURCE | CANDIDATE",fill='white')
        d.text((4,18),item['label'][:78],fill='#d6c795');return im
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:panels=list(pool.map(panel,frames))
    for offset in range(0,len(panels),18):
        sheet=Image.new('RGB',(1920,2100),'#111827')
        for k,im in enumerate(panels[offset:offset+18]):sheet.paste(im,((k%3)*640,(k//3)*350))
        sheet.save(out/f'comparison-{offset//18:02d}.jpg',quality=91)
    (WORK/'latest_candidate_review.json').write_text(json.dumps({'directory':str(out),'plan_sha256':plan_sha,'rig_sha256':rig_sha,'status':'unreviewed_preview_evidence'},indent=2))
    print(f'Prepared {len(frames)} paired action samples: {out}',flush=True)

if __name__=='__main__':main()
