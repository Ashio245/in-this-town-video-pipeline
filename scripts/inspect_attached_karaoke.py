"""Full-timeline technical checks and source/render action-comparison sheets."""
from pathlib import Path
import json,subprocess,hashlib
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'output/attached_2525_roblox';P=ROOT/'input/attached_2525';Q=O/'inspection';Q.mkdir(exist_ok=True);F='/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
V=O/'final_video.mp4';probe=json.loads(subprocess.check_output(['/opt/homebrew/opt/ffmpeg-full/bin/ffprobe','-v','error','-show_streams','-show_format','-of','json',str(V)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
assert(v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'])==(1080,1920,'30/1','yuv420p');assert v['codec_name']=='h264' and a['codec_name']=='aac';assert int(v['nb_frames'])==1283;assert abs(float(probe['format']['duration'])-42.771156)<.08
for tag,path in [('source',P/'source.mp4'),('roblox',V)]:
 subprocess.run([F,'-y','-v','error','-i',str(path),'-vf','select=not(mod(n\\,15)),scale=180:320','-fps_mode','vfr',str(Q/f'{tag}-%03d.jpg')],check=True)
files=sorted(Q.glob('roblox-*.jpg'))
for start in range(0,len(files),30):
 sheet=Image.new('RGB',(1800,2064),'#18232b');d=ImageDraw.Draw(sheet)
 for n,fp in enumerate(files[start:start+30]):
  src=Q/fp.name.replace('roblox','source');x=n%5*360;y=n//5*344
  sheet.paste(Image.open(src),(x,y));sheet.paste(Image.open(fp),(x+180,y));d.text((x+5,y+323),f'{(start+n)*.5:.1f}s SOURCE | ROBLOX',fill='white')
 sheet.save(Q/f'comparison-{start//30+1}.jpg')
for n,t in enumerate([4,24,42],1):subprocess.run([F,'-y','-v','error','-ss',str(t),'-i',str(V),'-frames:v','1',str(Q/f'frame-{n}.png')],check=True)
r={'technical_pass':True,'duration':float(probe['format']['duration']),'resolution':[1080,1920],'fps':30,'frames':1283,'video':'H.264/yuv420p','audio':'Original uploaded audio, AAC 192k','source_sha256':hashlib.sha256((P/'source.mp4').read_bytes()).hexdigest(),'video_sha256':hashlib.sha256(V.read_bytes()).hexdigest(),'visual_story_review':'pending','samples_every_seconds':.5,'limitations':'Single-view depth and occluded hips reconstructed. Room geometry and materials stylized procedurally.'}
(O/'qa_report.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
