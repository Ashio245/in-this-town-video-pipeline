"""Mux original audio, validate format, and extract source/render action pairs."""
import json,subprocess,shutil,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];O=R/'output/festival_drummer_roblox';SRC=R/'input/fb_1LSrtN2BUn/source.mp4';F='/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
video=O/'final_video.mp4'
raw=O/'raw-contact-fixed.mp4'
if raw.name=='raw-0000.mp4' and (O/'raw-0375.mp4').exists():
 repaired=O/'raw_repaired.mp4'
 subprocess.run([F,'-y','-v','error','-i',str(raw),'-i',str(O/'raw-0375.mp4'),'-filter_complex','[0:v]trim=start_frame=0:end_frame=375,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]','-map','[v]','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p',str(repaired)],check=True)
 raw=repaired
subprocess.run([F,'-y','-v','error','-i',str(raw),'-i',str(SRC),'-map','0:v:0','-map','1:a:0','-t','14.233333','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(video)],check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
assert(v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'],v['codec_name'])==(1080,1920,'30/1','yuv420p','h264')
assert a['codec_name']=='aac' and abs(float(probe['format']['duration'])-14.236)<.08
I=O/'inspection';I.mkdir(exist_ok=True);tiles=[]
for i,t in enumerate([0,.5,1,2,3,4,5,6,7,8,9,10,11,12,13,14]):
 pair=[]
 for label,src in [('source',SRC),('render',video)]:
  p=I/f'{label}-{i:02d}.png'
  subprocess.run([F,'-y','-v','error','-ss',str(t),'-i',str(src),'-frames:v','1','-vf','scale=270:480',str(p)],check=True)
  im=Image.open(p).convert('RGB');d=ImageDraw.Draw(im);d.rectangle((0,0,270,22),fill='#172033');d.text((8,5),f'{label} {t:.1f}s',fill='white');pair.append(im)
 tile=Image.new('RGB',(540,480));tile.paste(pair[0],(0,0));tile.paste(pair[1],(270,0));tiles.append(tile)
for j in range(2):
 sheet=Image.new('RGB',(540*4,480*2))
 for k,im in enumerate(tiles[j*8:(j+1)*8]):sheet.paste(im,((k%4)*540,(k//4)*480))
 sheet.save(I/f'action_pairs_{j+1}.jpg')
for i,t in enumerate([.5,6,13.8],1):
 subprocess.run([F,'-y','-v','error','-ss',str(t),'-i',str(video),'-frames:v','1',str(I/f'frame-{i}.png')],check=True)
shutil.copy2(video,R/'output/final_video.mp4')
standard=R/'output/inspection';standard.mkdir(exist_ok=True)
for i in range(1,4):shutil.copy2(I/f'frame-{i}.png',standard/f'frame-{i}.png')
shutil.copy2(I/'frame-2.png',O/'cover.png')
package={'title':'Festival Drummer in Roblox Style','duration':float(probe['format']['duration']),'video':str(video),'platforms':{'youtube':{'title':'Festival Drummer Recreated in Roblox Style 🥁','description':'A blocky 3D recreation of the festival drummer, with source-tracked arm and mallet movements and original audio. #RobloxAnimation #Drummer #BlockClip','cover':str(O/'cover.png')},'facebook':{'title':'Festival Drummer — Roblox Style','description':'Recreated in blocky 3D with movements tracked from the source reel. 🥁 #RobloxAnimation #BlockClip','cover':str(O/'cover.png')}},'published':False}
(O/'publish_package.json').write_text(json.dumps(package,indent=2));(O/'technical_qa.json').write_text(json.dumps({'passed':True,'width':1080,'height':1920,'fps':30,'duration':float(probe['format']['duration']),'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),'story_review':'pending_visual_inspection'},indent=2))
print(json.dumps({'video':str(video),'duration':probe['format']['duration'],'inspection':str(I)}))
