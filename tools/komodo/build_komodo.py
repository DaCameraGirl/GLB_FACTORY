"""Original Komodo dragon for GLB Factory. Blender 5.1 background script."""
import bpy
import math
import random
from pathlib import Path
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public" / "creatures" / "komodo"
OUT.mkdir(parents=True, exist_ok=True)
random.seed(73021)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)


def material(name, color, roughness=.8, metallic=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = roughness
    bs.inputs['Metallic'].default_value = metallic
    return m


skin = material('Olive charcoal keratin scales', (.30, .29, .22), .82)
nodes = skin.node_tree.nodes
links = skin.node_tree.links
bs = nodes.get('Principled BSDF')
texdir = OUT
color = nodes.new('ShaderNodeTexImage')
color.image = bpy.data.images.load(str(texdir / 'komodo_scales_base.png'))
color.label = 'Original staggered scale albedo'
links.new(color.outputs['Color'], bs.inputs['Base Color'])
normal = nodes.new('ShaderNodeTexImage')
normal.image = bpy.data.images.load(str(texdir / 'komodo_scales_normal.png'))
normal.image.colorspace_settings.name = 'Non-Color'
nmap = nodes.new('ShaderNodeNormalMap')
nmap.inputs['Strength'].default_value = .45
links.new(normal.outputs['Color'], nmap.inputs['Color'])
links.new(nmap.outputs['Normal'], bs.inputs['Normal'])
rough = nodes.new('ShaderNodeTexImage')
rough.image = bpy.data.images.load(str(texdir / 'komodo_scales_roughness.png'))
rough.image.colorspace_settings.name = 'Non-Color'
links.new(rough.outputs['Color'], bs.inputs['Roughness'])
belly = material('Warm gray ventral scutes', (.47, .43, .33), .87)
mouth = material('Deep rose oral tissue', (.31, .085, .075), .65)
tongue_mat = material('Fleshy rose forked tongue', (.58, .16, .19), .46)
tooth = material('Aged ivory enamel', (.76, .69, .51), .39)
claw = material('Dark horn claws', (.105, .086, .063), .51)
eye_iris = material('Amber iris', (.31, .18, .055), .27)
eye_black = material('Vertical black pupil', (.011, .009, .006), .16)
eye_gloss = material('Transparent cornea tint', (.045, .033, .018), .05)
osteoderm = material('Raised osteoderms', (.15, .16, .12), .93)


def mesh_obj(name, verts, faces, uv=None, mat=skin):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    if uv:
        layer = me.uv_layers.new(name='Scale UV')
        for poly in me.polygons:
            for li in poly.loop_indices:
                layer.data[li].uv = uv[me.loops[li].vertex_index]
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


def axial_loft(name, stations, rings=32, tiles=1, mat=skin):
    """Continuous transverse anatomy with UVs; x increases toward the tail."""
    verts, faces, uv = [], [], []
    for i, (x, z, ry, rz) in enumerate(stations):
        for j in range(rings + 1):
            a = j / rings * math.tau
            bumpy = 1 + .008 * math.sin(11 * a + 3.7 * x) + .005 * math.sin(23 * a - 7 * x)
            verts.append((x, math.cos(a) * ry * bumpy, z + math.sin(a) * rz * bumpy))
            uv.append((i / (len(stations)-1) * tiles, j / rings * 2.0))
    for i in range(len(stations)-1):
        for j in range(rings):
            a = i*(rings+1)+j
            b = (i+1)*(rings+1)+j
            faces.append((a, a+1, b+1, b))
    faces.append(tuple(reversed(tuple(range(rings)))))
    start = (len(stations)-1)*(rings+1)
    faces.append(tuple(start+j for j in range(rings)))
    return mesh_obj(name, verts, faces, uv, mat)


def samples(keys, n):
    out = []
    for i in range(n):
        f = i/(n-1)*(len(keys)-1)
        k = min(int(f),len(keys)-2)
        t = f-k
        # Cubic smooth interpolation limits visible station edges.
        t = t*t*(3-2*t)
        out.append(tuple(keys[k][c]*(1-t)+keys[k+1][c]*t for c in range(4)))
    return out


body_keys = [
    (-2.18,.93,.29,.26),(-1.94,.92,.33,.30),(-1.62,.89,.39,.35),
    (-1.20,.86,.48,.39),(-.72,.87,.59,.45),(-.18,.87,.64,.48),
    (.34,.87,.62,.45),(.82,.88,.55,.40),(1.24,.86,.43,.33),
    (1.53,.82,.35,.29),(1.92,.76,.28,.24),(2.35,.68,.21,.19),
    (2.78,.58,.15,.14),(3.26,.46,.10,.09),(3.78,.34,.055,.052),
    (4.22,.27,.011,.013),
]
body = axial_loft('Continuous barrel, neck and tapered tail', samples(body_keys, 105), 48, 8)

head_keys = [
    (-3.43,.89,.025,.035),(-3.23,.89,.20,.12),(-3.00,.91,.33,.18),
    (-2.72,.94,.43,.22),(-2.47,.96,.48,.26),(-2.24,.95,.40,.27),
    (-1.96,.93,.31,.26),
]
head = axial_loft('Wedge shaped Komodo skull and snout',samples(head_keys,48),40,2.6)
jaw_keys = [
    (-3.29,.736,.018,.026),(-3.12,.734,.21,.055),(-2.88,.724,.32,.075),
    (-2.62,.718,.39,.085),(-2.39,.72,.39,.10),(-2.18,.76,.27,.13),
]
jaw = axial_loft('Articulated lower mandible',samples(jaw_keys,35),32,2.1)


def tube(name, points, radii, material_, sides=14, uvtiles=1):
    verts, faces, uv = [], [], []
    pts = [Vector(p) for p in points]
    for i, p in enumerate(pts):
        tangent = (pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        q = tangent.to_track_quat('Z','Y')
        for j in range(sides+1):
            a=j/sides*math.tau
            v=p+q @ Vector((math.cos(a)*radii[i], math.sin(a)*radii[i],0))
            verts.append(tuple(v)); uv.append((i/(len(pts)-1)*uvtiles,j/sides))
    for i in range(len(pts)-1):
        for j in range(sides):
            a=i*(sides+1)+j; b=(i+1)*(sides+1)+j
            faces.append((a,b,b+1,a+1))
    faces.append(tuple(reversed(range(sides))))
    last=(len(pts)-1)*(sides+1)
    faces.append(tuple(last+j for j in range(sides)))
    ob=mesh_obj(name,verts,faces,uv,material_)
    return ob


def uv_ball(name, loc, scale, mat, seg=20, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,location=loc)
    ob=bpy.context.object; ob.name=name
    ob.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth=True
    return ob


def cone_between(name, p0, p1, r0, r1, mat, vertices=10):
    vec=Vector(p1)-Vector(p0)
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=r0,radius2=r1,depth=vec.length,location=(Vector(p0)+Vector(p1))*.5)
    ob=bpy.context.object; ob.name=name
    ob.rotation_euler=vec.to_track_quat('Z','Y').to_euler()
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth=True
    return ob


leg_meshes={}
toe_objects={}
for front,xhip in [(True,-1.12),(False,1.03)]:
    for side in [-1,1]:
        tag=('Front' if front else 'Hind')+('Left' if side<0 else 'Right')
        hip=(xhip,side*(.37 if front else .40),.89)
        elbow=(xhip+(.10 if front else .27),side*(.70 if front else .73),.43)
        wrist=(xhip-(.17 if front else -.05),side*.84,.145)
        path=[]; radii=[]
        for i in range(25):
            t=i/24
            if t<.5:
                a=t*2; p=Vector(hip).lerp(Vector(elbow),a)
                p.x+=math.sin(a*math.pi)*(.08 if front else .12)
                radius=(.22 if front else .27)*(1-a)+(.16 if front else .19)*a
            else:
                a=(t-.5)*2; p=Vector(elbow).lerp(Vector(wrist),a)
                radius=(.16 if front else .19)*(1-a)+.13*a
            path.append(p); radii.append(radius)
        leg_meshes[tag]=tube(tag+' powerful bent limb',path,radii,skin,20,2)
        palm=uv_ball(tag+' broad metatarsal palm',(wrist[0]-.11,wrist[1],.10),(.25,.19,.075),skin,20,12)
        leg_meshes[tag+'Palm']=palm
        toes=[]
        for digit in range(5):
            spread=(digit-2)*.072
            y=wrist[1]+spread*side
            x=wrist[0]-.17+abs(digit-2)*.025
            reach=.27-abs(digit-2)*.025
            toe=tube(tag+f' digit {digit+1}',[(x,y,.095),(x-reach*.50,y+spread*.85,.074),(x-reach,y+spread*1.65,.050)], [.065,.051,.027],skin,12,.45)
            nail=cone_between(tag+f' curved black claw {digit+1}',(x-reach,y+spread*1.65,.054),(x-reach-.11,y+spread*1.85,.022),.029,.001,claw)
            toes.extend([toe,nail])
        toe_objects[tag]=toes

# Ventral scales are individually shaped overlapping transverse scutes.
scutes=[]
for i in range(29):
    x=-1.76+i*.105
    radius=.38 if x<-.9 else .46 if x<.65 else .33
    z=.87-radius+.015
    ob=uv_ball(f'Ventral scute {i:02d}',(x,0,z),(.073,.30 if x<1.2 else .22,.017),belly,12,8)
    scutes.append(ob)

features=[]
for side in [-1,1]:
    # Brow ridge, amber globe, vertical pupil, upper lid and nostril.
    features.append(uv_ball('Amber lateral eye',(-2.62,side*.442,1.014),(.044,.020,.040),eye_iris,16,10))
    features.append(uv_ball('Vertical slit pupil',(-2.64,side*.459,1.015),(.009,.007,.030),eye_black,12,8))
    features.append(uv_ball('Upper eyelid',(-2.61,side*.437,1.055),(.071,.023,.015),skin,16,10))
    features.append(uv_ball('External nostril',(-3.21,side*.185,.962),(.026,.008,.016),eye_black,12,8))
    features.append(uv_ball('Ear opening',(-2.18,side*.341,1.01),(.037,.008,.057),eye_black,12,8))
    for i in range(8):
        x=-3.08+i*.077
        y=side*(.255+(.16*min(i/5,1)))
        features.append(cone_between('Recurved maxillary tooth',(x,y,.783),(x-.014,y,.75),.010,.001,tooth,8))
        features.append(cone_between('Mandibular tooth',(x,y,.758),(x-.01,y,.785),.009,.001,tooth,8))

# Flattened forked tongue rests within the mouth at neutral pose.
tongues=[]
tongues.append(tube('Long bifid tongue stem',[(-2.68,0,.765),(-2.98,0,.77),(-3.25,0,.775),(-3.48,0,.775)], [.045,.046,.032,.018],tongue_mat,12))
for s in [-1,1]:
    tongues.append(tube('Forked tongue tip',[(-3.45,0,.775),(-3.56,s*.045,.777),(-3.68,s*.13,.785)], [.023,.017,.002],tongue_mat,9))

# Low-profile osteoderms and beadlike nuchal scales break up the silhouette.
bumps=[]
for row in range(5):
    y=(row-2)*.19
    for i in range(22):
        x=-1.63+i*.125+(row%2)*.06
        if x>1.20: continue
        ry=.56 if -.9<x<.7 else .41
        zz=.87+.44*math.sqrt(max(0,1-(y/max(ry,.01))**2))
        rr=.033+random.random()*.028
        bumps.append(uv_ball('Irregular osteoderm',(x,y,zz-.014),(rr*1.1,rr*.8,rr*.32),osteoderm,8,5))

# Voxel-fuse the torso, skull, shoulders, hips and feet into one continuous hide.
# This avoids the disconnected assembly visible in the first inspection render.
skin_parts=[body,head,*leg_meshes.values(),*[ob for toes in toe_objects.values() for ob in toes if 'digit' in ob.name]]
claw_objects={tag:[ob for ob in toes if 'claw' in ob.name] for tag,toes in toe_objects.items()}
bpy.ops.object.select_all(action='DESELECT')
for ob in skin_parts: ob.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.object.join()
body.name='Continuous sculpted hide, skull, limbs and toes'
body.data.remesh_voxel_size=.025
bpy.ops.object.voxel_remesh()
smooth=body.modifiers.new('Organic surface smoothing','SMOOTH')
smooth.factor=1.0; smooth.iterations=3
bpy.context.view_layer.objects.active=body
bpy.ops.object.modifier_apply(modifier=smooth.name)
body.data.materials.clear(); body.data.materials.append(skin)
for p in body.data.polygons: p.use_smooth=True
for v in body.data.vertices:
    x,y,z=v.co
    a=noise.noise(v.co*13.0)*.005+noise.noise(v.co*32.0)*.0025
    if -1.85<x<-1.2:
        theta=math.atan2(z-.87,y)
        for fold in (-1.68,-1.49,-1.31):
            a+=.012*math.exp(-((x-fold-.045*math.cos(theta))/.036)**2)
    v.co+=v.normal*a
    if x>1.25:
        v.co.y+=.065*(x-1.25)*math.sin((x-1.25)*1.4)
body.data.update()
uv_layer=body.data.uv_layers.new(name='Scale UV')
for poly in body.data.polygons:
    for li in poly.loop_indices:
        v=body.data.vertices[body.data.loops[li].vertex_index].co
        u=(v.x+3.4)*.43
        theta=math.atan2(v.z-.87,v.y)
        vv=(theta/math.tau+0.5)*2.0
        uv_layer.data[li].uv=(u,vv)

# Armature: continuous hide deforms from vertebral, tail and limb controls.
arm_data=bpy.data.armatures.new('Komodo production skeleton')
arm=bpy.data.objects.new('Komodo_Rig',arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')


def bone(name,p0,p1,parent=None):
    b=arm_data.edit_bones.new(name)
    b.head=p0; b.tail=p1
    if parent: b.parent=arm_data.edit_bones[parent]
    return b


bone('Body',(-1.65,0,.87),(1.25,0,.87))
bone('Neck',(-1.55,0,.9),(-2.27,0,.97),'Body')
bone('Head',(-2.27,0,.97),(-3.18,0,.94),'Neck')
bone('Jaw',(-2.18,0,.77),(-3.16,0,.74),'Head')
bone('Tongue',(-2.72,0,.77),(-3.48,0,.77),'Jaw')
bone('Tail_01',(1.20,0,.85),(2.18,0,.72),'Body')
bone('Tail_02',(2.18,0,.72),(3.15,0,.49),'Tail_01')
bone('Tail_03',(3.15,0,.49),(4.22,0,.27),'Tail_02')
for front,xhip in [(True,-1.12),(False,1.03)]:
    for side in [-1,1]:
        tag=('Front' if front else 'Hind')+('Left' if side<0 else 'Right')
        hip=(xhip,side*(.37 if front else .4),.89)
        elbow=(xhip+(.10 if front else .27),side*(.70 if front else .73),.43)
        wrist=(xhip-(.17 if front else -.05),side*.84,.145)
        bone(tag+'_Upper',hip,elbow,'Body')
        bone(tag+'_Lower',elbow,wrist,tag+'_Upper')
bpy.ops.object.mode_set(mode='OBJECT')
arm.select_set(False)


def bind(ob,weights):
    for name,indices in weights.items():
        if not indices: continue
        vg=ob.vertex_groups.new(name=name)
        for idx,w in indices:
            vg.add([idx],w,'REPLACE')
    mod=ob.modifiers.new('Skeletal deformation','ARMATURE')
    mod.object=arm
    ob.parent=arm


body_w={n:[] for n in ['Body','Neck','Head','Tail_01','Tail_02','Tail_03',
    'FrontLeft_Upper','FrontLeft_Lower','FrontRight_Upper','FrontRight_Lower',
    'HindLeft_Upper','HindLeft_Lower','HindRight_Upper','HindRight_Lower']}
for i,v in enumerate(body.data.vertices):
    x,y,z=v.co
    if x < -1.85:
        t=max(0,min(1,(-x-1.85)/.55));parts=[('Neck',1-t),('Head',t)]
    elif x < -1.52:
        t=(-x-1.52)/.33;parts=[('Body',1-t),('Neck',t)]
    elif x<=1.20: parts=[('Body',1)]
    elif x<2.18:
        t=(x-1.2)/.98; parts=[('Body',1-t),('Tail_01',t)]
    elif x<3.15:
        t=(x-2.18)/.97; parts=[('Tail_01',1-t),('Tail_02',t)]
    else:
        t=min(1,(x-3.15)/1.07); parts=[('Tail_02',1-t),('Tail_03',t)]
    if abs(y)>.50 and z<.78 and x<1.5:
        front=x<0
        tag=('Front' if front else 'Hind')+('Left' if y<0 else 'Right')
        limb=max(0,min(1,(abs(y)-.50)/.18))*max(0,min(1,(.84-z)/.22))
        upper=max(0,min(1,(z-.28)/.38))
        parts=[(n,w*(1-limb)) for n,w in parts]
        parts += [(tag+'_Upper',limb*upper),(tag+'_Lower',limb*(1-upper))]
    for name,w in parts:
        if w>0: body_w[name].append((i,w))
bind(body,body_w)

# Surface relief: thousands of individually varied, low-profile keratin plates
# following the fused anatomy. All plates share the underlying skin weights.
plate_mats=[material('Dark olive pebbles',(.095,.087,.060),.90),
            material('Warm mottled pebbles',(.12,.11,.079),.89),
            material('Muted ochre pebbles',(.15,.13,.095),.88)]
verts=[]; faces=[]; mat_indices=[]
plate_w={name:[] for name in body_w}
source_vertices=list(body.data.vertices)
chosen=random.sample(source_vertices,min(10000,len(source_vertices)))
for source in chosen:
    p=source.co; n=source.normal.normalized()
    if p.x>4.0 or (p.x<-3.25 and p.z<.78): continue
    tangent=Vector((1,0,0))
    tangent=(tangent-n*tangent.dot(n)).normalized()
    if tangent.length<.1: tangent=Vector((0,1,0))
    bitangent=n.cross(tangent).normalized()
    radius=.011+random.random()*.010
    base=len(verts)
    verts.append(tuple(p+n*.003))
    for corner in range(6):
        angle=corner*math.tau/6
        d=tangent*math.cos(angle)*radius*1.17+bitangent*math.sin(angle)*radius*.85
        verts.append(tuple(p+d-n*.001))
    for corner in range(6):
        faces.append((base,base+1+corner,base+1+(corner+1)%6))
        mat_indices.append(random.choices([0,1,2],[.45,.43,.12])[0])
    for g in source.groups:
        name=body.vertex_groups[g.group].name
        if name in plate_w:
            plate_w[name].extend((base+corner,g.weight) for corner in range(7))
plates=mesh_obj('Anatomical keratin scale relief',verts,faces,mat=plate_mats[0])
for m in plate_mats[1:]: plates.data.materials.append(m)
for poly,mi in zip(plates.data.polygons,mat_indices): poly.material_index=mi
bind(plates,plate_w)


def rigid(ob,bone_name): bind(ob,{bone_name:[(v.index,1.0) for v in ob.data.vertices]})


rigid(jaw,'Jaw')
for ob in tongues: rigid(ob,'Tongue')
for ob in features:
    rigid(ob,'Jaw' if ob.name.startswith('Mandibular') else 'Head')
for ob in scutes: rigid(ob,'Body')
for ob in bumps: rigid(ob,'Body')
for tag,claws in claw_objects.items():
    for nail in claws: rigid(nail,tag+'_Lower')

# Save neutral pose and create three independent, explicit action clips.
def set_rot(bone_name,xyz):
    pb=arm.pose.bones[bone_name]
    pb.rotation_mode='XYZ'
    pb.rotation_euler=xyz
    pb.keyframe_insert(data_path='rotation_euler',group=bone_name)


def set_loc(bone_name,xyz):
    pb=arm.pose.bones[bone_name]
    pb.location=xyz
    pb.keyframe_insert(data_path='location',group=bone_name)


all_bones=[b.name for b in arm.pose.bones]
def make_clip(name,frames,pose_fn):
    action=bpy.data.actions.new(name)
    arm.animation_data_create()
    arm.animation_data.action=action
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        values=pose_fn(frame)
        for bn in all_bones:
            set_rot(bn,values.get(bn,(0,0,0)))
        set_loc('Body',values.get('Body_location',(0,0,0)))
        set_loc('Tongue',values.get('Tongue_location',(0,0,0)))
    arm.animation_data.action=None
    track=arm.animation_data.nla_tracks.new()
    track.name=name
    strip=track.strips.new(name,1,action)
    strip.action_frame_start=min(frames)
    strip.action_frame_end=max(frames)
    track.mute=True
    return action


def idle(f):
    p=math.tau*(f-1)/96
    return {'Body':(0,0,.012*math.sin(p)),'Neck':(0,.022*math.sin(p+.5),0),
            'Head':(.012*math.sin(p),.028*math.sin(p*.5),0),
            'Jaw':(0,.012+.015*(.5+.5*math.sin(p)),0),
            'Tail_01':(0,.045*math.sin(p),0),
            'Tail_02':(0,.08*math.sin(p+.8),0),
            'Tail_03':(0,.13*math.sin(p+1.5),0)}


def walk(f):
    p=math.tau*(f-1)/48
    out={'Body':(0,0,.016*math.sin(p)),
         'Body_location':(0,0,.018*(1-math.cos(2*p))),
         'Neck':(0,.03*math.sin(p),0),'Head':(.018*math.sin(p),.035*math.sin(p),0),
         'Tail_01':(0,.11*math.sin(p+.4),0),'Tail_02':(0,.18*math.sin(p+1),0),
         'Tail_03':(0,.25*math.sin(p+1.5),0)}
    for front in ['Front','Hind']:
        for side,phase in [('Left',0),('Right',math.pi)]:
            tag=front+side
            offset=phase+(0 if front=='Front' else math.pi)
            stride=math.sin(p+offset)
            swing=max(0,stride)
            out[tag+'_Upper']=(.18*stride,.035*stride,.21*stride)
            out[tag+'_Lower']=(.23*swing,0,-.14*swing-.035*(1-swing))
    return out


def flick(f):
    p=(f-1)/60
    reach=max(0,math.sin(p*math.tau*2))
    return {'Jaw':(0,.065*reach,0),'Head':(0,.045*math.sin(p*math.tau),0),
            'Tongue':(0,.07*math.sin(p*math.tau*4),0),
            'Tongue_location':(-.22*reach,0,0),
            'Tail_01':(0,.04*math.sin(p*math.tau),0)}


make_clip('Komodo_Idle_Breathing',[1,13,25,37,49,61,73,85,97],idle)
make_clip('Komodo_Walk',[1,7,13,19,25,31,37,43,49],walk)
make_clip('Komodo_Tongue_Flick',[1,5,9,13,17,21,25,29,33,37,41,45,49,53,57,61],flick)
bpy.context.scene.frame_set(1)

# Export only model and rig; lights, stage, camera stay in .blend/render.
for ob in bpy.context.scene.objects: ob.select_set(False)
arm.select_set(True)
for ob in bpy.context.scene.objects:
    if ob.type=='MESH': ob.select_set(True)
bpy.context.view_layer.objects.active=arm
glb=OUT/'komodo_dragon_animated.glb'
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,
    export_animations=True,export_nla_strips=True,export_animation_mode='NLA_TRACKS',
    export_materials='EXPORT')

# Studio image from an actual rendered frame, with no backdrop included in GLB.
for ob in bpy.context.scene.objects: ob.select_set(False)
stage=material('Warm neutral stage',(.105,.115,.107),1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(.2,0,.015))
ground=bpy.context.object; ground.name='Render stage'; ground.data.materials.append(stage)
camera_data=bpy.data.cameras.new('Portrait camera')
camera=bpy.data.objects.new('Portrait camera',camera_data)
bpy.context.collection.objects.link(camera)
camera.location=(-5.2,-7.3,3.5)
target=Vector((.45,0,.75))
camera.rotation_euler=(target-Vector(camera.location)).to_track_quat('-Z','Y').to_euler()
camera_data.type='ORTHO'; camera_data.ortho_scale=7.7
bpy.context.scene.camera=camera


def area(name,location,power,size,color):
    data=bpy.data.lights.new(name,'AREA'); data.energy=power;data.shape='DISK';data.size=size;data.color=color
    ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob)
    ob.location=location
    ob.rotation_euler=(target-Vector(location)).to_track_quat('-Z','Y').to_euler()


area('Large soft key',(-4,-4,7),1100,7,(1,.88,.72))
area('Cool rim',(2,3,5),1400,5,(.63,.76,1))
area('Face bounce',(-5,2,3),350,4,(1,.95,.8))
world=bpy.data.worlds.new('Neutral studio')
bpy.context.scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.09,.1,.1,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.45
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=28
scene.cycles.use_denoising=True
scene.render.resolution_x=1200;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.render.filepath=str(OUT/'komodo_dragon_render.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'komodo_dragon.blend'))
print('EXPORTED',glb,'RENDERED',scene.render.filepath)
