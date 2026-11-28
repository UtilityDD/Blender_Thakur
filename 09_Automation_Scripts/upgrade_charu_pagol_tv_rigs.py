"""TV-Grade Upgrade 1B: Sculpted Anatomical Charubala Devi & Pagol Mystic
with Full Armatures, Articulated 5-Finger Hands, Facial Blendshapes & Bengali Lip-Sync.

Upgrades both characters from procedural primitives to studio-grade sculpted rigs:
  - High-res sculpted heads (brow ridge, recessed eye sockets, cheekbones, chin, ears, nostrils)
  - Hooded upper/lower eyelids + eyelashes with real `Blink` shape keys
  - Contoured upper & lower lips + inner mouth cavity with `JawOpen`, `LipsWide`, `LipsRound`
  - Sculpted eyebrows with `BrowRaise` shape keys
  - Articulated 5-finger sculpted hands (palm + thumb + 4 curved fingers)
  - Full hierarchical Armatures (`Charu_TV_Armature`, `Pagol_TV_Armature`)
  - Real Bengali audio lip-sync driven by `03b_Pagol_Omen.wav` & `03c_Charu_Wonder.wav` (10s each @ 24 FPS)
  - Physical Depth of Field (`f/2.8`) + AgX Medium High Contrast GPU EEVEE rendering

Outputs:
  - `01_3D_Models/Base_Meshes/charu_pagol_tv_rigged.blend`
  - `06_Render_Outputs/charu_pagol_tv_lipsync.glb`
  - `05_Scene_Compositions/EP01_TV_Upgrade/{pagol_tv_cu.png, charu_tv_cu.png, pagol_tv_lipsync.mp4, charu_tv_lipsync.mp4}`
"""

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "lokenath_parts"))
import build_ep01_cinematic_3d as cin
import build_ep01_sc03_monsoon as sc03
import studio_lipsync_engine as ls
import spec

ROOT = SCRIPTS.parent
STUDIO = Path(r"C:\Dipankar\Balak_Thakur_AI_Studio")
VO_DIR = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "02_Audio_Assets" / "Voiceover_Processed"
)
PLATE_MONSOON = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "03_Visual_Assets" / "Plates"
    / "plate_3a_baidik_monsoon.jpg"
)
BLEND_OUT = ROOT / "01_3D_Models" / "Base_Meshes" / "charu_pagol_tv_rigged.blend"
GLB_OUT = ROOT / "06_Render_Outputs" / "charu_pagol_tv_lipsync.glb"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_TV_Upgrade"
FPS = 24
SECONDS = 10.0
FRAMES = int(FPS * SECONDS)


def _sphere(name, center, radii, col, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for v in bm.verts:
        v.co = (cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz)
    return spec.new_object(name, bm, col, mat)


def _build_5finger_hand(prefix, origin, sign, col, mat):
    """Articulated 5-finger sculpted hand (palm + thumb + 4 curved fingers) in world space."""
    ox, oy, oz = origin
    objs = []
    # Sculpted palm
    objs.append(_sphere(f"{prefix}_Palm", (ox, oy - 0.015, oz), (0.022, 0.026, 0.011), col, mat))
    # 4 gracefully curved fingers
    for idx, (fx, flen) in enumerate(((-0.014, 0.036), (-0.005, 0.042), (0.005, 0.040), (0.014, 0.032))):
        pts = [
            (ox + fx * sign, oy - 0.034, oz + 0.002),
            (ox + fx * sign, oy - 0.034 - flen * 0.55, oz + 0.006),
            (ox + fx * sign, oy - 0.034 - flen, oz - 0.004),
        ]
        objs.append(spec.loft_tube(f"{prefix}_Finger_{idx}", pts, [0.0048, 0.0042, 0.0032], col, mat, sides=8))
    # Opposable thumb
    t_pts = [
        (ox - sign * 0.018, oy - 0.010, oz + 0.002),
        (ox - sign * 0.030, oy - 0.026, oz + 0.008),
        (ox - sign * 0.026, oy - 0.040, oz + 0.010),
    ]
    objs.append(spec.loft_tube(f"{prefix}_Thumb", t_pts, [0.0056, 0.0048, 0.0038], col, mat, sides=8))
    return objs


def _sculpt_anatomical_head(name, center, scale, jaw_taper, col, mat):
    """High-resolution sculpted head with brow ridge, eye sockets, cheekbones, and tapered chin."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=34, radius=1.0)
    cx, cy, cz = center
    sx, sy, sz = scale
    for v in bm.verts:
        x, y, z = v.co
        front = max(0.0, -y)
        jaw = spec.smoothstep(0.05, -0.95, z)
        x *= 1.0 - jaw_taper * (jaw ** 1.25)
        y *= 1.0 - 0.08 * jaw

        # Brow ridge + recessed eye sockets + soft cheekbones
        brow = math.exp(-((z - 0.24) ** 2) / 0.016) * math.exp(-(x * x) / 0.42) * front
        y -= 0.042 * brow
        for s in (-1.0, 1.0):
            sock = math.exp(-((x - s * 0.36) ** 2) / 0.032) * math.exp(-((z - 0.10) ** 2) / 0.018) * front
            y += 0.065 * sock
        cheek = math.exp(-((z + 0.12) ** 2) / 0.038) * math.exp(-((abs(x) - 0.54) ** 2) / 0.055) * front
        y -= 0.036 * cheek
        if z < -0.58 and y < 0.0:
            chin = spec.smoothstep(-0.58, -0.98, z) * math.exp(-(x * x) / 0.22)
            y -= 0.038 * chin
        v.co = (cx + x * sx, cy + y * sy, cz + z * sz)
    return spec.new_object(name, bm, col, mat)


def _create_standing_armature(name, loc, rot_z_deg, head_z, col):
    arm_data = bpy.data.armatures.new(name)
    arm_obj = bpy.data.objects.new(name, arm_data)
    col.objects.link(arm_obj)
    arm_obj.location = Vector(loc)
    arm_obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.18))
    add_bone("Spine", (0.0, 0.0, 0.18), (0.0, 0.0, 0.90), "Root")
    add_bone("Chest", (0.0, 0.0, 0.90), (0.0, 0.0, head_z - 0.14), "Spine")
    add_bone("Neck", (0.0, 0.0, head_z - 0.14), (0.0, -0.006, head_z - 0.06), "Chest")
    add_bone("Head", (0.0, -0.006, head_z - 0.06), (0.0, -0.008, head_z + 0.12), "Neck")
    add_bone("Jaw", (0.0, -0.015, head_z - 0.03), (0.0, -0.085, head_z - 0.06), "Head")
    for side, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"Shoulder_{side}", (s * 0.05, 0.0, head_z - 0.16), (s * 0.16, 0.0, head_z - 0.17), "Chest")
        add_bone(f"UpperArm_{side}", (s * 0.16, 0.0, head_z - 0.17), (s * 0.20, -0.05, head_z - 0.36), f"Shoulder_{side}")
        add_bone(f"Forearm_{side}", (s * 0.20, -0.05, head_z - 0.36), (s * 0.10, -0.18, head_z - 0.38), f"UpperArm_{side}")
        add_bone(f"Hand_{side}", (s * 0.10, -0.18, head_z - 0.38), (s * 0.08, -0.24, head_z - 0.38), f"Forearm_{side}")

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _bind_parts_to_armature(arm, body_objs, head_objs):
    bpy.context.view_layer.update()
    for objs, bname in ((body_objs, "Chest"), (head_objs, "Head")):
        pb = arm.pose.bones[bname]
        tail_inv = (arm.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.bone.length, 0.0))).inverted()
        for o in objs:
            o.parent = arm
            o.parent_type = "BONE"
            o.parent_bone = bname
            o.matrix_parent_inverse = tail_inv


def _build_facial_features(prefix, hc, m_skin, m_hair, m_lips, m_sclera, m_iris, m_pupil, m_cav, col, open_base=0.0):
    """Build sculpted eyes, eyelids, lashes, brows, nose, nostrils, upper/lower lips & mouth cavity
    plus TV shape keys (`JawOpen`, `LipsWide`, `LipsRound`, `Blink`, `BrowRaise`).
    """
    hx, hy, hz = hc
    objs = []
    # Sculpted nose bridge + nostril wings
    n_pts = [(hx, hy - 0.080, hz + 0.015), (hx, hy - 0.091, hz - 0.004), (hx, hy - 0.096, hz - 0.016)]
    objs.append(spec.loft_tube(f"{prefix}_Nose", n_pts, [0.0055, 0.0065, 0.0060], col, m_skin, sides=12))
    for side, s in (("L", 1.0), ("R", -1.0)):
        objs.append(_sphere(f"{prefix}_Ala_{side}", (hx + s * 0.009, hy - 0.086, hz - 0.017), (0.0055, 0.0065, 0.0048), col, m_skin))
        objs.append(_sphere(f"{prefix}_Ear_{side}", (hx + s * 0.075, hy + 0.008, hz - 0.005), (0.010, 0.017, 0.028), col, m_skin))

        cx, cy, cz = hx + s * 0.026, hy - 0.074, hz + 0.010
        objs.append(_sphere(f"{prefix}_Eye_{side}_Sclera", (cx, cy, cz), (0.012, 0.010, 0.0105), col, m_sclera))
        objs.append(_sphere(f"{prefix}_Eye_{side}_Iris", (cx - s * 0.001, cy - 0.0072, cz), (0.0065, 0.0040, 0.0065), col, m_iris))
        objs.append(_sphere(f"{prefix}_Eye_{side}_Pupil", (cx - s * 0.001, cy - 0.0098, cz), (0.0033, 0.0020, 0.0033), col, m_pupil))

        up_pts = [
            (cx - s * 0.014, cy - 0.004, cz - 0.001),
            (cx - s * 0.004, cy - 0.010, cz + 0.0072),
            (cx + s * 0.005, cy - 0.009, cz + 0.0068),
            (cx + s * 0.014, cy - 0.003, cz - 0.001),
        ]
        lid_u = spec.loft_tube(f"{prefix}_LidUp_{side}", up_pts, [0.0024, 0.0038, 0.0036, 0.0022], col, m_skin, sides=10)
        lash = spec.loft_tube(f"{prefix}_Lash_{side}", [(p[0], p[1] - 0.002, p[2] - 0.0018) for p in up_pts], [0.0010, 0.0015, 0.0014, 0.0009], col, m_hair, sides=8)
        ls.add_shape_key(lid_u, "Blink", lambda c: Vector((c.x, c.y - 0.002, c.z - 0.0115)))
        ls.add_shape_key(lash, "Blink", lambda c: Vector((c.x, c.y - 0.002, c.z - 0.0115)))
        objs.extend([lid_u, lash])

        lo_pts = [(cx - s * 0.013, cy - 0.004, cz - 0.003), (cx, cy - 0.009, cz - 0.007), (cx + s * 0.013, cy - 0.003, cz - 0.003)]
        objs.append(spec.loft_tube(f"{prefix}_LidLo_{side}", lo_pts, [0.0020, 0.0028, 0.0018], col, m_skin, sides=8))

        br_pts = [
            (cx - s * 0.016, cy - 0.008, cz + 0.016),
            (cx - s * 0.003, cy - 0.011, cz + 0.021),
            (cx + s * 0.015, cy - 0.004, cz + 0.015),
        ]
        brow = spec.loft_tube(f"{prefix}_Brow_{side}", br_pts, [0.0024, 0.0032, 0.0018], col, m_hair, sides=8)
        ls.add_shape_key(brow, "BrowRaise", lambda c: Vector((c.x, c.y, c.z + 0.0075)))
        objs.append(brow)

    # Contoured Upper Lip + Lower Lip + Inner Mouth Cavity with full viseme Shape Keys!
    mz = hz - 0.041
    up_lip_pts = [(hx - 0.017, hy - 0.079, mz + 0.002), (hx - 0.006, hy - 0.086, mz + 0.005), (hx + 0.006, hy - 0.086, mz + 0.005), (hx + 0.017, hy - 0.079, mz + 0.002)]
    lo_lip_pts = [(hx - 0.016, hy - 0.079, mz - 0.002 - open_base), (hx - 0.006, hy - 0.085, mz - 0.005 - open_base), (hx + 0.006, hy - 0.085, mz - 0.005 - open_base), (hx + 0.016, hy - 0.079, mz - 0.002 - open_base)]

    ulip = spec.loft_tube(f"{prefix}_UpperLip", up_lip_pts, [0.0024, 0.0038, 0.0038, 0.0024], col, m_lips, sides=10)
    llip = spec.loft_tube(f"{prefix}_LowerLip", lo_lip_pts, [0.0024, 0.0042, 0.0042, 0.0024], col, m_lips, sides=10)
    cav = _sphere(f"{prefix}_MouthCavity", (hx, hy - 0.080, mz - open_base * 0.5), (0.016, 0.010, 0.004 + open_base * 0.5), col, m_cav)

    ls.add_shape_key(ulip, "LipsWide", lambda c: Vector((hx + (c.x - hx) * 1.25, c.y + 0.002, c.z + 0.002)))
    ls.add_shape_key(ulip, "LipsRound", lambda c: Vector((hx + (c.x - hx) * 0.72, c.y - 0.005, c.z + 0.002)))
    ls.add_shape_key(llip, "JawOpen", lambda c: Vector((c.x, c.y + 0.004, c.z - 0.016)))
    ls.add_shape_key(llip, "LipsWide", lambda c: Vector((hx + (c.x - hx) * 1.25, c.y + 0.002, c.z + 0.002)))
    ls.add_shape_key(llip, "LipsRound", lambda c: Vector((hx + (c.x - hx) * 0.72, c.y - 0.005, c.z - 0.004)))
    ls.add_shape_key(cav, "JawOpen", lambda c: Vector((c.x, c.y - 0.003, mz + (c.z - mz) * 2.4 - 0.006)))
    objs.extend([ulip, llip, cav])
    return objs


def _apply_track(prefix, arm, track, beard_name=None):
    for obj_name in (f"{prefix}_LowerLip", f"{prefix}_MouthCavity"):
        ls.keyframe_shape_key(bpy.data.objects.get(obj_name), "JawOpen", track["jaw_open"], 1, 1.0)
    if beard_name:
        ls.keyframe_shape_key(bpy.data.objects.get(beard_name), "JawOpen", track["jaw_open"], 1, 1.0)
    for obj_name in (f"{prefix}_UpperLip", f"{prefix}_LowerLip"):
        ls.keyframe_shape_key(bpy.data.objects.get(obj_name), "LipsWide", track["lips_wide"], 1, 0.85)
        ls.keyframe_shape_key(bpy.data.objects.get(obj_name), "LipsRound", track["lips_round"], 1, 0.85)
    for side in ("L", "R"):
        ls.keyframe_shape_key(bpy.data.objects.get(f"{prefix}_LidUp_{side}"), "Blink", track["blink"], 1, 1.0)
        ls.keyframe_shape_key(bpy.data.objects.get(f"{prefix}_Lash_{side}"), "Blink", track["blink"], 1, 1.0)
        ls.keyframe_shape_key(bpy.data.objects.get(f"{prefix}_Brow_{side}"), "BrowRaise", track["brow_lift"], 1, 0.95)

    pb_chest = arm.pose.bones["Chest"]
    pb_head = arm.pose.bones["Head"]
    pb_chest.rotation_mode = "XYZ"
    pb_head.rotation_mode = "XYZ"
    for i in range(track["frames"]):
        f = i + 1
        t = i / float(FPS)
        pb_chest.rotation_euler = (math.radians(0.9 * math.sin(t * 1.5)), 0.0, 0.0)
        pb_chest.keyframe_insert(data_path="rotation_euler", frame=f)
        pb_head.rotation_euler = (track["head_pitch"][i], 0.0, track["head_yaw"][i])
        pb_head.keyframe_insert(data_path="rotation_euler", frame=f)


def build_tv_charu(col):
    m_skin = spec.material("M_CharuTV_Skin", spec._srgb(0.86, 0.66, 0.51), roughness=0.48, bump_scale=52.0, bump_str=0.018, ao_dark=0.56)
    m_saree = spec.material("M_CharuTV_Saree", spec._srgb(0.96, 0.92, 0.85), roughness=0.70, bump_scale=72.0, bump_str=0.035, ao_dark=0.48)
    m_red = spec.material("M_CharuTV_Red", spec._srgb(0.76, 0.13, 0.12), roughness=0.62, ao_dark=0.46)
    m_hair = spec.material("M_CharuTV_Hair", spec._srgb(0.08, 0.06, 0.05), roughness=0.50, ao_dark=0.45)
    m_lips = spec.material("M_CharuTV_Lips", spec._srgb(0.72, 0.34, 0.30), roughness=0.42, ao_dark=0.58)
    m_gold = spec.material("M_CharuTV_Gold", spec._srgb(0.88, 0.68, 0.22), roughness=0.22, metallic=0.90, ao_dark=0.55)
    m_sclera = spec.material("M_TV_Sclera", spec.SCLERA, roughness=0.16, ao_dark=0.74)
    m_iris = spec.material("M_TV_Iris", spec.IRIS, roughness=0.14, ao_dark=0.80)
    m_pupil = spec.material("M_TV_Pupil", spec.PUPIL, roughness=0.08, ao_dark=0.90)
    m_cav = spec.material("M_TV_MouthCav", (0.10, 0.025, 0.025), roughness=0.72, ao_dark=0.30)

    arm = _create_standing_armature("Charu_TV_Armature", (-0.44, 0.14, 0.0), 22.0, 1.395, col)
    body_objs = []
    head_objs = []

    # Sculpted saree torso & shoulders (local space around origin; moved to world via armature)
    bm_s = bmesh.new()
    st = (
        (0.02, 0.0, 0.220, 0.172), (0.35, -0.01, 0.188, 0.146), (0.72, -0.01, 0.158, 0.122),
        (0.95, -0.01, 0.144, 0.112), (1.14, -0.01, 0.162, 0.114), (1.23, 0.0, 0.156, 0.098),
        (1.275, 0.0, 0.118, 0.078), (1.300, 0.0, 0.058, 0.052),
    )
    sides = 36
    rings = [[bm_s.verts.new((math.cos(2 * math.pi * i / sides) * (rx + 0.007 * math.sin(8 * 2 * math.pi * i / sides + z * 4)), yc + math.sin(2 * math.pi * i / sides) * ry, z)) for i in range(sides)] for z, yc, rx, ry in st]
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_s.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    body_objs.append(spec.new_object("CharuTV_SareeBody", bm_s, col, m_saree))

    aanchal = [(-0.145, -0.06, 0.86), (-0.04, -0.118, 1.02), (0.06, -0.114, 1.16), (0.11, -0.04, 1.26), (0.11, 0.08, 1.16)]
    body_objs.append(spec.loft_tube("CharuTV_Aanchal", aanchal, [(0.068, 0.014)] * 5, col, m_saree, sides=14))
    body_objs.append(spec.loft_tube("CharuTV_AanchalRed", [(x + 0.030, y - 0.009, z - 0.010) for x, y, z in aanchal], [(0.017, 0.010)] * 5, col, m_red, sides=10))
    body_objs.append(spec.loft_tube("CharuTV_Neck", [(0.0, 0.0, 1.27), (0.0, -0.005, 1.35)], [0.043, 0.038], col, m_skin, sides=20))

    # Sleeves + Arms + Articulated 5-finger hands + Shankha-Pola bangles
    body_objs.append(spec.loft_tube("CharuTV_Sleeve_R", [(-0.115, -0.004, 1.235), (-0.165, -0.012, 1.195), (-0.188, -0.032, 1.135)], [0.056, 0.049, 0.043], col, m_saree, sides=16))
    body_objs.append(spec.loft_tube("CharuTV_Sleeve_L", [(0.115, -0.004, 1.235), (0.165, -0.010, 1.195), (0.188, -0.026, 1.135)], [0.056, 0.049, 0.043], col, m_saree, sides=16))
    body_objs.append(spec.loft_tube("CharuTV_Arm_R", [(-0.185, -0.030, 1.14), (-0.192, -0.08, 1.02), (-0.115, -0.165, 1.055), (-0.048, -0.155, 1.13)], [0.036, 0.032, 0.027, 0.022], col, m_skin, sides=16))
    body_objs.append(_sphere("CharuTV_Shankha_R", (-0.072, -0.160, 1.106), (0.027, 0.027, 0.010), col, m_saree))
    body_objs.append(_sphere("CharuTV_Pola_R", (-0.062, -0.159, 1.115), (0.027, 0.027, 0.009), col, m_red))
    body_objs.extend(_build_5finger_hand("CharuTV_Hand_R", (-0.040, -0.145, 1.138), -1.0, col, m_skin))

    body_objs.append(spec.loft_tube("CharuTV_Arm_L", [(0.184, -0.024, 1.14), (0.196, -0.05, 1.03), (0.150, -0.13, 0.945), (0.085, -0.158, 0.935)], [0.036, 0.032, 0.027, 0.022], col, m_skin, sides=16))
    body_objs.append(_sphere("CharuTV_Shankha_L", (0.110, -0.148, 0.938), (0.027, 0.027, 0.010), col, m_saree))
    body_objs.append(_sphere("CharuTV_Pola_L", (0.100, -0.152, 0.936), (0.027, 0.027, 0.009), col, m_red))
    body_objs.append(_sphere("CharuTV_Gold_L", (0.092, -0.155, 0.935), (0.025, 0.025, 0.007), col, m_gold))
    body_objs.extend(_build_5finger_hand("CharuTV_Hand_L", (0.074, -0.162, 0.932), 1.0, col, m_skin))

    # Sculpted Head + Ghomta Hood + Facial Rig
    hc = (0.0, -0.008, 1.402)
    head_objs.append(_sculpt_anatomical_head("CharuTV_Head", hc, (0.074, 0.086, 0.098), 0.25, col, m_skin))
    head_objs.append(_sphere("CharuTV_Hair", (0.0, 0.002, 1.416), (0.077, 0.089, 0.096), col, m_hair))

    # Sculpted Ghomta Saree Hood
    bm_g = bmesh.new()
    bmesh.ops.create_uvsphere(bm_g, u_segments=36, v_segments=24, radius=1.0)
    for v in bm_g.verts:
        ux, uy, uz = v.co
        if uy < -0.35 and uz > -0.68:
            uy = -0.35
        v.co = (ux * 0.096, uy * 0.106 + 0.012, uz * 0.116 + 1.412)
    head_objs.append(spec.new_object("CharuTV_Ghomta", bm_g, col, m_saree))
    arch = [(-0.084, -0.056, 1.305), (-0.090, -0.048, 1.410), (-0.064, -0.044, 1.494), (0.0, -0.046, 1.520), (0.064, -0.044, 1.494), (0.090, -0.048, 1.410), (0.084, -0.056, 1.305)]
    head_objs.append(spec.loft_tube("CharuTV_GhomtaRed", arch, [(0.013, 0.008)] * 7, col, m_red, sides=10))
    b = _sphere("CharuTV_Bindi", (0.0, -0.092, 1.425), (0.006, 0.0022, 0.006), col, m_red)
    b.visible_shadow = False
    s = _sphere("CharuTV_Sindoor", (0.0, -0.072, 1.474), (0.0042, 0.018, 0.0042), col, m_red)
    s.visible_shadow = False
    head_objs.extend([b, s])
    head_objs.extend(_build_facial_features("CharuTV", hc, m_skin, m_hair, m_lips, m_sclera, m_iris, m_pupil, m_cav, col))

    # Move all meshes to armature's world transform before bone-binding
    for o in body_objs + head_objs:
        o.matrix_world = arm.matrix_world @ o.matrix_world
    _bind_parts_to_armature(arm, body_objs, head_objs)

    track = ls.analyze_wav(VO_DIR / "03c_Charu_Wonder.wav", fps=FPS, start_sec=0.0, max_seconds=SECONDS, seed=302)
    _apply_track("CharuTV", arm, track)
    return arm


def build_tv_pagol(col):
    m_skin = spec.material("M_PagolTV_Skin", spec._srgb(0.72, 0.49, 0.35), roughness=0.34, bump_scale=46.0, bump_str=0.024, ao_dark=0.50)
    m_cloth = spec.material("M_PagolTV_Cloth", spec._srgb(0.46, 0.37, 0.28), roughness=0.82, bump_scale=72.0, bump_str=0.05, ao_dark=0.42)
    m_hair = spec.material("M_PagolTV_Hair", spec._srgb(0.07, 0.06, 0.06), roughness=0.40, ao_dark=0.40)
    m_lips = spec.material("M_PagolTV_Lips", spec._srgb(0.56, 0.28, 0.24), roughness=0.46, ao_dark=0.50)
    m_sclera = spec.material("M_TV_Sclera", spec.SCLERA, roughness=0.16, ao_dark=0.74)
    m_iris = spec.material("M_TV_Iris", spec.IRIS, roughness=0.14, ao_dark=0.80)
    m_pupil = spec.material("M_TV_Pupil", spec.PUPIL, roughness=0.08, ao_dark=0.90)
    m_cav = spec.material("M_TV_MouthCav", (0.10, 0.025, 0.025), roughness=0.72, ao_dark=0.30)

    arm = _create_standing_armature("Pagol_TV_Armature", (0.46, 0.08, 0.0), -24.0, 1.440, col)
    body_objs = []
    head_objs = []

    # Lower tattered dhoti + lean sculpted bare torso
    sides = 32
    bm_d = bmesh.new()
    d_st = ((0.02, 0.0, 0.165, 0.135), (0.45, 0.0, 0.160, 0.128), (0.84, -0.01, 0.162, 0.122))
    rings = [[bm_d.verts.new((math.cos(2 * math.pi * i / sides) * rx, yc + math.sin(2 * math.pi * i / sides) * ry, z)) for i in range(sides)] for z, yc, rx, ry in d_st]
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_d.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    body_objs.append(spec.new_object("PagolTV_Dhoti", bm_d, col, m_cloth))

    bm_t = bmesh.new()
    t_st = ((0.82, -0.01, 0.150, 0.112), (1.04, -0.01, 0.172, 0.114), (1.20, 0.0, 0.186, 0.106), (1.285, 0.0, 0.134, 0.082), (1.325, 0.0, 0.060, 0.054))
    rings = [[bm_t.verts.new((math.cos(2 * math.pi * i / sides) * rx, yc + math.sin(2 * math.pi * i / sides) * ry, z)) for i in range(sides)] for z, yc, rx, ry in t_st]
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_t.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    body_objs.append(spec.new_object("PagolTV_Torso", bm_t, col, m_skin))

    shawl = [(-0.14, -0.08, 0.84), (-0.02, -0.118, 1.00), (0.09, -0.112, 1.16), (0.13, -0.02, 1.27), (0.12, 0.10, 1.12)]
    body_objs.append(spec.loft_tube("PagolTV_Shawl", shawl, [(0.068, 0.016)] * 5, col, m_cloth, sides=14))
    body_objs.append(spec.loft_tube("PagolTV_Neck", [(0.0, 0.0, 1.30), (0.0, -0.005, 1.38)], [0.048, 0.044], col, m_skin, sides=20))

    # Expressive bare arms + Articulated 5-finger hands!
    for side, s in (("L", 1.0), ("R", -1.0)):
        pts = [(s * 0.142, -0.004, 1.245), (s * 0.194, -0.014, 1.210), (s * 0.232, -0.07, 1.08), (s * 0.200, -0.18, 1.06), (s * 0.155, -0.24, 1.12)]
        body_objs.append(spec.loft_tube(f"PagolTV_Arm_{side}", pts, [0.054, 0.044, 0.036, 0.030, 0.025], col, m_skin, sides=16))
        body_objs.extend(_build_5finger_hand(f"PagolTV_Hand_{side}", (s * 0.148, -0.245, 1.125), s, col, m_skin))

    # Sculpted Head + Wild Swept Hair Locks + Carved Wavy Beard with JawOpen Shape Key!
    hc = (0.0, -0.008, 1.442)
    head_objs.append(_sculpt_anatomical_head("PagolTV_Head", hc, (0.078, 0.090, 0.104), 0.18, col, m_skin))
    head_objs.append(_sphere("PagolTV_HairCap", (0.0, 0.004, 1.464), (0.088, 0.096, 0.102), col, m_hair))
    for idx, ang_deg in enumerate((-106, -84, -62, -40, -18, 0, 18, 40, 62, 84, 106)):
        a = math.radians(ang_deg)
        sx, sy = math.sin(a) * 0.088, math.cos(a) * 0.092
        strand = [(sx * 0.85, sy * 0.85 + 0.004, 1.514), (sx * 1.15, sy * 1.05 + 0.010, 1.448), (sx * 1.30, sy * 1.08 + 0.014, 1.355), (sx * 1.22, sy * 1.04 + 0.016, 1.285)]
        head_objs.append(spec.loft_tube(f"PagolTV_HairLock_{idx}", strand, [0.021, 0.019, 0.014, 0.007], col, m_hair, sides=8))

    # Carved full wavy beard (jaw-linked!)
    bm_b = bmesh.new()
    bmesh.ops.create_uvsphere(bm_b, u_segments=36, v_segments=22, radius=1.0)
    for v in bm_b.verts:
        ux, uy, uz = v.co
        front = max(0.0, -uy)
        wave = 0.006 * math.sin(ux * 20.0 + uz * 4.0) * front
        lift = 0.025 * (ux * ux) * max(0.0, uz + 0.2)
        v.co = (ux * 0.076 * (1.0 - 0.18 * max(0.0, -uz)), -0.058 + uy * 0.056 - wave, 1.345 + uz * 0.076 + lift)
    beard = spec.new_object("PagolTV_Beard", bm_b, col, m_hair)
    ls.add_shape_key(beard, "JawOpen", lambda c: Vector((c.x, c.y + 0.003, c.z - 0.014 * max(0.0, 1.0 - abs(c.x) / 0.08))))
    head_objs.append(beard)
    for side, s in (("L", 1.0), ("R", -1.0)):
        head_objs.append(spec.loft_tube(f"PagolTV_Mustache_{side}", [(0.0, -0.096, 1.410), (s * 0.022, -0.092, 1.408), (s * 0.044, -0.080, 1.398)], [0.0065, 0.0075, 0.005], col, m_hair, sides=8))

    head_objs.extend(_build_facial_features("PagolTV", hc, m_skin, m_hair, m_lips, m_sclera, m_iris, m_pupil, m_cav, col, open_base=0.003))

    for o in body_objs + head_objs:
        o.matrix_world = arm.matrix_world @ o.matrix_world
    _bind_parts_to_armature(arm, body_objs, head_objs)

    track = ls.analyze_wav(VO_DIR / "03b_Pagol_Omen.wav", fps=FPS, start_sec=0.0, max_seconds=SECONDS, seed=303)
    _apply_track("PagolTV", arm, track, beard_name="PagolTV_Beard")
    return arm


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cin._configure_render(scene, FRAMES)
    try:
        scene.eevee.taa_render_samples = 24
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.view_settings.exposure = -0.04
    except Exception:
        pass

    col = bpy.data.collections.new("Charu_Pagol_TV_Rigs")
    scene.collection.children.link(col)

    arm_charu = build_tv_charu(col)
    arm_pagol = build_tv_pagol(col)

    # Save reusable master TV rigs .blend + GLB
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    for o in bpy.data.objects:
        o.select_set(o in (arm_charu, arm_pagol) or o.parent in (arm_charu, arm_pagol))
    bpy.ops.export_scene.gltf(filepath=str(GLB_OUT), export_format="GLB", use_selection=True, export_apply=False)
    print("Saved Charu & Pagol TV Rigs:", BLEND_OUT, "GLB:", GLB_OUT.stat().st_size)

    # Stage monsoon twilight lighting + 3D rain + physical Depth of Field close-up cameras
    world = bpy.data.worlds.new("World_Monsoon_TV")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.24, 0.34, 0.56, 1.0)
    bg.inputs["Strength"].default_value = 0.24
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    cin._make_backdrop_card("BG_Monsoon", PLATE_MONSOON, -2.85, y_pos=1.65, width_at_y0=3.20, aspect=16.0 / 9.0, strength=0.85, z_center=0.92)
    sc03._add_3d_rain(col, 48, (-1.2, 1.2), (-0.8, 0.8), (0.6, 2.0), FRAMES, seed=333)

    # Warm Veranda Lantern Key + Cool Monsoon Rim + Soft Fill
    ld_lamp = bpy.data.lights.new("Light_Lantern_TV", "POINT")
    ld_lamp.color = (1.0, 0.72, 0.34)
    ld_lamp.energy = 74.0
    ld_lamp.shadow_soft_size = 0.35
    lo_lamp = bpy.data.objects.new("Light_Lantern_TV", ld_lamp)
    lo_lamp.location = (-0.90, -0.82, 1.65)
    col.objects.link(lo_lamp)

    ld_rim = bpy.data.lights.new("Light_MoonRim_TV", "AREA")
    ld_rim.color = (0.62, 0.80, 1.0)
    ld_rim.energy = 46.0
    ld_rim.size = 1.1
    lo_rim = bpy.data.objects.new("Light_MoonRim_TV", ld_rim)
    lo_rim.location = (0.95, 0.65, 1.85)
    lo_rim.rotation_euler = (Vector((0.2, 0.0, 1.35)) - lo_rim.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_rim)

    ld_fill = bpy.data.lights.new("Light_Fill_TV", "AREA")
    ld_fill.color = (0.95, 0.88, 0.78)
    ld_fill.energy = 22.0
    ld_fill.size = 1.6
    lo_fill = bpy.data.objects.new("Light_Fill_TV", ld_fill)
    lo_fill.location = (0.15, -1.70, 1.45)
    lo_fill.rotation_euler = (Vector((0.0, 0.0, 1.32)) - lo_fill.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_fill)

    def _dof_cam(name, loc, tgt, focus_dist):
        cd = bpy.data.cameras.new(name)
        cd.lens = 72.0
        cd.dof.use_dof = True
        cd.dof.focus_distance = focus_dist
        cd.dof.aperture_fstop = 2.8
        co = bpy.data.objects.new(name, cd)
        col.objects.link(co)
        co.location = Vector(loc)
        co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
        return co

    c_pagol = _dof_cam("Cam_Pagol_TV_CU", (0.14, -1.15, 1.39), (0.45, 0.08, 1.36), 1.24)
    c_charu = _dof_cam("Cam_Charu_TV_CU", (-0.16, -1.15, 1.36), (-0.43, 0.14, 1.33), 1.28)

    scene.camera = c_pagol
    cin._render_still_and_mp4(scene, 72, OUT_DIR / "pagol_tv_cu.png", OUT_DIR / "pagol_tv_lipsync.mp4")
    scene.camera = c_charu
    cin._render_still_and_mp4(scene, 72, OUT_DIR / "charu_tv_cu.png", OUT_DIR / "charu_tv_lipsync.mp4")


if __name__ == "__main__":
    main()
