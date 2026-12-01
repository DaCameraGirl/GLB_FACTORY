"""Open exported GLB in Blender and sample each imported animation clip."""
import bpy
from pathlib import Path
from mathutils import Vector

root=Path(__file__).resolve().parents[2]
path=root/'public'/'creatures'/'komodo'/'komodo_dragon_animated.glb'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(path))
armatures=[o for o in bpy.data.objects if o.type=='ARMATURE']
meshes=[o for o in bpy.data.objects if o.type=='MESH']
assert armatures and len(meshes)>1, 'Missing rig or geometry in imported GLB'
arm=armatures[0]
tracks=list(arm.animation_data.nla_tracks)
expected={'Komodo_Idle_Breathing','Komodo_Walk','Komodo_Tongue_Flick'}
assert expected.issubset({t.name for t in tracks}), [t.name for t in tracks]
results={}
for track in tracks:
    for t in tracks: t.mute=t!=track
    strip=track.strips[0]
    start=int(strip.frame_start)
    middle=int((strip.frame_start+strip.frame_end)/2)
    bpy.context.scene.frame_set(start)
    first={b.name:b.matrix.copy() for b in arm.pose.bones}
    bpy.context.scene.frame_set(middle)
    delta=max((first[b.name].translation-b.matrix.translation).length+
              sum(abs(first[b.name][i][j]-b.matrix[i][j]) for i in range(3) for j in range(3))
              for b in arm.pose.bones)
    assert delta>1e-4, f'{track.name} does not move imported rig'
    results[track.name]=round(delta,4)
missing=[ob.name for ob in meshes if not ob.data.materials and ob.name!='Icosphere']
assert not missing, f'Imported meshes missing materials: {missing}'
scene=bpy.context.scene
camera_data=bpy.data.cameras.new('Independent GLB camera')
camera=bpy.data.objects.new('Independent GLB camera',camera_data)
bpy.context.collection.objects.link(camera)
camera.location=(-5.2,-7.3,3.5)
target=Vector((.45,0,.75))
camera.rotation_euler=(target-Vector(camera.location)).to_track_quat('-Z','Y').to_euler()
camera_data.type='ORTHO'; camera_data.ortho_scale=7.7
scene.camera=camera
light_data=bpy.data.lights.new('Independent key','AREA')
light_data.energy=1600;light_data.shape='DISK';light_data.size=7
light=bpy.data.objects.new('Independent key',light_data)
bpy.context.collection.objects.link(light)
light.location=(-3,-4,7)
light.rotation_euler=(target-Vector(light.location)).to_track_quat('-Z','Y').to_euler()
scene.render.engine='CYCLES';scene.cycles.samples=12
scene.render.resolution_x=900;scene.render.resolution_y=600
scene.render.image_settings.file_format='PNG'
for name,frame,label in [('Komodo_Walk',13,'walk'),('Komodo_Tongue_Flick',9,'tongue')]:
    for t in tracks: t.mute=t.name!=name
    scene.frame_set(frame)
    scene.render.filepath=str(path.parent/f'komodo_glb_{label}_frame.png')
    bpy.ops.render.render(write_still=True)
print('INDEPENDENT_BLENDER_IMPORT_OK',len(meshes),'meshes',len(arm.pose.bones),'bones',results)
