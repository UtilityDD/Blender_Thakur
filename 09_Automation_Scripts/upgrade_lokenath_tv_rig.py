"""TV-Grade Upgrade 1A: Baba Lokenath Full Armature + Facial Blendshapes + Bengali Lip-Sync.

Builds on our 11-part sculpted Baba Lokenath (`lokenath_parts/*`) and upgrades him with:
  1. Hierarchical TV Armature (`Lokenath_TV_Armature`: Root, Spine, Chest, Neck, Head, Jaw,
     Shoulder_L/R, UpperArm_L/R, Forearm_L/R, Hand_L/R)
  2. Inner dark mouth cavity (`Lokenath_MouthCavity`) + real Blender Shape Keys on:
     - `Lokenath_LowerLip` (`JawOpen`, `LipsWide`, `LipsRound`)
     - `Lokenath_Beard_Main` (`JawOpen` — chin & beard drop naturally with speech!)
     - `Lokenath_LidUp_L/R` & `Lokenath_Lash_L/R` (`Blink` — serene meditative blinks!)
     - `Lokenath_Brow_L/R` (`BrowRaise` — compassionate emphasis on prophecy lines!)
  3. Audio-driven Bengali lip-sync from real `01b_Lokenath_Prophecy.wav` (first 10.0s = 240f @ 24 FPS)
  4. Saves:
     - `01_3D_Models/Base_Meshes/lokenath_tv_rigged.blend`
     - `06_Render_Outputs/lokenath_tv_lipsync.glb`
     - `05_Scene_Compositions/EP01_TV_Upgrade/lokenath_tv_lipsync.mp4` + `lokenath_tv_cu.png`
       (GPU EEVEE + physical Depth of Field bokeh + warm dhuni rim lighting)

Run:
  blender -b -P 09_Automation_Scripts/upgrade_lokenath_tv_rig.py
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
import studio_lipsync_engine as ls
import spec
import part_01_torso
import part_02_head
import part_03_eyes
import part_04_nose_mouth
import part_05_hair
import part_06_beard
import part_07_neck
import part_08_arm_right
import part_09_arm_left
import part_10_legs_robe
import part_11_props

ROOT = SCRIPTS.parent
STUDIO = Path(r"C:\Dipankar\Balak_Thakur_AI_Studio")
VO_LOK = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "02_Audio_Assets" / "Voiceover_Processed"
    / "01b_Lokenath_Prophecy.wav"
)
PLATE_DHUNI = (
    STUDIO / "04_Series_Param_Bismoy" / "03_Episodes" / "Season_01_Ujanchar_Leela"
    / "Episode_01_Prophecies_and_Ancestral_Home" / "03_Visual_Assets" / "Plates"
    / "plate_1b1_ashram_dhuni.jpg"
)
BLEND_OUT = ROOT / "01_3D_Models" / "Base_Meshes" / "lokenath_tv_rigged.blend"
GLB_OUT = ROOT / "06_Render_Outputs" / "lokenath_tv_lipsync.glb"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_TV_Upgrade"
FPS = 24
SECONDS = 10.0
FRAMES = int(FPS * SECONDS)


def _create_lokenath_armature(col):
    arm_data = bpy.data.armatures.new("Lokenath_TV_Armature")
    arm_obj = bpy.data.objects.new("Lokenath_TV_Armature", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.14))
    add_bone("Spine", (0.0, 0.0, 0.14), (0.0, 0.0, 0.40), "Root")
    add_bone("Chest", (0.0, 0.0, 0.40), (0.0, 0.0, 0.62), "Spine")
    add_bone("Neck", (0.0, 0.0, 0.62), (0.0, -0.010, 0.72), "Chest")
    add_bone("Head", (0.0, -0.010, 0.72), (0.0, -0.012, 0.90), "Neck")
    add_bone("Jaw", (0.0, -0.020, 0.745), (0.0, -0.095, 0.715), "Head")
    for side, s in (("L", 1.0), ("R", -1.0)):
        add_bone(f"Shoulder_{side}", (s * 0.04, 0.0, 0.59), (s * 0.16, 0.0, 0.58), "Chest")
        add_bone(f"UpperArm_{side}", (s * 0.16, 0.0, 0.58), (s * 0.21, -0.05, 0.36), f"Shoulder_{side}")
        add_bone(f"Forearm_{side}", (s * 0.21, -0.05, 0.36), (s * 0.08, -0.22, 0.24), f"UpperArm_{side}")
        add_bone(f"Hand_{side}", (s * 0.08, -0.22, 0.24), (s * 0.02, -0.26, 0.23), f"Forearm_{side}")

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _add_mouth_cavity(col):
    m_cav = spec.material("M_Lokenath_MouthCavity", (0.08, 0.02, 0.02), roughness=0.75, ao_dark=0.30)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
    for v in bm.verts:
        v.co = (v.co.x * 0.019, -0.098 + v.co.y * 0.012, 0.735 + v.co.z * 0.008)
    return spec.new_object("Lokenath_MouthCavity", bm, col, m_cav)


def _setup_facial_shape_keys():
    # 1. Lower Lip: JawOpen, LipsWide, LipsRound
    lip = bpy.data.objects.get("Lokenath_LowerLip")
    if lip:
        ls.add_shape_key(lip, "JawOpen", lambda c: Vector((c.x, c.y + 0.004, c.z - 0.014)))
        ls.add_shape_key(lip, "LipsWide", lambda c: Vector((c.x * 1.24, c.y + 0.002, c.z + 0.002)))
        ls.add_shape_key(lip, "LipsRound", lambda c: Vector((c.x * 0.74, c.y - 0.005, c.z - 0.004)))

    # 2. Mouth Cavity expands slightly when JawOpen
    cav = bpy.data.objects.get("Lokenath_MouthCavity")
    if cav:
        ls.add_shape_key(cav, "JawOpen", lambda c: Vector((c.x * 1.08, c.y - 0.003, 0.735 + (c.z - 0.735) * 2.1 - 0.004)))

    # 3. Beard drops organically with jaw speech (stronger near chin center, anchored at cheeks)
    beard = bpy.data.objects.get("Lokenath_Beard_Main")
    if beard:
        def _beard_jaw(c):
            w = max(0.0, 1.0 - abs(c.x) / 0.085) * max(0.0, min(1.0, (0.74 - c.z) / 0.06))
            return Vector((c.x, c.y + 0.003 * w, c.z - 0.013 * w))
        ls.add_shape_key(beard, "JawOpen", _beard_jaw)

    # 4. Upper Eyelids & Lashes: Blink (drops smoothly over eyeball)
    for side in ("L", "R"):
        for prefix in ("Lokenath_LidUp_", "Lokenath_Lash_"):
            ob = bpy.data.objects.get(f"{prefix}{side}")
            if ob:
                ls.add_shape_key(ob, "Blink", lambda c: Vector((c.x, c.y - 0.002, c.z - 0.0115)))
        brow = bpy.data.objects.get(f"Lokenath_Brow_{side}")
        if brow:
            ls.add_shape_key(brow, "BrowRaise", lambda c: Vector((c.x, c.y, c.z + 0.0065)))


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

    col = bpy.data.collections.new("Baba_Lokenath_TV_Rig")
    scene.collection.children.link(col)

    # Build all 11 sculpted parts + mouth cavity
    head_objs = []
    body_objs = []
    for mod in (part_01_torso, part_07_neck, part_08_arm_right, part_09_arm_left, part_10_legs_robe, part_11_props):
        body_objs.extend(mod.build(col))
    for mod in (part_02_head, part_03_eyes, part_04_nose_mouth, part_05_hair, part_06_beard):
        head_objs.extend(mod.build(col))
    head_objs.append(_add_mouth_cavity(col))

    arm = _create_lokenath_armature(col)
    bpy.context.view_layer.update()

    def _bind_bone(obj, bone_name):
        pb = arm.pose.bones[bone_name]
        obj.parent = arm
        obj.parent_type = "BONE"
        obj.parent_bone = bone_name
        tail_mat = arm.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.bone.length, 0.0))
        obj.matrix_parent_inverse = tail_mat.inverted()

    for o in body_objs:
        _bind_bone(o, "Chest" if "Torso" in o.name or "Arm" in o.name or "Neck" in o.name else "Root")
    for o in head_objs:
        _bind_bone(o, "Head")

    _setup_facial_shape_keys()

    # Analyze real Bengali prophecy voiceover & apply TV lip-sync + blinks + phrase-driven head acting!
    track = ls.analyze_wav(VO_LOK, fps=FPS, start_sec=0.0, max_seconds=SECONDS, seed=108)
    for name in ("Lokenath_LowerLip", "Lokenath_MouthCavity", "Lokenath_Beard_Main"):
        ls.keyframe_shape_key(bpy.data.objects.get(name), "JawOpen", track["jaw_open"], 1, 1.0)
    lip = bpy.data.objects.get("Lokenath_LowerLip")
    ls.keyframe_shape_key(lip, "LipsWide", track["lips_wide"], 1, 0.85)
    ls.keyframe_shape_key(lip, "LipsRound", track["lips_round"], 1, 0.85)
    for side in ("L", "R"):
        ls.keyframe_shape_key(bpy.data.objects.get(f"Lokenath_LidUp_{side}"), "Blink", track["blink"], 1, 1.0)
        ls.keyframe_shape_key(bpy.data.objects.get(f"Lokenath_Lash_{side}"), "Blink", track["blink"], 1, 1.0)
        ls.keyframe_shape_key(bpy.data.objects.get(f"Lokenath_Brow_{side}"), "BrowRaise", track["brow_lift"], 1, 0.90)

    # Animate Chest breathing & Head organic acting on Pose Bones
    pb_chest = arm.pose.bones["Chest"]
    pb_head = arm.pose.bones["Head"]
    pb_chest.rotation_mode = "XYZ"
    pb_head.rotation_mode = "XYZ"
    for i in range(track["frames"]):
        f = i + 1
        t = i / float(FPS)
        pb_chest.rotation_euler = (math.radians(0.8 * math.sin(t * 1.4)), 0.0, 0.0)
        pb_chest.keyframe_insert(data_path="rotation_euler", frame=f)
        pb_head.rotation_euler = (track["head_pitch"][i], 0.0, track["head_yaw"][i])
        pb_head.keyframe_insert(data_path="rotation_euler", frame=f)

    # Save reusable master TV rig .blend + GLB (clean studio rig before backdrop!)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    for o in bpy.data.objects:
        o.select_set(o == arm or o.parent == arm)
    bpy.ops.export_scene.gltf(filepath=str(GLB_OUT), export_format="GLB", use_selection=True, export_apply=False)
    print("Saved Lokenath TV Rig:", BLEND_OUT, "and GLB:", GLB_OUT.stat().st_size)

    # Stage cinematic TV close-up with warm dhuni lighting & physical Depth of Field bokeh
    world = bpy.data.worlds.new("World_Baradi_TV")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.06, 0.07, 0.14, 1.0)
    bg.inputs["Strength"].default_value = 0.25
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    cin._make_backdrop_card("BG_Dhuni", PLATE_DHUNI, -1.25, y_pos=1.20, width_at_y0=2.3, aspect=16.0 / 9.0, strength=0.72, z_center=0.74)

    # Warm Dhuni Key + Moonlight Rim + Soft Fill
    ld_key = bpy.data.lights.new("Key_Dhuni", "AREA")
    ld_key.color = (1.0, 0.66, 0.30)
    ld_key.energy = 38.0
    ld_key.size = 0.85
    lo_key = bpy.data.objects.new("Key_Dhuni", ld_key)
    lo_key.location = (-0.55, -0.95, 0.72)
    lo_key.rotation_euler = (Vector((0.0, -0.02, 0.77)) - lo_key.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_key)

    ld_rim = bpy.data.lights.new("Rim_Moon", "AREA")
    ld_rim.color = (0.62, 0.78, 1.0)
    ld_rim.energy = 42.0
    ld_rim.size = 0.7
    lo_rim = bpy.data.objects.new("Rim_Moon", ld_rim)
    lo_rim.location = (0.65, 0.55, 1.05)
    lo_rim.rotation_euler = (Vector((0.0, 0.0, 0.78)) - lo_rim.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_rim)

    ld_fill = bpy.data.lights.new("Fill_Soft", "AREA")
    ld_fill.color = (0.95, 0.86, 0.76)
    ld_fill.energy = 10.0
    ld_fill.size = 1.4
    lo_fill = bpy.data.objects.new("Fill_Soft", ld_fill)
    lo_fill.location = (0.75, -1.05, 0.90)
    lo_fill.rotation_euler = (Vector((0.0, 0.0, 0.76)) - lo_fill.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_fill)

    cd = bpy.data.cameras.new("Cam_Lokenath_TV_CU")
    cd.lens = 85.0
    cd.dof.use_dof = True
    cd.dof.focus_distance = 1.04
    cd.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new("Cam_Lokenath_TV_CU", cd)
    col.objects.link(cam)
    scene.camera = cam

    for f, loc in ((1, (-0.10, -1.06, 0.78)), (FRAMES, (-0.06, -0.98, 0.775))):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector((0.0, -0.02, 0.77)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    cin._render_still_and_mp4(scene, 72, OUT_DIR / "lokenath_tv_cu.png", OUT_DIR / "lokenath_tv_lipsync.mp4")


if __name__ == "__main__":
    main()
