"""Render 5 signature Mantis Shrimp transitions (underwater MP4 + transparent RGBA WebM) for RepoRoulette Studio."""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parents[2]
SHRIMP_BLEND = ROOT / 'public' / 'creatures' / 'mantis_shrimp' / 'mantis_shrimp.blend'
OUT_DIR = ROOT / 'public' / 'creatures' / 'mantis_shrimp' / 'transitions'
SFX_DIR = OUT_DIR / 'sfx'
OUT_DIR.mkdir(parents=True, exist_ok=True)


def clear_stage_and_lights():
    for ob in list(bpy.data.objects):
        if ob.name in {'Studio_Floor', 'Portrait_Camera', 'Warm_Key', 'Teal_Rim', 'Violet_Fill'}:
            bpy.data.objects.remove(ob, do_unlink=True)


def setup_underwater_world(transparent=False):
    scene = bpy.context.scene
    scene.render.film_transparent = transparent
    world = scene.world or bpy.data.worlds.new('Underwater_World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.85 if transparent else 1.15

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.008, 0.032, 0.068, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.015, 0.11, 0.19, 1.0)
    ramp.color_ramp.elements[2].position = 1.0
    ramp.color_ramp.elements[2].color = (0.04, 0.34, 0.42, 1.0)

    nt.links.new(tex_coord.outputs['Generated'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])


def setup_lighting(rig_loc=Vector((0, 0, 0))):
    lights = []
    # Top caustic sun-ray key
    for name, ltype, loc, rot_target, energy, color, size in [
        ('Caustic_Key', 'AREA', (-2.5, -2.0, 5.5), rig_loc + Vector((-1.0, 0, 0.7)), 1400, (0.55, 0.92, 1.0), 4.5),
        ('Hero_Rim', 'AREA', (2.5, 3.5, 3.2), rig_loc + Vector((-0.5, 0, 0.7)), 1800, (0.32, 0.95, 0.90), 3.5),
        ('Warm_Bounce', 'AREA', (-3.2, -3.5, 0.6), rig_loc + Vector((-1.4, 0, 0.7)), 520, (1.0, 0.76, 0.58), 3.0),
        ('Violet_Accent', 'AREA', (0.5, -3.5, 2.0), rig_loc + Vector((-1.2, 0, 0.7)), 650, (0.68, 0.35, 1.0), 3.0),
    ]:
        ld = bpy.data.lights.new(name, ltype)
        ld.energy = energy
        ld.shape = 'DISK'
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (rot_target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        lights.append(lo)
    return lights


def make_rainbow_bubble_material():
    """Fast, luminous thin-film iridescent bubble shader (Transparent + Fresnel Rainbow Rim, zero raytrace stall)."""
    m = bpy.data.materials.new('Rainbow_Iridescent_Bubble')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    emit = nt.nodes.new('ShaderNodeEmission')
    emit.inputs['Strength'].default_value = 1.35

    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.45

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.30, 0.92, 1.0, 1.0)
    for pos, col in [
        (0.28, (0.18, 1.0, 0.68, 1.0)),
        (0.55, (0.68, 0.32, 1.0, 1.0)),
        (0.80, (1.0, 0.45, 0.78, 1.0)),
    ]:
        e = cr.elements.new(pos)
        e.color = col
    cr.elements[-1].position = 1.0
    cr.elements[-1].color = (1.0, 0.92, 0.48, 1.0)

    alpha_ramp = nt.nodes.new('ShaderNodeValToRGB')
    alpha_ramp.color_ramp.elements[0].position = 0.0
    alpha_ramp.color_ramp.elements[0].color = (0.10, 0.10, 0.10, 1.0)
    alpha_ramp.color_ramp.elements[1].position = 0.85
    alpha_ramp.color_ramp.elements[1].color = (0.82, 0.82, 0.82, 1.0)

    nt.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], emit.inputs['Color'])
    nt.links.new(lw.outputs['Fresnel'], alpha_ramp.inputs['Fac'])
    nt.links.new(alpha_ramp.outputs['Color'], mix_sh.inputs['Fac'])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(emit.outputs['Emission'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    return m


def make_cavitation_material():
    m = bpy.data.materials.new('Cavitation_Shockwave')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    emit = nt.nodes.new('ShaderNodeEmission')
    emit.inputs['Color'].default_value = (0.62, 0.96, 1.0, 1.0)
    emit.inputs['Strength'].default_value = 2.8
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    nt.links.new(lw.outputs['Fresnel'], mix_sh.inputs['Fac'])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(emit.outputs['Emission'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    return m


def make_particle_material():
    m = bpy.data.materials.new('Marine_Snow_Particle')
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (0.62, 0.95, 1.0, 1.0)
    bsdf.inputs['Emission Color'].default_value = (0.45, 0.90, 1.0, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.9
    bsdf.inputs['Alpha'].default_value = 0.45
    return m


def create_ambient_particles(count=45, seed=101):
    rng = random.Random(seed)
    mat = make_particle_material()
    objs = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.016)
    proto = bpy.context.object
    proto.data.materials.append(mat)
    mesh = proto.data
    bpy.data.objects.remove(proto, do_unlink=True)

    for i in range(count):
        ob = bpy.data.objects.new(f'MarineParticle_{i}', mesh)
        bpy.context.collection.objects.link(ob)
        x0 = rng.uniform(-4.5, 2.5)
        y0 = rng.uniform(-3.5, 3.5)
        z0 = rng.uniform(-0.5, 2.4)
        s = rng.uniform(0.5, 1.6)
        ob.scale = (s, s, s)
        ob.location = (x0, y0, z0)
        ob.keyframe_insert('location', frame=1)
        ob.location = (x0 + rng.uniform(-0.2, 0.2), y0 + rng.uniform(-0.2, 0.2), z0 + rng.uniform(0.25, 0.65))
        ob.keyframe_insert('location', frame=105)
        objs.append(ob)
    return objs


def create_bubble_burst(origin, count, start_frame, end_frame, spread_vel, bubble_mat, seed=77, screen_fill=False):
    rng = random.Random(seed)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0)
    proto = bpy.context.object
    proto.data.materials.append(bubble_mat)
    for p in proto.data.polygons:
        p.use_smooth = True
    mesh = proto.data
    bpy.data.objects.remove(proto, do_unlink=True)

    bubbles = []
    for i in range(count):
        ob = bpy.data.objects.new(f'Bubble_{seed}_{i}', mesh)
        bpy.context.collection.objects.link(ob)
        f0 = start_frame + rng.randint(0, max(1, (end_frame - start_frame) // 3))
        if screen_fill:
            r = rng.uniform(0.04, 0.36)
            vx = rng.uniform(-2.6, -0.6) + spread_vel.x
            vy = rng.uniform(-2.1, 2.1) + spread_vel.y
            vz = rng.uniform(-1.3, 1.6) + spread_vel.z
        else:
            r = rng.uniform(0.03, 0.22)
            vx = rng.uniform(-1.4, 1.4) + spread_vel.x
            vy = rng.uniform(-1.4, 1.4) + spread_vel.y
            vz = rng.uniform(-0.4, 1.5) + spread_vel.z

        p0 = Vector(origin) + Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.22, 0.22), rng.uniform(-0.16, 0.16)))
        ob.location = p0
        ob.scale = (0.001, 0.001, 0.001)
        ob.keyframe_insert('location', frame=max(1, f0 - 1))
        ob.keyframe_insert('scale', frame=max(1, f0 - 1))

        ob.scale = (r, r, r)
        ob.keyframe_insert('scale', frame=f0 + 3)

        dur = end_frame - f0
        p1 = p0 + Vector((vx * dur / 30.0, vy * dur / 30.0, vz * dur / 30.0 + 0.55))
        ob.location = p1
        ob.keyframe_insert('location', frame=end_frame)
        ob.scale = (r * 1.15, r * 1.15, r * 1.15)
        ob.keyframe_insert('scale', frame=end_frame - 6)
        ob.scale = (0.001, 0.001, 0.001)
        ob.keyframe_insert('scale', frame=end_frame)
        bubbles.append(ob)
    return bubbles


def create_cavitation_ring(origin, impact_frame, cav_mat, max_radius=1.35):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=origin)
    orb = bpy.context.object
    orb.name = f'Cavitation_{impact_frame}'
    orb.data.materials.append(cav_mat)
    for p in orb.data.polygons:
        p.use_smooth = True

    orb.scale = (0.001, 0.001, 0.001)
    orb.keyframe_insert('scale', frame=max(1, impact_frame - 1))
    orb.scale = (max_radius * 0.45, max_radius * 0.45, max_radius * 0.45)
    orb.keyframe_insert('scale', frame=impact_frame + 2)
    orb.scale = (max_radius, max_radius, max_radius)
    orb.keyframe_insert('scale', frame=impact_frame + 9)
    orb.scale = (0.001, 0.001, 0.001)
    orb.keyframe_insert('scale', frame=impact_frame + 13)
    return orb


def activate_nla_clip(rig, clip_name, start_frame=1, scale=1.0, repeat=1.0):
    for t in rig.animation_data.nla_tracks:
        t.mute = (t.name != clip_name)
        if t.name == clip_name and t.strips:
            s = t.strips[0]
            s.frame_start = start_frame
            s.scale = scale
            s.repeat = repeat
            s.frame_end = start_frame + (s.action_frame_end - s.action_frame_start) * scale * repeat


def create_reporoulette_logo(loc, reveal_frame):
    """Build sleek metallic emerald/gold 3D RepoRoulette Studio logo."""
    mat_gold = bpy.data.materials.new('RepoRoulette_Gold')
    mat_gold.use_nodes = True
    bs = mat_gold.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (0.98, 0.78, 0.25, 1.0)
    bs.inputs['Metallic'].default_value = 0.92
    bs.inputs['Roughness'].default_value = 0.16
    bs.inputs['Emission Color'].default_value = (0.98, 0.78, 0.25, 1.0)
    bs.inputs['Emission Strength'].default_value = 0.35

    mat_emerald = bpy.data.materials.new('RepoRoulette_Emerald')
    mat_emerald.use_nodes = True
    be = mat_emerald.node_tree.nodes.get('Principled BSDF')
    be.inputs['Base Color'].default_value = (0.05, 0.88, 0.68, 1.0)
    be.inputs['Metallic'].default_value = 0.45
    be.inputs['Roughness'].default_value = 0.14
    be.inputs['Emission Color'].default_value = (0.05, 0.92, 0.72, 1.0)
    be.inputs['Emission Strength'].default_value = 0.75

    parent = bpy.data.objects.new('RepoRoulette_Logo_Group', None)
    bpy.context.collection.objects.link(parent)
    parent.location = loc
    parent.rotation_euler = Euler((math.radians(90), 0, math.radians(-90)), 'XYZ')

    # Roulette ring emblem
    bpy.ops.mesh.primitive_torus_add(major_radius=0.52, minor_radius=0.055, major_segments=48, minor_segments=16)
    ring = bpy.context.object
    ring.name = 'Logo_Ring'
    ring.data.materials.append(mat_gold)
    ring.parent = parent
    ring.location = (0, 0.55, 0)

    # Main title
    bpy.ops.object.text_add()
    t1 = bpy.context.object
    t1.name = 'Logo_Title'
    t1.data.body = 'REPOROULETTE'
    t1.data.align_x = 'CENTER'
    t1.data.extrude = 0.045
    t1.data.bevel_depth = 0.012
    t1.data.size = 0.42
    t1.data.materials.append(mat_gold)
    t1.parent = parent
    t1.location = (0, -0.18, 0.02)

    bpy.ops.object.text_add()
    t2 = bpy.context.object
    t2.name = 'Logo_Sub'
    t2.data.body = 'STUDIO'
    t2.data.align_x = 'CENTER'
    t2.data.extrude = 0.03
    t2.data.bevel_depth = 0.008
    t2.data.size = 0.24
    t2.data.space_character = 1.45
    t2.data.materials.append(mat_emerald)
    t2.parent = parent
    t2.location = (0, -0.52, 0.02)

    # Animate emergence from bubbles
    parent.scale = (0.001, 0.001, 0.001)
    parent.keyframe_insert('scale', frame=max(1, reveal_frame - 1))
    parent.scale = (1.08, 1.08, 1.08)
    parent.keyframe_insert('scale', frame=reveal_frame + 10)
    parent.scale = (1.0, 1.0, 1.0)
    parent.keyframe_insert('scale', frame=reveal_frame + 18)
    return parent


def configure_render_output(out_path, width, height, fps, end_frame, wav_path=None, transparent=False):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 6
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = end_frame

    if not scene.sequence_editor:
        scene.sequence_editor_create()
    for s in list(scene.sequence_editor.strips_all):
        scene.sequence_editor.strips.remove(s)
    if wav_path and wav_path.exists():
        scene.sequence_editor.strips.new_sound(
            name='SFX', filepath=str(wav_path), channel=1, frame_start=1
        )

    scene.render.image_settings.media_type = 'VIDEO'
    if transparent:
        scene.render.image_settings.color_mode = 'RGBA'
        scene.render.ffmpeg.format = 'WEBM'
        scene.render.ffmpeg.codec = 'WEBM'
        scene.render.ffmpeg.video_bitrate = 8000
        scene.render.ffmpeg.audio_codec = 'OPUS'
    else:
        scene.render.image_settings.color_mode = 'RGB'
        scene.render.ffmpeg.format = 'MPEG4'
        scene.render.ffmpeg.codec = 'H264'
        scene.render.ffmpeg.constant_rate_factor = 'HIGH'
        scene.render.ffmpeg.audio_codec = 'AAC'
        scene.render.ffmpeg.audio_bitrate = 192
    scene.render.filepath = str(out_path)


def build_transition_scene(clip_id, transparent=False):
    bpy.ops.wm.open_mainfile(filepath=str(SHRIMP_BLEND))
    clear_stage_and_lights()
    setup_underwater_world(transparent=transparent)
    rig = bpy.data.objects['Mantis_Shrimp_Rig']
    setup_lighting()
    bubble_mat = make_rainbow_bubble_material()
    cav_mat = make_cavitation_material()
    create_ambient_particles(count=40, seed=100 + clip_id)

    cam_data = bpy.data.cameras.new('Transition_Cam')
    cam_data.lens = 38
    cam = bpy.data.objects.new('Transition_Cam', cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    if clip_id == 1:
        # 1. Camera Punch: looks directly at camera, winds up, slow-mo cavitation strike, rainbow bubbles fill screen
        end_frame = 72
        cam.location = (-5.2, -0.15, 1.05)
        cam.rotation_euler = (Vector((-1.5, 0.0, 0.72)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        activate_nla_clip(rig, 'Mantis_Shrimp_Raptorial_Strike', start_frame=1, scale=1.50, repeat=1.0)
        rig.location = (0.3, 0.0, 0.0)
        rig.keyframe_insert('location', frame=1)
        rig.location = (-0.55, 0.0, 0.12)
        rig.keyframe_insert('location', frame=32)
        rig.location = (-0.35, 0.0, 0.08)
        rig.keyframe_insert('location', frame=72)

        create_cavitation_ring((-2.6, 0.0, 0.70), impact_frame=32, cav_mat=cav_mat, max_radius=1.55)
        create_bubble_burst((-2.6, 0.0, 0.70), 38, 32, 70, Vector((-2.4, 0.0, 0.1)), bubble_mat, seed=11, screen_fill=True)
        wav = SFX_DIR / 'sfx_01_camera_punch.wav'
        stem = '01_camera_punch'

    elif clip_id == 2:
        # 2. Side Punch: swims in from left, strikes to the right, pushing previous scene away
        end_frame = 72
        cam.location = (0.0, -5.8, 1.25)
        cam.rotation_euler = (Vector((0.0, 0.0, 0.70)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        activate_nla_clip(rig, 'Mantis_Shrimp_Raptorial_Strike', start_frame=14, scale=1.20, repeat=1.0)
        rig.rotation_euler = (0.0, 0.0, math.pi)
        rig.location = (-4.5, 0.0, 0.1)
        rig.keyframe_insert('location', frame=1)
        rig.location = (-0.8, 0.0, 0.0)
        rig.keyframe_insert('location', frame=26)
        rig.location = (0.2, 0.0, 0.05)
        rig.keyframe_insert('location', frame=36)
        rig.location = (-0.1, 0.0, 0.05)
        rig.keyframe_insert('location', frame=72)

        create_cavitation_ring((2.0, 0.0, 0.72), impact_frame=32, cav_mat=cav_mat, max_radius=1.5)
        create_bubble_burst((2.0, 0.0, 0.72), 36, 32, 70, Vector((3.2, 0.0, 0.15)), bubble_mat, seed=22, screen_fill=False)
        wav = SFX_DIR / 'sfx_02_side_punch.wav'
        stem = '02_side_punch'

    elif clip_id == 3:
        # 3. Double Punch: two rapid strikes producing overlapping waves of shimmering bubbles
        end_frame = 76
        cam.location = (-4.8, -1.8, 1.45)
        cam.rotation_euler = (Vector((-1.3, 0.0, 0.70)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        activate_nla_clip(rig, 'Mantis_Shrimp_Double_Strike', start_frame=1, scale=1.25, repeat=1.0)
        rig.location = (0.0, 0.0, 0.0)
        rig.keyframe_insert('location', frame=1)
        rig.location = (-0.25, 0.0, 0.08)
        rig.keyframe_insert('location', frame=27)
        rig.location = (-0.42, 0.0, 0.12)
        rig.keyframe_insert('location', frame=44)
        rig.location = (-0.20, 0.0, 0.06)
        rig.keyframe_insert('location', frame=76)

        create_cavitation_ring((-2.2, -0.4, 0.65), impact_frame=26, cav_mat=cav_mat, max_radius=1.25)
        create_cavitation_ring((-2.3, 0.4, 0.68), impact_frame=44, cav_mat=cav_mat, max_radius=1.45)
        create_bubble_burst((-2.2, -0.4, 0.65), 26, 26, 68, Vector((-1.6, -0.4, 0.2)), bubble_mat, seed=33)
        create_bubble_burst((-2.3, 0.4, 0.68), 32, 44, 75, Vector((-1.8, 0.4, 0.2)), bubble_mat, seed=34, screen_fill=True)
        wav = SFX_DIR / 'sfx_03_double_punch.wav'
        stem = '03_double_punch'

    elif clip_id == 4:
        # 4. Bubble Entrance: emerges through floating bubbles, introduces showcase, swims away
        end_frame = 84
        cam.location = (-4.6, -2.1, 1.40)
        cam.rotation_euler = (Vector((-0.8, 0.0, 0.70)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        activate_nla_clip(rig, 'Mantis_Shrimp_Swim', start_frame=1, scale=1.35, repeat=1.2)
        rig.location = (3.4, 0.8, -0.1)
        rig.keyframe_insert('location', frame=1)
        rig.location = (-0.2, 0.0, 0.15)
        rig.keyframe_insert('location', frame=34)
        rig.location = (-0.3, 0.0, 0.18)
        rig.keyframe_insert('location', frame=54)
        rig.location = (-5.2, -0.6, 0.35)
        rig.keyframe_insert('location', frame=84)

        create_bubble_burst((-1.2, 0.0, 0.4), 34, 2, 52, Vector((-0.2, 0.0, 0.9)), bubble_mat, seed=44, screen_fill=True)
        create_bubble_burst((-1.5, 0.0, 0.6), 24, 52, 83, Vector((-1.4, -0.3, 0.6)), bubble_mat, seed=45)
        wav = SFX_DIR / 'sfx_04_bubble_entrance.wav'
        stem = '04_bubble_entrance'

    elif clip_id == 5:
        # 5. Logo Reveal: punch creates iridescent bubble explosion revealing RepoRoulette Studio logo
        end_frame = 84
        cam.location = (-5.4, 0.0, 1.05)
        cam.rotation_euler = (Vector((-1.2, 0.0, 0.82)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        activate_nla_clip(rig, 'Mantis_Shrimp_Raptorial_Strike', start_frame=1, scale=1.35, repeat=1.0)
        rig.location = (0.4, 0.0, -0.15)
        rig.keyframe_insert('location', frame=1)
        rig.location = (-0.25, 0.0, -0.05)
        rig.keyframe_insert('location', frame=29)
        rig.location = (1.6, 0.0, -0.35)
        rig.keyframe_insert('location', frame=66)

        create_cavitation_ring((-2.2, 0.0, 0.65), impact_frame=29, cav_mat=cav_mat, max_radius=1.6)
        create_bubble_burst((-2.2, 0.0, 0.65), 38, 29, 78, Vector((-1.5, 0.0, 0.25)), bubble_mat, seed=55, screen_fill=True)
        create_reporoulette_logo((-2.35, 0.0, 1.05), reveal_frame=35)
        wav = SFX_DIR / 'sfx_05_logo_reveal.wav'
        stem = '05_logo_reveal'
    else:
        raise ValueError(f'Unknown clip_id: {clip_id}')

    suffix = '_alpha.webm' if transparent else '.mp4'
    out_path = OUT_DIR / f'{stem}{suffix}'
    configure_render_output(out_path, 1920, 1080, 24, end_frame, wav_path=wav, transparent=transparent)
    bpy.ops.render.render(animation=True)
    print('RENDERED', out_path)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--clips', type=int, nargs='+', default=[1, 2, 3, 4, 5])
    parser.add_argument('--alpha', action='store_true')
    parser.add_argument('--both', action='store_true')
    args = parser.parse_args(argv)

    modes = [False, True] if args.both else [args.alpha]
    for cid in args.clips:
        for trans in modes:
            build_transition_scene(cid, transparent=trans)


if __name__ == '__main__':
    main()
