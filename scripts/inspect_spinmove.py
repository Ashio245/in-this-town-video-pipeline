"""Extract source/render comparison frames and technical QA for the full remake."""
from pathlib import Path
import subprocess,json,cv2,hashlib
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];O=ROOT/'output/spinmove_roblox';S=ROOT/'input/fb_1aA3TfUCfX/source.mp4';V=O/'final_video.mp4';Q=O/'inspection';Q.mkdir(exist_ok=True)
probe=json.loads(subprocess.check_output(['/opt/homebrew/opt/ffmpeg-full/bin/ffprobe','-v','error','-show_streams','-show_format','-of','json',str(V)]))
v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
assert(v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'])==(1080,1920,'30/1','yuv420p')
assert v['codec_name']=='h264' and a['codec_name']=='aac'
assert abs(float(probe['format']['duration'])-25.007891)<.08
src=cv2.VideoCapture(str(S));dst=cv2.VideoCapture(str(V));times=[i*.5 for i in range(50)];tiles=[]
for t in times:
 pair=[]
 for cap in [src,dst]:
  cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,fr=cap.read()
  if not ok:cap.set(cv2.CAP_PROP_POS_MSEC,24500);ok,fr=cap.read()
  assert ok
  pair.append(Image.fromarray(cv2.cvtColor(fr,cv2.COLOR_BGR2RGB)).resize((162,288)))
 tile=Image.new('RGB',(324,312),'#18232b');tile.paste(pair[0],(0,0));tile.paste(pair[1],(162,0));d=ImageDraw.Draw(tile);d.text((4,293),f'{t:.1f}s SOURCE  |  ROBLOX',fill='white');tiles.append(tile)
for start in [0,25]:
 sheet=Image.new('RGB',(1620,1560),'#18232b')
 for i,tile in enumerate(tiles[start:start+25]):sheet.paste(tile,(i%5*324,i//5*312))
 sheet.save(Q/f'comparison_{start//25+1}.jpg')
for n,t in enumerate([.5,12.5,19.3],1):
 dst.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,fr=dst.read();assert ok;cv2.imwrite(str(Q/f'frame-{n}.png'),fr)
report={'technical_pass':True,'duration':float(probe['format']['duration']),'resolution':[1080,1920],'fps':30,'video_codec':v['codec_name'],'audio_codec':a['codec_name'],'audio_bitrate':a.get('bit_rate'),'source_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'motion_sha256':hashlib.sha256((ROOT/'input/fb_1aA3TfUCfX/motion_corrected.json').read_bytes()).hexdigest(),'visual_story_review':'pending','inspection_samples':times}
(O/'qa_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
