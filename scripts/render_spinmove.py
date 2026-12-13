"""Blender EEVEE remake driven by per-frame source observations, no motion loops."""
import sys,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import bpy
from mathutils import Vector,Matrix
import render_blender as rb
PLAN=json.loads(Path(sys.argv[sys.argv.index('--scene')+1]).read_text())
DATA=PLAN.get('motion_capture') or json.loads((ROOT/'input/fb_1aA3TfUCfX/motion_corrected.json').read_text());ROWS=DATA['frames'];FPS=DATA['fps']
orig_make=rb.SceneBuilder.make_actor

def make(self,spec,col):
 if spec.get('id')!='daryl':return orig_make(self,spec,col)
 a=orig_make(self,spec,col);head=a['head'];head.parent=None
 def hide(o):
  if o==head:return
  o.hide_render=True
  for c in o.children:hide(c)
 for c in a['root'].children:hide(c)
 a['capture']={};a['capture']['head']=head
 for n in range(9):
  tuft=self.box('wavy-fringe',[.28,.24,.30],'#1a1718',(-.55+n*.14,.58+(n%3)*.045,.40),head,col,bevel=.07)
  rb.set_three_rot(tuft,0,.1,(n%3-1)*.2)
 a['face_mesh']=next(c for c in head.children if c.name.startswith('face'));a['face_mats']=[self.assets.get_face_mat('roblox_chill'),self.assets.get_face_mat('roblox_smile')]
 for name,w,color in [('neck',.42,'#bf906f'),('torso',1.45,'#606b8a'),('upperL',.52,'#606b8a'),('upperR',.52,'#606b8a'),('foreL',.42,'#bf906f'),('foreR',.42,'#bf906f'),('thighL',.65,'#171a20'),('thighR',.65,'#171a20'),('calfL',.62,'#171a20'),('calfR',.62,'#171a20'),('shoeL',.69,'#25272e'),('shoeR',.69,'#25272e')]:
  a['capture'][name]=self.box(name,[w,1,.73 if name=='torso' else w],color,col=col,bevel=.055)
 for side in ['L','R']:
  sh=a['capture']['shoe'+side]
  self.box('white-sole',[.72,.12,1.03],'#ece9dc',(0,-.35,0),sh,col,bevel=.025)
  self.box('toe-cap',[.66,.2,.33],'#e6e5df',(0,-.16,.42),sh,col,bevel=.03)
  for y in [-.13,0,.13]:self.box('lace',[.48,.045,.05],'#eee9df',(0,y,.40),sh,col,bevel=.01)
 # Small pink front patch and large back panel, recognizable from the source.
 torso=a['capture']['torso']
 self.box('pink-chest-patch',[.29,.15,.035],'#e8afce',(.38,.2,.39),torso,col,bevel=.01)
 self.box('pink-back-art',[1.04,.7,.03],'#dfaacd',(0,.02,-.39),torso,col,bevel=.01)
 for x in [-.3,0,.3]:self.box('back-art-line',[.06,.65,.02],'#967599',(x,.02,-.412),torso,col,bevel=.01)
 # House front and spectators. Background shifts match the handheld source pan.
 stage=self.empty('source-house',(0,-1.8,-5),col=col);a['stage']=stage
 def box(n,size,c,pos):return self.box(n,size,c,pos,stage,col,bevel=.025)
 self.box('paved-courtyard',[60,.22,70],'#8d9292',(0,-.18,-1),col=col,bevel=.02)
 box('roof-edge',[40,.3,1],'#3e7865',(0,13,-5))
 box('roof-red-trim',[40,.08,1],'#8b595b',(0,12.7,-4.9))
 box('teal-house',[40,16,.35],'#87b7b2',(0,7,-6))
 for x in [-6,-2,2,6]:
  box('burgundy-curtain',[3.5,5.8,.2],'#6e294a',(x,8,-5.73))
  box('green-window',[3.5,3.8,.2],'#245a45',(x,5.8,-5.52))
  for dx in [-1.9,1.9]:box('maroon-frame',[.14,8,.3],'#854c59',(x+dx,7,-5.3))
  for dx in [-1.6,-1.1,-.55,0,.55,1.1,1.6]:box('iron-grille',[.055,8,.08],'#5a6662',(x+dx,7,-5.1))
  for yy in [3.5,5,6.5,8,10.6]:box('iron-crossbar',[3.6,.055,.08],'#5a6662',(x,yy,-5.1))
 for mx,my in [(-7.6,6.5),(-7.7,7.8),(-7.5,9.1)]:
  meter=self.cylinder('electric-meter',.30,.30,.15,'#d0c7a2',(mx,my,-4.52),stage,col,20)
  rb.set_three_rot(meter,math.pi/2,0,0)
  box('meter-dark-center',[.27,.17,.07],'#556b65',(mx,my,-4.39))
 for x in [-8,3.8,8]:box('blue-column',[.34,12,.6],'#58bed7',(x,6,-4.9))
 for x in [-12,-15]:
  box('white-pillars',[.5,12,.6],'#d9d9cc',(x,6,-4.6))
  box('pink-pipe',[.17,10,.2],'#d76bb7',(x+.28,6,-4.1))
 box('raised-spectator-porch',[8,.6,3.2],'#a8aca4',(-11,2.5,-4))
 box('dark-open-window',[6,5,.25],'#192322',(-12,7,-5.5))
 box('house-step',[26,.5,1.7],'#b7bcb2',(0,1.8,-4.9))
 for x in [-5.5,-4.5,-3.5,-2.5,-1.5,-.5,.5,1.5]:box('wood-baluster',[.22,1.2,.25],'#8f653e',(x,2.7,-4.8))
 box('balustrade',[8.4,.2,.3],'#705139',(-2,3.35,-4.8))
 # Stacked blue refill water containers with necks and ring seams.
 for x,y,z in [(1.0,.9,-3.4),(2,.9,-3.3),(3,.9,-3.7),(1.6,1,-4.3),(2.6,1,-4.5)]:
  jug=self.empty('jug-assembly',(x,y+1.8,z),stage,col)
  self.cylinder('blue-water-jug',.45,.43,1.4,'#2550bd',(0,0,0),jug,col,16)
  for yy in [-.5,0,.5]:self.cylinder('jug-ring',.47,.47,.08,'#3c64ce',(0,yy,0),jug,col,16)
  self.cylinder('jug-neck',.17,.2,.35,'#2751a7',(0,.85,0),jug,col,12)
 box('white-banner',[3.2,2,.08],'#dddccd',(1.4,6.9,-4.9))
 for x in [-1,-.55,0,.55,1]:box('banner-blue-mark',[.12,.7,.02],'#4b98b5',(1.4+x,7.1,-4.82))
 a['spectators']=[]
 for ident,pos,c,pants in [('phone',[-10,1,-3.6],'#eeeee6','#233b56'),('seated',[-13,.4,-3],'#287fe0','#7d765b'),('child',[-15,.4,-3],'#dcb333','#59483c')]:
  sp=dict(id=ident,position=pos,robloxHead=True,color=c,pants=pants,skin='#be906c',hair='#1d1b1c',hairStyle='short',face='roblox_smile',shortSleeves=True,glasses=ident=='phone',danceShorts=True,scale=.82,animation='idle')
  ob=orig_make(self,sp,col);ob['root'].location=rb.t2b(pos[0],pos[1]+1.8,pos[2]);ob['root'].parent=stage;a['spectators'].append(ob)
  if ident in ['seated','child']:
   for side in ['leftLeg','rightLeg']:
    for obb in ob[side].children:obb.hide_render=True
   for xx in [-.40,.40]:
    self.box('sitting-shorts',[.63,.62,.94],pants,(xx,1.66,.3),ob['root'],col)
    self.box('sitting-shin',[.43,1.05,.44],'#be906c',(xx,.91,.7),ob['root'],col)
    self.box('sitting-sandal',[.54,.14,.78],'#556944',(xx,.33,.8),ob['root'],col)
   self.box('plastic-chair-seat',[1.9,.14,1.8],'#b3b293',(0,1.34,0),ob['root'],col)
   for xx in [-.8,.8]:
    for zz in [-.65,.65]:self.box('chair-leg',[.12,1.35,.12],'#abae8f',(xx,.62,zz),ob['root'],col)
   if ident=='seated':self.box('yellow-shirt-art',[.7,.7,.04],'#e9bf45',(0,3.0,.42),ob['root'],col)
  if ident=='phone':
   rb.set_three_rot(ob['rightArm'],-2.3,0,.1)
   self.box('spectator-phone',[.25,.43,.1],'#242536',(0,-1.45,.3),ob['rightArm'],col)
 return a

orig_anim=rb.animate_actor

def animate(a,idx,t,*args):
 if 'capture' not in a:return orig_anim(a,idx,t,*args)
 f=max(0,min(len(ROWS)-1,t*FPS));i=int(f);u=f-i;j=min(i+1,len(ROWS)-1)
 p=[[x+(y-x)*u for x,y in zip(pa,pb)] for pa,pb in zip(ROWS[i]['pose'],ROWS[j]['pose'])]
 w=[[x+(y-x)*u for x,y in zip(pa,pb)] for pa,pb in zip(ROWS[i]['world'],ROWS[j]['world'])]
 theta=math.atan2(9,30);sn=math.sin(theta);cs=math.cos(theta)
 # Recover translation on a real ground plane; retain the observed hop height.
 lo=max(0,i-7);hi=min(len(ROWS),i+8)
 ground=max(ROWS[n]['pose'][k][1] for n in range(lo,hi) for k in [27,28,29,30,31,32])
 qg=(1-ground)*14;depth=(.1-7-cs*(qg-7))/sn
 def pt(k):
  q=(1-p[k][1])*14;d=depth-w[k][2]*1.5
  return rb.t2b_vec(((p[k][0]-.5)*7.875,7+cs*(q-7)+sn*d,-sn*(q-7)+cs*d))
 v={k:pt(k) for k in range(33)};rig=a['capture']
 # Both soles are planted during the long split lunge. Recover their separate
 # floor depths from projection rather than suspending the far foot in air.
 if 18.65<t<19.8:
  blend=min(1,(t-18.65)/.15,(19.8-t)/.15)
  for k in [27,28,29,30,31,32]:
   q=(1-p[k][1])*14;yy=.25 if k in [27,28] else .12
   d=(yy-7-cs*(q-7))/sn
   grounded=rb.t2b_vec(((p[k][0]-.5)*7.875,yy,-sn*(q-7)+cs*d))
   v[k]=v[k].lerp(grounded,blend)

 def seg(name,start,end,width=None):
  ob=rig[name];d=end-start;ob.location=(start+end)/2;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=d.to_track_quat('Z','Y');ob.scale.z=max(.1,d.length)
 for side,s,e,h,k,ank,foot in [('L',11,13,15,25,27,31),('R',12,14,16,26,28,32)]:
  seg('upper'+side,v[s],v[e]);seg('fore'+side,v[e],v[h])
  hip=23 if side=='L' else 24
  seg('thigh'+side,v[hip],v[k]);seg('calf'+side,v[k],v[ank])
  shoe=rig['shoe'+side];shoe.location=v[ank]+(v[foot]-v[ank])*.45;shoe.scale.z=.65
  # Shoe forward direction follows the source heel-to-toe path.
  fw=v[foot]-v[ank];fw.z=0
  if fw.length>.02:shoe.rotation_mode='QUATERNION';shoe.rotation_quaternion=fw.to_track_quat('-Y','Z')
 sh=(v[11]+v[12])/2;hip=(v[23]+v[24])/2;up=(sh-hip).normalized();right=(v[11]-v[12]).normalized()
 front=right.cross(up).normalized();right=up.cross(front).normalized()
 mat=Matrix(((right.x,-front.x,up.x),(right.y,-front.y,up.y),(right.z,-front.z,up.z)))
 top=(v[7]+v[8])/2-up*.4
 torso=rig['torso'];torso.location=(top+hip)/2;torso.rotation_mode='QUATERNION';torso.rotation_quaternion=mat.to_quaternion();torso.scale=(max(.55,(v[11]-v[12]).length/1.45),1,(top-hip).length)
 a['face_mesh'].data.materials.clear();a['face_mesh'].data.materials.append(a['face_mats'][int(t>21.7)])
 head=rig['head'];head.location=(v[7]+v[8])/2+rb.t2b_vec((0,.12,0));head.rotation_mode='QUATERNION'
 # Ears give the real head turn independently of the shoulders.
 hr=(v[7]-v[8]).normalized();hf=hr.cross(up).normalized();hr=up.cross(hf).normalized()
 hm=Matrix(((hr.x,-hf.x,up.x),(hr.y,-hf.y,up.y),(hr.z,-hf.z,up.z)))
 head.rotation_quaternion=hm.to_quaternion();head.scale=(.77,.77,.77)
 seg('neck',sh,head.location-up*.45)
 # Recreate the hand-held camera's alternating view along the house.
 keys=[(0,0),(1,0),(2,3),(3,9),(4,10),(5,7),(5.5,0),(7,0),(8,7),(9,8),(10,0),(15,0),(16,-1),(17,-1),(18,5),(19,10),(21,9),(22,6),(23,0),(25,0)]
 for (ta,xa),(tb,xb) in zip(keys,keys[1:]):
  if ta<=t<=tb:a['stage'].location.x=xa+(xb-xa)*(t-ta)/(tb-ta);break

orig_setup=rb.setup_world_and_lights
def setup():
 out=orig_setup();sc=bpy.context.scene;sc.eevee.use_raytracing=False;sc.compositing_node_group=None;out[0].data.type='ORTHO';out[0].data.ortho_scale=14;out[0].data.dof.use_dof=False
 return out
rb.SceneBuilder.make_actor=make;rb.animate_actor=animate;rb.setup_world_and_lights=setup
rb.main()
