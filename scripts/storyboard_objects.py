"""Small block-built physical objects for the seven repaired story arcs."""
from copy import deepcopy


def box(i, pos, size, color='#e8b97b', **kw):
    return dict(id=i,shape='box',position=list(pos),size=list(size),color=color,**kw)


def sign(i,text,pos=(0,6.7,-3),size=(5,1.2,.1),subtext='',**kw):
    return dict(id=i,shape='sign',text=text,subtext=subtext,position=list(pos),size=list(size),**kw)


def group(i,children,pos=(0,0,0),**kw):
    return dict(id=i,shape='group',children=children,position=list(pos),**kw)


def track(node,channel,a,b,start=.15,end=.8):
    first = not any(t['channel']==channel for t in node.get('tracks', []))
    node.setdefault('tracks',[]).append(dict(channel=channel,**{'from':list(a),'to':list(b)},start=start,end=end))
    # The authored first state must also hold before start.
    if first:node[channel]=list(a)
    return node


def move(node,to,start=.15,end=.8):
    return track(node,'position',node.get('position',[0,0,0]),to,start,end)


def vanish(node,start=.25,end=.7):
    return track(node,'scale',[1,1,1],[.001,.001,.001],start,end)


def appear(node,start=.2,end=.65):
    return track(node,'scale',[.001,.001,.001],[1,1,1],start,end)


def obj(kind,i,pos=(0,0,0),**kw):
    """Return editable node graph; no animation is inferred from a story label."""
    c=[]
    def b(n,p,s,color='#e8b97b',**k):
        n=box(i+'-'+n,p,s,color,**k);c.append(n);return n
    def s(n,text,p,sz=(2.5,.8,.1)):
        n=sign(i+'-'+n,text,p,sz);c.append(n);return n
    if kind in ('paper','ticket','notebook','recipe','label','card'):
        b('sheet',(0,0,0),(1.9,1.4,.07),'#ffea9b' if kind!='notebook' else '#7ed5dd')
        s('writing',kw.pop('text',kind.upper()),(0,0,.05),(1.8,1.2,.1))
    elif kind == 'coin':
        c.append(dict(id=i+'-disc',shape='cylinder',size=[.6,.12,.6],rotation=[1.5708,0,0],color='#ffd54c'))
    elif kind in ('loaf','cake','plate','can','pillow','sack','basket','box'):
        if kind == 'loaf':
            b('crust',(0,.2,0),(1.65,.65,.8),'#d8943d')
            for j in (-.5,0,.5): b('slash'+str(j),(j,.55,0),(.13,.08,.65),'#ffe0a1')
        elif kind == 'cake':
            b('cake',(0,.45,0),(2,.9,1.7),'#ff94b5');b('icing',(0,.96,0),(2.1,.12,1.8),'#fff7dd')
            for j in (-.6,0,.6):b('candle'+str(j),(j,1.25,0),(.1,.5,.1),'#58c7d9')
        elif kind == 'plate':
            c.append(dict(id=i+'-disc',shape='cylinder',size=[1.5,.1,1.5],color='#f7f7ff'))
        elif kind == 'can':
            c.append(dict(id=i+'-tin',shape='cylinder',size=[.65,1,.65],position=[0,.5,0],color='#8b9de7'))
            s('hours','+1 HOUR',(0,.5,.34),(.6,.5,.1))
        elif kind == 'pillow':b('soft',(0,0,0),(1.5,.45,1),'#fff6eb')
        elif kind == 'sack':
            b('flour',(0,.7,0),(1.1,1.4,.8),'#f5dfb2');s('flour-label','FLOUR',(0,.8,.43),(1,.5,.1))
        elif kind == 'basket':
            b('bottom',(0,.1,0),(2,.2,1.3),'#a86e39')
            for x in (-.95,.95):b('rim'+str(x),(x,.6,0),(.12,1.1,1.3),'#a86e39')
            for z in (-.6,.6):b('edge'+str(z),(0,.6,z),(2,1.1,.12),'#ba884b')
        else:
            b('parcel',(0,.7,0),(2,1.4,1.6),'#b88a57')
            b('tape',(0,1.42,0),(.25,.04,1.6),'#ffdf8d')
    elif kind in ('bed','chair','desk','shelf','stairs'):
        if kind == 'bed':
            b('frame',(0,.65,0),(2.4,.3,3.5),'#8b5d40');b('mattress',(0,1,0),(2.3,.5,3.4),'#8dc6e9')
            b('pillow',(0,1.4,-1.1),(1.9,.35,.7),'#fff6eb')
            for x in (-1,1):
                for z in (-1.4,1.4):b('leg'+str((x,z)),(x,.3,z),(.22,.6,.22),'#704c33')
        elif kind == 'chair':
            b('seat',(0,1.3,0),(1.5,.2,1.5),'#d28d45');b('back',(0,2,-.7),(1.5,1.4,.18),'#d28d45')
            for x in (-.6,.6):
                for z in (-.6,.6):b('leg'+str((x,z)),(x,.6,z),(.15,1.2,.15),'#7e5639')
        elif kind == 'desk':
            b('top',(0,2.2,0),(4,.25,1.7),'#be8756')
            for x in (-1.7,1.7):b('leg'+str(x),(x,1.1,0),(.22,2.2,1.5),'#795639')
        elif kind == 'shelf':
            for y in (.7,2,3.3):b('plank'+str(y),(0,y,0),(4.5,.15,1),'#ab7644')
            for x in (-2.2,2.2):b('post'+str(x),(x,1.7,0),(.15,3.5,1),'#ab7644')
        else:
            for j in range(6):b('step'+str(j),(0,.2+j*.4,-j*.6),(2.6,.4,.65),'#9baebc')
    elif kind in ('room','garage','council'):
        b('floor',(0,-.12,0),(5,.25,4),'#d4b28b')
        for x in (-2.4,2.4):b('column'+str(x),(x,2,-1.7),(.2,4,.2),'#7ba8d4')
        b('rear',(0,2,-1.9),(5,4,.15),'#9ccdd8');b('roof',(0,4.1,0),(5,.18,4),'#e0a085')
        if kind=='room':c.append(obj('bed',i+'-bed',(0,0,0)))
        if kind=='council':
            for x in (-1.5,1.5):c.append(obj('chair',i+'-chair'+str(x),(x,0,0)))
    elif kind == 'car':
        b('body',(0,1,0),(3.5,1,2),'#e96746');b('cab',(0,1.8,-.1),(1.9,.8,1.8),'#88d5eb')
        for x in (-1.1,1.1):
            for z in (-.9,.9):b('wheel'+str((x,z)),(x,.5,z),(.65,.75,.35),'#283649')
    elif kind in ('door','frame','elevator','oven'):
        w,h=(3.5,5.8) if kind!='oven' else (4,4)
        metal='#586c7c' if kind=='oven' else '#eee1c4'
        for x in (-w/2,w/2):b('jamb'+str(x),(x,h/2,0),(.35 if kind=='oven' else .22,h,1.4 if kind=='oven' else .35),metal)
        b('lintel',(0,h,0),(w+.3,.35 if kind=='oven' else .22,1.4 if kind=='oven' else .35),metal)
        if kind=='oven':
            b('oven-base',(0,.15,-.4),(4.4,.3,2),'#586c7c')
            # This story oven is a portal: its rear lies behind the future bakery,
            # rather than occluding the revealed actor and shelves at the mouth.
            b('oven-cavity',(0,2,-7),(4,3.6,.1),'#172d43')
            for x in (-1.4,1.4):b('oven-knob'+str(x),(x,4,.82),(.3,.3,.25),'#f2734d')
        if kind=='elevator':
            for side in (-1,1):b('leaf'+str(side),(side*w/4,h/2,.08),(w/2,h-.2,.18),'#b3c9d5')
        elif kind!='frame':
            hinge=group(i+'-hinge',[box(i+'-leaf',(w/2,h/2,0),(w-.2,h-.2,.2),'#7e94a5' if kind=='oven' else '#b07549'),box(i+'-handle',(w-.5,h*.45,.2),(.16,.6,.25),'#ffd665')],(-w/2,0,.1))
            if kind=='oven':
                hinge['children'].append(box(i+'-oven-window',(w/2,h/2,.15),(w*.65,h*.55,.08),'#172d43'))
            if kind=='door':
                for x in (w*.35,w*.65):hinge['children'].append(box(i+'-eye'+str(x),(x,h*.7,.15),(.17,.28,.08),'#182c43'))
            c.append(hinge)
    elif kind == 'machine':
        b('body',(0,2.8,0),(3.6,5.6,1.8),'#627ccb')
        b('screen',(0,3.9,.96),(2.6,1.5,.08),'#15334d');s('screen-text',kw.pop('text','SLEEP LOANS'),(0,3.9,1.02),(2.5,1.2,.1))
        b('slot',(0,1.7,.96),(2.5,.8,.09),'#172033');b('light',(1.1,5.1,1),(.4,.4,.12),kw.pop('light','#ff4f54'))
        b('hatch',(0,.65,1),(2.7,1.2,.15),'#8eaae1')
        b('cable',(2,.08,0),(2.5,.12,.15),'#26364a')
    elif kind == 'signal':
        b('post',(0,2.5,0),(.18,5,.18),'#516a7c');b('head',(0,5.3,0),(1,2.7,.6),'#24394e')
        for j,color in enumerate(('#ef4444','#facc15','#4ade80')):
            c.append(dict(id=i+'-lamp'+str(j),shape='cylinder',size=[.6,.1,.6],position=[0,6.1-j*.8,.36],rotation=[1.5708,0,0],color=color if kw.get('green',False)==(j==2) and j!=1 else '#3a4a54'))
    elif kind == 'gate':
        b('post',(0,1.5,0),(.3,3,.3),'#e4cf9a')
        c.append(group(i+'-hinge',[box(i+'-bar',(1.5,0,0),(3,.22,.3),'#f0b24e')],(0,2.2,0)))
    elif kind == 'microphone':
        b('stand',(0,1.7,0),(.1,3.4,.12),'#28384d');b('mic',(0,3.5,.1),(.55,.3,.6),'#172033')
    elif kind == 'cart':
        b('tray',(0,.75,0),(3,.2,2),'#e7b257');b('handle',(0,2,-1),(.2,2.5,.2),'#597185')
        for x in (-1.2,1.2):
            for z in (-.8,.8):b('wheel'+str((x,z)),(x,.35,z),(.4,.6,.4),'#304458')
    elif kind == 'umbrella':
        b('shaft',(0,1.5,0),(.08,3,.08),'#728593')
        b('canopy',(0,3,0),(4,.3,3.5),'#ffbe48')
        for x in (-1.6,1.6):b('rim'+str(x),(x,2.8,0),(.5,.5,3.3),'#f8944b')
    elif kind == 'town':
        b('base',(0,.1,0),(7,.2,5),'#71c9aa')
        for j,(x,z,h) in enumerate(((-2,-1,2),(0,-1,3),(2,-1,2.4),(-2,1,1.6),(2,1,2))):
            b('building'+str(j),(x,h/2+.2,z),(1.4,h,1.5),['#ef9b7c','#8bbce2','#e7ca7f'][j%3])
            b('window'+str(j),(x,h*.65,z+.77),(.7,.6,.05),'#e8f7ff')
    elif kind == 'bus':
        b('body',(0,1.6,0),(7,2.7,2.6),'#f5bf46')
        for x in (-2,-.7,.7,2):b('window'+str(x),(x,2.4,1.33),(1,1,.05),'#ace5f1')
        for x in (-2.2,2.2):b('wheel'+str(x),(x,.5,1.3),(.9,.9,.35),'#263448')
    elif kind in ('hat','boat'):
        if kind=='hat':
            b('fold-brim',(0,0,0),(1.9,.16,1),'#ffecaa')
            c.append(dict(id=i+'-triangular-fold',shape='wedge',position=[0,.08,0],size=[1.8,.9,.85],color='#ffecaa'))
            b('crease',(0,.45,.44),(.025,.65,.025),'#d1b66b')
        else:
            b('hull',(0,.15,0),(1.8,.35,.8),'#ffecaa')
            c.append(dict(id=i+'-paper-sail',shape='wedge',position=[0,.3,0],size=[1.15,.8,.12],color='#fff0bc'))
            for x in (-.8,.8):b('point'+str(x),(x,.3,0),(.45,.12,.8),'#f5d88c',rotation=[0,0,.5 if x<0 else -.5])
    elif kind=='curtain':
        for x in (-2,2):b('panel'+str(x),(x,3.5,0),(4,7,.25),'#ad3963')
    else:
        raise ValueError(kind)
    root=group(i,c,pos,**{k:v for k,v in kw.items() if k in ('scale','rotation','rattle','tracks')})
    return root


def child(node, suffix):
    for c in node.get('children',[]):
        if c['id'].endswith(suffix):return c
    raise KeyError((node['id'],suffix))


def opened(node,amount=1,start=.12,end=.65):
    hinge=child(node,'-hinge')
    track(hinge,'rotation',[0,0,0],[0,-1.5*amount,0],start,end)
    return node


def closed(node,start=.5,end=.95):
    track(child(node,'-hinge'),'rotation',[0,-1.5,0],[0,0,0],start,end)
    return node


def slide_elevator(node,closing=False):
    for side in (-1,1):
        leaf=child(node,'-leaf'+str(side));a=leaf['position'][:];b=[a[0]+side*1.9,a[1],a[2]]
        track(leaf,'position',b if closing else a,a if closing else b)
    return node


def gate_open(node,angle=-1.5):
    track(child(node,'-hinge'),'rotation',[0,0,0],[0,0,angle]);return node


def scene_ground(theme):
    palettes={'elevator':'#d9d1c3','bread':'#e7c9a4','sleep':'#b2c8d6','truth':'#899eae','door':'#c9d9b5','rain':'#87b9c8','robot':'#b6b5ce'}
    return [box('ground',(0,-.17,0),(36,.3,32),palettes[theme]),
            box('rear-left',(-7,3.5,-6),(5,7,1.2),'#a7cbd9'),box('rear-right',(7,3.5,-6),(5,7,1.2),'#e8ba8c')]
