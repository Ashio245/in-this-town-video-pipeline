"""Repair the two source edge-action segments without changing other frames."""
from pathlib import Path
import concurrent.futures,subprocess
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'output/attached_2525_roblox';F='/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
def part(n):
 start=n*220;count=min(220,1283-start)
 cmd=['/opt/homebrew/bin/blender','-b','-P','scripts/render_attached_karaoke.py','--','--scene',str(O/'scene_plan.json'),'--tex-dir',str(O/'tex'),'--output',str(O/f'part{n}.mp4'),'--start-time',str(start/30),'--duration',str(count/30),'--fps','30','--samples','4']
 with open(O/f'part{n}.log','w') as log:subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 print('Repaired segment',n,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(part,[1,5]))
subprocess.run([F,'-y','-v','error','-f','concat','-safe','0','-i',str(O/'concat.txt'),'-i',str(ROOT/'input/attached_2525/source.mp4'),'-map','0:v','-map','1:a:0','-t','42.771156','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-movflags','+faststart',str(O/'final_video.mp4')],check=True)
print('Completed repaired video',flush=True)
