"""Assemble the detailed seated child and render the hero portrait.

The face, garment, and look modules are written by separate passes.
Runs inside Blender 5.3:
  blender -b -P build_finished_thakur.py
"""

import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "09_Automation_Scripts"
BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_finished.blend"
PREVIEWS = ROOT / "06_Render_Outputs" / "Previews"

sys.path.insert(0, str(SCRIPTS))

from mesh_head import build_head  # noqa: E402
from mesh_body_cloth import build_body  # noqa: E402
from mesh_garment import build_garment  # noqa: E402
from scene_finish import finish_scene  # noqa: E402
from scene_look import polish_look  # noqa: E402

HIDE = (
    "Thakur_Uttoriyo",
    "Thakur_Dhoti",
    "Thakur_Torso",
    "Thakur_Arm_L",
    "Thakur_Arm_R",
    "Thakur_Leg_L",
    "Thakur_Leg_R",
)


def _hide_old_body():
    for obj in list(bpy.data.objects):
        if obj.name in HIDE or obj.name.startswith("Thakur_Finger_"):
            obj.hide_render = True
            obj.hide_set(True)


def _fast_eevee():
    scene = bpy.context.scene
    ee = getattr(scene, "eevee", None)
    if ee is None:
        return
    for attr, value in (("taa_render_samples", 32), ("taa_samples", 16)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, value)
            except (TypeError, ValueError):
                pass


def _face_camera():
    focus = bpy.data.objects.get("Focus_Face")
    if focus is None:
        focus = bpy.data.objects.new("Focus_Face", None)
        bpy.context.scene.collection.objects.link(focus)
    focus.location = (0.0, -0.04, 0.59)

    cam = bpy.data.objects.get("Cam_Face")
    if cam is None:
        cam_data = bpy.data.cameras.new("Cam_Face")
        cam = bpy.data.objects.new("Cam_Face", cam_data)
        bpy.context.scene.collection.objects.link(cam)
        track = cam.constraints.new(type="TRACK_TO")
        track.target = focus
        track.track_axis = "TRACK_NEGATIVE_Z"
        track.up_axis = "UP_Y"
    cam.data.lens = 58
    cam.location = (0.0, -1.10, 0.57)
    return cam


def _render(camera, filename):
    scene = bpy.context.scene
    scene.camera = camera
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(PREVIEWS / filename)
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_head()
    build_body()
    _hide_old_body()
    build_garment()
    finish_scene()
    polish_look()
    _hide_old_body()
    _fast_eevee()
    face = _face_camera()

    BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))

    _render(bpy.data.objects["Cam_Hero"], "thakur_finished_seated.png")
    _render(bpy.data.objects["Cam_ThreeQuarter"], "thakur_finished_three_quarter.png")
    _render(face, "thakur_finished_face.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    print("finished")


if __name__ == "__main__":
    main()
