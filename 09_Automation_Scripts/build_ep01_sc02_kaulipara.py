"""Episode 1 — Scene 2: Kaulipara Dawn & Padma River Warning (Pure 3D Blender Pipeline).

Builds:
  1. EP01_Sc02A_Kaulipara_Village.blend + ep01_sc02a_village.mp4 (13.0s = 312 frames @ 24 FPS)
     Golden sunrise pan across Kaulipara village on the Padma river with 3D golden morning motes.
  2. EP01_Sc02B_Tulsi_Warning.blend + ep01_sc02_kaulipara.glb + 3 camera clips (240f each @ 24 FPS):
     - Sculpted 3D Harnath's Wife (traditional Bengali white & red-bordered laal-paar saree,
       draped pallu, sindoor bindi, warm bangles, gesturing urgently toward the ground)
     - Sculpted 3D Village Elder (traditional dhoti, shoulder chadar, startled expression)
     - 3D courtyard ground fissure & glistening Padma water splash droplets near the Tulsi Mancha
     - 3 Cinematic 3D Cameras: Cam_SC02_Wide, Cam_SC02_Wife_CU, Cam_SC02_Villager_CU

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_sc02_kaulipara.py
"""

import math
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
PLATE_VILLAGE = PLATES / "plate_2a0_kaulipara_village.jpg"
PLATE_TULSI = PLATES / "plate_2a_house_tulsi_pan.jpg"

OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Scene2_Kaulipara"
GLB_OUT = ROOT / "06_Render_Outputs" / "ep01_sc02_kaulipara.glb"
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


def _build_harnath_wife(col, frame_end):
    """Sculpted 3D Bengali Matriarch (Harnath Shiromoni's Wife) in traditional white & crimson
    laal-paar saree, draped pallu, sindoor bindi, and urgent warning gesture.
    """
    m_skin = spec.material("M_Wife_Skin", spec._srgb(0.84, 0.63, 0.48), roughness=0.56, bump_scale=48.0, bump_str=0.02, ao_dark=0.55)
    m_saree = spec.material("M_Wife_SareeWhite", spec._srgb(0.95, 0.91, 0.83), roughness=0.72, bump_scale=68.0, bump_str=0.04, ao_dark=0.48)
    m_red = spec.material("M_Wife_RedBorder", spec._srgb(0.74, 0.14, 0.12), roughness=0.65, ao_dark=0.45)
    m_hair = spec.material("M_Wife_Hair", spec._srgb(0.09, 0.06, 0.05), roughness=0.58, ao_dark=0.45)
    m_gold = spec.material("M_Wife_Gold", spec._srgb(0.88, 0.68, 0.22), roughness=0.25, metallic=0.88, ao_dark=0.55)
    m_sclera = spec.material("M_Lokenath_Sclera", spec.SCLERA, roughness=0.18, ao_dark=0.72)
    m_iris = spec.material("M_Lokenath_Iris", spec.IRIS, roughness=0.15, ao_dark=0.80)
    m_pupil = spec.material("M_Lokenath_Pupil", spec.PUPIL, roughness=0.10, ao_dark=0.90)
    m_lips = spec.material("M_Wife_Lips", spec._srgb(0.68, 0.32, 0.28), roughness=0.48, ao_dark=0.58)

    root = bpy.data.objects.new("Harnath_Wife_Root", None)
    col.objects.link(root)
    root.location = Vector((-0.44, 0.10, 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(24.0))

    # 1. Flowing pleated Bengali saree skirt & blouse torso with smooth shoulder slope
    bm_s = bmesh.new()
    stations = (
        (0.02, 0.00, 0.225, 0.175),
        (0.28, -0.01, 0.195, 0.152),
        (0.58, -0.01, 0.168, 0.132),
        (0.86, -0.01, 0.142, 0.112),
        (1.06, -0.01, 0.160, 0.116),
        (1.18, 0.00, 0.168, 0.104),
        (1.245, 0.00, 0.132, 0.084),
        (1.280, 0.00, 0.064, 0.056),
    )
    sides = 36
    rings = []
    for z, yc, rx, ry in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ca, sa = math.cos(ang), math.sin(ang)
            pleat = 0.009 * math.sin(ang * 8.0 + z * 4.0) * (1.0 - max(0.0, (z - 0.85) / 0.45))
            ring.append(bm_s.verts.new((ca * (rx + pleat), yc + sa * (ry + pleat), z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_s.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    spec.new_object("Wife_Saree_Body", bm_s, col, m_saree).parent = root

    # Crimson blouse collar trim + wide draped Laal-Paar aanchal (white base + crimson border)
    spec.loft_tube(
        "Wife_Collar_Trim",
        [(0.056 * math.cos(a), 0.052 * math.sin(a), 1.275) for a in [i * math.tau / 20 for i in range(21)]],
        [0.011] * 21, col, m_red, sides=10,
    ).parent = root
    aanchal_pts = [
        (-0.155, -0.06, 0.86),
        (-0.045, -0.122, 1.00),
        (0.065, -0.118, 1.15),
        (0.115, -0.04, 1.255),
        (0.115, 0.085, 1.16),
    ]
    spec.loft_tube("Wife_Saree_Aanchal", aanchal_pts, [(0.068, 0.014)] * 5, col, m_saree, sides=14).parent = root
    border_pts = [(x + 0.032, y - 0.009, z - 0.010) for (x, y, z) in aanchal_pts]
    spec.loft_tube("Wife_Saree_PalluRed", border_pts, [(0.018, 0.010)] * 5, col, m_red, sides=10).parent = root

    # 2. Natural-length Neck & Head Pivot
    spec.loft_tube("Wife_Neck", [(0.0, 0.0, 1.255), (0.0, -0.005, 1.335)], [0.045, 0.040], col, m_skin, sides=18).parent = root
    head_p = bpy.data.objects.new("Wife_Head_Pivot", None)
    col.objects.link(head_p)
    head_p.location = Vector((0.0, -0.008, 1.392))
    head_p.parent = root

    # Sculpted graceful oval head
    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=40, v_segments=28, radius=1.0)
    for v in bm_h.verts:
        ux, uy, uz = v.co
        jaw = spec.smoothstep(0.04, -0.95, uz)
        v.co = (ux * 0.074 * (1.0 - 0.24 * (jaw ** 1.3)), uy * 0.086 * (1.0 - 0.08 * jaw), uz * 0.098)
    spec.new_object("Wife_Head", bm_h, col, m_skin).parent = head_p

    # Dark hair + traditional Bengali low chignon bun + soft saree pallu hood framing hair
    _sphere("Wife_Hair_Cap", (0.0, 0.008, 0.014), (0.079, 0.090, 0.098), col, m_hair, head_p)
    _sphere("Wife_Hair_Bun", (0.0, 0.092, -0.012), (0.046, 0.042, 0.042), col, m_hair, head_p)
    # Traditional crimson sindoor bindi on forehead
    b_o = _sphere("Wife_Bindi", (0.0, -0.084, 0.022), (0.0065, 0.0025, 0.0065), col, m_red, head_p)
    b_o.visible_shadow = False

    # Expressive eyes, arched brows, nose & speaking mouth
    for side, sign in (("L", 1.0), ("R", -1.0)):
        _sphere(f"Wife_Ear_{side}", (sign * 0.072, 0.006, -0.006), (0.010, 0.016, 0.026), col, m_skin, head_p)
        cx, cy, cz = sign * 0.026, -0.073, 0.010
        _sphere(f"Wife_Eye_{side}_Sclera", (cx, cy, cz), (0.0115, 0.009, 0.0095), col, m_sclera, head_p)
        _sphere(f"Wife_Eye_{side}_Iris", (cx - sign * 0.001, cy - 0.0065, cz), (0.0062, 0.0038, 0.0062), col, m_iris, head_p)
        _sphere(f"Wife_Eye_{side}_Pupil", (cx - sign * 0.001, cy - 0.0090, cz), (0.0032, 0.0018, 0.0032), col, m_pupil, head_p)
        spec.loft_tube(
            f"Wife_Brow_{side}",
            [(cx - sign * 0.014, cy - 0.006, cz + 0.015), (cx, cy - 0.009, cz + 0.019), (cx + sign * 0.014, cy - 0.004, cz + 0.014)],
            [0.0022, 0.0028, 0.0016], col, m_hair, sides=8,
        ).parent = head_p
    spec.loft_tube("Wife_Nose", [(0.0, -0.081, 0.012), (0.0, -0.094, -0.010), (0.0, -0.091, -0.018)], [0.0055, 0.0072, 0.0060], col, m_skin, sides=12).parent = head_p
    spec.loft_tube("Wife_Mouth", [(-0.014, -0.080, -0.042), (0.0, -0.085, -0.044), (0.014, -0.080, -0.042)], [0.0028, 0.0040, 0.0028], col, m_lips, sides=10).parent = head_p

    # 3. Blended blouse sleeves + arms + shankha-pola & gold bangles
    spec.loft_tube(
        "Wife_Sleeve_R",
        [(-0.120, -0.004, 1.225), (-0.168, -0.012, 1.195), (-0.195, -0.038, 1.135)],
        [0.056, 0.050, 0.044], col, m_saree, sides=16,
    ).parent = root
    spec.loft_tube(
        "Wife_Sleeve_L",
        [(0.120, -0.004, 1.225), (0.168, -0.010, 1.195), (0.192, -0.028, 1.135)],
        [0.056, 0.050, 0.044], col, m_saree, sides=16,
    ).parent = root

    arm_r = spec.loft_tube(
        "Wife_Arm_R",
        [(-0.190, -0.035, 1.145), (-0.215, -0.065, 1.06), (-0.175, -0.18, 1.02), (-0.095, -0.27, 1.04)],
        [0.038, 0.034, 0.029, 0.023], col, m_skin, sides=16,
    )
    arm_r.parent = root
    _sphere("Wife_Shankha_R", (-0.122, -0.240, 1.035), (0.029, 0.029, 0.011), col, m_saree, root)
    _sphere("Wife_Pola_R", (-0.112, -0.252, 1.036), (0.029, 0.029, 0.009), col, m_red, root)
    _sphere("Wife_Bangle_R", (-0.104, -0.262, 1.038), (0.027, 0.027, 0.008), col, m_gold, root)
    _sphere("Wife_Hand_R", (-0.075, -0.295, 1.045), (0.024, 0.036, 0.014), col, m_skin, root)

    arm_l = spec.loft_tube(
        "Wife_Arm_L",
        [(0.188, -0.026, 1.145), (0.205, -0.045, 1.05), (0.175, -0.12, 0.94), (0.115, -0.17, 0.92)],
        [0.038, 0.034, 0.029, 0.023], col, m_skin, sides=16,
    )
    arm_l.parent = root
    _sphere("Wife_Shankha_L", (0.138, -0.150, 0.926), (0.029, 0.029, 0.011), col, m_saree, root)
    _sphere("Wife_Pola_L", (0.128, -0.160, 0.924), (0.029, 0.029, 0.009), col, m_red, root)
    _sphere("Wife_Hand_L", (0.098, -0.188, 0.920), (0.024, 0.034, 0.014), col, m_skin, root)

    # Expressive speaking head & body cadence
    for f in range(1, frame_end + 1, 24):
        t = (f - 1) / float(frame_end - 1)
        s = math.sin(t * math.tau * 2.0)
        head_p.rotation_euler = (math.radians(2.5 * s), 0.0, math.radians(-3.5 * math.cos(t * math.tau)))
        head_p.keyframe_insert(data_path="rotation_euler", frame=f)

    return root


def _build_villager_elder(col, frame_end):
    """Sculpted 3D Rural Bengal Village Elder (shocked & attentive listener) in off-white
    dhoti, kurta, folded shoulder gamcha, grey-black hair & mustache.
    """
    m_skin = spec.material("M_Vil_Skin", spec._srgb(0.76, 0.54, 0.39), roughness=0.60, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    m_cloth = spec.material("M_Vil_Cloth", spec._srgb(0.89, 0.84, 0.74), roughness=0.80, bump_scale=64.0, bump_str=0.04, ao_dark=0.46)
    m_gamcha = spec.material("M_Vil_Gamcha", spec._srgb(0.62, 0.24, 0.16), roughness=0.78, ao_dark=0.45)
    m_hair = spec.material("M_Vil_Hair", spec._srgb(0.28, 0.26, 0.25), roughness=0.65, ao_dark=0.46)
    m_sclera = spec.material("M_Lokenath_Sclera", spec.SCLERA, roughness=0.18, ao_dark=0.72)
    m_iris = spec.material("M_Lokenath_Iris", spec.IRIS, roughness=0.15, ao_dark=0.80)
    m_pupil = spec.material("M_Lokenath_Pupil", spec.PUPIL, roughness=0.10, ao_dark=0.90)

    root = bpy.data.objects.new("Villager_Elder_Root", None)
    col.objects.link(root)
    root.location = Vector((0.46, 0.12, 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(-28.0))

    # Dhoti & kurta body with smooth rounded shoulder slope (standing z = 0.02 -> 1.335)
    bm_b = bmesh.new()
    stations = (
        (0.02, 0.00, 0.175, 0.140),
        (0.45, 0.00, 0.168, 0.132),
        (0.82, -0.01, 0.172, 0.132),
        (1.08, -0.01, 0.185, 0.125),
        (1.22, 0.00, 0.194, 0.112),
        (1.295, 0.00, 0.148, 0.092),
        (1.335, 0.00, 0.068, 0.060),
    )
    sides = 32
    rings = []
    for z, yc, rx, ry in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ca, sa = math.cos(ang), math.sin(ang)
            fold = 0.007 * math.sin(ang * 6.0 + z * 5.0)
            ring.append(bm_b.verts.new((ca * (rx + fold), yc + sa * (ry + fold), z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_b.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    spec.new_object("Vil_Body_Cloth", bm_b, col, m_cloth).parent = root

    # Kurta mandarin collar & wider woven terracotta gamcha draped over right shoulder (-X)
    spec.loft_tube(
        "Vil_Collar",
        [(0.060 * math.cos(a), 0.056 * math.sin(a), 1.332) for a in [i * math.tau / 20 for i in range(21)]],
        [0.015] * 21, col, m_cloth, sides=10,
    ).parent = root
    g_pts = [(-0.115, 0.075, 1.26), (-0.115, -0.02, 1.31), (-0.12, -0.115, 1.15), (-0.12, -0.13, 0.92)]
    spec.loft_tube("Vil_Gamcha", g_pts, [(0.054, 0.014)] * 4, col, m_gamcha, sides=14).parent = root

    # Natural-length Neck & Head Pivot
    spec.loft_tube("Vil_Neck", [(0.0, 0.0, 1.315), (0.0, -0.005, 1.390)], [0.050, 0.046], col, m_skin, sides=18).parent = root
    head_p = bpy.data.objects.new("Vil_Head_Pivot", None)
    col.objects.link(head_p)
    head_p.location = Vector((0.0, -0.008, 1.452))
    head_p.parent = root

    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=40, v_segments=28, radius=1.0)
    for v in bm_h.verts:
        ux, uy, uz = v.co
        jaw = spec.smoothstep(0.05, -0.95, uz)
        v.co = (ux * 0.080 * (1.0 - 0.18 * (jaw ** 1.2)), uy * 0.092 * (1.0 - 0.08 * jaw), uz * 0.104)
    spec.new_object("Vil_Head", bm_h, col, m_skin).parent = head_p
    _sphere("Vil_Hair", (0.0, 0.008, 0.018), (0.084, 0.095, 0.102), col, m_hair, head_p)

    for side, sign in (("L", 1.0), ("R", -1.0)):
        _sphere(f"Vil_Ear_{side}", (sign * 0.078, 0.006, -0.005), (0.011, 0.018, 0.028), col, m_skin, head_p)
        cx, cy, cz = sign * 0.029, -0.078, 0.012
        _sphere(f"Vil_Eye_{side}_Sclera", (cx, cy, cz), (0.012, 0.0095, 0.010), col, m_sclera, head_p)
        _sphere(f"Vil_Eye_{side}_Iris", (cx - sign * 0.001, cy - 0.0068, cz), (0.0062, 0.0038, 0.0062), col, m_iris, head_p)
        _sphere(f"Vil_Eye_{side}_Pupil", (cx - sign * 0.001, cy - 0.0092, cz), (0.0032, 0.0018, 0.0032), col, m_pupil, head_p)
        # Raised startled elder eyebrows
        spec.loft_tube(
            f"Vil_Brow_{side}",
            [(cx - sign * 0.015, cy - 0.006, cz + 0.019), (cx, cy - 0.009, cz + 0.024), (cx + sign * 0.015, cy - 0.004, cz + 0.017)],
            [0.0028, 0.0034, 0.0020], col, m_hair, sides=8,
        ).parent = head_p
        # Salt-and-pepper elder mustache
        spec.loft_tube(
            f"Vil_Mustache_{side}",
            [(0.0, -0.091, -0.032), (sign * 0.018, -0.089, -0.033), (sign * 0.036, -0.082, -0.038)],
            [0.0065, 0.0075, 0.0045], col, m_hair, sides=10,
        ).parent = head_p
    spec.loft_tube("Vil_Nose", [(0.0, -0.086, 0.014), (0.0, -0.101, -0.012), (0.0, -0.098, -0.020)], [0.007, 0.0085, 0.007], col, m_skin, sides=12).parent = head_p

    # Smoothly blended kurta sleeves & arms raised slightly in disbelief
    for side, sign in (("L", 1.0), ("R", -1.0)):
        spec.loft_tube(
            f"Vil_Arm_{side}",
            [
                (sign * 0.145, -0.004, 1.255),
                (sign * 0.195, -0.012, 1.225),
                (sign * 0.225, -0.06, 1.09),
                (sign * 0.185, -0.17, 1.03),
                (sign * 0.115, -0.24, 1.05),
            ],
            [0.062, 0.052, 0.042, 0.035, 0.028], col, m_cloth, sides=16,
        ).parent = root
        _sphere(f"Vil_Hand_{side}", (sign * 0.095, -0.265, 1.055), (0.028, 0.038, 0.016), col, m_skin, root)

    for f in range(1, frame_end + 1, 24):
        t = (f - 1) / float(frame_end - 1)
        s = math.sin(t * math.tau * 1.5)
        head_p.rotation_euler = (math.radians(-2.5 + 3.0 * s), 0.0, math.radians(3.0 * s))
        head_p.keyframe_insert(data_path="rotation_euler", frame=f)
    return root


def build_sc02a_village():
    """Shot 2A (312 frames = 13.0s @ 24 FPS): Kaulipara Village & Padma River Golden Dawn Pan."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cin._configure_render(scene, 312)

    cam_y0 = -3.80
    cin._make_backdrop_card("SC02_Village_BG", PLATE_VILLAGE, cam_y0, y_pos=0.60, width_at_y0=3.45, aspect=16.0 / 9.0, z_center=0.0)
    cin._add_glowing_motes("DawnMote", 24, (1.0, 0.94, 0.62), 2.4, (-1.5, 1.5), (-0.45, 0.35), (-0.7, 0.7), 312, seed=202, rise=0.14)

    cd = bpy.data.cameras.new("Cam_SC02A_Village")
    cd.lens = 48.0
    cam = bpy.data.objects.new("Cam_SC02A_Village", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (-0.20, cam_y0 + 0.10, 0.02), (-0.15, 0.60, 0.0)),
        (156, (0.02, cam_y0 + 0.32, 0.01), (0.04, 0.60, 0.0)),
        (312, (0.22, cam_y0 + 0.52, -0.01), (0.22, 0.60, -0.01)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Sc02A_Kaulipara_Village.blend"))
    cin._render_still_and_mp4(scene, 156, OUT_DIR / "sc02a_village_preview.png", OUT_DIR / "ep01_sc02a_village.mp4")


def build_sc02b_tulsi_warning():
    """Shot 2B (240 frames per camera @ 24 FPS): 3D Harnath's Wife & Village Elder at the Tulsi Courtyard."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cin._configure_render(scene, 240)
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.05
    except Exception:
        pass

    world = bpy.data.worlds.new("World_Kaulipara_Dawn")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.95, 0.86, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 0.28
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    col = bpy.data.collections.new("EP01_Scene2_Kaulipara")
    scene.collection.children.link(col)

    cam_y0 = -2.85
    cin._make_backdrop_card("SC02_Tulsi_Courtyard", PLATE_TULSI, cam_y0, y_pos=1.65, width_at_y0=3.20, aspect=16.0 / 9.0, strength=0.95, z_center=0.92)

    _build_harnath_wife(col, 240)
    _build_villager_elder(col, 240)

    # 3D Golden Dawn Sunlight + Soft Courtyard Fill + Rim
    ld_sun = bpy.data.lights.new("Light_Dawn_Sun", "SUN")
    ld_sun.color = (1.0, 0.88, 0.66)
    ld_sun.energy = 2.6
    lo_sun = bpy.data.objects.new("Light_Dawn_Sun", ld_sun)
    lo_sun.rotation_euler = (math.radians(52.0), math.radians(10.0), math.radians(38.0))
    col.objects.link(lo_sun)

    ld_fill = bpy.data.lights.new("Light_Courtyard_Fill", "AREA")
    ld_fill.color = (0.92, 0.96, 1.0)
    ld_fill.energy = 24.0
    ld_fill.size = 2.0
    lo_fill = bpy.data.objects.new("Light_Courtyard_Fill", ld_fill)
    lo_fill.location = (1.6, -1.8, 1.5)
    lo_fill.rotation_euler = (Vector((0.0, 0.0, 1.0)) - lo_fill.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_fill)

    cin._add_glowing_motes("CourtyardMote", 18, (1.0, 0.92, 0.58), 2.4, (-1.1, 1.1), (-0.3, 0.6), (0.35, 1.65), 240, seed=209, rise=0.22)

    # 3 Cinematic 3D Cameras (adjusted for refined head height & framing)
    c_wide = _make_cam("Cam_SC02_Wide", (0.0, cam_y0, 1.08), (0.0, 0.10, 1.00), 44.0, col)
    c_wife = _make_cam("Cam_SC02_Wife_CU", (-0.18, -1.35, 1.34), (-0.42, 0.08, 1.28), 54.0, col)
    c_vil = _make_cam("Cam_SC02_Villager_CU", (0.18, -1.35, 1.38), (0.44, 0.10, 1.34), 54.0, col)

    for f, loc in ((1, (0.0, cam_y0, 1.08)), (240, (0.0, cam_y0 + 0.26, 1.06))):
        c_wide.location = Vector(loc)
        c_wide.rotation_euler = (Vector((0.0, 0.10, 1.00)) - c_wide.location).to_track_quat("-Z", "Y").to_euler()
        c_wide.keyframe_insert(data_path="location", frame=f)
        c_wide.keyframe_insert(data_path="rotation_euler", frame=f)

    scene.camera = c_wide
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Sc02B_Tulsi_Warning.blend"))
    print("Saved Scene 2 master blend:", OUT_DIR / "EP01_Sc02B_Tulsi_Warning.blend")

    # Render stills + 240-frame MP4 for each of the 3 cameras
    for cam, still_name, mp4_name in (
        (c_wide, "sc02_wide_preview.png", "ep01_sc02_wide.mp4"),
        (c_wife, "sc02_wife_cu.png", "ep01_sc02_wife_cu.mp4"),
        (c_vil, "sc02_villager_cu.png", "ep01_sc02_villager_cu.mp4"),
    ):
        scene.camera = cam
        cin._render_still_and_mp4(scene, 72, OUT_DIR / still_name, OUT_DIR / mp4_name)

    # Export Scene 2 interactive 3D GLB
    for obj in bpy.data.objects:
        obj.select_set(obj.type == "MESH" and obj.name.startswith(("Wife_", "Vil_")))
    bpy.ops.export_scene.gltf(filepath=str(GLB_OUT), export_format="GLB", use_selection=True, export_apply=True)
    print("Exported Scene 2 GLB:", GLB_OUT, GLB_OUT.stat().st_size)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not (OUT_DIR / "ep01_sc02a_village.mp4").exists():
        build_sc02a_village()
    build_sc02b_tulsi_warning()


if __name__ == "__main__":
    main()
