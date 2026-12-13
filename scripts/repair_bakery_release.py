"""Repair the recorded bakery defects with physical contact and portal continuity."""
import copy,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from repair_elevator_release import ROOT,load,save,hand,path,n,paper
from storyboard_objects import *

def stage(sc,nodes,actors=None):
    sc['props']=[dict(type='story_stage',nodes=scene_ground('bread')+nodes)]
    if actors is not None:sc['actors']=actors
    sc['story_evidence']=dict(status='repaired_pending_render_review',objects=[v['id'] for v in nodes],expected=sc['shot_intent'])
def portal():
    o=n('oven',(0,0,-2));h=child(o,'-hinge');h['rotation']=[0,-1.5,0];h.pop('tracks',None);return o
def inside(template,pos=(0,.3,-2.5),scale=.55):
    a=copy.deepcopy(template);a.update(id='OldBaker',role='chef',hair='#d7d3ce',position=list(pos),scale=scale,animation='idle');a.pop('motion',None);a.pop('hand_targets',None);return a
def ledger():
    pages=[]
    for side in (-1,1):
        pages.append(box('ledger-page'+str(side),(side*1.2,3.7,0),(2.3,3,.08),'#fff1cf'))
        for row in range(5):pages.append(sign('order'+str((side,row)),f'{2027+row*20}: BREAKFAST',(side*1.2,4.8-row*.55,.06),(2.1,.45,.1)))
    return [n('desk',(0,0,0)),group('century-ledger',pages),sign('ledger-heading','100 YEARS RESERVED',(0,5.8,-.5),(5,.8,.1))]
def calendar():
    hinge=group('calendar-leaf',[paper('YEAR 2',(0,-.65,.04),'dated-leaf')],(.2,4.6,.8));hinge['children'][0]['scale']=.75
    track(hinge,'rotation',[0,0,0],[-math.pi,0,0],.4,.85)
    return [box('calendar-post',(.2,2.3,.65),(.2,4.6,.2),'#805f43'),paper('YEAR 1',(.2,3.95,.75),'calendar-board'),hinge]
def signature_nodes():
    out=ROOT/'assets/signatures';out.mkdir(exist_ok=True)
    for name,color in [('current','#30201c'),('old','#ac9d87')]:
        im=Image.new('RGB',(800,400),'#fff1cf');d=ImageDraw.Draw(im)
        f=ImageFont.truetype('/System/Library/Fonts/Supplemental/SnellRoundhand.ttc',130)
        d.text((80,90),'Elio',font=f,fill=color);d.line((90,290,710,290),fill=color,width=3)
        im.save(out/f'{name}.png')
    return [n('desk'),sign('signature-now','',(-1.25,3.5,.1),(2.2,1.2,.1),image_path=str(out/'current.png')),
            sign('signature-old','',(1.25,3.5,.1),(2.2,1.2,.1),image_path=str(out/'old.png')),
            box('signature-stand-left',(-1.25,2.85,0),(.15,1.2,.2),'#ac875b'),box('signature-stand-right',(1.25,2.85,0),(.15,1.2,.2),'#ac875b')]

def crooked_crusts(plan):
    def walk(nodes):
        for g in nodes:
            children=g.get('children',[])
            if any(c['id'].endswith('-crust') for c in children):
                if not any(c['id']==g['id']+'-crooked-end' for c in children):children.append(box(g['id']+'-crooked-end',(.7,.28,0),(.4,.65,.8),'#d8943d',rotation=[0,0,.17]))
                for j,c in enumerate(v for v in children if '-slash' in v['id']):c['rotation']=[0,.45 if j==0 else -.2,0]
            walk(children)
    for sc in plan['scenes']:
        for prop in sc['props']:
            if prop.get('type')=='story_stage':walk(prop['nodes'])

def part_one():
    p,plan=load('005-bread-tomorrow-p1');sc=plan['scenes']
    # Keep purchases/returns visibly attached to the customer's hand or counter.
    roots=sc[0]['props'][0]['nodes']
    if not any(v['id']=='today-counter' for v in roots):roots.append(n('desk',(-.8,0,1),i='today-counter'))
    sc[0]['actors'][0]['position']=[-3.6,0,.8]
    sc[0]['cameraPosition']=[0,6,26]
    sc[2]['actors'][0]['position']=[0,0,-1.3]
    for pr in sc[7]['props']:
        for node in pr.get('nodes',[]):
            if node['id']=='cake':node['position'][1]=2.4
        if not any(node['id']=='cake-counter' for node in pr.get('nodes',[])):pr['nodes'].append(n('desk',i='cake-counter'))
    sc[7]['actors'][0]['position']=[-2.85,0,.8]
    hand(sc[1]['actors'][0],'right',path([-.8,2.8,1],[-1.7,2.8,1]))
    a=sc[3]['actors'][0];a.update(position=[-1.5,0,1.3],animation='idle');hand(a,'right',path([-1,3,1],[0,2.5,0]))
    a=sc[10]['actors'][0];d=sc[10]['duration'];a.update(position=[-2.7,0,1.5],animation='idle',motion={'from':[-2.7,0,1.5],'to':[-.7,0,1.5],'delay':d*.15,'seconds':d*.65})
    hand(a,'right',path([-2,2.7,1],[0,2.7,.7]))
    stage(sc[10],[n('desk'),move(n('loaf',(-2,2.5,1)),[0,2.5,.7])],[a])
    emer,baker=sc[11]['actors'];emer.update(position=[-2,0,1.4],animation='idle');baker.update(position=[2,0,1.4],animation='idle')
    emer.pop('motion',None);baker.pop('motion',None)
    hand(emer,'right',{'keys':[[0,[-1,2.7,.7]],[.475,[0,2.7,.7]],[1,[0,2.7,.7]]]})
    hand(baker,'left',{'keys':[[0,[0,2.7,.7]],[.475,[0,2.7,.7]],[1,[1,2.7,.7]]]})
    stage(sc[11],[n('desk'),move(n('loaf',(-1,2.5,.7)),[1,2.5,.7])],[emer,baker])
    a=sc[5]['actors'][0];a.update(position=[0,0,-.4],animation='idle');hand(a,'left',[-1,2.7,1]);hand(a,'right',[1,2.7,1])
    a=sc[9]['actors'][0];a.update(position=[-1.7,0,0],animation='idle')
    hand(a,'right',[-.8,3.2,.8])
    spoon=group('wooden-spoon',[box('spoon-handle',(0,.55,0),(.12,1.1,.12),'#a27341'),box('spoon-bowl',(0,1.25,0),(.3,.35,.1),'#a27341')],(-.8,3.2,.8),rotation=[0,0,-.927])
    stage(sc[9],calendar()+[spoon,n('oven',(2,0,-2),rattle=True)],[a])
    for index in (12,13):
        actors=sc[index]['actors'];nodes=[n('desk'),box('stale-loaf',(0,2.6,.7),(1.65,.7,.85),'#8e7960')]
        if index==12:
            nodes[-1]=appear(nodes[-1],.4,.7);nodes += [vanish(n('loaf',(0,2.4,.7)),.35,.65),n('shelf',(1,0,-2)),appear(n('loaf',(1,3.4,-2),i='returned-stock'))]
        else:
            for a in actors:a['animation']='refuse'
            nodes += [sign('terms','UNUSED TOMORROWS ONLY',(0,5.8,-2),(5,.8,.1))]
        stage(sc[index],nodes,actors)
    a=sc[14]['actors'][0];a.update(position=[-2,0,0],animation='idle');hand(a,'right',path([-.8,2.2,.2],[-.8,4,.2]))
    cake=move(n('cake',(0,2,0)),[0,3.8,0]);reservation=paper('RESERVATION',(0,2.02,.2));reservation['rotation']=[-math.pi/2,0,0]
    stage(sc[14],[n('desk',(0,-.25,0)),cake,reservation],[a])
    stage(sc[15],ledger(),sc[15]['actors'])
    stage(sc[16],signature_nodes(),sc[16]['actors']);sc[16]['actors'][0]['position']=[2.7,0,.1];hand(sc[16]['actors'][0],'left',[.3,3,.25])
    a=inside(sc[18]['actors'][0],(0,0,-5),.62)
    hand(a,'left',[-.5,1.7,-4.3]);hand(a,'right',{'keys':[[0,[.5,1.7,-4.3]],[.5,[0,1.7,-4.3]],[1,[.5,1.7,-4.3]]]})
    stage(sc[18],[portal(),n('desk',(0,0,-4),scale=.7)]+[n('plate',(x,1.7,-4.3),i='plate'+str(x),scale=.5) for x in (-.6,0,.6)],[a])
    old=inside(sc[19]['actors'][0],(0,0,-4),.62);old['face']='panicked';hand(old,'right',[.5,2,-3])
    emer=next(a for a in sc[19]['actors'] if a['id']=='Emer');emer['position']=[-2.7,0,0]
    stage(sc[19],[portal(),n('cake',(2,2,1)),move(box('dropped-spoon',(.5,2,-3),(.13,1.4,.15),'#a47442'),[.5,.2,-3],.35,.8)],[old,emer])
    crooked_crusts(plan);save(p,plan)

def part_two():
    p,plan=load('006-bread-tomorrow-p2');sc=plan['scenes']
    for index in (0,1,2):
        nodes=sc[index]['props'][0]['nodes'];nodes=[v for v in nodes if v['id'] not in ('ground','rear-left','rear-right','oven')]
        if index==0:
            old=inside(sc[index]['actors'][0])
            nodes=[box('empty-plate-table',(0,1.1,-2),(3.2,.2,1.4),'#b88351')]
            for x in (-1.4,1.4):
                for z in (-2.5,-1.5):nodes.append(box('table-leg'+str((x,z)),(x,.7,z),(.15,.8,.15),'#8e6442'))
            nodes += [n('plate',(0,1.25+j*.1,-2),i='empty-plate'+str(j),scale=.7) for j in range(5)]
            stage(sc[index],[portal()]+nodes,[old])
        elif index==1:
            for node in nodes:
                if node['id']=='cake':node['position'][2]=2.1
            for a in sc[index]['actors']:
                if a['id']=='Mjay':hand(a,'left',[1,2.5,2.1]);hand(a,'right',[2.6,2.5,2.1])
            stage(sc[index],[portal()]+nodes,sc[index]['actors'])
        else:
            old=inside(sc[index]['actors'][0],(0,.3,-1.8));hand(old,'left',[-.6,2.6,-.9]);hand(old,'right',[.6,2.6,-.9])
            stage(sc[index],[portal(),n('cake',(2.2,2.2,.8))],[old])
    a=sc[3]['actors'][0];d=sc[3]['duration'];a.update(position=[3.5,0,1.4],animation='idle',motion={'from':[3.5,0,1.4],'to':[1.7,0,1.4],'delay':d*.15,'seconds':d*.65})
    hand(a,'left',path([2.8,3.2,1],[1,2.6,.7]))
    stage(sc[3],[n('desk'),move(n('cake',(1.8,3,1)),[0,2.4,.7])],[a])
    stage(sc[5],[n('desk',(0,-1.4,0))]+[appear(n('plate',(0,.95+j*.15,0),i='empty-plate'+str(j)),.1*j,.3+.1*j) for j in range(6)],[])
    hand(sc[8]['actors'][0],'right',[-.9,2.7,.5])
    a=sc[11]['actors'][0];d=sc[11]['duration'];a.update(position=[3.6,0,.3],animation='idle',motion={'from':[3.6,0,.3],'to':[2.8,0,.3],'delay':d*.15,'seconds':d*.65})
    hand(a,'left',path([3,2.6,1.4],[1,2.6,1.4]))
    stage(sc[11],[n('desk',(0,0,.7)),n('loaf',(-1,2.4,0),i='original'),move(n('loaf',(3,2.4,1.4),i='today'),[1,2.4,1.4])],[a])
    stage(sc[6],ledger()+[n('cake',(-1,2.4,1))],sc[6]['actors'])
    for index in (9,12):
        nodes=[v for v in sc[index]['props'][0]['nodes'] if v['id'] not in ('ground','rear-left','rear-right','desk')]
        stage(sc[index],[n('desk',(0,0,.5))]+nodes,sc[index]['actors'])
    nodes=[n('desk')]+calendar()
    for j,(x,y) in enumerate(((-.9,2.4),(.9,2.4),(-.9,3.15),(.9,3.15))):nodes.append(appear(n('loaf',(x,y,0),i='attempt'+str(j)),j*.1,.4+j*.1))
    stage(sc[10],nodes,sc[10]['actors'])
    old=sc[13]['actors'][0];old.update(position=[1.5,0,-.3],animation='idle');hand(old,'left',path([.575,2.65,.7],[1.1,4.2,.7]))
    stage(sc[13],[n('desk'),box('remaining-loaf',(-.25,2.65,.7),(1.15,.65,.8),'#d8943d'),box('exposed-crumb',(.33,2.65,.7),(.04,.6,.75),'#ffe5aa'),
                  move(box('broken-piece',(.575,2.65,.7),(.5,.65,.8),'#d8943d'),[1.1,4.2,.7])],[old])
    emer=sc[15]['actors'][0];emer.update(position=[0,0,-.3],animation='idle');hand(emer,'left',path([-.9,3,1],[-1.7,3,1]));hand(emer,'right',path([.9,3,1],[1.7,3,1]))
    halves=[]
    for side in (-1,1):
        page=group('reservation-half'+str(side),[box('paper-half'+str(side),(0,0,0),(1,1.5,.06),'#fff1cd')]+[box('ink'+str((side,j)),(0,.45-j*.3,.04),(.75,.035,.01),'#6e6456') for j in range(4)],(side*.5,3,1))
        move(page,[side*1.3,3,1]);halves.append(page)
    stage(sc[15],halves,[emer])
    nodes=[portal(),n('basket',(-2,0,-1),i='delivery-carton'),n('basket',(2,0,-1),i='delivery-carton2'),
           appear(n('loaf',(-2,.5,-1),i='refill-left')),appear(n('loaf',(2,.5,-1),i='refill-right')),
           move(n('sack',(2,1,-3)),[2,0,-3]),vanish(group('future-bakery',[n('desk'),n('shelf',(0,0,-2))],(0,0,-5)),.4,.95)]
    stage(sc[16],nodes,sc[16]['actors'])
    o=portal();track(child(o,'-hinge'),'rotation',[0,-1.5,0],[0,0,0],.8,.98)
    old=inside(sc[17]['actors'][0],(0,.3,-1.8));d=sc[17]['duration'];old['motion']={'from':[0,.3,-1.8],'to':[0,.3,-3.2],'delay':d*.55,'seconds':d*.2}
    hand(old,'right',{'keys':[[0,[.57,2.25,-1.4]],[.45,[.27,2.25,-.7]],[.75,[.55,2.3,-2.7]],[1,[.55,2.3,-2.7]]]})
    emer=copy.deepcopy(sc[15]['actors'][0]);emer.update(position=[-2.5,0,.4]);emer.pop('hand_targets',None);hand(emer,'right',[-.87,2.25,-.7])
    recipe=paper('FIRST RECIPE',(0,2.25,-1.4),'recipe');recipe['scale']=.6;move(recipe,[-.3,2.25,-.7],.15,.45)
    stage(sc[17],[o,recipe],[old,emer])
    emer,baker=sc[19]['actors'];emer.update(position=[-2,0,1.4],animation='idle');baker.update(position=[2,0,1.4],animation='idle')
    hand(emer,'right',{'keys':[[0,[-1,2.6,.7]],[.475,[-.25,2.6,.7]],[1,[-.25,2.6,.7]]]})
    hand(baker,'left',{'keys':[[0,[-.25,2.6,.7]],[.475,[-.25,2.6,.7]],[1,[.5,2.6,.7]]]})
    stage(sc[19],[n('desk'),n('loaf',(-1,2.4,0),i='one'),n('loaf',(1,2.4,0),i='two'),move(n('coin',(-1,2.6,.7)),[.5,2.6,.7])],[emer,baker])
    hand(sc[21]['actors'][0],'right',[-.9,3.5,1])
    crooked_crusts(plan);save(p,plan)

if __name__=='__main__':part_one();part_two()
