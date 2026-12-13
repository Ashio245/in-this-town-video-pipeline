"""Extract every replacement shot plus action pairs for manual story review."""
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/replacements/002-shadows-story-fix'
FFMPEG='/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'


def main():
    plan=json.loads((OUT/'scene_plan.json').read_text())
    folder=OUT/'story_inspection';folder.mkdir(exist_ok=True)
    times=[(f"shot {i+1}",s['start']+s['duration']*.5) for i,s in enumerate(plan['scenes'])]
    times += [(f"action {t}s",t) for t in (7.1,8.5,9.9,10.2,14.6,16.4,23.1,25.0)]
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',17)
    pages=[]
    for n,(label,t) in enumerate(times):
        png=folder/f'{n+1:02d}.png'
        subprocess.run([FFMPEG,'-y','-loglevel','error','-ss',str(t),'-i',str(OUT/'final_video.mp4'),
                        '-frames:v','1',str(png)],check=True)
        if n%12==0: pages.append(Image.new('RGB',(4*270,3*510),'#202733'))
        image=Image.open(png).convert('RGB');image.thumbnail((270,480))
        x=(n%12)%4*270;y=(n%12)//4*510
        pages[-1].paste(image,(x,y+30));ImageDraw.Draw(pages[-1]).text((x+5,y+5),f'{label} / {t:.2f}s',font=font,fill='white')
    for n,page in enumerate(pages):
        path=folder/f'contact-{n+1}.jpg';page.save(path,quality=92);print(path)
    (folder/'shot_map.json').write_text(json.dumps([dict(label=l,time=t) for l,t in times],indent=2)+'\n')


if __name__=='__main__':main()
