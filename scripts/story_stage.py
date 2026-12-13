"""Explicit scene objects with deterministic transform tracks, in Three Y-up coordinates.

Tracks act on empty parents so scaling never destroys mesh dimensions. Each node
has a stable id for the storyboard's action/consequence evidence. No random motion.
"""
import math


def build_stage(f, prop, col, rot, xyz):
    animations = []

    def node(d, parent=None):
        g = f.empty(d['id'], d.get('position', [0, 0, 0]), parent, col)
        scale = d.get('scale', [1, 1, 1])
        if isinstance(scale, (float, int)):
            scale = [scale] * 3
        g.scale = (scale[0], scale[2], scale[1])
        rot(g, *d.get('rotation', [0, 0, 0]))
        shape = d.get('shape', 'group')
        # Time-arc boards used a plain blue box for the tracked clock/calendar
        # props. At phone size that hid the causal object behind a generic
        # rectangle. Give those authored nodes a stable, readable face while
        # preserving their existing transforms and tracks.
        if d.get('id', '').startswith('clock-face-'):
            shape = 'sign'
            d = dict(d, text=d.get('text', 'TOMORROW FIRST'), subtext=d.get('subtext', ''),
                     bg=d.get('bg', '#234766'), border=d.get('border', '#ffe29b'))
        elif d.get('id', '').startswith('calendar-'):
            shape = 'sign'
            d = dict(d, text=d.get('text', 'TOMORROW FIRST'), subtext=d.get('subtext', ''),
                     bg=d.get('bg', '#234766'), border=d.get('border', '#ffe29b'))
        color = d.get('color', '#e8b97b')
        size = d.get('size', [1, 1, 1])
        if shape == 'box':
            f.box(d['id']+'-mesh', size, color, (0, 0, 0), g, col,alpha=d.get('alpha',1))
        elif shape == 'cylinder':
            f.cylinder(d['id']+'-mesh', size[0]/2, size[0]/2, size[1], color, (0,0,0), g, col, 16)
        elif shape == 'sign':
            # Reuse the renderer's known-good sign primitive so stage labels
            # remain readable from the active camera at phone resolution.
            if d.get('image_path'):
                f.box(d['id']+'-back', [size[0],size[1],.08], '#172033', (0,0,-.06),g,col)
                material=f.assets.get_tex_mat(d['image_path'],transparent=False,unlit=True)
                f.plane(d['id']+'-text',size[0],size[1],material,(0,0,0),g,col)
            else:
                f.sign_board(d['id']+'-sign', size[0], size[1], .08,
                             d.get('text',''), d.get('subtext',''),
                             d.get('bg','#234766'), d.get('border','#ffe29b'),
                             (0,0,0), g, col)
        elif shape == 'wedge':
            import bpy
            w,h,depth=size
            verts=[xyz(x,y,z) for z in (-depth/2,depth/2) for x,y in ((-w/2,0),(w/2,0),(0,h))]
            mesh=bpy.data.meshes.new(d['id']+'-folded-mesh')
            mesh.from_pydata(verts,[],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)])
            mesh.update()
            f.mesh_obj(d['id']+'-mesh',mesh,f.assets.get_std_mat(color),(0,0,0),(1,1,1),g,col)
        elif shape != 'group':
            raise ValueError('Unsupported story shape: '+shape)
        animations.append(dict(kind='stage_node', obj=g, spec=d, seconds=prop['_scene_duration']))
        for child in d.get('children', []):
            node(child, g)
    for d in prop['nodes']:
        node(d)
    return animations


def animate_stage(a, t, rot, xyz):
    d, obj = a['spec'], a['obj']
    # Static nodes already have their local transforms from build_stage. Touching
    # them every frame needlessly invalidates EEVEE's geometry/shadow caches.
    if not d.get('tracks') and not d.get('rattle') and 'visible' not in d:
        return
    u = max(0, min(1, t/max(.001,a['seconds'])))
    values = dict(position=d.get('position',[0,0,0]),rotation=d.get('rotation',[0,0,0]),scale=d.get('scale',[1,1,1]))
    if isinstance(values['scale'], (float,int)):
        values['scale']=[values['scale']]*3
    for tr in d.get('tracks', []):
        if u < tr.get('start',0):
            continue
        v = min(1,(u-tr.get('start',0))/max(.001,tr.get('end',1)-tr.get('start',0)))
        if tr.get('ease','smooth') == 'smooth':
            v=v*v*(3-2*v)
        values[tr['channel']]=[x+(y-x)*v for x,y in zip(tr['from'],tr['to'])]
    if d.get('rattle'):
        values['rotation']=list(values['rotation'])
        values['rotation'][1] += math.sin(t*28)*.04
    obj.location=xyz(*values['position'])
    s=values['scale'];obj.scale=(s[0],s[2],s[1])
    rot(obj,*values['rotation'])
    visible = d.get('visible', [0, 1.01])
    hidden = not visible[0] <= u <= visible[1]
    # Hide meshes only: nested node visibility remains independently authored.
    for child in obj.children:
        if child.type == 'MESH':
            child.hide_render=hidden
