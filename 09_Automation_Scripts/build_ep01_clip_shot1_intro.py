"""Episode 1 Blender 3D Review Clip — Shot 1: Official Intro (10.1s = 242 frames @ 24 FPS).
Opens Thakur_Refined_Master.blend (100% 3D modelled Balak Thakur), animates gentle
3D meditative breathing, floating golden embers, and a smooth 3D camera dolly push-in,
then renders 1920x1080 H.264 MP4 for audio & logo compositing.

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_clip_shot1_intro.py
"""

import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
MASTER_BLEND = ROOT / "02_Rigs_And_Armatures" / "Thakur_Refined_Master.blend"
CLIP_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
BLEND_OUT = CLIP_DIR / "EP01_Shot1_Intro_3D.blend"
MP4_OUT = CLIP_DIR / "shot1_intro_raw.mp4"
STILL_OUT = CLIP_DIR / "preview_shot1_intro.png"

FPS = 24
FRAME_START = 1
FRAME_END = 242  # 10.08s matching 00_Intro.wav (10.1s)


def _add_floating_golden_motes():
    mat = bpy.data.materials.new("M_Intro_Motes")
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    n = mat.node_tree.nodes
    l = mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.92, 0.52, 1.0)
    em.inputs["Strength"].default_value = 3.2
    l.new(em.outputs["Emission"], out.inputs["Surface"])

    coords = [
        (-0.55, -0.35, 0.25, 0.010), (-0.38, 0.20, 0.55, 0.008), (-0.22, -0.25, 0.72, 0.007),
        (0.42, -0.30, 0.30, 0.011), (0.58, 0.15, 0.62, 0.009), (0.28, -0.20, 0.78, 0.008),
        (-0.48, 0.30, 0.15, 0.008), (0.35, 0.25, 0.18, 0.009), (-0.15, 0.35, 0.85, 0.007),
        (0.18, 0.32, 0.82, 0.007), (-0.62, -0.10, 0.48, 0.010), (0.64, -0.12, 0.45, 0.010),
    ]
    for idx, (mx, my, mz, rad) in enumerate(coords, start=1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=rad, location=(mx, my, mz))
        obj = bpy.context.active_object
        obj.name = f"Intro_Mote_{idx}"
        obj.data.materials.append(mat)
        for f in (1, 80, 160, FRAME_END):
            t = (f - 1) / float(FRAME_END - 1)
            obj.location = (
                mx + math.sin(t * math.tau + idx * 0.9) * 0.06,
                my,
                mz + t * 0.22,
            )
            obj.keyframe_insert(data_path="location", frame=f)


def main():
    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(MASTER_BLEND))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16

    # Hide reference plane & widen garden backdrop for 16:9 widescreen framing
    ref_p = bpy.data.objects.get("Ref_Image_B_Plane")
    if ref_p:
        ref_p.hide_render = True
        ref_p.hide_set(True)
    bg = bpy.data.objects.get("Env_Garden_Backdrop")
    if bg:
        bg.scale = (1.35, 1.0, 1.35)

    # Gentle 3D breathing & serene head sway on Thakur_Armature
    arm = bpy.data.objects.get("Thakur_Armature")
    if arm:
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="POSE")
        pb = arm.pose.bones
        for f in range(FRAME_START, FRAME_END + 1, 24):
            t = (f - 1) / float(FRAME_END - 1)
            breath = math.sin(t * math.tau * 2.0)
            if "spine_02" in pb:
                pb["spine_02"].rotation_mode = "XYZ"
                pb["spine_02"].rotation_euler = (math.radians(1.2 * breath), 0.0, 0.0)
                pb["spine_02"].keyframe_insert(data_path="rotation_euler", frame=f)
            if "head" in pb:
                pb["head"].rotation_mode = "XYZ"
                pb["head"].rotation_euler = (math.radians(0.8 * breath), 0.0, math.radians(2.2 * math.sin(t * math.tau)))
                pb["head"].keyframe_insert(data_path="rotation_euler", frame=f)
        bpy.ops.object.mode_set(mode="OBJECT")

    _add_floating_golden_motes()

    # Dedicated 16:9 widescreen cinematic intro camera (offset slightly right so official Bengali logo fits left/top cleanly!)
    cd = bpy.data.cameras.new("Cam_EP01_Intro_16x9")
    cd.lens = 58.0
    cam = bpy.data.objects.new("Cam_EP01_Intro_16x9", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Smooth 10-second dolly push-in & gentle arc
    for f, loc, tgt in (
        (1, (-0.18, -1.85, 0.44), (0.0, 0.0, 0.40)),
        (120, (-0.06, -1.58, 0.43), (0.0, 0.0, 0.41)),
        (FRAME_END, (0.04, -1.36, 0.42), (0.0, 0.0, 0.42)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print("Saved Shot 1 Blend:", BLEND_OUT)

    # Render verification still (frame 96)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(96)
    scene.render.filepath = str(STILL_OUT)
    bpy.ops.render.render(write_still=True)

    # Render full 242-frame 1080p MP4
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = str(MP4_OUT)
    bpy.ops.render.render(animation=True)
    print("Rendered Shot 1 MP4:", MP4_OUT)


if __name__ == "__main__":
    main()
