"""Explicit shadow jobs and consequences for the replacement episode (Blender only)."""
import math


def build_shadow_prop(f, p, col, rot, xyz):
    kind = p['type']
    pos = p.get('position', [0, 0, 0])
    g = f.empty(kind, pos, None, col)
    if kind == 'shadow_floor':
        w,l=p.get('width',3),p.get('length',4)
        f.box('flat-shadow-body',[w*.5,.025,l*.5],'#172033',(0,.025,0),g,col,cast=False,unlit=True,bevel=0)
        f.cylinder('flat-shadow-head',w*.2,w*.2,.025,'#172033',(0,.025,-l*.37),g,col,18,cast=False,unlit=True)
        for side in (-1,1):
            f.box('flat-shadow-leg',[w*.19,.025,l*.37],'#172033',(side*w*.14,.025,l*.36),g,col,cast=False,unlit=True,bevel=0)
            f.box('flat-shadow-arm',[w*.20,.025,l*.40],'#172033',(side*w*.35,.025,-l*.02),g,col,cast=False,unlit=True,bevel=0)
        return [dict(kind='shadow_spread', obj=g, base_scale=tuple(g.scale), grow=p.get('grow', False))]
    if kind == 'shadow_worksite':
        job = p['job']
        if job == 'plaza':
            f.box('town-square', [32, .18, 32], '#ead6b5', (0, -.12, 0), g, col)
            for i, x in enumerate((-9, -5, 5, 9)):
                f.box('pastel-facade', [3.8, 8, 2], ['#ee9a83','#80c6c7','#f3c66b','#9daddb'][i], (x, 4, -6), g, col)
                for y in (2, 5):
                    f.box('window', [1.8, 1.7, .1], '#d9f3f6', (x, y, -4.94), g, col)
                f.box('roof', [4.1, .35, 2.3], '#e77758', (x, 8.1, -6), g, col)
            return []
        if job == 'repair':
            f.box('road', [13, .10, 6], '#8294a6', (0, .04, 0), g, col)
            hole = f.cylinder('pothole', 1.1, 1.1, .05, '#172033', (1.9, .12, 1.4), g, col, 18)
            patch = f.cylinder('asphalt-patch', 1.05, 1.05, .07, '#b4c2ce', (1.9, .15, 1.4), g, col, 18)
            for x in (-3, 3):
                f.cylinder('cone', .05, .28, .8, '#ff7b22', (x, .5, 1), g, col, 6)
                f.box('cone-base', [.7, .1, .7], '#f8fafc', (x, .14, 1), g, col)
            return [dict(kind='shadow_patch', obj=patch, done=p.get('done', False), waiting=p.get('waiting', False))]
        if job == 'bakery':
            f.box('kneading-table', [3.1, .18, 1.7], '#bc7f48', (0, 2.2, 1), g, col)
            for x in (-1.2, 1.2):
                for z in (.4, 1.6):
                    f.box('table-leg', [.16, 2.1, .16], '#6e4931', (x, 1.1, z), g, col)
            dough = f.mesh_obj('dough', f.assets.meshes['sphere'], f.assets.get_std_mat('#ffe2a1'),
                              (0, 2.43, 1), (1.2, .55, .65), g, col)
            for i in range(3):
                f.mesh_obj('finished-loaf', f.assets.meshes['sphere'], f.assets.get_std_mat('#d58b35'),
                           (-3.0, 1.7+i*.28, -.5), (1.0, .55, .40), g, col)
            return [dict(kind='shadow_dough', obj=dough)]
        if job in ('speech', 'tickets', 'office'):
            if job == 'speech':
                f.box('podium', [2.2, 2.7, 1], '#456ba6', (0, 1.35, 1), g, col)
                f.box('podium-top', [2.5, .2, 1.4], '#f1d78d', (0, 2.8, 1), g, col)
                f.cylinder('microphone-stand', .045, .045, .6, '#1e293b', (.65, 3.2, 1), g, col)
                f.mesh_obj('mic', f.assets.meshes['sphere'], f.assets.get_std_mat('#172033'),
                           (.65, 3.55, 1), (.18, .18, .24), g, col)
            else:
                f.box('desk', [3.7, .2, 1.8], '#995d38', (0, 2.2, 1), g, col)
                for x in (-1.6, 1.6):
                    f.box('desk-leg', [.2, 2.1, .3], '#63432b', (x, 1.1, 1), g, col)
                for i in range(5):
                    f.box('parking-ticket', [.85, .035, .7], '#fff2a0', (-.5+i*.12, 2.33+i*.04, 1), g, col)
                stamp = f.box('red-approval-stamp', [.5, .13, .45], '#ef4444', (.4, 2.65, 1), g, col)
                if job == 'tickets':
                    return [dict(kind='shadow_stamp', obj=stamp)]
            return []
        if job == 'library':
            f.box('library-wall', [11, 8, .6], '#ffd189', (0, 4, -3), g, col)
            f.box('open-library-door', [3.5, 5.7, .65], '#253344', (0, 2.85, -2.62), g, col)
            for x in (-3.5, 3.5):
                f.box('bookcase', [2.4, 4.6, .7], '#855939', (x, 2.3, -2.1), g, col)
                for i in range(7):
                    for y in (1.1, 2.4, 3.7):
                        f.box('book', [.22, .9, .5], ['#e75e58','#56a9a0','#f3d568'][i%3],
                              (x-.9+i*.3, y, -1.7), g, col)
            return []
        return []

    # A deliberately thin, dark, articulated silhouette with white eyes.
    scale = float(p.get('scale', 1))
    g.scale = (scale, scale, scale)
    black = f.assets.get_std_mat('#131b2c', unlit=True)
    f.box('shadow-torso', [1.4, 1.9, .22], black, (0, 2.8, 0), g, col)
    head = f.box('shadow-head', [1.3, 1.3, .24], black, (0, 4.4, 0), g, col)
    for x in (-.25, .25):
        f.box('shadow-eye', [.14, .19, .04], '#d7faff', (x, 4.48, .15), g, col, unlit=True, cast=False)
    arms, legs = [], []
    for side in (-1, 1):
        arm = f.empty('shadow-arm', (side*.9, 3.6, 0), g, col)
        f.box('shadow-arm-shape', [.42, 1.65, .22], black, (0, -.825, 0), arm, col)
        arms.append(arm)
        leg = f.empty('shadow-leg', (side*.38, 1.85, 0), g, col)
        f.box('shadow-leg-shape', [.52, 1.8, .23], black, (0, -.9, 0), leg, col)
        f.box('shadow-foot', [.62, .18, .5], black, (0, -1.72, .14), leg, col)
        legs.append(leg)
    job = p.get('job', 'idle')
    if p.get('hat') == 'hardhat':
        f.box('hardhat', [1.5, .4, .7], '#ffc92e', (0, 5.12, .02), g, col)
        f.box('hardhat-brim', [1.8, .12, .9], '#ffdf64', (0, 4.94, .1), g, col)
    if p.get('hat') == 'mayor':
        f.box('mayor-hat', [1.35, .8, .7], '#172033', (0, 5.3, 0), g, col)
        f.box('mayor-brim', [1.9, .13, 1], '#f6c747', (0, 4.94, .05), g, col)
        f.box('mayor-sash', [1.35, .25, .04], '#f6c747', (0, 2.95, .14), g, col)
    if job == 'repair':
        f.box('hammer-handle', [.14, 2.5, .18], '#b78548', (0, -2.1, .2), arms[1], col)
        f.box('hammer-head', [.85, .35, .48], '#b9c5d1', (0, -3.4, .2), arms[1], col)
    if job == 'sign':
        f.box('signing-pen', [.07, .65, .07], '#24c5ee', (0, -1.75, .2), arms[1], col)
    if p.get('bikeOnly'):
        def hide(obj):
            obj.hide_render=True
            for child in obj.children: hide(child)
        for child in list(g.children): hide(child)
    wheels = []
    if job == 'cycle':
        # Bicycle in the silhouette's plane: wheel rotations and leg motion are visible.
        for x in (-1.25, 1.25):
            w = f.empty('bicycle-wheel', (x, .8, .1), g, col)
            for rad, depth, color in ((.8,.17,'#111827'),(.64,.19,'#a7c9ce'),(.12,.23,'#facc15')):
                disk=f.cylinder('bike-wheel',rad,rad,depth,color,(0,0,0),w,col,20)
                rot(disk, math.pi/2, 0, 0)
            f.box('spoke', [1.35,.07,.22], '#f8fafc', (0,0,.14), w,col)
            wheels.append(w)
        f.box('bicycle-frame', [2.8,.16,.24], '#38bdf8', (0,1.35,.2),g,col)
        f.box('seat-stem', [.13,1.1,.18], '#38bdf8', (-.3,1.8,.2),g,col)
        f.box('bicycle-seat', [.9,.17,.42], '#172033', (-.3,2.25,.2),g,col)
        f.box('handlebar-stem', [.15,1.8,.16], '#38bdf8', (1.2,1.65,.2),g,col)
        f.box('handlebars', [.75,.13,.25], '#172033', (1.1,2.5,.2),g,col)
    return [dict(kind='shadow_worker', obj=g, arms=arms, legs=legs, wheels=wheels, job=job,
                 pos=pos, motion=p.get('motion'), scale=scale)]


def animate_shadow_prop(a, t, rot, xyz):
    k=a['kind']
    if k == 'shadow_patch':
        v=.001 if a['waiting'] else 1 if a['done'] else min(1, max(.01,(t-.3)/1.2))
        a['obj'].scale=(v,v,.07)
    elif k == 'shadow_dough':
        a['obj'].scale=(1.15+.18*math.sin(t*7), .6, .5-.10*math.sin(t*7))
    elif k == 'shadow_stamp':
        a['obj'].location=xyz(.4,2.6+.35*abs(math.sin(t*7)),1)
    elif k == 'shadow_spread':
        s=.15+min(1,t/1.8)*.85 if a['grow'] else 1
        a['obj'].scale=tuple(a['base_scale'][i]*(s if i<2 else 1) for i in range(3))
    elif k == 'shadow_worker':
        job=a['job']; wave=math.sin(t*7)
        left,right=a['arms']
        if job == 'repair':
            rot(right,.38+.35*wave,0,.02)
            rot(left,.4,0,-.15)
        elif job == 'knead':
            rot(left,.65+wave*.12,0,.3)
            rot(right,.65-wave*.12,0,-.3)
        elif job == 'cycle':
            for i,leg in enumerate(a['legs']): rot(leg,.7*math.sin(t*8+i*math.pi),0,0)
            for wheel in a['wheels']: rot(wheel,0,0,-t*4)
            rot(left,.65,0,-.2); rot(right,.65,0,.2)
        elif job == 'point':
            rot(left,.1,0,-1.35)
            rot(right,.1,0,.1)
        elif job == 'speech':
            rot(right,.6,0,-.4-.25*wave)
        elif job == 'sign':
            rot(right,.65+.08*wave,0,.15)
            rot(left,-.4,0,-.1)
        elif job == 'walk':
            for i,leg in enumerate(a['legs']): rot(leg,.5*math.sin(t*6+i*math.pi),0,0)
        if a['motion']:
            m=a['motion']; q=max(0,min(1,t/m['seconds'])); q=q*q*(3-2*q)
            a['obj'].location=xyz(*[m['from'][i]+(m['to'][i]-m['from'][i])*q for i in range(3)])
