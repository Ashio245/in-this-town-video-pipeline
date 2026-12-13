"""Physical contact repairs for the rejected elevator pair; no publishing/approval."""
import copy,json,math,shutil
from pathlib import Path
from datetime import datetime
from storyboard_objects import *

ROOT=Path(__file__).resolve().parents[1]

def hand(a,side,target):
    a.setdefault('hand_targets',{})[side]=target;return a
def path(a,b,start=.15,end=.8):return dict(**{'from':list(a),'to':list(b)},start=start,end=end)
def paper(text,pos,i='receipt'):return obj('paper',i,pos,text=text)
def n(kind,pos=(0,0,0),i=None,**kw):return obj(kind,i or kind,pos,**kw)
def window():
    return [box('window-left',(-2.6,2,-1),(2.2,4,.35),'#719cac'),box('window-right',(2.6,2,-1),(2.2,4,.35),'#719cac'),
            box('window-header',(0,4.3,-1),(3.2,.4,.35),'#719cac'),box('window-sill',(0,2.05,-.5),(3.2,.25,1.5),'#a5794f'),
            box('window-bottom',(0,1,-1),(3.2,2,.35),'#719cac')]
def clerk(template):
    a=copy.deepcopy(template);a.update(id='Clerk',position=[0,0,-1.1],scale=.8,animation='idle',color='#14b8a6',role='citizen')
    a.pop('motion',None);a.pop('hand_targets',None);return a
def button(text):
    b=box('button-face',(1.2,3.1,1.85),(.5,.4,.15),'#f8cc55');move(b,[1.2,3.1,1.73],.4,.55)
    return [box('button-post',(1.2,1.7,1.6),(.25,3.4,.3),'#617b90'),box('control-panel',(1.2,3.2,1.6),(.9,1.4,.25),'#243e55'),
            sign('control-label',text,(1.2,5.8,1.6),(2.1,.7,.1)),b]
def office(pos=(0,0,0),i='clerk-office'):
    return group(i,[box(i+'-floor',(0,.1,0),(5,.2,4),'#d2ad7c'),box(i+'-rear',(0,2,-1.8),(5,4,.2),'#86c8cc'),
                    obj('desk',i+'-desk',(0,0,0)),obj('chair',i+'-chair',(0,0,-1)),
                    box(i+'-sign-post-left',(-1.4,4.3,-1.6),(.1,1.5,.15),'#648d98'),box(i+'-sign-post-right',(1.4,4.3,-1.6),(.1,1.5,.15),'#648d98'),
                    sign(i+'-label','COLLECTION OFFICE',(0,4.9,-1.5),(3,.8,.1))],pos)
def floor_cutaway():
    return [n('room',(0,0,-2),i='bedroom',scale=.75),n('garage',(0,3.3,-2),i='garage',scale=.75),n('council',(0,6.6,-2),i='council',scale=.75),
            box('lobby-floor',(0,9.9,-2),(8,.35,5),'#cfc7b5'),n('elevator',(0,10.1,-2),scale=.55),
            box('earth-left',(-4,5,-3),(1,10,3),'#9b7452'),box('earth-right',(4,5,-3),(1,10,3),'#9b7452'),
            sign('street-level','STREET / LOBBY',(0,14,-3),(6,1,.1)),sign('underground','COLLECTED FLOORS BELOW',(0,1,1),(5,.8,.1))]

def load(slug):
    p=ROOT/'queue/_done'/slug
    if not p.exists():p=ROOT/'queue'/slug
    plan=json.loads((p/'scene_plan.json').read_text())
    backup=ROOT/'output/repair_backups'/datetime.now().strftime('%Y%m%d-%H%M%S')/slug
    backup.mkdir(parents=True);shutil.copy2(p/'scene_plan.json',backup/'scene_plan.json')
    return p,plan
def stage(sc,nodes,actors=None):
    sc['props']=[dict(type='story_stage',nodes=scene_ground('elevator')+nodes)]
    if actors is not None:sc['actors']=actors
    sc['story_evidence']=dict(status='repaired_pending_render_review',objects=[v['id'] for v in nodes],expected=sc['shot_intent'])
def save(p,plan):
    (p/'scene_plan.json').write_text(json.dumps(plan,indent=2)+'\n')

def part_one():
    p,plan=load('003-elevator-debt-p1');sc=plan['scenes']
    for index,text in ((1,'2'),(10,'DOWN')):
        a=sc[index]['actors'][0];a['position']=[0,0,.1];a['animation']='idle';a.pop('motion',None)
        hand(a,'right',{'keys':[[0,[1,2.3,.7]],[.4,[1.2,3.1,1.95]],[.55,[1.2,3.1,1.83]],[1,[1.2,3.1,1.83]]]})
        stage(sc[index],button(text)+[slide_elevator(n('elevator',(0,0,-3)),True)],[a])
    hand(sc[5]['actors'][0],'right',path([-.9,3,1],[-.9,4,1]))
    hand(sc[6]['actors'][0],'right',[-.9,3,1])
    sc[6]['props'][0]['nodes'].append(box('receipt-backing',(0,2,.94),(1.9,3.5,.05),'#fff1cb'))
    pillows=[n('pillow',(0,1.55,-1),i='seat'),n('pillow',(0,1.95,-2),i='back-low'),n('pillow',(0,2.4,-2),i='back-high'),
             n('pillow',(-1,1.9,-1),i='left-arm',rotation=[0,0,1.57]),n('pillow',(1,1.9,-1),i='right-arm',rotation=[0,0,1.57])]
    stage(sc[12],[n('bed',(0,0,-1))]+pillows)
    stage(sc[14],floor_cutaway(),[]);sc[14].update(cameraPosition=[0,12,42],cameraTarget=[0,7,-1])
    for index in (15,16,17):
        ram=copy.deepcopy(sc[index]['actors'][0]);ram.update(position=[-2,0,0],animation='idle');ram.pop('motion',None)
        c=clerk(sc[index]['actors'][-1]);nodes=window()
        if index==15:
            nodes += [move(box('collection-shutter',(0,3.15,-.75),(3.1,2.1,.15),'#9cb0bc'),[0,5.4,-.75]),paper('ROOMS OWED',(-.3,2.8,.6))]
            hand(ram,'right',[-1.2,2.8,.6]);hand(c,'left',[.45,2.8,.25])
        elif index==16:
            coin=move(n('coin',(-.9,2.6,.25)),[-.35,2.6,.25],.15,.75);nodes += [coin]
            hand(ram,'right',path([-.9,2.6,.25],[-.35,2.6,.25],.15,.75));hand(c,'left',[-.35,2.6,.25])
        else:
            nodes += [move(n('coin',(-.35,2.6,.25)),[-.9,2.6,.25],.1,.45),
                      paper('OVERDUE',(-.2,2.23,.1),'bill'),move(box('stamp',(.35,3.1,.15),(.65,.3,.55),'#d94b48'),[.35,2.4,.15],.45,.75)]
            # Bill rests on the counter; the clerk's right hand follows the stamp.
            nodes[-2]['rotation']=[-math.pi/2,0,0]
            hand(ram,'right',path([-.35,2.6,.25],[-.9,2.6,.25],.1,.45))
            hand(c,'left',path([-.35,2.6,.25],[-.9,2.6,.25],.1,.45))
            hand(c,'right',path([.35,3.1,.15],[.35,2.4,.15],.45,.75))
        stage(sc[index],nodes,[ram,c])
    c=clerk(sc[18]['actors'][0]);c['position']=[.8,0,-1.1]
    lever=group('mounted-lever',[box('lever-rod',(0,.55,0),(.14,1.1,.14),'#dc5b47'),box('lever-grip',(0,1.1,0),(.5,.18,.2),'#e75c4f')],(.6,2.5,.15))
    track(lever,'rotation',[0,0,0],[0,0,-1.4])
    hand(c,'right',dict(arc={'pivot':[.6,2.5,.15],'radius':1.1,'from':0,'to':-1.4}))
    stage(sc[18],window()+[box('lever-mount',(.6,2.5,-.1),(.7,.7,.25),'#314a61'),lever,
                          box('glass',(-1.3,3.1,.5),(.3,2,.035),'#b8e3f1',alpha=.12)],[c])
    actors=sc[19]['actors'];duration=sc[19]['duration']
    for a,x in zip(actors,(-1.8,1.8)):
        a.update(position=[x,5.15,0],animation='panic',motion={'from':[x,5.15,0],'to':[x,1.15,0],'delay':duration*.15,'seconds':duration*.65})
    hand(actors[0],'right',path([-1.1,7.95,.9],[-1.1,3.95,.9]))
    lobby=group('sinking-lobby',[box('lobby-slab',(0,0,0),(7,.3,5),'#ddd0be'),box('lobby-rear',(0,3,-3),(7,6,.25),'#a5cbd3'),
                                n('elevator',(0,.15,-2.6),scale=.75),box('left-pillar',(-3.4,3,0),(.3,6,.3),'#d9b38d'),box('right-pillar',(3.4,3,0),(.3,6,.3),'#d9b38d')],(0,5,0));move(lobby,[0,1,0])
    receipt=group('carried-receipt',[paper('OVERDUE',(0,2.9,.9),'old-bill'),track(paper('NEXT: WHOLE TOWN',(0,1.7,.9),'printed-line'),'scale',[1,.01,1],[1,1,1],.5,.9)],(0,5,0));move(receipt,[0,1,0])
    stage(sc[19],[lobby,receipt,n('town',(0,5,-7),scale=.75),box('street-left',(-5,4.8,-3),(3,.4,8),'#8096a9'),box('street-right',(5,4.8,-3),(3,.4,8),'#8096a9'),sign('street-marker','STREET LEVEL',(0,10,-5),(5,1,.1))],actors)
    sc[19].update(cameraPosition=[0,10,36],cameraTarget=[0,5,0])
    save(p,plan)

def part_two():
    p,plan=load('004-elevator-debt-p2');sc=plan['scenes']
    hand(sc[1]['actors'][0],'right',[-.9,3,1])
    hand(sc[10]['actors'][0],'right',path([-.9,3,1],[-.9,4,1]))
    hand(sc[21]['actors'][-1],'left',[.95,3.3,1])
    a=sc[3]['actors'][0];a.update(position=[0,0,.1],animation='idle');a.pop('motion',None)
    hand(a,'right',{'keys':[[0,[1,2.3,.7]],[.4,[1.2,3.1,1.95]],[.55,[1.2,3.1,1.83]],[1,[1.2,3.1,1.83]]]})
    stage(sc[3],button('REFUND'),[a])
    duration=sc[5]['duration'];a=sc[5]['actors'][0]
    a.update(position=[0,-.55,-6],motion={'from':[0,-.55,-6],'to':[0,-.55,-1],'delay':duration*.4,'seconds':duration*.55})
    stage(sc[5],[slide_elevator(n('elevator',(0,0,-4.5))),move(n('desk',(0,0,-5)),[0,0,0],.4,.95),move(n('chair',(0,0,-6)),[0,0,-1],.4,.95)],[a])
    a=sc[7]['actors'][0];a.update(position=[-3.5,0,0],animation='idle')
    hand(a,'right',path([-2,2.4,.8],[1.4,2.4,.8]))
    # Kurt walks with the desk instead of stretching across the whole room.
    d=sc[7]['duration'];a['motion']={'from':[-3.5,0,0],'to':[-.1,0,0],'delay':d*.15,'seconds':d*.65}
    stage(sc[7],window()+[move(n('desk',(0,0,.8)),[3.4,0,.8]),paper('RETURN TO SENDER',(0,2.8,-.4),'hidden-button')],[a])
    a=clerk(sc[9]['actors'][0]);a['animation']='refuse'
    hand(a,'left',[-.4,2.7,.45]);hand(a,'right',[.4,2.7,.45])
    stage(sc[9],window()+[paper('RETURN TO SENDER',(0,2.7,.4),'protected-control')],[a]);sc[9].update(cameraPosition=[0,5,18],cameraTarget=[0,2.8,-.2])
    for index in (12,13,19):
        a=clerk(sc[9]['actors'][0]);a['animation']='idle';a.pop('hand_targets',None)
        if index==12:
            o=move(office((0,4,-2)),[0,1,-2]);d=sc[index]['duration']
            a.update(position=[0,4.2,-3.4],motion={'from':[0,4.2,-3.4],'to':[0,1.2,-3.4],'delay':d*.15,'seconds':d*.65})
            nodes=[vanish(box('foundation',(0,.3,-2),(6,.6,5),'#7f93a2')),o,move(box('stolen-floor',(-6,.3,-2),(5,.5,4),'#dab37f'),[0,.3,-2],.45,.9)]
        elif index==13:
            a['position']=[0,1.2,-3.4]
            nodes=[office((0,1,-2)),move(box('patch',(-6,.7,-2),(5,.4,4),'#e0ba79'),[0,.7,-2]),slide_elevator(n('elevator',(5,0,-3)),True)]
        else:
            o=move(office((0,3,-2)),[0,.2,-2]);d=sc[index]['duration']
            a.update(position=[0,3.2,-3.4],motion={'from':[0,3.2,-3.4],'to':[0,.4,-3.4],'delay':d*.15,'seconds':d*.65})
            nodes=[o,box('foundation',(0,0,-2),(6,.4,5),'#8198a9')]
        stage(sc[index],nodes,[a]);sc[index].update(cameraPosition=[0,7,29],cameraTarget=[0,3,-1])
    kurt,ram=sc[14]['actors'];kurt.update(position=[-2.3,0,0],animation='idle');ram.update(position=[2.3,0,0],animation='idle')
    for a in (kurt,ram):a.pop('motion',None)
    hand(kurt,'right',[-.8,3.4,1]);hand(ram,'left',path([.43,3,1],[.43,2.6,1.4]))
    receipt=paper('CLERK: FOUNDATION',(1,3,1));receipt['scale']=.6;move(receipt,[1,2.6,1.4])
    stage(sc[14],window()+[box('lever-mount',(-.8,2.5,.8),(.6,.6,.3),'#3b586c'),box('lever',(-.8,3,1),(.15,.9,.15),'#e3644b'),
                          box('receipt-slot',(1,2.5,1.4),(1.2,.2,.4),'#263f55'),box('slot-post',(1,1.2,1.3),(.3,2.4,.3),'#637e90'),receipt],[kurt,ram])
    kurt,ram=sc[15]['actors'];kurt.update(position=[-1.5,0,.5],animation='idle');ram.update(position=[1.5,0,.5],animation='idle')
    for a in (kurt,ram):a.pop('motion',None)
    hand(kurt,'right',path([-.25,2.7,1.9],[-.25,2.7,1.75],.4,.6));hand(ram,'left',path([.25,2.7,1.9],[.25,2.7,1.75],.4,.6))
    stage(sc[15],[box('return-post',(0,1.3,1.5),(.4,2.6,.4),'#6e8b9c'),box('return-panel',(0,2.7,1.5),(1.6,1,.3),'#29495f'),
                  move(box('return-button',(0,2.7,1.85),(1.2,.5,.15),'#f5cd59'),[0,2.7,1.7],.4,.6),sign('return-label','RETURN TO SENDER',(0,5.9,1),(4,.8,.1))],[kurt,ram])
    a=clerk(sc[20]['actors'][0]);a.update(position=[-1.7,0,0])
    hand(a,'right',path([-.8,4,-.3],[-.8,2,.9]))
    stage(sc[20],[slide_elevator(n('elevator',(1.5,0,-3))),move(paper('PAY WITH FLOORS',(-.3,4,-.3),'removed-sign'),[-.3,2,.9]),
                  sign('free-rides','FREE RIDES',(1.5,6.7,-3),(4,1,.1))],[a])
    save(p,plan)

if __name__=='__main__':
    import sys
    if len(sys.argv)>1 and sys.argv[1]=='part2':part_two()
    else:part_one()
