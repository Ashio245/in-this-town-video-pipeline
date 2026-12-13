"""Author the audited batch as explicit physical shots. Never publishes or clears holds.

Every add() consumes the next source sentence exactly; script and episode metadata
are immutable. Shot records identify the objects whose changing state tells the story.
"""
import copy
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from storyboard_objects import *

ROOT=Path(__file__).resolve().parents[1]


class Board:
    def __init__(self,slug,theme):
        self.path=ROOT/'queue'/slug
        self.slug,self.theme=slug,theme
        self.old=json.loads((self.path/'scene_plan.json').read_text())
        self.script=(self.path/'script.txt').read_text()
        self.sentences=re.split(r'(?<=[.!?])\s+',self.script.strip())
        self.cast={}
        for sc in self.old['scenes']:
            for a in sc.get('actors',[]):
                # Preserve the owner's cast designs. Supporting characters use
                # canonical defaults so an interior perspective scale cannot
                # leak into later shots if this authoring script is rerun.
                if a['id'] in {'Ram','Rhyu','Mjay','Kurt','Emer','RK'}:
                    self.cast.setdefault(a['id'],a)
        self.scenes=[]

    def a(self,name,x=-2.6,anim='idle',face='neutral',pos=None,**kw):
        a=copy.deepcopy(self.cast.get(name,dict(id=name,role='citizen',color='#fff1df',pants='#334155',skin='#f3bd83',hair='#5b4639',hairStyle='short')))
        for key in ('motion','speed','model','lookAtX'):a.pop(key,None)
        if name=='Mayor':a.update(role='mayor',color='#8b5cf6')
        if name in ('Baker','OldBaker'):a.update(role='chef',color='#fff1df',hair='#d7d3ce' if name=='OldBaker' else '#5b4639')
        if name=='Clerk':
            a.update(color='#14b8a6',role='citizen',scale=.65)
            if pos and pos[1]<0:pos=[pos[0],0,pos[2]]
        if name.startswith('Robot'):
            a.update(color='#94a3b8',pants='#64748b',skin='#cbd5e1',hair='#64748b',robloxHead=True)
        anim={'offer':'story_reach','inspect':'story_inspect','point':'story_point','fall':'story_stumble' if self.theme=='truth' else 'story_trip',
              'bench_sleep':'story_sit_sleep' if name.startswith('Robot') else 'story_sit'}.get(anim,anim)
        if anim in ('story_sit','story_sit_sleep') and pos and pos[1]>0:
            pos=list(pos);pos[1]=0
            if kw.get('motion'):
                kw=copy.deepcopy(kw)
                for endpoint in ('from','to'):kw['motion'][endpoint][1]=-.55
        a.update(position=pos or [x,0,.8],animation=anim,rotation=0,face=face)
        a.update(kw)
        return a

    def add(self,intent,nodes,actors=None,focus=(0,3,0),wide=24):
        i=len(self.scenes)
        assert i<len(self.sentences),(self.slug,i)
        if actors is None:actors=[]
        self.scenes.append(dict(narration=self.sentences[i],shot_intent=intent,actors=actors,
            camera='wide_town',environment='story',cameraPosition=[focus[0]+.5,6,wide],cameraTarget=list(focus),fov=43,
            sunEnergy=2.7,fillEnergy=.9,sfx='none',
            props=[dict(type='story_stage',nodes=scene_ground(self.theme)+nodes)],
            story_evidence=dict(status='authored_not_visually_approved',objects=[n['id'] for n in nodes],expected=intent)))

    def save(self):
        assert len(self.scenes)==len(self.sentences),(self.slug,len(self.scenes),len(self.sentences))
        total_words=len(self.script.split());t=0;w=0
        # Provisional timings only. fit_plan replaces these with caption word starts.
        duration=min(118,max(65,total_words/2.9))
        for sc in self.scenes:
            count=len(sc['narration'].split())
            sc['narration_words']=[w,w+count];w+=count
            sc['start']=round(t,3);t+=duration*count/total_words
            sc['duration']=round(t,3)-sc['start']
        assert w==total_words
        plan=dict(title=self.old['title'],duration=round(t,3),background='#83d9f3',
                  storyboard_version=2,requires_story_review=True,
                  script_sha256=hashlib.sha256(self.script.encode()).hexdigest(),scenes=self.scenes)
        (self.path/'scene_plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        return dict(episode=self.slug,shots=len(self.scenes),script_sha256=plan['script_sha256'],
                    plan_sha256=hashlib.sha256((self.path/'scene_plan.json').read_bytes()).hexdigest(),
                    status='rewritten; rendering and visual approval required')


def paper(text,pos=(0,3,1),i='receipt'):return obj('paper',i,pos,text=text)
def n(kind,pos=(0,0,0),i=None,**kw):return obj(kind,i or kind,pos,**kw)
def label(text,pos=(0,6.7,-3),i='notice'):return sign(i,text,pos)
def drop(node,y=0):
    a=node.get('position',[0,0,0]);return move(node,[a[0],y,a[2]],.05,.65)
def stack(kind,count,pos=(0,0,-1),spacing=.7):
    return [n(kind,(pos[0]+(j%3-1)*1.5,pos[1]+(j//3)*spacing,pos[2]),i=kind+str(j)) for j in range(count)]
def press_button(text='2'):
    return [n('box',(1.2,2.8,0),i='control'),paper(text,(1.2,3.2,.86),'button'),
            move(box('button-face',(1.2,3.2,1),(.5,.4,.15),'#ffd761'),[1.2,3.2,.9],.15,.4)]


def elevator():
    b=Board('003-elevator-debt-p1','elevator');A=b.a;S=b.add
    S('House room shrinks out as elevator doors close; payment sign states the rule.',[slide_elevator(n('elevator',(0,0,-3)),True),vanish(n('room',(3,0,-2),i='paid-room')),label('1 RIDE = 1 FLOOR')],[A('Ram')],wide=30)
    S('Ram reaches toward lit button 2; doors close behind him.',press_button()+[slide_elevator(n('elevator',(0,0,-3)),True)],[A('Ram',0,'offer')])
    S('Bedroom vanishes behind opening door, leaving a bright sky panel beyond the threshold.',[opened(n('door',(0,0,-2))),vanish(n('room',(0,0,-5),i='bedroom')),box('sky',(0,3,-7),(4,6,.1),'#77d8fa')],[A('Ram',-2.5,'inspect','shocked')])
    S('Kurt presents garage deed while garage structure shrinks away from car.',[vanish(n('garage',(1,0,-2))),n('car',(1,0,-2)),paper('GARAGE: PAID')],[A('Kurt',-2.5,'offer')],wide=28)
    S('Elevator doors slide aside to expose Kurt car; empty garage outline remains beside it.',[slide_elevator(n('elevator',(0,0,-2))),n('car',(0,0,-4)),n('frame',(4,0,-3),i='empty-garage')],[A('Kurt',-2.7,'panic','shocked')],wide=29)
    S('Ram lifts the room receipt into view.',[move(paper('BEDROOM: 1'),[0,4,1])],[A('Ram',-2,'inspect')],focus=(0,3.3,1),wide=19)
    S('Receipt extends downward revealing more room charges instead of currency.',[paper('ROOMS OWED'),move(paper('BEDROOM / GARAGE',(0,3,1),'new-line'),[0,1.7,1]),appear(paper('BALANCE +2',(0,1,1),'balance'))],[A('Ram',-2.5,'inspect','shocked')])
    S('Council room shrinks around mayor desk as elevator closes.',[vanish(n('council',(0,0,-2))),n('desk',(0,0,-1)),slide_elevator(n('elevator',(4,0,-3)),True)],[A('Mayor',0,'panic',pos=[0,1.2,-2])],wide=30)
    S('Mayor remains behind his isolated desk on a small slab; no chamber walls.',[n('desk'),box('bare-platform',(0,-.1,0),(5,.2,3),'#9faab9')],[A('Mayor',0,'speak',pos=[0,0,-1])])
    S('Mayor points toward staircase which retracts into elevator, leaving a gap.',[move(n('stairs',(1,0,-1)),[1,-4,-3]),slide_elevator(n('elevator',(1,0,-4)))],[A('Mayor',-2.5,'point','angry')])
    S('Ram presses DOWN; cabin doors close to begin the descent.',press_button('DOWN')+[slide_elevator(n('elevator',(0,0,-3)),True)],[A('Ram',0,'offer')])
    S('Elevator opens onto visibly piled beds, chairs and desk.',[slide_elevator(n('elevator',(0,0,-2))),n('bed',(-1,0,-4)),n('chair',(1,0,-3)),n('desk',(0,0,-6))],[A('Ram',-2.6,'inspect','shocked')],wide=28)
    S('Pillows stack into a throne on Ram bed, visibly taller than the mattress.',[n('bed',(0,0,-1))]+[n('pillow',(0,1.5+j*.5,-1.9),i='pillow'+str(j)) for j in range(5)],[A('Ram',-2.7,'point')])
    S('Kurt follows physical numbered room plates leading to the collection hatch.',[paper(str(j),(j-2,.25,1-j*.6),'room-number'+str(j)) for j in range(5)]+[n('frame',(0,0,-4),i='hatch')],[A('Kurt',-2,'walk',motion={'from':[-2,0,2],'to':[0,0,-1],'seconds':3})],focus=(0,2,0),wide=26)
    S('Cutaway shows three complete missing floors stacked under the lobby slab.',[n('room',(0,0,-2),i='bedroom',scale=.75),n('garage',(0,3.5,-2),i='garage',scale=.75),n('council',(0,7,-2),i='council',scale=.75),label('COLLECTED FLOORS',(0,11,-3))],focus=(0,5,-2),wide=37)
    S('Collection shutter slides up; tiny clerk points at Ram receipt.',[move(box('shutter',(1,3,-1),(3,2,.15),'#7e9cae'),[1,5,-1]),paper('ROOMS OWED',(0,2.7,1))],[A('Ram',-2.6,'offer'),A('Clerk',1,'point',pos=[1,-1,-2])])
    S('Coin travels from Ram toward clerk collection window.',[move(n('coin',(-1,2.8,1)),[1,2.8,-.5])],[A('Ram',-2.5,'offer'),A('Clerk',1,'inspect',pos=[1,-1,-2])])
    S('Coin is pushed back toward Ram and a red overdue stamp strikes the bill.',[move(n('coin',(1,2.8,-.5)),[-1,2.8,1]),paper('OVERDUE'),drop(box('stamp',(0,4,1),(.8,.3,.5),'#ef4444'),3.2)],[A('Ram',-2.5,'panic'),A('Clerk',1,'offer',pos=[1,-1,-2])])
    lever=box('lever',(0,3,0),(.18,1.8,.18),'#ef6355');track(lever,'rotation',[0,0,-.8],[0,0,.8])
    S('Clerk visibly pulls the red lever down behind window.',[lever,n('frame',(0,0,-1),i='window')],[A('Clerk',-1.7,'offer')],wide=19)
    S('Lobby slab and both occupants visibly descend two levels relative to fixed street buildings; final charge prints.',[move(box('lobby',(0,2.4,0),(7,.3,5),'#ddd0be'),[0,.35,0]),n('town',(0,0,-5),scale=.8),appear(paper('NEXT: WHOLE TOWN',(0,3.3,2)))],[A('Ram',-2.5,'panic','panicked',motion={'from':[-2.5,2.55,0],'to':[-2.5,.5,0],'seconds':4}),A('Kurt',2.5,'panic','panicked',motion={'from':[2.5,2.55,0],'to':[2.5,.5,0],'seconds':4})],focus=(0,4,0),wide=31)
    results=[b.save()]
    b=Board('004-elevator-debt-p2','elevator');A=b.a;S=b.add
    S('Continue same sinking lobby under the town; unpaid charge still visible.',[move(box('lobby',(0,1.6,0),(7,.3,5),'#ddd0be'),[0,.35,0]),n('town',(0,0,-5),scale=.8),paper('NEXT: WHOLE TOWN')],[A('Ram',motion={'from':[-2.6,1.75,0],'to':[-2.6,.5,0],'seconds':3}),A('Kurt',2.5,'panic',motion={'from':[2.5,1.75,0],'to':[2.5,.5,0],'seconds':3})],wide=29)
    S('Ram holds the exact bedroom overdue receipt carried from Part 1.',[paper('BEDROOM: OVERDUE')],[A('Ram',-2,'inspect')],wide=19)
    S('Kurt inserts a wedge beneath open doors as raised outside street slab visibly drops to lobby level.',[slide_elevator(n('elevator',(0,0,-2))),move(box('wedge',(-2,.2,1),(1,.35,.8),'#edb24c'),[0,.2,-1.5]),move(box('street',(0,2,-5),(8,.3,4),'#8d9fae'),[0,.2,-5])],[A('Kurt',-2.4,'offer')],wide=28)
    S('Ram physically reaches the REFUND control.',press_button('REFUND'),[A('Ram',0,'offer')])
    S('Bed slides out of elevator and stops across the doorway.',[slide_elevator(n('elevator',(0,0,-3))),move(n('bed',(0,0,-5)),[0,0,0])],[A('Ram',-2.6,'shiver','shocked')])
    S('Mayor desk and chair roll out after the bed; mayor stays seated behind the desk.',[move(n('desk',(0,0,-4)),[0,0,0]),move(n('chair',(0,0,-5)),[0,0,-1])],[A('Mayor',0,'bench_sleep',pos=[0,1,-1],motion={'from':[0,1,-5],'to':[0,1,-1],'seconds':2})])
    S('Bed and desk pile visibly obstruct the small control panel.',[n('bed',(-.7,0,0)),n('desk',(1,0,-1)),paper('REFUND',(1.5,3,-3),'blocked-control')],[A('Ram',-2.7,'refuse'),A('Kurt',2.7,'inspect')],wide=29)
    S('Kurt slides desk aside, uncovering second control behind clerk window.',[move(n('desk',(0,0,0)),[3.5,0,-1]),appear(paper('RETURN',(0,3,-1),'hidden-button'))],[A('Kurt',-2.5,'offer')],wide=28)
    S('Insert of newly exposed RETURN TO SENDER control.',[paper('RETURN TO SENDER')],focus=(0,3,1),wide=12)
    S('Clerk places both hands in front of the return control and shakes head.',[paper('RETURN TO SENDER',(0,3,-.5))],[A('Clerk',0,'refuse','panicked')])
    S('Ram lifts oldest dated receipt out of the stack.',[stack('paper',4)[0],move(paper('FIRST RIDE: CLERK'),[0,4,1])],[A('Ram',-2.2,'inspect')])
    S('Flashback clerk presents foundation receipt at elevator.',[paper('PASSENGER 001: CLERK'),slide_elevator(n('elevator',(0,0,-3)),True)],[A('Clerk',-2.4,'offer')])
    S('Foundation slab disappears; successive room slabs slide under falling clerk office.',[vanish(box('foundation',(0,.3,0),(6,.6,4),'#77899b')),move(n('room',(0,4,-2),i='clerk-office'),[0,1,-2]),move(box('stolen-floor',(-6,.3,0),(5,.5,4),'#d3ac7a'),[0,.3,0],.45,.9)],wide=30)
    S('Another elevator trip feeds another slab beneath unstable office.',[move(box('patch',(-6,.7,0),(5,.4,4),'#e3bd7c'),[0,.7,0]),n('room',(0,1,-2),i='clerk-office'),slide_elevator(n('elevator',(5,0,-3)),True)],wide=30)
    S('Kurt holds red lever steady while Ram inserts original clerk receipt into return slot.',[box('lever',(-1.2,3,0),(.2,1.6,.2),'#e45e4e'),move(paper('CLERK: FOUNDATION',(0,3,1)),[1,3,-1]),paper('RETURN',(1,3,-1),'control')],[A('Kurt',-2.5,'offer'),A('Ram',2.5,'offer')])
    S('Both men reach the return control together; control descends under their hands.',[move(paper('RETURN',(0,3,1)),[0,2.7,1])],[A('Kurt',-1,'offer'),A('Ram',1,'offer')])
    S('Bedroom physically slides into empty frame, bringing bed home.',[n('frame',(0,0,-3)),move(n('room',(-6,0,-3)),[0,0,-3])],wide=29)
    S('Garage shell grows back around stationary car.',[appear(n('garage',(0,0,-2))),n('car',(0,0,-2))],wide=28)
    S('Council room rises from below the fixed mayor desk.',[move(n('council',(0,-5,-2)),[0,0,-2]),n('desk',(0,0,0))],[A('Mayor',0,'cheer',pos=[0,0,-1])],wide=29)
    S('Clerk office descends gently onto complete foundation slab.',[move(n('room',(0,3,-2)),[0,0,-2]),box('foundation',(0,-.3,-2),(6,.4,5),'#8d9daa')],[A('Clerk',-2.7,'cheer','happy')],wide=28)
    S('Clerk removes payment board and opens elevator for free passage.',[move(label('PAY WITH FLOORS'),[0,10,-3]),slide_elevator(n('elevator',(0,0,-3))),appear(paper('FREE RIDES',(0,5.5,-2),'new-sign'))],[A('Clerk',-2.7,'offer','happy')])
    S('Kurt points at new basement exclusion notice while Ram smile turns worried.',[label('FREE RIDES'),paper('BASEMENT NOT INCLUDED',(0,3.3,1),'fine-print')],[A('Ram',-2.5,'inspect','shocked'),A('Kurt',2.5,'point')])
    results.append(b.save());return results


def bread():
    b=Board('005-bread-tomorrow-p1','bread');A=b.a;S=b.add
    def shelf():return [n('shelf',(1,0,-2)),label('TOMORROW',(1,5,-3))]
    S('Loaf travels from tomorrow shelf to today counter.',shelf()+[move(n('loaf',(1,3.4,-2)),[-.8,2.4,1]),label('TODAY',(0,6.7,-3),'today')],[A('Emer',-2.7,'offer'),A('Mjay',2.7,'inspect')])
    S('Emer receives loaf while matching tomorrow loaf visibly disappears.',shelf()+[move(n('loaf',(.5,2.6,1),i='bought'),[-1.7,2.6,1]),vanish(n('loaf',(1,3.4,-2),i='future'))],[A('Emer',-2.7,'offer'),A('Mjay',2.7,'point')])
    S('Baker balances two plates with one loaf on each side of ledger.',[n('desk'),n('loaf',(-1,2.4,0),i='today-loaf'),n('loaf',(1,2.4,0),i='future-loaf'),paper('TODAY +1 / FUTURE -1',(0,4.8,-1))],[A('Baker',0,'speak',pos=[0,0,-1])])
    S('Emer offers coin for second loaf at lunch counter.',[n('desk'),move(n('coin',(-1,3,1)),[0,2.5,0]),n('loaf',(1,2.4,0))],[A('Emer',-2.7,'offer')])
    S('Last two future loaves shrink out, leaving empty shelf.',shelf()+[vanish(n('loaf',(x,3.4,-2),i='future'+str(x))) for x in (0,2)],[A('Mjay',-2.7,'inspect','shocked')])
    S('Fresh rolls drop directly into Emer basket, filling it.',[n('basket',(0,2.1,1))]+[drop(n('loaf',(x,5+j*.3,1),i='roll'+str(j),scale=.5),2.4+j*.2) for j,x in enumerate((-.5,0,.5))],[A('Emer',-2.7,'carry','happy')])
    S('Tomorrow delivery cartons collapse one after another.',[vanish(n('box',(x,0,-1),i='carton'+str(j)),.1+j*.2,.35+j*.2) for j,x in enumerate((-2,0,2))]+[label('TOMORROW DELIVERY')])
    S('Mjay requests cake; cake emerges above calendar marked next year.',[appear(n('cake',(0,2.2,0))),paper('NEXT YEAR',(0,4.5,-1),'calendar')],[A('Mjay',-2.7,'offer')])
    S('Full flour stack shrinks away, leaving clean floor.',[vanish(q) for q in stack('sack',6)],[A('Baker',-2.7,'panic','panicked')])
    oven=n('oven',(1,0,-2));oven['rattle']=True
    S('Oven rattles while baker spoon turns calendar leaf backward.',[oven,paper('YEAR 2',(0,4,-1),'calendar'),move(paper('YEAR 1',(0,6,-1),'turned-page'),[0,4,-1]),track(box('wooden-spoon',(-.5,3,0),(.15,2,.2),'#9b6b38'),'rotation',[0,0,-.8],[0,0,.8])],[A('Baker',-2.6,'offer')])
    S('Emer brings untouched loaf to return counter.',[n('desk'),move(n('loaf',(-2,2.5,1)),[0,2.5,0])],[A('Emer',-2.7,'offer')])
    S('Loaf slides across counter toward baker receiving hands.',[n('desk'),move(n('loaf',(-1,2.5,0)),[1,2.5,-.3])],[A('Emer',-2.7,'offer'),A('Baker',2.7,'offer')])
    S('Future shelf refills, but returned loaf is replaced by gray brick-shaped stale bread.',shelf()+[appear(n('loaf',(1,3.4,-2),i='restored')),vanish(n('loaf',(0,2.5,1),i='fresh')),appear(box('stale-brick',(0,2.7,1),(1.7,.7,.85),'#7e6e59'))],[A('Emer',-2.7,'inspect','shocked')])
    S('Baker rejects stale loaf beside clearly dated return terms.',[n('loaf',(0,2.4,1)),paper('UNUSED TOMORROWS ONLY',(0,4.5,-1))],[A('Baker',-2.5,'refuse')])
    S('Mjay lifts cake stand to uncover hidden reservation paper.',[move(n('cake',(0,2.4,0)),[0,4.2,0]),paper('RESERVATION',(0,2.4,.6))],[A('Mjay',-2.7,'inspect')])
    S('Long reservation expands into rows of future breakfast orders.',[track(paper('100 YEARS OF BREAKFAST'),'scale',[1,1,1],[1,2,1]),label('RESERVED: EVERY MORNING')],[A('Emer',-2.7,'inspect','shocked')])
    S('Two matching BAKER signatures sit side by side; old one visibly faded.',[paper('BAKER',(-1.3,3,1),'current-signature'),paper('BAKER - 100 YEARS',(1.3,3,1),'old-signature')],[A('Mjay',-2.7,'point')],wide=22)
    S('Emer reaches oven handle as oven door swings outward.',[opened(n('oven',(0,0,-2)))],[A('Emer',-2,'offer')])
    S('Open oven reveals miniature second bakery and old baker counting empty plates.',[opened(n('oven',(0,0,-2))),n('desk',(0,0,-4),scale=.7)]+[n('plate',(x,1.7,-3),i='empty'+str(x),scale=.5) for x in (-1,0,1)],[A('OldBaker',0,'inspect',pos=[0,0,-5],scale=.62)],wide=24)
    S('Old baker drops spoon and reaches urgently toward visible birthday cake.',[drop(box('spoon',(0,3,-1),(.13,2,.2),'#9c6e3b'),.2),n('cake',(1,2,1))],[A('OldBaker',-1,'offer','panicked'),A('Emer',2.7,'inspect','shocked')])
    results=[b.save()]
    b=Board('006-bread-tomorrow-p2','bread');A=b.a;S=b.add
    S('Return to open oven bakery with entirely empty shelves and plates.',[opened(n('oven',(0,0,-2))),n('shelf',(0,0,-5))]+stack('plate',5,(0,1,-2)),[A('OldBaker',-2.7,'panic')])
    S('Emer stands beside open oven; Mjay holds the same pink borrowed cake.',[opened(n('oven',(0,0,-3))),n('cake',(1.8,2.4,1))],[A('Emer',-2.7,'inspect'),A('Mjay',2.7,'carry')])
    S('Old baker extends arms through oven opening toward cake.',[opened(n('oven',(0,0,-2))),n('cake',(0,2.2,1))],[A('OldBaker',0,'offer','panicked',pos=[0,0,-3],scale=.7)])
    S('Mjay places cake back on its physical stand.',[n('desk'),move(n('cake',(1.8,3,1)),[0,2.4,0])],[A('Mjay',2.7,'offer')])
    S('Two flour sacks regrow sequentially in returned stock.',[appear(n('sack',(-1,0,-1),i='sack1'),.1,.4),appear(n('sack',(1,0,-1),i='sack2'),.5,.8)])
    S('New empty plates appear above existing stacks.',stack('plate',3,(0,1,-1))+[appear(n('plate',(0,1.7+j*.25,-1),i='extra'+str(j)),j*.1,.5+j*.1) for j in range(4)])
    S('Single returned cake sits dwarfed by century-long order ledger.',[n('cake',(-1,1,0)),paper('100 YEARS STILL OWED',(1,4,-1))],[A('Mjay',-2.7,'refuse')])
    S('Emer faces old baker with empty breakfast plates between them.',[n('desk'),n('plate',(0,2.4,0))],[A('Emer',-2.7,'speak'),A('OldBaker',2.7,'apologize')])
    S('Old baker points at tiny original loaf beneath open-sided display cover.',[n('loaf',(0,2.5,0),scale=.6),box('glass-cover-top',(0,3.5,0),(2,.08,1.5),'#b9e5f0'),box('glass-side',(-1,3,0),(.07,1,1.5),'#b9e5f0'),n('desk')],[A('OldBaker',-2.7,'point')])
    S('Close detail of tiny loaf with crooked crust and original recipe card.',[n('loaf',(0,2.5,1),scale=.8),paper('FIRST PERFECT RECIPE',(0,4.2,0),'recipe')],focus=(0,3,1),wide=16)
    S('Calendar pages retreat while identical loaves pile beside original display.',[paper('100 YEARS',(0,5,-2),'calendar')]+[appear(n('loaf',(x,1+j*.7,0),i='attempt'+str(j)),.1*j,.4+.1*j) for j,x in enumerate((-1,0,1,0))],[A('OldBaker',-2.7,'inspect')])
    S('Mjay slides ordinary loaf next to original loaf.',[n('desk'),n('loaf',(-1,2.4,0),i='original'),move(n('loaf',(3,2.4,0),i='today'),[1,2.4,0])],[A('Mjay',2.7,'offer')])
    S('Matching crust cuts on both full-size loaves are framed clearly together.',[n('loaf',(-1.1,2.5,1),i='original'),n('loaf',(1.1,2.5,1),i='today')],focus=(0,2.9,1),wide=15)
    S('Old baker pulls a small piece from loaf, leaving an obvious gap.',[vanish(box('crust-piece',(0,2.9,1),(.5,.6,.8),'#d8943d')),move(n('loaf',(0,2.4,1),scale=.7),[-1,2.4,1]),move(box('torn-piece',(0,2.9,1),(.5,.6,.8),'#ffe0a1'),[1,3.4,1])],[A('OldBaker',-2.7,'offer','shocked')])
    S('Old baker looks from century calendar to the two identical loaves and relaxes.',[paper('100 YEARS',(0,5,-2)),n('loaf',(-1,2.5,0),i='first'),n('loaf',(1,2.5,0),i='today')],[A('OldBaker',-2.7,'chill_nod','happy')])
    S('Emer tears reservation into two pieces which separate in his hands.',[move(paper('100 YEARS',(-.5,3,1),'left-half'),[-2,2.7,1]),move(paper('CANCELLED',(.5,3,1),'right-half'),[2,2.7,1])],[A('Emer',-2.7,'offer')])
    S('Delivery cartons refill, flour sacks settle, and inner bakery scales into oven opening.',[appear(n('box',(-2,0,-1))),drop(n('sack',(2,2,-1))),vanish(group('future-bakery',[n('desk'),n('shelf',(0,0,-2))],(0,0,-5))),opened(n('oven',(0,0,-2)))],wide=28)
    S('Recipe card passes out through open oven, then the oven door swings shut.',[closed(n('oven',(0,0,-2))),move(paper('FIRST RECIPE',(0,2.7,-4),'recipe'),[0,2.7,1],.05,.45)],[A('Baker',-2.7,'offer')])
    S('New shop board reads FRESH BREAD TODAY above restored stock.',[label('FRESH BREAD TODAY'),n('shelf',(0,0,-2)),n('loaf',(0,3.4,-2))],[A('Baker',-2.7,'speak','happy')])
    S('Two fresh loaves slide toward Emer while coins slide to baker.',[n('desk'),move(n('loaf',(-1,2.4,0),i='one'),[-1.8,2.4,1]),move(n('loaf',(1,2.4,0),i='two'),[-.5,2.4,1]),move(n('coin',(-2,2.6,1)),[1,2.6,0])],[A('Emer',-2.7,'offer'),A('Baker',2.7,'offer')])
    S('Mjay points at the empty cake stand beside yesterday dated order.',[n('desk'),paper('CAKE ORDER: YESTERDAY',(0,4.5,-1)),n('plate',(0,2.4,0))],[A('Mjay',-2.7,'point')])
    S('Baker turns calendar to next year and grins beside cake reservation.',[paper('NEXT YEAR',(0,3.5,1),'calendar'),label('CAKE: WAIT 1 YEAR')],[A('Baker',-2.7,'chill_nod','happy')])
    results.append(b.save());return results


def sleep():
    b=Board('007-sleep-loan-p1','sleep');A=b.a;S=b.add
    def machine(**kw):return n('machine',(0,0,-2),**kw)
    S('Sleep can drops from machine slot to waiting borrower.',[machine(),drop(n('can',(0,2.1,-.8)),.6),label('BORROW SLEEP')],[A('Rhyu',-2.7,'yawn')])
    S('Rhyu lifts sleep can to mouth, then stands refreshed.',[machine(),move(n('can',(-1.7,2.5,1)),[-1.7,4,1])],[A('Rhyu',-2.7,'drink','happy')])
    S('RK points at printed receipt emerging from machine.',[machine(),move(paper('REPAY TONIGHT',(0,1.8,0)),[0,2.8,1])],[A('RK',-2.7,'point')])
    S('Interest terms are shown before receipt folds into Rhyu pocket.',[track(paper('PLUS INTEREST'),'scale',[1,1,1],[.3,.3,1]),move(paper('TONIGHT',(-1,3,1),'folded'),[-2,2,1])],[A('Rhyu',-2.7,'inspect')])
    S('Second coin enters sleep slot under WORK DAY sign.',[machine(),move(n('coin',(-1,3,1)),[.8,2.8,-1]),label('BEFORE WORK')],[A('Rhyu',-2.7,'offer')])
    S('Two cans fall sequentially from dispensing hatch.',[machine(),drop(n('can',(-.5,2,-.8),i='can1'),.5),drop(n('can',(.5,2.8,-.8),i='can2'),.5)])
    S('Delivery carton opens as fully made bed appears across street.',[appear(n('box',(2,0,-2),scale=1.6)),appear(n('bed',(2,0,0))),machine()],[A('Rhyu',-2.7,'inspect','shocked')],wide=30)
    S('RK selects full-night button and offers payment.',[machine(),paper('8 HOURS',(0,4,0),'full-night'),move(n('coin',(-1,3,1)),[.8,2.8,-1])],[A('RK',-2.7,'offer')])
    S('Eight cans tumble out; oversized pillow follows and lands beside RK.',[machine()]+[drop(n('can',((j%4-1.5)*.8,3+j*.2,0),i='can'+str(j)),.3+(j//4)*.8) for j in range(8)]+[drop(n('pillow',(2,5,1),scale=2),.8)],[A('RK',-2.7,'cheer')],wide=30)
    S('Payment schedule physically extends from slot all the way to pavement.',[machine(),track(paper('PAYMENT SCHEDULE',(0,2.2,0)),'scale',[1,.2,1],[1,3,1])],[A('RK',-2.7,'inspect','shocked')])
    S('Rhyu slides unopened can back into machine slot.',[machine(),move(n('can',(-1,2.6,1)),[0,1.6,-1])],[A('Rhyu',-2.7,'offer')])
    can=n('can',(0,1.6,-1));track(can,'scale',[1,1,1],[1.25,.6,.75]);move(can,[0,.2,2],.45,.8)
    S('Returned can visibly crushes then is ejected toward borrower.',[machine(),can],[A('Rhyu',-2.7,'panic','shocked')])
    S('No-refund terms light beside a sunset indicator and rejected can.',[machine(),paper('NO REFUNDS AFTER SUNSET'),n('can',(0,.2,1)),label('SUNSET')],[A('RK',-2.7,'inspect')])
    m=machine();appear(child(m,'-light'),.1,.3)
    S('Red collection light appears; boxed bed inches toward entrance.',[m,move(group('boxed-bed',[n('bed'),n('box',(0,0,-1))],(3,0,0)),[1.5,0,0])],[A('Rhyu',-2.7,'panic')],wide=29)
    S('RK turns receipt around to reveal its reverse side.',[track(paper('INTEREST TERMS'),'rotation',[0,-1.2,0],[0,0,0])],[A('RK',-2.7,'inspect')],wide=19)
    S('Hour quantity is crossed out on receipt.',[paper('HOURS: NOT ACCEPTED')],[A('RK',-2.7,'point')],wide=19)
    S('Receipt shows BEDS and a miniature bed appears under the charge.',[paper('INTEREST: BEDS',(0,4,0)),appear(n('bed',(0,0,1),scale=.65))],[A('RK',-2.7,'point','shocked')])
    S('Duplicate beds multiply across pavement, all bearing same borrower name.',[appear(n('bed',(x,0,-1),i='debt-bed'+str(j)),j*.2,.4+j*.2) for j,x in enumerate((-3,0,3))]+[label('ALL DUE BEFORE MORNING')],[A('Rhyu',-2.7,'panic',pos=[-3,0,3])],wide=33)
    m=machine();move(child(m,'-hatch'),[0,2.1,1])
    S('Delivery hatch slides upward to expose packed bed storage.',[m,n('bed',(0,0,-4),scale=.6)],[A('Rhyu',-2.7,'inspect')])
    S('Cutaway storage contains vertically stacked beds, not ordinary cans.',[n('bed',(x,y,-1),i='stored'+str((x,y)),scale=.65) for x in (-1.8,1.8) for y in (0,1.8,3.6)]+[label('DELIVERY STORAGE')],wide=28)
    S('Rhyu reaches exposed cable while final receipt extends from printer.',[machine(),move(paper('FINAL BORROWER',(0,1.8,0)),[0,3,1]),box('power-cable',(1.9,.2,1),(3,.15,.15),'#182c43')],[A('Rhyu',2.7,'offer')])
    S('Final receipt names WHOLE TOWN above a miniature town and bed.',[paper('BORROWER: WHOLE TOWN',(0,4,1)),n('town',(0,0,-3),scale=.6),n('bed',(0,0,1),scale=.6)],[A('RK',-2.7,'panic','panicked')])
    results=[b.save()]
    b=Board('008-sleep-loan-p2','sleep');A=b.a;S=b.add
    S('Continue red-light machine with same town debt receipt.',[machine(),paper('WHOLE TOWN: DUE'),n('bed',(2,0,0))],[A('Rhyu',-2.7,'inspect')],wide=29)
    S('Rhyu and RK each hold a purple sleep can from Part 1.',[n('can',(-1.6,2.7,1),i='rhyu-can'),n('can',(1.6,2.7,1),i='rk-can')],[A('Rhyu',-2.7,'carry'),A('RK',2.7,'carry')])
    S('Boxed beds block sidewalk in front of bright red machine.',[machine(),n('bed',(-2,0,1),i='bed-left'),n('bed',(2,0,1),i='bed-right'),n('box',(0,0,2))],wide=29)
    S('RK lifts final can to mouth.',[move(n('can',(.8,2.6,1)),[.8,4,1])],[A('RK',1.8,'drink')])
    S('Another boxed bed drops directly beside RK after the sip.',[drop(n('bed',(0,5,0))),n('box',(0,0,-1))],[A('RK',-2.7,'panic','shocked')])
    S('Rhyu intercepts RK raised wrist, lowering unopened second can.',[move(n('can',(.5,4,1)),[.5,2.7,1])],[A('Rhyu',-.8,'offer'),A('RK',1.1,'refuse')])
    S('Can-to-bed chain displayed physically: can enters hatch, extra bed grows out.',[machine(),move(n('can',(0,1.5,1)),[0,1.5,-1]),appear(n('bed',(2,0,1)))],wide=29)
    S('Pillow lifts from box revealing return-address label beneath.',[n('box'),move(n('pillow',(0,1.6,0)),[0,3.5,0]),paper('RETURN: SLEEP MACHINE',(0,1.5,1),'address')],[A('RK',-2.7,'inspect')])
    S('Matching machine identity appears on bed tag and vending body.',[machine(),n('bed',(2,0,0)),paper('OWNER: SLEEP MACHINE',(1,3.5,1),'owner')],[A('Rhyu',-2.7,'point')],wide=29)
    S('Machine empty interior contains pillow; beds and cans have all moved outside.',[machine(),n('pillow',(0,1.6,-.8)),n('bed',(3,0,1)),n('can',(-2,.2,1))],wide=29)
    S('Rhyu pushes two delivery cartons aside to clear floor space.',[move(n('box',(-1,0,0),i='left'),[-3,0,0]),move(n('box',(1,0,0),i='right'),[3,0,0])],[A('Rhyu',0,'offer')],wide=29)
    bed=n('bed');track(bed,'scale',[1,.15,1],[1,1,1])
    S('RK unfolds small bed and sets can on its pillow.',[bed,move(n('can',(1.5,3,1)),[0,1.6,-1])],[A('RK',2.7,'offer')])
    m=machine();move(child(m,'-hatch'),[0,2.3,1])
    S('Machine delivery door slides open expecting payment.',[m],[A('Rhyu',-2.7,'inspect')])
    S('Both men slide small prepared bed under open machine hatch.',[m,move(n('bed',(0,0,2),scale=.55),[0,0,-1.8])],[A('Rhyu',-2.7,'offer'),A('RK',2.7,'offer')])
    S('Machine vibration stops as sleep bed settles inside.',[machine(),n('bed',(0,0,-1.2),scale=.45),label('HUM: OFF')])
    m=machine();vanish(child(m,'-light'))
    S('Red collection lamp shrinks to dark, with all other machine parts fixed.',[m],focus=(0,4,-1),wide=18)
    beds=stack('bed',3,(0,0,1));[track(q,'scale',[1,1,1],[1,.08,1],.05,.4) for q in beds];[move(q,[0,j*.2,-2],.4,.85) for j,q in enumerate(beds)]
    S('Boxed beds fold flat then slide into machine hatch in a neat stack.',[machine()]+beds,wide=29)
    S('Printed debt text vanishes leaving blank sheets while sleeping machine remains still.',[machine(),vanish(paper('WHOLE TOWN: DUE')),box('blank-receipt',(0,3,.95),(1.9,1.4,.05),'#fff4dc')])
    S('Warm sunrise strip appears over resting machine and clear sidewalk.',[machine(),appear(box('sunrise',(0,7,-5),(15,.6,.15),'#ffdb91'))])
    S('Handwritten CLOSED FOR REST board hangs over vending slot.',[machine(),paper('CLOSED FOR REST',(0,3.8,0),'closed')])
    S('Rhyu walks past carrying plate and fresh loaf, leaving cans behind.',[machine(),move(group('breakfast',[n('plate'),n('loaf',(0,.2,0),scale=.65)],(-2,2.6,2)),[2,2.6,2])],[A('Rhyu',-2,'carry',motion={'from':[-2,0,2],'to':[2,0,2],'seconds':3})],wide=29)
    S('RK stops at a separate new machine beside sleeping one.',[machine(),n('machine',(4,0,-2),i='motivation',text='MOTIVATION')],[A('RK',1.8,'inspect')],wide=32)
    S('Insert of new machine motivation display with a tempting button.',[n('machine',(0,0,-2),i='motivation',text='BORROW MOTIVATION'),paper('PRESS FOR DRIVE',(0,3,0),'button')],wide=20)
    S('Rhyu reaches across RK sleeve; RK hand withdraws from motivation button.',[n('machine',(0,0,-3),i='motivation',text='MOTIVATION')],[A('Rhyu',-1,'offer'),A('RK',1,'refuse')])
    results.append(b.save());return results


def truth():
    b=Board('009-truth-crossing-p1','truth');A=b.a;S=b.add
    def crossing(green=False):return [n('signal',(-2,0,-2),green=green),n('gate',(0,0,-1)),n('microphone',(1,0,0))]
    def recorder(text='FIRST CONFESSION'):
        return [n('box',(0,0,0)),paper(text,(0,1.5,1),'recording'),box('cable',(0,.05,-2),(.12,.1,6),'#1f344c')]
    S('Confession microphone stands before locked gate and red signal.',crossing()+[label('TELL THE TRUTH TO CROSS')],[A('Kurt',-2.7,'speak')])
    S('Kurt speaks toward microphone with stolen lunchbox at his feet.',crossing()+[n('box',(-2,0,1),i='lunch'),paper('I ATE EMER LUNCH',(0,5,0),'confession')],[A('Kurt',-.4,'speak')])
    S('Red signal is replaced by green lamp and gate swings upward.',[n('signal',(-2,0,-2),green=True),gate_open(n('gate',(0,0,-1)))])
    S('Emer and Kurt physically cross through raised barrier; Emer remains angry.',[n('signal',(-2,0,-2),green=True),gate_open(n('gate',(0,0,-1)))],[A('Emer',-1,'walk','angry',motion={'from':[-1,0,2],'to':[-1,0,-3],'seconds':3}),A('Kurt',1,'speak',motion={'from':[1,0,2],'to':[1,0,-3],'seconds':3})],wide=28)
    S('Emer presents overdue library book at microphone.',crossing()+[n('notebook',(0,3,1),text='3 YEARS OVERDUE')],[A('Emer',-1,'speak')])
    S('Gate snaps up and Emer stumbles forward through opening.',[gate_open(n('gate',(-1,0,-1))),n('signal',(2,0,-2),green=True)],[A('Emer',0,'fall','shocked',motion={'from':[0,0,1],'to':[0,0,-1],'seconds':1})])
    S('Kurt lies into microphone; all three signals remain red.',[n('signal',(x,0,-2),i='red'+str(x)) for x in (-3,0,3)]+[n('microphone',(0,0,1)),paper('JUST A LITTLE LIE',(0,6,-3),'lie')],[A('Kurt',-2.5,'speak')],wide=29)
    S('Mayor arrives holding formal speech beside locked gate.',crossing()+[paper('OFFICIAL SPEECH',(0,3,1),'speech')],[A('Mayor',0,'speak')])
    S('Close locked horizontal barrier blocks mayor while red lamp stays lit.',[n('gate',(-1.5,0,0)),n('signal',(2,0,-2))],[A('Mayor',0,'refuse','angry')])
    S('Mayor raises badge and speech at repair booth; barrier stays closed.',crossing()+[move(paper('MAYOR',(-1,3,1),'badge'),[-1,4.5,1]),paper('REPAIR NOW',(1,4,0),'speech')],[A('Mayor',0,'speak','angry')])
    S('Repair panel slides aside to reveal microphone aimed at mayor.',[move(box('repair-panel',(0,3,-1),(2,2,.18),'#7c98ab'),[3,3,-1]),n('microphone',(0,0,-1))],[A('Mayor',-2.5,'inspect','shocked')])
    S('Kurt confesses deliberate lie into exposed microphone.',[n('microphone'),paper('I LIED ON PURPOSE',(0,5,-2))],[A('Kurt',-1,'speak')])
    S('Kurt gate rises while mayor gate remains horizontal.',[gate_open(n('gate',(-3,0,-1),i='kurt-gate')),n('gate',(1,0,-1),i='mayor-gate')],[A('Kurt',-2.5,'walk'),A('Mayor',2.5,'refuse')],wide=30)
    S('Emer follows black floor cable from booth toward buried box.',[box('cable',(0,.05,0),(.15,.1,7),'#20364c'),n('box',(0,0,-3))],[A('Emer',-2,'inspect',motion={'from':[-2,0,2],'to':[-2,0,-2],'seconds':3})])
    S('Cable ends at sealed box with first-confession label.',recorder('FIRST CONFESSION / UNCOLLECTED'),focus=(0,1.5,0),wide=18)
    S('Both men lift recorder box lid upward.',recorder()+[move(box('lid',(0,1.5,0),(2.2,.15,1.8),'#bf9767'),[0,3.5,0])],[A('Kurt',-2.5,'offer'),A('Emer',2.5,'offer')])
    S('Recording spool is uncovered beside mayor promise transcript.',recorder('LIGHTS NEVER LISTEN')+[n('plate',(-.5,1.6,0),i='reel1',scale=.5),n('plate',(.5,1.6,0),i='reel2',scale=.5)])
    S('Unbroken physical cable joins mayor podium mic to hidden recorder.',[n('microphone',(0,0,-2)),box('connected-cable',(0,.05,0),(.15,.1,5),'#24394e'),n('box',(0,0,2))],[A('Mayor',-2.5,'inspect')],wide=28)
    S('Speech sheets feed into recorder and unpaid slips appear beside it.',recorder()+[move(paper('SPEECH',(0,4,1),'speech'),[0,1.5,0]),appear(paper('UNPAID CONFESSION',(2,2,1),'debt'))])
    S('Emer reaches PLAY button and presses it into recorder.',recorder()+[move(paper('PLAY',(0,1.8,1),'button'),[0,1.65,.9])],[A('Emer',-2.5,'offer')])
    S('Wide road stands still: closed barrier, silent figures and uncovered recorder.',crossing()+recorder(),[A('Kurt',-2.7,'idle','shocked'),A('Emer',2.7,'idle','shocked')],wide=30)
    S('Mayor reaches for connected cable while instruction appears on signal board.',[n('signal',(2,0,-2)),box('cable',(0,2,1),(3,.12,.12),'#20374c'),appear(paper('NAME THE BUILDER',(0,5,-1),'instruction'))],[A('Mayor',-2.5,'offer','panicked')])
    S('All barriers remain shut under explicit builder-name demand.',[n('gate',(-3,0,-1),i='left'),n('gate',(1,0,-1),i='right'),label('WHO BUILT THE BOX?')],[A('Mayor',0,'panic','panicked')],wide=30)
    results=[b.save()]
    b=Board('010-truth-crossing-p2','truth');A=b.a;S=b.add
    S('Continue mayor blocked by same red crossing and first confession box.',crossing()+recorder(),[A('Mayor',-2.7,'refuse')],wide=29)
    S('Kurt and Emer hold uncovered recording with same cable still attached.',recorder('MAYOR PROMISE'),[A('Kurt',-2.5,'inspect'),A('Emer',2.5,'carry')])
    S('Mayor stares at locked repair panel beneath builder demand.',[n('box'),paper('REPAIR: LOCKED',(0,3,1),'panel'),label('NAME THE BUILDER')],[A('Mayor',-2.5,'inspect')])
    S('Mayor speaks engineer accusation into mic; red signal remains.',crossing()+[paper('THE ENGINEER',(0,5,0),'blame')],[A('Mayor',0,'speak')])
    S('Barrier stays visibly locked and horizontal after false accusation.',[n('gate',(-1.5,0,0)),n('signal',(2,0,-2))],[A('Mayor',0,'refuse')])
    S('Mayor points at microphone and blames it aloud.',[n('microphone'),paper('THE MICROPHONE',(0,5,-1))],[A('Mayor',-2.7,'point','angry')])
    S('An extra latch slides over gate joint, tightening lock.',[n('gate',(-1.5,0,0)),move(box('lock-bolt',(-1.5,3,0),(.8,.2,.5),'#df5b4e'),[-1.5,2.2,0])])
    S('Mayor confesses authorship, holding picnic photo and builder receipt.',[n('microphone'),paper('BUILT BY MAYOR',(0,4.8,-1)),n('cake',(1,0,1))],[A('Mayor',-1.3,'apologize','shocked')])
    S('Kurt recalls picnic blanket and cake before accident.',[box('picnic',(0,.03,0),(5,.06,4),'#edb5a4'),n('cake',(0,1,0))],[A('Kurt',-2.7,'inspect')])
    S('Flashback cake falls from Kurt hands onto picnic ground beside weather excuse.',[drop(n('cake',(-1,3,1))),paper('BLAMED THE WEATHER',(0,5,-2))],[A('Kurt',-2.7,'panic')])
    S('Kurt admits dropping cake into confession microphone.',[n('microphone'),paper('I DROPPED IT',(0,5,-1))],[A('Kurt',-1.2,'speak')])
    S('First pedestrian barrier rotates open.',[gate_open(n('gate',(-1.5,0,0))),n('signal',(2,0,-2),green=True)])
    S('Emer confesses with clearly mismatched cake and WRONG ORDER card.',[n('microphone'),n('cake',(1,0,1)),paper('WRONG CAKE',(0,5,-1))],[A('Emer',-1.2,'apologize')])
    S('Second gate swings sideways away from crossing lane.',[gate_open(n('gate',(-1.5,0,0)),angle=0),track(n('gate',(1.5,0,0),i='second'),'rotation',[0,0,0],[0,1.5,0])])
    S('Mayor laughs then admits dislike of cake beside microphone.',[n('microphone'),paper('I NEVER LIKED CAKE',(0,5,-1))],[A('Mayor',-1.3,'speak','happy')])
    S('All three signal heads illuminate green together.',[n('signal',(x,0,-2),i='green'+str(x),green=True) for x in (-3,0,3)],wide=29)
    S('Recorder lid rises to expose many unnecessary apology receipts.',recorder()+[move(box('lid',(0,1.5,0),(2,.1,1.6),'#bd9060'),[0,3,0])]+[paper('APOLOGY',(x,1.6+j*.15,1),'slip'+str(j)) for j,x in enumerate((-.5,0,.5,0,-.5,.5))])
    S('Emer pulls secret recorder cable apart, leaving visible gap.',[n('box'),move(box('cable-left',(-1,.15,1),(1.8,.12,.12),'#24394e'),[-2,.15,1]),move(box('cable-right',(1,.15,1),(1.8,.12,.12),'#24394e'),[2,.15,1])],[A('Emer',-2.7,'offer')])
    S('Kurt removes gate latch and installs ordinary crossing button.',[n('gate',(-1.5,0,0)),move(box('latch',(-1.5,2.2,0),(.8,.3,.3),'#d85d4c'),[-3,1,1]),appear(paper('PUSH TO CROSS',(1.5,3,0),'button'))],[A('Kurt',1.5,'offer')])
    S('Mayor carries apology stack into clearly marked recycling bin.',[n('box',(1,0,0),i='bin'),label('PAPER RECYCLING',(1,4,-1)),move(paper('APOLOGIES',(-1,3,1)),[1,1.5,0])],[A('Mayor',-2.5,'carry')])
    S('People cross open lane with green lights and no confession microphone.',[n('signal',(2,0,-2),green=True),gate_open(n('gate',(-2,0,-1)))],[A('Kurt',-1,'walk',motion={'from':[-1,0,2],'to':[-1,0,-3],'seconds':3}),A('Emer',1,'walk',motion={'from':[1,0,2],'to':[1,0,-3],'seconds':3})])
    S('Kurt hands closed replacement lunchbox toward Emer.',[move(n('box',(-1,2.3,1)),[1,2.3,1])],[A('Kurt',-2.7,'offer'),A('Emer',2.7,'offer')])
    S('Lunchbox lid lifts to reveal the exact pink picnic cake.',[n('box',(0,2,0)),move(box('lid',(0,3.5,0),(2,.12,1.6),'#be9463'),[0,5,0]),appear(n('cake',(0,3.4,0),scale=.7))],[A('Emer',-2.7,'inspect','shocked')])
    S('Ordinary crossing signal remains green through cake reveal.',[n('signal',(0,0,-2),green=True),n('cake',(0,1,1))])
    S('Kurt relaxes until Emer questions him while pointing at aged picnic date.',[n('cake',(0,2.4,0)),paper('PICNIC DATE: YEARS AGO',(0,5,-2))],[A('Kurt',-2.7,'chill_nod','shocked'),A('Emer',2.7,'point','angry')])
    results.append(b.save());return results


def doors():
    b=Board('011-door-owner-p1','door');A=b.a;S=b.add
    def door(text='INTERVIEW',small=False):
        return [n('door',(0,0,-2),scale=.65 if small else 1),paper(text,(0,4.7,-1),'question')]
    S('Talking front door with eyes blocks entry and presents first question.',door('WHY SHOULD I LET YOU IN?'),[A('Ram',-2.7,'inspect')])
    S('After Ram answers, door swings open and he passes through threshold.',[opened(n('door',(0,0,-2)))],[A('Ram',0,'speak',motion={'from':[0,0,1],'to':[0,0,-3],'seconds':3})])
    S('Rhyu shows empty key ring, front door stays shut and back-door arrow appears.',door('NO KEYS? TRY THE BACK')+[n('coin',(-1,3,1),i='empty-key-ring')],[A('Rhyu',-2.7,'apologize')])
    S('Back door produces yellow REFERENCE REQUIRED paper.',door('REFERENCE REQUIRED'),[A('Rhyu',-2.7,'inspect')])
    S('Rhyu brings Ram to same back door as his reference.',door('REFERENCE REQUIRED'),[A('Rhyu',-1,'walk'),A('Ram',1,'speak')])
    d1=opened(n('door',(-2,0,-2),i='front'),.08);d2=opened(n('door',(2,0,-2),i='back'),.08);d1['rattle']=d2['rattle']=True
    S('Both doors slam closed then crack open in argument; eyes face the waiting men.',[d1,d2,paper('BETTER MANNERS?',(0,6,-3))],[A('Ram',-2.5,'refuse',pos=[-2.5,0,2]),A('Rhyu',2.5,'refuse',pos=[2.5,0,2])],wide=31)
    S('Ram stands outside shut door holding full grocery basket.',door('INTERVIEW PENDING')+[n('basket',(-1.7,2.3,1)),n('loaf',(-1.7,2.8,1))],[A('Ram',-2.7,'carry','angry')])
    S('Shop door presents work-experience form instead of opening.',door('SHOP: WORK EXPERIENCE?'),[A('Ram',-2.7,'inspect')])
    S('Ram raises old apron in front of shop door.',door('SHOP: WORK EXPERIENCE?')+[move(box('apron',(-1,2.5,1),(1.6,2,.1),'#b77351'),[-1,3.5,1])],[A('Ram',-2.7,'offer')])
    S('School door requests degree on same yellow question paper.',door('SCHOOL: SHOW DEGREE'),[A('Rhyu',-2.7,'inspect')])
    S('Rhyu offers notebook; extra homework sheet drops onto it while door remains closed.',door('HOMEWORK REQUIRED')+[n('notebook',(-1,2.8,1)),drop(paper('EXTRA HOMEWORK',(-1,5,1),'homework'),3.1)],[A('Rhyu',-2.7,'offer','shocked')])
    S('Men approach an empty freestanding frame, apparently unobstructed.',[n('frame',(0,0,-2))],[A('Ram',-1,'walk'),A('Rhyu',1,'walk')])
    S('Small talking door rises from pavement inside empty frame, blocking escape.',[n('frame',(0,0,-2)),move(n('door',(0,-4,-1),i='little-door',scale=.6),[0,0,-1]),paper('WHY LEAVE LAST DOORWAY?',(0,4.7,0))],[A('Rhyu',-2.7,'panic','shocked')])
    S('Ram visibly sits on ground beside blocked frame and grocery basket.',door('PLEASE WAIT')+[n('basket',(1,0,1))],[A('Ram',-2.5,'bench_sleep',pos=[-2.5,-1.2,1])])
    S('Rhyu compares matching yellow papers from school and shop.',[paper('WORK EXPERIENCE',(-1.2,3,1),'shop'),paper('SHOW DEGREE',(1.2,3,1),'school')],[A('Rhyu',-2.7,'inspect')])
    S('Yellow question sheets form a trail to tiny council back door.',[paper('QUESTION',(x,.1,2-j),'trail'+str(j)) for j,x in enumerate((-2,-1,0,0))]+[n('door',(0,0,-3),scale=.65),label('COUNCIL REAR')],[A('Rhyu',-2.7,'walk')])
    S('Tiny door remains tightly shut with old unanswered notices at base.',door('NO VISITORS YET',True)+[n('paper',(0,.15,0),i='unanswered',text='KNOCK?')])
    d=n('door',(0,0,-2),scale=.65);d['rattle']=True
    S('Ram knocks gently on tiny door; it shakes at each knock.',[d],[A('Ram',-1.9,'offer')])
    S('New yellow paper emerges from inside asking WILL YOU LET ME OUT?',door('WILL YOU LET ME OUT?',True)+[move(paper('LET ME OUT',(0,1,-2),'inside-note'),[0,2,0])],[A('Ram',-2.5,'inspect','shocked')])
    S('Rhyu reaches actual small door handle.',[n('door',(0,0,-2),scale=.65)],[A('Rhyu',1.8,'offer')])
    ds=[n('door',(x,0,-2),i='rattling'+str(x),scale=.7,rattle=True) for x in (-3,0,3)]
    S('All three nearby talking doors visibly rattle in their frames.',ds,wide=30)
    S('Ram lifts warning label from below lock to read it.',[n('door',(0,0,-2),scale=.65),move(paper('WARNING: INTERVIEWER',(0,1,-1),'warning'),[0,3.4,1])],[A('Ram',-2.5,'inspect')])
    S('Small interviewer door remains shut as final-question warning fills foreground.',[n('door',(0,0,-3),scale=.65),paper('OPEN = FINAL QUESTION',(0,3.5,1),'warning')],[A('Ram',-2.7,'panic'),A('Rhyu',2.7,'offer')])
    results=[b.save()]
    b=Board('012-door-owner-p2','door');A=b.a;S=b.add
    S('Continue tiny interviewer door and same warning label.',door('WILL YOU LET ME OUT?',True)+[paper('OPEN = FINAL QUESTION',(0,2,1),'warning')],[A('Ram',-2.7,'inspect'),A('Rhyu',2.7,'offer')])
    S('Ram holds warning while Rhyu waits at handle without opening it.',[n('door',(0,0,-2),scale=.65),paper('WARNING',(-1.6,3,1))],[A('Ram',-2.7,'carry'),A('Rhyu',1.8,'offer')])
    S('Nearby doorframes rattle while final-question paper remains blank.',[n('door',(x,0,-2),i='door'+str(x),scale=.7,rattle=True) for x in (-3,0,3)]+[paper('FINAL QUESTION: ?', (0,5.5,-1))],wide=30)
    S('Ram asks tiny door about answering wrongly; door remains attentive.',door('WHAT IF WE ANSWER WRONG?',True),[A('Ram',-2.5,'speak')])
    S('Door reply admits uncertainty on new yellow paper.',door('I DO NOT KNOW',True),[A('Ram',-2.5,'inspect')])
    S('Tiny shut door stands alone beside completely empty visitor ledger.',door('VISITORS: 0',True)+[paper('NO TENANTS YET',(2,2,1),'ledger')])
    S('Practice question sheets pile beside lonely door and unanswered welcome mat.',door('PRACTICE QUESTIONS',True)+[paper('INTERVIEW',(x,.2+j*.1,1),'practice'+str(j)) for j,x in enumerate((-1,0,1,0))]+[box('mat',(0,.05,0),(2,.1,1),'#d6aa62')])
    S('Rhyu turns handle as small door swings slowly open.',[opened(n('door',(0,0,-2),scale=.65),1,.2,.95)],[A('Rhyu',1.8,'offer')])
    S('Behind open leaf is empty frame; welcome mat lettering faces rear wall.',[opened(n('door',(0,0,-2),scale=.65)),n('frame',(0,0,-3),i='inner-frame',scale=.65),track(paper('WELCOME',(0,.1,-3),'mat'),'rotation',[1.4,3.14,0],[1.4,3.14,0])],wide=24)
    mat=paper('WELCOME',(0,.1,-3),'mat');move(mat,[0,.1,1]);track(mat,'rotation',[1.4,3.14,0],[1.4,0,0])
    S('Ram moves and turns welcome mat outward through empty threshold.',[opened(n('door',(0,0,-2),scale=.65)),mat],[A('Ram',-2.5,'offer')])
    S('Open little door offers HELLO instead of an interview demand.',[opened(n('door',(0,0,-2),scale=.65)),paper('MAY I SAY HELLO?',(0,4.7,-1))])
    S('Rhyu answers hello toward open small door.',[opened(n('door',(0,0,-2),scale=.65)),paper('HELLO',(0,4.7,-1))],[A('Rhyu',-2.5,'speak','happy')])
    S('Three doors stand completely still with handles at rest.',[n('door',(x,0,-2),i='calm'+str(x),scale=.7) for x in (-3,0,3)],wide=30)
    S('Ram carries groceries through his open front door, which remains open.',[opened(n('door',(0,0,-2))),move(group('groceries',[n('basket'),n('loaf',(0,.6,0))],(0,2.2,1)),[0,2.2,-3])],[A('Ram',0,'carry',motion={'from':[0,0,1],'to':[0,0,-3],'seconds':3})])
    S('Shop drops interview sheets and school returns notebooks through open doors.',[opened(n('door',(-2,0,-2),i='shop')),opened(n('door',(2,0,-2),i='school')),drop(paper('INTERVIEW',(-2,3,1),'discarded')),move(n('notebook',(2,3,-2)),[2,3,1])],wide=30)
    S('Small talking door is installed atop reception desk at town hall.',[n('desk'),move(n('door',(0,0,-3),scale=.4),[0,2.35,0]),label('TOWN HALL RECEPTION')],[A('Rhyu',-2.7,'offer')])
    S('Reception door greets approaching visitor with WELCOME card.',[n('desk'),n('door',(0,2.35,0),scale=.4),paper('WELCOME',(0,5.5,-1))],[A('Ram',-2.7,'walk','happy')])
    S('Interview sheets depart and invitation cards appear beside ordinary door handles.',[opened(n('door',(0,0,-2))),vanish(paper('INTERVIEW',(-1,3,1),'old-form')),appear(paper('INVITATION',(1,3,1),'new-form')),label('WELCOME TONIGHT')])
    S('Exhausted Ram reaches his home carrying lowered grocery basket.',[n('door',(0,0,-2)),n('basket',(-1.7,1.2,1))],[A('Ram',-2.7,'yawn')])
    S('Front door opens before Ram hand reaches the leaf.',[opened(n('door',(0,0,-2)),1,0,.4)],[A('Ram',-2.7,'walk')])
    S('Rhyu grins at Ram outside open front door, asking about receptionist.',[opened(n('door',(0,0,-2)))],[A('Rhyu',2.5,'speak','happy'),A('Ram',-2.5,'inspect')])
    S('Cut back to reception door behind desk displaying nervous old interview question.',[n('desk'),n('door',(0,2.35,0),scale=.4),paper('WHERE IN FIVE YEARS?',(0,5.5,-1))])
    results.append(b.save());return results


def rain():
    b=Board('013-rain-returns-p1','rain');A=b.a;S=b.add
    def cloud(pos=(0,8,-2),i='cloud',scale=1):
        return group(i,[box(i+'-center',(0,0,0),(6,1.4,3),'#b6d3e8'),box(i+'-puff',(-2,.7,0),(3,1.5,2.5),'#dceaf4')],pos,scale=scale)
    def rainlines():
        return [move(box('drop'+str(j),((j%5-2)*1.7,6+(j//5),-1),(.06,.5,.06),'#70cce7'),[(j%5-2)*1.7,.3,-1],0,1) for j in range(10)]
    S('Raincloud dispenses a borrowed lunch parcel into town street.',[cloud(),drop(n('box',(0,7,0)))]+rainlines(),[A('Mjay',-2.7,'inspect')],focus=(0,4,0),wide=31)
    S('Mjay opens umbrella and lunchbox falls onto broad canopy.',[appear(n('umbrella',(0,2,0))),drop(n('box',(0,8,0),i='lunchbox',scale=.6),5.4),label('RK: LUNCHBOX')],[A('Mjay',-2.7,'offer'),A('RK',2.7,'offer')],focus=(0,4,0),wide=31)
    S('Second box then borrowed chair fall onto existing lunchbox pile.',[n('box',(0,0,0),i='lunch'),drop(n('box',(0,5,0),i='second'),1.4),drop(n('chair',(0,8,0)),2.8)],[A('RK',-2.7,'offer','shocked')],focus=(0,3.5,0),wide=30)
    S('Mjay carries returned chair toward his home door.',[move(n('chair',(-1,1.8,1)),[1,1.8,-2]),n('door',(1,0,-3))],[A('Mjay',-1,'carry',motion={'from':[-1,0,1],'to':[1,0,-2],'seconds':3})])
    S('Library papers fall and land in a stack beside Mjay feet.',[drop(paper('LIBRARY RETURN',(x,5+j*.5,1),'paper'+str(j)),.2+j*.1) for j,x in enumerate((-.4,0,.4))],[A('Mjay',-2.7,'inspect')])
    S('RK lifts return-label corner from parcel to read it.',[n('box'),move(paper('BORROWER: MJAY',(0,1.5,1),'label'),[0,3.5,1])],[A('RK',-2.7,'inspect')])
    S('Stacked parcels expose progressively older dates all addressed to Mjay.',[n('box',(0,j*1.4,0),i='parcel'+str(j)) for j in range(3)]+[paper('MJAY: '+date,(0,1+j*1.4, .86),'date'+str(j)) for j,date in enumerate(('LAST YEAR','LAST SUMMER','YEARS AGO'))],focus=(0,3,0),wide=26)
    S('RK confesses borrowed mayor cart under collection cloud.',[cloud(),paper('MAYOR DELIVERY CART',(0,4,1),'borrowed')],[A('RK',-2.7,'apologize')],focus=(0,4,0),wide=30)
    S('Delivery cart falls from cloud and lands directly in front of RK.',[cloud(),drop(n('cart',(0,7,0)))],[A('RK',-2.7,'panic','shocked')],focus=(0,4,0),wide=31)
    S('Cart drives itself toward council with RK riding at handle.',[move(n('cart',(0,0,2)),[0,0,-4]),label('COUNCIL',(0,6,-5))],[A('RK',0,'carry',pos=[0,.9,1],motion={'from':[0,.9,1],'to':[0,.9,-5],'seconds':3})],wide=29)
    S('Mjay drops old coin inside waiting return parcel.',[n('box'),move(n('coin',(-1,3,1)),[0,1,0])],[A('Mjay',-2.7,'offer')])
    S('Rain stops over Mjay: local raindrops disappear while outer drops continue.',[cloud(),vanish(group('local-rain',rainlines()))],[A('Mjay',0,'inspect')],focus=(0,4,0),wide=30)
    S('Rejected coin falls back from cloud with rejection receipt.',[drop(n('coin',(0,6,1))),drop(paper('REJECTED',(1,6,1),'receipt'),1.3),cloud()],[A('Mjay',-2.7,'panic')],focus=(0,4,0),wide=30)
    S('Original-object return terms displayed above rejected coin and parcel.',[paper('ORIGINAL OBJECTS ONLY'),n('coin',(0,.2,1)),n('box',(2,0,0))],[A('RK',-2.7,'point')])
    S('Chair, library papers and lunchbox move into separate labeled return bays.',[move(n('chair',(-2,0,2)),[-2,0,-3]),move(paper('LIBRARY',(0,2,2),'papers'),[0,2,-3]),move(n('box',(2,0,2),i='lunchbox'),[2,0,-3]),label('RETURNS ACCEPTED')],[A('Mjay',-2.7,'offer'),A('RK',2.7,'offer')],wide=30)
    S('Ground now clear; one large cloud stays directly above council roof.',[cloud((0,8,-3),scale=1.5),n('council',(0,0,-3)),label('COUNCIL',(0,5,-3))],focus=(0,4,0),wide=32)
    S('RK pulls stuck parcel label off cart handle.',[n('cart'),move(paper('BORROWER',(0,2.8,-1),'label'),[0,3.5,1])],[A('RK',-2.7,'offer')])
    S('Close label names MAYOR as borrower.',[paper('BORROWER: MAYOR')],focus=(0,3,1),wide=12)
    S('Mjay reads lower item-description line on same physical label.',[paper('ITEM: ONE TOWN')],[A('Mjay',-2.7,'speak')],wide=19)
    S('Label reveals whole-town weekend loan above miniature town.',[paper('ONE TOWN / ONE WEEKEND',(0,4,1)),n('town',(0,0,-2),scale=.6)],[A('RK',-2.7,'panic')])
    crate=group('giant-crate',[box('crate-left',(-5,0,0),(.3,5,5),'#b68b57'),box('crate-right',(5,0,0),(.3,5,5),'#b68b57'),box('crate-roof',(0,2.5,0),(10,.3,5),'#b68b57')],(0,12,-1));move(crate,[0,6,-1])
    S('Cloud halves part and huge open-bottom collection crate lowers around street.',[move(cloud((-2,10,-2),'left-cloud'),[-6,10,-2]),move(cloud((2,10,-2),'right-cloud'),[6,10,-2]),crate,n('town',(0,0,-3),scale=.8)],[A('Mjay',-2.7,'panic'),A('RK',2.7,'panic')],focus=(0,5,0),wide=40)
    results=[b.save()]
    b=Board('014-rain-returns-p2','rain');A=b.a;S=b.add
    S('Continue open-bottom giant crate descending toward same town.',[move(copy.deepcopy(crate),[0,4,-1]),cloud((0,11,-2),scale=1.4),n('town',(0,0,-3),scale=.8)],[A('Mjay',-2.7,'panic'),A('RK',2.7,'panic')],focus=(0,5,0),wide=40)
    S('Mjay and RK stand under crate holding mayor parcel label.',[copy.deepcopy(crate),paper('MAYOR: ONE TOWN'),n('town',(0,0,-3),scale=.7)],[A('Mjay',-2.7,'carry'),A('RK',2.7,'inspect')],focus=(0,4,0),wide=38)
    S('Overdue weekend date remains visible as cloud descends another level.',[move(cloud((0,10,-2)),[0,7,-2]),paper('WEEKEND LOAN: OVERDUE',(0,4,1))],focus=(0,4,0),wide=33)
    S('Mayor raises basket of gold coins toward collection cloud.',[cloud(),n('basket',(0,2.3,1))]+[move(n('coin',(x,2.7,1),i='payment'+str(x)),[x,6,0]) for x in (-.5,0,.5)],[A('Mayor',-2.7,'offer')],focus=(0,4,0),wide=30)
    S('Same coins drop back to mayor feet with rejection slip.',[drop(n('coin',(x,6,1),i='rejected'+str(x))) for x in (-.5,0,.5)]+[drop(paper('PAYMENT REJECTED',(1,5,1)),1)],[A('Mayor',-2.7,'panic')])
    S('RK pushes empty delivery cart toward low cloud.',[move(n('cart',(0,0,2)),[0,0,-3]),cloud((0,6,-3))],[A('RK',-2.7,'offer')],focus=(0,3.5,0),wide=30)
    S('Cart returns itself to council while RK follows gripping handle.',[move(n('cart',(0,0,1)),[2,0,-4]),n('council',(2,0,-5),scale=.7)],[A('RK',0,'carry',motion={'from':[0,0,0],'to':[2,0,-5],'seconds':3})],wide=30)
    S('Mjay unfolds parcel label, exposing return address on reverse.',[track(paper('RETURN: COUNCIL REAR'),'scale',[.4,1,1],[1,1,1])],[A('Mjay',-2.7,'inspect')])
    S('Matching lender address plaque appears on council rear wall.',[box('council-rear',(0,3,-3),(10,6,.3),'#e4bd87'),paper('LENDER: DISPLAY DEPARTMENT',(0,3,-2.7))],[A('Mjay',-2.7,'point')])
    S('Behind council, ordinary wooden tray holds a tiny physical town model.',[n('basket',(0,1.8,0),i='wooden-model-box'),n('town',(0,2,0),scale=.23)],[A('Mjay',-2.7,'inspect'),A('RK',2.7,'inspect')],focus=(0,2.8,0),wide=23)
    S('Flashback mayor carries boxed miniature to picnic blanket.',[box('picnic',(0,.04,0),(5,.08,4),'#e5a6a0'),n('basket',(0,2.3,1),i='model-box'),n('town',(0,2.5,1),scale=.23)],[A('Mayor',-2.7,'carry')])
    model=n('town',(0,0,-2));track(model,'scale',[.23,.23,.23],[1,1,1]);
    S('Blue rainwater flows across model base as miniature buildings grow into real town.',[model,track(box('rainwater',(0,.1,-2),(7,.05,5),'#70cde6'),'scale',[.1,1,.1],[1,1,1])]+rainlines(),wide=29)
    S('Mayor hides empty model box beside imagined shrinking-home warning.',[n('basket',(0,2.2,1),i='empty-box'),paper('FEAR: HOMES SHRINK',(0,5,-1))],[A('Mayor',-2.7,'panic')])
    S('RK wipes model with cloth while Mjay lowers it into wooden return tray.',[n('basket',(0,1.7,0),i='wooden-box'),move(n('town',(0,3,0),scale=.23),[0,1.9,0]),move(box('drying-cloth',(-1,3,1),(1,.08,.7),'#fff1db'),[1,2.5,0])],[A('RK',-2.7,'offer'),A('Mjay',2.7,'offer')])
    S('Real town remains fixed while returned miniature sits boxed in foreground.',[n('town',(0,0,-5),i='real-town'),n('basket',(0,0,2),i='return-box'),n('town',(0,.2,2),i='model',scale=.23)],wide=30)
    S('Collection cloud shrinks and small parcel descends beside mayor shoes.',[vanish(cloud((0,8,-2))),drop(n('box',(1,7,1),scale=.55))],[A('Mayor',-2.7,'inspect')],focus=(0,4,0),wide=31)
    S('Small parcel opens to reveal display-sample thank-you note.',[n('box',(0,0,0),scale=.6),move(paper('THANK YOU: SAMPLE RETURNED',(0,.8,0)),[0,3.5,1])],[A('Mjay',-2.7,'inspect')])
    S('Gift note in foreground confirms real town still standing behind it.',[paper('THE TOWN IS A GIFT',(0,4,1)),n('town',(0,0,-4),scale=.8)],[A('Mjay',-2.7,'cheer','happy')],wide=29)
    S('Mjay turns box over exposing second borrowed-item label underneath.',[track(n('box',(0,2,1)),'rotation',[0,0,0],[0,0,3.14]),appear(paper('SECOND ITEM',(0,3.8,1),'underside-label'))],[A('Mjay',-2.7,'inspect')])
    S('RK grabs umbrella and raises canopy overhead.',[move(n('umbrella',(1,0,1)),[1,2,1])],[A('RK',-1.5,'offer','shocked')],focus=(0,3.5,0),wide=29)
    S('Second label names WEATHER as cloud reappears above mayor.',[paper('MAYOR BORROWED WEATHER',(0,4,1)),appear(cloud((0,8,-2)))]+rainlines(),[A('Mayor',-2.7,'panic','panicked')],focus=(0,4,0),wide=31)
    results.append(b.save());return results


def robots():
    b=Board('015-robot-rehearsal-p1','robot');A=b.a;S=b.add
    def stage():return [n('curtain',(0,0,-4)),box('stage',(0,-.05,-1),(11,.2,7),'#9d788b')]
    def pair(human='Emer',anim='idle',robot_anim=None):return [A(human,-2.4,anim),A('Robot'+human,2.4,robot_anim or anim)]
    S('Human watches matching metal double holding rehearsal card at yard stage.',stage()+[paper('REHEARSAL',(0,4.7,0),'card')],pair())
    S('Metal Emer trips forward over clearly visible crate as real Emer watches.',[n('box',(1.5,0,1))],[A('Emer',-2.7,'inspect'),A('RobotEmer',1.5,'fall','shocked')])
    crate=n('box',(0,0,0));move(crate,[3,0,0],.05,.35);track(crate,'position',[3,0,0],[0,0,0],.6,.9)
    S('Emer pushes crate aside; robot pushes the same crate back into original path.',[crate],[A('Emer',-2.7,'offer'),A('RobotEmer',2.7,'offer')],wide=29)
    S('Robot Ram reaches bus stop just as bus rolls away.',[move(n('bus',(0,0,-3)),[8,0,-3]),label('BUS STOP')],[A('RobotRam',0,'run')],wide=31)
    S('Ram runs toward stop before bus departure.',[n('bus',(0,0,-3)),label('EARLY ARRIVAL')],[A('Ram',-3,'run',motion={'from':[-3,0,2],'to':[0,0,1],'seconds':3})],wide=30)
    S('Robot Ram stands ahead of Ram holding rehearsal ticket in lane.',[n('bus',(0,0,-4)),paper('REHEARSAL PRIORITY',(1,3,1),'ticket')],[A('RobotRam',1,'carry'),A('Ram',-2,'refuse')],wide=29)
    S('Driver waits behind bus window until bus departs with Ram still outside.',[move(n('bus',(0,0,-3)),[8,0,-3]),paper('MISS BUS: ON SCHEDULE',(0,5,-1))],[A('Ram',-2.7,'panic'),A('Driver',0,'idle',pos=[2,1,-3])],wide=32)
    S('Emer requests better breakfast at table facing metal double.',[n('desk'),n('plate',(0,2.4,0))],pair('Emer','speak','inspect'))
    S('Robot Emer drops three breakfast plates from table height onto floor.',[drop(n('plate',(x,3,1),i='plate'+str(x))) for x in (-1,0,1)],[A('RobotEmer',-2.7,'offer','happy')])
    S('Ram presents PERFECT WORKDAY rehearsal card at desk.',[n('desk'),paper('PERFECT WORKDAY',(0,4.7,0),'card')],pair('Ram','speak','inspect'))
    S('Robot Ram folds into chair beside desk and naps with head bowed.',[n('desk',(0,0,-1)),n('chair',(1,0,0))],[A('RobotRam',1,'bench_sleep',pos=[1,1.2,0]),A('Ram',-2.7,'refuse')])
    S('Emer and Ram swap physical rehearsal cards across center.',[move(paper('EMER',(-1.2,3,1),'emer-card'),[1.2,3,1]),move(paper('RAM',(1.2,3,1),'ram-card'),[-1.2,3,1])],[A('Emer',-2.7,'offer'),A('Ram',2.7,'offer')])
    S('Metal Emer runs directly toward Ram desk after swapped card.',[n('desk',(1,0,-3)),paper('RAM',(1,4,-3),'card')],[A('RobotEmer',-2,'run',motion={'from':[-2,0,2],'to':[1,0,-2],'seconds':3})])
    S('Metal Ram heads toward Emer crate after swapped card.',[n('box',(1,0,-2)),paper('EMER',(1,4,-3),'card')],[A('RobotRam',-2,'run',motion={'from':[-2,0,2],'to':[1,0,-1],'seconds':3})])
    S('Both robots stop midway and point at final-performance clause on cards.',[paper('FINAL PERFORMANCE: MIDNIGHT',(0,4,1),'clause')],[A('RobotEmer',-2.7,'point'),A('RobotRam',2.7,'point')])
    S('Emer pulls older rehearsal card from stack behind stage curtain.',stage()+[move(paper('OLDER DAY',(0,2,-2),'old-card'),[0,3.8,1])],[A('Emer',-2.7,'inspect')])
    S('Several dated cards all visibly show PRACTICE.',[paper('PRACTICE DAY '+str(j),(x,3,1),'practice'+str(j)) for j,x in enumerate((-2,0,2))],wide=27)
    S('Robot repeats ordered three-action pattern beside matching numbered mistake cards.',[paper('1 TRIP / 2 DROP / 3 NAP',(0,4.8,-1)),n('box',(1,0,1)),n('plate',(0,2,1)),n('chair',(-1,0,0))],[A('RobotEmer',1,'fall')],wide=29)
    S('Final card slides over PRACTICE revealing REPLACEMENT TONIGHT.',[paper('PRACTICE',(0,3,.9),'old'),move(paper('REPLACEMENT: TONIGHT',(0,5,1),'final'),[0,3,1])],[A('Emer',-2.7,'inspect','shocked')])
    curtain=n('curtain',(0,0,-2));move(child(curtain,'-panel-2'),[-5,3.5,0]);move(child(curtain,'-panel2'),[5,3.5,0])
    S('Ram pulls physical curtain halves apart to reveal stage behind.',[curtain],[A('Ram',-2.7,'offer')],wide=30)
    S('Two empty chairs face two neatly folded human outfits on stage.',[n('chair',(-2,0,1),i='emer-chair'),n('chair',(2,0,1),i='ram-chair'),box('emer-outfit',(-2,.4,-2),(1.5,.4,1.5),'#'+ '14b8a6'),box('ram-outfit',(2,.4,-2),(1.5,.4,1.5),'#f97316')],wide=29)
    S('Both metal doubles stand motionless beside replacement chairs.',[n('chair',(-1.5,0,0),i='left-chair'),n('chair',(1.5,0,0),i='right-chair')],[A('RobotEmer',-2.7,'idle'),A('RobotRam',2.7,'idle')],wide=29)
    S('Robot Emer hands ticket to human and points toward empty chair.',[move(paper('ENJOY THE SHOW',(1,3,1),'ticket'),[-1,3,1]),n('chair',(0,0,-2))],[A('RobotEmer',2.7,'point'),A('Emer',-2.7,'offer','shocked')])
    results=[b.save()]
    b=Board('016-robot-rehearsal-p2','robot');A=b.a;S=b.add
    S('Continue final-performance stage with replacement chairs and same ticket.',stage()+[n('chair',(-1.5,0,0),i='left'),n('chair',(1.5,0,0),i='right'),paper('FINAL PERFORMANCE',(0,5,0))],pair('Emer'),wide=30)
    S('Emer holds replacement ticket while Ram waits beside two empty chairs.',[paper('REPLACEMENT TICKET',(-1.5,3,1)),n('chair',(-1.5,0,-1),i='left'),n('chair',(1.5,0,-1),i='right')],[A('Emer',-2.7,'carry'),A('Ram',2.7,'inspect')],wide=29)
    S('Two robots point toward the empty human seats and remain standing.',[n('chair',(-1.5,0,0),i='left'),n('chair',(1.5,0,0),i='right')],[A('RobotEmer',-2.7,'point'),A('RobotRam',2.7,'point')],wide=29)
    S('Ram refuses sitting instruction by pushing card away.',[move(paper('SIT DOWN',(0,3,1)),[2,2,1]),n('chair',(0,0,-2))],[A('Ram',-2.7,'refuse')])
    S('Ram jumps vertically next to unused chair.',[n('chair',(1,0,-1))],[A('Ram',-1,'jump')])
    S('Metal Ram makes same jump beside same chair.',[n('chair',(1,0,-1))],[A('RobotRam',-1,'jump')])
    S('Emer walks backward away from stage marks.',[box('stage-mark',(0,.05,0),(2,.05,1),'#ffe89e')],[A('Emer',0,'walk',motion={'from':[0,0,-1],'to':[0,0,2],'seconds':3})])
    S('Metal Emer walks backward along same marked path.',[box('stage-mark',(0,.05,0),(2,.05,1),'#ffe89e')],[A('RobotEmer',0,'walk',motion={'from':[0,0,-1],'to':[0,0,2],'seconds':2})])
    S('Human and robot sprint toward exit; robot reaches far marker first.',[label('EXIT',(0,6,-5))],[A('Emer',-1,'run',motion={'from':[-1,0,2],'to':[-1,0,-3],'seconds':3}),A('RobotEmer',1,'run',motion={'from':[1,0,2],'to':[1,0,-3],'seconds':1.5})],wide=28)
    S('Emer watches robot repeatedly fail to bend ticket corner.',[paper('TICKET',(0,3,1)),track(box('ticket-corner',(.7,3.5,1),(.5,.4,.05),'#ffe6a4'),'rotation',[0,0,0],[.5,0,0])],[A('Emer',-2.7,'inspect'),A('RobotEmer',2.7,'offer')])
    corner=box('ticket-corner',(.7,3.5,1),(.5,.4,.05),'#ffe6a4');track(corner,'rotation',[.5,0,0],[0,0,0])
    S('Robot smooths raised ticket corner flat, leaving unchanged sheet.',[paper('TICKET',(0,3,1)),corner],[A('RobotEmer',-2.7,'offer')])
    S('Ram rereads card showing repeated copied actions only.',[paper('COPY / REPEAT / COPY')],[A('Ram',-2.7,'inspect')])
    S('Copied-habit cards face empty creation tray, with no model to copy.',[paper('LEARNED: HABITS',(-1.5,4,0),'learned'),n('basket',(1.5,2,0),i='empty-example-tray')],[A('Ram',-2.7,'point')])
    S('Ram card folds away as triangular paper hat opens in his hands.',[vanish(paper('REHEARSAL',(0,3,1))),appear(n('hat',(0,3,1)))],[A('Ram',-2.7,'offer')])
    S('Emer ticket folds into visibly crooked paper boat.',[vanish(paper('TICKET',(0,3,1))),appear(n('boat',(0,3,1),rotation=[0,0,.15]))],[A('Emer',-2.7,'offer')])
    S('Robots inspect their empty hands while hat and boat sit outside their reach.',[n('hat',(-1.3,1,1)),n('boat',(1.3,1,1))],[A('RobotEmer',-2.7,'inspect','shocked'),A('RobotRam',2.7,'inspect','shocked')])
    S('Both robots pause with blank next-move cards, making no copied action.',[paper('NEXT MOVE: ?',(-1,4,0),'left'),paper('NEXT MOVE: ?',(1,4,0),'right')],[A('RobotEmer',-2.7,'idle'),A('RobotRam',2.7,'idle')])
    S('Emer hands crooked boat directly to metal double.',[move(n('boat',(-1,3,1),rotation=[0,0,.15]),[1,3,1])],pair('Emer','offer'))
    S('Ram demonstrates a second hat fold while robot holds the partly folded sheet.',[n('hat',(-1,3,1),i='example'),vanish(paper('PRACTICE',(1,3,1),'sheet')),appear(n('hat',(1,3,1),i='second',rotation=[0,0,-.12]))],pair('Ram','offer'))
    bell=box('bell',(0,6,0),(1,.7,1),'#f5c957');track(bell,'rotation',[0,0,-.3],[0,0,.3])
    S('Midnight bell rocks; both human chairs remain empty while creation continues.',[bell,n('chair',(-1.5,0,-1),i='left'),n('chair',(1.5,0,-1),i='right'),label('MIDNIGHT: NO REPLACEMENT',(0,7.5,-3))],pair('Ram','offer'),focus=(0,4,0),wide=31)
    curtain=n('curtain',(0,0,-3));move(child(curtain,'-panel-2'),[-5,3.5,0]);move(child(curtain,'-panel2'),[5,3.5,0])
    S('Curtains open on four visibly different paper creations and smiling robots.',[curtain,n('hat',(-2,2,1),i='hat1'),n('hat',(-.7,2,1),i='hat2',rotation=[0,0,.2]),n('boat',(.7,2,1),i='boat1'),n('boat',(2,2,1),i='boat2',rotation=[0,0,-.2])],[A('RobotEmer',-2.7,'cheer','happy'),A('RobotRam',2.7,'cheer','happy')],wide=30)
    S('Morning stage has empty card hook and warm sunrise, no new rehearsal order.',[box('empty-hook',(0,4,0),(.15,.5,.2),'#9f7e56'),label('MORNING: FREE DAY')],[A('Emer',-2.7,'walk','happy')])
    S('Emer follows clear path around crate, catches descending plate, then heads to waiting bus with Ram.',[n('box',(0,0,0)),drop(n('plate',(-2,5,1)),2.7),n('bus',(0,0,-5)),box('clear-path',(-2,.02,-1),(1,.02,5),'#dbcfae')],[A('Emer',-2,'carry',motion={'from':[-2,0,2],'to':[-2,0,-3],'seconds':3}),A('Ram',2,'walk',motion={'from':[2,0,2],'to':[2,0,-3],'seconds':3})],wide=31)
    S('Both robots wave from rehearsal yard beside their new paper creations.',stage()+[n('hat',(-1,1,1)),n('boat',(1,1,1))],[A('RobotEmer',-2.7,'cheer','happy'),A('RobotRam',2.7,'cheer','happy')])
    S('Robot drops its own imperfect paper hat, then asks for another practice day.',[drop(n('hat',(0,4,1))),paper('ANOTHER PRACTICE DAY?',(0,5,-1))],[A('RobotRam',-2.7,'apologize','happy')])
    results.append(b.save());return results


def main():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    backup=ROOT/'queue_backups'/('storyboard-rewrite-'+stamp)
    backup.mkdir(parents=True)
    before={}
    for p in sorted((ROOT/'queue').glob('0*')):
        if p.is_dir():
            shutil.copytree(p,backup/p.name)
            before[p.name]={f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ('script.txt','episode.json')}
    rows=[]
    for author in (elevator,bread,sleep,truth,doors,rain,robots):rows.extend(author())
    assert len(rows)==14
    for slug,files in before.items():
        for name,digest in files.items():assert hashlib.sha256((ROOT/'queue'/slug/name).read_bytes()).hexdigest()==digest
    report=dict(created_at=datetime.now(timezone.utc).isoformat(),backup=str(backup),
                scripts_and_episode_metadata_unchanged=True,publication_holds_cleared=False,episodes=rows)
    out=ROOT/'output/storyboard_rewrite_report.json';out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
