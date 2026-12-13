"""Conversion-only costume attachments and authored pose curves.

No patches to the shared episode renderer or unrelated productions. Authored
curves deliberately have no idle/gesture noise: source stillness stays still.
"""
import math

def install(rb):
    original_box=rb.SceneBuilder.box
    original_cylinder=rb.SceneBuilder.cylinder
    def source_box(self,name,*args,**kwargs):
        if name.startswith('glow-'):
            args=list(args);args[1]=self.assets.get_std_mat(args[1],unlit=True,emission_strength=7) if isinstance(args[1],str) else args[1]
        return original_box(self,name,*args,**kwargs)
    def source_cylinder(self,name,*args,**kwargs):
        if name.startswith('glow-'):
            args=list(args);args[3]=self.assets.get_std_mat(args[3],unlit=True,emission_strength=7) if isinstance(args[3],str) else args[3]
        return original_cylinder(self,name,*args,**kwargs)
    rb.SceneBuilder.box=source_box;rb.SceneBuilder.cylinder=source_cylinder
    original_make=rb.SceneBuilder.make_actor
    original_animate=rb.animate_actor
    def make_actor(self,spec,col):
        actor=original_make(self,spec,col)
        if not spec.get('sourcePose'):return actor
        actor['sourceParts']=[]
        actor['sourceAims']=[]
        for obj in actor['root'].children_recursive:
            if obj.type=='MESH' and (obj.name.startswith('collar') or
                (spec.get('sourceMask') and obj.name.startswith(('face','hair','custom-cap'))) or
                (spec.get('sourceNoHair') and obj.name.startswith(('hair','custom-cap'))) or
                (spec.get('sourceHideHead') and obj.name.startswith(('head-cyl','head-box','face','hair','neck','custom-cap')))):
                obj.hide_render=True
        def attach(d,parent):
            g=self.empty(d['id'],d.get('position',[0,0,0]),parent,col)
            scale=d.get('scale',[1,1,1])
            if isinstance(scale,(int,float)):scale=[scale]*3
            g.scale=(scale[0],scale[2],scale[1])
            rb.set_three_rot(g,*d.get('rotation',[0,0,0]))
            size=d.get('size',[1,1,1]);color=d.get('color','#cccccc')
            if d.get('emission'):color=self.assets.get_std_mat(color,emission_strength=d['emission'],roughness=.3)
            if d.get('shape')=='box':self.box(d['id']+'-mesh',size,color,(0,0,0),g,col)
            elif d.get('shape')=='cylinder':self.cylinder(d['id']+'-mesh',size[0]/2,size[0]/2,size[1],color,(0,0,0),g,col,24)
            elif d.get('shape')=='star':
                import bpy
                radius=size[0]/2
                verts=[rb.t2b(0,0,0)]+[rb.t2b(math.sin(i*math.pi/5)*radius*(1 if i%2==0 else .42),math.cos(i*math.pi/5)*radius*(1 if i%2==0 else .42),0) for i in range(10)]
                mesh=bpy.data.meshes.new(d['id']);mesh.from_pydata(verts,[],[(0,i+1,(i+1)%10+1) for i in range(10)]);mesh.update()
                self.mesh_obj(d['id']+'-mesh',mesh,self.assets.get_std_mat(color),(0,0,0),(1,1,1),g,col)
            elif d.get('shape')=='sector':
                import bpy
                a0,a1=d.get('angles',[0,math.tau]);steps=48;radius=size[0]/2
                verts=[rb.t2b(0,0,0)]+[rb.t2b(math.cos(a0+(a1-a0)*i/steps)*radius,0,math.sin(a0+(a1-a0)*i/steps)*radius) for i in range(steps+1)]
                mesh=bpy.data.meshes.new(d['id']);mesh.from_pydata(verts,[],[(0,i+1,i+2) for i in range(steps)]);mesh.update()
                self.mesh_obj(d['id']+'-mesh',mesh,self.assets.get_std_mat(color),(0,0,0),(1,1,1),g,col)
            if d.get('tracks') or 'visible' in d:actor['sourceParts'].append(dict(obj=g,spec=d,seconds=spec['_scene_duration']))
            if d.get('contactAim'):actor['sourceAims'].append(dict(obj=g,parent=parent,spec=d))
            for ch in d.get('children',[]):attach(ch,g)
        for item in spec.get('costumeParts',[]):attach(item,actor[item.get('bone','root')])
        if spec.get('sourceVisibleBones'):
            allowed=set(spec['sourceVisibleBones'])
            bones={name:actor[name] for name in ['root','head','leftArm','rightArm','leftLeg','rightLeg']}
            for obj in actor['root'].children_recursive:
                if obj.type!='MESH':continue
                ancestor=obj.parent;key='root'
                while ancestor is not None:
                    found=next((name for name,bone in bones.items() if ancestor==bone),None)
                    if found:key=found;break
                    ancestor=ancestor.parent
                if key not in allowed:obj.hide_render=True
        return actor
    def animate(actor,idx,t,in_space,in_interior,env):
        s=actor['spec'];pose=s.get('sourcePose')
        if not pose:return original_animate(actor,idx,t,in_space,in_interior,env)
        u=max(0,min(1,t/max(.001,s['_scene_duration'])))
        values=dict(position=s.get('position',[0,0,0]),rootRotation=[0,s.get('rotation',0),0],
            leftArm=[0,0,0],rightArm=[0,0,0],leftLeg=[0,0,0],rightLeg=[0,0,0],head=[0,0,0])
        values.update(pose.get('base',{}))
        for channel,keys in pose.get('keys',{}).items():
            a=b=keys[0]
            if u>=keys[-1][0]:a=b=keys[-1]
            else:
                for a,b in zip(keys,keys[1:]):
                    if a[0]<=u<=b[0]:break
            v=max(0,min(1,(u-a[0])/max(.00001,b[0]-a[0])))
            v=v*v*(3-2*v)
            values[channel]=[x+(y-x)*v for x,y in zip(a[1],b[1])]
        stride=pose.get('stride')
        if stride:
            # Only explicitly marked locomotion shots receive stride motion.
            phase=(t+stride.get('offset',0))*stride.get('rate',8)
            swing=math.sin(phase)*stride.get('amplitude',.75)
            values['leftLeg'][0]+=swing;values['rightLeg'][0]-=swing
            values['leftArm'][0]-=swing*.7;values['rightArm'][0]+=swing*.7
            values['position'][1]+=abs(math.sin(phase))*.07
        actor['root'].location=rb.t2b(*values['position'])
        rb.set_three_rot(actor['root'],*values['rootRotation'])
        for name in ['leftArm','rightArm','leftLeg','rightLeg','head']:
            rb.set_three_rot(actor[name],*values[name])
        for side,target in pose.get('handTargets',{}).items():
            if isinstance(target,dict):
                keys=target['keys'];a=b=keys[0]
                if u>=keys[-1][0]:a=b=keys[-1]
                else:
                    for a,b in zip(keys,keys[1:]):
                        if a[0]<=u<=b[0]:break
                v=max(0,min(1,(u-a[0])/max(.00001,b[0]-a[0])))
                v=v*v*(3-2*v);target=[x+(y-x)*v for x,y in zip(a[1],b[1])]
            arm=actor[side+'Arm']
            world=rb.t2b_vec(target)-actor['root'].location
            local=actor['root'].rotation_euler.to_matrix().inverted()@world
            local/=float(s.get('scale',1))
            direction=local-arm.location
            arm.rotation_mode='QUATERNION';arm.rotation_quaternion=direction.to_track_quat('-Z','Y')
            arm.scale=(1,1,direction.length/1.52)
        for side,target in pose.get('footTargets',{}).items():
            leg=actor[side+'Leg']
            world=rb.t2b_vec(target)-actor['root'].location
            local=actor['root'].rotation_euler.to_matrix().inverted()@world
            local/=float(s.get('scale',1))
            direction=local-leg.location
            leg.rotation_mode='QUATERNION';leg.rotation_quaternion=direction.to_track_quat('-Z','Y')
            leg.scale=(1,1,direction.length/1.95)
        from story_stage import animate_stage
        for item in actor.get('sourceParts',[]):animate_stage(item,t,rb.set_three_rot,rb.t2b)
        from mathutils import Matrix
        for item in actor.get('sourceAims',[]):
            d=item['spec'];target=d['contactAim']['tipTarget']
            if isinstance(target,dict):
                keys=target['keys'];a=b=keys[0]
                if u>=keys[-1][0]:a=b=keys[-1]
                else:
                    for a,b in zip(keys,keys[1:]):
                        if a[0]<=u<=b[0]:break
                v=max(0,min(1,(u-a[0])/max(.00001,b[0]-a[0])));v=v*v*(3-2*v)
                target=[x+(y-x)*v for x,y in zip(a[1],b[1])]
            parent=item['parent'];parent_matrix=parent.matrix_basis.copy();ancestor=parent.parent
            while ancestor is not None:parent_matrix=ancestor.matrix_basis@parent_matrix;ancestor=ancestor.parent
            grip=parent_matrix@rb.t2b_vec(d.get('position',[0,0,0]));direction=rb.t2b_vec(target)-grip
            rotation=direction.to_track_quat('Z','Y').to_matrix().to_4x4()
            item['obj'].matrix_basis=parent_matrix.inverted()@(Matrix.Translation(grip)@rotation)
    rb.SceneBuilder.make_actor=make_actor
    rb.animate_actor=animate
