"""Milestone 4 & 5: 4-Act Keyframe Animation Choreography (288 Frames @ 24 FPS)
and Staged Courtyard Departure Master Scene for Balak Thakur (age 6).

Acts (matching WORK_PIPELINE.md Phase 4):
  - Act 1 (001-072 | 3.0s): Seated Sukhasana contemplation, breathing, blink, anticipation lean
  - Act 2 (073-144 | 3.0s): Anatomical rise from mat to standing posture & settle
  - Act 3 (145-204 | 2.5s): Stepped foot-pivot 180-degree turnaround
  - Act 4 (205-288 | 3.5s): Articulated rear walk into the sunlit courtyard depth
  - Plus subtle sinusoidal drift on golden bokeh motes & morning breeze on banana fronds.

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/animate_4act_departure.py

Outputs:
  - 04_Animation_Actions/Act01_Sitting_Contemplation/act01_sitting.blend
  - 04_Animation_Actions/Act02_Anatomical_Stand_Up/act02_stand_up.blend
  - 04_Animation_Actions/Act03_Foot_Pivot_Turnaround/act03_turnaround.blend
  - 04_Animation_Actions/Act04_Rear_Walk_Into_Depth/act04_rear_walk.blend
  - 05_Scene_Compositions/SC01_Courtyard_Departure/THAKUR_SCENE_DEPARTURE_V001.blend
  - 06_Render_Outputs/Previews/act1_f024.png .. act4_f252.png
"""

import math
from pathlib import Path

try:
    import bpy
except ImportError:  # pragma: no cover
    bpy = None

ROOT = Path(__file__).resolve().parent.parent
RIG_BLEND = ROOT / "02_Rigs_And_Armatures" / "Rigify_Child_Armature.blend"
ACTS_DIR = ROOT / "04_Animation_Actions"
SCENE_BLEND = ROOT / "05_Scene_Compositions" / "SC01_Courtyard_Departure" / "THAKUR_SCENE_DEPARTURE_V001.blend"
PREVIEWS = ROOT / "06_Render_Outputs" / "Previews"

FPS = 24
FRAME_START = 1
FRAME_END = 288


def _set_rot(pb, name, deg_xyz, frame):
    b = pb.get(name)
    if b is None:
        return
    b.rotation_mode = "XYZ"
    b.rotation_euler = tuple(math.radians(a) for a in deg_xyz)
    b.keyframe_insert(data_path="rotation_euler", frame=frame)


def _set_loc(pb, name, xyz, frame):
    b = pb.get(name)
    if b is None:
        return
    b.location = xyz
    b.keyframe_insert(data_path="location", frame=frame)


def _set_prop(pb, bone_name, prop, val, frame):
    b = pb.get(bone_name)
    if b is None or prop not in b:
        return
    b[prop] = float(val)
    b.keyframe_insert(data_path='["%s"]' % prop, frame=frame)


def _key_cloth_sway(pb, frame, sway_x=0.0, sway_z=0.0, lag=2):
    """Apply smooth secondary inertial drag along the 4 uttoriyo cloth bone chains."""
    for side, sign in (("L", 1.0), ("R", -1.0)):
        for prefix in ("cloth_shawl_front.%s" % side, "cloth_shawl_back.%s" % side):
            for idx in range(1, 5):
                bname = "%s.%03d" % (prefix, idx)
                f = min(FRAME_END, frame + (idx - 1) * lag)
                amp = 0.35 + idx * 0.28
                _set_rot(pb, bname, (sway_x * amp, 0.0, sway_z * sign * amp), f)


def _key_blink(pb, center_frame):
    """Natural anime blink curve with 2-frame anticipation and crisp snap-open."""
    _set_prop(pb, "head", "blink_both", 0.0, center_frame - 3)
    _set_prop(pb, "head", "blink_both", 0.15, center_frame - 2)
    _set_prop(pb, "head", "blink_both", 1.0, center_frame)
    _set_prop(pb, "head", "blink_both", 0.0, center_frame + 3)


def _reset_pose(pb):
    for b in pb:
        b.rotation_mode = "XYZ"
        b.location = (0.0, 0.0, 0.0)
        b.rotation_euler = (0.0, 0.0, 0.0)
        b.scale = (1.0, 1.0, 1.0)


def _key_act1_seated(pb):
    """Act 1 (Frames 001-072): Sukhasana contemplation, breathing, blinks, forward anticipation."""
    # Frame 1: Serene seated rest
    _set_loc(pb, "root", (0.0, 0.0, 0.0), 1)
    _set_rot(pb, "root", (0.0, 0.0, 0.0), 1)
    _set_loc(pb, "pelvis_cog", (0.0, 0.0, 0.0), 1)
    _set_rot(pb, "spine_01", (0.0, 0.0, 0.0), 1)
    _set_rot(pb, "spine_02", (0.0, 0.0, 0.0), 1)
    _set_rot(pb, "spine_03", (0.0, 0.0, 0.0), 1)
    _set_rot(pb, "head", (0.0, 0.0, 0.0), 1)
    _set_prop(pb, "head", "02_serene_smile", 0.65, 1)
    _key_cloth_sway(pb, 1, sway_x=0.5, sway_z=1.5)

    # Gentle breathing cycle (Frames 18, 36, 54)
    _set_rot(pb, "spine_02", (-1.8, 0.0, 0.0), 18)
    _set_rot(pb, "head", (-1.5, 2.0, -2.5), 18)
    _key_cloth_sway(pb, 18, sway_x=-1.0, sway_z=3.0)

    _set_rot(pb, "spine_02", (0.4, 0.0, 0.0), 36)
    _set_rot(pb, "head", (0.5, -1.5, 1.5), 36)
    _key_cloth_sway(pb, 36, sway_x=0.8, sway_z=-1.0)

    # Natural blinks (kept clear of f024 preview frame)
    _key_blink(pb, 30)
    _key_blink(pb, 60)

    # Lock seated legs cleanly through Act 1
    for side in ("L", "R"):
        _set_rot(pb, "thigh.%s" % side, (0.0, 0.0, 0.0), 1)
        _set_rot(pb, "shin.%s" % side, (0.0, 0.0, 0.0), 1)
        _set_rot(pb, "foot.%s" % side, (0.0, 0.0, 0.0), 1)
        _set_rot(pb, "thigh.%s" % side, (0.0, 0.0, 0.0), 72)
        _set_rot(pb, "shin.%s" % side, (0.0, 0.0, 0.0), 72)
        _set_rot(pb, "foot.%s" % side, (0.0, 0.0, 0.0), 72)

    # Frames 44-72: Gaze shifts forward, torso leans gently forward 14 deg (anticipation)
    _set_rot(pb, "spine_01", (5.0, 0.0, 0.0), 56)
    _set_rot(pb, "spine_02", (6.0, 0.0, 0.0), 56)
    _set_rot(pb, "head", (-5.0, 0.0, 0.0), 56)
    _set_prop(pb, "head", "02_serene_smile", 0.45, 56)

    _set_rot(pb, "spine_01", (8.0, 0.0, 0.0), 72)
    _set_rot(pb, "spine_02", (6.0, 0.0, 0.0), 72)
    _set_rot(pb, "head", (-8.0, 0.0, 0.0), 72)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        _set_rot(pb, "upper_arm.%s" % side, (8.0, 0.0, sign * 6.0), 72)
        _set_rot(pb, "forearm.%s" % side, (-8.0, 0.0, 0.0), 72)
    _key_cloth_sway(pb, 72, sway_x=5.0, sway_z=2.0)


def _key_act2_stand_up(pb):
    """Act 2 (Frames 073-144): Smooth vertical rise via root.z (bone local +Z = world +Z),
    keeping seated legs/foot cleanly below the lap with zero torso clipping.
    """
    _set_loc(pb, "root", (0.0, 0.0, 0.0), 72)

    # Frame 92: Weight transfer & lift off mat
    _set_loc(pb, "root", (0.0, 0.0, 0.09), 92)
    _set_rot(pb, "spine_01", (10.0, 0.0, 0.0), 92)
    _set_rot(pb, "spine_02", (6.0, 0.0, 0.0), 92)
    _set_rot(pb, "head", (-9.0, 0.0, 0.0), 92)
    _key_cloth_sway(pb, 92, sway_x=8.0, sway_z=3.0)

    # Frame 118: Rising upright
    _set_loc(pb, "root", (0.0, 0.0, 0.22), 118)
    _set_rot(pb, "spine_01", (3.0, 0.0, 0.0), 118)
    _set_rot(pb, "spine_02", (2.0, 0.0, 0.0), 118)
    _set_rot(pb, "head", (-2.0, 0.0, 0.0), 118)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        _set_rot(pb, "upper_arm.%s" % side, (-4.0, 0.0, sign * 4.0), 118)
        _set_rot(pb, "forearm.%s" % side, (-10.0, 0.0, 0.0), 118)
    _key_cloth_sway(pb, 118, sway_x=-4.0, sway_z=-1.5)

    # Frame 132 (Extension peak) & Frame 144 (Gentle settle)
    _set_loc(pb, "root", (0.0, 0.0, 0.25), 132)
    _set_loc(pb, "root", (0.0, 0.0, 0.235), 144)
    _set_rot(pb, "spine_01", (0.0, 0.0, 0.0), 144)
    _set_rot(pb, "spine_02", (0.0, 0.0, 0.0), 144)
    _set_rot(pb, "head", (0.0, 0.0, 0.0), 144)
    _set_prop(pb, "head", "02_serene_smile", 0.55, 144)
    _key_cloth_sway(pb, 144, sway_x=1.5, sway_z=0.5)
    _key_blink(pb, 136)


def _key_act3_turnaround(pb):
    """Act 3 (Frames 145-204): Standing breath -> smooth 95-deg pivot -> 180-deg rear view."""
    # Frame 160: Head anticipates turn toward right
    _set_loc(pb, "root", (0.0, 0.0, 0.235), 160)
    _set_rot(pb, "root", (0.0, 0.0, 0.0), 160)
    _set_rot(pb, "head", (0.0, 0.0, -24.0), 160)
    _set_rot(pb, "spine_03", (0.0, 0.0, -8.0), 160)
    _key_cloth_sway(pb, 160, sway_x=0.0, sway_z=3.0)

    # Frame 180: Mid-turn pivot (95 deg)
    _set_loc(pb, "root", (0.0, 0.0, 0.245), 180)
    _set_rot(pb, "root", (0.0, 0.0, -95.0), 180)
    _set_rot(pb, "head", (0.0, 0.0, -14.0), 180)
    _set_rot(pb, "spine_03", (0.0, 0.0, -6.0), 180)
    _key_cloth_sway(pb, 180, sway_x=-3.5, sway_z=10.0)

    # Frame 204: Facing directly away from camera (180 deg rear view)
    _set_loc(pb, "root", (0.0, 0.0, 0.235), 204)
    _set_rot(pb, "root", (0.0, 0.0, -180.0), 204)
    _set_rot(pb, "head", (0.0, 0.0, 0.0), 204)
    _set_rot(pb, "spine_03", (0.0, 0.0, 0.0), 204)
    _key_cloth_sway(pb, 204, sway_x=2.0, sway_z=-4.0)


def _key_act4_rear_walk(pb):
    """Act 4 (Frames 205-288): Rhythmic rear departure receding into courtyard depth
    (root local -Y = world +Y toward the sunlit village garden).
    """
    total_frames = FRAME_END - 204
    steps = 7
    step_len = total_frames / steps

    for i in range(steps + 1):
        f = int(round(204 + i * step_len))
        t = i / steps
        phase = 1.0 if (i % 2 == 0) else -1.0
        bob = 0.012 if (i % 2 == 1) else 0.0

        # Move smoothly back into the courtyard (+Y world = -Y local on root)
        _set_loc(pb, "root", (0.0, -t * 1.15, 0.235 + bob), f)
        _set_rot(pb, "root", (0.0, 0.0, -180.0), f)

        # Gentle lateral spine sway & pelvic rhythm
        _set_rot(pb, "spine_01", (2.0, phase * 1.8, -phase * 2.8), f)
        _set_rot(pb, "spine_02", (1.0, -phase * 1.4, phase * 2.0), f)

        # Subtle counter-swinging arms
        _set_rot(pb, "upper_arm.L", (-4.0 - phase * 10.0, 0.0, 4.0), f)
        _set_rot(pb, "upper_arm.R", (-4.0 + phase * 10.0, 0.0, -4.0), f)

        # Flowing uttoriyo cloth tails swaying with 2-frame lag
        _key_cloth_sway(pb, f, sway_x=4.0, sway_z=phase * 6.5, lag=2)


def _animate_environment():
    """Subtle sinusoidal upward drift on golden bokeh motes & morning breeze on banana fronds."""
    for idx, obj in enumerate(sorted(bpy.data.objects, key=lambda o: o.name)):
        if obj.name.startswith("Garden_Bokeh_"):
            base = obj.location.copy()
            for f in (1, 72, 144, 216, 288):
                t = (f - 1) / float(FRAME_END - 1)
                obj.location = (
                    base.x + math.sin(t * math.tau + idx * 0.9) * 0.045,
                    base.y,
                    base.z + t * 0.16,
                )
                obj.keyframe_insert(data_path="location", frame=f)
        elif obj.name.startswith("Garden_Banana_"):
            base_rot = obj.rotation_euler.copy()
            for f in (1, 72, 144, 216, 288):
                t = (f - 1) / float(FRAME_END - 1)
                sway = math.radians(2.2 * math.sin(t * math.tau * 2.0 + idx * 0.7))
                obj.rotation_euler = (base_rot.x + sway, base_rot.y, base_rot.z + sway * 0.5)
                obj.keyframe_insert(data_path="rotation_euler", frame=f)


def _save_act_copy(folder_name, filename, f_start, f_end):
    scene = bpy.context.scene
    scene.frame_start = f_start
    scene.frame_end = f_end
    scene.frame_set(f_start)
    out = ACTS_DIR / folder_name / filename
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print("saved act:", out)


def _render_contact_frames():
    scene = bpy.context.scene
    cam = bpy.data.objects.get("Cam_Hero")
    if cam is None:
        return
    scene.camera = cam
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    PREVIEWS.mkdir(parents=True, exist_ok=True)

    for frame, fname in (
        (24, "act1_f024.png"),
        (116, "act2_f116.png"),
        (180, "act3_f180.png"),
        (252, "act4_f252.png"),
    ):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        scene.render.filepath = str(PREVIEWS / fname)
        bpy.ops.render.render(write_still=True)
        print("rendered keyframe:", scene.render.filepath)


def main():
    if bpy is None:
        raise RuntimeError("Run inside Blender 5.3: blender -b -P 09_Automation_Scripts/animate_4act_departure.py")
    if not RIG_BLEND.exists():
        raise FileNotFoundError("Rig not found at %s. Run build_rigged_thakur.py first." % RIG_BLEND)

    bpy.ops.wm.open_mainfile(filepath=str(RIG_BLEND))
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END

    arm = bpy.data.objects.get("Thakur_Armature")
    if arm is None:
        raise RuntimeError("Thakur_Armature not found in %s" % RIG_BLEND)

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm.pose.bones
    _reset_pose(pb)

    _key_act1_seated(pb)
    _key_act2_stand_up(pb)
    _key_act3_turnaround(pb)
    _key_act4_rear_walk(pb)

    bpy.ops.object.mode_set(mode="OBJECT")
    _animate_environment()

    # Save modular Act files into 04_Animation_Actions/
    _save_act_copy("Act01_Sitting_Contemplation", "act01_sitting.blend", 1, 72)
    _save_act_copy("Act02_Anatomical_Stand_Up", "act02_stand_up.blend", 73, 144)
    _save_act_copy("Act03_Foot_Pivot_Turnaround", "act03_turnaround.blend", 145, 204)
    _save_act_copy("Act04_Rear_Walk_Into_Depth", "act04_rear_walk.blend", 205, 288)

    # Save master 288-frame departure scene
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.frame_set(1)
    SCENE_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_BLEND))
    print("saved master scene:", SCENE_BLEND)

    # Render 4-Act contact verification frames
    _render_contact_frames()
    print("Milestone 4 & 5 complete (288 frames @ 24 FPS).")


if __name__ == "__main__":
    main()
