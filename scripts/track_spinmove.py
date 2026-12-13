"""Track the supplied spinmove reel's real pose at every source frame."""
from pathlib import Path
import json,cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision
P=Path(__file__).resolve().parents[1]/'input/fb_1aA3TfUCfX'
cap=cv2.VideoCapture(str(P/'source.mp4'));fps=cap.get(cv2.CAP_PROP_FPS)
opt=vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(P.parent/'fb_1LSrtN2BUn/pose_landmarker_full.task')),running_mode=vision.RunningMode.IMAGE,num_poses=2,min_pose_detection_confidence=.3,min_tracking_confidence=.3)
rows=[];prev=None
with vision.PoseLandmarker.create_from_options(opt) as det:
 i=0
 while True:
  ok,fr=cap.read()
  if not ok:break
  fr=cv2.resize(fr,(432,768));rgb=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB)
  hsv=cv2.cvtColor(fr,cv2.COLOR_BGR2HSV)
  mask=((hsv[:,:,0]>101)&(hsv[:,:,0]<124)&(hsv[:,:,1]>35)&(hsv[:,:,1]<125)&(hsv[:,:,2]>38)&(hsv[:,:,2]<190)).astype('uint8')*255
  mask[:100]=0;mask[650:]=0
  mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
  n,lab,stats,cent=cv2.connectedComponentsWithStats(mask)
  choices=[k for k in range(1,n) if stats[k,4]>180]
  if choices:
   k=max(choices,key=lambda k:stats[k,4]);x,y,w,h,_=stats[k];cx=x+w/2;cy=y+h/2
   pad=max(w,h)*1.25
   x0=max(0,int(cx-pad));x1=min(432,int(cx+pad));y0=max(0,int(cy-pad*1.1));y1=min(768,int(cy+pad*2.2))
  else:x0,y0,x1,y1=0,0,432,768
  crop=rgb[y0:y1,x0:x1].copy()
  r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=crop))
  for pp in r.pose_landmarks:
   for v in pp:v.x=(x0+v.x*(x1-x0))/432;v.y=(y0+v.y*(y1-y0))/768;v.z=v.z*(x1-x0)/432
  def score(p):
   height=max(p[k].y for k in [27,28])-min(p[k].y for k in [0,7,8]);cx=(p[23].x+p[24].x)/2;cy=(p[23].y+p[24].y)/2
   # Dancer is the dominant foreground figure; spectators remain much smaller.
   col=np.mean([fr[int(np.clip((p[11].y+p[23].y)*.5*768,0,767)),int(np.clip((p[11].x+p[23].x)*.5*432,0,431))],fr[int(np.clip((p[12].y+p[24].y)*.5*768,0,767)),int(np.clip((p[12].x+p[24].x)*.5*432,0,431))]],axis=0)
   blue=(col[0]-col[2]>10 and col[0]-col[1]>5 and col[0]<200)
   return (1.5 if blue else 0)+height*2 -abs(cx-.5)*.2 -(0 if prev is None else min(.5,np.linalg.norm(np.array([cx,cy])-prev)))*.4
  ix=max(range(len(r.pose_landmarks)),key=lambda k:score(r.pose_landmarks[k])) if r.pose_landmarks else None
  p=r.pose_landmarks[ix] if ix is not None else None
  if p:prev=np.array([(p[23].x+p[24].x)/2,(p[23].y+p[24].y)/2])
  rows.append({'t':i/fps,'pose':[[v.x,v.y,v.z,v.visibility] for v in p] if p else None,'world':[[v.x,v.y,v.z] for v in r.pose_world_landmarks[ix]] if p else None})
  i+=1
  if i%100==0:print('tracked',i,flush=True)
cap.release();(P/'motion_raw.json').write_text(json.dumps({'fps':fps,'frames':rows}))
for name in ['pose','world']:
 good=[i for i,r in enumerate(rows) if r[name] is not None];a=np.array([rows[i][name] for i in good]);b=a.reshape(len(good),-1)
 out=np.stack([np.interp(np.arange(len(rows)),good,b[:,k]) for k in range(b.shape[1])],axis=1).reshape((len(rows),)+a.shape[1:])
 # Small 3-frame smoothing removes tracking chatter without changing action timing.
 out[1:-1]=out[:-2]*.2+out[1:-1]*.6+out[2:]*.2
 for i,r in enumerate(rows):r[name]=out[i].tolist()
(P/'motion.json').write_text(json.dumps({'fps':fps,'frames':rows}))
cap=cv2.VideoCapture(str(P/'source.mp4'));tiles=[]
for t in np.arange(0,24.5,1):
 cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,fr=cap.read()
 if not ok:continue
 fr=cv2.resize(fr,(216,384));p=rows[min(len(rows)-1,round(t*fps))]['pose']
 for a,b in [(11,13),(13,15),(12,14),(14,16),(11,12),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28)]:
  cv2.line(fr,tuple(int(v*s) for v,s in zip(p[a],(216,384))),tuple(int(v*s) for v,s in zip(p[b],(216,384))),(0,255,255),2)
 cv2.putText(fr,str(t),(8,25),cv2.FONT_HERSHEY_SIMPLEX,.7,(255,255,255),2);tiles.append(fr)
sheet=np.zeros((384*5,216*5,3),dtype=np.uint8)
for i,im in enumerate(tiles):sheet[i//5*384:(i//5+1)*384,i%5*216:(i%5+1)*216]=im
cv2.imwrite(str(P/'tracking_audit.jpg'),sheet)
print('complete',len(rows),fps,flush=True)
