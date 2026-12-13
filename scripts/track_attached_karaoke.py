"""Observe each visible performer in the supplied karaoke clip."""
from pathlib import Path
import json,cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'input/attached_2525'
opt=vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(ROOT/'input/fb_1LSrtN2BUn/pose_landmarker_full.task')),running_mode=vision.RunningMode.IMAGE,num_poses=4,min_pose_detection_confidence=.25)
cap=cv2.VideoCapture(str(P/'source.mp4'));fps=cap.get(cv2.CAP_PROP_FPS);rows=[]
with vision.PoseLandmarker.create_from_options(opt) as det:
 i=0
 while True:
  ok,fr=cap.read()
  if not ok:break
  rgb=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB);r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb))
  candidates=[]
  for p,w in zip(r.pose_landmarks,r.pose_world_landmarks):
   if p[0].y>.72:continue
   candidates.append((p,w))
  # Singer stays on the right; standing cream outfit is left of him. The
  # seated phone-holder appears only during the deliberate leftward pan.
  t=i/fps;pan=11.3<t<15.5
  right=[c for c in candidates if c[0][0].x>(.83 if pan else .44) and c[0][0].y>.37]
  singer=max(right,key=lambda v:v[0][0].x,default=None)
  remaining=[c for c in candidates if c is not singer]
  cream_candidates=[c for c in remaining if c[0][0].y<.44 and (pan or c[0][0].x<.42)]
  cream=min(cream_candidates,key=lambda v:v[0][0].y,default=None)
  friend=min([c for c in remaining if c is not cream and c[0][0].x<.5],key=lambda v:v[0][0].x,default=None) if 10.8<t<15.6 else None
  rec={'t':i/fps,'observed':{name:ob is not None for name,ob in [('singer',singer),('cream',cream),('friend',friend)]}}
  for name,ob in [('singer',singer),('cream',cream),('friend',friend)]:
   rec[name]={'pose':[[v.x,v.y,v.z,v.visibility] for v in ob[0]],'world':[[v.x,v.y,v.z] for v in ob[1]]} if ob else None
  rows.append(rec);i+=1
  if i%150==0:print('tracked',i,flush=True)
cap.release();(P/'motion_raw.json').write_text(json.dumps({'fps':fps,'frames':rows}))
for name in ['singer','cream','friend']:
 good=[i for i,r in enumerate(rows) if r[name] is not None]
 print(name,'observations',len(good),flush=True)
 if not good:continue
 for field in ['pose','world']:
  a=np.array([rows[i][name][field] for i in good]);b=a.reshape(len(good),-1)
  out=np.stack([np.interp(np.arange(len(rows)),good,b[:,k]) for k in range(b.shape[1])],axis=1).reshape((len(rows),)+a.shape[1:])
  out=np.stack([np.median(out[max(0,i-2):min(len(out),i+3)],axis=0) for i in range(len(out))]);out[1:-1]=out[:-2]*.2+out[1:-1]*.6+out[2:]*.2
  for i,r in enumerate(rows):
   if r[name] is None:r[name]={}
   r[name][field]=out[i].tolist()
(P/'motion.json').write_text(json.dumps({'fps':fps,'frames':rows}))
# Every second, overlay observations for identity and hand-contact review.
cap=cv2.VideoCapture(str(P/'source.mp4'))
for batch in [0,22]:
 sheet=np.zeros((324*3,180*8,3),np.uint8)
 for n,t in enumerate(range(batch,min(batch+22,43))):
  cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,fr=cap.read()
  if not ok:continue
  fr=cv2.resize(fr,(180,324));row=rows[min(len(rows)-1,round(t*fps))]
  for name,c in [('singer',(0,255,255)),('cream',(255,255,0)),('friend',(255,0,255))]:
   if not row[name] or (name=='friend' and not 10.7<t<15):continue
   p=row[name]['pose']
   for a,b in [(11,13),(13,15),(12,14),(14,16),(11,12),(11,23),(12,24)]:cv2.line(fr,(int(p[a][0]*180),int(p[a][1]*324)),(int(p[b][0]*180),int(p[b][1]*324)),c,2)
  cv2.putText(fr,str(t),(5,20),cv2.FONT_HERSHEY_SIMPLEX,.5,(255,255,255),1);sheet[n//8*324:(n//8+1)*324,n%8*180:(n%8+1)*180]=fr
 cv2.imwrite(str(P/f'tracking_{batch}.jpg'),sheet)
print('complete',len(rows),flush=True)
