#!/usr/bin/env python3
"""Source-shot reconstruction repairs. Candidates stay held until final review."""
import copy
import hashlib
import json
import math
from pathlib import Path
import build_marvel_details_roblox as b

ROOT=b.ROOT
WORK=b.OUT_DIR

def source_savanna(night=False,extra=None):
    floor='#29374c' if night else '#8d9568';sky='#26345f' if night else '#b2c1bd'
    n=[b.box('wak-fl',(0,-.25,0),(100,.5,100),floor),b.box('wak-sky',(0,16,-50),(120,36,.3),sky)]
    for i in range(120):
        x=((i*17)%83-41);z=((i*23)%71-36)
        if abs(x)<4 and abs(z)<5:continue
        n.append(b.box('savanna-grass',(x,.18,z),(.08,.38,.08),'#536051' if night else ['#a6a06e','#7a875e','#b0a57a'][i%3],rotation=[0,0,(i%3-1)*.2]))
    for x,z in [(-15,-15),(12,-21),(-30,-33),(29,-28)]:
        n += [b.box('acacia-trunk',(x,2.5,z),(.45,5,.45),'#394450' if night else '#675f47'),b.box('acacia-canopy',(x,5.5,z),(9,1.2,5),'#35455d' if night else '#667351'),b.box('acacia-canopy-upper',(x+1,6,z),(5,1,4),'#35455d' if night else '#71805a')]
    for i in range(13):n.append(dict(id='savanna-hill',shape='wedge',position=[(i-6)*8,-.1,-42],size=[12,3+(i%4),6],color='#394b60' if night else '#869486'))
    if not night:
        for i in range(18):n.append(b.box('wakanda-distant-building',((i-8.5)*1.6,1.4+(i%5)*.25,-35),(1,2.8+(i%5)*.5,1),'#aebbb3'))
    return n+(extra or [])

b.env_wakanda_savanna=source_savanna

def part(id,pos,size,color,bone='root',rotation=None):
    d=b.box(id,pos,size,color,bone=bone)
    if rotation:d['rotation']=rotation
    return d

def person(id,color,pants,skin='#c88961',hair='#161416',pos=(0,0,0),yaw=0,
           pose=None,keys=None,costume=None,mask=False,parts=None,face='serious'):
    d=b.hero(id,color,pants,skin,hair,pos,yaw,'source_authored',face)
    d['sourcePose']={'base':pose or {},'keys':keys or {}}
    d['sourceMask']=mask
    d.pop('capColor',None)
    ps=parts or []
    if costume=='panther':
        d['sourceMask']=True
        ps += [part('panther-ear-l',(-.48,.62,0),(.26,.44,.32),'#13151d','head', [0,0,-.2]),part('panther-ear-r',(.48,.62,0),(.26,.44,.32),'#13151d','head',[0,0,.2])]
        for x in [-.4,.4]:ps.append(part('panther-eye',(x,.12,.69),(.27,.10,.04),'#d6e6ee','head'))
        for i in range(7):
            x=(i-3)*.18;ps.append(part('panther-necklace',(x,3.5+abs(x)*.35,.44),(.08,.3,.08),'#cbd5e1',rotation=[0,0,-x]))
    if costume=='hood':
        ps += [part('blue-cape',(0,2.65,-.53),(1.8,3.6,.2),'#2525a6'),part('blue-hood-top',(0,.7,0),(1.62,.3,1.48),'#2525a6','head'),part('blue-hood-left',(-.73,.02,0),(.2,1.4,1.4),'#2525a6','head'),part('blue-hood-right',(.73,.02,0),(.2,1.4,1.4),'#2525a6','head')]
    if costume=='zeus':
        ps += [part('zeus-chest',(0,3,.48),(1.35,1.8,.15),'#d7a953'),part('zeus-skirt',(0,1.55,0),(1.65,1.05,.95),'#be8846'),part('zeus-beard',(0,-.44,.62),(.85,.8,.20),'#7b633e','head')]
    if costume in ('ironman','ironman-open'):
        gold='#d9b66d';red='#832b29'
        ps += [part('armor-chest',(0,3.1,.43),(1.3,1.3,.14),gold),part('arc-reactor',(0,3.25,.55),(.42,.42,.08),'#c4f4ff'),part('abdomen',(0,2.25,.45),(1.15,.3,.15),red)]
        for arm in ['leftArm','rightArm']:
            ps += [part('shoulder-armor',(0,-.25,0),(.64,.6,.7),gold,arm),part('forearm-armor',(0,-1.1,0),(.58,.65,.63),red,arm)]
        if costume=='ironman':
            d['sourceMask']=True
            ps += [part('helmet-faceplate',(0,0,.63),(1.18,1.05,.17),gold,'head'),part('helmet-brow',(0,.58,.25),(1.42,.25,1.1),red,'head'),part('helmet-jaw',(0,-.5,.3),(1.35,.22,.8),red,'head')]
            for x in [-.3,.3]:ps.append(part('helmet-eye',(x,.15,.73),(.4,.09,.03),'#d2f4ff','head'))
        else:
            ps += [part('helmet-lifted',(0,1,.25),(1.3,.24,1.2),gold,'head'),part('helmet-side-l',(-.67,0,0),(.12,1.1,1.2),red,'head'),part('helmet-side-r',(.67,0,0),(.12,1.1,1.2),red,'head')]
    for p in list(ps):
        if not mask and p.get('bone')=='head' and 'hair' in p['id'] and p.get('position',[0,0,0])[2]<-.2 and p.get('size',[0,0])[1]>=1.2:
            for x in [-.72,.72]:ps.append(part(p['id']+'-side',(x,-.2,-.05),(.2,p['size'][1],.65),p['color'],'head'))
    for p in ps:
        if any(k in p['id'] for k in ['arc-reactor','helmet-eye','boot-thruster','mind-stone']):p['emission']=2
    d['costumeParts']=ps
    return d

def sit():return {'leftLeg':[-1.45,0,0],'rightLeg':[-1.45,0,0],'leftArm':[-.3,0,-.15],'rightArm':[-.3,0,.15]}

def chair(id,x,z,color='#7c1c39'):
    return [b.box(id+'-seat',(x,1.5,z),(2.15,.4,2),'#d4a952'),b.box(id+'-back',(x,3.65,z-.85),(2.3,4.2,.32),color),b.box(id+'-crown',(x,5.8,z-.85),(2.45,.3,.36),'#d4a952')]+[b.box(id+'-arm',(x+a,2.1,z+.1),(.25,.35,1.8),'#d4a952') for a in [-1.12,1.12]]

def palace():
    n=[b.box('palace-floor',(0,-.2,0),(60,.4,60),'#d9bd7d'),b.box('palace-back',(0,6,-12),(50,13,.5),'#c9ae7a')]
    for x in [-12,-8,-4,4,8,12]:
        n += [b.cyl('palace-column',(x,5,-8),.6,10,'#e8d39c'),b.box('palace-plinth',(x,.25,-8),(1.2,.5,1.2),'#f4dda1')]
    for i,x in enumerate([-3.6,-1.2,1.2,3.6]):n+=chair('gods-throne'+str(i),x,-2)
    return n

def gods():
    return [
        person('furred-god','#f5e8d7','#b91c1c','#42352f',pos=(-3.6,-.2,-2),pose=sit(),parts=[part('fur-collar',(0,3.7,0),(2.2,.8,1.1),'#f5e8d7'),part('muzzle',(0,-.1,.75),(.6,.5,.5),'#65524a','head')]),
        person('bast','#ed9117','#d97e15','#8b512d',pos=(-1.2,-.2,-2),pose=sit(),parts=[part('bast-headcloth-top',(0,.65,0),(1.45,.3,1.4),'#ed9117','head'),part('bast-headcloth-back',(0,-.1,-.6),(1.5,1.7,.3),'#ed9117','head'),part('bast-collar',(0,3.65,.5),(1.3,.3,.1),'#e5bd4a')]),
        person('green-goddess','#197f68','#178867','#bf8e60',hair='#5b4b30',pos=(1.2,-.2,-2),pose=sit(),parts=[part('green-veil',(0,.35,-.6),(1.7,2.1,.2),'#197f68','head')]),
        person('thor-blue-cloak','#2734ae','#2376c7','#e0b18b','#9f773d',pos=(3.6,0,-.2),pose={'leftArm':[-.9,0,-.3],'rightArm':[-.9,0,.3]},costume='hood',parts=[part('thor-beard',(0,-.4,.62),(.85,.65,.18),'#9f773d','head')]),
    ]

def shot(start,end,nodes,actors,cam,target,label,bg='#cfb67d',cam_end=None):
    fov=20 if any(k in label for k in ['closeup','_close','inside_helmet']) else 28
    if any(k in label for k in ['space_stone','phone','dossier','galaga','mural','map_location','four_cosmic']):fov=38
    if 'wormhole_fall_wide' in label:fov=48
    s=b.make_scene(start,end,nodes,actors,cam,target,cam_end=cam_end,fov=fov,bg=bg,bg_strength=.5,sun_energy=2.5,label=label)
    s['source_interval']=[start,end]
    s['source_evidence']={'source_video':'input/fb_reel_2/reel.mp4','expected_action':label,'review_status':'unreviewed_candidate'}
    return s

def street(night=True):
    n=[b.box('road',(0,-.15,0),(18,.3,65),'#1b2530')]
    for side in [-1,1]:
        for j in range(8):
            z=12-j*5
            n += [b.box('building',(side*10,5,z),(6,10,4.8),'#354251'),b.box('shop-light',(side*6.8,2.8,z),( .08,1.1,2.5),['#f4bc37','#12d7c2','#cc2b74'][j%3])]
    for z in range(-25,20,5):n.append(b.box('road-line',(0,.02,z),(.18,.03,2),'#c3c6bb'))
    return n

def car(id='car',ghost=False,pos=(0,0,0)):
    c='#5c3db0' if ghost else '#151b29'; glow='#9e7af1' if ghost else '#3b4354'
    roof=2.9 if ghost else 2
    kids=[b.box('body',(0,.85,0),(3,.65,5.5),c,alpha=.2 if ghost else 1),b.box('hood',(0,1.1,1.8),(2.85,.3,1.65),glow,alpha=.3 if ghost else 1),b.box('roof',(0,roof,-.2),(2.8,.15,2.6),glow,alpha=.2 if ghost else 1)]
    for x in [-1.48,1.48]:
        for z in [-1.75,1.75]:kids += [b.cyl('wheel',(x,.63,z),1.12,.22,glow,rotation=[0,0,math.pi/2])]
        for z in [-1.5,1.4]:kids.append(b.box('window-post',(x,(roof+1.2)/2,z),(.08,roof-1.2,.1),glow))
        kids.append(b.box('side-outline',(x,1.25,0),(.07,.08,5.3),glow))
    if ghost:
        for z in [-2.5,-1.7,-.9,0,.9,1.7,2.5]:kids.append(b.box('scan-wire',(0,1.23,z),(3.1,.035,.035),'#8067cf'))
    return b.group(id,kids,pos)

def driver_scene(start,end,exterior=False):
    pose=sit();pose.update({'position':[0,-.4,-.25],'leftArm':[-1.15,0,-.14],'rightArm':[-1.15,0,.14]})
    keys={'leftArm':[[0,[-1.1,0,-.2]],[.4,[-1.15,.12,-.08]],[.75,[-1.15,-.12,-.2]],[1,[-1.1,0,-.2]]],
          'rightArm':[[0,[-1.1,0,.2]],[.4,[-1.15,.12,.08]],[.75,[-1.15,-.12,.2]],[1,[-1.1,0,.2]]],
          'head':[[0,[0,-.12,0]],[.5,[0,.15,0]],[1,[0,0,0]]]}
    shuri=person('shuri-driver','#a381c4','#25233f','#713e2b','#15131c',pose=pose,keys=keys,parts=[part('shuri-hair-back',(0,-.1,-.55),(1.3,1.5,.3),'#15131c','head')],face='shocked' if start<18 else 'serious')
    shuri['scale']=.6
    shuri['sourcePose']['handTargets']={}
    phases=[0,.35,.7,1];angles=[0,.22,-.18,0]
    for side,x in [('left',-.46),('right',.46)]:shuri['sourcePose']['handTargets'][side]={'keys':[[u,[x*math.cos(t)-.2*math.sin(t),1.4+x*math.sin(t)+.2*math.cos(t),.95]] for u,t in zip(phases,angles)]}
    hoop=[b.box('rim-segment',(.5*math.cos(i*math.tau/20),.5*math.sin(i*math.tau/20),0),(.19,.08,.1),'#372550',rotation=[0,0,i*math.tau/20+math.pi/2]) for i in range(20)]
    wheel=b.group('steering-wheel',hoop+[b.box('wheel-bar',(0,0,.1),(1,.09,.12),'#c9a1ff')],(0,1.4,.95))
    for i in range(3):b.track(wheel,'rotation',[0,0,angles[i]],[0,0,angles[i+1]],phases[i],phases[i+1])
    n=street()+[car(ghost=True),wheel]
    return shot(start,end,n,[shuri], [7,4.5,8] if exterior else [0,2.65,4], [0,1.8,0] if exterior else [0,2.25,-.25], 'source_shuri_ghost_car_exterior' if exterior else 'source_shuri_steers_ghost_car',bg='#17152f')

def opening():
    s=[]
    s.append(shot(0,3,palace(),gods(),[7,6.1,17],[0,3.7,-2],'source_gods_seated_group'))
    zeus=person('zeus','#d7a953','#be8846','#dbac87','#806744',pos=(0,-.2,0),pose=sit(),costume='zeus',keys={'rightArm':[[0,[-.7,0,.1]],[.4,[-1.6,0,.1]],[.65,[-1.25,0,.1]],[1,[-1.25,0,.1]]],'head':[[0,[0,0,0]],[1,[.05,-.15,0]]]})
    zeus['sourcePose']['handTargets']={'right':{'keys':[[0,[.3,4.1,.85]],[.5,[.2,4.1,.8]],[1,[.3,4,.9]]]}}
    s.append(shot(3,4.633,palace()+chair('zeus-chair',0,0),[zeus],[0,5.2,7.2],[0,5,0],'source_zeus_seated_hand_to_mouth'))
    th=person('thor-blue-cloak','#2734ae','#2376c7','#e0b18b','#9f773d',pose={'head':[0,-.1,0]},costume='hood',parts=[part('thor-beard',(0,-.4,.62),(.85,.65,.18),'#9f773d','head')])
    s.append(shot(4.633,5.333,palace(),[th],[0,4.8,7],[0,4.5,0],'source_thor_blue_cloak_closeup'))
    th=copy.deepcopy(th);th['sourcePose']['keys']={'position':[[0,[0,0,0]],[1,[.3,0,1.2]]],'rootRotation':[[0,[0,0,0]],[1,[0,.4,0]]]};th['sourcePose']['stride']={'rate':6,'amplitude':.35}
    s.append(shot(5.333,7.033,palace(),[th],[-6,6.8,15],[0,2.6,0],'source_thor_steps_in_golden_hall'))
    s.append(shot(7.033,12.267,palace(),gods(),[7,6.1,17],[0,3.7,-2],'source_gods_group_bast_background',cam_end=[5.5,5.9,14]))
    pan=person('tchalla-unmasked','#14141a','#13131a','#70412d','#121214',costume='panther');pan['sourceMask']=False
    pan['costumeParts']=[p for p in pan['costumeParts'] if p['id']=='panther-necklace']
    ok=person('okoye','#a82a28','#6f201e','#6b3c26','#6b3c26',pos=(-2.6,0,0),parts=[part('okoye-gold-neck',(0,3.9,0),(1.1,.48,.9),'#c8a34a')])
    nat=person('natasha','#1c2729','#172020','#d1ad8a','#c9ac74',pos=(2.6,0,0),parts=[part('natasha-hair-back',(0,-.1,-.58),(1.4,1.5,.3),'#c9ac74','head')])
    s.append(shot(12.267,13.467,b.env_wakanda_savanna(),[pan,ok,nat],[0,5.1,12],[0,4.1,0],'source_tchalla_okoye_natasha_lineup',bg='#8ab7c9'))
    warriors=[];shields=[]
    for i in range(10):
        x=(i%5-2)*2.2;z=-(i//5)*3
        a=person('charging-warrior-'+str(i),'#83552c','#5e3b25','#73422c',pos=(x,0,z),pose={'leftArm':[-1,0,0]},parts=[part('charge-shield',(0,-1.1,.4),(1.1,1.9,.18),'#276a9e','leftArm')])
        a['sourcePose']['stride']={'rate':9,'amplitude':.9,'offset':i*.1};a['sourcePose']['keys']={'position':[[0,[x,0,z]],[1,[x,0,z+2]]]};warriors.append(a)
    s.append(shot(13.467,14.433,b.env_wakanda_savanna(),warriors,[-8,2.5,10],[0,2,-1],'source_wakanda_shield_charge',bg='#8ab7c9'))
    army=[]
    for i in range(32):
        a=person('army-'+str(i),'#68553a','#423d2e','#70432d',pos=((i%16-7.5)*2.2,0,-(i//16)*3));army.append(a)
    s.append(shot(14.433,15.167,b.env_wakanda_savanna(),army,[0,10,38],[0,2,-3],'source_wakanda_army_wide',bg='#8ab7c9'))
    p=person('panther-on-car','#11131a','#11131a','#171820',pose={'position':[0,1.4,0],'rootRotation':[.15,0,0],'leftLeg':[-.8,0,-.2],'rightLeg':[.8,0,.2],'leftArm':[-.8,0,-.3],'rightArm':[-1.1,0,.3]},costume='panther',mask=True)
    moving=b.group('chase-background',street());b.track(moving,'position',[0,0,-20],[0,0,-14.82],0,1)
    s.append(shot(15.167,15.633,[moving,car()], [p],[5,5.2,12],[0,5,0],'source_panther_crouches_on_car',bg='#141e29'))
    p=copy.deepcopy(p);p['sourcePose']['keys']={'position':[[0,[0,1.4,0]],[.3,[0,2.5,.3]],[.6,[0,2.8,1.5]],[1,[0,1.6,3]]],'leftLeg':[[0,[-1,0,-.2]],[.4,[.8,0,0]],[1,[-.6,0,0]]],'rightLeg':[[0,[-.4,0,.2]],[.4,[-.9,0,0]],[1,[.5,0,0]]],'rightArm':[[0,[-1.1,0,.3]],[.5,[-.3,0,.4]],[1,[-1,0,.2]]]}
    moving=b.group('chase-background',street());b.track(moving,'position',[0,0,-14.82],[0,0,0],0,1)
    s.append(shot(15.633,16.967,[moving,car()], [p],[5,5.8,14],[0,5,1],'source_panther_springs_forward_on_chase_car',bg='#141e29'))
    s.append(driver_scene(16.967,18.3))
    s.append(driver_scene(18.3,20.767,True))
    s.append(driver_scene(20.767,21.92))
    return s

def tony(pos=(0,0,0),yaw=0,pose=None,keys=None,armor=False,open_mask=False):
    return person('tony-stark','#7e2729' if armor else '#17202b','#7e2729' if armor else '#20242b','#d6a67d','#201912',pos,yaw,pose,keys,'ironman-open' if open_mask else 'ironman' if armor else None,
        parts=[part('tony-goatee',(0,-.36,.67),(.45,.25,.05),'#35251b','head')] if not armor or open_mask else [])

def red_mark(actor,metal=False):
    for p in actor['costumeParts']:
        if p['id'] in ['armor-chest','abdomen']:p['color']='#8e3432'
        if metal and any(k in p['id'] for k in ['armor','helmet','abdomen']):p['color']='#98a6aa' if p['id']!='helmet-faceplate' else '#aab6b7'
    if metal:actor['color']='#8b9b9e';actor['pants']='#829296'
    return actor

def stark_house():
    n=b.env_stark_mansion(True)
    # Remove symbolic labels and replace the stockings with their physical initials.
    n += [b.sign('jarvis-stocking','J',(-1.1,3.15,-3.66),(.4,.55,.03),bg='#7b2025',border='#7b2025'),b.sign('dume-stocking','D',(1.1,3.15,-3.66),(.4,.55,.03),bg='#7b2025',border='#7b2025')]
    for node in n:
        if node['id'] in ['st-mantle','st-hearth','stock-j','stock-j-top','stock-d','stock-d-top','jarvis-stocking','dume-stocking']:node['position'][0]-=3.8
        if node['id'].startswith('xmas-'):node['position'][0]-=3
    for j in range(14):
        x=(-1 if j%2 else 1)*(.2+(j%3)*.45);y=1.7+(j%5)*.75
        n.append(b.cyl('tree-ornament',(-6.2+x,y,-2.5),.16,.16,['#d8b47d','#a9262e','#eae9de'][j%3]))
    n += [b.cyl('recessed-floor',(2,.01,0),5,.08,'#18252a')]
    for j in range(8):n.append(b.box('stairs',(5, .2+j*.35,-4+j*.65),(2,.18,.7),'#c7c4b9'))
    return n

def house_cast():
    maya=person('maya','#201d23','#667040','#d8b498','#3a251b',pos=(-2.4,0,1.5),yaw=.5,parts=[part('maya-long-hair',(0,-.15,-.55),(1.5,2,.35),'#3a251b','head')])
    pepper=person('pepper','#e9e5d9','#202228','#dfbd9c','#c2a16c',pos=(0,0,-.2),parts=[part('pepper-long-hair',(0,-.15,-.55),(1.5,2,.35),'#c2a16c','head')])
    ton=tony((2.1,0,-.2),-.2)
    for bone in ['leftArm','rightArm']:ton['costumeParts'].append(part('white-cuff',(0,-.6,0),(.54,.4,.6),'#e4e2d6',bone))
    return [maya,pepper,ton]

def helicopter():
    n=[b.box('cabin-floor',(0,-.2,0),(8,.4,8),'#253037'),b.box('cabin-back',(0,3,-3),(8,6,.3),'#36434b'),b.box('cabin-left',(-3.5,3,0),(.25,6,7),'#2a373f'),b.box('window',(-3.3,3.6,0),(.05,3.5,5),'#6c8994')]
    n += [b.box('cabin-seat',(0,1.5,-1),(2.3,.4,2.2),'#646f70'),b.box('cabin-seat-back',(0,3.5,-2),(2.4,4,.3),'#646f70')]
    n += [b.box('armrest',(1.6,1.9,.35),(1.6,.5,2.6),'#536263'),b.sign('xlvi-panel','XLVI',(1.9,2.17,.8),(.75,.3,.02),bg='#3a4b4e',border='#3a4b4e',rotation=[-math.pi/2,0,0]),b.cyl('suit-button',(1.05,2.17,.8),.23,.035,'#78959b')]
    return n

def suit_hand(start,end,press=False):
    a=tony(pos=(0,-.2,-1),pose=sit())
    a['sourcePose']['handTargets']={'right':{'keys':[[0,[1.05,2.55,.8]],[.4,[1.05,2.23,.8]],[.65,[1.05,2.23,.8]],[1,[1.05,2.5,.8]]]}}
    a['costumeParts'] += [part('gauntlet-palm',(0,-1.43,.12),(.55,.4,.63),'#8e3735','rightArm'),part('gauntlet-wrist-band',(0,-1.1,0),(.59,.16,.65),'#a9b1ac','rightArm')]
    n=helicopter()
    # Visible button depression is timed to block-hand contact.
    for p in n:
        if p['id']=='suit-button':b.track(p,'position',[1.05,2.17,.8],[1.05,2.12,.8],.3,.4)
    if end-start>4:
        a['sourcePose']['handTargets']={'right':[1.05,2.23,.8]}
        n += [b.box('xlvi-highlight-arrow',(1.9,2.21,.15),(.08,.02,.55),'#d9423f'),dict(id='xlvi-arrow-tip',shape='wedge',position=[1.9,2.2,.4],size=[.4,.3,.025],color='#d9423f',rotation=[math.pi/2,0,0])]
    return shot(start,end,n,[a],[1.7,5.5,2.3],[1.6,2.16,.7],'source_tony_block_hand_presses_xlvi_panel',bg='#25333c')

def armor_cabin(start,end):
    a=red_mark(tony(pos=(0,-.2,-1),pose=sit(),armor=True,open_mask=True))
    a['sourcePose']['keys']={'rightArm':[[0,[-.7,0,.1]],[1,[-.3,0,.1]]],'leftArm':[[0,[-.7,0,-.1]],[1,[-.3,0,-.1]]]}
    n=helicopter()
    for side,x in [('l',-1),('r',1)]:
        panel=b.box('deploying-armor-'+side,(x,2.8,-.5),(.35,1.6,.4),'#7e2729')
        b.track(panel,'position',[x*1.5,2.8,-.5],[x*.65,2.8,-.5],0,.65);n.append(panel)
    return shot(start,end,n,[a],[0,4.4,8],[0,4.1,-.7],'source_cabin_suit_plates_close_around_tony',bg='#25333c')

def iron_flight(start,end):
    a=tony(armor=True,pose={'position':[0,2,-2],'rootRotation':[1.2,0,.1],'head':[-1.2,0,0],'leftArm':[.25,0,-.25],'rightArm':[.25,0,.25],'leftLeg':[0,0,-.1],'rightLeg':[0,0,.1]})
    a['sourcePose']['keys']={'position':[[0,[-.3,2,-2]],[1,[.3,2.6,-.4]]],'head':[[0,[-1.2,0,0]],[1,[-1.2,-.1,0]]]}
    red_mark(a)
    n=[b.box('overcast-sky',(0,5,-15),(60,40,.3),'#657881')]
    for side in ['leftLeg','rightLeg']:
        a['costumeParts'] += [dict(b.cyl('glow-boot-thruster',(0,-2.6,0),.25,1.3,'#b6eeff'),bone=side)]
    return shot(start,end,n,[a],[4,5,11],[0,3.3,0],'source_ironman_flies_through_clouds',bg='#556c7a')

def spider_logo(id,back=False):
    z=-.49 if back else .43;col='#bd282b' if back else '#151820'
    parts=[part(id+'-body',(0,3,z),(.18,.5,.04),col)]
    for sign in [-1,1]:
        for j in range(4):
            parts.append(part(id+'-leg',(sign*.3,3.27-j*.18,z),(.62,.045,.04),col,rotation=[0,0,sign*(.7-j*.4)]))
    return parts

def spider(pos=(0,0,0),yaw=0,pose=None,keys=None,web=False):
    ps=[part('blue-back',(0,3,-.44),(1.4,1.9,.05),'#1558a1')]+spider_logo('front')+spider_logo('back',True)
    for x in [-.31,.31]:
        ps.append(part('mask-eye',(x,.1,.66),(.44,.29,.08),'#edeff1','head',[0,0,-x*.65]))
    for x in [-.63,.63]:ps.append(part('blue-body-side',(x,2.7,.2),(.2,1.1,.5),'#1558a1'))
    if web:ps.append(dict(b.cyl('swing-web',(0,-7,.15),.035,10.8,'#d5dce0'),bone='leftArm'))
    return person('spider-man','#c0232d','#1558a1','#c0232d','#c0232d',pos,yaw,pose,keys,mask=True,parts=ps)

def winter_city():
    n=[b.box('night-sky',(0,25,-45),(100,90,.3),'#0d182a')]
    for j in range(14):
        x=(j%7-3)*7;z=-10-(j//7)*18;h=14+(j*7)%23
        n.append(b.box('new-york-tower',(x,h/2-3,z),(5,h,7),'#243b56'))
        for y in range(0,h-3,3):
            for dx in [-1.5,0,1.5]:n.append(b.box('lit-window',(x+dx,y,z+3.53),(.55,1,.04),'#d0b787' if (y+j)%3 else '#6288ab'))
    return n

def spider_swing(start,end,back=False,far=False):
    a=spider(yaw=math.pi if back else .4,pose={'position':[-1,1,0],'rootRotation':[0,math.pi if back else .4,-.45],'leftArm':[-2.85,0,-.25],'rightArm':[-.5,0,.9],'leftLeg':[-.5,0,-.15],'rightLeg':[.7,0,.15]},web=True,
             keys={'position':[[0,[-1,1,0]],[.45,[0,2,0]],[1,[1,1,.1]]],'rootRotation':[[0,[0,math.pi if back else .4,-.45]],[.5,[0,math.pi if back else .2,0]],[1,[0,math.pi if back else -.1,.45]]],'rightLeg':[[0,[.7,0,.15]],[.5,[-.1,0,.1]],[1,[.9,0,.1]]]})
    return shot(start,end,winter_city(),[a],[0,5,26 if far else 13],[0,4,0],'source_spider_swing_back_logo' if back else 'source_spider_swing_through_snowy_new_york',bg='#132138')

def spider_and_office():
    s=[]
    peter=person('peter','#3c454a','#252c31','#d3b08f','#493225',parts=[part('peter-jacket-l',(-.48,3,.44),(.33,1.8,.1),'#26343d'),part('peter-jacket-r',(.48,3,.44),(.33,1.8,.1),'#26343d')])
    s.append(shot(71.633,73.833,b.env_apartment(),[peter],[0,4.8,7],[0,4.5,0],'source_peter_apartment_closeup',bg='#977c59'))
    original=json.loads((WORK/'replication_original_scene_plan.json').read_text())
    sewing=next(sc for sc in original['scenes'] if sc['label']=='d04_peter_sewing')
    nodes=copy.deepcopy(sewing['props'][0]['nodes']);nodes=[n for n in nodes if n['shape']!='sign']
    s.append(shot(73.833,76.833,nodes,[],[3,3.8,4.5],[0,2.7,-.7],'source_sewing_machine_coffee_red_blue_suit_on_table',bg='#977c59'))
    # Continuous swing footage is preserved through the detector's motion-induced false cuts.
    s.append(spider_swing(76.833,82.867))
    s.append(spider_swing(82.867,84.733,True,True))
    s.append(spider_swing(84.733,86.1,True))
    s.append(spider_swing(86.1,86.933))
    rink=winter_city()+[b.box('ice-rink',(0,-.15,0),(40,.3,40),'#bdd0d6')]
    for x in [-12,12]:rink.append(b.box('rink-railing',(x,1,-5),(.15,2,25),'#8e9b9f'))
    a=spider(pose={'rootRotation':[.2,0,0],'leftArm':[-.4,0,-1.1],'rightArm':[-.3,0,1.1],'leftLeg':[-.2,0,-.3],'rightLeg':[.6,0,.2]},keys={'position':[[0,[-1,0,0]],[.5,[0,0,0]],[1,[1,0,0]]]})
    s.append(shot(86.933,88.8,rink,[a],[0,4.3,11],[0,3,0],'source_tobey_spider_front_emblem_ice_slide',bg='#132138'))
    reveal=spider();reveal['sourceMask']=False;reveal['skin']='#d9b799';reveal['hair']='#665039';reveal['costumeParts']=[p for p in reveal['costumeParts'] if 'eye' not in p['id']]
    reveal['costumeParts'] += [part('tobey-jacket-left',(-.6,3,.5),(.3,1.9,.2),'#363832'),part('tobey-jacket-right',(.6,3,.5),(.3,1.9,.2),'#363832')]
    reveal['sourcePose']['handTargets']={'left':[-.65,3.7,.7],'right':[.65,3.7,.7]}
    hall=[b.box('hall-wall',(0,4,-5),(25,8,.3),'#b7b29b'),b.box('hall-floor',(0,-.2,0),(25,.4,25),'#8e917d')]
    people=[person('hall-student-'+str(i),'#728274','#4b5c57',pos=((i-2)*3,0,-3)) for i in range(5)]
    s.append(shot(88.8,90.267,hall,[reveal]+people,[0,4.8,9],[0,3.6,0],'source_tobey_opens_jacket_reveals_spider_emblem',bg='#a2aa99'))
    # Principal's office and framed family portrait are physical set pieces.
    portrait=b.group('howling-commando-portrait',[
        b.box('photo-frame',(0,0,0),(2.3,3,.14),'#544329'),b.box('photo-paper',(0,0,.1),(2.1,2.8,.03),'#8a9b9a'),
        b.box('portrait-shirt',(0,-.6,.15),(1.4,1.2,.04),'#303c40'),b.box('portrait-face',(0,.45,.16),(.9,1.1,.04),'#9b9c8b'),b.box('portrait-hat',(0,1,.2),(1.25,.3,.1),'#3c4445'),b.box('portrait-moustache',(0,.18,.2),(.5,.13,.05),'#283035')],(0,4.8,-4.85))
    office=[b.box('office-floor',(0,-.15,0),(20,.3,20),'#9f9c88'),b.box('office-wall',(0,5,-5),(22,10,.3),'#aebcb4'),b.box('principal-desk',(0,1.2,-.7),(6,2.4,2),'#776b50'),portrait,
            b.box('monitor',(2,2.9,-.8),(1.4,1,.16),'#1d3035')]
    principal=person('principal-morita','#39819a','#253338','#b89878','#24201d',pos=(0,-.2,-2),pose=sit(),parts=[part('principal-tie',(0,3,.46),(.18,1.5,.05),'#202d3c')])
    p=copy.deepcopy(peter);p['position']=[0,-.2,2];p['sourcePose']['base']=sit()
    s.append(shot(90.267,93.767,office,[p,principal],[1,4.8,8],[0,4.2,2],'source_peter_seated_in_detention',bg='#a5b2a6'))
    guard=person('blue-uniform-guard','#357b8c','#253338','#654930','#25221d',pos=(0,-.2,-2),pose=sit(),parts=[part('guard-blue-cap',(0,.75,0),(1.6,.3,1.4),'#285d72','head')]);guard['glasses']=True
    s.append(shot(93.767,94.567,office,[guard],[0,4.8,12],[0,3.5,-1],'source_principal_desk_family_portrait',bg='#a5b2a6'))
    s.append(shot(94.567,95.5,office,[p,principal],[1,4.8,8],[0,4.2,2],'source_peter_turns_toward_principal',bg='#a5b2a6'))
    office_ext=office+[b.box('window-top',(0,6.8,3),(8,.15,.1),'#3e6269'),b.box('window-bottom',(0,1.8,3),(8,.15,.1),'#3e6269'),b.box('window-left',(-4,4.3,3),(.15,5,.1),'#3e6269'),b.box('window-right',(4,4.3,3),(.15,5,.1),'#3e6269'),b.cyl('water-bottle',(-4,3.5,4),1.4,2,'#8ac4d1'),b.box('water-cooler',(-4,1.25,4),(1.5,2.5,1.4),'#bbc2ba')]
    s.append(shot(95.5,102.333,office_ext,[principal],[-5,4.9,17],[0,4,-1],'source_office_window_water_cooler_portrait_highlight',bg='#a5b2a6'))
    forest=[b.box('forest-ground',(0,-.2,0),(40,.4,40),'#354a47')]
    for i in range(12):forest.append(b.cyl('forest-tree',((i%6-2.5)*4,5,-5-(i//6)*7),.6,10,'#324c47'))
    howler=person('commando-morita','#34464a','#34443f','#b29273','#282c2c',parts=[part('commando-hat',(0,.8,0),(1.6,.35,1.6),'#263433','head'),part('commando-moustache',(0,-.2,.68),(.5,.13,.04),'#282c2c','head')])
    s.append(shot(102.333,104.233,forest,[howler],[0,4.8,6],[0,4.5,0],'source_howling_commando_morita_closeup',bg='#668b8a'))
    men=[howler]+[person('howler-'+str(i),'#3a4744','#2c3633','#a39a83','#292a26',pos=((i-2)*2.5,0,-1)) for i in range(1,5)]
    s.append(shot(104.233,104.9,[b.sign('source-missing-media','Media Not Found',(0,4,0),(12,6.75,.1),bg='#650e13',border='#650e13')],[],[0,4,10],[0,4,0],'source_original_media_not_found_card',bg='#650e13'))
    men[0]['sourcePose']['stride']={'rate':5,'amplitude':.4};men[0]['sourcePose']['keys']={'position':[[0,[-1,0,0]],[1,[1,0,0]]],'rightArm':[[0,[-.3,0,.1]],[.5,[-1.4,0,.2]],[1,[-1.4,0,.2]]]}
    s.append(shot(104.9,106.867,forest,men,[0,4.9,19],[0,3.5,0],'source_howling_commandos_march_in_forest',bg='#668b8a'))
    s.append(shot(106.867,109.133,office_ext,[principal],[-5,4.9,17],[0,4,-1],'source_return_office_window_portrait',bg='#a5b2a6'))
    hallway=[b.box('school-floor',(0,-.2,0),(22,.4,25),'#bdc0ad'),b.box('school-back',(0,4,-5),(22,8,.3),'#c3cec1'),b.box('glass-doors',(0,3,-4.8),(6,6,.08),'#9abfc4')]
    p=copy.deepcopy(peter);p['rotation']=math.pi;p['position']=[0,0,2];p['costumeParts']+=[part('backpack',(0,2.9,-.75),(1.3,1.7,.7),'#bba36c')]
    pr=person('principal-hall','#3b4243','#242a2d','#b89878','#24201d',pos=(0,0,-1),parts=[part('white-shirt',(0,3,.45),(.8,1.8,.05),'#e9e9de'),part('black-tie',(0,3,.49),(.15,1.5,.04),'#2a2c2a')])
    s.append(shot(109.133,111.2,hallway,[p,pr],[3,4.8,11],[0,3.5,0],'source_principal_faces_peter_with_backpack',bg='#a5b2a6'))
    gray=copy.deepcopy(men)
    for a in gray:a['color']='#727a79';a['pants']='#505857';a['skin']='#a1a8a4';a['hair']='#404844'
    s.append(shot(111.2,114,forest,gray,[0,4.9,19],[0,3.5,0],'source_monochrome_howling_commandos_archive',bg='#7f8c8c'))
    return s

def captain(pos=(-1.3,0,0),yaw=.8,pose=None,keys=None,shield=True,civilian=False):
    ps=[]
    if not civilian:
        ps=[dict(id='chest-star',shape='star',size=[.65,.65,.02],position=[0,3.35,.43],color='#e2e5de'),part('red-belt',(0,2.2,.43),(1.45,.35,.06),'#a52c35'),part('helmet-A-left',(-.08,.47,.69),(.055,.32,.03),'#e2e5de','head',[0,0,-.4]),part('helmet-A-right',(.08,.47,.69),(.055,.32,.03),'#e2e5de','head',[0,0,.4]),part('helmet-A-cross',(0,.44,.7),(.15,.035,.03),'#e2e5de','head')]
        for x in [-.4,0,.4]:ps.append(part('white-belt-stripe',(x,2.45,.45),(.18,.5,.05),'#deded8'))
    if not civilian:
        for bone in ['leftArm','rightArm']:ps += [part('cap-red-glove',(0,-1.4,0),(.62,.45,.65),'#9c343b',bone),part('cap-red-gauntlet',(0,-1.05,0),(.6,.4,.63),'#9c343b',bone)]
    if shield:
        sh=b.cap_shield('cap-shield',(0,-1.45,-.4),rot=(2.82,0,0));sh['bone']='leftArm';sh['scale']=1.5
        # Authored star, rather than the old square placeholder.
        sh['children']=[n for n in sh['children'] if not n['id'].endswith('-star')]
        sh['children'].append(dict(id='shield-star',shape='star',size=[.4,.4,.03],position=[0,.16,0],rotation=[-math.pi/2,0,0],color='#f1f2ec'))
        ps.append(sh)
    a=person('steve-rogers','#c8b999' if civilian else '#203f6c','#4c493f' if civilian else '#244467','#dfba96','#a48754',pos,yaw,pose,keys,parts=ps)
    if not civilian:
        a['sourceNoHair']=True
        a['costumeParts']+=[part('blue-helmet-top',(0,.63,-.05),(1.45,.35,1.35),'#203f6c','head'),part('helmet-left',(-.67,.1,0),(.15,1,1.2),'#203f6c','head'),part('helmet-right',(.67,.1,0),(.15,1,1.2),'#203f6c','head')]
    return a

def endgame_captain(*args,**kwargs):
    a=captain(*args,**kwargs)
    a['costumeParts']=[p for p in a['costumeParts'] if not p['id'].startswith(('red-belt','white-belt'))]
    a['costumeParts'] += [part('utility-belt',(0,2.05,.44),(1.45,.24,.12),'#685342'),part('chest-strap-l',(-.62,3.1,.48),(.16,1.65,.08),'#6a5745'),part('chest-strap-r',(.62,3.1,.48),(.16,1.65,.08),'#6a5745')]
    for j in range(6):
        for i in range(6):a['costumeParts'].append(dict(b.cyl('endgame-scale',((i-2.5)*.21,2.45+j*.22,.46),.22,.025,'#3e5a70',rotation=[math.pi/2,0,0]),bone='root'))
    return a

def loki_source(pos=(1.3,0,0),yaw=-.8,pose=None,keys=None):
    ps=[part('loki-cape',(0,2.3,-.57),(1.8,3.8,.18),'#1d483a'),part('loki-gold-chest',(0,3.35,.45),(1.2,.4,.08),'#aa8b43'),part('loki-long-hair',(0,-.2,-.55),(1.45,1.8,.3),'#161919','head')]
    for side in [-1,1]:
        ps.append(part('loki-gold-temple',(side*.6,.3,.35),(.22,.7,.6),'#b19854','head'))
        for i,(x,y,z) in enumerate([(.4,.7,.1),(.6,1.1,.2),(.7,1.5,.15),(.65,1.9,0),(.5,2.2,-.2)]):ps.append(dict(b.cyl('loki-horn',(side*x,y,z),.15,.5,'#ad8e4b',rotation=[0,0,side*(-.5+i*.28)]),bone='head'))
    staff=b.group('loki-scepter',[b.cyl('staff-shaft',(0,1.1,0),.10,2.2,'#c8aa61'),b.box('scepter-hook',(.12,2.2,0),(.5,.45,.1),'#c8aa61'),b.cyl('glow-mind-stone',(.1,2.2,.1),.3,.25,'#8ad5ff',rotation=[math.pi/2,0,0])],(0,-1.52,0),bone='rightArm')
    ps.append(staff)
    return person('loki','#21352e','#17262a','#d7c7a8','#161919',pos,yaw,pose,keys,parts=ps)

def stuttgart():
    n=[b.box('plaza',(0,-.15,0),(45,.3,40),'#735e4f'),b.box('museum-wall',(0,7,-9),(35,14,.4),'#b5a084')]
    for x in [-10,-5,0,5,10]:
        n += [b.box('museum-window',(x,5,-8.75),(3.1,8,.08),'#e6c995'),b.cyl('museum-column',(x+2,5,-8.4),.5,10,'#c3b397')]
    return n

def kneeling_crowd():
    people=[]
    for i in range(14):
        x=(i%7-3)*2;z=-7-(i//7)*2
        people.append(person('crowd-'+str(i),['#2c3540','#3f312d','#45433a'][i%3],'#2c2b2d',['#c8a387','#936d4d'][i%2],pos=(x,-.8,z),pose={'rootRotation':[.3,0,0],'leftLeg':[-1.25,0,0],'rightLeg':[-1.25,0,0],'head':[.25,0,0]}))
    return people

def cap_loki_fight(start,end,action='block',camera='wide'):
    # Finite contact/recoil arcs; no repeated stock combat cycles.
    cap_pose={'leftArm':[-1.25,0,-.1],'rightArm':[-.6,0,.3],'leftLeg':[-.18,0,0],'rightLeg':[.2,0,0]}
    lok_pose={'rightArm':[-1.3,0,-.2],'leftArm':[-.4,0,-.2]}
    cap_keys={};lok_keys={}
    if action in ('punch','jump','kick','throw'):
        cap_keys={'rightArm':[[0,[-.5,0,.6]],[.45,[-1.65,0,.1]],[1,[-.6,0,.4]]],'position':[[0,[-1.4,0,0]],[.5,[-.6,.4 if action=='jump' else 0,0]],[1,[-1.1,0,0]]]}
        lok_keys={'rootRotation':[[0,[0,-.8,0]],[.55,[.15,-.8,-.15]],[1,[0,-.8,0]]]}
    if action in ('kick','throw'):
        lok_keys.update({'rightLeg':[[0,[0,0,0]],[.4,[-1.5,0,.15]],[1,[0,0,0]]]})
        cap_keys['position']=[[0,[-1.1,0,0]],[.4,[-1.4,.6,0]],[1,[-2.4,.2,.2]]]
        cap_keys['rootRotation']=[[0,[0,.8,0]],[.6,[0,.8,.6]],[1,[0,.8,1.0 if action=='throw' else .3]]]
    cap=captain(pos=(-.8,0,0),yaw=math.pi/2,pose=cap_pose,keys=cap_keys);lok=loki_source(pos=(1.0,0,0),yaw=-math.pi/2,pose=lok_pose,keys=lok_keys)
    cap['sourcePose']['base']['rootRotation']=[0,math.pi/2,0];lok['sourcePose']['base']['rootRotation']=[0,-math.pi/2,0]
    if action in ['punch','jump']:
        cap['sourcePose']['handTargets']={'right':{'keys':[[0,[-.5,3.5,-.8]],[.45,[.6,4.4,0]],[1,[-.4,3.5,-.8]]]}}
        lok['sourcePose']['keys']['head']=[[0,[0,0,0]],[.5,[.2,0,-.25]],[1,[0,0,0]]]
    if action in ['kick','throw']:
        lok['sourcePose']['keys']['position']=[[0,[1,0,0]],[.4,[1,.8,0]],[1,[1,0,0]]]
    weapon=next(p for p in lok['costumeParts'] if p['id']=='loki-scepter')
    if action=='blast':
        lok['position']=[2.2,0,0];lok['sourcePose']['handTargets']={'right':[3.5,2.96,1]};weapon['contactAim']={'tipTarget':[1.3,2.96,1]}
        cap['position']=[-1.3,0,0]
    else:
        lok['sourcePose']['handTargets']={'right':[2.3,2.96,1]};weapon['contactAim']={'tipTarget':[2.3,5.16,1]}
    if action=='speech':lok['sourcePose']['keys']={'head':[[0,[0,-.1,0]],[1,[0,.08,0]]]}
    crowd=kneeling_crowd()
    nodes=stuttgart()
    if action=='blast':
        beam=b.box('glow-scepter-energy',(.625,2.96,1),(1.35,.17,.17),'#94dcff')
        b.track(beam,'scale',[.01,1,1],[1,1,1],0,.25);nodes.append(beam)
        for j in range(8):
            sp=b.box('glow-shield-impact-spark',(-.05,2.96,1),(.08,.08,.08),'#ebfaff')
            b.track(sp,'position',[-.05,2.96,1],[-.05+math.cos(j)*1.4,2.96+math.sin(j)*1.4,1],.1,.8);nodes.append(sp)
    cam=[0,4.6,17];target=[0,3,0]
    if camera=='cap':lok['sourceVisibleBones']=['rightArm']
    if camera=='loki':cap['sourceVisibleBones']=['rightArm']
    if camera=='cap':cam=[4,4.8,8];target=[-.8,3.8,0]
    if camera=='loki':cam=[-3,4.9,7];target=[1.3,4.4,0]
    if camera=='high':cam=[2,10,18];target=[0,1,0]
    return shot(start,end,nodes,[cap,lok]+crowd,cam,target,'source_stuttgart_'+action+'_'+camera,bg='#1c2733')

def cap_loki_and_peggy():
    s=[]
    events=[
        (114,115.5,'blast','cap'),(115.5,116.767,'block','cap'),(116.767,119.467,'speech','loki'),(119.467,119.767,'speech','wide'),(119.767,119.867,'speech','loki'),(119.867,120.267,'blast','wide'),
        (120.267,121.067,'aircraft','wide'),(121.067,121.567,'block','cap'),(121.567,121.967,'punch','loki'),(121.967,122.667,'punch','wide'),(122.667,122.9,'block','cap'),(122.9,123.067,'kick','loki'),(123.067,123.4,'jump','wide'),(123.4,123.833,'punch','cap'),(123.833,124.633,'kick','wide'),(124.633,125.233,'throw','wide'),(125.233,126.667,'speech','loki'),(126.667,127.9,'speech','high'),(127.9,128.533,'block','cap'),
        (128.533,132.667,'flashback','wide'),(132.667,132.967,'block','cap'),(132.967,133.4,'jump','wide'),(133.4,134.2,'kick','wide'),(134.2,135.1,'punch','cap'),(135.1,135.667,'throw','wide')]
    for a,c,action,cam in events:
        if action=='aircraft':
            plane=b.group('quinjet',[b.box('quinjet-fuselage',(0,0,0),(2.7,1.6,6),'#2c3b49'),b.box('quinjet-wings',(0,0,-.8),(10,.25,2.4),'#2c3b49'),b.box('quinjet-cockpit',(0,.5,1.2),(1.7,.5,2),'#597780')],(0,4,0));b.track(plane,'position',[-2,5,-3],[2,4,1],0,1)
            sc=shot(a,c,stuttgart()+[plane],[],[0,5,17],[0,4,0],'source_quinjet_swoops_over_plaza',bg='#152436')
        elif action=='flashback':
            office=[b.box('war-office-wall',(0,4,-5),(20,8,.3),'#514a3b'),b.box('war-table',(0,1.3,0),(5,.3,2.5),'#68523d')]
            steve=captain(pos=(-2,-.2,-1),yaw=.7,pose=sit(),shield=False,civilian=True)
            fury=person('nick-fury','#242422','#20211f','#614332','#312b24',pos=(2,-.2,-1),yaw=-.7,pose=sit(),parts=[part('eyepatch',(.3,.1,.68),(.35,.28,.04),'#171717','head')])
            sc=shot(a,c,office,[steve,fury],[0,4.8,13],[0,3.4,0],'source_steve_fury_table_flashback',bg='#5f5748')
        else:sc=cap_loki_fight(a,c,action,cam)
        s.append(sc)
    house=[b.box('house-wall',(0,4,-2),(15,8,.4),'#e3e0cf'),b.box('house-door',(0,2.4,-1.7),(2.3,4.8,.12),'#5a4d3e'),b.box('porch-floor',(0,-.2,1),(16,.4,7),'#c4ba9f')]
    for x in [-5,5]:house.append(b.box('porch-post',(x,3,3),(.35,6,.35),'#f3e7ce'))
    house.append(b.box('porch-rail',(0,1.5,4),(15,.25,.25),'#f3e7ce'))
    s.append(shot(135.667,138.667,house,[],[0,5,21],[0,3,-1],'source_steve_peggy_house_porch_exterior',bg='#c5c4a7'))
    steve=captain(pos=(-.7,0,0),yaw=math.pi/2,shield=False,civilian=True,pose={'head':[.12,0,0]})
    peggy=person('peggy-carter','#a4b7b7','#778f91','#dcbd9d','#35291e',pos=(.7,0,0),yaw=-math.pi/2,pose={'head':[.05,0,0]},parts=[part('peggy-long-hair',(0,-.2,-.6),(1.4,1.6,.3),'#35291e','head')])
    steve['sourcePose']['handTargets']={'left':[.7,3.5,-.4],'right':[.7,3.4,.5]}
    peggy['sourcePose']['handTargets']={'left':[-.7,3.3,.4],'right':[-.7,3.3,-.4]}
    s.append(shot(138.667,144.2,house,[steve,peggy],[0,4.8,7],[0,4.3,0],'source_steve_and_peggy_embrace_and_kiss',bg='#b29d81'))
    return s

def titan(pos=(1.5,0,0),yaw=-.5,blade=True,pose=None,keys=None):
    ps=[part('thanos-gold-cuirass',(0,3.2,.46),(1.4,1.2,.12),'#a98b4c'),part('thanos-helmet-brow',(0,.6,.3),(1.4,.24,1),'#aa914e','head')]
    for x in [-.7,.7]:ps.append(part('thanos-helmet-side',(x,.1,0),(.15,1.1,1.3),'#aa914e','head'))
    for bone in ['leftArm','rightArm']:ps.append(part('thanos-pauldron',(0,-.2,0),(.8,.65,.8),'#a98b4c',bone))
    for x in [-.3,0,.3]:ps.append(part('chin-line',(x,-.4,.68),(.035,.3,.035),'#654565','head'))
    if blade:
        weapon=b.thanos_blade('double-blade',(0,-1.52,0),rot=(0,0,0));weapon['bone']='rightArm';ps.append(weapon)
    if not blade:ps=[p for p in ps if not p['id'].startswith('thanos-helmet')]
    a=person('thanos','#3e3842','#4a3d35','#99779f','#99779f',pos,yaw,pose,keys,parts=ps,face='angry');a['scale']=1.2;a['sourceNoHair']=True
    return a

def thor_source(pos=(0,0,0),yaw=0,pose=None,keys=None,axe=True):
    ps=[part('thor-red-cape',(0,2.5,-.55),(1.8,4,.15),'#8d252c'),part('thor-long-hair',(0,-.2,-.55),(1.5,1.8,.35),'#ab8b54','head'),part('thor-beard',(0,-.4,.65),(.8,.6,.15),'#967946','head')]
    for x in [-.42,.42]:ps.append(dict(b.cyl('armor-disc',(x,3.35,.5),.45,.08,'#8f9694',rotation=[math.pi/2,0,0]),bone='root'))
    if axe:ps.append(dict(b.stormbreaker('stormbreaker',(0,-1.5,.25)),bone='rightArm'))
    return person('thor','#263341','#25313a','#d8b08b','#ab8b54',pos,yaw,pose,keys,parts=ps)

def wanda_source(pos=(-1.5,0,0),yaw=.35,pose=None,keys=None):
    return person('wanda','#76252e','#25202a','#dbbda0','#633a25',pos,yaw,pose,keys,parts=[part('wanda-long-hair',(0,-.2,-.58),(1.5,1.85,.35),'#633a25','head'),part('wanda-coat-left',(-.55,1.6,-.1),(.4,1.5,.6),'#76252e'),part('wanda-coat-right',(.55,1.6,-.1),(.4,1.5,.6),'#76252e')],face='angry')

def ruins(titan_world=False):
    n=[b.box('battle-ground',(0,-.3,0),(100,.6,100),'#665b4c' if titan_world else '#454b4c')]
    for i in range(44):
        side=-1 if i%2 else 1;x=side*(5+(i%7)*1.5);z=-4-(i//7)*3
        n.append(b.box('collapsed-concrete-'+str(i),(x,.3+(i%4)*.4,z),(1.4+(i%3),.6+(i%4)*.5,1.5),'#716456' if titan_world else '#647076',rotation=[i*.13,i*.7,i*.2]))
        if i%9==0:n.append(b.box('glow-small-fire',(x,1,z),(.5,1.4,.4),'#d88b49',rotation=[0,0,.2]))
    for i in range(9):n.append(b.box('distant-ruined-structure',((i-4)*7,5,-24),(3,10,3),'#7b7162' if titan_world else '#53616a',rotation=[.1,0,(i%3-1)*.2]))
    return n

def energy_attack(start,end,view='wide',thor=False,red=False):
    iron=tony(pos=(-3,0,.6),armor=True,pose={'rightArm':[-1.55,0,-.25],'leftArm':[-1.55,0,.25],'rootRotation':[0,math.pi/2,0]})
    iron['sourcePose']['handTargets']={'right':[-1.5,3.5,-.2],'left':[-1.5,3.5,1.2]}
    red_mark(iron)
    th=titan((2,0,0),-.6,pose={'rightArm':[-1.2,0,0],'leftArm':[-.6,0,0]})
    th['sourcePose']['handTargets']={'right':[2,3.5,.5]}
    weapon=next(p for p in th['costumeParts'] if p['id']=='double-blade')
    b.track(weapon,'rotation',[0,0,0],[0,0,(end-start)*math.tau*5],0,1,ease='linear')
    n=ruins();actors=[iron,th]
    for j in range(4):
        beam=line('glow-repulsor-beam',[-1.5,3.45+(j%2)*.1,-.2+(j//2)*1.4],[2,3.5,.5],.1,'#f5bd69')
        n.append(beam)
    if thor:
        a=thor_source((-4,0,-2),.5,pose={'rightArm':[-2.7,0,0],'leftArm':[-2.4,0,-.2]});actors.append(a)
        a['costumeParts'].append(dict(b.mjolnir('thor-left-mjolnir',(0,-1.52,0)),bone='leftArm'))
        a['sourcePose']['keys']={'rightArm':[[0,[-1.2,0,0]],[.5,[-2.7,0,0]],[1,[-2.7,0,0]]],'leftArm':[[0,[-.8,0,-.2]],[.5,[-2.4,0,-.2]],[1,[-2.4,0,-.2]]]}
        for j in range(5):n.append(b.box('glow-lightning',(-3+j*.15,3.5+j*.3,-1),(.12,1.2,.12),'#98d6ff',rotation=[0,0,.4*(-1 if j%2 else 1)]))
    cam=[0,5.2,22];target=[0,3,0]
    if view=='iron':cam=[2,4.9,3.8];target=[-3,3.7,.6];actors=[iron]
    if view=='thanos':cam=[3.2,5.4,5];target=[2,5,0];actors=[th]
    if view=='thor':cam=[-4,5,7];target=[-4,3.7,-2];actors=[a]
    return shot(start,end,n,actors,cam,target,'source_combined_attack_'+view,bg='#52616d')

def shield_break(start,end):
    cap=endgame_captain((-1.8,0,0),.5,pose={'leftArm':[-1.25,0,-.1],'rightArm':[-.4,0,.2],'rootRotation':[.2,.5,0]},keys={'rootRotation':[[0,[.1,.5,0]],[.5,[.3,.5,-.2]],[1,[.2,.5,0]]]})
    # Each shield ring loses the same sector at blade impact, leaving real empty space.
    shield=next(p for p in cap['costumeParts'] if p['id']=='cap-shield')
    colors=['#ba333c','#e2e2db','#ba333c','#2d4c82'];radii=[1.45,1.1,.78,.48]
    intact=copy.deepcopy(shield['children'])
    for p in intact:p['visible']=[0,.48]
    broken=[]
    for j,(diam,col) in enumerate(zip(radii,colors)):
        broken.append(dict(id='broken-shield-ring-'+str(j),shape='sector',size=[diam,.02,diam],position=[0,.02*j,0],angles=[.6,math.tau-.7],color=col,visible=[.48,1.01]))
    shield['children']=intact+broken
    th=titan((1.8,0,-.3),-.6,pose={'rightArm':[-.3,0,-.2]},keys={'rightArm':[[0,[-.3,0,-.2]],[.45,[-1.9,0,.1]],[.65,[-1.9,0,.1]],[1,[-1.2,0,0]]]})
    shard=b.box('shield-fallen-shard',(-1,3,1),(.55,.3,.16),'#ba333c',visible=[.48,1.01]);b.track(shard,'position',[-1,3,1],[-2,.1,2],.48,.85)
    return shot(start,end,ruins()+[shard],[cap,th],[0,4.3,17],[0,3,0],'source_thanos_strikes_and_breaks_caps_shield',bg='#52616d')

def wanda_break(start,end,aftermath=False):
    a=wanda_source(pose={'rightArm':[-1.4,0,-.2],'leftArm':[-1.4,0,.2]},keys={'rightArm':[[0,[-1.4,0,-.2]],[.45,[-1.8,0,-.6]],[1,[-1.3,0,-.4]]],'leftArm':[[0,[-1.4,0,.2]],[.45,[-1.8,0,.6]],[1,[-1.3,0,.4]]]})
    th=titan((2,0,0),-.7,blade=False,pose={'rightArm':[-1,0,0],'leftArm':[-1,0,0]})
    n=ruins();blade=b.thanos_blade('splitting-blade',(0,3.5,.6),rot=(0,0,.7),snapped=True)
    intact=b.thanos_blade('intact-blade-before-break',(0,3.5,.6),rot=(0,0,.7))
    for ch in intact['children']:ch['visible']=[0,0 if aftermath else .45]
    n.append(intact)
    for i,ch in enumerate(blade['children']):
        if ch['shape']=='box' and not ch['id'].endswith('spark'):
            ch['visible']=[0 if aftermath else .45,1.01]
            direction=-1 if i==0 else 1
            b.track(ch,'position',ch['position'],[direction*2.5,-3.2,.5],0 if aftermath else .45,1)
            b.track(ch,'rotation',ch.get('rotation',[0,0,0]),[.5,0,direction*1.7],0 if aftermath else .45,1)
        else:ch['visible']=[0 if aftermath else .35,.4 if aftermath else .65]
    n.append(blade)
    a['sourcePose']['handTargets']={'right':[-.4,3.6,1],'left':[-2.3,3.6,1]}
    for side,hand in [('right',[-.4,3.6,1]),('left',[-2.3,3.6,1])]:
        ray=line('glow-wanda-force-'+side,hand,[0,3.5,.6],.07,'#ec6255');ray['visible']=[0,.7];n.append(ray)
    return shot(start,end,n,[a,th],[0,7,21] if aftermath else [-1.5,5,5.5],[0,1.5,0] if aftermath else [-1.5,4,0],'source_blade_halves_fall' if aftermath else 'source_wanda_snaps_double_blade',bg='#52616d')

def battle_and_helmets():
    intro=energy_attack(144.2,147.633,'wide');intro['actors']=intro['actors'][1:];intro['props'][0]['nodes']=[n for n in intro['props'][0]['nodes'] if not n['id'].startswith('glow-repulsor')];intro['cameraTarget']=[2,3,0]
    s=[intro]
    table=[(147.633,148.6,'iron'),(148.6,149.767,'wide'),(149.767,150.633,'thanos'),(155.567,158.3,'thor'),(158.3,158.667,'wide'),(158.667,159.7,'iron'),(159.7,160.867,'wide'),(160.867,161.733,'thanos'),(161.733,162.7,'iron'),(162.7,163.867,'wide'),(163.867,164.733,'thanos'),(165.833,166.433,'wide'),(166.433,166.967,'thanos'),(166.967,168.067,'iron'),(168.067,169.233,'wide'),(169.233,170.1,'thanos'),(170.1,172,'wide'),(172,172.367,'thanos')]
    s += [energy_attack(a,c,v,thor=a>=155.567) for a,c,v in table]
    s.append(shield_break(150.633,155.567));s.append(energy_attack(164.733,165.833,'thor',thor=True));s.append(wanda_break(172.367,173.167));s.append(wanda_break(173.167,175.52,True));s.append(shot(175.52,176.933,b.env_hall_of_armor(),[tony()],[0,4.8,17],[0,3.3,0],'source_tony_lab_before_crew_insert',bg='#58676f'))
    # Behind-the-scenes insert: two crew members beside armor racks.
    crew=[person('crew-black-polo','#262b29','#b09a7c','#c2a280',pos=(-1.3,0,0)),person('crew-gray-shirt','#737b7d','#30383d','#d2ae8c',pos=(1.3,0,0),yaw=.3)]
    s.append(shot(176.933,177.367,b.env_hall_of_armor(),crew,[0,4.7,14],[0,3,0],'source_armor_workshop_crew_insert',bg='#58676f'))
    ton=tony();ton['sourcePose']['handTargets']={'left':{'keys':[[0,[-1.4,5.2,.4]],[.5,[-1.3,4.8,.5]],[1,[-1.1,4.3,.4]]]},'right':{'keys':[[0,[1.4,5.2,.4]],[.5,[1.3,4.8,.5]],[1,[1.1,4.3,.4]]]}};ton['sourcePose']['keys']={'rightArm':[[0,[-2.4,0,.2]],[.5,[-.9,0,.2]],[1,[-.2,0,0]]],'head':[[0,[-.15,0,0]],[1,[0,.15,0]]]}
    back_suits=[red_mark(tony((x,0,-4.4),armor=True),metal=i<2) for i,x in enumerate([-4.2,-1.4,1.4,4.2])]
    s.append(shot(177.367,180.367,b.env_hall_of_armor(),[ton]+back_suits,[0,4.8,17],[0,3.3,0],'source_tony_gestures_in_armor_workshop',bg='#58676f'))
    n=b.env_hall_of_armor();armors=[]
    for i,x in enumerate([-4.2,-1.4,1.4,4.2]):
        a=tony((x,0,-4.4),armor=True);a['id']='armor-mark-'+str(i+1);a['color']=['#a5aba8','#9b863b','#92312d','#92312d'][i];armors.append(a)
        red_mark(a,metal=i<2)
    crushed=b.group('crushed-mark3-helmet',[b.box('crushed-shell',(0,.22,0),(1.15,.35,.9),'#8b3431',rotation=[0,.2,.15]),b.box('crushed-faceplate',(0,.4,.1),(.8,.15,.6),'#c4a46b',rotation=[.3,0,-.15])],(1.4,0,-3.4));n.append(crushed)
    s.append(shot(180.367,183.433,n,armors,[0,5,22],[0,3,-4],'source_hall_of_armor_mark3_two_helmets',bg='#58676f'))
    s.append(shot(183.433,192.533,n,armors,[1.4,4.5,12],[1.4,2.8,-4],'source_mark3_helmet_floor_highlight',bg='#58676f'))
    # Iron Monger's earlier crushing action is shown, rather than two idle suits.
    iron=red_mark(tony((-1,0,0),armor=True));iron['sourcePose']['base']={'rootRotation':[.1,0,0]}
    monger=person('iron-monger','#596269','#3d484e','#707a7c','#707a7c',pos=(1,0,-.2),pose={'rightArm':[-1.4,0,-.4]},keys={'rightArm':[[0,[-1.1,0,-.3]],[.45,[-1.7,0,-.6]],[1,[-1.7,0,-.6]]]},parts=[part('monger-chest',(0,3.1,.5),(1.7,1.7,.3),'#6b7478'),part('monger-reactor',(0,3.2,.7),(.55,.55,.08),'#d9f5ff')]);monger['scale']=1.4;monger['sourceNoHair']=True
    for bone in ['leftArm','rightArm']:monger['costumeParts'] += [part('monger-bulky-shoulder',(0,-.2,0),(1.2,1,1.2),'#59656a',bone),part('monger-bulky-forearm',(0,-1.1,0),(.95,.85,.95),'#515d62',bone)]
    monger['sourcePose']['handTargets']={'left':{'keys':[[0,[-.5,4.4,.8]],[.4,[-1,4.5,1.1]],[1,[-1,4.45,1.1]]]}}
    monger['sourceMask']=True
    for x in [-.3,.3]:monger['costumeParts'].append(part('monger-eye',(x,.1,.68),(.35,.13,.05),'#d4f4f5','head'))
    for p in iron['costumeParts']:
        if p['id']=='helmet-faceplate':b.track(p,'scale',[1,1,1],[.8,.65,1],.4,.65)
    s.append(shot(192.533,202.267,ruins(),[iron,monger],[0,4.8,16],[0,3.5,0],'source_iron_monger_grips_and_crushes_mark3_helmet',bg='#263746'))
    s.append(shot(202.267,206.967,n,armors,[0,5,22],[0,3,-4],'source_return_to_preserved_crushed_helmet',bg='#58676f'))
    s.append(shot(206.967,210,ruins(True),[titan(blade=False)],[2,5.7,8],[1.5,5.1,0],'source_thanos_recognizes_stark_intro',bg='#b1734b'))
    return sorted(s,key=lambda sc:sc['start'])

def scarred_tony(pos=(0,0,0)):
    a=red_mark(tony(pos,armor=True,open_mask=True))
    a['costumeParts']=[p for p in a['costumeParts'] if not p['id'].startswith('helmet')]
    a['costumeParts'] += [part('battle-cheek-scratch',(-.4,-.06,.68),(.05,.3,.025),'#895445','head',[0,0,-.25])]
    return a

def thanos_tony_respect():
    s=[]
    s.append(shot(210,211.6,ruins(True),[scarred_tony()],[0,4.9,7],[0,4.5,0],'source_injured_tony_titan_closeup',bg='#b1734b'))
    s.append(iron_flight(211.6,213.667))
    qiron=red_mark(tony(armor=True,pose={'position':[0,1,0],'rightArm':[-.6,0,.2],'leftArm':[-.6,0,-.2]}));qiron['costumeParts'] += [dict(b.cyl('glow-qship-boot-thruster',(0,-2.5,0),.25,1.2,'#a8ddff'),bone=side) for side in ['leftLeg','rightLeg']]
    s.append(shot(213.667,217.867,[b.box('qship-wall',(0,5,-4),(20,10,.3),'#24272d')],[qiron],[0,4.7,8],[0,4.1,0],'source_ironman_inside_qship',bg='#192b39'))
    gauntlet=b.group('thanos-gauntlet',[b.box('gold-palm',(0,0,0),(2.2,.9,2.4),'#b39454')]+[b.box('gold-finger',((i-1.5)*.52,0,1.65),(.43,.8,1.4),'#b39454') for i in range(4)]+[b.cyl('space-stone',(0,.55,0),.45,.15,'#51b2d8')],(0,3,0))
    s.append(shot(217.867,220.4,ruins(True)+[gauntlet],[],[0,6,7],[0,3,0],'source_thanos_gauntlet_space_stone_closeup',bg='#b1734b'))
    suits=[]
    for i in range(7):
        a=tony(pos=((i%4-1.5)*3,0,-(i//4)*4),armor=True)
        a['id']='iron-legion-'+str(i);a['sourcePose']['keys']={'position':[[0,a['position']],[1,[a['position'][0],6+i*.2,a['position'][2]]]]};suits.append(a)
    harbor=[b.box('harbor-floor',(0,-.2,0),(40,.4,30),'#263843')]
    for x in [-10,0,10]:harbor.append(b.box('harbor-gantry',(x,9,-7),(.4,18,.5),'#637e8b'))
    harbor.append(b.box('harbor-crossbeam',(0,16,-7),(25,.5,.5),'#637e8b'))
    s.append(shot(220.4,226.4,harbor,suits,[0,8,27],[0,6,0],'source_iron_legion_suits_launch_from_harbor',bg='#1d3547'))
    s.append(iron_flight(226.4,228.467))
    s.append(shot(228.467,230.467,ruins(True),[scarred_tony()],[0,4.8,15],[0,3.1,0],'source_tony_stands_alone_on_titan',bg='#b1734b'))
    hud=scarred_tony();n=ruins(True)
    for x in [-1.7,1.7]:n.append(b.box('hud-edge',(x,4.6,2),(.06,3,.03),'#59a7ca'))
    s.append(shot(230.467,231.467,n,[hud],[0,4.9,5.7],[0,4.55,0],'source_tony_inside_helmet_blue_hud',bg='#233b4b'))
    s.append(shot(231.467,232.767,ruins(True),[titan(blade=False)],[2,5.7,8],[1.5,5.1,0],'source_thanos_titan_closeup',bg='#b1734b'))
    nat=person('natasha-wakanda','#283139','#253039','#d4b394','#c1a46c',parts=[part('natasha-bob',(0,.05,-.55),(1.5,1.4,.35),'#c1a46c','head')])
    s.append(shot(232.767,233.467,b.env_wakanda_savanna(),[nat],[0,4.8,7],[0,4.5,0],'source_natasha_wakanda_closeup',bg='#86b5bd'))
    # The source shows Outriders, rather than Thor, charging Wakanda's barrier.
    aliens=[];field=source_savanna()
    for i in range(8):
        x=(i%4-1.5)*2.5;z=-(i//4)*4-5
        alien=person('outrider-'+str(i),'#343d36','#303932','#3a443c','#3a443c',pos=(x,0,z),mask=True,pose={'rootRotation':[1.05,0,0],'head':[-1.05,0,0]},parts=[part('alien-jaw',(0,-.25,.7),(.9,.3,.25),'#5d6557','head')])
        alien['sourceNoHair']=True;alien['sourcePose']['stride']={'rate':12,'amplitude':.9};alien['sourcePose']['keys']={'position':[[0,[x,0,z]],[.75,[x,0,.2]],[1,[x,-.2,.3]]]}
        for side in [-1,1]:alien['costumeParts'].append(part('outrider-extra-limb',(side*.8,2,-.4),(.4,2,.4),'#343d36',rotation=[.5,0,side*.5]))
        aliens.append(alien)
    barrier=b.box('wakanda-force-barrier',(0,3,1),(24,6,.04),'#58b9d4',alpha=.25);field.append(barrier)
    for i in range(7):field.append(line('glow-barrier-spark-'+str(i),[(i-3)*2,1,1],[(i-3)*2+.4,4,1],.04,'#97d8ff'))
    s.append(shot(233.467,235.767,field,aliens,[-9,4,14],[0,2,-1],'source_outriders_charge_wakanda_force_barrier',bg='#a3b9b6'))
    # Tony fires, closes the gap, is struck, and recoils; the source then shows
    # Thanos' power-stone blast and the nano shield that absorbs it.
    for a,c,act in [(235.767,235.967,'fire'),(235.967,238.3,'grip'),(238.3,238.767,'tony'),(238.767,239.6,'wide'),(239.6,240.5,'power'),(240.5,241.567,'shield'),(241.567,243.167,'thanos')]:
        iron=scarred_tony((-2,0,0));th=titan((2,0,0),blade=False);nodes=ruins(True);cam=[0,5,18];target=[0,3.4,0]
        if act=='fire':
            iron['sourcePose']['handTargets']={'left':[-.8,3.5,.5],'right':[-.8,3.5,-.5]}
            nodes += [line('glow-titan-repulsor',[-.8,3.5,z],[2,3.5,z],.12,'#a7c7ff') for z in [-.5,.5]]
        if act=='grip':
            th['sourcePose']['handTargets']={'left':{'keys':[[0,[.7,4.4,.4]],[.35,[-1.5,4.5,.6]],[.7,[-1.5,4.5,.6]],[1,[.4,4,.7]]]}}
            iron['sourcePose']['keys']={'rootRotation':[[0,[0,0,0]],[.7,[.2,0,-.1]],[1,[.25,0,-.6]]]}
        if act in ['tony','wide']:
            th=None;iron['sourcePose']['keys']={'rootRotation':[[0,[.2,0,-.3]],[1,[0,0,0]]],'position':[[0,[-2,-.5,0]],[1,[-2,0,0]]]}
            if act=='tony':cam=[-2,4.8,7];target=[-2,4.3,0]
        if act in ['power','shield','thanos']:
            th['sourcePose']['handTargets']={'left':[.3,3.7,.8]}
            glove=part('power-gauntlet',(0,-1.4,0),(.8,.6,.9),'#a08a54','leftArm');th['costumeParts'].append(glove)
            th['costumeParts'].append(part('glow-power-stone',(0,-1.5,.5),(.25,.25,.05),'#ba72ef','leftArm'))
            if act in ['power','shield']:nodes.append(line('glow-power-stone-blast',[.3,3.7,.8],[-2,3.5,.8],.2,'#b273f7'))
            if act=='shield':nodes.append(b.box('nano-shield',(-1.3,3,.8),(.3,3.5,2.2),'#763b35',rotation=[0,0,.2]))
            if act=='thanos':iron=None;cam=[2,5.4,8];target=[2,4.9,0]
        s.append(shot(a,c,nodes,[x for x in [iron,th] if x],cam,target,'source_titan_tony_thanos_'+act,bg='#b0a18a'))
    return s
    return s

def line(id,p,q,width=.04,color='#d9dfe4'):
    dx,dy,dz=[b-a for a,b in zip(p,q)];length=math.sqrt(dx*dx+dy*dy+dz*dz)
    return b.cyl(id,[(a+b)/2 for a,b in zip(p,q)],width,length,color,rotation=[math.atan2(dz,max(.0001,math.hypot(dx,dy))),0,-math.atan2(dx,dy)])

def shaft():
    n=[b.box('shaft-back',(0,5,-3),(13,24,.3),'#727d7c')]
    for x in [-3.4,3.4]:n.append(b.box('shaft-rail',(x,5,-2.5),(.12,25,.16),'#aab5b7'))
    for y in range(-6,18,3):n.append(b.box('shaft-beam',(0,y,-2.6),(7,.15,.15),'#aab5b7'))
    return n

def web_rescue(start,end,view='shaft'):
    nodes=shaft();car=b.group('elevator-cabin',[b.box('elevator-shell',(0,0,0),(4.2,3.4,3),'#aeb7b8'),b.box('elevator-front',(0,0,1.55),(3.8,3,.08),'#6b7679')],(0,3,0));b.track(car,'position',[0,4,0],[0,.5,0],0,.65);nodes.append(car)
    # Curved strand contacts the elevator corner, then holds its stopped position.
    points=[[-2.7,6,1.7],[-2.2,5.8,1.7],[-1.6,5.2,1.7],[-.7,4.2,1.7],[.5,3.2,1.7],[2.1,2.2,1.5]]
    for i,(p,q) in enumerate(zip(points,points[1:])):
        strand=line('curving-web-'+str(i),p,q,.045);strand['visible']=[.12+i*.06,1.01]
        p0=[p[0],p[1]+3.5*i/(len(points)-1),p[2]];q0=[q[0],q[1]+3.5*(i+1)/(len(points)-1),q[2]]
        early=line('early',p0,q0,.045)
        b.track(strand,'position',early['position'],strand['position'],0,.65)
        b.track(strand,'rotation',early['rotation'],strand['rotation'],0,.65)
        b.track(strand,'scale',[1,early['size'][1]/strand['size'][1],1],[1,1,1],0,.65)
        nodes.append(strand)
    sp=spider(pos=(-2.7,1.5,1.5),pose={'rootRotation':[0,.3,.4],'rightArm':[-1.5,0,.2],'leftArm':[-2.1,0,0],'leftLeg':[-.5,0,-.2],'rightLeg':[.7,0,.2]})
    sp['sourcePose']['handTargets']={'right':points[0]}
    cam=[0,7,20];target=[0,4,0]
    if view=='spider':cam=[-3,6.6,8];target=[-2.7,5.8,1.5]
    return shot(start,end,nodes,[sp],cam,target,'source_spider_curved_web_halts_falling_elevator_'+view,bg='#6e7779')

def elevator_people(start,end,ned=False):
    n=[b.box('elevator-wall',(0,4,-3),(12,8,.2),'#ab9e7b')]
    if ned:
        a=person('ned','#d3a337','#686d66','#b98b67','#23211f',pose={'leftArm':[-.6,0,-.8],'rightArm':[-.6,0,.8]},parts=[part('bucket-hat',(0,.75,0),(1.7,.5,1.65),'#d3caab','head')],face='shocked');actors=[a]
    else:
        actors=[person('teacher','#d1a542','#5a5a4a','#d9bb9a','#3b2d20',pos=(1,0,0),pose={'leftArm':[-.8,0,-.5],'rightArm':[-.8,0,.5]},face='shocked'),person('student','#b33338','#404c55','#b88b68','#26221d',pos=(-1.2,0,0),face='shocked')]
    
    if ned:
        a['sourcePose']['handTargets']={'left':[-2,2.5,0],'right':[2,2.5,0]}
        n += [b.box('elevator-rail',(0,2.5,-.1),(8,.1,.1),'#c3c3a9')]
    else:
        teacher,student=actors;teacher['glasses']=True
        teacher['costumeParts'] += [part('teacher-white-shirt',(0,3,.45),(.8,1.7,.05),'#e5e5d8'),part('teacher-blue-tie',(0,3,.5),(.18,1.4,.05),'#354e73')]
        student['sourcePose']['handTargets']={'right':[1,3,.55]}
        teacher['sourcePose']['handTargets']={'left':[-.5,3.5,.3],'right':[2.7,3.3,.3]}
    return shot(start,end,n,actors,[0,4.8,10 if not ned else 7],[0,4,0],'source_ned_reacts_in_falling_elevator' if ned else 'source_elevator_occupants_scream',bg='#b0a280')

def web_control():
    s=[]
    lake=winter_city()+[b.box('lake',(0,-.1,2),(70,.2,50),'#244557')]
    a=spider(pose={'position':[0,1,0],'leftArm':[-2.6,0,0],'rightArm':[-.7,0,.4],'leftLeg':[-.7,0,0],'rightLeg':[.5,0,0]},web=True,keys={'position':[[0,[-1,1,0]],[1,[1,2,0]]]})
    s.append(shot(243.167,248.833,lake,[a,spider((-3,1,-1),pose={'leftArm':[-2.6,0,0]},web=True),spider((3,2,-2),pose={'leftArm':[-2.6,0,0]},web=True)],[0,5,19],[0,3,0],'source_spider_swing_above_water_at_night',bg='#162537'))
    alley=[b.box('alley-floor',(0,-.2,0),(16,.4,22),'#6c6860'),b.box('brick-back',(0,5,-5),(18,10,.4),'#755d4d')]
    tobey=spider();tobey['sourceMask']=False;tobey['hair']='#66503c';tobey['skin']='#dab89a';tobey['hair']='#66503c';tobey['costumeParts']=[p for p in tobey['costumeParts'] if 'eye' not in p['id']]
    tobey['sourcePose']['handTargets']={'left':[-1.4,3.4,1.5],'right':[1.4,3.4,1.5]}
    straight=[line('straight-web-left',[-1.4,3.4,1.5],[-2,3.4,6],.035),line('straight-web-right',[1.4,3.4,1.5],[2,3.4,6],.035)]
    s.append(shot(248.833,250.133,alley+straight,[tobey],[0,4.6,9],[0,3.7,0],'source_tobey_fires_two_straight_webs',bg='#34444c'))
    venom=person('venom','#14191c','#14191c','#14191c','#14191c',mask=True,parts=[part('venom-eye-l',(-.35,.15,.69),(.5,.25,.05),'#deded8','head'),part('venom-eye-r',(.35,.15,.69),(.5,.25,.05),'#deded8','head')],pose={'leftArm':[-.8,0,-.8],'rightArm':[-.8,0,.8]})
    webnet=[line('venom-web-'+str(i),[-2,1+i*.6,.8],[2,4-i*.4,.8],.03) for i in range(6)]
    s.append(shot(250.133,250.9,alley+webnet,[venom],[0,4.6,10],[0,3,0],'source_venom_trapped_in_web_corner',bg='#34444c'))
    s.append(shot(250.9,251.833,alley+straight,[tobey],[0,4.6,9],[0,3.7,0],'source_tobey_returns_after_web_trap',bg='#34444c'))
    park=[b.box('park-grass',(0,-.2,0),(40,.4,30),'#74a64f'),b.box('park-path',(0,.02,0),(5,.04,25),'#acb4a5')]
    for a,c in [(251.833,253.5),(253.5,254.733)]:
        girl=person('park-bystander','#e7e5d7','#d8b652','#dfbf9b','#b4a06e',pos=(2.5,0,-3));girl['sourcePose']['handTargets']={'left':[2.15,5.1,-3],'right':[2.85,5.1,-3]};girl['costumeParts'].append(part('basketball',(0,5.3,0),(.7,.7,.7),'#bc743d'))
        sp=spider(pose={'rightArm':[-.6,0,.5]},keys={'rightArm':[[0,[-.3,0,.3]],[.6,[-1,0,.8]],[1,[-.5,0,.5]]]})
        s.append(shot(a,c,park,[sp,girl],[0,4.9,9],[0,4,0],'source_spider_explains_web_tricks_in_park',bg='#9fc6cb'))
    scaffold=winter_city()
    for x in [-4,0,4]:scaffold.append(b.box('scaffold-upright',(x,5,-2),(.1,12,.1),'#9eabac'))
    scaffold.append(b.box('scaffold-platform',(0,-.1,0),(12,.2,6),'#6f7d84'))
    s.append(shot(254.733,256.467,scaffold,[spider((-3,0,0),pose={'leftLeg':[-.6,0,-.2],'rightLeg':[.6,0,.2]}),spider((0,0,0),pose={'leftArm':[-.7,0,-.4],'rightArm':[-.7,0,.4]}),spider((3,0,0),pose={'leftLeg':[-.5,0,0],'rightLeg':[.4,0,0]})],[0,5.5,22],[0,3,0],'source_three_spiders_on_scaffolding',bg='#162537'))
    def hoodie_test(a,c):
        sp=spider();sp['color']='#d7ad35';sp['costumeParts']=[p for p in sp['costumeParts'] if not p['id'].startswith(('front','back','blue-'))];sp['sourcePose']['keys']={'rightArm':[[0,[-.3,0,0]],[.3,[-1.55,0,.1]],[.65,[-1.55,0,.1]],[1,[-.4,0,0]]],'position':[[0,[0,0,0]],[.6,[.5,.6,0]],[1,[1,0,0]]]}
        wall=[b.box('testing-wall',(0,5,-3),(20,10,.3),'#b9c1b8'),b.box('testing-floor',(0,-.2,0),(25,.4,15),'#c2c7b9'),line('test-web',[1,3,1],[2,5,-2],.035)]
        return shot(a,c,wall,[sp],[0,5,20],[0,3.3,0],'source_yellow_hoodie_spider_tests_web_modes',bg='#a8bcb8')
    s.append(hoodie_test(256.467,260.867))
    monument=[b.box('monument-wall',(0,3,-2),(20,25,.3),'#c3bba5')]
    crouch=spider(pose={'rootRotation':[0,0,.2],'leftArm':[-1.9,0,0],'rightArm':[-1.3,0,.2],'leftLeg':[-1,0,-.2],'rightLeg':[.7,0,.2]})
    crouch['sourcePose']['base']={'position':[0,0,-.3],'rootRotation':[0,math.pi,0]}
    crouch['sourcePose']['handTargets']={'left':[-1,4.3,-1.82],'right':[1,3.5,-1.82]}
    crouch['sourcePose']['footTargets']={'left':[-.8,1,-1.82],'right':[.8,1.8,-1.82]}
    for a,c,cam,label in [(260.867,261.933,[0,8,16],'source_spider_clings_to_monument'),(261.933,263.867,[1,5,7],'source_spider_adjusts_wrist_shooter'),(263.867,265.433,[0,5,9],'source_spider_fires_toward_elevator'),(265.433,265.8,[0,16,3],'source_spider_monument_overhead')]:
        actor=copy.deepcopy(crouch);nodes=copy.deepcopy(monument)
        actor['sourcePose']['base']['head']=[-1.5,0,0]
        if a in [261.933,263.867]:actor['sourcePose']['base']['head']=[-.3,-1.2,0];cam=[5,5,3]
        if a==263.867:
            actor['sourcePose']['handTargets']['right']={'keys':[[0,[1,3.5,-1.82]],[.3,[1,4,.7]],[1,[1,4,.7]]]}
            web=line('monument-fired-web',[1,4,.7],[4,2,8],.035);web['visible']=[.3,1.01];nodes.append(web)
        s.append(shot(a,c,nodes,[actor],cam,[0,4,-.3],label,bg='#b7b6a2'))
    window=[b.box('window-left',(-6,5,-2),(8,20,.3),'#c3bba5'),b.box('window-right',(6,5,-2),(8,20,.3),'#c3bba5'),b.box('window-top',(0,10,-2),(4,8,.3),'#c3bba5'),b.box('window-bottom',(0,-1,-2),(4,3,.3),'#c3bba5')]
    for i in range(8):
        shard=b.box('falling-glass-shard',((i%4-1.5)*.4,4+(i//4)*.4,0),(.3,.2,.03),'#b9d9de');b.track(shard,'position',shard['position'],[shard['position'][0]*2,.2,1],0,1);window.append(shard)
    diver=copy.deepcopy(crouch);diver['sourcePose'].pop('handTargets',None);diver['sourcePose'].pop('footTargets',None);diver['sourcePose']['keys']={'position':[[0,[0,1.6,0]],[1,[0,1.6,-3]]],'rootRotation':[[0,[-1.2,0,0]],[1,[-1.2,0,0]]]}
    s.append(shot(265.8,266.1,window,[diver],[0,5,10],[0,3,0],'source_spider_breaks_monument_window',bg='#899894'))
    for a,c,v in [(266.1,266.867,'shaft'),(266.867,267.367,'spider'),(268.3,270.767,'shaft'),(270.767,271.267,'spider')]:s.append(web_rescue(a,c,v))
    s.append(elevator_people(267.367,267.867));s.append(elevator_people(267.867,268.3,True));s.append(elevator_people(271.267,271.767));s.append(elevator_people(271.767,272.1,True))
    s.append(hoodie_test(272.1,273.133));jump=hoodie_test(273.133,275.133);jump['actors'][0]['sourcePose']['keys']['position']=[[0,[0,0,0]],[.5,[0,2,-1]],[1,[0,3,-2]]];s.append(jump)
    intro=copy.deepcopy(next(sc for sc in cap_scale_armor() if sc['start']==284.067));intro.update(start=275.133,duration=1.734,source_interval=[275.133,276.867],label='source_bearded_steve_wakanda_intro');s.append(intro)
    return sorted(s,key=lambda sc:sc['start'])

def cap_scale_armor():
    s=[]
    hela=person('hela','#182a27','#172822','#d0c6ad','#111e1c',parts=[part('hela-horn',(x,1.1,0),(.1,2,.12),'#15251f','head',[0,0,ang]) for x,ang in [(-.6,-.65),(-.3,-.3),(.3,.3),(.6,.65)]])
    s.append(shot(276.867,278.367,ruins(),[hela],[0,5,8],[0,4.8,0],'source_hela_costume_comic_insert',bg='#8ea3a0'))
    def iw():
        a=captain((0,0,0),0,shield=False)
        a['sourceNoHair']=True;a['hair']='#5d4a39';a['color']='#293b44';a['pants']='#28373d';a['costumeParts']=[p for p in a['costumeParts'] if not any(k in p['id'] for k in ['helmet','chest-star','red-belt','white-belt'])]
        a['costumeParts'] += [part('steve-beard',(0,-.4,.64),(.75,.5,.15),'#66513d','head'),part('steve-swept-hair-top',(0,.7,-.1),(1.5,.45,1.4),'#5d4a39','head'),part('steve-hair-back',(0,.1,-.6),(1.5,1.3,.25),'#5d4a39','head'),part('steve-hair-side-l',(-.65,.2,0),(.2,1,.6),'#5d4a39','head'),part('steve-hair-side-r',(.65,.2,0),(.2,1,.6),'#5d4a39','head'),part('torn-outer-armor-l',(-.55,3,.45),(.3,1.8,.08),'#20343e'),part('torn-outer-armor-r',(.55,3,.45),(.3,1.8,.08),'#20343e')]
        for j in range(6):
            for i in range(5):a['costumeParts'].append(dict(b.cyl('underlayer-scale',((i-2)*.2+(j%2)*.1,2.5+j*.17,.46),.21,.025,'#80949a',rotation=[math.pi/2,0,0]),bone='root'))
        return a
    cap=iw();pan=person('tchalla','#151c24','#151c24','#714a32',pos=(-2.6,0,0),costume='panther');pan['sourceMask']=False;pan['costumeParts']=[p for p in pan['costumeParts'] if p['id']=='panther-necklace']
    nat=person('natasha','#29353d','#29353d','#d7b797','#c3ab72',pos=(2.6,0,0))
    for a,c,close,comic in [(278.367,281.367,False,True),(281.367,281.933,False,True),(281.933,284.067,False,True),(284.067,284.367,False,False),(284.367,286.6,False,False),(286.6,288.867,True,False),(288.867,289.6,False,False),(289.6,291.867,True,False),(291.867,292.6,False,False),(292.6,296.067,True,False),(296.067,299.067,True,False)]:
        actors=[copy.deepcopy(cap),copy.deepcopy(pan),copy.deepcopy(nat)]
        if comic:
            classic=captain(pos=(0,1.5,3.2),yaw=0,pose={'leftArm':[-1.25,0,-.1],'rightArm':[-1.5,0,0]});classic['scale']=.6;actors.append(classic)
        nodes=b.env_wakanda_savanna()
        if comic:
            nodes += [b.box('comic-comparison-card',(0,3.5,3),(4.5,4.5,.06),'#e6e6db'),b.box('comic-blue-canton',(-1,4.7,3.05),(2.4,1.6,.03),'#3e587a')]
            for j in range(6):nodes.append(b.box('comic-red-flag-stripe',(0,1.5+j*.65,3.05),(4.4,.25,.03),'#ae3b3e'))
            for x in [-1.8,-1.1,-.4]:
                for y in [4.3,4.8,5.3]:nodes.append(b.box('comic-white-star',(x,y,3.08),(.16,.16,.02),'#eceee5',rotation=[0,0,.7]))
            nodes += [b.box('comic-red-arrow',(1.4,4.5,4),(.12,1.2,.04),'#c73536',rotation=[0,0,.4]),dict(id='comic-arrow-tip',shape='wedge',position=[1.1,3.8,4],size=[.6,.6,.03],rotation=[0,0,math.pi],color='#c73536')]
        if a==284.367:
            bucky=person('bucky','#34433f','#2e3b37','#cab494','#3b2d26',parts=[part('bucky-long-hair',(0,-.15,-.6),(1.5,1.9,.3),'#3b2d26','head'),part('bucky-tactical-vest',(0,3,.45),(1.4,1.6,.1),'#2e3937')])
            war=person('war-machine','#475759','#3e4c51','#8d9b9d','#8d9b9d',pos=(-2,0,-3),mask=True,parts=[part('war-machine-eyes',(0,.1,.7),(1,.15,.03),'#d2e5e7','head'),part('war-machine-shoulder-gun',(.8,4,-.2),(.4,.4,2),'#28363b')]);actors=[bucky,war]
        s.append(shot(a,c,nodes,actors,[0,4.7,7] if close else [0,5,15],[0,3.4,0] if close else [0,3.2,0],'source_cap_battle_damage_exposes_scale_underlayer'+('_comic_comparison' if comic else ''),bg='#95b7bd'))
    return s

def rooftop():
    n=[b.cyl('stark-helipad',(0,-.1,0),18,.2,'#919a9d'),b.box('stark-rooftop-wall',(6,4,-5),(5,8,3),'#697681')]
    for x in [-14,-7,0,7,14]:n.append(b.box('distant-tower',(x,6,-20),(4,12,4),'#a6b1b6'))
    return n

def wormhole_shot(start,end,view='loki'):
    n=[b.box('space-background',(0,5,-15),(80,50,.3),'#09152c')]
    # Nested irregular blue arcs form the observed wormhole's depth.
    for k in range(5):
        for j in range(16):
            theta=j*math.tau/16;r=2+k*1.3
            n.append(b.box('wormhole-arc',(math.cos(theta)*r,4+math.sin(theta)*r,-7-k),(.8,.12,.08),['#1a3e6f','#255378','#367b91'][k%3],rotation=[0,0,theta+math.pi/2]))
    lok=loki_source((0,0,0),0,pose={'rootRotation':[0,0,-.7],'leftArm':[-.5,0,-.4],'rightArm':[-.4,0,.4]})
    lok['costumeParts']=[p for p in lok['costumeParts'] if 'horn' not in p['id'] and p['id']!='loki-scepter']
    lok['sourcePose']['keys']={'position':[[0,[0,.5,0]],[1,[0,-.5,-1.5]]],'rootRotation':[[0,[0,0,-.7]],[1,[0,.2,-1.3]]]}
    thor=thor_source((2,0,-1),0,pose={'rootRotation':[0,0,.5],'rightArm':[-2.8,0,0]},axe=False)
    hammer=b.mjolnir('thor-space-hammer',(0,-1.52,0));hammer['bone']='rightArm';thor['costumeParts'].append(hammer)
    actors=[lok,thor] if view=='wide' else [thor] if view=='thor' else [lok]
    cam=[0,5,30] if view=='wide' else [2,4.8,7] if view=='thor' else [0,4.8,7]
    target=[-.23,4.09,-1] if view=='thor' else [0,4,0]
    if view=='loki':cam=[3,4.06,6];target=[3,4.06,0]
    sc=shot(start,end,n,actors,cam,target,'source_wormhole_fall_'+view,bg='#10233f')
    if view=='loki':sc['cameraEndPosition']=[4.4,.75,3.6];sc['cameraEndTarget']=[4.4,.75,-2.4]
    return sc

def loki_wormhole():
    s=[]
    # The previous detail's final battle shot remains visible under the next hook.
    cap=endgame_captain((0,0,0),0,shield=False);cap['costumeParts'] += [part('damaged-scale',(0,3,.44),(1.2,1.5,.06),'#667f89')]
    s.append(shot(299.067,301.92,ruins(),[cap],[0,4.8,8],[0,4,0],'source_cap_scale_armor_final_battle_closeup',bg='#53616a'))
    for a,c,v in [(301.92,304.967,'loki'),(304.967,305.867,'wide'),(305.867,307.967,'thor'),(312.933,321.1,'wide'),(321.1,323.3,'thor')]:s.append(wormhole_shot(a,c,v))
    for a,c,kind in [(307.967,310.967,'loki-wide'),(310.967,312.033,'loki-close'),(312.033,312.933,'thor'),(323.3,326.3,'loki-wide'),(326.3,328.333,'hammer-contact')]:
        lok=loki_source((0,0,0),0);th=thor_source((2.3,0,1),-.5,axe=False)
        if kind=='thor':
            h=b.mjolnir('summoned-mjolnir',(0,-1.52,0));h['bone']='rightArm';th['costumeParts'].append(h);th['sourcePose']['base']['rightArm']=[-1.5,0,0]
        if kind=='hammer-contact':
            th['sourcePose']['handTargets']={'right':[.3,3.6,.6]};h=b.mjolnir('contact-mjolnir',(0,-1.52,0));h['bone']='rightArm';th['costumeParts'].append(h)
            th['sourcePose']['keys']={'position':[[0,[2.3,0,1]],[1,[1,0,.5]]]};lok['sourcePose']['keys']={'rootRotation':[[0,[0,0,0]],[1,[.25,-.2,-.25]]]}
        cam=[0,5,18];target=[0,3,0]
        if kind=='loki-close':cam=[0,5.2,7];target=[0,4.7,0]
        if kind=='thor':cam=[2,5,8];target=[2.3,4,1]
        
        actors=[th] if kind=='thor' else [lok,th] if kind=='hammer-contact' else [lok]
        if a==323.3:
            lok['sourcePose']['handTargets']={'right':[-.2,3,1]}
            next(p for p in lok['costumeParts'] if p['id']=='loki-scepter')['contactAim']={'tipTarget':[2,3,1]}
        s.append(shot(a,c,rooftop(),actors,cam,target,'source_stark_rooftop_'+kind,bg='#a2c4d2'))
    return sorted(s,key=lambda sc:sc['start'])

def mandala(id,pos=(0,-1.5,.2),bone='rightArm',radius=1.0):
    kids=[]
    for r in [radius,radius*.77,radius*.45]:
        for j in range(24):
            t=j*math.tau/24;kids.append(b.box(id+'-ring',(r*math.cos(t),r*math.sin(t),0),(r*.28,.035,.04),'#f4ac3c',rotation=[0,0,t+math.pi/2]))
    for angle in [0,math.pi/4]:
        for j in range(4):
            t=j*math.pi/2+angle;kids.append(b.box(id+'-square',(.65*math.cos(t),.65*math.sin(t),.02),(1.3,.035,.04),'#e58728',rotation=[0,0,t+math.pi/2]))
    return b.group(id,kids,pos,rotation=[1.3,0,0],bone=bone)

def doctor(pos=(0,0,0),pose=None,keys=None,magic=True):
    ps=[part('strange-cloak',(0,2.6,-.57),(1.9,4,.18),'#9a2b2b'),part('strange-collar-l',(-.58,3.9,-.2),(.3,.9,.7),'#9a2b2b',rotation=[0,0,-.4]),part('strange-collar-r',(.58,3.9,-.2),(.3,.9,.7),'#9a2b2b',rotation=[0,0,.4]),part('strange-goatee',(0,-.4,.67),(.45,.3,.05),'#3a3026','head'),part('eye-amulet',(0,3.15,.45),(.35,.35,.06),'#9b8c49')]
    if magic:ps += [mandala('right-mandala'),mandala('left-mandala',bone='leftArm')]
    return person('doctor-strange','#263f59','#23374c','#d7b494','#242523',pos,0,pose or {'leftArm':[-1.3,0,-.2],'rightArm':[-1.3,0,.2]},keys,parts=ps)

def kamar_taj():
    n=[b.box('courtyard',(0,-.2,0),(45,.4,40),'#ae9472')]
    for z in [-10,-17]:
        n += [b.box('temple-wall',(0,4,z),(32,8,.4),'#85684e'),b.box('temple-roof',(0,8.2,z),(35,.5,5),'#503e35')]
        for x in range(-12,14,4):n.append(b.cyl('temple-column',(x,4,z+1),.4,8,'#664c3a'))
    return n

def wanda_crown():
    a=wanda_source(pos=(0,2,0),pose={'leftArm':[-.2,0,-.4],'rightArm':[-.2,0,.4]})
    for x,ang in [(-.4,-.5),(0,0),(.4,.5)]:a['costumeParts'].append(part('scarlet-crown',(x,.55,.5),(.25,.65,.2),'#71262d','head',[0,0,ang]))
    return a

def magic_defense(start,end,view='wide',attack=True,street_view=False):
    d=doctor(pos=(0,1 if view=='wide' else 0,0))
    d['sourcePose']['keys']={'leftArm':[[0,[-.8,0,-.2]],[.5,[-1.3,0,-.3]],[1,[-1.3,0,-.3]]],'rightArm':[[0,[-.8,0,.2]],[.5,[-1.3,0,.3]],[1,[-1.3,0,.3]]]}
    n=b.env_city_street() if street_view else kamar_taj()
    if attack:
        
        for j in range(9):
            theta=j*math.tau/9
            ray=line('glow-scarlet-ray-'+str(j),[math.cos(theta)*.7,4+math.sin(theta)*.7,7],[math.cos(theta)*1.3,4+math.sin(theta)*1.3,.8],.045,'#e86b52')
            b.track(ray,'scale',[.1,.1,.1],[1,1,1],0,.4);n.append(ray)
    actors=[d]
    if view=='wide':
        for i,x in enumerate([-6,-3,3,6]):
            a=doctor((x,0,-3));a['id']='defending-sorcerer-'+str(i);a['color']='#71533e';a['costumeParts']=[p for p in a['costumeParts'] if not p['id'].startswith('strange-')];actors.append(a)
    return shot(start,end,n,actors,[0,9,29] if view=='wide' else [0,5,10],[0,3.5,0],'source_kamar_taj_magic_shields_'+view if not street_view else 'source_strange_street_mandala',bg='#d7b98e' if not street_view else '#9db1b6')

def stronger_shields():
    s=[]
    def duel(a,c,action,view='wide'):
        cap=endgame_captain((-2,0,0),math.pi/2,pose={'leftArm':[-1.25,0,-.1]})
        cap['costumeParts'].append(dict(b.mjolnir('cap-held-mjolnir',(0,-1.52,0)),bone='rightArm'))
        th=titan((2,0,0),-math.pi/2)
        n=ruins();target=[0,3,0];cam=[0,5,20]
        if view=='cap':cam=[-2,4.8,8];target=[-2,3.8,0]
        if action=='ready':
            cap['sourcePose']['handTargets']={'right':[-1,3.6,.6],'left':[-2,2.7,.8]}
            cap['sourcePose']['keys']={'head':[[0,[0,-.2,0]],[1,[0,.2,0]]]}
            th=None;cam=[2,4.8,6];target=[-2,4.2,0]
        if action=='run':
            cap['sourcePose']['stride']={'rate':8,'amplitude':.8};cap['sourcePose']['keys']={'position':[[0,[-4,0,0]],[1,[-1.5,0,0]]],'rightArm':[[0,[-.5,0,.4]],[1,[-1.8,0,.2]]]}
        if action=='jump':
            cap['sourcePose']['keys']={'position':[[0,[-2,0,0]],[.5,[-.3,2,0]],[1,[1.1,.5,0]]],'rootRotation':[[0,[0,math.pi/2,0]],[1,[0,math.pi/2,-.5]]],'rightArm':[[0,[-1.2,0,0]],[.5,[-2.7,0,0]],[1,[-1.2,0,0]]],'leftLeg':[[0,[-.3,0,0]],[.5,[-1.1,0,0]],[1,[-.3,0,0]]]}
            th['sourcePose']['handTargets']={'right':[.2,4.5,.2]}
        if action=='flip':
            cap['sourcePose']['keys']={'position':[[0,[.5,1.5,0]],[1,[-2,0,0]]],'rootRotation':[[0,[0,math.pi/2,-.5]],[.5,[0,math.pi/2,-math.pi]],[1,[0,math.pi/2,-math.tau]]]}
            th['sourcePose']['keys']={'rightArm':[[0,[-2.3,0,0]],[1,[-.5,0,0]]]}
        if action=='throw':
            cap['costumeParts']=[p for p in cap['costumeParts'] if p['id']!='cap-held-mjolnir']
            cap['sourcePose']['handTargets']={'right':{'keys':[[0,[-3,4,.4]],[.4,[-.4,3.7,.4]],[1,[-.4,3.7,.4]]]}}
            h=b.mjolnir('thrown-mjolnir',(-.4,3.7,.4));b.track(h,'position',[-.4,3.7,.4],[2,5.4,.4],.3,.7);n.append(h)
            th['sourcePose']['keys']={'rootRotation':[[0,[0,-math.pi/2,0]],[.7,[0,-math.pi/2,0]],[1,[.3,-math.pi/2,-.3]]]}
        if action=='lightning':
            cap['sourcePose']['keys']={'rightArm':[[0,[-1.4,0,0]],[.5,[-2.8,0,0]],[1,[-2.8,0,0]]]}
            for j in range(7):n.append(line('glow-mjolnir-lightning-'+str(j),[-2+j*.5,7-j*.6,.2],[-1.5+j*.5,6.4-j*.6,.2],.08,'#7ebfff'))
            th['sourcePose']['keys']={'rootRotation':[[0,[0,-math.pi/2,0]],[1,[.3,-math.pi/2,-.5]]]}
        if action=='blade-strike':
            cap['sourcePose']['base']['position']=[-1.5,-.5,0]
            cap['sourcePose']['handTargets']={'left':[-.6,3.5,.5],'right':[-2.5,2.5,.5]}
            th['sourcePose']['handTargets']={'right':{'keys':[[0,[1,5.6,.4]],[.5,[-.2,3.5,.4]],[1,[1,4.5,.4]]]}}
            weapon=next(p for p in th['costumeParts'] if p['id']=='double-blade');weapon['contactAim']={'tipTarget':[-.6,3.5,.5]}
            cap['sourcePose']['keys']={'rootRotation':[[0,[.2,math.pi/2,0]],[.5,[.4,math.pi/2,-.3]],[1,[.3,math.pi/2,-.2]]]}
        if action in ['kneel','fall']:
            th=None
            cap['sourcePose']['base']={'position':[-2,-.7,0],'rootRotation':[.4,0,0],'leftLeg':[-1.3,0,0],'rightLeg':[-1.3,0,0],'leftArm':[-1.3,0,0]}
            if action=='fall':cap['sourcePose']['keys']={'position':[[0,[-2,-.7,0]],[1,[-2,.7,0]]],'rootRotation':[[0,[.4,0,0]],[1,[-math.pi/2,0,0]]]}
            else:cap['sourcePose']['keys']={'head':[[0,[.3,0,0]],[1,[-.1,.1,0]]]}
            cam=[-2,3.5,7];target=[-2,3.2,0]
        actors=[cap]+([th] if th else [])
        if view=='thanos':actors=[th];cam=[2,5.3,8];target=[2,4.7,0]
        if view=='high':cam=[0,14,14];target=[0,1,0]
        return shot(a,c,n,actors,cam,target,'source_cap_mjolnir_'+action+'_'+view,bg='#52616d')
    for a,c,act,v in [(328.333,330.567,'ready','cap'),(330.567,331.733,'run','wide'),(331.733,332.6,'jump','wide'),(332.6,333.733,'flip','wide'),(333.733,334.433,'throw','wide'),(334.433,335.133,'blade-strike','wide'),(335.133,335.9,'lightning','cap'),(335.9,336.667,'lightning','high'),(336.667,337.633,'blade-strike','wide'),(337.633,338.267,'kneel','cap'),(338.267,338.667,'blade-strike','wide'),(338.667,339.9,'blade-strike','thanos'),(339.9,340.6,'fall','high'),(340.6,342.533,'kneel','cap'),(342.533,344.8,'fall','wide')]:s.append(duel(a,c,act,v))
    sc=wanda_break(344.8,345.867);sc['cameraPosition']=[2,5.2,7];sc['cameraTarget']=[2,4.5,0];s.append(sc)
    s.append(wanda_break(345.867,347.8))
    sc=wanda_break(347.8,348.8,True);sc['actors'][1]['sourcePose']['keys']={'rootRotation':[[0,[0,-.7,0]],[1,[.2,-.7,-.4]]]};s.append(sc)
    sc=wanda_break(348.8,349.4,True);sc['cameraPosition']=[2,5.2,9];sc['cameraTarget']=[2,4,0];s.append(sc)
    sc=wanda_break(349.4,349.9,True);sc['actors']=[];sc['cameraPosition']=[0,2.5,7];sc['cameraTarget']=[0,.2,0];s.append(sc)
    sc=wanda_break(349.9,350.633);sc['actors']=sc['actors'][:1];sc['cameraPosition']=[-1.5,4.8,8];sc['cameraTarget']=[-1.5,4,0];s.append(sc)
    for a,c,view in [(350.633,352.9,'close'),(352.9,353.633,'high'),(353.633,356.2,'close'),(356.2,356.267,'palm'),(361.333,361.733,'palm')]:
        w=wanda_crown()
        if view=='palm':w['sourcePose']['keys']={'rightArm':[[0,[-.3,0,.3]],[1,[-1.4,0,.2]]]}
        s.append(shot(a,c,kamar_taj(),[w],[0,18,30] if view=='high' else [0,6.9,8],[0,2,0] if view=='high' else [0,6.3,0],'source_scarlet_witch_above_kamar_taj_'+view,bg='#cda77f'))
    for a,c,v in [(356.267,359.2,'close'),(359.2,361.333,'wide'),(361.733,362.533,'close'),(362.533,364.4,'wide')]:s.append(magic_defense(a,c,v))
    s.append(magic_defense(364.4,367.567,'close',False,True))
    return sorted(s,key=lambda sc:sc['start'])

def guardians_ship():
    n=[b.box('ship-floor',(0,-.2,0),(24,.4,22),'#39464a'),b.box('ship-wall',(0,5,-6),(24,10,.3),'#334e58')]
    for x in [-6,-3,0,3,6]:n.append(b.box('ship-rib',(x,5,-5.7),(.16,10,.3),'#799391'))
    n.append(b.box('ship-lamp',(0,7,-2),(8,.18,.4),'#e0ead9'))
    return n

def mantis_stance():
    s=[];ship=guardians_ship()
    mantis=person('mantis','#334838','#293d2c','#c7b58f','#1b201b',pos=(2,0,1),yaw=math.pi,parts=[part('mantis-long-hair',(0,-.2,-.56),(1.5,1.9,.3),'#1b201b','head')]+[part('antenna',(x,1,.2),(.06,.9,.07),'#263629','head',[0,0,-x]) for x in [-.3,.3]])
    drax=person('drax','#697978','#434f4c','#8d9b92','#8d9b92',pos=(-2,0,-1));drax['sourceNoHair']=True
    for x in [-.5,.5]:drax['costumeParts'].append(part('drax-red-tattoo',(x,3,.46),(.18,1.5,.04),'#8a4b40'))
    peter=person('star-lord','#684334','#343d3d','#cead88','#785335',pose={'rootRotation':[.3,.5,0],'leftLeg':[-.3,0,-.2],'rightLeg':[.3,0,.2]})
    peter['sourcePose']['handTargets']={'left':[-.8,5.3,.7],'right':[.8,3.9,1]}
    gam=person('gamora','#29342c','#27352e','#85a46b','#412b29',pos=(-2,0,0),parts=[part('gamora-long-hair',(0,-.2,-.6),(1.5,2,.3),'#412b29','head')])
    th=titan((2,0,0),blade=False);th['sourceNoHair']=True;th['costumeParts']=[p for p in th['costumeParts'] if 'helmet' not in p['id']]
    th['sourcePose']['handTargets']={'right':[-1,4.2,.4]};gam['sourcePose']['keys']={'rootRotation':[[0,[0,0,0]],[1,[.15,0,-.2]]]}
    sparks=[line('glow-knowhere-spark-'+str(i),[-3,3,-2],[-3+math.sin(i)*3,3+math.cos(i)*3,-2],.025,'#dc9c55') for i in range(7)]
    s.append(shot(367.567,369.1,ship+sparks,[gam,th],[0,5,17],[0,3.5,0],'source_gamora_faces_thanos_at_knowhere',bg='#344b50'))
    s.append(shot(369.1,370.8,ship,[gam],[-2,4.8,7],[-2,4.4,0],'source_gamora_thanos_conversation_closeup',bg='#344b50'))
    s.append(shot(370.8,373.1,ship,[drax,peter],[-2,4.8,8],[-2,4.2,-1],'source_drax_blocks_star_lord',bg='#46616b'))
    gesture=copy.deepcopy(peter);gesture['sourcePose']['handTargets']={'right':[-1.4,3.6,.3]};gesture['sourcePose']['keys']={'head':[[0,[0,0,0]],[1,[.1,-.2,0]]]}
    s.append(shot(373.1,373.8,ship,[gesture,drax],[0,4.8,8],[0,4.2,0],'source_quill_gestures_to_drax',bg='#46616b'))
    s.append(shot(373.8,375,ship,[mantis,gam,drax],[0,4.8,12],[2,4,1],'source_mantis_turns_in_guardians_ship',bg='#46616b'))
    def hold(a,c):return shot(a,c,ship,[peter,mantis,drax],[-2,5,10],[0,4,0],'source_starlord_holds_praying_mantis_imitation',bg='#46616b')
    s.append(hold(375,378.767))
    # The real-insect photographic insert is recreated as a static block model.
    insect=[b.box('mantis-inset-back',(0,4,3),(5,7,.15),'#4b663d'),line('mantis-branch',[-2,1.5,4],[2,2.2,4],.3,'#756c45'),b.box('mantis-abdomen',(0,3.1,4.5),(.45,2.5,.4),'#8eab4b',rotation=[0,0,.2]),b.box('mantis-thorax',(0,4.3,4.5),(.35,1.2,.35),'#99b551'),dict(id='mantis-head',shape='wedge',size=[1.2,.7,.4],position=[0,4.7,4.5],rotation=[0,0,math.pi],color='#a1bd64')]
    for side in [-1,1]:
        insect += [b.cyl('mantis-eye',(side*.48,4.7,4.75),.3,.25,'#b6cc75',rotation=[math.pi/2,0,0]),line('mantis-antenna',[side*.25,5.1,4.5],[side*.8,6.2,4.5],.025,'#718f41'),line('mantis-folded-foreleg',[side*.2,4.1,4.5],[side*1,3.4,4.5],.1,'#9cb24e'),line('mantis-foreleg-tip',[side*1,3.4,4.5],[side*.5,4,4.5],.08,'#9cb24e')]
        for j in range(2):insect.append(line('mantis-hindleg',[side*.2,3.4-j*.5,4.5],[side*(1+j*.3),1.7+j*.2,4.5],.08,'#9cb24e'))
    s.append(shot(378.767,381.1,ship,[peter,mantis],[-2,5,10],[0,4,0],'source_mantis_foreground_held_pose',bg='#46616b'))
    s.append(shot(381.1,382,ship+insect,[peter,mantis],[-2,5,10],[0,4,0],'source_praying_mantis_insect_inset',bg='#46616b'))
    s.append(shot(382,383.3,ship+insect,[peter,mantis],[0,4.5,11],[0,4,4],'source_praying_mantis_insect_photo_closeup',bg='#46616b'))
    s.append(shot(383.3,384.1,ship,[drax,gam,peter],[-2,4.8,10],[-2,4.1,-1],'source_drax_guardians_group',bg='#46616b'))
    m=copy.deepcopy(mantis);m['rotation']=0
    s.append(shot(384.1,385,ship,[m,gam,peter],[2,4.8,8],[2,4.3,1],'source_mantis_antennae_face_closeup',bg='#46616b'))
    s.append(hold(385,387.833))
    th=thor_source(axe=False,pose={'leftArm':[-1.2,0,-.3],'rightArm':[-1.2,0,.3]});th['sourcePose']['handTargets']={'left':[.6,3.5,.7],'right':[-.6,3.5,.7]}
    s.append(shot(387.833,390.067,helicarrier(),[th,captain((3,0,-3),shield=False)],[0,4.8,9],[0,4,0],'source_thor_folds_arms_on_helicarrier',bg='#547786'))
    return s

def helicarrier():
    n=[b.box('bridge-floor',(0,-.2,0),(35,.4,30),'#354b59'),b.box('bridge-back',(0,6,-9),(35,12,.4),'#2f4656')]
    for x in [-12,-6,0,6,12]:
        n += [b.box('bridge-rib',(x,6,-8),(.25,12,.4),'#869ba1'),b.box('bridge-monitor',(x,4,-7),(4,2.4,.14),'#1e384e')]
    return n

def galaga_texture():
    from PIL import Image,ImageDraw,ImageFont
    path=WORK/'tex/galaga_source_rebuilt.png';path.parent.mkdir(exist_ok=True)
    im=Image.new('RGB',(800,450),'#0d1a29');d=ImageDraw.Draw(im)
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',25)
    d.text((600,10),'HIGH\n SCORE\n 36450',font=font,fill='#eee8ec',spacing=0)
    d.text((600,110),'SCORE\n 36450',font=font,fill='#eee8ec',spacing=0)
    d.text((290,220),'PAUSE',font=font,fill='#d75366')
    for x,y,col in [(300,50,'#d96881'),(350,75,'#d96881'),(375,105,'#e3e7df'),(650,240,'#e3e7df'),(280,370,'#e3e7df')]:
        for dx,dy in [(0,0),(-8,6),(8,6),(-16,12),(16,12),(-8,-6),(8,-6)]:d.rectangle((x+dx,y+dy,x+dx+5,y+dy+5),fill=col)
    im.save(path);return str(path)

def bridge_map_texture():
    from PIL import Image,ImageDraw,ImageFont
    path=WORK/'tex/bridge_map.png';im=Image.new('RGB',(800,450),'#163346');d=ImageDraw.Draw(im)
    for j in range(12):d.line((0,j*40,800,j*40),fill='#3b6978',width=1)
    for j in range(18):d.line((j*48,0,j*48,450),fill='#3b6978',width=1)
    d.polygon([(170,70),(240,50),(290,130),(350,145),(390,230),(450,270),(490,390),(450,420),(380,330),(300,260),(250,160)],fill='#63868d')
    for x,y in [(270,180),(420,270),(200,90)]:d.ellipse((x-10,y-10,x+10,y+10),outline='#b5d2c7',width=2)
    im.save(path);return str(path)

def galaga_scene(start,end,view='tony',game=False):
    n=helicarrier();cast=[]
    ton=tony((-1,0,0));ton['costumeParts'] += [part('tony-blue-shirt',(0,3,.45),(.8,1.8,.04),'#344e6b'),part('tony-tie',(0,3,.5),(.17,1.6,.04),'#252d31')]
    ton['sourcePose']['keys']={'rightArm':[[0,[-.2,0,.2]],[.4,[-1.2,0,.8]],[.7,[-.8,0,.6]],[1,[-.2,0,.2]]]}
    cap=captain((2,0,-1),0,shield=False);cap['sourceNoHair']=False;cap['costumeParts']=[p for p in cap['costumeParts'] if 'helmet' not in p['id']]
    thor=thor_source((3.5,0,-3),0,axe=False)
    if view=='cap':cast=[cap];cam=[2,4.8,7];target=[2,4.2,-1]
    elif view=='hill':
        hill=person('maria-hill','#263e50','#243c4c','#d5b69b','#4c3b2d',pos=(0,0,0),pose={'leftArm':[-.6,0,-.4],'rightArm':[-.6,0,.4]});cast=[hill];cam=[0,4.8,8];target=[0,4.1,0]
    elif view=='agent':
        agent=person('galaga-agent','#263b4d','#2b4257','#ccad8b','#584c3b',pos=(-1,-.2,-2),yaw=math.pi,pose=sit())
        agent['sourcePose']['handTargets']={'left':[-1.6,2.6,-3.3],'right':[-.4,2.6,-3.3]}
        front=person('foreground-analyst','#263c4a','#263c4a','#c5ae94','#242725',pos=(2,0,3));front['glasses']=True
        cast=[agent,front]
        n += [b.box('console-desk',(-1,2.4,-3.5),(7,.3,2),'#738892'),b.box('keyboard',(-1,2.6,-3.2),(2,.1,.7),'#26343f'),b.box('monitor-frame',(-1,5,-4.6),(7,3.8,.18),'#637e88')]
        screen=b.sign('galaga-screen','',(-1,5,-4.45),(6.7,3.5,.02),image_path=galaga_texture())
        if not game:screen['image_path']=bridge_map_texture()
        n.append(screen);cam=[3,5.8,13];target=[-.5,4.6,-2]
    else:
        cast=[ton,thor];cam=[-1,5,10];target=[-1,3.8,0]
        if start==391.233:ton['rotation']=math.pi;ton['sourcePose']['keys']={'head':[[0,[0,-.2,0]],[1,[0,.2,0]]]}
        if start in [394.233,396.433,405.6,408.6]:
            ton['sourcePose']['handTargets']={'right':{'keys':[[0,[-.2,3.4,.7]],[.4,[2,4.1,-2]],[.7,[2,4.1,-2]],[1,[-.2,3.4,.7]]]}}
            cast.append(person('maria-hill-background','#263e50','#243c4c','#d5b69b','#4c3b2d',pos=(-4,0,-4)))
    if view=='cap':cap['sourcePose']['handTargets']={'left':[1.65,3.3,0],'right':[2.35,3.3,0]}
    return shot(start,end,n,cast,cam,target,'source_helicarrier_'+view+('_galaga_high_score_36450' if game else ''),bg='#547786')

def galaga_sequence():
    events=[(390.067,391.233,'cap',False),(391.233,393.867,'tony',False),(393.867,394.233,'tony',False),(394.233,396.433,'tony',False),(396.433,397.567,'tony',False),(397.567,399.367,'cap',False),(399.367,400.167,'tony',False),(400.167,403.4,'agent',True),(403.4,405.6,'agent',True),(405.6,408.6,'tony',False),(408.6,411.433,'tony',False),(411.433,411.6,'hill',False),(411.6,413.833,'tony',False),(413.833,416.033,'agent',False),(416.033,420.833,'agent',True)]
    return [galaga_scene(a,c,v,g) for a,c,v,g in events]

def thor_carol_scene(start,end,view='thor'):
    room=[b.box('avengers-floor',(0,-.2,0),(25,.4,22),'#9c9c88'),b.box('avengers-wall',(0,5,-5),(25,10,.3),'#696f5d'),b.box('avengers-window',(0,4,-4.8),(9,6,.08),'#9ab7bc')]
    th=person('thor-casual','#3d443d','#2b302f','#d1ad87','#604b36',pos=(-1.7,0,0),yaw=math.pi/2,parts=[part('casual-thor-beard',(0,-.4,.65),(.8,.6,.14),'#604b36','head')])
    th['sourcePose']['handTargets']={'right':[-.7,3.7,1.6]}
    carol=person('carol-danvers','#252b29','#273332','#d8b695','#b8a16d',pos=(1.7,0,0),yaw=-math.pi/2,parts=[part('carol-hair',(0,-.15,-.58),(1.45,1.6,.3),'#b8a16d','head')])
    axe=b.stormbreaker('summoned-stormbreaker',[-.7,3.7,1.6]);b.track(axe,'position',[6,3.7,1.6],[-.7,3.7,1.6],.2,.55);room.append(axe)
    cam=[4.5,4.8,3];target=[-1.7,4.1,0]
    if view=='carol':cam=[-4.5,4.8,3];target=[1.7,4.2,0]
    if view=='axe':cam=[0,4.6,15];target=[0,3.7,0]
    return shot(start,end,room,[th,carol],cam,target,'source_thor_summons_axe_carol_does_not_flinch_'+view,bg='#7c887b')

def thor_carol_sequence():
    s=[]
    events=[(423.8,425.667,'carol'),(425.667,426.3,'fury'),(426.3,427.5,'carol'),(427.5,428.5,'thor'),(428.5,429.833,'axe'),(429.833,431.067,'thor'),(431.067,431.533,'carol'),(431.533,434.5,'thor'),(434.5,434.533,'axe'),(434.533,435.733,'thor'),(435.733,436.2,'carol'),(436.2,437.833,'thor'),(443.833,445.167,'thor'),(445.167,445.2,'axe'),(445.2,446.4,'thor'),(446.4,446.867,'carol'),(446.867,449.867,'thor')]
    s.append(galaga_scene(420.833,423.8,'tony'))
    for a,c,v in events:
        if v=='fury':
            fury=person('nick-fury','#242422','#20211f','#614332','#614332',parts=[part('fury-eyepatch',(.3,.1,.68),(.35,.28,.04),'#171717','head')]);fury['sourceNoHair']=True
            sc=shot(a,c,guardians_ship(),[fury],[0,4.8,7],[0,4.4,0],'source_nick_fury_reaction_insert',bg='#5a6868')
        else:sc=thor_carol_scene(a,c,v)
        s.append(sc)
    asgard=[b.box('asgard-terrace',(0,-.2,0),(50,.4,40),'#b7a17c'),b.box('asgard-balustrade',(0,1,-8),(40,2,.4),'#ccb993')]
    for i in range(14):asgard.append(b.box('asgard-distant-tower',((i-6.5)*3,4+(i%4),-25),(1.8,8+(i%4)*2,2),'#acb3a2',rotation=[0,0,(i%3-1)*.08]))
    for a,c in [(437.833,438.633),(438.633,440.833),(440.833,443.2),(443.2,443.833)]:
        th=thor_source((-1.5,0,0),axe=False,pose={'rightArm':[-1.5,0,0]})
        lok=loki_source((2,0,0));lok['costumeParts']=[p for p in lok['costumeParts'] if 'horn' not in p['id'] and p['id']!='loki-scepter'];odin=person('odin','#947b45','#6e5a37','#d1b48c','#d8d5c3',pos=(-3.5,0,-1),parts=[part('odin-beard',(0,-.5,.6),(1,1.2,.25),'#d8d5c3','head'),part('odin-eyepatch',(.3,.1,.68),(.4,.3,.04),'#bba05d','head')])
        lok['sourcePose']['keys']={'position':[[0,[2,0,0]],[.5,[2,-.4,0]],[1,[2,0,0]]],'head':[[0,[0,0,0]],[.5,[.3,-.2,0]],[1,[0,-.2,0]]]}
        th['sourcePose']['handTargets']={'right':[-.5,3.5,1.4]}
        hammer=b.mjolnir('asgard-summoned-hammer',(0,3.5,1.4));b.track(hammer,'position',[5,3.5,1.4],[-.5,3.5,1.4],.1,.6)
        s.append(shot(a,c,asgard+[hammer],[th,lok,odin],[0,5,15],[0,3.5,0],'source_asgard_hammer_passes_loki',bg='#c7af78'))
    return sorted(s,key=lambda sc:sc['start'])

def cat_prop(id,pos,color='#ecebe2',size=.6):
    n=[b.box(id+'-body',(0,0,0),(.6,.7,.5),color),b.box(id+'-head',(0,.5,.12),(.65,.55,.5),color),b.box(id+'-ear-l',(-.22,.85,.1),(.2,.25,.2),color,rotation=[0,0,-.2]),b.box(id+'-ear-r',(.22,.85,.1),(.2,.25,.2),color,rotation=[0,0,.2])]
    for x in [-.15,.15]:n.append(b.box(id+'-eye',(x,.55,.39),(.07,.07,.02),'#466055'))
    n.append(b.box(id+'-nose',(0,.4,.4),(.08,.05,.02),'#bc8b91'))
    return b.group(id,n,pos,scale=size)

def mansion():
    n=[b.box('mansion-floor',(0,-.2,0),(30,.4,30),'#6a4f31'),b.box('mansion-wall',(0,6,-7),(30,12,.3),'#8b6b44')]
    for x in [-8,-4,0,4,8]:n.append(b.box('mansion-panel',(x,5,-6.7),(3.5,8,.15),'#624b34'))
    for j in range(10):n.append(b.box('stair',(5+j*.6,j*.35,-3),( .7,.3,5),'#ae8d55'))
    return n

def wade(pos=(0,0,0),chair=False):
    a=person('wade-wilson','#2f5648','#323a35','#c6ad9d','#c6ad9d',pos,pose=sit() if chair else {},parts=[part('white-cat-shirt',(0,3,.44),(1.05,1.7,.06),'#e7e5d9')])
    a['sourceNoHair']=True
    for x,y in [(-.35,.3),(.4,.25),(-.3,-.2),(.25,-.35)]:a['costumeParts'].append(part('wade-scar',(x,y,.67),(.18,.1,.02),'#9e897f','head'))
    for x in [-.3,.3]:
        a['costumeParts'] += [part('shirt-cat-head',(x,3.1,.49),(.35,.35,.03),'#bebeb7'),part('shirt-cat-ear',(x-.1,3.33,.49),(.1,.12,.03),'#bebeb7'),part('shirt-cat-ear',(x+.1,3.33,.49),(.1,.12,.03),'#bebeb7')]
    if chair:a['wheelchair']=True;a['wheelchairColor']='#b1a06c'
    return a

def taylor(pos=(0,0,0)):
    a=person('taylor-swift','#202122','#292829','#e1bda4','#c3a878',pos,parts=[part('taylor-bob',(0,.1,-.6),(1.5,1.55,.3),'#c3a878','head')])
    a['sourcePose']['handTargets']={'left':[pos[0]-.85,3.2,.8],'right':[pos[0]+.85,3.2,.8]}
    return a

def deadpool_sequence():
    s=[];room=mansion()
    dead=spider(pose={'rootRotation':[0,0,math.pi],'position':[0,8,0]});dead['id']='deadpool-mask';dead['pants']='#a52b31';dead['costumeParts']=[p for p in dead['costumeParts'] if not p['id'].startswith(('front','back','blue-'))]
    for x in [-.31,.31]:dead['costumeParts'].append(part('deadpool-eye-patch',(x,.1,.63),(.57,.7,.06),'#20252a','head'))
    for x in [-.31,.31]:dead['costumeParts'].append(part('deadpool-white-eye',(x,.1,.70),(.36,.2,.03),'#e9ebdf','head'))
    s.append(shot(449.867,450.233,[car()], [dead],[0,5,13],[0,4,0],'source_deadpool_upside_down_taxi_insert',bg='#9cb3bb'))
    reclining=wade();reclining['sourcePose']['base']={'position':[0,1,0],'rootRotation':[-1.2,0,0]}
    couch=[b.box('green-couch',(0,1,-2),(6,2,5),'#47614a')]
    s.append(shot(450.233,451.467,room+couch,[reclining],[0,4,7],[0,2.7,-2],'source_wade_unmasked_green_hoodie_closeup',bg='#9d825e'))
    yukio=person('yukio','#29252d','#29262b','#dfbda8','#d58baf',pos=(-1.5,0,0),parts=[part('pink-long-hair',(0,-.2,-.6),(1.5,1.9,.3),'#d58baf','head')])
    nega=person('negasonic','#252b2d','#282d2d','#ddbaa1','#29292b',pos=(1.5,0,0))
    s.append(shot(451.467,453.233,room,[yukio,nega],[0,4.9,14],[0,3.8,0],'source_yukio_and_negasonic_at_mansion',bg='#9d825e'))
    s.append(shot(453.233,454.833,room,[wade()],[0,4.8,9],[0,4,0],'source_wade_talks_in_mansion',bg='#9d825e'))
    a=wade(chair=True);a['sourcePose']['keys']={'position':[[0,[-1,0,0]],[.6,[1,0,0]],[1,[1.5,0,-1]]],'rootRotation':[[0,[0,-.4,0]],[1,[0,.5,0]]],'rightArm':[[0,[-.3,0,.3]],[.5,[-.6,0,.3]],[1,[-.3,0,.3]]]}
    s.append(shot(454.833,457.833,room,[a],[0,5,19],[0,2.7,0],'source_wade_rolls_and_turns_professors_wheelchair',bg='#9d825e'))
    a=wade();a['sourcePose']['keys']={'head':[[0,[0,0,0]],[.6,[.4,0,0]],[1,[.1,0,0]]],'rightArm':[[0,[-.2,0,.1]],[.4,[-1.1,0,-.5]],[1,[-.8,0,-.4]]]}
    s.append(shot(457.833,460.833,room,[a],[0,4.8,10],[0,3.5,0],'source_wade_points_at_two_cat_shirt',bg='#9d825e'))
    s.append(shot(460.833,463.7,room,[a],[0,4.1,7],[0,3.25,0],'source_cat_shirt_closeup',bg='#9d825e'))
    s.append(shot(463.7,465.733,room,[wade()],[0,4.8,7],[0,4.2,0],'source_wade_reaction_closeup',bg='#9d825e'))
    col=person('colossus','#8d9898','#657578','#a7b2b0','#a7b2b0',parts=[part('colossus-metal-brow',(0,.35,.65),(1.2,.15,.06),'#748582','head')]);col['sourceNoHair']=True;col['scale']=1.25
    s.append(shot(465.733,467.6,room,[col],[0,6,8],[0,5.5,0],'source_colossus_metal_face_closeup',bg='#9d825e'))
    for a,c,view in [(467.6,468.733,'cats'),(468.733,470.4,'split'),(470.4,472.233,'selfie')]:
        actors=[taylor()];props=[cat_prop('meredith',(-.85,3.25,.8)),cat_prop('olivia',(.85,3.25,.8))]
        if view=='split':actors=[wade((-2,0,0)),taylor((2,0,0))];props=[cat_prop('meredith',(1.15,3.25,.8)),cat_prop('olivia',(2.85,3.25,.8))]
        s.append(shot(a,c,room+props,actors,[0,4.8,15] if view=='split' else [0,4.8,8],[0,4,0],'source_taylor_two_cats_'+view,bg='#b8b39f'))
    return s

def quill(pos=(0,0,0),prison=False,pose=None,keys=None):
    ps=[]
    if prison:
        for i in range(6):ps.append(part('record-mark',(-.18+(i%3)*.15,-.5+(i//3)*.17,.3),(.1,.12,.03),['#4e6c6c','#a4453b','#3d4a61'][i%3],'leftLeg'))
    else:ps=[part('quill-blue-shirt',(0,3,.44),(.7,1.7,.04),'#435866')]
    return person('peter-quill','#bca032' if prison else '#6b3d31','#c1a534' if prison else '#343b3c','#cfad88','#795337',pos,0,pose,keys,parts=ps)

def rocket(pos=(0,0,0),prison=True):
    ps=[part('rocket-mask-l',(-.3,.1,.64),(.4,.4,.05),'#2a302e','head'),part('rocket-mask-r',(.3,.1,.64),(.4,.4,.05),'#2a302e','head'),part('rocket-muzzle',(0,-.2,.7),(.65,.4,.3),'#c4c6b4','head'),part('rocket-nose',(0,-.1,.9),(.2,.15,.1),'#242924','head')]
    for x in [-.5,.5]:ps.append(part('rocket-ear',(x,.75,0),(.4,.5,.3),'#858f80','head'))
    for i in range(7):ps.append(part('rocket-tail',(0,1.2-i*.12,-.6-i*.2),(.55,.45,.35),'#4b554f' if i%2 else '#a2aa98'))
    a=person('rocket','#bca032' if prison else '#596f76','#bca032' if prison else '#4b5e64','#8b9386','#8b9386',pos,parts=ps);a['scale']=.6;a['sourceNoHair']=True
    return a

def scanner(start,end,dna=False):
    n=[b.box('scanner-background',(0,4,-3),(22,10,.3),'#203b48')]
    a=quill()
    for y in [1,2,3,4,5,6]:n.append(b.box('scan-line',(0,y,1.1),(9,.025,.025),'#8fb2bc'))
    n.append(b.sign('scan-name','PETER JASON QUILL',(-3,4.5,1),(3.5,.5,.03),bg='#254454',border='#aacbd2'))
    n.append(b.sign('scan-dna','DNA ERROR: UNKNOWN' if dna else 'RECORD: PETER QUILL',(3,3.3,1),(3.5,.6,.03),bg='#254454',border='#c1c4c2'))
    return shot(start,end,n,[a],[0,4.9,19],[0,3.4,0],'source_quill_scan_unknown_dna' if dna else 'source_quill_prison_record_scan',bg='#344d5a')

def prison_record():
    s=[];n=b.env_kyln_prison()
    cats=[cat_prop('olivia-on-chair',(-.7,2,.5),size=1),cat_prop('meredith-on-chair',(.7,2,.5),size=1),b.box('pink-cat-chair',(0,1.5,-.2),(4,.4,3),'#bf8e83'),b.box('pink-chair-back',(0,3,-1.5),(4,3,.3),'#bf8e83')]
    s.append(shot(472.233,473.167,mansion()+cats,[],[0,4.5,9],[0,2.8,0],'source_two_cats_on_pink_chair',bg='#9d825e'))
    def cast(fallen=False):
        q=quill(prison=True);q['position']=[1,0,0]
        guard=person('blue-prison-guard','#b99b35','#b99b35','#7299a5','#7299a5',pos=(-1,0,0));guard['scale']=1.25;guard['sourceNoHair']=True
        if fallen:
            guard['sourcePose']['base']={'position':[-2,.9,0],'rootRotation':[0,0,-math.pi/2]}
            q['sourcePose']['keys']={'head':[[0,[.2,-.3,0]],[1,[.05,.1,0]]]}
        gam=person('gamora-prison','#bba132','#bca134','#7f9e67','#3e2e29',pos=(2.7,0,-3))
        groot=person('groot','#7a7053','#6d664d','#8a8060','#8a8060',pos=(4.3,0,-3),parts=[part('groot-bark-'+str(i),((i%3-1)*.35,2+(i//3)*.6,.5),(.12,.65,.08),'#595b42') for i in range(9)]);groot['scale']=1.6
        drax=person('drax','#9f9b4f','#a79d3a','#9a9e82','#9a9e82',pos=(-4,0,-3));drax['sourceNoHair']=True
        return [q,guard,rocket((2,0,2)),gam,groot,drax]
    events=[(473.167,476.4,'rocket'),(476.4,479.4,'grip'),(479.4,480.667,'rocket'),(480.667,484.333,'group'),(484.333,486.833,'guard'),(486.833,487.433,'throw'),(487.433,490.433,'fallen'),(490.433,491.533,'quill'),(491.533,494.5,'rocket'),(494.5,497.267,'wide'),(501.833,503.9,'wide')]
    for a,c,v in events:
        actors=cast(a>=487.433);q,guard,r,*others=actors;cam=[0,5,18];target=[0,3,0]
        if v in ['grip','guard']:
            guard['sourcePose']['handTargets']={'right':[1,4.5,.6]}
            q['sourcePose']['handTargets']={'left':[-1.4,5.2,.5],'right':[-.6,5.2,.5]}
            cam=[0,5.6,8];target=[0,5,0]
            if v=='guard':cam=[-1,6.5,6];target=[-1,5.7,0]
        if v=='throw':
            q['sourcePose']['handTargets']={'left':{'keys':[[0,[-1.4,5.2,.5]],[1,[-1.4,1.3,.5]]]},'right':{'keys':[[0,[-.6,5.2,.5]],[1,[-.6,1.3,.5]]]}}
            guard['sourcePose']['keys']={'position':[[0,[-1,0,0]],[1,[-2,.9,0]]],'rootRotation':[[0,[0,0,0]],[1,[0,0,-math.pi/2]]]}
        if v=='fallen':cam=[0,3.5,9];target=[0,1.4,0]
        if v=='quill':cam=[1,4.9,7];target=[1,4.3,0]
        if v=='rocket':cam=[2,3,8];target=[2,2.4,2]
        if v=='wide':cam=[-3,2.5,15];target=[0,2.5,0]
        s.append(shot(a,c,n,actors,cam,target,'source_kyln_'+v,bg='#8b8c67'))
    s.append(scanner(497.267,501.833))
    return sorted(s,key=lambda sc:sc['start'])

def cartoon_insert(start,end,kind='sponge'):
    if kind=='sponge':
        a=person('sponge-cartoon','#e0d137','#825b3a','#e0d137','#e0d137',pose={'leftArm':[-.2,0,-1.0],'rightArm':[-.2,0,1.0],'leftLeg':[-.25,0,-.2],'rightLeg':[.25,0,.2]},parts=[part('sponge-body',(0,3,0),(2.5,2.5,1.2),'#e0d137'),part('sponge-white-belt',(0,1.9,.6),(2.5,.35,.08),'#e8e7d7')]);a['sourceNoHair']=True
        a['sourceHideHead']=True
        for x in [-.5,.5]:a['costumeParts'] += [part('cartoon-eye',(x,3.4,.65),(.7,.8,.06),'#f1f0de'),part('cartoon-pupil',(x,3.4,.7),(.22,.3,.02),'#274356')]
        a['costumeParts'] += [part('cartoon-mouth',(0,2.7,.65),(.8,.18,.05),'#674c2d'),part('cartoon-teeth',(0,2.8,.69),(.3,.25,.03),'#eeefdd')]
    else:
        a=person('squid-cartoon','#b4c5a5','#9cbda5','#a3c8b3','#a3c8b3',parts=[part('squid-nose',(0,-.2,.8),(.3,.7,.6),'#8fb49e','head')]);a['sourceNoHair']=True
    env=[b.box('cartoon-back',(0,5,-4),(25,15,.3),'#4eaca5'),b.box('cartoon-floor',(0,-.2,0),(30,.4,20),'#7a9b60')]
    return shot(start,end,env,[a],[0,5,11],[0,3,0],'source_cartoon_'+kind+'_insert',bg='#65bca5')

def ego_reveal():
    s=[shot(503.9,505.433,guardians_ship(),[quill()],[0,4.8,7],[0,4.5,0],'source_quill_ship_closeup_detail_intro',bg='#415b60'),scanner(505.433,516.2,True)]
    ego=person('ego','#53645b','#414e47','#cdb596','#a9a99b',pos=(-1.5,0,0),parts=[part('ego-beard',(0,-.4,.65),(.85,.65,.16),'#c7c7b6','head'),part('ego-hair-back',(0,.1,-.55),(1.5,1.2,.3),'#a9a99b','head')])
    q=quill((1.5,0,0));q['rotation']=-.4
    palace=[b.box('ego-wall',(0,5,-5),(25,10,.3),'#547d78'),b.box('ego-floor',(0,-.2,0),(25,.4,25),'#879d88')]
    for i in range(20):palace.append(b.box('ego-wall-carving',((i%5-2)*3,1+(i//5)*2,-4.75),(2,.08,.06),'#9bb1a2',rotation=[0,0,(i%3)*.6]))
    wide=scanner(516.2,518.033,True);wide['cameraPosition']=[0,5,26];wide['actors'] += [person('scanner-observer','#344046','#303b42',pos=(5,0,8),yaw=math.pi)];s.append(wide)
    planets=[]
    for i in range(12):
        x=(i%6-2.5)*2.5;y=2+(i//6)*4
        planets += [b.cyl('celestial-planet',(x,y,-3),1.2,1.1,['#598a99','#876553','#547f8a'][i%3],rotation=[math.pi/2,0,0]),line('planet-tether',[x,y,-3],[x,11,-3],.04,'#a7a478')]
    s.append(shot(518.033,521.033,palace+planets,[ego,q],[0,5,25],[0,5,-3],'source_ego_celestial_planet_exhibit',bg='#527d7b'))
    s.append(shot(521.033,524.033,palace,[ego],[-1.5,4.8,7],[-1.5,4.3,0],'source_ego_celestial_revelation_closeup',bg='#527d7b'))
    ego2=copy.deepcopy(ego);ego2['sourcePose']['base']=sit();s.append(shot(524.033,527.033,palace+chair('ego-seat',-1.5,0),[ego2],[-1.5,4.8,8],[-1.5,4.1,0],'source_ego_seated_explains_parentage',bg='#527d7b'))
    s.append(scanner(527.033,533.267,True))
    return s

def cosmic_mural():
    n=[b.box('morag-mural-stone',(0,4,0),(8,8,.4),'#3f6252')]
    for k,(x,y) in enumerate([(-1.7,5.5),(1.7,5.5),(-1.7,2.5),(1.7,2.5)]):
        n += [b.cyl('cosmic-relief-head',(x,y,.3),.9,.12,'#7a9474',rotation=[math.pi/2,0,0]),b.box('cosmic-relief-body',(x,y-1,.3),(.25,1.3,.12),'#7a9474')]
        for side in [-1,1]:n.append(line('cosmic-relief-arm',[x,y-.4,.3],[x+side*.9,y+.2,.3],.13,'#7a9474'))
    return n

def cosmic_entities():
    s=[]
    morag=b.env_morag_temple()+cosmic_mural()
    war=person('war-machine','#626e76','#4c5961','#869299','#869299',pos=(-2,0,1),pose={'rightArm':[-1.3,0,0]},parts=[part('war-machine-gun',(0,-1.6,.5),(.3,.3,1.6),'#343d45','rightArm')]);war['sourceNoHair']=True
    neb=person('nebula','#927255','#715b46','#6c99ac','#6c99ac',pos=(2,0,1),pose={'rightArm':[-1.3,0,0]},parts=[part('nebula-metal-plate',(-.4,.1,.65),(.35,.8,.06),'#8f9c9b','head')]);neb['sourceNoHair']=True
    s.append(shot(533.267,533.533,morag,[war],[0,4.8,7],[-2,4.3,1],'source_war_machine_morag_intro',bg='#253b48'))
    s.append(cartoon_insert(533.533,533.933,'squid'))
    for a,c,view in [(533.933,536.9,'wide'),(536.9,539.9,'mural'),(539.9,542.9,'wide'),(542.9,545.9,'mural'),(545.9,548.9,'wide'),(548.9,551.9,'mural'),(551.9,554.9,'mural')]:
        actors=[copy.deepcopy(war),copy.deepcopy(neb)] if view=='wide' else []
        for actor in actors:actor['rotation']=math.pi
        s.append(shot(a,c,morag,actors,[0,5,20] if view=='wide' else [0,4,10],[0,3.8,0],'source_morag_'+view,bg='#253b48'))
    statue=[b.box('eternity-body',(0,6,0),(3,6,1.2),'#19272b'),b.cyl('eternity-head',(0,10,0),2.1,2,'#19272b')]
    for x,ang in [(-2.5,-.8),(-1.4,-.4),(1.4,.4),(2.5,.8)]:statue.append(b.box('eternity-crown',(x,11.5,0),(.35,4,.4),'#19272b',rotation=[0,0,ang]))
    sea=[b.box('eternity-sea',(0,-.2,0),(60,.4,60),'#628890')]+statue
    th=thor_source((0,0,6));th['rotation']=math.pi
    s.append(shot(554.9,557.067,sea,[th],[0,6,30],[0,6,0],'source_thor_approaches_eternity_statue',bg='#9fb8bc'))
    s.append(shot(557.067,566.1,cosmic_mural(),[],[0,4,11],[0,4,0],'source_morag_four_cosmic_entities_carving_closeup',bg='#45635a'))
    return s

def final_goodbyes():
    s=[]
    cockpit=[b.box('pilot-floor',(0,-.2,0),(10,.4,10),'#34434d'),b.box('pilot-wall',(0,4,-4),(10,8,.3),'#293846'),b.box('pilot-console',(0,2.2,1),(5,.5,1.5),'#34434d')]+chair('pilot-seat',0,-.5,'#33404c')
    cap=captain((0,-.2,0),0,pose=sit(),shield=False);cap['sourceNoHair']=False;cap['costumeParts']=[p for p in cap['costumeParts'] if not any(k in p['id'] for k in ['helmet','red-belt','white-belt'])]
    for x in [-.5,.5]:cap['costumeParts'].append(part('wwii-khaki-harness',(x,3,.5),(.3,2,.15),'#9b8b69'))
    cap['costumeParts'].append(part('wwii-tactical-waist',(0,2.3,.48),(1.5,.4,.15),'#8b7e60'))
    cap['sourcePose']['handTargets']={'left':[-.7,2.5,1],'right':[.7,2.5,1]};cap['sourcePose']['keys']={'head':[[0,[0,.1,0]],[.5,[-.1,-.1,0]],[1,[0,0,0]]]}
    broken_window=[b.box('cockpit-window-frame',(0,4,-2),(6,.2,.3),'#626f73')]
    for i in range(15):broken_window.append(line('broken-window-spoke',[0,4,-2],[math.cos(i)*3,4+math.sin(i)*2,-2],.035,'#d2d9d7'))
    s.append(shot(566.1,568.1,cockpit+broken_window,[],[0,4,6],[0,4,-2],'source_damaged_cockpit_glass',bg='#c5c5a5'))
    photo=[b.cyl('compass',(0,3,1),2.8,.2,'#685b49',rotation=[math.pi/2,0,0]),b.box('peggy-compass-photo',(0,3,1.15),(1.2,1.6,.03),'#a6a299'),b.box('peggy-photo-face',(0,3.2,1.18),(.55,.75,.02),'#d2b69c'),b.box('peggy-photo-hair',(0,3.55,1.2),(.7,.4,.03),'#4c4438')]
    s.append(shot(568.1,569.367,cockpit+photo,[],[0,3.5,6],[0,3,1],'source_steve_compass_peggy_portrait',bg='#465058'))
    for a,c,close in [(569.367,571,False),(571,574.167,True),(574.167,577.167,True),(588.833,591.833,True)]:
        s.append(shot(a,c,cockpit,[cap],[0,4.8,7] if close else [0,4.8,11],[0,4.3,0],'source_steve_radio_farewell_'+('closeup' if close else 'medium'),bg='#374b5a'))
    peggy=person('peggy-radio','#5d5b48','#4a4b3f','#dbb799','#47362a',parts=[part('peggy-wavy-hair',(0,-.1,-.6),(1.5,1.7,.3),'#47362a','head'),part('peggy-white-collar',(0,3.8,.43),(1,.25,.08),'#ded9c6')])
    radio=[b.box('radio-console',(0,2,0),(8,.4,3),'#5c6c70')]+[b.box('radio-button',(i*.6,2.25,1),(.3,.1,.3),'#d3c29a') for i in range(-5,6)]
    s.append(shot(577.167,578.8,cockpit+radio,[peggy],[0,4.8,7],[0,4.3,0],'source_peggy_receives_steves_radio_farewell',bg='#58666d'))
    iron=red_mark(tony(armor=True));s.append(shot(578.8,581.8,guardians_ship(),[iron],[3,4.8,8],[0,4,0],'source_ironman_in_alien_ship_before_call',bg='#2a3f53'))
    for a,c,yaw in [(581.8,583.333,1),(583.333,585.833,.5),(585.833,588.833,0)]:
        ton=scarred_tony();ton['rotation']=yaw;ton['sourcePose']['keys']={'head':[[0,[.1,.2,0]],[.5,[0,-.1,0]],[1,[.1,0,0]]]}
        s.append(shot(a,c,guardians_ship(),[ton],[0,4.8,7],[0,4.3,0],'source_tony_calls_pepper_from_alien_ship',bg='#2a3f53'))
    q=quill();q['sourcePose']['handTargets']={'right':[-.4,3.1,.7],'left':[.4,3.1,.7]}
    s.append(shot(591.833,593,[b.box('xandar-wall-intro',(0,4,-4),(20,8,.3),'#bec8b7')],[q],[0,4.8,10],[0,3.7,0],'source_quill_xandar_intro',bg='#c6d0c0'))
    return sorted(s,key=lambda sc:sc['start'])

def watcher(pos=(0,0,0),scale=1):
    a=person('watcher','#546573','#475b69','#b1b8ad','#b1b8ad',pos,parts=[part('watcher-collar',(0,3.9,-.1),(2.3,1,.7),'#52616b')]);a['sourceNoHair']=True;a['scale']=scale
    # The oversized bald head is part of the source design.
    a['costumeParts'].append(part('watcher-cranium',(0,.1,-.12),(1.55,1.5,1.1),'#b1b8ad','head'))
    return a

def xandar(action='run',view='wide'):
    city=[b.box('xandar-ground',(0,-.2,0),(45,.4,45),'#c9d1c2')]
    for x in [-10,-5,5,10]:city.append(b.box('xandar-pavilion',(x,5,-7),(3,10,4),'#e0e6d8'))
    q=quill((-1.1,0,0));gam=person('gamora','#26372d','#202e29','#81a36b','#442b2c',pos=(1.1,0,0),parts=[part('gamora-hair',(0,-.2,-.6),(1.5,1.9,.3),'#442b2c','head')])
    if action=='run':q['sourcePose']['stride']={'rate':9,'amplitude':.8};q['sourcePose']['keys']={'position':[[0,[-1.5,0,0]],[1,[1.5,0,0]]]}
    if action in ['punch','grip']:
        q['sourcePose']['base']['rootRotation']=[0,math.pi/2,0]
        gam['sourcePose']['base']['rootRotation']=[0,-math.pi/2,0]
        gam['sourcePose']['handTargets']={'right':{'keys':[[0,[.4,3.4,.6]],[.35,[-1.1,4.3,.6]],[.7,[-1.1,4.3,.6]],[1,[.4,3.4,.6]]]}}
        q['sourcePose']['keys']={'rootRotation':[[0,[0,math.pi/2,0]],[.5,[.2,math.pi/2,-.4]],[1,[.1,math.pi/2,-.2]]]}
        q['sourcePose']['handTargets']={'left':[.5,3.2,.7]}
    if action=='roll':
        q['sourcePose']['keys']={'position':[[0,[-1,1,0]],[.5,[.3,.6,0]],[1,[2,.6,0]]],'rootRotation':[[0,[0,0,.4]],[.5,[0,0,math.pi]],[1,[0,0,math.tau-.4]]]}
        gam['sourcePose']['keys']={'position':[[0,[1,0,0]],[1,[1,.5,0]]],'rootRotation':[[0,[0,0,0]],[1,[0,0,-math.pi/2]]]}
    ws=[watcher((x,0,-5)) for x in [-4,0,4]]
    cam=[0,5,19];target=[0,3,0]
    if view=='feet':cam=[0,1.2,7];target=[0,1,0]
    if view=='gamora':cam=[1.1,4.8,7];target=[1.1,4.2,0]
    return shot(0,1,city,[q,gam]+ws,cam,target,'source_xandar_'+action+'_'+view,bg='#bdced0')

def watchers_sequence():
    s=[cartoon_insert(593,593.467,'squid')]
    events=[(593.467,594.1,'run','wide'),(594.1,594.3,'run','feet'),(594.3,594.5,'punch','feet'),(594.5,594.833,'roll','wide'),(594.833,596.5,'punch','wide'),(596.5,596.9,'grip','gamora'),(596.9,597.133,'grip','wide'),(597.133,597.6,'roll','wide'),(597.6,597.833,'grip','wide'),(597.833,600.633,'run','wide'),(600.633,602.867,'run','wide'),(602.867,604.367,'grip','wide'),(604.367,605.133,'roll','wide'),(605.133,605.333,'run','feet'),(605.333,605.533,'punch','feet'),(605.533,605.867,'roll','wide')]
    for a,c,act,v in events:
        sc=xandar(act,v);sc['start']=a;sc['duration']=round(c-a,3);sc['source_interval']=[a,c];s.append(sc)
    space=[b.box('cosmic-back',(0,5,-6),(40,25,.3),'#172b4e')]
    for a,c in [(605.867,606.933),(609.933,612.933)]:s.append(shot(a,c,space,[watcher()],[0,4.8,8],[0,4.6,0],'source_uatu_watcher_closeup',bg='#1a2b4b'))
    vision=person('cosmic-vision','#adb2ac','#9baba8','#a5b2ad','#a5b2ad',parts=[part('vision-mind-gem',(0,.35,.69),(.2,.3,.04),'#e2d65d','head')]);vision['sourceNoHair']=True
    s.append(shot(606.933,609.933,space,[vision],[0,4.8,8],[0,4.5,0],'source_cosmic_vision_insert',bg='#5c386d'))
    stan=person('stan-lee','#8a7258','#72644f','#c6b294','#b3b1a2',pos=(-1,0,0),parts=[part('stan-moustache',(0,-.2,.69),(.7,.16,.04),'#bdbbad','head')]);stan['glasses']=True
    astronaut=copy.deepcopy(stan);astronaut['costumeParts'].append(part('spacesuit-collar',(0,3.9,0),(1.7,.4,1.3),'#ccbea1'))
    for a,c in [(612.933,614.8),(617.6,620.467)]:s.append(shot(a,c,space,[astronaut,watcher((2,0,-2),1.2)],[0,5,17],[0,3.5,0],'source_stan_astronaut_speaks_to_watchers',bg='#23375a'))
    van=[b.box('delivery-van',(3,2,-1),(5,4,8),'#dadcd5'),b.box('van-door',(0,2,0),(.15,4,3),'#b2bab4')]
    delivery=copy.deepcopy(stan);delivery['color']='#404d58';delivery['pants']='#3b4851';delivery['costumeParts'].append(part('courier-cap',(0,.8,0),(1.5,.3,1.4),'#343b43','head'))
    s.append(shot(614.8,615.9,van,[delivery],[0,4.8,12],[0,3.5,0],'source_stan_delivery_driver_cameo',bg='#aeb9b6'))
    s.append(shot(615.9,616.4,van,[],[1,3.5,13],[1,2,-1],'source_delivery_van_insert',bg='#aeb9b6'))
    s.append(shot(616.4,617.6,stark_house(),[tony(),person('party-guest','#e0dbce','#43484a','#ba9571',pos=(2,0,-2))],[0,4.8,9],[0,4,0],'source_tony_party_cameo_insert',bg='#c3b093'))
    return sorted(s,key=lambda sc:sc['start'])

def atrium():
    n=[b.box('atrium-floor',(0,-.2,0),(35,.4,35),'#b4c4bd')]
    for x in [-12,-6,0,6,12]:
        n.append(b.box('atrium-frame',(x,7,-7),(.2,14,.2),'#d7e3dc'))
    for y in [3,7,11]:n.append(b.box('atrium-horizontal',(0,y,-7),(30,.15,.2),'#d7e3dc'))
    for x in [-8,8]:n.append(b.box('glass-railing-frame',(x,1.5,0),(.1,3,20),'#b0c4c3'))
    return n

def cap_pair_scene(start,end,action='punch'):
    old=captain((1.5,0,0),-math.pi/2,pose={'leftArm':[-1.25,0,-.1],'rightArm':[-.8,0,.3]})
    new=captain((-1.5,0,.6),math.pi/2,pose={'leftArm':[-1.25,0,-.1],'rightArm':[-.8,0,.3]});new['id']='steve-unmasked';new['sourceNoHair']=False;new['costumeParts']=[p for p in new['costumeParts'] if 'helmet' not in p['id']]
    n=atrium()
    if action=='punch':
        new['sourcePose']['handTargets']={'right':{'keys':[[0,[-.7,3.4,.8]],[.4,[1.5,4.3,.2]],[.6,[1.5,4.3,.2]],[1,[-.7,3.4,.8]]]},'left':[-.8,3,.7]}
        old['sourcePose']['handTargets']={'left':[.5,3.9,.5],'right':{'keys':[[0,[.8,3.5,-.5]],[.7,[-1.2,4.2,.6]],[1,[.8,3.5,-.5]]]}}
        old['sourcePose']['keys']={'rootRotation':[[0,[0,-math.pi/2,0]],[.5,[.25,-math.pi/2,-.2]],[1,[0,-math.pi/2,0]]]}
    elif action=='choke':
        old['sourcePose']['base']={'position':[0,.65,-.65],'rootRotation':[-1.25,0,0]}
        new['sourcePose']['base']={'position':[0,.65,.2],'rootRotation':[-1.25,0,0]}
        old['sourcePose']['handTargets']={'left':[.5,1.9,-3.4],'right':[-.5,1.9,-3.4]}
        new['sourcePose']['handTargets']={'left':[.6,1.8,-3.1],'right':[-.6,1.8,-3.1]}
        new['sourcePose']['keys']={'head':[[0,[.1,0,0]],[.5,[.2,.1,0]],[1,[.1,0,0]]]}
        n += [b.box('shattered-glass-'+str(i),((i%5-2)*.8,.02,-i//5),(.3,.02,.15),'#d4e5e2') for i in range(20)]
    elif action=='scepter':
        old['sourcePose']['base']={'position':[3,.7,0],'rootRotation':[0,0,math.pi/2]}
        new['position']=[-2,0,0];new['sourcePose']['base']['rootRotation']=[0,math.pi/2,0]
        new['sourcePose']['handTargets']={'right':{'keys':[[0,[-.8,2.5,.4]],[.5,[0,1.8,.4]],[1,[0,1.8,.4]]]}}
        staff=b.group('blue-mind-stone-scepter',[b.cyl('scepter-shaft',(0,1.1,0),.09,2.2,'#b1a16b'),b.cyl('glow-blue-mind-stone',(0,2.2,0),.3,.2,'#79caff')],(0,-1.52,0),bone='rightArm',contactAim={'tipTarget':[.5,1.6,.4]})
        new['costumeParts'].append(staff)
    cam=[0,4.8,14] if action=='punch' else [0,6,4] if action=='choke' else [0,5.5,23]
    return shot(start,end,n,[old,new],cam,[0,1.5,-2] if action=='choke' else [0,3.5,0] if action!='scepter' else [0,2,0],'source_cap_vs_cap_'+action,bg='#c7dbd7')

def market():
    n=[b.box('market-ground',(0,-.2,0),(40,.4,30),'#ab9a75')]
    for x in [-7,7]:
        n += [b.box('market-building',(x,5,-4),(7,10,8),'#b2a17c'),b.box('market-awning',(x,3,1),(6,.15,4),'#8e4638')]
    return n

def crossbones_scene(start,end,view='fight'):
    rum=person('rumlow','#343b37','#343b37','#b9987b','#443d31',pos=(1.2,0,0),parts=[part('crossbones-vest',(0,3,.48),(1.4,1.7,.2),'#4d5550')]+[part('crossbones-cheek-scar',(x,.05,.68),(.2,.5,.025),'#7c6656','head') for x in [-.4,.4]])
    cap=captain((-1.2,0,0),.5,shield=False);cap['color']='#24343c';cap['costumeParts']=[p for p in cap['costumeParts'] if not p['id'].startswith(('red-belt','white-belt'))];cap['costumeParts'] += [part('cap-goggle-l',(-.3,.1,.69),(.42,.28,.06),'#2f3a3e','head'),part('cap-goggle-r',(.3,.1,.69),(.42,.28,.06),'#2f3a3e','head')]
    n=market();cast=[rum,cap];cam=[0,4.8,17];target=[0,3.5,0]
    if view=='fight':
        rum['sourceMask']=True
        rum['costumeParts'] += [part('skull-mask',(0,0,.65),(1.2,1,.08),'#9c9a83','head')]+[part('skull-eye',(x,.1,.71),(.3,.22,.04),'#252b29','head') for x in [-.32,.32]]
        for arm in ['leftArm','rightArm']:rum['costumeParts'].append(part('powered-gauntlet',(0,-1.1,0),(.9,.85,.9),'#4c5755',arm))
        rum['sourcePose']['base']['rootRotation']=[0,-math.pi/2,0]
        cap['sourcePose']['base']['rootRotation']=[0,math.pi/2,0]
        rum['sourcePose']['handTargets']={'right':{'keys':[[0,[.5,3.4,.4]],[.35,[-1.2,4.4,.2]],[.55,[-1.2,4.4,.2]],[1,[.5,3.4,.4]]]}}
        cap['sourcePose']['keys']={'rootRotation':[[0,[0,math.pi/2,0]],[.5,[.2,math.pi/2,-.3]],[1,[0,math.pi/2,0]]]}
        cap['sourcePose']['handTargets']={'right':{'keys':[[0,[-.5,3,.4]],[.7,[1.2,4.2,.5]],[1,[-.5,3,.4]]]}}
    if view=='rumlow':cam=[1.2,4.8,7];target=[1.2,4.5,0]
    if view=='cap':cam=[-1.2,4.8,7];target=[-1.2,4.5,0]
    if view=='bomb':
        n += [b.box('bomb-pack',(1.2,2.8,.65),(1.15,.8,.25),'#494b3e')]+[line('bomb-wire',[.8+i*.15,2.5,.8],[.8+i*.15,3.1,.8],.025,'#a64536') for i in range(5)];cam=[1.2,3,6];target=[1.2,2.8,.6]
    if view=='explosion':
        blast=b.box('market-blast',(0,3,0),(1,1,1),'#f7b565');b.track(blast,'scale',[.1,.1,.1],[16,14,10],.1,.8);n.append(blast)
    return shot(start,end,n,cast,cam,target,'source_crossbones_'+view,bg='#c0b394')

def bucky_distraction():
    s=[]
    for a,c,act in [(620.467,620.967,'punch'),(620.967,621.733,'punch'),(621.733,621.867,'punch'),(621.867,622.067,'punch'),(622.067,622.367,'punch'),(622.367,622.567,'punch'),(622.567,622.6,'punch'),(622.6,622.8,'punch'),(622.8,625.8,'choke'),(625.8,626.6,'scepter'),(626.6,627.7,'punch'),(627.7,631.433,'choke'),(631.433,634.433,'scepter'),(647.7,650.733,'choke'),(650.733,651.533,'scepter')]:s.append(cap_pair_scene(a,c,act))
    for a,c,v in [(634.433,634.933,'fight'),(634.933,636.8,'fight'),(636.8,637.433,'fight'),(637.433,642.533,'rumlow'),(642.533,644.833,'cap'),(644.833,645.133,'rumlow'),(645.133,645.7,'bomb'),(645.7,646.1,'cap'),(646.1,646.4,'bomb'),(646.4,646.633,'explosion'),(646.633,647.7,'explosion')]:s.append(crossbones_scene(a,c,v))
    return sorted(s,key=lambda sc:sc['start'])

def dossier_texture():
    from PIL import Image,ImageDraw,ImageFont
    path=WORK/'tex/abidjan_dossier.png';im=Image.new('RGB',(1000,650),'#1d2628');d=ImageDraw.Draw(im);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',27)
    d.rectangle((12,12,988,638),outline='#9b8965',width=3);d.text((30,20),'ABIDJAN OPERATION',font=f,fill='#bca26c');d.text((30,80),'5° 20\' 27" N\n4° 01\' 41" W',font=f,fill='#e3e4d9')
    d.rectangle((25,170,650,610),fill='#78817b');d.text((680,50),'STRIKE TEAM:\nDELTA',font=f,fill='#d7d8cc')
    for y,name,hair in [(200,'CLINT BARTON\nHAWKEYE','#554435'),(420,'NATASHA ROMANOFF\nBLACK WIDOW','#91462e')]:
        d.text((680,y-60),name,font=f,fill='#c5c2ae');d.rectangle((710,y,850,y+120),fill='#c2ad91');d.rectangle((710,y,850,y+27),fill=hair);d.rectangle((680,y+120,880,y+150),fill='#36464a')
    # Rebuilt block-character CCTV figures in the operation still.
    for x,c in [(170,'#788779'),(440,'#39494a')]:
        d.rectangle((x,280,x+95,390),fill='#c1b39a');d.rectangle((x-25,390,x+120,590),fill=c);d.rectangle((x,270,x+95,300),fill='#56463a')
    im.save(path);return str(path)

def abidjan_detail():
    s=[];pep=person('pepper','#dcd6c8','#5b5c4f','#dbb69a','#bf9d64',pos=(2,0,0))
    s.append(shot(651.533,653.933,stark_house(),[tony(),pep],[0,4.8,12],[0,3.5,0],'source_tony_and_pepper_dinner_insert',bg='#8e856c'))
    s.append(cartoon_insert(653.933,654.233,'squid'))
    coulson=person('phil-coulson','#333d42','#30383c','#c2a584','#5e523d',pos=(-1.5,0,0),parts=[part('coulson-white-shirt',(0,3,.45),(.7,1.8,.04),'#dfe0d3'),part('coulson-tie',(0,3,.5),(.17,1.5,.04),'#343a39')])
    ton=tony((1.5,0,0));ton['color']='#9a8072'
    s.append(shot(654.233,656.633,stark_house(),[coulson,ton],[0,4.8,13],[0,3.5,0],'source_coulson_tony_discuss_operation_dossier',bg='#a29578'))
    panel=b.sign('abidjan-dossier','',(0,4,1),(8,5.2,.06),image_path=dossier_texture())
    for a,c in [(656.633,657.033),(657.233,669.467)]:s.append(shot(a,c,stark_house()+[panel],[],[0,4,12],[0,4,1],'source_dossier_abidjan_coordinates_exact_dms',bg='#6b796f'))
    s.append(shot(657.033,657.233,stark_house(),[coulson],[0,4.8,8],[-1.5,4.2,0],'source_coulson_reaction_closeup',bg='#a29578'))
    # Block-built coast, lagoon, bridge and street grid reproduce the map insert.
    mapnodes=[b.box('map-land',(0,0,0),(24,.1,18),'#6b7962'),b.box('abidjan-lagoon',(0,.07,0),(6,.03,18),'#314b5a'),b.box('abidjan-coast',(0,.08,7),(24,.03,3),'#344f5d')]
    for x in [-10,-8,-6,6,8,10]:mapnodes.append(b.box('map-road',(x,.09,-1),(.1,.02,12),'#b4b09b'))
    for z in [-6,-4,-2,0,2,4]:mapnodes.append(b.box('map-road',(0,.1,z),(22,.02,.12),'#b4b09b'))
    mapnodes += [b.box('abidjan-bridge',(0,.15,1),(8,.06,.3),'#c5c2af'),b.sign('map-label','ABIDJAN',(5,2,0),(4,1,.04),bg='#45594d',border='#d8d7c3')]
    s.append(shot(669.467,676.3,mapnodes,[],[0,22,9],[0,0,0],'source_abidjan_map_location_insert',bg='#6e817c'))
    return sorted(s,key=lambda sc:sc['start'])

def dance_insert(start,end):
    a=person('source-meme-dancer','#73756f','#ad9e72','#c2a17b','#494b42',pose={'rootRotation':[0,math.pi,.2],'leftArm':[-.2,0,-.3],'rightArm':[-.3,0,.3]},parts=[part('meme-ballcap',(0,.75,0),(1.5,.3,1.5),'#4a4d43','head')])
    a['sourcePose']['keys']={'rootRotation':[[0,[0,math.pi,.2]],[.4,[0,math.pi,-.2]],[1,[0,math.pi,.1]]],'leftLeg':[[0,[-.2,0,0]],[.4,[.25,0,0]],[1,[-.2,0,0]]],'rightLeg':[[0,[.25,0,0]],[.4,[-.2,0,0]],[1,[.25,0,0]]]}
    return shot(start,end,[b.box('meme-wall',(0,4,-3),(12,8,.2),'#c4bda1')],[a],[0,4.5,12],[0,3,0],'source_meme_dance_insert_authored_steps',bg='#b9b29a')

def waterfall():
    n=[b.box('ritual-cliff',(-5,-1.7,0),(16,3.4,18),'#706b59'),b.box('cliff-wall',(-4,5,-7),(18,10,2),'#7c7665'),b.box('waterfall',(4,-1,-5),(3,18,.2),'#8fb7b9'),b.box('river',(5,-18,0),(8,.1,20),'#668e92')]
    for x in [-9,-6,-3,0]:n.append(b.box('rock-ledge',(x,3,-5),(2.8,1,2),'#827b65'))
    return n

def ritual_throw(start,end,fall=False,duel=False):
    kill=person('killmonger','#795034','#252d29','#795034','#232720',pos=(0,0,0),parts=[part('killmonger-dread-'+str(i),((i-3)*.18,.4-(i%3)*.15,.4),(.12,.9,.18),'#232720','head',rotation=[0,0,(i-3)*.07]) for i in range(7)],face='angry')
    for j in range(5):
        for i in range(6):kill['costumeParts'].append(part('killmonger-ritual-scar',((i-2.5)*.2,2.4+j*.25,.44),(.07,.07,.04),'#9b7653'))
    tc=person('tchalla-ritual','#6d462f','#29342d','#6d462f','#1e241e',pos=(2.6,4.3,-1.1),pose={'rootRotation':[0,0,math.pi/2]})
    if duel:
        kill['id']='mbaku';kill['skin']='#654b36';kill['color']='#654b36';kill['sourceNoHair']=True
        kill['costumeParts']=[part('mbaku-fur-collar',(0,3.8,-.1),(2,.8,1.2),'#716450'),part('mbaku-beard',(0,-.4,.65),(1,.8,.1),'#302a23','head')]
        tc['position']=[-2,0,0];tc['sourcePose']['base']={'rootRotation':[0,math.pi/2,0]};kill['position']=[2,0,0];kill['sourcePose']['base']['rootRotation']=[0,-math.pi/2,0]
        tc['sourcePose']['handTargets']={'right':{'keys':[[0,[-1,3.2,.5]],[.4,[1,3.8,.5]],[1,[-1,3.2,.5]]]},'left':[-1.6,3,.5]}
        kill['sourcePose']['handTargets']={'right':[1.2,3.8,.5],'left':[1.2,2.7,.5]}
        tc['costumeParts'] += [dict(b.cyl('tchalla-round-shield',(0,-1.4,.3),1.6,.12,'#97875a',rotation=[math.pi/2,0,0]),bone='leftArm'),dict(b.cyl('tchalla-spear',(0,-1.4,0),.1,3,'#8d8062'),bone='rightArm')]
        kill['costumeParts'].append(dict(b.cyl('mbaku-staff',(0,-1.4,0),.15,4,'#6b6045'),bone='rightArm'))
        kill['sourcePose']['keys']={'rootRotation':[[0,[0,-math.pi/2,0]],[.5,[.15,-math.pi/2,-.25]],[1,[0,-math.pi/2,0]]]}
    elif fall:
        kill['sourcePose']['handTargets']={'left':[1,4.2,-.5],'right':[1,4.5,.2]}
        tc['sourcePose']['keys']={'position':[[0,[4,2,0]],[1,[7,-12,0]]],'rootRotation':[[0,[0,0,1.8]],[1,[.4,.2,2.7]]]}
    else:
        kill['sourcePose']['handTargets']={'left':{'keys':[[0,[-1.5,4,-.8]],[.5,[0,4.3,-.5]],[1,[1.3,4.2,0]]]},'right':{'keys':[[0,[1.5,4,-.8]],[.5,[2,4.4,-.5]],[1,[2.5,4.1,0]]]}}
        tc['sourcePose']['keys']={'position':[[0,[2.6,4.3,-1.1]],[.5,[3.3,4.3,-.7]],[.7,[4,3.8,0]],[1,[5,-3,0]]],'rootRotation':[[0,[0,0,math.pi/2]],[.5,[0,0,math.pi/2]],[1,[.2,0,2.5]]]}
    sc=shot(start,end,waterfall(),[kill,tc],[8,9,15] if fall else [0,5,17],[6,-4,0] if fall else [0,3.5,0],'source_ritual_staff_and_shield_duel' if duel else 'source_killmonger_throws_tchalla_over_waterfall'+('_fall' if fall else ''),bg='#7c9a9b')
    if fall:sc['cameraEndPosition']=[8,3,12];sc['cameraEndTarget']=[6,-8,0]
    return sc

def okoye_knows():
    s=[dance_insert(676.3,676.8)]
    for a,c,fall in [(676.8,679.867,False),(679.867,680.733,False),(680.733,682.867,True),(690.2,691.067,False),(691.067,693.2,True),(693.2,695.633,False),(695.633,698.567,False)]:s.append(ritual_throw(a,c,fall,duel=a in [676.8,693.2,695.633]))
    okoye=person('okoye-standing','#a63732','#6a332b','#6b402c','#6b402c',pos=(2.5,2,-4),parts=[part('okoye-gold-neck',(0,3.9,0),(1.2,.45,.9),'#c0a263')]);okoye['sourceNoHair']=True
    elders=[person('ritual-elder-'+str(i),['#2e5371','#76503e','#7a3b42'][i%3],'#4c5140','#7c553b',pos=((i-2)*2,0,-3),pose={'rootRotation':[.65,0,0],'head':[.4,0,0]}) for i in range(5)]
    kill=person('killmonger-coronation','#795034','#252d29','#795034','#232720',face='angry')
    ramonda=person('ramonda-blue-turban','#28399e','#23378d','#8b684b','#8b684b',pos=(1.7,0,.8),yaw=-math.pi/2,parts=[part('ramonda-turban',(0,.75,0),(1.8,.8,1.6),'#293ba6','head'),part('ramonda-turban-top',(0,1.15,0),(1.3,.5,1.3),'#293ba6','head')])
    ramonda['sourcePose']['handTargets']={'right':{'keys':[[0,[.4,5.2,.5]],[.5,[-.4,5.2,.5]],[1,[.4,5.2,.5]]]}}
    ramonda['costumeParts'].append(part('coronation-hair-tool',(0,-1.52,0),(.5,.05,.1),'#b8a66f','rightArm'))
    s.append(shot(682.867,684.933,waterfall(),[kill,ramonda],[0,5.3,8],[0,4.8,0],'source_ramonda_performs_killmonger_coronation',bg='#7c9a9b'))
    guards=[person('dora-ledge-'+str(i),'#a63832','#6d342d','#734c35','#734c35',pos=((i%5-2)*2.4,2+(i//5)*2,-5)) for i in range(10)]
    back=copy.deepcopy(kill);back['rotation']=math.pi;back['position']=[0,0,4]
    arrow=[b.box('okoye-highlight-arrow',(2.5,9,-4),(.12,1.3,.1),'#cc3938'),dict(id='okoye-arrow-tip',shape='wedge',position=[2.5,8,-4],size=[.6,.6,.1],rotation=[0,0,math.pi],color='#cc3938')]
    for a,c in [(684.933,686.833),(687.667,689.467)]:s.append(shot(a,c,waterfall()+arrow,[back,okoye]+elders+guards,[0,7,24],[0,4,-3],'source_okoye_remains_standing_as_elders_bow',bg='#7c9a9b'))
    s.append(shot(686.833,687.667,waterfall(),[kill],[0,4.8,7],[0,4.4,0],'source_killmonger_coronation_closeup',bg='#7c9a9b'))
    kill=person('killmonger-close','#795034','#252d29','#795034','#232720',face='angry')
    s.append(shot(689.467,690.2,waterfall(),[kill],[0,4.8,8],[0,4.4,0],'source_killmonger_suspicious_closeup',bg='#7c9a9b'))
    tc=person('tchalla-return','#19262d','#1b282e','#714c35','#1e241e',pose={'leftArm':[-.2,0,-.6],'rightArm':[-.2,0,.6]},costume='panther');tc['sourceMask']=False;tc['costumeParts']=[p for p in tc['costumeParts'] if p['id']=='panther-necklace']
    for a,c in [(698.567,700.333),(700.333,702.467),(702.467,705.133)]:s.append(shot(a,c,ruins(),[tc],[0,4.8,10],[0,4,0],'source_tchalla_returns_in_panther_armor',bg='#b8b89e'))
    th=thor_source(axe=False);th['sourcePose']['handTargets']={'left':[.6,3.5,.7],'right':[-.6,3.5,.7]}
    s.append(shot(705.133,706.433,helicarrier(),[th],[0,4.8,10],[0,4,0],'source_thor_helicarrier_detail_intro',bg='#5a7781'))
    return sorted(s,key=lambda sc:sc['start'])

def bilgesnipe():
    s=[dance_insert(706.433,706.8)]
    coul=person('coulson','#2d424e','#2b3b44','#c6a98a','#5e503d',pos=(-2,-.2,-1),pose=sit(),parts=[part('coulson-tie',(0,3,.46),(.15,1.5,.04),'#293035')])
    th=thor_source((1.5,0,0),axe=False)
    for a,c,v in [(706.8,708.267,'wide'),(708.267,711.267,'coulson'),(711.267,714.267,'thor'),(714.267,718.433,'thor'),(718.433,721.433,'coulson')]:
        cam=[0,5,18] if v=='wide' else [-2,4.8,8] if v=='coulson' else [1.5,5,9];target=[0,3.5,0] if v=='wide' else [-2,4,-1] if v=='coulson' else [1.5,4.3,0]
        s.append(shot(a,c,helicarrier(),[coul,th],cam,target,'source_thor_coulson_bilgesnipe_conversation_'+v,bg='#5a7781'))
    junk=b.env_sakaar_junkyard()
    ship=b.group('valkyrie-junkyard-ship',[b.box('junk-ship-cabin',(0,3,0),(6,5,5),'#5e6968'),b.box('junk-ship-wing',(0,3,0),(16,.5,3),'#667574')],(0,0,-5))
    horned_head=b.group('bilgesnipe-head',[b.box('bilgesnipe-skull',(0,1.2,0),(3,2,2.2),'#9c9a83'),b.box('bilgesnipe-snout',(0,.7,1.4),(2,1.2,1.3),'#9c9a83')]+[b.cyl('bilgesnipe-horn',(x,2.5,0),.4,2.5,'#858573',rotation=[0,0,ang]) for x,ang in [(-1.2,-.8),(1.2,.8)]],(-3,0,2))
    tied=thor_source((0,0,0),axe=False,pose={'leftArm':[-.5,0,-.4],'rightArm':[-.5,0,.4]})
    for i in range(5):tied['costumeParts'].append(part('thor-capture-net',(0,1.5+i*.5,.5),(2.6,.05,.1),'#414a46'))
    val=person('valkyrie','#3c4a48','#3b4846','#9d7857','#292d25',pos=(2,0,0),parts=[part('valkyrie-hair',(0,-.2,-.55),(1.5,1.9,.3),'#292d25','head')])
    for a,c,v in [(721.433,722.7,'wide'),(722.7,724.433,'ship'),(724.433,725.6,'net'),(725.6,727.433,'valkyrie'),(727.433,730.433,'valkyrie'),(730.433,733.433,'wide'),(733.433,737.2,'head')]:
        cam=[0,7,29];target=[0,3,-1]
        if v=='net':cam=[-2,5,7];target=[-2,1.5,1]
        if v=='valkyrie':cam=[2,4.8,8];target=[2,4,0]
        if v=='head':cam=[-3,3.8,9];target=[-3,1.7,2]
        actors=[] if v in ['ship','head','wide'] else [copy.deepcopy(tied),copy.deepcopy(val)]
        if v=='valkyrie':
            actors=[copy.deepcopy(val)]
            actors[0]['sourcePose']['handTargets']={'right':{'keys':[[0,[2.5,4.6,.6]],[.4,[2.5,4.6,.6]],[1,[2.8,2.7,.6]]]}}
            actors[0]['costumeParts'].append(dict(b.cyl('valkyrie-drink',(0,-1.52,0),.22,.6,'#873e3c'),bone='rightArm'))
        s.append(shot(a,c,junk+[ship,horned_head],actors,cam,target,'source_sakaar_bilgesnipe_'+v,bg='#b0b5a1'))
    return s

def ravens():
    s=[]
    odin_game=person('odin-game','#295a67','#3b525b','#b9b19a','#aaa89a',pos=(1.5,0,0),parts=[part('odin-game-eye-patch',(.3,.1,.68),(.4,.3,.04),'#303834','head')])
    atreus=person('atreus','#6c7d91','#576472','#c0a480','#705d45',pos=(-1.5,0,0));atreus['scale']=.72
    forest=[b.box('norse-ground',(0,-.2,0),(30,.4,30),'#626c5c')]+[b.cyl('norse-tree',(x,6,-4),.7,12,'#505c4d') for x in [-9,-6,-3,0,3,6,9]]
    forest=[b.box('norse-stone-terrace',(0,-.2,0),(35,.4,30),'#929b8a'),b.box('norse-parapet',(0,1,-6),(30,2,.5),'#9a9f8b')]
    for i in range(10):forest.append(b.box('norse-ruined-rock',((i-5)*3,.3,-4),(1.4,.6,1.8),'#7d877c'))
    for a,c,swarm in [(737.2,741.467,False),(741.467,744.467,True),(744.467,746.867,False),(746.867,747.467,True)]:
        actors=[copy.deepcopy(odin_game),copy.deepcopy(atreus)];nodes=copy.deepcopy(forest)
        actors[0]['rotation']=-math.pi/2;actors[1]['rotation']=math.pi/2
        actors[0]['sourcePose']['keys']={'rightArm':[[0,[-.2,0,.1]],[.6,[-.9,0,.3]],[1,[-.4,0,.1]]]}
        if swarm:
            actors=actors[1:]
            for i in range(28):
                x=(i%7-3)*.25;y=2+(i//7)*.7
                raven=b.blocky_raven('odin-raven-'+str(i),(1.5+x,y,0));b.track(raven,'position',[1.5+x,y,0],[x*5,y+3,-4-(i%3)],0,1);b.track(raven,'rotation',[0,0,-.4],[.4,1.4,.4],0,1);nodes.append(raven)
        s.append(shot(a,c,nodes,actors,[0,5,12],[0,3.5,0],'source_norse_odin_'+('dissolves_into_ravens' if swarm else 'speaks_to_atreus'),bg='#8a9c8a'))
    od=person('odin','#a18b53','#74613e','#c8b18f','#dad6c1',pos=(0,-.2,-2),pose=sit(),parts=[part('odin-white-beard',(0,-.5,.65),(1,1.2,.2),'#dad6c1','head'),part('odin-gold-helmet',(0,.7,0),(1.5,.4,1.5),'#b29950','head'),part('odin-gold-eyepatch',(.3,.1,.69),(.4,.3,.04),'#b29b5b','head')])
    for x,ang in [(-.5,-.45),(.5,.45)]:od['costumeParts'].append(part('odin-helmet-horn',(x,1.2,0),(.2,1.5,.25),'#b29950','head',[0,0,ang]))
    n=b.env_asgard_throne()+chair('odin-throne',0,-2,'#c5a957')+[b.blocky_raven('huginn',(-1.2,2.4,-1.6)),b.blocky_raven('muninn',(1.2,2.4,-1.6))]
    for a,c,v in [(747.467,749.7,'close'),(749.7,750.467,'wide'),(750.467,753.133,'close'),(753.133,754.167,'close'),(754.167,755.5,'wide'),(755.5,761.967,'wide')]:s.append(shot(a,c,n,[od],[0,5.1,8] if v=='close' else [0,7,24],[0,4.4,-2] if v=='close' else [0,3.5,-2],'source_odin_throne_two_perched_ravens_'+v,bg='#c5ab72'))
    th=thor_source((-1.4,0,0),axe=False);odwalk=copy.deepcopy(od);odwalk['position']=[1.4,0,0];odwalk['sourcePose']['base']={}
    for a,c in [(761.967,763.167),(763.167,763.2),(763.2,764.833),(764.833,765.033),(765.033,765.833),(765.833,768.6)]:
        th2=copy.deepcopy(th);th2['sourcePose']['keys']={'position':[[0,[-1.4,0,0]],[1,[-1.4,0,1]]]};th2['sourcePose']['stride']={'rate':5,'amplitude':.3}
        s.append(shot(a,c,b.env_asgard_throne(),[th2,odwalk],[0,5,16],[0,3.7,0],'source_thor_odin_balcony_conversation',bg='#c5ab72'))
    return s

def bus():
    n=[b.box('bus-floor',(0,-.2,0),(8,.4,25),'#4c625c'),b.box('bus-roof',(0,7,0),(8,.2,25),'#d2d4be')]
    for side in [-1,1]:
        for z in [-8,-4,0,4,8]:n += [b.box('bus-seat',(side*2,1.6,z),(2.5,.3,1.6),'#708476'),b.box('bus-seat-back',(side*2,2.6,z-.7),(2.5,2,.15),'#708476'),b.box('bus-window-frame',(side*3.8,4.5,z),(.1,4,.1),'#b7c2b1')]
    return n

def phone_text_texture():
    from PIL import Image,ImageDraw,ImageFont
    p=WORK/'tex/peter_to_happy.png';im=Image.new('RGB',(400,650),'#e5ece9');d=ImageDraw.Draw(im);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',26)
    d.text((30,20),'Happy',font=f,fill='#283f4b')
    for i in range(4):
        y=120+i*110;d.rounded_rectangle((30,y,380,y+90),radius=12,fill='#337c99')
        if i==2:d.text((45,y+20),'I quit band.',font=f,fill='white')
        else:
            for j in range(3):d.rectangle((45,y+18+j*17,340-(j%2)*55,y+23+j*17),fill='#b7d7dc')
    im.save(p);return str(p)

def call_hud(start,end):
    nodes=[b.box('hud-background',(0,4,-1),(12,8,.2),'#3f6e73')]
    for x in [-5.5,5.5]:nodes.append(b.box('spider-mask-hud-edge',(x,4,2),(.5,8,.2),'#982c35'))
    for i,(x,y,w,h,tony_face) in enumerate([(-3,5.3,3,2,False),(3,5.3,3,2,False),(-3,2.6,3,2,False),(3,2.6,3,2,False),(0,3.4,3,2.6,True)]):
        nodes += [b.box('hud-tile-'+str(i),(x,y,0),(w,h,.1),'#3e777d'),b.box('hud-crane-'+str(i),(x-.7,y,.1),(.35,h,.1),'#b99e4a',rotation=[0,0,.3])]
        for xx in [-w/2,w/2]:nodes.append(b.box('glow-hud-vertical',(x+xx,y,.2),(.035,h,.04),'#4ea6ba'))
        for yy in [-h/2,h/2]:nodes.append(b.box('glow-hud-horizontal',(x,y+yy,.2),(w,.035,.04),'#4ea6ba'))
        scale=.75 if tony_face else .55;skin='#d6a67d' if tony_face else '#c6ad8e'
        head=[b.cyl('call-head',(0,0,0),1.4,1.4,skin),b.cyl('call-hair',(0,.68,0),1.42,.3,'#201912' if tony_face else '#84765a')]
        for xx in [-.28,.28]:head.append(b.box('call-eye',(xx,.1,.7),(.1,.1,.03),'#172025'))
        mouth=b.box('call-mouth',(0,-.3,.71),(.32,.06,.03),'#3a2b23')
        if tony_face:
            head += [b.box('call-goatee',(0,-.5,.68),(.45,.2,.05),'#35251b')]
            for xx in [-.2,.2]:head.append(b.box('call-beard-side',(xx,-.35,.69),(.08,.3,.04),'#35251b'))
            # Finite mouth movements accompany the source's actual spoken reply.
            if start>=779.333:b.track(mouth,'scale',[1,1,1],[1,2.2,1],.2,.4);b.track(mouth,'scale',[1,2.2,1],[1,1,1],.4,.6)
        head.append(mouth);g=b.group('call-'+('tony' if tony_face else 'vulture')+'-'+str(i),head,(x,y,.5),scale=scale);nodes.append(g)
    # Source has yellow dock/crane machinery behind the call tiles.
    for x in [-4,-1,2,5]:nodes.append(b.box('dock-crane-hud',(x,4,-.5),(.4,9,.1),'#b68a35',rotation=[0,0,.4]))
    return shot(start,end,nodes,[],[0,4,12],[0,4,0],'source_spider_hud_tony_video_call_and_vulture_tracking_tiles',bg='#447582')

def happy_detail():
    s=[dance_insert(768.6,769.067)]
    ship=[b.box('boat-cabin',(0,2,-4),(12,4,8),'#436d79'),b.box('boat-bridge-window',(0,3,0.1),(10,1.2,.1),'#234b5b'),b.box('boat-deck',(0,-.2,0),(30,.4,30),'#597d8d'),b.box('boat-roof',(0,4,-3),(12,.25,10),'#5b879b',rotation=[.14,0,0])]
    sp=spider(pose={'position':[0,3.2,-2],'leftLeg':[-.8,0,-.2],'rightLeg':[.8,0,.2],'rightArm':[-.5,0,.3],'leftArm':[-.5,0,-.3]})
    sp['sourcePose']['footTargets']={'left':[-.8,4,-1],'right':[.8,4,-1]}
    sp['sourcePose']['handTargets']={'left':[-1,4.4,-1],'right':[1,4.4,-1]}
    # Video-call HUD with Tony framed by the workshop's smaller remote-view tiles.
    hud=guardians_ship();callton=tony()
    for x,y in [(-3,5),(3,5),(-3,2.5),(3,2.5)]:
        hud += [b.box('hud-upper',(x,y+1,1),(2.6,.07,.06),'#62bfca'),b.box('hud-lower',(x,y-1,1),(2.6,.07,.06),'#62bfca'),b.box('hud-left',(x-1.3,y,1),(.07,2,.06),'#62bfca'),b.box('hud-right',(x+1.3,y,1),(.07,2,.06),'#62bfca')]
    for a,c,v in [(769.067,772.067,'spider'),(772.067,773.3,'roof'),(773.3,775.067,'hud'),(775.067,777.067,'hud'),(777.067,777.833,'hud'),(777.833,779.333,'roof'),(779.333,780.867,'hud'),(780.867,782.167,'roof'),(782.167,786.933,'hud')]:
        if v=='hud':sc=call_hud(a,c)
        else:sc=shot(a,c,ship,[sp],[0,5.7,6] if v=='spider' else [0,4.8,17],[0,7.7,-2] if v=='spider' else [0,6,-2],'source_spider_on_boat_roof_band_practice_excuse',bg='#a2c5ce')
        s.append(sc)
    s.append(shot(786.933,789.933,stark_house(),[spider()],[0,4.8,9],[0,4.2,0],'source_spider_reaction_insert',bg='#9f947a'))
    peter=person('peter-bus','#343e42','#333d40','#d1b08c','#49362a',pos=(1,-.2,0),pose=sit());ned=person('ned-bus','#8b8170','#4d594f','#b7926b','#252923',pos=(-1.5,-.2,0),pose=sit())
    phone=b.group('peter-phone',[b.box('phone-body',(0,0,0),(.8,1.4,.1),'#20292b'),b.sign('phone-message-screen','',(0,0,.06),(.7,1.2,.02),image_path=phone_text_texture())],(1,2.8,1))
    peter['sourcePose']['handTargets']={'right':[1.25,2.5,1],'left':[.75,2.5,1]}
    for a,c,v in [(789.933,792.033,'bus'),(792.033,793.8,'phone'),(793.8,794.833,'bus'),(794.833,797.5,'phone'),(797.5,799.767,'bus')]:
        busnodes=[node for node in bus() if node['id']!='bus-seat-back' or node['position'][2]<0]
        s.append(shot(a,c,busnodes+[phone],[peter,ned],[1,3.2,4.6] if v=='phone' else [0,4.8,7],[1,2.8,1] if v=='phone' else [0,3.2,0],'source_peter_texts_happy_on_bus_'+v,bg='#a7b8ad'))
    return s

def ancestral_environment(night=False):
    n=b.env_wakanda_savanna(night)
    for p in n:
        if p['id']=='wak-fl':p['color']='#25354b' if night else '#b69d65'
        if p['id']=='wak-sky':p['color']='#23345f' if night else '#d6b88c'
    return n

def ancestral_plane():
    s=[]
    tc=person('tchalla-herb','#744f38','#343a31','#744f38','#20241e',pose={'rootRotation':[-.7,0,0],'position':[0,1,0]})
    herb=[b.box('herb-bed',(0,1,-1),(3,.3,6),'#b33b36'),b.cyl('purple-herb-bowl',(1.8,2,1),.7,.3,'#786ab4')]
    s.append(shot(799.767,801.133,herb,[tc],[0,5,12],[0,3,0],'source_tchalla_drinks_purple_herb_ritual',bg='#8d4343'))
    s.append(cartoon_insert(801.133,801.533))
    tc=person('tchalla-white-robe','#d1d4cc','#b8c3bd','#714c34','#20241e',pos=(1.6,0,0),yaw=-.4)
    father=person('tchaka-night','#6d746f','#5c6967','#806149','#a4a79a',pos=(-1.6,0,0),yaw=.4)
    tc['costumeParts'] += [part('robe-collar',(0,3.85,.4),(1.2,.25,.15),'#d8e0d8')]
    tc['sourcePose']['keys']={'head':[[0,[0,-.2,0]],[.5,[.12,.2,0]],[1,[0,0,0]]]}
    s.append(shot(801.533,802.733,herb,[person('tchalla-herb-close','#744f38','#343a31','#744f38','#20241e',pose={'position':[0,1,0],'rootRotation':[-.7,0,0]})],[0,4,5],[0,3,-2],'source_tchalla_finishes_herb',bg='#8d4343'))
    tree=[b.box('ancestral-tree-trunk',(0,5,-4),(1.3,10,1.2),'#26334b')]
    for x,angle in [(-4,-.6),(4,.6)]:tree.append(b.box('ancestral-branch',(x/2,8,-4),(.55,7,.65),'#26334b',rotation=[0,0,angle]))
    for x in [-5,-2,2,5]:tree.append(b.box('ancestral-tree-crown',(x,10,-4),(5,1.2,4),'#263750'))
    night=ancestral_environment(True)+tree
    for a,c,v in [(802.733,805.767,'tchalla'),(805.767,807.967,'tchalla'),(807.967,810.033,'back'),(810.033,813.933,'embrace'),(813.933,816.967,'wide')]:
        son=copy.deepcopy(tc);dad=copy.deepcopy(father)
        if v=='back':son['rotation']=math.pi;actors=[son];cam=[1.6,5,12];target=[0,4,-2]
        elif v=='embrace':
            son['position']=[.65,0,0];dad['position']=[-.65,0,0];son['rotation']=-math.pi/2;dad['rotation']=math.pi/2
            son['sourcePose']['handTargets']={'left':[-.65,3.3,.5],'right':[-.65,3.3,-.5]};dad['sourcePose']['handTargets']={'left':[.65,3.3,-.5],'right':[.65,3.3,.5]}
            actors=[son,dad];cam=[3,4.8,7];target=[0,4,0]
        else:actors=[son,dad] if v=='wide' else [son];cam=[0,5,17] if v=='wide' else [1.6,4.8,7];target=[0,3.5,0] if v=='wide' else [1.6,4.3,0]
        sc=shot(a,c,night,actors,cam,target,'source_night_ancestral_'+v,bg='#25365d');sc['sunColor']='#779cff';sc['sunEnergy']=1.3;s.append(sc)
    apartment=[b.box('oakland-wall',(0,4,-5),(20,8,.3),'#4b4938'),b.box('oakland-floor',(0,-.2,0),(20,.4,20),'#514b3b'),b.box('oakland-window',(5,4,-4.7),(3,4,.1),'#394b51')]
    young=person('young-tchaka','#1d2928','#202926','#705139','#222620',parts=[part('tchaka-traditional-trim',(0,3,.45),(.25,1.7,.06),'#baa77e')])
    guards=[person('dora-'+str(i),'#88352d','#622d27','#734b36','#734b36',pos=((i*2-1)*3,0,0),parts=[part('dora-gold-collar',(0,3.9,0),(1.2,.4,.8),'#b69b59')]) for i in range(2)]
    s.append(shot(816.967,818,apartment,guards,[0,4.8,14],[0,3.5,0],'source_oakland_dora_milaje',bg='#4a4b3e'))
    s.append(shot(818,820,apartment,[young],[0,4.8,7],[0,4.3,0],'source_young_tchaka_oakland_flashback',bg='#4a4b3e'))
    dayfather=person('tchaka-day','#886c43','#a08c5c','#806149','#a4a79a',pos=(-1.6,0,0),parts=[part('kente-wrap',(-.3,3,.45),(.9,2,.12),'#9a7b45')])
    ancestors=[person('ancestor-'+str(i),['#943a36','#d0bc85','#748873'][i%3],'#807a55','#7b583d',pos=((i-2)*2.7,0,-4)) for i in range(5)]
    for a,c,v in [(820,822.167,'tchalla'),(822.167,823.033,'back'),(823.033,826.067,'wide'),(826.067,826.733,'father'),(826.733,829.733,'tchalla')]:
        cam=[1.6,4.8,6] if v=='tchalla' else [-1.6,4.8,8] if v=='father' else [0,5,22]
        target=[1.6,4.2,0] if v=='tchalla' else [-1.6,4.2,0] if v=='father' else [0,3.5,-1]
        son=copy.deepcopy(tc)
        if v in ['back','wide']:son['rotation']=math.pi
        s.append(shot(a,c,ancestral_environment(),[son,dayfather]+ancestors,cam,target,'source_daylight_ancestral_plane_'+v,bg='#d1af7d'))
    couple=[person('thor-couch','#40483b','#364337','#d3b08d','#927746',pos=(-.7,-.2,0),pose=sit()),person('jane-couch','#4c5b60','#455764','#d6bca4','#69543c',pos=(.7,-.2,0),pose=sit())]
    s.append(shot(829.733,830.367,guardians_ship()+chair('couple-seat',0,0),couple,[0,4.8,10],[0,3.2,0],'source_thor_jane_couch_intro',bg='#485346'))
    return s

def blue_thor(pos=(0,0,0)):
    a=thor_source(pos,axe=False);a['color']='#285486';a['sleeveless']=True
    for p in a['costumeParts']:
        if p['id']=='armor-disc':p['color']='#d2b366'
    a['costumeParts'] += [part('blue-gold-left-trim',(-.55,3.25,.5),(.15,1.3,.1),'#d3b567'),part('blue-gold-right-trim',(.55,3.25,.5),(.15,1.3,.1),'#d3b567'),part('thor-gold-armor',(0,2.8,.45),(1.2,.8,.12),'#bfaa61')]
    return a

def jane_hero(pos=(1.8,0,0)):
    return person('jane-thor','#6d7b85','#4c606e','#dfbc9c','#c5ab72',pos,parts=[part('jane-red-cape',(0,2.5,-.55),(1.7,3.8,.15),'#9e3032'),part('jane-blonde-hair',(0,-.2,-.58),(1.5,1.85,.3),'#c5ab72','head'),part('jane-silver-armor',(0,3,.45),(1.3,1.6,.12),'#abb4b2')])

def korg(pos=(2,0,0)):
    ps=[]
    for x,y in [(-.5,3.4),(.5,3.4),(0,2.7),(-.45,2.2),(.45,2.2)]:ps.append(part('korg-rock',(x,y,.4),(.65,.6,.3),'#82928e'))
    ps += [part('korg-fur-collar',(0,3.9,-.2),(2.2,.7,1.1),'#c3c6b9'),part('korg-chest-strap',(0,3,.55),(.3,2,.15),'#68564b',rotation=[0,0,-.5])]
    a=person('korg','#778b88','#566c6b','#82928e','#82928e',pos,parts=ps);a['scale']=1.28;a['sourceNoHair']=True;return a

def jane_hospital(start,end,view='bed'):
    n=[b.box('hospital-floor',(0,-.2,0),(20,.4,20),'#98aea6'),b.box('hospital-wall',(0,4,-7),(20,8,.3),'#b7ccc2'),b.box('hospital-mattress',(0,2,-2),(2.4,.35,5.5),'#d7dfd4',rotation=[.45,0,0]),b.box('hospital-pillow',(0,3.1,-4.2),(2.1,.4,1.1),'#eceee1',rotation=[.45,0,0])]
    a=person('jane-hospital','#e5e6d9','#c9d3c8','#d6bca4','#4e4033',pose={'position':[0,1,0],'rootRotation':[-1.1,0,0],'leftArm':[-.3,0,-.2],'rightArm':[-.3,0,.2]},parts=[part('jane-short-hair',(0,.15,-.55),(1.4,1.4,.3),'#4e4033','head')])
    if view=='front':a['sourcePose']['base']={'position':[0,0,0]}
    for j in range(5):
        for i in range(5):a['costumeParts'].append(part('hospital-shirt-dot',((i-2)*.25,2.3+j*.3,.42),(.04,.04,.02),'#3f554d'))
    return shot(start,end,n,[a],[0,5,10] if view!='front' else [0,4.8,7],[0,2.8,-2] if view!='front' else [0,4.3,0],'source_jane_cancer_hospital_'+view,bg='#a4bdb1')

def final_mjolnir():
    s=[cartoon_insert(830.367,831)]
    tavern=[b.box('tavern-floor',(0,-.2,0),(25,.4,25),'#5e5441'),b.box('tavern-wall',(0,5,-4),(25,10,.3),'#594f3f')]
    casual=person('thor-tavern','#303d36','#303a36','#d3b08d','#927746',pose={'rightArm':[-1.4,0,0]},parts=[part('thor-long-hair',(0,-.2,-.55),(1.5,1.8,.35),'#927746','head'),part('thor-tavern-beard',(0,-.4,.65),(.8,.6,.15),'#927746','head')])
    s.append(shot(831,834,tavern,[casual],[0,4.8,12],[0,3.7,0],'source_thor_futile_mjolnir_summoning_gesture',bg='#485848'))
    j=jane_hero((0,0,0));h=b.mjolnir('jane-held-mjolnir',(.9,1.8,.25));j['sourcePose']['handTargets']={'right':[.9,2.4,.25]}
    s.append(shot(834,834.367,rooftop()+[h],[j],[0,2,6],[.5,1.8,0],'source_mjolnir_stays_in_janes_hand_closeup',bg='#b2c6c5'))
    for a,c,v in [(834.367,837,'korg'),(837,840.033,'jane'),(840.033,841.667,'jane'),(841.667,842.267,'korg'),(842.267,844.167,'wide'),(844.167,845.233,'hammer'),(857.567,860.65,'korg')]:
        th=blue_thor((-1.7,0,0));th['rotation']=math.pi/2;th['sourcePose']['handTargets']={'right':[-.7,3.5,1],'left':{'keys':[[0,[-1,3,.8]],[.5,[0,3.5,.8]],[1,[-1,3,.8]]]}}
        th['costumeParts'].append(dict(b.stormbreaker('thor-blue-stormbreaker',(0,-1.52,0)),bone='rightArm'))
        ja=jane_hero((1.8,0,0));ja['rotation']=-math.pi/2;hammer=b.mjolnir('mjolnir-beside-jane',(2.7,1.8,.8));ja['sourcePose']['handTargets']={'right':[2.7,2.4,.8]}
        cast=[th,korg((2,0,-1))] if v=='korg' else [th,ja]
        cam=[0,5,15] if v=='wide' else [0,4.8,9] if v=='korg' else [4,4.8,7] if v=='jane' else [2.7,2,7];target=[0,3.7,0] if v!='hammer' else [2.7,1.8,.3]
        s.append(shot(a,c,rooftop()+[hammer],cast,cam,target,'source_mjolnir_will_not_leave_jane_'+v,bg='#aebfc0'))
    s.append(jane_hospital(845.233,848.233,'front'))
    weak=person('jane-crawling','#c3d0c5','#5b736c','#d6bca4','#69543c',pose={'position':[0,.1,0],'rootRotation':[1.2,0,0],'leftLeg':[.15,0,0],'rightLeg':[-.15,0,0]})
    weak['sourcePose']['handTargets']={'left':[-1,.2,3.7],'right':[1,.2,3.7]};weak['sourcePose']['keys']={'position':[[0,[0,.1,0]],[1,[0,.1,.4]]]}
    grass=[b.box('jane-lawn',(0,-.15,0),(30,.3,30),'#567b49'),b.mjolnir('mjolnir-on-grass',(0,.8,5))]
    s.append(shot(848.233,850.267,grass,[weak],[0,3,14],[0,1.5,2],'source_weak_jane_crawls_toward_mjolnir',bg='#829c7e'))
    s.append(jane_hospital(850.267,851.667));s.append(jane_hospital(851.667,852.2,'close'))
    hot=person('thor-hotdog','#ad3033','#743f32','#d3b08d','#927746',pos=(0,-.2,0),pose=dict(sit(),rootRotation=[0,-.2,.2]),parts=[part('hotdog-red-cap',(0,.8,0),(1.5,.35,1.4),'#b72c32','head'),part('thor-hotdog-beard',(0,-.4,.65),(.8,.6,.15),'#927746','head')])
    suit=b.hotdog_suit('hotdog-costume',(0,0,0));suit['bone']='root';hot['costumeParts'].append(suit)
    s.append(shot(852.2,855.2,tavern+chair('hotdog-chair',0,0),[hot],[0,4.5,10],[0,3,0],'source_thor_reclines_in_hotdog_costume',bg='#826a4b'))
    s.append(shot(855.2,857.567,tavern+[b.mjolnir('foreground-mjolnir',(0,3,1.5))],[hot],[0,3.4,5],[0,3,1.5],'source_mjolnir_near_reclining_hotdog_thor',bg='#826a4b'))
    return sorted(s,key=lambda sc:sc['start'])

def christmas_and_suit():
    s=[]
    lab=[b.box('lab-floor',(0,-.2,0),(30,.4,24),'#242b30'),b.box('lab-wall',(0,5,-7),(30,10,.3),'#31383c'),b.box('robot-pedestal',(-2,1,0),(1.4,2,1.4),'#adb6b9'),b.cyl('robot-upper',(-2,2.5,0),.35,2,'#989fa3'),b.box('robot-elbow',(-2,3.5,0),(.6,.6,.6),'#5a646b'),b.box('robot-forearm',(-1.4,3.5,0),(1.8,.3,.35),'#b2b7b9'),b.sign('dume-party-hat','DUM-E',(-1,4.3,0),(.65,.8,.05),bg='#e7e5db',border='#e7e5db')]
    lab=[p for p in lab if p['id']!='dume-party-hat']
    for k in range(12):lab.append(b.cyl('dume-white-party-hat',(-1,4.0+k*.07,0),.6*(1-k/12),.075,'#e7e5db'))
    lab+=b.env_stark_mansion(True)[-10:]
    a=tony((1.5,0,0));a['sourcePose']['keys']={'rightArm':[[0,[-.4,0,.1]],[.5,[-1.2,0,.2]],[1,[-.5,0,.1]]],'head':[[0,[0,-.2,0]],[1,[0,.1,0]]]}
    s.append(shot(21.92,24.133,lab,[a],[1.8,4.5,14],[0,3,0],'source_tony_and_dume_in_christmas_lab',bg='#27333d'))
    s.append(shot(24.133,26.067,lab,[tony()],[1.2,4.9,7],[0,4.4,0],'source_tony_lab_recording_closeup',bg='#27333d'))
    s.append(shot(26.067,28.233,stark_house(),[tony(armor=True,open_mask=True)],[1.2,4.9,7],[0,4.4,0],'source_gold_armor_open_helmet',bg='#b59c77'))
    maya=house_cast()[0];a=tony(pos=(1,0,-2),armor=True,open_mask=True);a['sourcePose']['keys']={'position':[[0,[1,0,-2]],[1,[1,0,0]]]};a['sourcePose']['stride']={'rate':5.5,'amplitude':.4}
    s.append(shot(28.233,29.5,stark_house(),[maya,a],[0,5,17],[0,3,0],'source_ironman_approaches_maya_in_christmas_house',bg='#b59c77'))
    s.append(shot(29.5,30,stark_house(),[maya,a],[-4,5,15],[1,3,0],'source_suit_steps_by_recessed_floor',bg='#b59c77'))
    cast=house_cast();cast[0]['sourcePose']['keys']={'leftArm':[[0,[-.5,0,-.3]],[.5,[-1.1,0,-.6]],[1,[-.8,0,-.4]]]}
    s.append(shot(30,32.067,stark_house(),cast,[4,5.1,15],[0,3.6,0],'source_maya_pepper_tony_stockings_background',bg='#b59c77'))
    s.append(shot(32.067,34.533,stark_house(),cast,[-3,5.1,10],[-1,4,0],'source_maya_tony_over_shoulder_conversation',bg='#b59c77'))
    cast=house_cast();cast[2]['sourcePose']['keys']={'head':[[0,[0,-.15,0]],[.3,[0,.1,0]],[.7,[.1,-.25,0]],[1,[0,-.15,0]]],'rightArm':[[0,[-.1,0,0]],[.25,[-.55,0,.2]],[.6,[-.1,0,0]],[1,[-.3,0,.1]]]}
    cast[1]['sourcePose']['keys']={'head':[[0,[0,.1,0]],[.5,[0,-.2,0]],[1,[0,.1,0]]]}
    s.append(shot(34.533,44.8,stark_house(),cast,[3.5,5.1,15],[0,3.6,-1],'source_stockings_j_d_during_three_person_conversation',bg='#b59c77'))
    for start,end,kind in [(44.8,45.533,'wrist'),(45.533,46.467,'hand'),(46.467,48.533,'armor'),(48.533,50.4,'flight'),(50.4,52.5,'heli'),(52.5,53.533,'hand'),(53.533,55.5,'armor'),(55.5,57.367,'flight'),(57.367,59.233,'hand'),(59.233,60.233,'wrist'),(60.233,61.967,'hand'),(61.967,62.1,'wrist'),(62.1,68.667,'hand'),(68.667,70.8,'armor'),(70.8,71.633,'peter-entry')]:
        if kind=='hand':sc=suit_hand(start,end)
        elif kind=='armor':sc=armor_cabin(start,end)
        elif kind=='flight':sc=iron_flight(start,end)
        elif kind=='heli':
            kids=[b.cyl('helicopter-fuselage',(0,2,0),2.5,6,'#25333d',rotation=[math.pi/2,0,0]),b.cyl('helicopter-canopy',(0,2,2),2.2,2,'#607f8b',rotation=[math.pi/2,0,0]),b.box('helicopter-tail',(0,2,-5),(.6,.7,5),'#25333d'),b.box('rotor',(0,3.7,0),(13,.12,.3),'#1c252d'),b.box('rotor-cross',(0,3.7,0),(.3,.12,13),'#1c252d')]
            for x in [-1.2,1.2]:kids.append(b.cyl('helicopter-skid',(x,.4,0),.12,7,'#46535b',rotation=[math.pi/2,0,0]))
            h=b.group('helicopter',kids,(0,0,-1))
            s0=[b.box('helipad',(0,-.15,0),(30,.3,30),'#657078'),h]
            sc=shot(start,end,s0,[],[10,5,16],[0,2,-1],'source_helicopter_seen_through_cabin_window',bg='#536575')
        elif kind=='peter-entry':
            p=person('peter-entry','#3c454b','#2c383c','#d0ae8c','#4b382b',pos=(0,0,-2));p['sourcePose']['keys']={'position':[[0,[0,0,-3]],[1,[0,0,-2]]]};p['sourcePose']['stride']={'rate':5,'amplitude':.3}
            entry=b.env_apartment()+[b.box('apartment-door',(0,2.6,-4.8),(2.5,5.2,.12),'#8f8a70')]
            sc=shot(start,end,entry,[p],[0,4.8,16],[0,3,-2],'source_peter_enters_new_apartment',bg='#8a8b77')
        else:
            a=tony(pos=(0,-.2,-1),pose=sit(),keys={'leftArm':[[0,[-1.0,0,-.3]],[1,[-1.2,0,-.2]]],'rightArm':[[0,[-.8,0,.4]],[1,[-1.05,0,.4]]],'head':[[0,[.1,0,0]],[1,[.2,-.1,0]]]})
            a['sourcePose']['handTargets']={'left':[-.15,3.2,.4],'right':[.15,3.3,.4]}
            sc=shot(start,end,helicopter(),[a],[.3,4.3,8],[0,3,-.5],'source_tony_adjusts_wrist_in_helicopter',bg='#25333c')
        s.append(sc)
    return s

def main():
    path=WORK/'scene_plan.json'
    backup=WORK/'replication_original_scene_plan.json'
    if not backup.exists():backup.write_bytes(path.read_bytes())
    plan=json.loads(backup.read_text())
    fixed=opening()+christmas_and_suit()+spider_and_office()+cap_loki_and_peggy()+battle_and_helmets()+thanos_tony_respect()+web_control()+cap_scale_armor()+loki_wormhole()+stronger_shields()+mantis_stance()+galaga_sequence()+thor_carol_sequence()+deadpool_sequence()+prison_record()+ego_reveal()+cosmic_entities()+final_goodbyes()+watchers_sequence()+bucky_distraction()+abidjan_detail()+okoye_knows()+bilgesnipe()+ravens()+happy_detail()+ancestral_plane()+final_mjolnir()
    boundary=860.65
    tail=[]
    for sc in plan['scenes']:
        end=sc['start']+sc['duration']
        if end<=boundary:continue
        if sc['start']<boundary:sc['start']=boundary;sc['duration']=round(end-boundary,3)
        tail.append(sc)
    plan['scenes']=fixed+tail
    plan['replication_repair']={'status':'in_progress_not_approved','implemented_source_range':[0,boundary],'remaining_source_range':[boundary,860.65]}
    for a,c in zip(plan['scenes'],plan['scenes'][1:]):assert abs(a['start']+a['duration']-c['start'])<.002
    path.write_text(json.dumps(plan,indent=2))
    (WORK/'source_repair_candidate.json').write_text(json.dumps(plan,indent=2))
    old_script=WORK/'replication_original_script.txt'
    if not old_script.exists():old_script.write_bytes((WORK/'script.txt').read_bytes())
    import re
    words=[]
    for block in re.split(r'\n\s*\n',b.SRT_PATH.read_text().strip()):
        lines=block.splitlines()
        if len(lines)>=3:words.append(b.clean_caption_text(' '.join(lines[2:])).replace(r'\N',' '))
    corrected=WORK/'source_word_timings.corrected.json'
    (WORK/'script.txt').write_text((' '.join(w['text'] for w in json.loads(corrected.read_text())) if corrected.exists() else '\n'.join(words))+'\n')
    print(f'Authored {len(fixed)} source-specific opening shots; full duration retained; NOT APPROVED')

if __name__=='__main__':main()
