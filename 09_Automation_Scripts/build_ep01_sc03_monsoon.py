"""Episode 1 — Scene 3: Baidik Bari Monsoon & Pagol Mystic's Omen (Pure 3D Blender Pipeline).

Uses RTX GPU EEVEE rendering to build:
  1. EP01_Sc03A_Monsoon_Est.blend + ep01_sc03a_monsoon.mp4 (264 frames = 11.0s @ 24 FPS)
     Twilight monsoon rain over Baidik Bari courtyard with 3D falling rain streaks & Tulsi lamp glow.
  2. EP01_Sc03B_Pagol_Charu.blend + ep01_sc03_monsoon.glb + 3 camera clips (216f each @ 24 FPS):
     - Sculpted 3D Charubala Devi (white & crimson laal-paar Bengali saree with ghomta hood over head,
       sindoor line + bindi, shankha-pola bangles, warm veranda lantern lighting)
     - Sculpted 3D Pagol Mystic (wild flowing dark hair & beard, tattered earthy shoulder cloth,
       wide ecstatic eyes & open laughing omen expression, wet sheen in monsoon rain)
     - 3D slanted monsoon rain streaks falling across the courtyard
     - 3 Cinematic 3D Cameras: Cam_SC03_Wide, Cam_SC03_Pagol_CU, Cam_SC03_Charu_CU

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_sc03_monsoon.py
"""

import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "lokenath_parts"))
import build_ep01_cinematic_3d as cin
import spec

ROOT = SCRIPTS.parent
PLATES = Path(
    r"C:\Dipankar\Balak_Thakur_AI_Studio\04_Series_Param_Bismoy\03_Episodes"
    r"\Season_01_Ujanchar_Leela\Episode_01_Prophecies_and_Ancestral_Home\03_Visual_Assets\Plates"
)
PLATE_MONSOON = PLATES / "plate_3a_baidik_monsoon.jpg"

OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Scene3_Monsoon"
GLB_OUT = ROOT / "06_Render_Outputs" / "ep01_sc03_monsoon.glb"
FPS = 24


def _sphere(name, center, radii, col, mat, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for v in bm.verts:
        v.co = (cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz)
    o = spec.new_object(name, bm, col, mat)
    if parent:
        o.parent = parent
    return o


def _make_cam(name, loc, tgt, lens, col):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    co = bpy.data.objects.new(name, cd)
    col.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
    return co


def _add_3d_rain(col, count, x_rng, y_rng, z_rng, frame_end, seed=303):
    """3D slanted silver-blue monsoon rain streaks animated downward across the scene."""
    rng = random.Random(seed)
    mat = bpy.data.materials.new("M_Monsoon_Rain")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.76, 0.86, 1.0, 1.0)
    em.inputs["Strength"].default_value = 1.6
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    rain_root = bpy.data.objects.new("Monsoon_Rain_Root", None)
    col.objects.link(rain_root)

    for i in range(count):
        x0 = rng.uniform(*x_rng)
        y0 = rng.uniform(*y_rng)
        z0 = rng.uniform(*z_rng)
        length = rng.uniform(0.14, 0.28)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0022, radius2=0.0014, depth=length)
        me = bpy.data.meshes.new(f"RainDrop_{i}")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(f"RainDrop_{i}", me)
        ob.data.materials.append(mat)
        ob.rotation_euler = (0.0, math.radians(8.5), 0.0)
        ob.visible_shadow = False
        ob.parent = rain_root
        col.objects.link(ob)

        # Rapid falling cycle
        cycle = rng.randint(14, 22)
        phase = rng.randint(0, cycle - 1)
        z_top = z_rng[1] + 0.35
        z_bot = z_rng[0] - 0.25
        for f in range(1, frame_end + 1, 2):
            u = ((f + phase) % cycle) / float(cycle)
            ob.location = Vector((x0 - u * 0.22, y0, z_top - u * (z_top - z_bot)))
            ob.keyframe_insert(data_path="location", frame=f)


def _build_charu(col, frame_end):
    """Sculpted 3D Charubala Devi (Mother of Balak Thakur) in white & crimson laal-paar saree
    with traditional ghomta (hood) draped over her head, sindoor bindi, and warm wonder expression.
    """
    m_skin = spec.material("M_Charu_Skin", spec._srgb(0.86, 0.66, 0.51), roughness=0.52, bump_scale=48.0, bump_str=0.02, ao_dark=0.55)
    m_saree = spec.material("M_Charu_Saree", spec._srgb(0.95, 0.91, 0.84), roughness=0.72, bump_scale=68.0, bump_str=0.04, ao_dark=0.46)
    m_red = spec.material("M_Charu_Red", spec._srgb(0.75, 0.13, 0.12), roughness=0.64, ao_dark=0.45)
    m_hair = spec.material("M_Charu_Hair", spec._srgb(0.08, 0.06, 0.05), roughness=0.56, ao_dark=0.44)
    m_gold = spec.material("M_Charu_Gold", spec._srgb(0.88, 0.68, 0.22), roughness=0.25, metallic=0.88, ao_dark=0.55)
    m_sclera = spec.material("M_SC3_Sclera", spec.SCLERA, roughness=0.18, ao_dark=0.72)
    m_iris = spec.material("M_SC3_Iris", spec.IRIS, roughness=0.15, ao_dark=0.80)
    m_pupil = spec.material("M_SC3_Pupil", spec.PUPIL, roughness=0.10, ao_dark=0.90)
    m_lips = spec.material("M_Charu_Lips", spec._srgb(0.70, 0.34, 0.30), roughness=0.46, ao_dark=0.58)

    root = bpy.data.objects.new("Charu_Root", None)
    col.objects.link(root)
    root.location = Vector((-0.44, 0.14, 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(24.0))

    # 1. Flowing Bengali saree body with gentle shoulder slope
    bm_s = bmesh.new()
    stations = (
        (0.02, 0.00, 0.220, 0.172),
        (0.30, -0.01, 0.190, 0.148),
        (0.62, -0.01, 0.165, 0.128),
        (0.88, -0.01, 0.142, 0.110),
        (1.08, -0.01, 0.158, 0.114),
        (1.20, 0.00, 0.164, 0.102),
        (1.26, 0.00, 0.128, 0.082),
        (1.29, 0.00, 0.062, 0.054),
    )
    sides = 36
    rings = []
    for z, yc, rx, ry in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ca, sa = math.cos(ang), math.sin(ang)
            pleat = 0.008 * math.sin(ang * 8.0 + z * 4.0) * (1.0 - max(0.0, (z - 0.85) / 0.45))
            ring.append(bm_s.verts.new((ca * (rx + pleat), yc + sa * (ry + pleat), z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_s.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    spec.new_object("Charu_Saree_Body", bm_s, col, m_saree).parent = root

    # Draped crimson-bordered aanchal across chest
    aanchal = [(-0.15, -0.06, 0.86), (-0.04, -0.12, 1.02), (0.06, -0.115, 1.16), (0.11, -0.04, 1.26), (0.11, 0.08, 1.16)]
    spec.loft_tube("Charu_Aanchal", aanchal, [(0.066, 0.014)] * 5, col, m_saree, sides=14).parent = root
    spec.loft_tube("Charu_Aanchal_Red", [(x + 0.030, y - 0.009, z - 0.010) for x, y, z in aanchal], [(0.017, 0.010)] * 5, col, m_red, sides=10).parent = root

    # 2. Neck & Head Pivot
    spec.loft_tube("Charu_Neck", [(0.0, 0.0, 1.26), (0.0, -0.005, 1.34)], [0.044, 0.039], col, m_skin, sides=18).parent = root
    head_p = bpy.data.objects.new("Charu_Head_Pivot", None)
    col.objects.link(head_p)
    head_p.location = Vector((0.0, -0.008, 1.395))
    head_p.parent = root

    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=40, v_segments=28, radius=1.0)
    for v in bm_h.verts:
        ux, uy, uz = v.co
        jaw = spec.smoothstep(0.05, -0.95, uz)
        v.co = (ux * 0.072 * (1.0 - 0.25 * (jaw ** 1.3)), uy * 0.084 * (1.0 - 0.08 * jaw), uz * 0.096)
    spec.new_object("Charu_Head", bm_h, col, m_skin).parent = head_p
    _sphere("Charu_Hair", (0.0, 0.008, 0.014), (0.076, 0.088, 0.095), col, m_hair, head_p)

    # Traditional Bengali white saree Ghomta (hood) framing Charu's face + crimson front border!
    bm_g = bmesh.new()
    bmesh.ops.create_uvsphere(bm_g, u_segments=32, v_segments=24, radius=1.0)
    for v in bm_g.verts:
        ux, uy, uz = v.co
        # Open the front face (-Y) cleanly so her face & sindoor are framed gracefully
        if uy < -0.35 and uz > -0.65:
            uy = -0.35
        v.co = (ux * 0.095, uy * 0.104 + 0.018, uz * 0.114 + 0.010)
    spec.new_object("Charu_Ghomta_Hood", bm_g, col, m_saree).parent = head_p

    # Crimson laal-paar arch framing the front of the ghomta hood
    ghomta_arch = [
        (-0.082, -0.052, -0.095),
        (-0.088, -0.044, 0.010),
        (-0.062, -0.040, 0.092),
        (0.0, -0.042, 0.118),
        (0.062, -0.040, 0.092),
        (0.088, -0.044, 0.010),
        (0.082, -0.052, -0.095),
    ]
    spec.loft_tube("Charu_Ghomta_RedBorder", ghomta_arch, [(0.013, 0.008)] * 7, col, m_red, sides=10).parent = head_p

    # Sindoor bindi + parting line
    b_o = _sphere("Charu_Bindi", (0.0, -0.082, 0.022), (0.0062, 0.0024, 0.0062), col, m_red, head_p)
    b_o.visible_shadow = False
    s_o = _sphere("Charu_SindoorLine", (0.0, -0.064, 0.072), (0.0045, 0.018, 0.0045), col, m_red, head_p)
    s_o.visible_shadow = False

    # Serene wide eyes of wonder, brows, nose & gentle lips
    for side, sign in (("L", 1.0), ("R", -1.0)):
        cx, cy, cz = sign * 0.025, -0.071, 0.010
        _sphere(f"Charu_Eye_{side}_Sclera", (cx, cy, cz), (0.012, 0.009, 0.010), col, m_sclera, head_p)
        _sphere(f"Charu_Eye_{side}_Iris", (cx - sign * 0.001, cy - 0.0065, cz), (0.0066, 0.0038, 0.0066), col, m_iris, head_p)
        _sphere(f"Charu_Eye_{side}_Pupil", (cx - sign * 0.001, cy - 0.0090, cz), (0.0034, 0.0018, 0.0034), col, m_pupil, head_p)
        spec.loft_tube(
            f"Charu_Brow_{side}",
            [(cx - sign * 0.014, cy - 0.006, cz + 0.016), (cx, cy - 0.009, cz + 0.020), (cx + sign * 0.014, cy - 0.004, cz + 0.015)],
            [0.0020, 0.0026, 0.0015], col, m_hair, sides=8,
        ).parent = head_p
    spec.loft_tube("Charu_Nose", [(0.0, -0.079, 0.012), (0.0, -0.092, -0.010), (0.0, -0.089, -0.017)], [0.0052, 0.0068, 0.0056], col, m_skin, sides=12).parent = head_p
    spec.loft_tube("Charu_Mouth", [(-0.013, -0.078, -0.041), (0.0, -0.083, -0.042), (0.013, -0.078, -0.041)], [0.0026, 0.0036, 0.0026], col, m_lips, sides=10).parent = head_p

    # 3. Draped sleeves & arms (right hand gently holding her saree edge near chest, matching ref)
    spec.loft_tube("Charu_Sleeve_R", [(-0.12, -0.004, 1.225), (-0.168, -0.012, 1.19), (-0.19, -0.035, 1.13)], [0.056, 0.050, 0.044], col, m_saree, sides=16).parent = root
    spec.loft_tube("Charu_Sleeve_L", [(0.12, -0.004, 1.225), (0.168, -0.010, 1.19), (0.19, -0.028, 1.13)], [0.056, 0.050, 0.044], col, m_saree, sides=16).parent = root

    spec.loft_tube("Charu_Arm_R", [(-0.186, -0.032, 1.14), (-0.195, -0.08, 1.02), (-0.12, -0.17, 1.05), (-0.045, -0.16, 1.13)], [0.037, 0.033, 0.028, 0.023], col, m_skin, sides=16).parent = root
    _sphere("Charu_Shankha_R", (-0.075, -0.165, 1.105), (0.028, 0.028, 0.010), col, m_saree, root)
    _sphere("Charu_Pola_R", (-0.065, -0.164, 1.114), (0.028, 0.028, 0.009), col, m_red, root)
    _sphere("Charu_Hand_R", (-0.036, -0.155, 1.148), (0.022, 0.032, 0.014), col, m_skin, root)

    spec.loft_tube("Charu_Arm_L", [(0.184, -0.025, 1.14), (0.198, -0.05, 1.03), (0.155, -0.13, 0.94), (0.085, -0.16, 0.93)], [0.037, 0.033, 0.028, 0.023], col, m_skin, sides=16).parent = root
    _sphere("Charu_Shankha_L", (0.112, -0.150, 0.934), (0.028, 0.028, 0.010), col, m_saree, root)
    _sphere("Charu_Pola_L", (0.102, -0.154, 0.933), (0.028, 0.028, 0.009), col, m_red, root)
    _sphere("Charu_Gold_L", (0.094, -0.157, 0.932), (0.026, 0.026, 0.007), col, m_gold, root)
    _sphere("Charu_Hand_L", (0.070, -0.172, 0.928), (0.022, 0.032, 0.014), col, m_skin, root)

    for f in range(1, frame_end + 1, 24):
        t = (f - 1) / float(frame_end - 1)
        head_p.rotation_euler = (math.radians(1.8 * math.sin(t * math.tau)), 0.0, math.radians(-2.5 * math.cos(t * math.tau)))
        head_p.keyframe_insert(data_path="rotation_euler", frame=f)
    return root


def _build_pagol_mystic(col, frame_end):
    """Sculpted 3D Pagol Mystic (Ecstatic Rain-Soaked Prophet) matching plate_3b_pagol_rain.jpg:
    wild flowing dark locks & beard, bare rain-glistening chest with tattered earthy cloth slung
    over his left shoulder, wide shining eyes, and joyful open-mouthed omen delivery.
    """
    m_skin = spec.material("M_Pagol_Skin", spec._srgb(0.72, 0.49, 0.35), roughness=0.36, bump_scale=46.0, bump_str=0.025, ao_dark=0.50)
    m_cloth = spec.material("M_Pagol_Cloth", spec._srgb(0.48, 0.39, 0.29), roughness=0.82, bump_scale=72.0, bump_str=0.05, ao_dark=0.42)
    m_hair = spec.material("M_Pagol_Hair", spec._srgb(0.07, 0.06, 0.06), roughness=0.42, ao_dark=0.40)
    m_sclera = spec.material("M_SC3_Sclera", spec.SCLERA, roughness=0.18, ao_dark=0.72)
    m_iris = spec.material("M_SC3_Iris", spec.IRIS, roughness=0.15, ao_dark=0.80)
    m_pupil = spec.material("M_SC3_Pupil", spec.PUPIL, roughness=0.10, ao_dark=0.90)
    m_mouth = spec.material("M_Pagol_Mouth", spec._srgb(0.24, 0.08, 0.08), roughness=0.50, ao_dark=0.40)

    root = bpy.data.objects.new("Pagol_Mystic_Root", None)
    col.objects.link(root)
    root.location = Vector((0.46, 0.08, 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(-26.0))

    # 1. Lower tattered dhoti (z = 0.02 -> 0.84) + lean bare torso (z = 0.84 -> 1.32)
    bm_d = bmesh.new()
    d_st = ((0.02, 0.0, 0.165, 0.135), (0.45, 0.0, 0.160, 0.128), (0.84, -0.01, 0.162, 0.122))
    sides = 28
    rings = [[bm_d.verts.new((math.cos(2 * math.pi * i / sides) * rx, yc + math.sin(2 * math.pi * i / sides) * ry, z)) for i in range(sides)] for z, yc, rx, ry in d_st]
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_d.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    spec.new_object("Pagol_Dhoti", bm_d, col, m_cloth).parent = root

    bm_t = bmesh.new()
    t_st = (
        (0.82, -0.01, 0.150, 0.112),
        (1.04, -0.01, 0.172, 0.114),
        (1.20, 0.00, 0.186, 0.106),
        (1.28, 0.00, 0.138, 0.084),
        (1.32, 0.00, 0.062, 0.056),
    )
    rings = [[bm_t.verts.new((math.cos(2 * math.pi * i / sides) * rx, yc + math.sin(2 * math.pi * i / sides) * ry, z)) for i in range(sides)] for z, yc, rx, ry in t_st]
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_t.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    spec.new_object("Pagol_Torso", bm_t, col, m_skin).parent = root

    # Tattered earthy cloth slung diagonally over his left shoulder (+X) down to right hip (-X)
    shawl = [(-0.14, -0.08, 0.84), (-0.02, -0.118, 1.00), (0.09, -0.112, 1.16), (0.13, -0.02, 1.27), (0.12, 0.10, 1.12)]
    spec.loft_tube("Pagol_ShoulderCloth", shawl, [(0.068, 0.016)] * 5, col, m_cloth, sides=14).parent = root

    # 2. Neck & Head Pivot
    spec.loft_tube("Pagol_Neck", [(0.0, 0.0, 1.30), (0.0, -0.005, 1.375)], [0.048, 0.044], col, m_skin, sides=18).parent = root
    head_p = bpy.data.objects.new("Pagol_Head_Pivot", None)
    col.objects.link(head_p)
    head_p.location = Vector((0.0, -0.008, 1.438))
    head_p.parent = root

    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=40, v_segments=28, radius=1.0)
    for v in bm_h.verts:
        ux, uy, uz = v.co
        jaw = spec.smoothstep(0.05, -0.95, uz)
        v.co = (ux * 0.078 * (1.0 - 0.18 * (jaw ** 1.2)), uy * 0.090 * (1.0 - 0.08 * jaw), uz * 0.102)
    spec.new_object("Pagol_Head", bm_h, col, m_skin).parent = head_p

    # Wild flowing monsoon-soaked dark hair strands sweeping behind & around sides (+Y = back, -Y = face open!)
    _sphere("Pagol_Hair_Cap", (0.0, 0.012, 0.024), (0.088, 0.096, 0.102), col, m_hair, head_p)
    for idx, ang_deg in enumerate((-105, -82, -60, -38, -18, 0, 18, 38, 60, 82, 105)):
        a = math.radians(ang_deg)
        sx, sy = math.sin(a) * 0.088, math.cos(a) * 0.092
        strand = [
            (sx * 0.85, sy * 0.85 + 0.012, 0.072),
            (sx * 1.15, sy * 1.05 + 0.018, 0.005),
            (sx * 1.32, sy * 1.08 + 0.022, -0.090),
            (sx * 1.24, sy * 1.04 + 0.024, -0.160),
        ]
        spec.loft_tube(f"Pagol_HairLock_{idx}", strand, [0.022, 0.020, 0.015, 0.008], col, m_hair, sides=8).parent = head_p

    # Full rugged beard framing the open joyful mouth
    for side, sign in (("L", 1.0), ("R", -1.0)):
        spec.loft_tube(
            f"Pagol_BeardSide_{side}",
            [(sign * 0.068, -0.028, -0.015), (sign * 0.056, -0.062, -0.065), (sign * 0.022, -0.078, -0.108), (0.0, -0.076, -0.125)],
            [0.018, 0.022, 0.022, 0.014], col, m_hair, sides=10,
        ).parent = head_p
        spec.loft_tube(
            f"Pagol_Mustache_{side}",
            [(0.0, -0.090, -0.028), (sign * 0.022, -0.086, -0.030), (sign * 0.044, -0.074, -0.040)],
            [0.007, 0.008, 0.006], col, m_hair, sides=8,
        ).parent = head_p
        cx, cy, cz = sign * 0.028, -0.077, 0.014
        _sphere(f"Pagol_Eye_{side}_Sclera", (cx, cy, cz), (0.014, 0.010, 0.0125), col, m_sclera, head_p)
        _sphere(f"Pagol_Eye_{side}_Iris", (cx - sign * 0.001, cy - 0.0072, cz), (0.0065, 0.0038, 0.0065), col, m_iris, head_p)
        _sphere(f"Pagol_Eye_{side}_Pupil", (cx - sign * 0.001, cy - 0.0098, cz), (0.0034, 0.0018, 0.0034), col, m_pupil, head_p)
        spec.loft_tube(
            f"Pagol_Brow_{side}",
            [(cx - sign * 0.016, cy - 0.006, cz + 0.020), (cx, cy - 0.009, cz + 0.026), (cx + sign * 0.016, cy - 0.004, cz + 0.019)],
            [0.0032, 0.0038, 0.0022], col, m_hair, sides=8,
        ).parent = head_p
    spec.loft_tube("Pagol_Nose", [(0.0, -0.084, 0.016), (0.0, -0.100, -0.010), (0.0, -0.096, -0.018)], [0.0065, 0.0082, 0.0068], col, m_skin, sides=12).parent = head_p
    # Open ecstatic laughing/calling mouth
    _sphere("Pagol_OpenMouth", (0.0, -0.082, -0.052), (0.024, 0.012, 0.016), col, m_mouth, head_p)

    # 3. Expressive rain-soaked bare arms raised slightly in prophetic ecstasy
    for side, sign in (("L", 1.0), ("R", -1.0)):
        spec.loft_tube(
            f"Pagol_Arm_{side}",
            [
                (sign * 0.145, -0.004, 1.245),
                (sign * 0.195, -0.014, 1.210),
                (sign * 0.235, -0.07, 1.08),
                (sign * 0.205, -0.18, 1.06),
                (sign * 0.155, -0.25, 1.12),
            ],
            [0.054, 0.044, 0.036, 0.030, 0.025], col, m_skin, sides=16,
        ).parent = root
        _sphere(f"Pagol_Hand_{side}", (sign * 0.140, -0.275, 1.135), (0.026, 0.038, 0.016), col, m_skin, root)

    for f in range(1, frame_end + 1, 20):
        t = (f - 1) / float(frame_end - 1)
        s = math.sin(t * math.tau * 2.0)
        head_p.rotation_euler = (math.radians(-3.0 + 4.5 * s), math.radians(2.0 * s), math.radians(4.0 * math.cos(t * math.tau)))
        head_p.keyframe_insert(data_path="rotation_euler", frame=f)
    return root


def _fast_eevee(scene, frame_end):
    cin._configure_render(scene, frame_end)
    try:
        scene.eevee.taa_render_samples = 16
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.05
    except Exception:
        pass


def build_sc03a_monsoon():
    """Shot 3A (264 frames = 11.0s @ 24 FPS): Baidik Bari Monsoon Twilight Establishing Pan."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _fast_eevee(scene, 264)

    cam_y0 = -3.80
    cin._make_backdrop_card("SC03_Monsoon_BG", PLATE_MONSOON, cam_y0, y_pos=0.60, width_at_y0=3.45, aspect=16.0 / 9.0, strength=0.95, z_center=0.0)
    _add_3d_rain(scene.collection, 55, (-1.8, 1.8), (-0.8, 0.35), (-0.9, 1.1), 264, seed=301)
    cin._add_glowing_motes("TulsiGlow", 16, (1.0, 0.78, 0.32), 3.0, (0.35, 1.35), (-0.3, 0.3), (-0.6, 0.1), 264, seed=305, rise=0.18)

    cd = bpy.data.cameras.new("Cam_SC03A_Est")
    cd.lens = 48.0
    cam = bpy.data.objects.new("Cam_SC03A_Est", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (-0.18, cam_y0 + 0.08, 0.02), (-0.14, 0.60, 0.0)),
        (132, (0.02, cam_y0 + 0.30, 0.00), (0.04, 0.60, 0.0)),
        (264, (0.20, cam_y0 + 0.48, -0.02), (0.20, 0.60, -0.02)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Sc03A_Monsoon_Est.blend"))
    cin._render_still_and_mp4(scene, 132, OUT_DIR / "sc03a_monsoon_preview.png", OUT_DIR / "ep01_sc03a_monsoon.mp4")


def build_sc03b_pagol_charu():
    """Shot 3B (216 frames per camera @ 24 FPS): 3D Charubala Devi & 3D Pagol Mystic in the Monsoon Courtyard."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _fast_eevee(scene, 216)

    world = bpy.data.worlds.new("World_Monsoon_Twilight")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.30, 0.40, 0.62, 1.0)
    bg.inputs["Strength"].default_value = 0.24
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    col = bpy.data.collections.new("EP01_Scene3_Monsoon")
    scene.collection.children.link(col)

    cam_y0 = -2.85
    cin._make_backdrop_card("SC03_Courtyard_BG", PLATE_MONSOON, cam_y0, y_pos=1.65, width_at_y0=3.20, aspect=16.0 / 9.0, strength=0.90, z_center=0.92)

    _build_charu(col, 216)
    _build_pagol_mystic(col, 216)
    _add_3d_rain(col, 65, (-1.4, 1.4), (-1.1, 0.9), (0.15, 2.0), 216, seed=311)

    # Warm Golden Veranda Lantern Light (illuminating Charu on the left) + Cool Monsoon Moonlight Rim (on Pagol)
    ld_lamp = bpy.data.lights.new("Light_Veranda_Lantern", "POINT")
    ld_lamp.color = (1.0, 0.72, 0.34)
    ld_lamp.energy = 68.0
    ld_lamp.shadow_soft_size = 0.35
    lo_lamp = bpy.data.objects.new("Light_Veranda_Lantern", ld_lamp)
    lo_lamp.location = (-0.95, -0.85, 1.65)
    col.objects.link(lo_lamp)

    ld_moon = bpy.data.lights.new("Light_Monsoon_Sky", "SUN")
    ld_moon.color = (0.68, 0.80, 1.0)
    ld_moon.energy = 1.65
    lo_moon = bpy.data.objects.new("Light_Monsoon_Sky", ld_moon)
    lo_moon.rotation_euler = (math.radians(48.0), math.radians(-14.0), math.radians(-35.0))
    col.objects.link(lo_moon)

    ld_fill = bpy.data.lights.new("Light_Courtyard_Fill", "AREA")
    ld_fill.color = (0.95, 0.86, 0.74)
    ld_fill.energy = 20.0
    ld_fill.size = 1.8
    lo_fill = bpy.data.objects.new("Light_Courtyard_Fill", ld_fill)
    lo_fill.location = (0.2, -1.8, 1.45)
    lo_fill.rotation_euler = (Vector((0.0, 0.0, 1.1)) - lo_fill.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_fill)

    # 3 Cinematic 3D Cameras
    c_wide = _make_cam("Cam_SC03_Wide", (0.0, cam_y0, 1.08), (0.0, 0.10, 1.00), 44.0, col)
    c_pagol = _make_cam("Cam_SC03_Pagol_CU", (0.16, -1.32, 1.36), (0.44, 0.08, 1.32), 54.0, col)
    c_charu = _make_cam("Cam_SC03_Charu_CU", (-0.18, -1.32, 1.34), (-0.42, 0.12, 1.28), 54.0, col)

    for f, loc in ((1, (0.0, cam_y0, 1.08)), (216, (0.0, cam_y0 + 0.24, 1.06))):
        c_wide.location = Vector(loc)
        c_wide.rotation_euler = (Vector((0.0, 0.10, 1.00)) - c_wide.location).to_track_quat("-Z", "Y").to_euler()
        c_wide.keyframe_insert(data_path="location", frame=f)
        c_wide.keyframe_insert(data_path="rotation_euler", frame=f)

    scene.camera = c_wide
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Sc03B_Pagol_Charu.blend"))

    for cam, still_name, mp4_name in (
        (c_wide, "sc03_wide_preview.png", "ep01_sc03_wide.mp4"),
        (c_pagol, "sc03_pagol_cu.png", "ep01_sc03_pagol_cu.mp4"),
        (c_charu, "sc03_charu_cu.png", "ep01_sc03_charu_cu.mp4"),
    ):
        scene.camera = cam
        cin._render_still_and_mp4(scene, 72, OUT_DIR / still_name, OUT_DIR / mp4_name)

    for obj in bpy.data.objects:
        obj.select_set(obj.type == "MESH" and obj.name.startswith(("Charu_", "Pagol_")))
    bpy.ops.export_scene.gltf(filepath=str(GLB_OUT), export_format="GLB", use_selection=True, export_apply=True)
    print("Exported Scene 3 GLB:", GLB_OUT, GLB_OUT.stat().st_size)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not (OUT_DIR / "ep01_sc03a_monsoon.mp4").exists():
        build_sc03a_monsoon()
    build_sc03b_pagol_charu()


if __name__ == "__main__":
    main()
