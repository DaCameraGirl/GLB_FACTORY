"""Original rigged black mamba. Run with Blender in background mode."""
import bpy, math, random
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'public'/'creatures'/'black_mamba'
OUT.mkdir(parents=True,exist_ok=True)
random.seed(211205)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)

def mat(name,color,rough=.7,metal=0,texture=False):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    if texture:
        for filename,input_name,space in [('skin_base.png','Base Color','sRGB'),('skin_roughness.png','Roughness','Non-Color')]:
            n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(OUT/filename));n.image.colorspace_settings.name=space
            m.node_tree.links.new(n.outputs['Color'],bs.inputs[input_name])
        n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(OUT/'skin_normal.png'));n.image.colorspace_settings.name='Non-Color'
        nm=m.node_tree.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.6
        m.node_tree.links.new(n.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
    return m

skin=mat('Olive charcoal imbricate scales',(.23,.25,.19),.76,texture=True)
belly=mat('Gray olive ventral scutes',(.30,.33,.27),.84)
black=mat('Black oral lining',(.015,.014,.018),.48)
gum=mat('Dark plum gums',(.075,.026,.038),.48)
eye=mat('Glossy dark mamba eye',(.018,.012,.009),.1)
iris=mat('Bronze eye ring',(.34,.22,.08),.42)
tongue=mat('Forked dark tongue',(.13,.043,.06),.46)

def mesh(name,verts,faces,material,uv=None):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob);data.materials.append(material)
    if uv:
        layer=data.uv_layers.new(name='Skin UV')
        for poly in data.polygons:
            for li in poly.loop_indices: layer.data[li].uv=uv[data.loops[li].vertex_index]
    for p in data.polygons:p.use_smooth=True
    return ob

def ball(name,loc,scale,material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc)
    ob=bpy.context.object;ob.name=name;ob.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(material)
    for p in ob.data.polygons:p.use_smooth=True
    return ob

def tube(name,pts,radii,material):
    verts=[];faces=[]
    for i,p in enumerate(pts):
        point=Vector(p); tangent=(Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(i-1,0)])).normalized()
        q=tangent.to_track_quat('Z','Y')
        for j in range(11):
            a=j/10*math.tau; verts.append(tuple(point+q@Vector((radii[i]*math.cos(a),radii[i]*math.sin(a),0))))
    for i in range(len(pts)-1):
        for j in range(10):
            a=i*11+j;b=(i+1)*11+j;faces.append((a,a+1,b+1,b))
    return mesh(name,verts,faces,material)

verts=[];faces=[];uv=[];rings=36;stations=240
def radius(x):
    if x < -2.75:return .095+.045*max(0,min(1,(x+3.55)/.8))
    if x < -1.8:return .14+.035*(x+2.75)/.95
    if x < 1.4:return .175+.06*math.sin((x+1.8)/3.2*math.pi)
    return max(.018,.175*(4.35-x)/2.95)
def center_y(x):
    fade=max(0,min(1,(x+3.55)/.9))
    return fade*(.52*math.sin((x+3.55)*.97)+.12*math.sin((x+3.55)*2.2))
for i in range(stations):
    x=-3.55+i/(stations-1)*7.9
    cy=center_y(x)
    r=radius(x)
    for j in range(rings+1):
        a=j/rings*math.tau
        tip=1 if x>-3.1 else .75+.25*(x+3.55)/.45
        ry=r*tip*(1+.018*math.sin(x*19+a*7))
        rz=r*(.66 if x<-2.65 else .86)*(1+.018*math.cos(x*21-a*9))
        verts.append((x,cy+math.cos(a)*ry,.29+math.sin(a)*rz))
        uv.append(((x+3.55)*1.2,j/rings*2))
for i in range(stations-1):
    for j in range(rings):
        a=i*(rings+1)+j;b=(i+1)*(rings+1)+j;faces.append((a,a+1,b+1,b))
body=mesh('Continuous tapered mamba body and head',verts,faces,skin,uv)

# Flattened skull, pronounced supraocular brows, dark gape and lined lower jaw.
details=[]
for side in [-1,1]:
    details.append(ball('Subtle temporal musculature',(-2.84,center_y(-2.84)+side*.09,.30),(.17,.045,.04),skin))
    details.append(ball('Bronze eye surround',(-3.13,center_y(-3.13)+side*.112,.337),(.069,.019,.046),iris))
    details.append(ball('Glossy eye',(-3.15,center_y(-3.15)+side*.130,.34),(.043,.013,.036),eye))
    details.append(ball('Supraocular ridge',(-3.12,center_y(-3.12)+side*.109,.381),(.13,.028,.018),skin))
    details.append(ball('External naris',(-3.43,center_y(-3.43)+side*.052,.326),(.021,.009,.012),black))
details.append(ball('Open black oral lining',(-3.22,center_y(-3.22),.225),(.31,.10,.012),black))
details.append(ball('Lower jaw with charcoal mouth',(-3.18,center_y(-3.18),.205),(.34,.10,.024),gum))
details.append(tube('Bifid tongue base',[(-3.39,center_y(-3.39),.204),(-3.54,center_y(-3.54),.202),(-3.72,center_y(-3.72),.205)],[.017,.012,.008],tongue))
for side in [-1,1]:
    details.append(tube('Bifid tongue tip',[(-3.71,center_y(-3.71),.205),(-3.81,center_y(-3.81)+side*.045,.209)],[.008,.001],tongue))

# Ventral plates are individual thin shields following the entire underside.
scutes=[]
for i in range(188):
    x=-3.27+i*.0385
    cy=center_y(x)
    r=radius(x)
    if r<.035:continue
    scutes.append(ball('Overlapping ventral scute', (x,cy,.29-r*.82),(.029,r*.73,.005),belly))

# Eleven vertebrae, with weighted joints so a traveling lateral wave bends smoothly.
arm_data=bpy.data.armatures.new('Mamba axial skeleton');arm=bpy.data.objects.new('Black_Mamba_Rig',arm_data)
bpy.context.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for i in range(11):
    b=arm_data.edit_bones.new(f'Spine_{i:02d}')
    x=-3.55+i*7.9/11
    b.head=(x,0,.29);b.tail=(x+7.9/11,0,.29)
    if i:b.parent=arm_data.edit_bones[f'Spine_{i-1:02d}']
bpy.ops.object.mode_set(mode='OBJECT')

def bind(ob):
    groups=[ob.vertex_groups.new(name=f'Spine_{i:02d}') for i in range(11)]
    for v in ob.data.vertices:
        x=ob.matrix_world@v.co
        q=max(0,min(10,(x.x+3.55)/(7.9/11)-.5))
        lo=int(q); hi=min(lo+1,10);t=q-lo
        if lo==hi:groups[lo].add([v.index],1,'REPLACE')
        else:
            groups[lo].add([v.index],1-t,'REPLACE')
            groups[hi].add([v.index],t,'REPLACE')
    mod=ob.modifiers.new('Axial skinning','ARMATURE');mod.object=arm;ob.parent=arm
for ob in [body,*details,*scutes]:bind(ob)

arm.animation_data_create()
def clip(name,frames,fn):
    action=bpy.data.actions.new(name);arm.animation_data.action=action
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        for i in range(11):
            pb=arm.pose.bones[f'Spine_{i:02d}'];pb.rotation_mode='XYZ'
            pb.rotation_euler=(0,0,fn(frame,i));pb.keyframe_insert(data_path='rotation_euler',group=pb.name)
        root=arm.pose.bones['Spine_00'];root.location=(0,0,.016*math.sin(frame*.12) if name.endswith('Slither') else 0)
        root.keyframe_insert(data_path='location',group=root.name)
    arm.animation_data.action=None
    track=arm.animation_data.nla_tracks.new();track.name=name
    strip=track.strips.new(name,1,action);strip.action_frame_start=min(frames);strip.action_frame_end=max(frames);track.mute=True

clip('Mamba_Alert_Sway',list(range(1,98,8)),lambda f,i:(.02+.025*i/11)*math.sin(math.tau*(f-1)/96-i*.55))
clip('Mamba_Slither',list(range(1,74,6)),lambda f,i:.095*math.sin(math.tau*(f-1)/72-i*.74))
clip('Mamba_Defensive_Coil',list(range(1,98,8)),lambda f,i:.10*math.sin(math.tau*(f-1)/96-i*.52)+(.055 if i>5 else 0))
bpy.context.scene.frame_set(1)

for ob in bpy.context.scene.objects:ob.select_set(ob.type in {'MESH','ARMATURE'})
bpy.context.view_layer.objects.active=arm
glb=OUT/'black_mamba_animated.glb'
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,
 export_animations=True,export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_materials='EXPORT')

for ob in bpy.context.scene.objects:ob.select_set(False)
stage=mat('Neutral stage',(.11,.13,.13),1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(.1,0,.005));bpy.context.object.data.materials.append(stage)
target=Vector((.1,0,.23))
cam_data=bpy.data.cameras.new('Portrait camera');cam=bpy.data.objects.new('Portrait camera',cam_data);bpy.context.collection.objects.link(cam)
cam.location=(-2.4,-5.8,6.8);cam.rotation_euler=(target-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO';cam_data.ortho_scale=8.4;bpy.context.scene.camera=cam
for name,loc,energy,color in [('Soft key',(-4,-4,6),1100,(1,.9,.75)),('Cool rim',(3,3,5),1250,(.64,.78,1))]:
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=5;d.color=color
    ob=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(target-Vector(loc)).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=1200;scene.render.resolution_y=800;scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(OUT/'black_mamba_render.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'black_mamba.blend'))
print('EXPORTED',glb)
