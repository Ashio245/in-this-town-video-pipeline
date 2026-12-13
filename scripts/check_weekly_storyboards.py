"""Render every authored shot at its before/after state. Never approves release."""
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from render_blender_assets import generate_for_plan
from storyboard_checks import check_board, sha

ROOT=Path(__file__).resolve().parents[1]


def main():
    paths=[Path(p) for p in sys.argv[1:]] or sorted((ROOT/'queue').glob('0*'))
    report=[]
    for p in paths:
        plan=json.loads((p/'scene_plan.json').read_text());errors=check_board(plan,(p/'script.txt').read_text())
        if errors:raise RuntimeError((p.name,errors))
        out=ROOT/'output/storyboard_checks'/p.name;out.mkdir(parents=True,exist_ok=True)
        for previous in out.glob('frame-*.png'):previous.unlink()
        for previous in out.glob('contact-*.jpg'):previous.unlink()
        generate_for_plan(plan,out/'textures')
        frames=[]
        for i,sc in enumerate(plan['scenes']):
            for phase in (.05,.9):
                t=f"{sc['start']+sc['duration']*phase:.3f}"
                frames.append(dict(scene=i,phase=phase,time=t,file=str(out/f'frame-{t}.png'),narration=sc['narration']))
        cmd=['blender','-b','-P',str(ROOT/'scripts/render_blender.py'),'--','--scene',str(p/'scene_plan.json'),
             '--tex-dir',str(out/'textures'),'--times',','.join(f['time'] for f in frames),
             '--out-prefix',str(out/'frame'),'--samples','4','--preview-scale','35']
        with (out/'render.log').open('w') as log:
            result=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        missing=[f['file'] for f in frames if not Path(f['file']).exists()]
        if result.returncode or missing:raise RuntimeError(f'{p.name}: missing previews, see {out}/render.log')
        contacts=[]
        for page in range((len(frames)+11)//12):
            canvas=Image.new('RGB',(4*216,3*414),'#172033');draw=ImageDraw.Draw(canvas)
            for j,f in enumerate(frames[page*12:(page+1)*12]):
                im=Image.open(f['file']).convert('RGB').resize((216,384))
                x,y=j%4*216,j//4*414;canvas.paste(im,(x,y+30))
                draw.text((x+5,y+5),f"{f['scene']+1:02} {'BEFORE' if f['phase']<.5 else 'AFTER'}",fill='white')
            cp=out/f'contact-{page+1}.jpg';canvas.save(cp,quality=90);contacts.append(str(cp))
        row=dict(episode=p.name,plan_sha256=sha(p/'scene_plan.json'),shots=len(plan['scenes']),frames=len(frames),
                 contacts=contacts,structural_check='passed',blender_stills='passed',
                 visual_review='pending',release_approved=False)
        (out/'preview_report.json').write_text(json.dumps(dict(**row,frame_map=frames),indent=2)+'\n')
        report.append(row);print(f"{p.name}: {len(frames)} before/after previews rendered",flush=True)
        (ROOT/'output/storyboard_preflight_report.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
