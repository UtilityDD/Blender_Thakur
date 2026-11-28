"""Episode 1 TV v2 — Scene 2: Kaulipara Dawn Warning inside TRUE 3D Bengal Courtyard Set!

Upgrades Scene 2 to full TV-Grade v2 standard:
  - Loads reusable `01_3D_Models/Asset_Library/Bengal_Courtyard_3D_Set.blend` (ZERO flat plates!)
  - Re-lights the 3D Bengal veranda, wet courtyard, and 3D Tulsi Mancha for Golden Bengal Dawn
    (warm directional dawn sun casting real shadows + soft sky bounce + Compositor Bloom + AgX)
  - Builds TV-Grade Sculpted Harnath's Wife & Village Elder with:
      * High-resolution anatomical heads (brow ridges, eye sockets, cheekbones, nostrils, ears)
      * Sculpted eyelids/lashes (`Blink`) + brows (`BrowRaise`) + contoured lips (`JawOpen`, `LipsWide`, `LipsRound`)
      * Articulated 5-finger sculpted hands (goodbye oval mitts!)
      * Full hierarchical Armatures (`Wife_TV_Armature`, `Elder_TV_Armature`)
      * Real Bengali audio lip-sync driven by `02b_Harnath_Wife.wav` & `02c_Villager_Shock.wav`
  - Renders 3 cinematic true-3D cameras with physical `f/2.8`–`f/4.0` Depth of Field on RTX 4060 GPU.

Outputs:
  - `05_Scene_Compositions/EP01_TV_V2_Sc02/EP01_Sc02_TV_V2.blend`
  - `05_Scene_Compositions/EP01_TV_V2_Sc02/{sc02v2_wide.png, sc02v2_wife_cu.png, sc02v2_elder_cu.png}`
  - `05_Scene_Compositions/EP01_TV_V2_Sc02/{sc02v2_wide.mp4, sc02v2_wife_cu.mp4, sc02v2_elder_cu.mp4}`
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
import build_bengal_3d_courtyard_set as set3d
import upgrade_charu_pagol_tv_rigs as tv
import studio_lipsync_engine as ls
import spec

ROOT = SCRIPTS.parent
STUDIO = Path(r"C:\Dipankar\Balak_Thakur_AI_Studio")
VO_DIR = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "02_Audio_Assets" / "Voiceover_Processed"
)
SET_BLEND = ROOT / "01_3D_Models" / "Asset_Library" / "Bengal_Courtyard_3D_Set.blend"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_TV_V2_Sc02"
FPS = 24
SECONDS = 9.0
FRAMES = int(FPS * SECONDS)


def _build_tv_wife(col):
    m_skin = spec.material("M_WifeV2_Skin", spec._srgb(0.84, 0.63, 0.48), roughness=0.50, bump_scale=52.0, bump_str=0.018, ao_dark=0.56)
    m_saree = spec.material("M_WifeV2_Saree", spec._srgb(0.96, 0.92, 0.85), roughness=0.70, bump_scale=70.0, bump_str=0.035, ao_dark=0.48)
    m_red = spec.material("M_WifeV2_Red", spec._srgb(0.75, 0.13, 0.12), roughness=0.62, ao_dark=0.46)
    m_hair = spec.material("M_WifeV2_Hair", spec._srgb(0.09, 0.06, 0.05), roughness=0.52, ao_dark=0.45)
    m_lips = spec.material("M_WifeV2_Lips", spec._srgb(0.70, 0.34, 0.30), roughness=0.44, ao_dark=0.58)
    m_gold = spec.material("M_WifeV2_Gold", spec._srgb(0.88, 0.68, 0.22), roughness=0.22, metallic=0.90, ao_dark=0.55)
    m_sclera = spec.material("M_V2_Sclera", spec.SCLERA, roughness=0.16, ao_dark=0.74)
    m_iris = spec.material("M_V2_Iris", spec.IRIS, roughness=0.14, ao_dark=0.80)
    m_pupil = spec.material("M_V2_Pupil", spec.PUPIL, roughness=0.08, ao_dark=0.90)
    m_cav = spec.material("M_V2_MouthCav", (0.10, 0.025, 0.025), roughness=0.72, ao_dark=0.30)

    arm = tv._create_standing_armature("Wife_TV_Armature", (-0.46, 0.14, 0.0), 22.0, 1.395, col)
    body_objs, head_objs = [], []

    bm_s = bmesh.new()
    st = (
        (0.02, 0.0, 0.222, 0.172), (0.35, -0.01, 0.190, 0.148), (0.72, -0.01, 0.160, 0.124),
        (0.95, -0.01, 0.145, 0.112), (1.14, -0.01, 0.162, 0.114), (1.23, 0.0, 0.156, 0.098),
        (1.275, 0.0, 0.118, 0.078), (1.300, 0.0, 0.058, 0.052),
    )
    sides = 36
    rings = [[bm_s.verts.new((math.cos(2 * math.pi * i / sides) * (rx + 0.008 * math.sin(8 * 2 * math.pi * i / sides + z * 4)), yc + math.sin(2 * math.pi * i / sides) * ry, z)) for i in range(sides)] for z, yc, rx, ry in st]
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_s.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    body_objs.append(spec.new_object("WifeV2_SareeBody", bm_s, col, m_saree))

    body_objs.append(spec.loft_tube("WifeV2_Collar", [(0.056 * math.cos(a), 0.052 * math.sin(a), 1.292) for a in [i * math.tau / 20 for i in range(21)]], [0.010] * 21, col, m_red, sides=10))
    aanchal = [(-0.145, -0.06, 0.86), (-0.04, -0.118, 1.02), (0.06, -0.114, 1.16), (0.11, -0.04, 1.26), (0.11, 0.08, 1.16)]
    body_objs.append(spec.loft_tube("WifeV2_Aanchal", aanchal, [(0.068, 0.014)] * 5, col, m_saree, sides=14))
    body_objs.append(spec.loft_tube("WifeV2_AanchalRed", [(x + 0.030, y - 0.009, z - 0.010) for x, y, z in aanchal], [(0.017, 0.010)] * 5, col, m_red, sides=10))
    body_objs.append(spec.loft_tube("WifeV2_Neck", [(0.0, 0.0, 1.27), (0.0, -0.005, 1.35)], [0.043, 0.038], col, m_skin, sides=20))

    # Sleeves + Urgent gesturing arms + Articulated 5-finger hands + Shankha-Pola bangles
    body_objs.append(spec.loft_tube("WifeV2_Sleeve_R", [(-0.115, -0.004, 1.235), (-0.165, -0.012, 1.195), (-0.188, -0.032, 1.135)], [0.056, 0.049, 0.043], col, m_saree, sides=16))
    body_objs.append(spec.loft_tube("WifeV2_Sleeve_L", [(0.115, -0.004, 1.235), (0.165, -0.010, 1.195), (0.188, -0.026, 1.135)], [0.056, 0.049, 0.043], col, m_saree, sides=16))
    body_objs.append(spec.loft_tube("WifeV2_Arm_R", [(-0.185, -0.030, 1.14), (-0.210, -0.065, 1.06), (-0.165, -0.17, 1.025), (-0.092, -0.25, 1.045)], [0.036, 0.032, 0.027, 0.022], col, m_skin, sides=16))
    body_objs.append(tv._sphere("WifeV2_Shankha_R", (-0.118, -0.228, 1.038), (0.027, 0.027, 0.010), col, m_saree))
    body_objs.append(tv._sphere("WifeV2_Pola_R", (-0.108, -0.238, 1.040), (0.027, 0.027, 0.009), col, m_red))
    body_objs.append(tv._sphere("WifeV2_Gold_R", (-0.100, -0.246, 1.042), (0.025, 0.025, 0.007), col, m_gold))
    body_objs.extend(tv._build_5finger_hand("WifeV2_Hand_R", (-0.085, -0.255, 1.046), -1.0, col, m_skin))

    body_objs.append(spec.loft_tube("WifeV2_Arm_L", [(0.184, -0.024, 1.14), (0.196, -0.05, 1.03), (0.155, -0.13, 0.945), (0.095, -0.17, 0.935)], [0.036, 0.032, 0.027, 0.022], col, m_skin, sides=16))
    body_objs.append(tv._sphere("WifeV2_Shankha_L", (0.122, -0.155, 0.938), (0.027, 0.027, 0.010), col, m_saree))
    body_objs.append(tv._sphere("WifeV2_Pola_L", (0.112, -0.160, 0.936), (0.027, 0.027, 0.009), col, m_red))
    body_objs.extend(tv._build_5finger_hand("WifeV2_Hand_L", (0.085, -0.175, 0.932), 1.0, col, m_skin))

    hc = (0.0, -0.008, 1.402)
    head_objs.append(tv._sculpt_anatomical_head("WifeV2_Head", hc, (0.074, 0.086, 0.098), 0.24, col, m_skin))
    head_objs.append(tv._sphere("WifeV2_Hair", (0.0, 0.004, 1.418), (0.078, 0.090, 0.097), col, m_hair))
    head_objs.append(tv._sphere("WifeV2_Bun", (0.0, 0.092, 1.390), (0.045, 0.042, 0.042), col, m_hair))
    b = tv._sphere("WifeV2_Bindi", (0.0, -0.092, 1.425), (0.0062, 0.0022, 0.0062), col, m_red)
    b.visible_shadow = False
    head_objs.append(b)
    head_objs.extend(tv._build_facial_features("WifeV2", hc, m_skin, m_hair, m_lips, m_sclera, m_iris, m_pupil, m_cav, col))

    for o in body_objs + head_objs:
        o.matrix_world = arm.matrix_world @ o.matrix_world
    tv._bind_parts_to_armature(arm, body_objs, head_objs)

    track = ls.analyze_wav(VO_DIR / "02b_Harnath_Wife.wav", fps=FPS, start_sec=0.0, max_seconds=SECONDS, seed=202)
    tv._apply_track("WifeV2", arm, track)
    return arm


def _build_tv_elder(col):
    m_skin = spec.material("M_EldV2_Skin", spec._srgb(0.76, 0.54, 0.39), roughness=0.54, bump_scale=50.0, bump_str=0.022, ao_dark=0.52)
    m_cloth = spec.material("M_EldV2_Cloth", spec._srgb(0.90, 0.85, 0.76), roughness=0.78, bump_scale=64.0, bump_str=0.04, ao_dark=0.46)
    m_gamcha = spec.material("M_EldV2_Gamcha", spec._srgb(0.64, 0.22, 0.14), roughness=0.76, ao_dark=0.45)
    m_hair = spec.material("M_EldV2_Hair", spec._srgb(0.28, 0.26, 0.25), roughness=0.62, ao_dark=0.46)
    m_lips = spec.material("M_EldV2_Lips", spec._srgb(0.58, 0.30, 0.26), roughness=0.48, ao_dark=0.54)
    m_sclera = spec.material("M_V2_Sclera", spec.SCLERA, roughness=0.16, ao_dark=0.74)
    m_iris = spec.material("M_V2_Iris", spec.IRIS, roughness=0.14, ao_dark=0.80)
    m_pupil = spec.material("M_V2_Pupil", spec.PUPIL, roughness=0.08, ao_dark=0.90)
    m_cav = spec.material("M_V2_MouthCav", (0.10, 0.025, 0.025), roughness=0.72, ao_dark=0.30)

    arm = tv._create_standing_armature("Elder_TV_Armature", (0.46, 0.14, 0.0), -26.0, 1.448, col)
    body_objs, head_objs = [], []

    bm_b = bmesh.new()
    st = (
        (0.02, 0.0, 0.175, 0.140), (0.45, 0.0, 0.168, 0.132), (0.82, -0.01, 0.172, 0.132),
        (1.08, -0.01, 0.185, 0.125), (1.22, 0.0, 0.194, 0.112), (1.295, 0.0, 0.148, 0.092), (1.335, 0.0, 0.068, 0.060),
    )
    sides = 32
    rings = [[bm_b.verts.new((math.cos(2 * math.pi * i / sides) * (rx + 0.007 * math.sin(6 * 2 * math.pi * i / sides + z * 5)), yc + math.sin(2 * math.pi * i / sides) * ry, z)) for i in range(sides)] for z, yc, rx, ry in st]
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_b.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    body_objs.append(spec.new_object("EldV2_Body", bm_b, col, m_cloth))
    body_objs.append(spec.loft_tube("EldV2_Collar", [(0.060 * math.cos(a), 0.056 * math.sin(a), 1.332) for a in [i * math.tau / 20 for i in range(21)]], [0.015] * 21, col, m_cloth, sides=10))
    body_objs.append(spec.loft_tube("EldV2_Gamcha", [(-0.115, 0.075, 1.26), (-0.115, -0.02, 1.31), (-0.12, -0.115, 1.15), (-0.12, -0.13, 0.92)], [(0.054, 0.014)] * 4, col, m_gamcha, sides=14))
    body_objs.append(spec.loft_tube("EldV2_Neck", [(0.0, 0.0, 1.315), (0.0, -0.005, 1.390)], [0.050, 0.046], col, m_skin, sides=20))

    for side, s in (("L", 1.0), ("R", -1.0)):
        pts = [(s * 0.145, -0.004, 1.255), (s * 0.195, -0.012, 1.225), (s * 0.225, -0.06, 1.09), (s * 0.185, -0.17, 1.03), (s * 0.115, -0.23, 1.05)]
        body_objs.append(spec.loft_tube(f"EldV2_Arm_{side}", pts, [0.062, 0.052, 0.042, 0.035, 0.028], col, m_cloth, sides=16))
        body_objs.extend(tv._build_5finger_hand(f"EldV2_Hand_{side}", (s * 0.105, -0.235, 1.055), s, col, m_skin))

    hc = (0.0, -0.008, 1.452)
    head_objs.append(tv._sculpt_anatomical_head("EldV2_Head", hc, (0.080, 0.092, 0.104), 0.18, col, m_skin))
    head_objs.append(tv._sphere("EldV2_Hair", (0.0, 0.004, 1.470), (0.084, 0.095, 0.102), col, m_hair))
    for side, s in (("L", 1.0), ("R", -1.0)):
        head_objs.append(spec.loft_tube(f"EldV2_Mustache_{side}", [(0.0, -0.096, 1.422), (s * 0.018, -0.093, 1.421), (s * 0.036, -0.085, 1.416)], [0.006, 0.007, 0.004], col, m_hair, sides=10))
    head_objs.extend(tv._build_facial_features("EldV2", hc, m_skin, m_hair, m_lips, m_sclera, m_iris, m_pupil, m_cav, col))

    for o in body_objs + head_objs:
        o.matrix_world = arm.matrix_world @ o.matrix_world
    tv._bind_parts_to_armature(arm, body_objs, head_objs)

    track = ls.analyze_wav(VO_DIR / "02c_Villager_Shock.wav", fps=FPS, start_sec=0.0, max_seconds=SECONDS, seed=203)
    tv._apply_track("EldV2", arm, track)
    return arm


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SET_BLEND))
    scene = bpy.context.scene
    cin._configure_render(scene, FRAMES)
    try:
        scene.eevee.taa_render_samples = 24
        scene.eevee.use_raytracing = True
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.view_settings.exposure = -0.05
    except Exception:
        pass

    # Re-light the 3D Bengal Courtyard Set for luminous Golden Bengal Dawn!
    world = scene.world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.72, 0.80, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.72
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    # Hide night lantern flame glow in bright morning (keep Tulsi diya softly lit!)
    lf = bpy.data.objects.get("Set_Lantern_Flame")
    if lf:
        lf.hide_render = True

    char_col = bpy.data.collections.new("EP01_Sc02_TV_V2_Chars")
    scene.collection.children.link(char_col)
    _build_tv_wife(char_col)
    _build_tv_elder(char_col)

    # Golden Dawn Directional Sun + Soft Courtyard Sky Bounce + Warm Rim
    ld_sun = bpy.data.lights.new("Light_DawnSun_V2", "SUN")
    ld_sun.color = (1.0, 0.86, 0.62)
    ld_sun.energy = 3.6
    lo_sun = bpy.data.objects.new("Light_DawnSun_V2", ld_sun)
    lo_sun.rotation_euler = (math.radians(48.0), math.radians(12.0), math.radians(38.0))
    char_col.objects.link(lo_sun)

    ld_fill = bpy.data.lights.new("Light_DawnBounce_V2", "AREA")
    ld_fill.color = (0.90, 0.95, 1.0)
    ld_fill.energy = 32.0
    ld_fill.size = 2.6
    lo_fill = bpy.data.objects.new("Light_DawnBounce_V2", ld_fill)
    lo_fill.location = (0.8, -2.4, 1.65)
    lo_fill.rotation_euler = (Vector((0.0, 0.2, 1.15)) - lo_fill.location).to_track_quat("-Z", "Y").to_euler()
    char_col.objects.link(lo_fill)

    set3d._setup_compositor_bloom(scene)

    def _cam(name, loc, tgt, lens, fdist, fstop):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.dof.use_dof = True
        cd.dof.focus_distance = fdist
        cd.dof.aperture_fstop = fstop
        co = bpy.data.objects.new(name, cd)
        char_col.objects.link(co)
        co.location = Vector(loc)
        co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
        return co

    c_wide = _cam("Cam_SC02V2_Wide", (-0.65, -2.70, 1.32), (0.05, 0.25, 1.12), 40.0, 2.95, 4.0)
    for f, loc in ((1, (-0.75, -2.75, 1.34)), (FRAMES, (0.55, -2.55, 1.30))):
        c_wide.location = Vector(loc)
        c_wide.rotation_euler = (Vector((0.05, 0.25, 1.12)) - c_wide.location).to_track_quat("-Z", "Y").to_euler()
        c_wide.keyframe_insert(data_path="location", frame=f)
        c_wide.keyframe_insert(data_path="rotation_euler", frame=f)

    c_wife = _cam("Cam_SC02V2_Wife_CU", (-0.18, -1.12, 1.37), (-0.45, 0.14, 1.35), 70.0, 1.28, 2.8)
    c_elder = _cam("Cam_SC02V2_Elder_CU", (0.16, -1.12, 1.42), (0.45, 0.14, 1.40), 70.0, 1.28, 2.8)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Sc02_TV_V2.blend"))

    for cam, st_name, mp4_name in (
        (c_wide, "sc02v2_wide.png", "sc02v2_wide.mp4"),
        (c_wife, "sc02v2_wife_cu.png", "sc02v2_wife_cu.mp4"),
        (c_elder, "sc02v2_elder_cu.png", "sc02v2_elder_cu.mp4"),
    ):
        scene.camera = cam
        cin._render_still_and_mp4(scene, 72, OUT_DIR / st_name, OUT_DIR / mp4_name)


if __name__ == "__main__":
    main()
