"""Independently import all animated GLBs in Blender and sample every clip."""
import bpy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SPECS={
    'komodo':('komodo_dragon_animated.glb',{'Komodo_Idle_Breathing','Komodo_Walk','Komodo_Tongue_Flick'}),
    'black_mamba':('black_mamba_animated.glb',{'Mamba_Alert_Sway','Mamba_Slither','Mamba_Defensive_Coil'}),
    'mantis_shrimp':('mantis_shrimp_animated.glb',{'Mantis_Shrimp_Idle_Scan','Mantis_Shrimp_Raptorial_Strike','Mantis_Shrimp_Swim'}),
}
for animal,(filename,expected) in SPECS.items():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'public'/'creatures'/animal/filename))
    rigs=[ob for ob in bpy.context.scene.objects if ob.type=='ARMATURE']
    meshes=[ob for ob in bpy.context.scene.objects if ob.type=='MESH']
    assert rigs and meshes,(animal,'missing rig or mesh')
    missing=[ob.name for ob in meshes if not ob.data.materials]
    assert all(name.startswith('Icosphere') for name in missing),(animal,'mesh without material',missing)
    rig=rigs[0];tracks=list(rig.animation_data.nla_tracks)
    assert expected.issubset({t.name for t in tracks}),(animal,[t.name for t in tracks])
    deltas={}
    for track in tracks:
        for t in tracks:t.mute=(t!=track)
        strip=track.strips[0];start=int(strip.frame_start)
        bpy.context.scene.frame_set(start)
        first={b.name:b.matrix.copy() for b in rig.pose.bones}
        max_delta=0
        for frame in range(start+2,int(strip.frame_end),max(1,int((strip.frame_end-start)/8))):
            bpy.context.scene.frame_set(frame)
            delta=max(sum(abs(first[b.name][i][j]-b.matrix[i][j]) for i in range(4) for j in range(4))
                      for b in rig.pose.bones)
            max_delta=max(max_delta,delta)
        assert max_delta>.001,(animal,track.name,'animation is static')
        deltas[track.name]=round(max_delta,4)
    print('VERIFIED',animal,len(meshes),'meshes',len(rig.pose.bones),'bones',deltas)
