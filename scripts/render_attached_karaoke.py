"""EEVEE blocky reconstruction of the uploaded clip, driven by source observations."""
import sys,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import bpy
from mathutils import Vector,Matrix
import render_blender as rb
PLAN=json.loads(Path(sys.argv[sys.argv.index('--scene')+1]).read_text());DATA=PLAN['motion_capture'];ROWS=DATA['frames'];FPS=DATA['fps'];O=ROOT/'output/attached_2525_roblox'
def camera_values(t):
 keys=PLAN['camera_tracks'];ka,kb=keys[0],keys[-1]
 for x,y in zip(keys,keys[1:]):
  if x[0]<=t<=y[0]:ka,kb=x,y;break
 f=(t-ka[0])/max(.001,kb[0]-ka[0]);return [ka[k]+(kb[k]-ka[k])*f for k in [1,2,3]]

orig_make=rb.SceneBuilder.make_actor

def make(self,spec,col):
 a=orig_make(self,spec,col);name=spec['id'];head=a['head'];head.parent=None
 def hide(ob):
  if ob==head:return
  ob.hide_render=True
  for c in ob.children:hide(c)
 for c in a['root'].children:hide(c)
 rig={'head':head};a['rig']=rig;a['name']=name
 face=next(c for c in head.children if c.name.startswith('face'));face.data=face.data.copy();face.data.materials.clear();face.data.materials.append(self.assets.get_tex_mat(str(O/'eyes.png'),transparent=True,unlit=True))
 rig['mouth']=self.plane('printed-mouth',.30,.10,self.assets.get_tex_mat(str(O/'mouth.png'),transparent=True,unlit=True),(0,-.25,.716),head,col,cast=False)
 colors={k:spec['color'] for k in ['torso','upperL','upperR']};colors.update({k:spec['skin'] for k in ['foreL','foreR','neck']});colors.update({k:spec['pants'] for k in ['thighL','thighR','calfL','calfR']})
 if name in ['friend','guest']:colors['calfL']=colors['calfR']=spec['skin']
 for n,c in colors.items():
  width=1.45 if n=='torso' else (.5 if 'thigh' in n or 'calf' in n else .38)
  rig[n]=self.box(n,[width,1,.72 if n=='torso' else width],c,col=col,bevel=.04)
 if name=='singer':
  for n in ['torso','upperL','upperR']:
   width=1.46 if n=='torso' else .39;depth=.367 if n=='torso' else .197
   for y in [-.44,-.34,-.24,-.14,-.04,.06,.16,.26,.36,.46]:
    for z in [-depth,depth]:self.box('cream-shirt-stripe',[width,.032,.018],'#dddccf',(0,y,z),rig[n],col,bevel=.003)
 if name=='cream':
  self.box('small-maroon-shirt-emblem',[.30,.18,.025],'#9b5a55',(.33,.18,.37),rig['torso'],col,bevel=.02)
  self.box('dark-mask-under-chin',[1.05,.19,.48],'#28282a',(0,-.59,.05),head,col,bevel=.05)
 if name=='friend':self.box('shirt-art',[.8,.55,.025],'#aaa78d',(0,.02,.37),rig['torso'],col,bevel=.01)
 for k in range(7):
  tuft=self.box('source-fringe',[.27,.20,.28],spec['hair'],(-.48+k*.16,.61+(k%3)*.025,.4),head,col,bevel=.06);rb.set_three_rot(tuft,0,0,(k%3-1)*.12)
 a['parts']=list(rig.values())
 if name=='singer':
  rig['microphone']=self.cylinder('black-microphone',.07,.06,1,'#171c23',col=col,sides=16)
  rig['mic-head']=self.cylinder('microphone-mesh-head',.10,.09,.20,'#3b3c42',col=col,sides=16)
 elif name=='cream':
  rig['cup']=self.empty('dark-drink-cup',col=col)
  self.cylinder('cup-body',.12,.10,.30,'#493a32',(0,0,0),rig['cup'],col,16)
  self.cylinder('cup-rim',.125,.125,.035,'#b5a38a',(0,.15,0),rig['cup'],col,16)
  rig['snack']=self.box('small-handheld-snack',[.16,.12,.10],'#d6ad75',col=col,bevel=.025)
 elif name in ['friend','guest']:
  if name=='friend':rig['phone']=self.box('held-phone',[.21,.37,.045],'#252930',col=col,bevel=.018)
  for n in ['shoeL','shoeR']:rig[n]=self.box('dark-clog',[.43,.19,.63],'#29322f',col=col,bevel=.06)
 # All dynamic parts are independent; visibility must include detached head.
 if name=='singer':
  rig['edge-red-upper']=self.box('entering-red-sleeve',[.72,1,.72],'#d83537',col=col,bevel=.08)
  rig['edge-red-fore']=self.box('entering-red-forearm',[.35,1,.35],'#c49b7b',col=col,bevel=.05)
 if name=='guest':
  rig['guest-seat']=self.box('edge-guest-chair-seat',[1.5,.20,.95],'#292c31',col=col,bevel=.06)
  rig['guest-chair-pole']=self.cylinder('edge-guest-chair-pole',.12,.12,2.5,'#a3adb2',col=col,sides=12)
 a['dynamic']=list(rig.values())
 if name=='singer':
  stage=self.empty('blue-karaoke-room',col=col);a['stage']=stage;a['beige']=[]
  def box(n,size,c,pos,bevel=.03):return self.box(n,size,c,pos,stage,col,bevel=bevel)
  box('blue-wall',[30,10,.3],'#2463ca',(0,6.7,-5))
  box('gray-ceiling',[30,4,.25],'#b4bec7',(0,13.3,-5))
  box('ceiling-blue-border',[30,.15,.6],'#16499c',(0,11.25,-4.7))
  box('white-side-wall',[5,12,.25],'#d6dfdf',(6,7,-4.6))
  box('gray-curtain',[4,8,.3],'#606574',(-5.0,7,-4.6))
  for x in [-6.9,-6.5,-6.1,-5.7,-5.3,-4.9,-4.5,-4.1,-3.7,-3.3]:box('curtain-fold',[.08,8,.08],'#747b89',(x,7,-4.36))
  box('tile-floor',[40,5,.4],'#e1e3df',(0,1.8,-5))
  for xx in range(-15,16,2):box('floor-grout',[.018,5,.02],'#b5bcbf',(xx,1.8,-4.75))
  for yy in [0,1,2,3,4]:box('floor-joint',[40,.015,.02],'#b5bcbf',(0,yy,-4.74))
  # Camera-facing ceiling fixture geometry preserves the distinctive hexagons.
  glow=self.assets.get_std_mat('#efffff',unlit=True,emission_strength=3)
  for cx,cy in [(-3.6,13.0),(-.8,13.0),(2,13.0),(-2.2,14.5),(.6,14.5)]:
   pts=[(cx+1.36*math.cos(math.pi/3*k),cy+.80*math.sin(math.pi/3*k),-4.5) for k in range(6)]
   for aa,bb in zip(pts,pts[1:]+pts[:1]):
    ob=self.box('white-hex-ceiling-light',[.045,1,.045],glow,col=col,bevel=.015);ob.parent=stage;va=rb.t2b_vec(aa);vb=rb.t2b_vec(bb);ob.location=(va+vb)/2;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=(vb-va).to_track_quat('Z','Y');ob.scale.z=(vb-va).length
  for sx,sy in [(-2.55,8.8),(3.45,8.8)]:
   box('white-shelf-back',[.64,2.45,.15],'#e5e4d9',(sx,sy,-4.35))
   for yy in [-1.22,-.43,.40,1.22]:box('shelf-board',[.79,.08,.43],'#eeeee6',(sx,sy+yy,-4.1))
   for xx,yy in [(-.16,-.95),(.14,-.93),(-.17,-.13),(.17,-.10),(-.13,.69),(.17,.68)]:
    self.cylinder('shelf-collectible',.08,.10,.22,'#8f8c79',(sx+xx,sy+yy,-4.03),stage,col,12)
  # Barber-style chair and mirror at the far left, revealed by the source pan.
  box('mirror-frame',[2.1,5.7,.18],'#333d49',(-9.6,7.4,-4.4),.12)
  box('mirror',[1.8,5.35,.06],'#a9beca',(-9.6,7.4,-4.27),.10)
  box('barber-chair-back',[1.6,2.0,.45],'#34383c',(-6.7,5.5,-.5),.10)
  box('barber-chair-seat',[1.7,.35,1.2],'#303438',(-6.7,4.2,.1),.10)
  self.cylinder('chair-pedestal',.14,.2,2.4,'#9ca3a8',(-6.7,2.8,.1),stage,col,16)
  self.cylinder('chair-round-base',.95,.95,.15,'#6e757c',(-6.7,1.6,.1),stage,col,24)
  box('dark-sofa-back',[9.5,1.3,1.0],'#454b50',(1.1,4.5,3),.16)
  box('coffee-table',[3.1,1.55,2],'#35383c',(-2.7,3.65,4),.10)
  box('table-top',[3.3,.13,2.1],'#55504a',(-2.7,4.45,4),.04)
  # Source table: red-labelled soft drink, water bottle, white cup, snack plate.
  for x,color,h,r in [(-2.75,'#562d26',1.35,.20),(-3.55,'#b0d8e6',1.2,.15)]:
   g=self.empty('table-bottle',(x,4.45+h/2,4.4),stage,col)
   self.cylinder('bottle-body',r,r,h,color,(0,0,0),g,col,16)
   self.cylinder('bottle-shoulder',r*.45,r,.18,color,(0,h/2+.06,0),g,col,16)
   self.cylinder('bottle-cap',r*.48,r*.48,.12,'#dc5356' if x==-2.75 else '#478bc0',(0,h/2+.20,0),g,col,12)
   self.cylinder('plain-bottle-label',r*1.015,r*1.015,.40,'#db4849' if x==-2.75 else '#e0e8e7',(0,-.02,0),g,col,16)
  self.cylinder('white-table-cup',.17,.14,.35,'#e8e3d7',(-3.15,4.66,4.8),stage,col,16)
  box('snack-plate',[.9,.06,.4],'#e1d9c5',(-1.85,4.55,4.6),.04)
  for x in [-2.1,-1.9,-1.7]:box('plate-snacks',[.15,.12,.17],'#caa16c',(x,4.63,4.6),.025)
  # Upholstered foreground sofa, reproducing the intentional large occlusion.
  for n,size,pos,angle in [('large-near-seat',[12,5.0,2.2],(0,1.5,7.5),-.12),('beige-cushion-left',[4.4,1.25,1.4],(-1,3.2,7.7),-.18),('beige-cushion-right',[4.0,1.2,1.5],(2.4,3.5,7.8),.12),('high-sofa-arm',[2.6,9.4,2.1],(4.0,4.0,7.6),-.12)]:
   ob=box(n,size,'#aa9476',pos,.22);rb.set_three_rot(ob,0,0,angle);a['beige'].append(ob)
 return a

orig_anim=rb.animate_actor

def animate(a,idx,t,*args):
 if 'rig' not in a:return orig_anim(a,idx,t,*args)
 f=max(0,min(len(ROWS)-1,t*FPS));i=int(f);u=f-i;j=min(i+1,len(ROWS)-1);name=a['name'];r=ROWS[i]
 def vec(field):return [[x+(y-x)*u for x,y in zip(pa,pb)] for pa,pb in zip(ROWS[i][name][field],ROWS[j][name][field])]
 p=vec('pose');w=vec('world');rig=a['rig'];visible=r['visibility'][name]
 def show(ob,on):
  if ob.type=='MESH':ob.hide_render=not on
  for c in ob.children:show(c,on)
 for ob in a['dynamic']:show(ob,visible)
 if name=='singer':
  for n in ['thighL','thighR','calfL','calfR']:rig[n].hide_render=True
 if name=='singer' and t>41.2:
  rig['microphone'].hide_render=True;rig['mic-head'].hide_render=True
 ps=[Vector((q[0]*7.875,-q[1]*14)) for q in p];wa=[Vector(q) for q in w]
 worldtorso=((wa[11]+wa[12]-wa[23]-wa[24])/2).length;screen=((ps[11]+ps[12]-ps[23]-ps[24])/2).length
 unit={'singer':3.4,'cream':3.3,'friend':4.0,'guest':4.0}[name]*camera_values(t)[0];depth={'singer':0,'cream':-.3,'friend':.2,'guest':.3}[name]
 def point(k):return rb.t2b_vec(((p[k][0]-.5)*7.875,(1-p[k][1])*14,depth-w[k][2]*unit*.6))
 v={k:point(k) for k in range(33)};width=unit/4
 if name=='singer':
  # Hips are behind the sofa throughout the source. Reconstruct the fixed
  # seat instead of allowing unobserved inferred hips to fly across frame.
  sx=(p[11][0]+p[12][0])/2;sy=(p[11][1]+p[12][1])/2
  hx=sx+.045 if t<40.6 else .69;hy=sy+.14 if t<40.6 else .665
  for k,side in [(23,-1),(24,1)]:v[k]=rb.t2b_vec(((hx-.5)*7.875+side*.17*width,(1-hy)*14,depth))
 if name=='cream' and t>41.8:
  sh=(v[11]+v[12])/2
  for k,side in [(23,-1),(24,1)]:v[k]=sh+Vector((side*.22*width,0,-2.1*width))
  for hip,knee,ank in [(23,25,27),(24,26,28)]:
   v[knee]=v[hip]+Vector((0,0,-1.0*width));v[ank]=v[knee]+Vector((0,0,-1.0*width))
 if name=='guest':
  seat=(v[23]+v[24])/2+Vector((0,0,-.16));rig['guest-seat'].location=seat;rig['guest-chair-pole'].location=seat+Vector((0,0,-1.3))


 def seg(n,start,end):
  ob=rig[n];d=end-start;ob.location=(start+end)/2;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=d.to_track_quat('Z','Y');ob.scale=(width,width,max(.05,d.length))
 for side,s,e,h,hip,knee,ank in [('L',11,13,15,23,25,27),('R',12,14,16,24,26,28)]:
  seg('upper'+side,v[s],v[e]);seg('fore'+side,v[e],v[h]);seg('thigh'+side,v[hip],v[knee]);seg('calf'+side,v[knee],v[ank])
  if name in ['friend','guest']:
   sh=rig['shoe'+side];sh.location=v[ank];sh.scale=(width,width,width)
 shoulder=(v[11]+v[12])/2;hip=(v[23]+v[24])/2;hip.y=shoulder.y;up=(shoulder-hip).normalized();right=(v[11]-v[12]).normalized();front=right.cross(up).normalized();right=up.cross(front).normalized()
 mat=Matrix(((right.x,-front.x,up.x),(right.y,-front.y,up.y),(right.z,-front.z,up.z)))
 head=rig['head'];hscale=max(.4,min(1.2,unit*.18));head.location=(v[7]+v[8])/2+up*.12*width;head.rotation_mode='QUATERNION'
 # Source screen-space eye/lip alignment supplies roll. Ear/nose offset
 # supplies yaw without allowing monocular depth noise to flip a face away.
 eye=(ps[2]+ps[5])/2;lip=(ps[9]+ps[10])/2;hu=(eye-lip).normalized();hup=Vector((hu.x,0,hu.y));rr=Vector((hu.y,0,-hu.x));off=v[0]-(v[7]+v[8])/2
 yaw=max(-1.20,min(1.20,off.dot(rr)/max(.18,hscale*.70)))
 yaw=0 if name=='singer' and t>40.8 else yaw
 hf=rr*math.sin(yaw)+Vector((0,-1,0))*math.cos(yaw);hr=hup.cross(hf).normalized();hm=Matrix(((hr.x,-hf.x,hup.x),(hr.y,-hf.y,hup.y),(hr.z,-hf.z,hup.z)));head.rotation_quaternion=hm.to_quaternion();head.scale=(hscale,hscale,hscale)
 top=head.location-up*hscale*.55;torso=rig['torso'];torso.location=(top+hip)/2;torso.rotation_mode='QUATERNION';torso.rotation_quaternion=mat.to_quaternion();torso.scale=(max(.25,(v[11]-v[12]).length/1.45),width,max(.1,(top-hip).length));seg('neck',shoulder,top)
 rig['mouth'].scale.y=1 # plane local vertical is Blender Z
 mouth=r['mouth'].get(name,.15);rig['mouth'].scale.z=.10*((.60+mouth*2) if name=='singer' else (.22+mouth*.25))
 if name=='singer':
  line=r['mic'];hand=v[r['mic_hand']];z=-hand.y+.04
  aa=rb.t2b_vec(((line[0]-.5)*7.875,(1-line[1])*14,z));bb=rb.t2b_vec(((line[2]-.5)*7.875,(1-line[3])*14,z));d=bb-aa
  ob=rig['microphone'];ob.location=(aa+bb)/2;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=d.to_track_quat('Z','Y');ob.scale=(width,width,d.length)
  ob=rig['mic-head'];ob.location=bb;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=d.to_track_quat('Z','Y');ob.scale=(width,width,width)
  # Literal source-observed arm entering the near left edge in the last .4s.
  edge=PLAN['edge_arm_keys'];visible_edge=t>=42.33
  for n in ['edge-red-upper','edge-red-fore']:rig[n].hide_render=not visible_edge
  if visible_edge:
   ka,kb=edge[0],edge[-1]
   for aa,bb in zip(edge,edge[1:]):
    if aa[0]<=t<=bb[0]:ka,kb=aa,bb;break
   eu=max(0,min(1,(t-ka[0])/(kb[0]-ka[0])));ep=[]
   for aa,bb in zip(ka[1:],kb[1:]):
    xy=[aa[k]+(bb[k]-aa[k])*eu for k in [0,1]];ep.append(rb.t2b_vec(((xy[0]-.5)*7.875,(1-xy[1])*14,11)))
   for n,aa,bb in [('edge-red-upper',ep[0],ep[1]),('edge-red-fore',ep[1],ep[2])]:
    ob=rig[n];dd=bb-aa;ob.location=(aa+bb)/2;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=dd.to_track_quat('Z','Y');ob.scale=(1,1,dd.length)
  keys=PLAN['camera_tracks'];ka,kb=keys[0],keys[-1]
  for x,y in zip(keys,keys[1:]):
   if x[0]<=t<=y[0]:ka,kb=x,y;break
  f=(t-ka[0])/max(.001,kb[0]-ka[0]);sc,tx,ty=[ka[k]+(kb[k]-ka[k])*f for k in [1,2,3]];a['stage'].scale=(sc,sc,sc);a['stage'].location=rb.t2b(tx,ty,0)
  for ob in a['beige']:ob.hide_render=sc>1.55
 elif name=='cream':
  rig['cup'].location=v[15]+rb.t2b_vec((0,.05*width,.05));rig['cup'].scale=(width,width,width);rig['snack'].location=v[16];rig['snack'].scale=(width,width,width)
 elif name=='friend':
  phonehand=max([15,16],key=lambda k:p[k][0]);rig['phone'].location=v[phonehand]+rb.t2b_vec((0,.15*width,.15));rig['phone'].scale=(width,width,width)

orig_setup=rb.setup_world_and_lights
def setup():
 out=orig_setup();sc=bpy.context.scene;sc.eevee.use_raytracing=False;sc.compositing_node_group=None;out[0].data.type='ORTHO';out[0].data.ortho_scale=14;out[0].data.dof.use_dof=False
 out[2].data.angle=math.radians(20)
 return out
rb.SceneBuilder.make_actor=make;rb.animate_actor=animate;rb.setup_world_and_lights=setup
original_render=bpy.ops.render.render
def fast_render(*args,**kwargs):
 bpy.context.scene.render.ffmpeg.ffmpeg_preset='REALTIME'
 return original_render(*args,**kwargs)
bpy.ops.render.render=fast_render
rb.main()
