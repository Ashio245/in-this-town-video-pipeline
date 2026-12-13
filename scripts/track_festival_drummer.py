"""Extract source joint paths and red mallet observations; no synthesized beat loops."""
import json
from pathlib import Path
import cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision
P=Path(__file__).resolve().parents[1]/'input/fb_1LSrtN2BUn'
cap=cv2.VideoCapture(str(P/'source.mp4'));fps=cap.get(cv2.CAP_PROP_FPS)
opt=vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(P/'pose_landmarker_full.task')),running_mode=vision.RunningMode.VIDEO,num_poses=3,min_pose_detection_confidence=.35,min_tracking_confidence=.35)
rows=[]
with vision.PoseLandmarker.create_from_options(opt) as det:
 i=0
 while True:
  ok,fr=cap.read()
  if not ok:break
  # Source is 1440x2560; downsizing preserves complete body and foreground.
  fr=cv2.resize(fr,(432,768));rgb=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB)
  result=det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb),round(i/fps*1000))
  candidates=[p for p in result.pose_landmarks if p[0].x<.65 and p[0].y<.4]
  pose=min(candidates,key=lambda p:(p[0].x-.3)**2+(p[0].y-.19)**2) if candidates else None
  hsv=cv2.cvtColor(fr,cv2.COLOR_BGR2HSV)
  b,g,r=cv2.split(fr.astype('float32'))
  mask=((r>g*1.55)&(r>b*1.25)&(b>g*.85)&(r>110)).astype('uint8')
  mask[:20]=0;mask[470:]=0;mask[:,:210]=0
  n,l,stats,cent=cv2.connectedComponentsWithStats(mask)
  choices=[j for j in range(1,n) if stats[j,4]>=5]
  tip=cent[max(choices,key=lambda j:stats[j,4])].tolist() if choices else None
  rows.append({'t':i/fps,'pose':[[p.x,p.y,p.z,p.visibility] for p in pose] if pose else None,'mallet':[tip[0]/432,tip[1]/768] if tip else None})
  i+=1
cap.release()
(P/'motion_raw.json').write_text(json.dumps({'fps':fps,'frames':rows}))
print('frames',len(rows),'pose',sum(r['pose'] is not None for r in rows),'mallet',sum(r['mallet'] is not None for r in rows))
# Interpolate occlusions only between observed samples, retain actual stroke timing.
for name in ['pose','mallet']:
 good=[i for i,r in enumerate(rows) if r[name] is not None]
 vals=np.array([rows[i][name] for i in good]);flat=vals.reshape(len(good),-1)
 out=np.stack([np.interp(np.arange(len(rows)),good,flat[:,k]) for k in range(flat.shape[1])],axis=1).reshape((len(rows),)+vals.shape[1:])
 for i,r in enumerate(rows):r[name]=out[i].tolist()
# Reject isolated foreground-to-bystander identity swaps, not genuine rapid wrist strikes.
for i in range(1,len(rows)-1):
 prev=np.array(rows[i-1]['pose'][0][:2]);cur=np.array(rows[i]['pose'][0][:2]);nxt=np.array(rows[i+1]['pose'][0][:2])
 if np.linalg.norm(cur-prev)>.2 and np.linalg.norm(cur-nxt)>.2 and np.linalg.norm(prev-nxt)<.12:
  rows[i]['pose']=((np.array(rows[i-1]['pose'])+np.array(rows[i+1]['pose']))/2).tolist()
(P/'motion.json').write_text(json.dumps({'fps':fps,'frames':rows}))
# Overlay actual extraction for audit, not final video.
cap=cv2.VideoCapture(str(P/'source.mp4'));tiles=[]
for t in [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14]:
 cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,fr=cap.read()
 if not ok:continue
 fr=cv2.resize(fr,(216,384));r=rows[min(len(rows)-1,round(t*fps))]
 for a,b in [(11,13),(13,15),(12,14),(14,16),(11,12),(11,23),(12,24)]:
  p,q=r['pose'][a],r['pose'][b];cv2.line(fr,(int(p[0]*216),int(p[1]*384)),(int(q[0]*216),int(q[1]*384)),(0,255,255),2)
 x,y=r['mallet'];cv2.circle(fr,(int(x*216),int(y*384)),7,(0,255,0),2)
 cv2.putText(fr,str(t),(8,25),cv2.FONT_HERSHEY_SIMPLEX,.7,(255,255,255),2);tiles.append(fr)
sheet=np.zeros((384*3,216*5,3),dtype=np.uint8)
for i,im in enumerate(tiles):sheet[(i//5)*384:(i//5+1)*384,(i%5)*216:(i%5+1)*216]=im
cv2.imwrite(str(P/'tracking_audit.jpg'),sheet)
