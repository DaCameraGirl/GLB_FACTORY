"""Original sculpted, iridescent peacock mantis shrimp with articulated rig and clips."""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public' / 'creatures' / 'mantis_shrimp'
OUT.mkdir(parents=True, exist_ok=True)
random.seed(911208)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)


def make_iridescent_shell(name, base_col, edge_col, rough=0.26, metal=0.22, coat=0.72, use_tex=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*base_col, 1.0)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Coat Weight'].default_value = coat
    bs.inputs['Coat Roughness'].default_value = 0.09
    bs.inputs['IOR'].default_value = 1.52

    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.38
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (*base_col, 1.0)
    mix.inputs['B'].default_value = (*edge_col, 1.0)
    nt.links.new(lw.outputs['Facing'], mix.inputs['Factor'])

    if use_tex:
        tex_base = nt.nodes.new('ShaderNodeTexImage')
        tex_base.image = bpy.data.images.load(str(OUT / 'skin_base.png'))
        tex_base.image.colorspace_settings.name = 'sRGB'
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'OVERLAY'
        mul.inputs['Factor'].default_value = 0.55
        nt.links.new(mix.outputs['Result'], mul.inputs['A'])
        nt.links.new(tex_base.outputs['Color'], mul.inputs['B'])
        nt.links.new(mul.outputs['Result'], bs.inputs['Base Color'])

        tex_r = nt.nodes.new('ShaderNodeTexImage')
        tex_r.image = bpy.data.images.load(str(OUT / 'skin_roughness.png'))
        tex_r.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tex_r.outputs['Color'], bs.inputs['Roughness'])

        tex_n = nt.nodes.new('ShaderNodeTexImage')
        tex_n.image = bpy.data.images.load(str(OUT / 'skin_normal.png'))
        tex_n.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = 0.42
        nt.links.new(tex_n.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    else:
        nt.links.new(mix.outputs['Result'], bs.inputs['Base Color'])
    return m


# Vibrant peacock mantis shrimp palette: emerald-turquoise, violet-purple, electric cobalt, coral-orange
mat_shell = make_iridescent_shell('Peacock Emerald Shell', (0.04, 0.52, 0.44), (0.36, 0.12, 0.68), rough=0.22, metal=0.25, coat=0.80, use_tex=True)
mat_carapace = make_iridescent_shell('Peacock Carapace Armor', (0.05, 0.46, 0.50), (0.28, 0.08, 0.62), rough=0.20, metal=0.28, coat=0.85, use_tex=True)
mat_rim = make_iridescent_shell('Electric Violet Cobalt Rim', (0.14, 0.12, 0.68), (0.04, 0.65, 0.78), rough=0.18, metal=0.35, coat=0.85)
mat_coral = make_iridescent_shell('Coral Crimson Joint', (0.88, 0.24, 0.09), (0.95, 0.48, 0.12), rough=0.32, metal=0.08, coat=0.55)
mat_club = make_iridescent_shell('Calcified Ivory Club', (0.82, 0.78, 0.66), (0.92, 0.42, 0.22), rough=0.24, metal=0.05, coat=0.75)
mat_meral = make_iridescent_shell('Meral Saddle Spot', (0.06, 0.34, 0.88), (0.55, 0.10, 0.75), rough=0.18, metal=0.30, coat=0.90)
mat_cream = make_iridescent_shell('Pearl Ventral Plate', (0.68, 0.72, 0.60), (0.45, 0.58, 0.52), rough=0.45, metal=0.04, coat=0.25)
mat_eye = make_iridescent_shell('Compound Eye Facets', (0.07, 0.11, 0.16), (0.18, 0.52, 0.48), rough=0.12, metal=0.15, coat=0.95)
mat_eye_band = make_iridescent_shell('Trinocular Eye Midband', (0.12, 0.78, 0.62), (0.58, 0.18, 0.78), rough=0.14, metal=0.20, coat=0.95)
mat_pupil = make_iridescent_shell('Pseudopupil Core', (0.015, 0.015, 0.02), (0.03, 0.03, 0.05), rough=0.08, metal=0.10, coat=0.95)
mat_scale = make_iridescent_shell('Antennal Scale Emerald', (0.05, 0.62, 0.46), (0.88, 0.28, 0.10), rough=0.26, metal=0.18, coat=0.70)
mat_antenna = make_iridescent_shell('Sensory Antennules', (0.82, 0.20, 0.12), (0.95, 0.38, 0.16), rough=0.42, metal=0.05, coat=0.40)

parts = []


def remember(ob, bone_name):
    parts.append((ob, bone_name))
    return ob


def make_lofted_shell(name, rings_spec, mat, bone_name, n_radial=24, cap_ends=True):
    """Build a sculpted organic shell/segment from a list of (x, z_center, rx, ry_half, rz_top, rz_bot, arch_lip)."""
    bm = bmesh.new()
    rings = []
    for x, zc, wy, ztop, zbot, lip in rings_spec:
        ring = []
        for j in range(n_radial):
            a = math.tau * j / n_radial
            ca = math.cos(a)
            sa = math.sin(a)
            # Dorsal arch is fuller; ventral underside is flatter with flared lateral epimeral lip
            y = sa * wy
            if ca >= 0:
                z = zc + (ca ** 0.82) * ztop
            else:
                z = zc - ((-ca) ** 1.15) * zbot
            # Lateral epimeral flare near equator
            if abs(ca) < 0.35:
                y *= 1.0 + lip * (1.0 - abs(ca) / 0.35)
                z -= lip * 0.05 * (1.0 - abs(ca) / 0.35)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_radial):
            jn = (j + 1) % n_radial
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if cap_ends and len(rings) >= 2:
        c0 = bm.verts.new((rings_spec[0][0] - 0.03, 0.0, rings_spec[0][1]))
        c1 = bm.verts.new((rings_spec[-1][0] + 0.03, 0.0, rings_spec[-1][1]))
        for j in range(n_radial):
            jn = (j + 1) % n_radial
            bm.faces.new((c0, rings[0][jn], rings[0][j]))
            bm.faces.new((c1, rings[-1][j], rings[-1][jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    # Cylindrical/planar UV projection for clean texture mapping
    uv_layer = mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            uv_layer.data[li].uv = (v.x * 0.45 + 0.5, v.y * 0.8 + 0.5)
        poly.use_smooth = True

    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return remember(ob, bone_name)


def make_tube(name, pts, radii, mat, bone_name, n_seg=14, cap=True):
    """Build an articulated multi-point organic limb or antenna tube."""
    bm = bmesh.new()
    rings = []
    for idx, (p, r) in enumerate(zip(pts, radii)):
        p = Vector(p)
        if idx == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif idx == len(pts) - 1:
            t = (p - Vector(pts[-2])).normalized()
        else:
            t = (Vector(pts[idx + 1]) - Vector(pts[idx - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        ring = []
        for j in range(n_seg):
            a = math.tau * j / n_seg
            pos = p + (u * math.cos(a) + v * math.sin(a)) * r
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if cap:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return remember(ob, bone_name)


def make_sphere(name, loc, scale, mat, bone_name, seg=24, rings=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    ob.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return remember(ob, bone_name)


# 1. Sculpted Cephalothorax Carapace (tapered armored shield with flared lateral edges)
carapace_rings = [
    (-1.68, 0.72, 0.22, 0.16, 0.09, 0.05),
    (-1.45, 0.73, 0.34, 0.24, 0.13, 0.08),
    (-1.12, 0.74, 0.42, 0.30, 0.15, 0.10),
    (-0.75, 0.73, 0.45, 0.31, 0.16, 0.11),
    (-0.38, 0.71, 0.44, 0.29, 0.15, 0.10),
    (-0.14, 0.69, 0.41, 0.26, 0.13, 0.08),
]
make_lofted_shell('Cephalothorax Carapace', carapace_rings, mat_carapace, 'Body', n_radial=28)

# Rostral plate & dorsal carapace crest
make_lofted_shell(
    'Rostral Plate',
    [
        (-1.86, 0.74, 0.10, 0.04, 0.02, 0.02),
        (-1.72, 0.76, 0.18, 0.06, 0.03, 0.04),
        (-1.54, 0.77, 0.22, 0.07, 0.03, 0.04),
    ],
    mat_rim,
    'Head',
    n_radial=18,
)
make_sphere('Ventral Thorax Sternum', (-0.82, 0, 0.47), (0.72, 0.31, 0.13), mat_cream, 'Body', 24, 14)

# 2. Six Overlapping Abdominal Tergites with Cobalt/Violet Posterior Rims & Lateral Pleura
for i in range(6):
    x0 = -0.18 + i * 0.37
    taper = 1.0 - i * 0.065
    zc = 0.69 - i * 0.014
    bone_name = f'Abdomen_{i + 1:02d}'

    seg_rings = [
        (x0 - 0.06, zc, 0.38 * taper, 0.24 * taper, 0.12 * taper, 0.08),
        (x0 + 0.10, zc + 0.015, 0.43 * taper, 0.28 * taper, 0.13 * taper, 0.12),
        (x0 + 0.28, zc + 0.005, 0.44 * taper, 0.27 * taper, 0.12 * taper, 0.14),
        (x0 + 0.36, zc - 0.01, 0.41 * taper, 0.25 * taper, 0.11 * taper, 0.11),
    ]
    make_lofted_shell(f'Abdominal Tergite {i + 1}', seg_rings, mat_shell, bone_name, n_radial=26)

    # Electric violet-cobalt posterior rim band
    rim_rings = [
        (x0 + 0.31, zc + 0.002, 0.442 * taper, 0.276 * taper, 0.08 * taper, 0.14),
        (x0 + 0.37, zc - 0.008, 0.415 * taper, 0.255 * taper, 0.07 * taper, 0.12),
    ]
    make_lofted_shell(f'Tergite Posterior Rim {i + 1}', rim_rings, mat_rim, bone_name, n_radial=24)

    # Ventral sternite & coral lateral epimeral plates
    make_sphere(f'Ventral Sternite {i + 1}', (x0 + 0.15, 0, 0.46 - i * 0.012), (0.21, 0.29 * taper, 0.075), mat_cream, bone_name, 18, 12)
    for side in (-1, 1):
        y_lat = side * 0.36 * taper
        make_sphere(
            f'Lateral Epimeron {i + 1} {"L" if side < 0 else "R"}',
            (x0 + 0.16, y_lat, zc - 0.10),
            (0.22, 0.055, 0.12 * taper),
            mat_coral,
            bone_name,
            16,
            10,
            rot=(side * 0.22, 0.0, 0.0),
        )
        # Feathered swimming pleopods (swimmerets)
        make_tube(
            f'Pleopod {i + 1} {"L" if side < 0 else "R"}',
            [(x0 + 0.12, y_lat * 0.72, 0.47), (x0 + 0.20, y_lat * 0.92, 0.31), (x0 + 0.28, y_lat * 1.08, 0.18)],
            [0.048 * taper, 0.036 * taper, 0.010],
            mat_cream,
            bone_name,
            n_seg=10,
        )

# 3. Armored Telson & Broad Feathered Uropod Tail Fan
telson_rings = [
    (1.98, 0.60, 0.25, 0.12, 0.06, 0.06),
    (2.20, 0.58, 0.24, 0.11, 0.05, 0.08),
    (2.44, 0.55, 0.18, 0.07, 0.03, 0.06),
    (2.58, 0.53, 0.09, 0.03, 0.02, 0.02),
]
make_lofted_shell('Armored Telson', telson_rings, mat_shell, 'Tail', n_radial=22)

# Telson marginal spines
for side in (-1, 1):
    for k, (sx, sy) in enumerate([(2.46, 0.17), (2.56, 0.09)]):
        make_tube(
            f'Telson Spine {side}_{k}',
            [(sx - 0.06, side * sy * 0.8, 0.54), (sx + 0.10, side * sy * 1.15, 0.52)],
            [0.024, 0.004],
            mat_coral,
            'Tail',
            n_seg=8,
        )
    # Broad inner & outer uropod fan blades with coral/violet trim
    make_sphere(
        f'Uropod Outer Blade {"L" if side < 0 else "R"}',
        (2.34, side * 0.34, 0.52),
        (0.42, 0.19, 0.035),
        mat_rim,
        'Tail',
        24,
        14,
        rot=(side * 0.12, 0.06, side * 0.34),
    )
    make_sphere(
        f'Uropod Inner Blade {"L" if side < 0 else "R"}',
        (2.26, side * 0.22, 0.54),
        (0.36, 0.14, 0.032),
        mat_shell,
        'Tail',
        20,
        12,
        rot=(side * 0.08, 0.05, side * 0.18),
    )
    make_tube(
        f'Uropod Coral Margin {"L" if side < 0 else "R"}',
        [(2.02, side * 0.22, 0.54), (2.34, side * 0.44, 0.52), (2.68, side * 0.48, 0.50)],
        [0.024, 0.020, 0.008],
        mat_coral,
        'Tail',
        n_seg=10,
    )

# 4. Expressive Stalked Compound Eyes (with trinocular midband + pseudopupils) & Antennal Scales
for side in (-1, 1):
    tag = 'Left' if side < 0 else 'Right'
    eye_bone = f'{tag}_Eye'
    y0 = side * 0.15
    y_eye = side * 0.26
    eye_center = Vector((-1.92, y_eye, 1.04))

    make_tube(
        f'{tag} Eye Stalk',
        [(-1.74, y0, 0.78), (-1.83, side * 0.21, 0.91), eye_center],
        [0.045, 0.036, 0.042],
        mat_coral,
        eye_bone,
        n_seg=14,
    )
    make_sphere(f'{tag} Compound Eye', eye_center, (0.115, 0.095, 0.118), mat_eye, eye_bone, 28, 20)
    make_sphere(f'{tag} Trinocular Midband', eye_center + Vector((-0.008, 0, 0)), (0.120, 0.099, 0.026), mat_eye_band, eye_bone, 28, 12)
    # Three dark pseudopupils per eye (characteristic mantis shrimp depth-perception gaze)
    for pz in (-0.042, 0.0, 0.042):
        make_sphere(
            f'{tag} Pseudopupil {pz:+.2f}',
            eye_center + Vector((-0.096, side * 0.018, pz)),
            (0.018, 0.022, 0.018),
            mat_pupil,
            eye_bone,
            12,
            10,
        )

    # Broad emerald & coral-fringed antennal scales (scaphocerites)
    make_sphere(
        f'{tag} Antennal Scale',
        (-1.98, side * 0.34, 0.73),
        (0.28, 0.11, 0.022),
        mat_scale,
        'Head',
        20,
        12,
        rot=(side * 0.18, 0.10, side * 0.48),
    )
    make_tube(
        f'{tag} Antennal Scale Rim',
        [(-1.74, side * 0.22, 0.75), (-2.00, side * 0.40, 0.73), (-2.22, side * 0.44, 0.71)],
        [0.018, 0.015, 0.006],
        mat_coral,
        'Head',
        n_seg=8,
    )

    # Three articulated sensory antennules per side
    for a in range(3):
        p0 = (-1.80, side * (0.08 + a * 0.045), 0.77)
        p1 = (-2.05 - a * 0.04, side * (0.14 + a * 0.075), 0.83 + a * 0.05)
        p2 = (-2.34 - a * 0.09, side * (0.22 + a * 0.105), 0.90 + a * 0.09)
        make_tube(f'{tag} Antennule {a}', [p0, p1, p2], [0.015, 0.009, 0.002], mat_antenna, 'Head', n_seg=8)

# 5. Three Pairs of Articulated Walking Legs (Coxa -> Merus -> Carpus -> Dactyl)
for i in range(3):
    x = -0.58 + i * 0.42
    for side in (-1, 1):
        tag = 'L' if side < 0 else 'R'
        leg_bone = f'Leg_{tag}_{i + 1}'
        p_coxa = (x, side * 0.32, 0.50)
        p_knee = (x + 0.04, side * 0.54, 0.44)
        p_ankle = (x + 0.09, side * 0.66, 0.24)
        p_tip = (x - 0.02, side * 0.74, 0.03)
        make_tube(
            f'Walking Leg {tag}_{i + 1}',
            [p_coxa, p_knee, p_ankle, p_tip],
            [0.052, 0.040, 0.028, 0.005],
            mat_coral,
            leg_bone,
            n_seg=12,
        )
        make_sphere(f'Leg Joint {tag}_{i + 1}', p_knee, (0.046, 0.046, 0.046), mat_rim, leg_bone, 12, 10)

# 6. Powerful 3-Jointed Raptorial Striking Appendages (Shoulder -> Merus -> Propodus & Calcified Hammer Club)
for side in (-1, 1):
    tag = 'Left' if side < 0 else 'Right'
    b_sh = f'{tag}_Rap_Shoulder'
    b_me = f'{tag}_Rap_Merus'
    b_cl = f'{tag}_Rap_Club'

    p_shoulder = (-1.34, side * 0.26, 0.62)
    p_elbow = (-1.66, side * 0.46, 0.39)
    p_wrist = (-1.94, side * 0.48, 0.50)
    p_club = Vector((-2.06, side * 0.44, 0.52))

    # Heavy coral-crimson merus with electric cobalt meral saddle spot
    make_sphere(f'{tag} Rap Shoulder Joint', p_shoulder, (0.14, 0.12, 0.12), mat_coral, b_sh, 18, 14)
    make_tube(
        f'{tag} Rap Merus',
        [p_shoulder, (-1.50, side * 0.38, 0.49), p_elbow],
        [0.115, 0.128, 0.092],
        mat_coral,
        b_sh,
        n_seg=16,
    )
    make_sphere(f'{tag} Meral Saddle Spot', (-1.50, side * 0.46, 0.50), (0.095, 0.045, 0.085), mat_meral, b_sh, 18, 14)

    # Emerald/teal propodus forearm
    make_sphere(f'{tag} Rap Elbow', p_elbow, (0.105, 0.095, 0.105), mat_rim, b_me, 18, 14)
    make_tube(
        f'{tag} Rap Propodus',
        [p_elbow, (-1.81, side * 0.48, 0.45), p_wrist],
        [0.092, 0.086, 0.072],
        mat_shell,
        b_me,
        n_seg=16,
    )

    # Heavy calcified smashing dactyl club + coral rim + ventral serrations
    make_sphere(f'{tag} Calcified Hammer Club', p_club, (0.185, 0.095, 0.105), mat_club, b_cl, 24, 18)
    make_sphere(f'{tag} Club Coral Heel', p_club + Vector((-0.05, side * 0.01, -0.02)), (0.14, 0.088, 0.068), mat_coral, b_cl, 18, 14)
    for j in range(5):
        sx = -2.18 + j * 0.052
        make_tube(
            f'{tag} Dactyl Barb {j}',
            [(sx, side * 0.44, 0.44), (sx - 0.03, side * 0.44, 0.38)],
            [0.014, 0.002],
            mat_club,
            b_cl,
            n_seg=8,
        )

# 7. Build Articulated Armature Rig
arm_data = bpy.data.armatures.new('Stomatopod_Armature')
arm = bpy.data.objects.new('Mantis_Shrimp_Rig', arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')


def add_bone(name, p0, p1, parent=None):
    b = arm_data.edit_bones.new(name)
    b.head = p0
    b.tail = p1
    if parent:
        b.parent = arm_data.edit_bones[parent]
    return b


add_bone('Body', (-1.50, 0, 0.69), (-0.18, 0, 0.69))
add_bone('Head', (-1.50, 0, 0.72), (-1.95, 0, 0.75), 'Body')

for i in range(6):
    x0 = -0.18 + i * 0.37
    add_bone(f'Abdomen_{i + 1:02d}', (x0, 0, 0.68 - i * 0.01), (x0 + 0.37, 0, 0.68 - (i + 1) * 0.01), 'Body' if i == 0 else f'Abdomen_{i:02d}')
add_bone('Tail', (2.04, 0, 0.60), (2.64, 0, 0.52), 'Abdomen_06')

for side in (-1, 1):
    tag = 'Left' if side < 0 else 'Right'
    ltag = 'L' if side < 0 else 'R'
    add_bone(f'{tag}_Eye', (-1.74, side * 0.15, 0.78), (-1.94, side * 0.27, 1.08), 'Head')

    p_sh = (-1.34, side * 0.26, 0.62)
    p_el = (-1.66, side * 0.46, 0.39)
    p_wr = (-1.94, side * 0.48, 0.50)
    p_cl = (-2.18, side * 0.44, 0.52)
    add_bone(f'{tag}_Rap_Shoulder', p_sh, p_el, 'Body')
    add_bone(f'{tag}_Rap_Merus', p_el, p_wr, f'{tag}_Rap_Shoulder')
    add_bone(f'{tag}_Rap_Club', p_wr, p_cl, f'{tag}_Rap_Merus')

    for i in range(3):
        x = -0.58 + i * 0.42
        add_bone(f'Leg_{ltag}_{i + 1}', (x, side * 0.32, 0.50), (x - 0.02, side * 0.74, 0.03), 'Body')

bpy.ops.object.mode_set(mode='OBJECT')

for ob, bname in parts:
    vg = ob.vertex_groups.new(name=bname)
    vg.add([v.index for v in ob.data.vertices], 1.0, 'REPLACE')
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    ob.parent = arm

# 8. Author Expressive NLA Animation Clips
arm.animation_data_create()
bone_names = [pb.name for pb in arm.pose.bones]


def make_clip(name, frames, pose_fn):
    action = bpy.data.actions.new(name)
    arm.animation_data.action = action
    for f in frames:
        bpy.context.scene.frame_set(f)
        vals = pose_fn(f)
        for bn in bone_names:
            pb = arm.pose.bones[bn]
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = vals.get(bn, (0.0, 0.0, 0.0))
            pb.keyframe_insert(data_path='rotation_euler', group=bn)
    arm.animation_data.action = None
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 1, action)
    strip.action_frame_start = min(frames)
    strip.action_frame_end = max(frames)
    track.mute = True


def idle_pose(f):
    p = math.tau * (f - 1) / 72.0
    # Independent eye saccades (asymmetric curiosity)
    out = {
        'Head': (0.0, 0.025 * math.sin(p), 0.04 * math.sin(p * 0.5)),
        'Left_Eye': (0.06 * math.sin(p * 2.0), 0.18 * math.sin(p), 0.14 * math.cos(p * 1.3)),
        'Right_Eye': (-0.05 * math.cos(p * 1.7), -0.15 * math.sin(p + 0.9), -0.16 * math.cos(p + 0.6)),
        'Left_Rap_Shoulder': (0.0, 0.03 * math.sin(p), 0.0),
        'Right_Rap_Shoulder': (0.0, 0.03 * math.sin(p + 0.4), 0.0),
        'Left_Rap_Merus': (0.0, -0.04 * math.sin(p), 0.0),
        'Right_Rap_Merus': (0.0, -0.04 * math.sin(p + 0.4), 0.0),
    }
    for i in range(6):
        out[f'Abdomen_{i + 1:02d}'] = (0.0, 0.03 * math.sin(p - i * 0.4), 0.0)
    out['Tail'] = (0.0, 0.06 * math.sin(p - 2.4), 0.0)
    for i in range(3):
        out[f'Leg_L_{i + 1}'] = (0.03 * math.sin(p + i * 1.1), 0.0, 0.02 * math.cos(p + i))
        out[f'Leg_R_{i + 1}'] = (-0.03 * math.sin(p + i * 1.1 + 1.5), 0.0, -0.02 * math.cos(p + i))
    return out


def strike_pose(f):
    t = (f - 1) / 48.0
    # Windup (0.15..0.38) -> Lightning snap strike (0.40..0.48) -> Recoil settle
    if t < 0.38:
        w = max(0.0, (t - 0.12) / 0.26)
        cock = w * w
        snap = 0.0
    elif t < 0.48:
        cock = 0.0
        snap = math.sin(math.pi * (t - 0.38) / 0.10)
    else:
        cock = 0.0
        snap = max(0.0, 1.0 - (t - 0.48) / 0.25) * 0.25

    out = idle_pose(f)
    out['Body'] = (0.0, -0.08 * cock + 0.10 * snap, 0.0)
    out['Head'] = (0.0, -0.06 * cock + 0.05 * snap, 0.0)
    out['Left_Eye'] = (0.0, -0.10 * cock + 0.08 * snap, -0.08 * snap)
    out['Right_Eye'] = (0.0, -0.10 * cock + 0.08 * snap, 0.08 * snap)

    # Cock back then snap forward
    out['Left_Rap_Shoulder'] = (0.0, -0.35 * cock + 0.48 * snap, -0.22 * cock + 0.30 * snap)
    out['Right_Rap_Shoulder'] = (0.0, -0.35 * cock + 0.48 * snap, 0.22 * cock - 0.30 * snap)
    out['Left_Rap_Merus'] = (0.0, 0.45 * cock - 0.95 * snap, 0.0)
    out['Right_Rap_Merus'] = (0.0, 0.45 * cock - 0.95 * snap, 0.0)
    out['Left_Rap_Club'] = (0.0, 0.25 * cock - 0.55 * snap, 0.0)
    out['Right_Rap_Club'] = (0.0, 0.25 * cock - 0.55 * snap, 0.0)
    return out


def double_strike_pose(f):
    t = (f - 1) / 60.0
    # Left strike around t=0.35, Right strike around t=0.58
    l_snap = math.exp(-((t - 0.35) / 0.055) ** 2)
    r_snap = math.exp(-((t - 0.58) / 0.055) ** 2)
    l_cock = math.exp(-((t - 0.22) / 0.08) ** 2)
    r_cock = math.exp(-((t - 0.45) / 0.08) ** 2)

    out = idle_pose(f)
    out['Body'] = (0.06 * (l_snap - r_snap), 0.08 * (l_snap + r_snap), 0.09 * (r_snap - l_snap))
    out['Left_Rap_Shoulder'] = (0.0, -0.32 * l_cock + 0.55 * l_snap, -0.20 * l_cock + 0.32 * l_snap)
    out['Left_Rap_Merus'] = (0.0, 0.42 * l_cock - 1.05 * l_snap, 0.0)
    out['Left_Rap_Club'] = (0.0, 0.25 * l_cock - 0.55 * l_snap, 0.0)
    out['Right_Rap_Shoulder'] = (0.0, -0.32 * r_cock + 0.55 * r_snap, 0.20 * r_cock - 0.32 * r_snap)
    out['Right_Rap_Merus'] = (0.0, 0.42 * r_cock - 1.05 * r_snap, 0.0)
    out['Right_Rap_Club'] = (0.0, 0.25 * r_cock - 0.55 * r_snap, 0.0)
    return out


def swim_pose(f):
    p = math.tau * (f - 1) / 60.0
    out = {
        'Body': (0.04 * math.cos(p), 0.065 * math.sin(p), 0.045 * math.sin(p)),
        'Head': (0.0, -0.03 * math.sin(p), 0.04 * math.cos(p)),
        'Left_Eye': (0.0, 0.08 * math.sin(p), 0.06 * math.cos(p)),
        'Right_Eye': (0.0, -0.08 * math.sin(p), -0.06 * math.cos(p)),
        'Left_Rap_Shoulder': (0.0, -0.15, 0.12),
        'Right_Rap_Shoulder': (0.0, -0.15, -0.12),
        'Left_Rap_Merus': (0.0, 0.18, 0.0),
        'Right_Rap_Merus': (0.0, 0.18, 0.0),
    }
    for i in range(6):
        out[f'Abdomen_{i + 1:02d}'] = (0.0, 0.12 * math.sin(p - i * 0.62), 0.035 * math.cos(p - i * 0.55))
    out['Tail'] = (0.0, 0.22 * math.sin(p - 3.8), 0.0)
    for i in range(3):
        ph = p - i * 0.85
        out[f'Leg_L_{i + 1}'] = (0.14 * math.sin(ph), 0.08 * math.cos(ph), 0.12 * math.sin(ph))
        out[f'Leg_R_{i + 1}'] = (-0.14 * math.sin(ph), 0.08 * math.cos(ph), -0.12 * math.sin(ph))
    return out


make_clip('Mantis_Shrimp_Idle_Scan', list(range(1, 74, 4)), idle_pose)
make_clip('Mantis_Shrimp_Raptorial_Strike', list(range(1, 50, 2)), strike_pose)
make_clip('Mantis_Shrimp_Swim', list(range(1, 62, 3)), swim_pose)
make_clip('Mantis_Shrimp_Double_Strike', list(range(1, 62, 2)), double_strike_pose)
bpy.context.scene.frame_set(1)

# 9. Export Animated GLB
for ob in bpy.context.scene.objects:
    ob.select_set(ob.type in {'MESH', 'ARMATURE'})
bpy.context.view_layer.objects.active = arm
glb = OUT / 'mantis_shrimp_animated.glb'
bpy.ops.export_scene.gltf(
    filepath=str(glb),
    export_format='GLB',
    use_selection=True,
    export_animations=True,
    export_animation_mode='NLA_TRACKS',
    export_nla_strips=True,
    export_materials='EXPORT',
)

# 10. Save Clean Studio Portrait & Editable .blend Source
for ob in bpy.context.scene.objects:
    ob.select_set(False)

stage_mat = make_iridescent_shell('Underwater Studio Stage', (0.03, 0.09, 0.13), (0.02, 0.05, 0.08), rough=0.88, metal=0.0, coat=0.05)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0.015))
bpy.context.object.name = 'Studio_Floor'
bpy.context.object.data.materials.append(stage_mat)

target = Vector((0.0, 0.0, 0.62))
cam_data = bpy.data.cameras.new('Portrait_Camera')
cam = bpy.data.objects.new('Portrait_Camera', cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (-3.6, -4.8, 2.35)
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_data.lens = 45
bpy.context.scene.camera = cam

for name, loc, power, color in [
    ('Warm_Key', (-3.8, -3.2, 4.2), 1200, (1.0, 0.85, 0.72)),
    ('Teal_Rim', (2.2, 3.2, 3.6), 1750, (0.35, 0.92, 1.0)),
    ('Violet_Fill', (-2.0, 3.5, 2.4), 700, (0.72, 0.42, 1.0)),
]:
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = power
    ld.shape = 'DISK'
    ld.size = 3.8
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1200
scene.render.resolution_y = 800
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(OUT / 'mantis_shrimp_render.png')

# Save editable .blend before rendering so it stays clean
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'mantis_shrimp.blend'))
bpy.ops.render.render(write_still=True)
print('EXPORTED', glb)
