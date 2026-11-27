"""Milestone 2 Master Builder: Child Skeletal Rig, Facial Morph Shape Keys,
and Uttoriyo Cloth Bone Controllers for Balak Thakur (age 6).

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/build_rigged_thakur.py

Outputs:
  - 02_Rigs_And_Armatures/Rigify_Child_Armature.blend
  - 02_Rigs_And_Armatures/Facial_Morph_Shape_Keys.blend
  - 02_Rigs_And_Armatures/Cloth_Bone_Controllers.blend
  - 06_Render_Outputs/Previews/thakur_rig_pose_test.png
"""

import math
import sys
from pathlib import Path

try:
    import bpy
except ImportError:  # pragma: no cover
    bpy = None

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "09_Automation_Scripts"
BASE_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_finished.blend"
RIG_DIR = ROOT / "02_Rigs_And_Armatures"
PREVIEWS = ROOT / "06_Render_Outputs" / "Previews"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from rig_child_armature import build_armature, bind_character_to_rig  # noqa: E402
from rig_facial_morphs import build_facial_morphs  # noqa: E402


def _save_blend(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    print("saved", path)


def _render_pose_test(arm_obj):
    """Apply a gentle test pose (head tilt + serene smile + subtle shawl sway),
    render a verification still, then reset back to neutral rest pose.
    """
    cam = bpy.data.objects.get("Cam_Hero")
    if cam is None:
        return

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones

    # Gentle compassionate head tilt & subtle cloth breeze
    if "head" in pb:
        pb["head"].rotation_mode = "XYZ"
        pb["head"].rotation_euler = (math.radians(-4.0), math.radians(5.0), math.radians(-6.0))
        pb["head"]["02_serene_smile"] = 0.75
    if "spine_02" in pb:
        pb["spine_02"].rotation_mode = "XYZ"
        pb["spine_02"].rotation_euler = (math.radians(3.0), 0.0, 0.0)
    for idx, ang in enumerate((4.0, 6.0, 8.0, 10.0), start=1):
        b = pb.get("cloth_shawl_front.L.%03d" % idx)
        if b is not None:
            b.rotation_mode = "XYZ"
            b.rotation_euler = (0.0, 0.0, math.radians(ang))

    bpy.context.view_layer.update()
    scene = bpy.context.scene
    scene.camera = cam
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(PREVIEWS / "thakur_rig_pose_test.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)

    # Reset back to clean neutral rest pose before saving deliverables
    for bone in pb:
        bone.location = (0.0, 0.0, 0.0)
        bone.rotation_euler = (0.0, 0.0, 0.0)
        bone.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        bone.scale = (1.0, 1.0, 1.0)
    if "head" in pb:
        pb["head"]["02_serene_smile"] = 0.0
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def build_rig():
    """Build the full Milestone 2 rig inside the currently open Blender file."""
    arm_obj = build_armature()
    bound_count = bind_character_to_rig(arm_obj)
    morph_summary = build_facial_morphs(arm_obj)
    print(
        "Milestone 2 rig built: %d bones, %d bound meshes, %d morph-enabled facial meshes."
        % (len(arm_obj.data.bones), bound_count, len(morph_summary))
    )
    return arm_obj


def main():
    if bpy is None:
        raise RuntimeError("Run inside Blender 5.3: blender -b -P 09_Automation_Scripts/build_rigged_thakur.py")
    if not BASE_BLEND.exists():
        raise FileNotFoundError(
            "Base mesh not found at %s. Run build_finished_thakur.py first." % BASE_BLEND
        )

    bpy.ops.wm.open_mainfile(filepath=str(BASE_BLEND))
    arm_obj = build_rig()

    # Save canonical Milestone 2 deliverables
    _save_blend(RIG_DIR / "Rigify_Child_Armature.blend")
    _save_blend(RIG_DIR / "Facial_Morph_Shape_Keys.blend")
    _save_blend(RIG_DIR / "Cloth_Bone_Controllers.blend")

    # Render pose verification still and re-save clean neutral master rig
    _render_pose_test(arm_obj)
    _save_blend(RIG_DIR / "Rigify_Child_Armature.blend")
    print("Milestone 2 complete.")


if __name__ == "__main__":
    main()
