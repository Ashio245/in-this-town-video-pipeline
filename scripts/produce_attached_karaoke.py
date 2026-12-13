"""Render every source-time frame in EEVEE and preserve the uploaded audio."""
from pathlib import Path
import concurrent.futures,subprocess,json
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'output/attached_2525_roblox';F='/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg';N=1283

def part(n):
 start=n*220;count=min(220,N-start)
 cmd=['/opt/homebrew/bin/blender','-b','-P','scripts/render_attached_karaoke.py','--','--scene',str(O/'scene_plan.json'),'--tex-dir',str(O/'tex'),'--output',str(O/f'part{n}.mp4'),'--start-time',str(start/30),'--duration',str(count/30),'--fps','30','--samples','4']
 with open(O/f'part{n}.log','w') as log:subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 print('Rendered segment',n,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(part,range(6)))
(O/'concat.txt').write_text(''.join(f"file '{O/f'part{n}.mp4'}'\n" for n in range(6)))
subprocess.run([F,'-y','-v','error','-f','concat','-safe','0','-i',str(O/'concat.txt'),'-i',str(ROOT/'input/attached_2525/source.mp4'),'-map','0:v','-map','1:a:0','-t','42.771156','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-movflags','+faststart',str(O/'final_video.mp4')],check=True)
print('Completed full video',flush=True)
