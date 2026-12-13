"""Freeze source observations and camera choreography for the karaoke remake."""
import json,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'input/attached_2525';O=ROOT/'output/attached_2525_roblox';O.mkdir(exist_ok=True)
j=json.load(open(P/'performance.json'));rows=j['frames'];fps=j['fps']
# Camera turns put these people beyond the frame. Preserve those absences;
# never substitute a different visible person into their performance.
cream_keys=[(11.8,.48),(12,.60),(12.5,.96),(13,1.18),(13.6,1.17),(14,1.02),(14.5,.85),(15,.62)]
friend_keys=[(10.8,-.35),(11,-.16),(11.5,.02),(12,.14),(12.5,.39),(13,.40),(14,.40),(14.5,.31),(15,.13),(15.5,-.18),(15.7,-.35)]
singer_a=json.loads(json.dumps(rows[round(11.5*fps)]['singer']));singer_b=json.loads(json.dumps(rows[round(15.8*fps)]['singer']))
for r in rows:
 t=r['t']
 if 12<t<15.8:
  u=(t-12)/3.8
  for field in ['pose','world']:r['singer'][field]=(np.array(singer_a[field])*(1-u)+np.array(singer_b[field])*u).tolist()
  target=float(np.interp(t,[12,12.5,13,14,14.7,15.1,15.5,15.8],[1.03,1.28,1.5,1.4,1.16,1.0,.82,.72]));dx=target-r['singer']['pose'][0][0]
  for pp in r['singer']['pose']:pp[0]+=dx
 if 12<=t<=15:
  pp=r['cream']['pose'];cx=float(np.interp(t,*zip(*cream_keys)));dx=cx-pp[0][0]
  for q in pp:q[0]+=dx
 if 10.8<=t<=15.7:
  pp=r['friend']['pose'];cx=float(np.interp(t,*zip(*friend_keys)));dx=cx-pp[0][0]
  for q in pp:q[0]+=dx
 r['visibility']={'singer':not 12.5<t<14.7,'cream':not(3.2<t<4.75 or 7.5<t<9.4),'friend':10.8<t<15.7}
 # Bind the actual visible grip to the observed black mic, preserving the
 # source hand's choice and every real microphone tilt.
 if r['visibility']['singer'] and t<40.8:
  line=np.array(r['mic']).reshape(2,2);grip=line[0]*.2+line[1]*.8;pp=r['singer']['pose'];side=min([15,16],key=lambda k:np.linalg.norm(np.array(pp[k][:2])-grip))
  if np.linalg.norm(np.array(pp[side][:2])-grip)<.18:pp[side][:2]=grip.tolist()
  r['mic_hand']=side
 else:r['mic_hand']=15
# Observe dark mouth area at the source lip landmarks. Tiny/side-on faces are
# too small for reliable blendshape inference; retain observed mouth changes.
cap=cv2.VideoCapture(str(P/'source.mp4'))
for r in rows:
 ok,fr=cap.read()
 if not ok:break
 gray=cv2.cvtColor(fr,cv2.COLOR_BGR2GRAY);H,W=gray.shape;r['mouth']={}
 for name in ['singer','cream','friend']:
  p=r[name]['pose'];x,y=np.mean(np.array([p[9][:2],p[10][:2]]),axis=0);rad=max(3,int(np.linalg.norm((np.array(p[7][:2])-np.array(p[8][:2]))*[W,H])*.3))
  xx=int(x*W);yy=int(y*H);patch=gray[max(0,yy-rad):min(H,yy+rad+1),max(0,xx-rad):min(W,xx+rad+1)]
  val=float(np.mean(patch<72)) if patch.size else 0;r['mouth'][name]=min(.8,max(.02,val*1.4))
for name in ['singer','cream','friend']:
 a=np.array([r['mouth'][name] for r in rows]);a=np.convolve(np.pad(a,(2,2),mode='edge'),[.1,.2,.4,.2,.1],mode='valid')
 for r,v in zip(rows,a):r['mouth'][name]=float(v)
# Root holds the complete observed choreography, not generic action names.
camkeys=[(0,1,0,0),(2.4,1,0,0),(3.3,1.75,-.8,-4.9),(4.25,2.1,-1,-7.2),(5.2,1.18,-.2,-1.2),(5.8,1,0,0),(6.5,1,0,0),(7.3,1.7,-.8,-4.8),(8.5,2.1,-1,-7.2),(9.2,2.05,-1,-6.8),(10,1,0,0),(10.7,1,.5,.1),(11.5,1,1.8,.1),(12,1,3.8,.1),(12.6,1,6.8,.1),(13.6,1,7.2,.1),(14,1,6.4,.1),(15,1,3.4,.1),(16,1,1.1,0),(18,1,.5,0),(20,1,.5,0),(24,1,.5,0),(27,1,.5,0),(30,1,.5,0),(34,1,.5,0),(38,1,.5,0),(42.78,1,.5,0)]
# The additional seated guest is visible only at the extreme left during the
# pan. His observed hand-at-face seated pose stays still while the camera moves.
for r in rows:
 t=r['t'];tx=float(np.interp(t,[k[0] for k in camkeys],[k[2] for k in camkeys]));x=-.90+tx/7.875
 p=[[x,.45,0,1] for _ in range(33)]
 for k,(xx,yy) in {0:(0,.45),2:(-.015,.435),5:(.015,.435),7:(.032,.44),8:(-.032,.44),9:(-.012,.466),10:(.012,.466),11:(.045,.515),12:(-.06,.515),13:(.11,.555),14:(-.05,.60),15:(.095,.49),16:(.015,.645),23:(-.04,.655),24:(.025,.655),25:(.135,.73),26:(-.005,.75),27:(.11,.85),28:(-.07,.86),31:(.14,.86),32:(-.03,.88)}.items():p[k]=[x+xx,yy,0,1]
 r['guest']={'pose':p,'world':[[0,0,0] for _ in range(33)]};r['visibility']['guest']=12.25<t<14.60
plan={'title':'Karaoke room — source movement remake','duration':42.771156,'source':'input/attached_2525/source.mp4','lazyScenes':True,'motion_capture':j,'camera_tracks':camkeys,'edge_arm_keys':[[42.30,[-.12,.16],[-.09,.18],[-.10,.10]],[42.40,[-.13,.24],[.04,.20],[.00,.11]],[42.55,[-.11,.26],[.20,.25],[.12,.15]],[42.77,[-.10,.26],[.21,.25],[.13,.15]]],'scenes':[{'start':0,'duration':42.771156,'environment':'story','cameraPosition':[0,7,30],'cameraTarget':[0,7,0],'background':'#b7c4cf','bgStrength':.65,'sunEnergy':1.2,'fillEnergy':1.1,'rimEnergy':120,'sfx':'none','actors':[{'id':'singer','color':'#20242b','pants':'#20242b','skin':'#c39a78','hair':'#191b20','hairStyle':'short','robloxHead':True,'shortSleeves':True,'face':'roblox_talk'},{'id':'cream','color':'#e6dfc8','pants':'#d3c9a8','skin':'#c29a7c','hair':'#6b4232','hairStyle':'short','robloxHead':True,'shortSleeves':True,'face':'roblox_chill'},{'id':'friend','color':'#575956','pants':'#d3dfdf','skin':'#b99777','hair':'#17191a','hairStyle':'short','robloxHead':True,'shortSleeves':True,'glasses':True,'face':'roblox_smile'}]}]}
plan['scenes'][0]['actors'].append({'id':'guest','color':'#202126','pants':'#93a8b7','skin':'#bd9477','hair':'#1a191b','hairStyle':'short','robloxHead':True,'shortSleeves':True,'face':'roblox_chill'})
(O/'scene_plan.json').write_text(json.dumps(plan))
# Flat face print, with a separately animated printed mouth.
im=Image.new('RGBA',(512,512));d=ImageDraw.Draw(im)
for x in [173,339]:d.ellipse((x-22,205,x+22,258),fill='#151a1c');d.line((x-29,171,x+26,168),fill='#1c2021',width=9)
im.save(O/'eyes.png');im=Image.new('RGBA',(256,128));ImageDraw.Draw(im).ellipse((4,4,252,124),fill='#242029');im.save(O/'mouth.png')
print('Frozen',len(rows),'frames')
