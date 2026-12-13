"""Render source-matched reel in isolated Blender segments, then mux its audio."""
from pathlib import Path
import concurrent.futures,subprocess,json,time
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'output/spinmove_roblox';F='/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
def part(n):
 start=n*5;duration=5.0 if n<4 else 5.007891
 cmd=['/opt/homebrew/bin/blender','-b','-P','scripts/render_spinmove.py','--','--scene',str(O/'scene_plan.json'),'--tex-dir',str(O/'tex'),'--output',str(O/f'part{n}.mp4'),'--start-time',str(start),'--duration',str(duration),'--fps','30','--samples','8']
 with open(O/f'part{n}.log','w') as log:subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 print('Rendered segment',n,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(part,range(5)))
(O/'concat.txt').write_text(''.join(f"file '{O/f'part{n}.mp4'}'\n" for n in range(5)))
subprocess.run([F,'-y','-v','error','-f','concat','-safe','0','-i',str(O/'concat.txt'),'-i',str(ROOT/'input/fb_1aA3TfUCfX/source.mp4'),'-map','0:v','-map','1:a:0','-t','25.007891','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-movflags','+faststart',str(O/'final_video.mp4')],check=True)
print('Completed full video',flush=True)
