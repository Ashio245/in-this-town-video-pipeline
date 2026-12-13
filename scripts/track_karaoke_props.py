"""Observe microphone endpoints, camera scale and source facial motion."""
from pathlib import Path
import json,cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'input/attached_2525';j=json.load(open(P/'motion.json'));rows=j['frames']
opt=vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(P/'face_landmarker.task')),running_mode=vision.RunningMode.IMAGE,num_faces=3,output_face_blendshapes=True)
c=cv2.VideoCapture(str(P/'source.mp4'));i=0
with vision.FaceLandmarker.create_from_options(opt) as det:
 while True:
  ok,fr=c.read()
  if not ok:break
  r=rows[i];pose=r['singer']['pose'];nose=np.array(pose[0][:2]);H,W=fr.shape[:2]
  gray=cv2.cvtColor(fr,cv2.COLOR_BGR2GRAY);edge=cv2.Canny(gray,45,100);mask=np.zeros_like(edge)
  x0=max(0,int((nose[0]-.45)*W));x1=min(W,int((nose[0]+.02)*W));y0=max(0,int((nose[1]+.035)*H));y1=min(H,int((nose[1]+.23)*H));mask[y0:y1,x0:x1]=edge[y0:y1,x0:x1]
  lines=cv2.HoughLinesP(mask,1,np.pi/180,threshold=13,minLineLength=18,maxLineGap=8);choices=[]
  if lines is not None:
   for x,y,xx,yy in lines.reshape(-1,4):
    if x>xx:x,y,xx,yy=xx,yy,x,y
    dx=xx-x;dy=yy-y
    if dx<18 or not -1.6<dy/dx<-.15:continue
    if xx/W>nose[0]-.015:continue
    # Prefer the long dark microphone below and left of the mouth.
    samples=np.array([gray[int(y+(yy-y)*u),int(x+(xx-x)*u)] for u in np.linspace(.1,.9,15)])
    if np.mean(samples)>95:continue
    choices.append((dx-(abs(xx/W-(nose[0]-.10))*100),[x/W,y/H,xx/W,yy/H]))
  r['mic']=max(choices,key=lambda a:a[0])[1] if choices else None
  rgb=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB);res=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb))
  r['faces']={}
  for name in ['singer','cream','friend']:
   pp=r[name]['pose'];px,py=pp[0][:2]
   opts=[(np.linalg.norm(np.array([p[1].x,p[1].y])-[px,py]),n) for n,p in enumerate(res.face_landmarks)]
   if opts:
    dist,n=min(opts)
    if dist<.18:
     bs={v.category_name:v.score for v in res.face_blendshapes[n]};r['faces'][name]={k:float(bs.get(k,0)) for k in ['jawOpen','mouthSmileLeft','mouthSmileRight','eyeBlinkLeft','eyeBlinkRight']}
  i+=1
  if i%200==0:print('props/faces',i,flush=True)
c.release()
# Missing observations retain their surrounding observed positions, with local
# median filtering to reject shelves/striped shirt edges mistaken for a mic.
good=[i for i,r in enumerate(rows) if r['mic']]
a=np.array([rows[i]['mic'] for i in good]);out=np.stack([np.interp(np.arange(len(rows)),good,a[:,k]) for k in range(4)],axis=1)
out=np.stack([np.median(out[max(0,i-3):min(len(out),i+4)],axis=0) for i in range(len(out))])
for i,r in enumerate(rows):r['mic']=out[i].tolist()
(P/'performance.json').write_text(json.dumps(j));print('complete',len(rows),'mic observed',len(good),flush=True)
