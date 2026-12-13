"""Blender EEVEE source-tracked R15 recreation of Facebook reel 2224129361717165.
Run with blender -b -P this.py -- [--preview | --start N --end N].
Motion is read from source frames; no procedural drummer animation loops.
"""
import sys,json,math,argparse
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import render_blender as rb
OUT=ROOT/'output/festival_drummer_roblox'
args=argparse.ArgumentParser();args.add_argument('--preview',action='store_true');args.add_argument('--start',type=int,default=0);args.add_argument('--end',type=int,default=427)
opt=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
data=json.loads((ROOT/'input/fb_1LSrtN2BUn/motion.json').read_text());rows=data['frames'];fps=data['fps']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
sc=bpy.context.scene;assets=rb.AssetStore(OUT/'tex',sc.collection);f=rb.SceneBuilder(assets)
cam,world,sun,fill,rim=rb.setup_world_and_lights();sc.eevee.use_raytracing=False;cam.data.dof.use_dof=False;sc.compositing_node_group=None
sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100;sc.eevee.taa_render_samples=8
world.node_tree.nodes['Background'].inputs['Color'].default_value=rb.hex_to_rgba('#26382e');world.node_tree.nodes['Background'].inputs['Strength'].default_value=.38
sun.data.energy=.7;fill.data.energy=1.3;rim.data.energy=150
cam.location=rb.t2b_vec([0,10,14]);target=rb.t2b_vec([0,4,0]);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=8
bpy.context.view_layer.update();R=cam.rotation_euler.to_matrix();right=R@Vector((1,0,0));up=R@Vector((0,1,0));depth=R@Vector((0,0,1))
def P(x,y,z=0):return target+right*((x-.5)*4.5)+up*((.5-y)*8)+depth*z
def xyz(v):return (v.x,v.z,-v.y)
def box(n,size,col,pos=(0,0,0)):
 return f.box(n,size,col,xyz(pos) if isinstance(pos,Vector) else pos)
def segment(n,a,b,width,col):
 o=box(n,[width,1,width],col);return o

def place_seg(o,a,b,width=None):
 o.location=(a+b)/2;o.rotation_mode='QUATERNION';o.rotation_quaternion=(b-a).to_track_quat('Z','Y');o.scale.z=(b-a).length

# Source background: crowded nighttime street, trees, spectators in green/mustard/black/white.
crowd=[]
f.box('street',[30,.18,30],'#4a4b42',(0,-.7,-4))
for i,(x,y,c) in enumerate([(.04,.25,'#254930'),(.58,.22,'#151b1a'),(.77,.24,'#8d872b'),(.98,.28,'#42ac38'),(.49,.33,'#eeeeeb'),(.9,.17,'#e8e9e7'),(.15,.11,'#254325'),(.69,.07,'#d8c5a1')]):
 a=f.make_actor(dict(id=f'crowd{i}',role='woman' if i in [2,4] else 'young_man',robloxHead=True,color=c,pants='#313733',skin='#b9825c',hair='#181917',hairStyle='short',face='happy',position=[0,0,0],scale=.63),sc.collection)
 crowd.append(a)
 a['root'].location=P(x,y,-1.6)-rb.t2b_vec([0,3,.0])*.63
 rb.set_three_rot(a['root'],0,(math.pi if i==4 else (-.15 if i%2 else .20)),0)
 for side in ['left','right']:rb.set_three_rot(a[side+'Arm'],-.15,0,(-.1 if side=='left' else .1))
 if i==3:
  strap=f.box('black-shoulder-strap',[.12,1.45,.08],'#101413',(0,3.0,.44),a['root']);rb.set_three_rot(strap,0,0,-.5)
for i in range(7):
 x=-6+i*2
 f.cylinder('tree-trunk'+str(i),.15,.22,8,'#4a4631',(x,3,-7))
 for k in range(3):f.box('leaf'+str(i)+str(k),[3.2,1.4,2.5],['#243c26','#355433','#314b2a'][k],(x+k*.4,7+k*.5,-7))

# Detailed white bass drum and the smaller snare resting on it, matching foreground arrangement.
def drum(n,center,r,h):
 f.cylinder(n+'shell',r,r,h,'#ecebe3',xyz(center-Vector((0,0,h/2))),sides=48)
 for dy in [0,-h]:
  cc=center+Vector((0,0,dy))
  f.cylinder(n+'rim',r+.045,r+.045,.07,'#a2a6a5',xyz(cc),sides=48)
 f.cylinder(n+'skin',r-.04,r-.04,.016,'#efefe7',xyz(center+Vector((0,0,.046))),sides=48)
 for k in range(12):
  ang=k*math.tau/12
  cc=center+Vector((math.cos(ang)*(r+.035),math.sin(ang)*(r+.035),-h/2))
  f.box(n+'lug'+str(k),[.055,h*.72,.065],'#aeb1ae',xyz(cc))
bass=P(.85,.78,1.0)
before=set(bpy.data.objects);drum('bass-',bass,2.4,.90)
bassparts=set(bpy.data.objects)-before
mount=bpy.data.objects.new('tilted-bass-assembly',None);sc.collection.objects.link(mount);mount.location=bass
bpy.context.view_layer.update()
for part in bassparts:
 mw=part.matrix_world.copy();part.parent=mount;part.matrix_world=mw
mount.rotation_euler.x=.33;mount.location+=Vector((0,-1.4,.6))
snare=P(.80,.555,1.15);drum('snare-',snare,1.30,.40)
# Secondary visible supporting hands at lower-left edge of the bass drum.
for i in range(2):
 a=P(-.04,.94-i*.09,.7);b=P(.29,.84-i*.03,1.4)
 ob=segment('supporter-arm'+str(i),a,b,.23,'#a5714f');place_seg(ob,a,b)

spec=dict(id='drummer',role='young_man',robloxHead=True,shortSleeves=True,color='#9b9670',pants='#a5b1b4',skin='#a9704e',hair='#151615',hairStyle='short',face='roblox_talk',position=[0,0,0])
actor=f.make_actor(spec,sc.collection)
# Use source-driven segmented R15 arms, retaining solid fingerless block hands.
for k in range(9):
 tuft=f.box('tousled-hair'+str(k),[.27,.30+(k%3)*.06,.3],'#141713',(-.55+(k%4)*.31,.70+(k%2)*.07,-.25+(k//4)*.27),actor['head'])
 rb.set_three_rot(tuft,0,.3*k,.18*(-1 if k%2 else 1))
for side in ['left','right']:
 for ch in actor[side+'Arm'].children:ch.hide_render=True
arms={}
for side in ['left','right']:
 arms[side]=[segment(side+'upper',Vector(),Vector((0,0,1)),.34,'#9b9670'),segment(side+'forearm',Vector(),Vector((0,0,1)),.29,'#a9704e'),box(side+'hand',[.33,.30,.32],'#a9704e')]
# Shirt graphic follows torso instead of floating in space.
font=bpy.data.curves.new('shirt-print','FONT');font.body='Tagaytay';font.align_x='CENTER';font.size=.24;font.extrude=0
text=bpy.data.objects.new('white-shirt-script',font);sc.collection.objects.link(text);text.data.materials.append(assets.get_std_mat('#ecece5',unlit=True))
text.rotation_euler=cam.rotation_euler.copy();text.visible_shadow=False
# Wooden cross-stick plus red padded mallet. Props follow observed wrists and mallet tip.
malletshaft=segment('mallet-shaft',Vector(),Vector((0,0,1)),.045,'#b9aa7d')
mallethead=f.cylinder('red-padded-mallet',.15,.15,.23,'#ee4d53',(0,0,0),sides=20)
stick=segment('wooden-cross-stick',Vector(),Vector((0,0,1)),.045,'#dfc58c')
sticktip=segment('taped-cross-stick-tip',Vector(),Vector((0,0,1)),.05,'#212528')
faces={name:assets.get_face_mat(name) for name in ['roblox_talk','happy','shocked','roblox_smile']}
headface=next(c for c in actor['head'].children if c.name.startswith('face'))

def apply(i):
 row=rows[min(len(rows)-1,i)];p=row['pose'];t=row['t']
 # Main subject uses image-space joints, mildly filtered upstream only for tracker jitter.
 sh=[P(p[k][0],p[k][1],.0) for k in [12,11]]
 hips=[P(p[k][0],p[k][1],-.05) for k in [24,23]]
 shoulder=(sh[0]+sh[1])/2;hip=(hips[0]+hips[1])/2
 torso=actor['torso'];torso.location=(shoulder+hip)/2
 torso.rotation_mode='QUATERNION';torso.rotation_quaternion=(shoulder-hip).to_track_quat('Z','Y')
 torso.scale.z=max(.8,min(1.6,(shoulder-hip).length/1.95))
 torso.scale.x=max(.72,min(1.25,(sh[0]-sh[1]).length/1.65))
 # Cylinder head stays recognizable and follows actual head displacement and turn.
 ear=(Vector(p[7][:2])+Vector(p[8][:2]))/2
 hc=P(ear.x,ear.y-.015,.06);actor['head'].location=hc
 yaw=max(-.9,min(.9,(p[0][0]-ear.x)*12))
 if t>13.2:yaw=.95
 tilt=max(-.24,min(.24,(p[7][1]-p[8][1])*4))
 pitch=max(-.25,min(.5,(p[0][1]-ear.y-.03)*8))
 rb.set_three_rot(actor['head'],pitch,yaw,tilt)
 # Source crowd: green-shirt spectator raises a fist during the closing flourish.
 rise=rb.smoothstep(9.5,10.5,t)*(1-rb.smoothstep(12.6,13.3,t))
 rb.set_three_rot(crowd[3]['leftArm'],-2.75*rise,0,-.15-.3*rise)
 # White-shirt spectator faces away and brings hands to hair near the end.
 hair=rb.smoothstep(11.8,13.5,t)
 rb.set_three_rot(crowd[4]['leftArm'],-2.4*hair,0,-.1-.25*hair)
 rb.set_three_rot(crowd[4]['rightArm'],-2.4*hair,0,.1+.25*hair)
 headface.data.materials[0]=faces['happy' if 4.6<t<8.7 or t>12 else 'roblox_talk']
 for si,(side,js) in enumerate([('left',[12,14,16]),('right',[11,13,15])]):
  a,b,c=[P(p[k][0],p[k][1],.85 if k in [15,16] else (.45 if k in [13,14] else 0)) for k in js]
  # Respect source wrists; elbows are visible articulated bends rather than stretched one-piece arms.
  upper,fore,hand=arms[side];place_seg(upper,a,b);place_seg(fore,b,c);hand.location=c
  hand.rotation_euler=fore.rotation_euler
  if side=='right':mw=c
  else:sw=c
 # p11 is screen-right (the drummer's anatomical left): red mallet hand.
 mw=P(p[15][0],p[15][1],.85);sw=P(p[16][0],p[16][1],.85)
 tip=P(row['mallet'][0],row['mallet'][1],1.0)
 # The mallet tip is measured directly in every source frame, including fast downswing blur.
 place_seg(malletshaft,mw,tip);mallethead.location=tip;mallethead.rotation_mode='QUATERNION';mallethead.rotation_quaternion=(tip-mw).to_track_quat('Z','Y')
 # Cross-stick points across snare in original, then both sticks rest after 13s.
 anglekeys=[(0,-.04),(3.5,-.04),(4.4,.4),(4.9,1.65),(5.4,1.52),(6.1,.9),(6.7,-.06),(7.5,-.08),(8.5,.45),(9,-.05),(10,-.1),(11,.65),(12,-.1),(13,-.12),(14.3,-.12)]
 aa,bb=anglekeys[0],anglekeys[-1]
 for j in range(len(anglekeys)-1):
  if anglekeys[j][0]<=t<=anglekeys[j+1][0]:aa,bb=anglekeys[j],anglekeys[j+1];break
 v=max(0,min(1,(t-aa[0])/max(.001,bb[0]-aa[0])));angle=aa[1]+(bb[1]-aa[1])*v
 direction=right*math.cos(angle)+up*math.sin(angle)
 end=sw+direction*1.3
 place_seg(stick,sw-direction*.45,end)
 place_seg(sticktip,sw+direction*.7,end)
 text.location=torso.location+depth*.65+up*.12
 text.rotation_euler=cam.rotation_euler.copy()
 for j,side in enumerate(['left','right']):
  leg=actor[side+'Leg'];leg.location=hips[j];rb.set_three_rot(leg,0,0,0)
 # Remove original neck/collar from fixed origin; relocate with shoulder center.
 for c in actor['root'].children:
  if c.name.startswith('neck-r'):
   a=hc-Vector((0,0,.57));b=shoulder-Vector((0,0,.08));c.location=(a+b)/2
   c.rotation_mode='QUATERNION';c.rotation_quaternion=(a-b).to_track_quat('Z','Y');c.scale.z=(a-b).length
  if c.name.startswith('collar'):c.hide_render=True
 bpy.context.view_layer.update()

sc.render.image_settings.file_format='PNG'
if opt.preview:
 sc.render.resolution_percentage=50
 for t in [0,1,2,4,6,8,10,12,13.8]:
  apply(round(t*fps));sc.render.filepath=str(OUT/f'preview-{t:04.1f}.png');bpy.ops.render.render(write_still=True)
else:
 sc.render.fps=30;sc.frame_start=opt.start+1;sc.frame_end=opt.end
 sc.render.image_settings.media_type='VIDEO';sc.render.image_settings.file_format='FFMPEG';sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH';sc.render.ffmpeg.ffmpeg_preset='GOOD'
 sc.render.filepath=str(OUT/('raw-contact-fixed.mp4' if opt.start==0 else f'raw-{opt.start:04d}.mp4'))
 def frame_change(scene,depsgraph=None):apply(round((scene.frame_current-1)/30*fps))
 bpy.app.handlers.frame_change_pre.clear();bpy.app.handlers.frame_change_pre.append(frame_change)
 apply(round(opt.start/30*fps));bpy.ops.render.render(animation=True)
