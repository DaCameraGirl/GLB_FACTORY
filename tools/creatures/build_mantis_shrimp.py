"""Original articulated peacock mantis shrimp with strike and swimming clips."""
import bpy, math, random
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'public'/'creatures'/'mantis_shrimp';OUT.mkdir(parents=True,exist_ok=True)
random.seed(911208)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)

def mat(name,color,rough=.48,metal=.08,texture=False):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal;bs.inputs['Coat Weight'].default_value=.08
    if texture:
        for filename,input_name,space in [('skin_base.png','Base Color','sRGB'),('skin_roughness.png','Roughness','Non-Color')]:
            n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(OUT/filename));n.image.colorspace_settings.name=space
            m.node_tree.links.new(n.outputs['Color'],bs.inputs[input_name])
        n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(OUT/'skin_normal.png'));n.image.colorspace_settings.name='Non-Color'
        nm=m.node_tree.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.5
        m.node_tree.links.new(n.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
    return m

shell=mat('Peacock teal cobalt shell',(.12,.47,.54),.56,.07,True)
rim=mat('Electric cobalt segment rims',(.025,.19,.57),.33,.18)
coral=mat('Coral orange joint armor',(.78,.29,.13),.48,.04)
club=mat('Calcified raptorial dactyl clubs',(.48,.40,.23),.52,.08)
cream=mat('Pearl ventral plates',(.55,.62,.51),.57,.03)
eye=mat('Multiband mantis compound eyes',(.08,.10,.17),.36,.08)
eye_band=mat('Equatorial eye band',(.16,.45,.42),.43,.06)
antenna=mat('Red sensory antennules',(.65,.20,.15),.61)

parts=[]
def remember(ob,bone):parts.append((ob,bone));return ob
def ball(name,loc,scale,material,bone,segments=24,rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,location=loc)
    ob=bpy.context.object;ob.name=name;ob.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(material)
    for p in ob.data.polygons:p.use_smooth=True
    return remember(ob,bone)
def rod(name,p0,p1,r0,r1,material,bone,segments=12):
    a=Vector(p0);b=Vector(p1);v=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=segments,radius1=r0,radius2=r1,depth=v.length,location=(a+b)*.5)
    ob=bpy.context.object;ob.name=name;ob.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    ob.data.materials.append(material)
    for p in ob.data.polygons:p.use_smooth=True
    return remember(ob,bone)

# Carapace is a continuous broad shield with layered colored shell edges.
ball('Broad cephalothorax carapace',(-.84,0,.68),(.92,.42,.37),shell,'Body',40,24)
ball('Dorsal carapace crest',(-1.05,0,.95),(.47,.28,.055),rim,'Body')
ball('Armored head shield',(-1.49,0,.69),(.43,.36,.27),shell,'Body')
ball('Pale segmented underside',(-.72,0,.40),(.66,.33,.15),cream,'Body')
for i in range(6):
    x=-.05+i*.38
    taper=1-i*.082
    bone=f'Abdomen_{i+1:02d}'
    ball(f'Overlapping tergite {i+1}',(x,0,.67-i*.012),(.29,.39*taper,.31*taper),shell,bone,32,18)
    ball(f'Cobalt posterior band {i+1}',(x+.175,0,.66-i*.012),(.045,.38*taper,.29*taper),rim,bone)
    ball(f'Pearl sternite {i+1}',(x,0,.43-i*.012),(.22,.30*taper,.08),cream,bone)
    for side in [-1,1]:
        y=side*.29*taper
        ball('Lateral abdominal plate',(x+.04,y,.58-i*.012),(.24,.07,.16),coral,bone)
        rod('Swimming pleopod',(x+.06,y,.47),(x+.19,y+side*.20,.19),.065,.008,cream,bone)

# Tail fan: central telson and two flared uropods.
ball('Serrated telson',(2.17,0,.52),(.40,.19,.09),shell,'Tail')
for side in [-1,1]:
    ball('Uropod fan',(2.27,side*.27,.49),(.43,.20,.065),rim,'Tail')
    rod('Orange uropod ridge',(2.02,side*.16,.52),(2.55,side*.40,.48),.032,.003,coral,'Tail')

# Stalked eyes and equatorial compound-eye color bands.
for side in [-1,1]:
    tag='Left' if side<0 else 'Right'
    y=side*.24
    rod(tag+' eye stalk',(-1.69,y,.78),(-1.82,side*.31,1.04),.046,.031,coral,tag+'_Eye')
    ball(tag+' mobile compound eye',(-1.84,side*.32,1.08),(.115,.095,.12),eye,tag+'_Eye')
    ball(tag+' horizontal eye band',(-1.85,side*.32,1.07),(.118,.098,.025),eye_band,tag+'_Eye')
    for a in range(3):
        start=(-1.75,side*(.12+a*.065),.82)
        end=(-2.18-a*.10,side*(.20+a*.085),.92+a*.10)
        rod('Long sensory antennule',start,end,.016,.002,antenna,'Body',10)

# Four pairs of jointed walking legs, each ending in a fine pointed dactyl.
for i in range(4):
    x=-.62+i*.45
    for side in [-1,1]:
        y=side*.34
        mid=(x+.08,y+side*.28,.32)
        tip=(x-.09,y+side*.50,.065)
        rod('Pereopod coxa',(x,y,.52),mid,.063,.041,coral,'Body')
        rod('Pereopod distal segment',mid,tip,.036,.006,coral,'Body')

# Raptorial limbs have a folded merus and a heavy calcified striking club.
for side in [-1,1]:
    tag='Left' if side<0 else 'Right'
    y=side*.28
    shoulder=(-1.25,y,.61)
    elbow=(-1.60,side*.55,.39)
    wrist=(-1.95,side*.60,.49)
    ball(tag+' raptorial shoulder',shoulder,(.16,.14,.14),coral,'Body')
    rod(tag+' folded merus',shoulder,elbow,.13,.092,coral,tag+'_Raptorial')
    ball(tag+' meral saddle',elbow,(.15,.12,.13),rim,tag+'_Raptorial')
    rod(tag+' propodus',elbow,wrist,.095,.075,shell,tag+'_Raptorial')
    ball(tag+' calcified striking club',(-2.03,side*.60,.50),(.175,.095,.09),club,tag+'_Raptorial')
    for j in range(5):
        rod('Dactyl serration',(-2.14+j*.055,side*.60,.42),(-2.18+j*.055,side*.60,.36),.016,.001,club,tag+'_Raptorial',8)

arm_data=bpy.data.armatures.new('Stomatopod segmented skeleton')
arm=bpy.data.objects.new('Mantis_Shrimp_Rig',arm_data)
bpy.context.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,p0,p1,parent=None):
    b=arm_data.edit_bones.new(name);b.head=p0;b.tail=p1
    if parent:b.parent=arm_data.edit_bones[parent]
bone('Body',(-1.68,0,.69),(-.04,0,.68))
for i in range(6):
    x=-.08+i*.38
    bone(f'Abdomen_{i+1:02d}',(x,0,.68),(x+.38,0,.68), 'Body' if i==0 else f'Abdomen_{i:02d}')
bone('Tail',(2.08,0,.57),(2.60,0,.51),'Abdomen_06')
for side in [-1,1]:
    tag='Left' if side<0 else 'Right'
    bone(tag+'_Eye',(-1.69,side*.24,.78),(-1.88,side*.35,1.13),'Body')
    bone(tag+'_Raptorial',(-1.25,side*.28,.61),(-2.05,side*.60,.50),'Body')
bpy.ops.object.mode_set(mode='OBJECT')
for ob,bname in parts:
    group=ob.vertex_groups.new(name=bname)
    group.add([v.index for v in ob.data.vertices],1,'REPLACE')
    mod=ob.modifiers.new('Articulated skeleton','ARMATURE');mod.object=arm;ob.parent=arm

arm.animation_data_create()
names=[p.name for p in arm.pose.bones]
def clip(name,frames,fn):
    action=bpy.data.actions.new(name);arm.animation_data.action=action
    for frame in frames:
        bpy.context.scene.frame_set(frame);values=fn(frame)
        for bn in names:
            pb=arm.pose.bones[bn];pb.rotation_mode='XYZ';pb.rotation_euler=values.get(bn,(0,0,0))
            pb.keyframe_insert(data_path='rotation_euler',group=bn)
    arm.animation_data.action=None
    track=arm.animation_data.nla_tracks.new();track.name=name
    strip=track.strips.new(name,1,action);strip.action_frame_start=min(frames);strip.action_frame_end=max(frames);track.mute=True

def idle(f):
    p=math.tau*(f-1)/72
    out={'Left_Eye':(0,.13*math.sin(p),.09*math.cos(p)),
         'Right_Eye':(0,-.11*math.sin(p+.7),-.08*math.cos(p+.5)),
         'Left_Raptorial':(0,.025*math.sin(p),0),
         'Right_Raptorial':(0,-.025*math.sin(p+.7),0)}
    for i in range(6):out[f'Abdomen_{i+1:02d}']=(0,.025*math.sin(p-i*.35),0)
    return out
def strike(f):
    t=(f-1)/48
    pulse=max(0,1-abs(t-.42)/.095)
    out=idle(f)
    out['Left_Raptorial']=(0,-.75*pulse,.44*pulse)
    out['Right_Raptorial']=(0,.75*pulse,-.44*pulse)
    out['Body']=(0,.055*pulse,0)
    return out
def swim(f):
    p=math.tau*(f-1)/60
    out={'Body':(0,.055*math.sin(p),.035*math.sin(p))}
    for i in range(6):out[f'Abdomen_{i+1:02d}']=(0,.10*math.sin(p-i*.65),.028*math.cos(p-i*.55))
    out['Tail']=(0,.18*math.sin(p-4),0)
    return out
clip('Mantis_Shrimp_Idle_Scan',list(range(1,74,6)),idle)
clip('Mantis_Shrimp_Raptorial_Strike',list(range(1,50,3)),strike)
clip('Mantis_Shrimp_Swim',list(range(1,62,5)),swim)
bpy.context.scene.frame_set(1)

for ob in bpy.context.scene.objects:ob.select_set(ob.type in {'MESH','ARMATURE'})
bpy.context.view_layer.objects.active=arm
glb=OUT/'mantis_shrimp_animated.glb'
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,
 export_animations=True,export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_materials='EXPORT')
for ob in bpy.context.scene.objects:ob.select_set(False)
stage=mat('Submarine studio stage',(.08,.12,.14),.92)
bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,.015));bpy.context.object.data.materials.append(stage)
target=Vector((0,0,.64))
cam_data=bpy.data.cameras.new('Portrait camera');cam=bpy.data.objects.new('Portrait camera',cam_data);bpy.context.collection.objects.link(cam)
cam.location=(-3.2,-5.4,3.0);cam.rotation_euler=(target-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO';cam_data.ortho_scale=6.1;bpy.context.scene.camera=cam
for name,loc,power,color in [('Warm key',(-4,-3,5),1100,(1,.81,.68)),('Cyan rim',(2,3,4),1550,(.48,.87,1))]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=4;d.color=color
    ob=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(target-Vector(loc)).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=28;scene.cycles.use_denoising=True
scene.render.resolution_x=1200;scene.render.resolution_y=800;scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(OUT/'mantis_shrimp_render.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'mantis_shrimp.blend'))
print('EXPORTED',glb)
