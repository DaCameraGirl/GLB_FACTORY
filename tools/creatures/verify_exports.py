"""Independently import all animated GLBs in Blender and sample every clip."""
import bpy
import json
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SPECS={
    'komodo':('komodo_dragon_animated.glb',{'Komodo_Idle_Breathing','Komodo_Walk','Komodo_Tongue_Flick'}),
    'black_mamba':('black_mamba_animated.glb',{'Mamba_Alert_Sway','Mamba_Slither','Mamba_Defensive_Coil'}),
    'mantis_shrimp':('mantis_shrimp_animated.glb',{'Mantis_Shrimp_Idle_Scan','Mantis_Shrimp_Raptorial_Strike','Mantis_Shrimp_Swim'}),
}
for animal,(filename,expected) in SPECS.items():
    blob=(ROOT/'public'/'creatures'/animal/filename).read_bytes()
    assert blob[:4]==b'glTF' and struct.unpack_from('<I',blob,4)[0]==2
    json_length=struct.unpack_from('<I',blob,12)[0]
    document=json.loads(blob[20:20+json_length])
    binary_start=20+json_length+8
    motion_channels={}
    for animation in document['animations']:
        moving=0
        for sampler in animation['samplers']:
            accessor=document['accessors'][sampler['output']]
            if accessor['componentType']!=5126 or accessor['count']<2:continue
            size={'SCALAR':1,'VEC3':3,'VEC4':4}.get(accessor['type'])
            if not size:continue
            view=document['bufferViews'][accessor['bufferView']]
            offset=binary_start+view.get('byteOffset',0)+accessor.get('byteOffset',0)
            stride=view.get('byteStride',size*4)
            first=struct.unpack_from('<'+str(size)+'f',blob,offset)
            peak=max(sum(abs(a-b) for a,b in zip(first,struct.unpack_from('<'+str(size)+'f',blob,offset+i*stride)))
                     for i in range(1,accessor['count']))
            if peak>.002:moving+=1
        assert moving>=2,(animal,animation['name'],'insufficient animated channels',moving)
        motion_channels[animation['name']]=moving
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
    print('VERIFIED',animal,len(meshes),'meshes',len(rig.pose.bones),'bones','moving channels',motion_channels,'pose deltas',deltas)
