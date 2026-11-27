"""Episode 1 Blender 3D Review Clip — Shot 1: Official 3D Opening Intro (10.2s = 245 frames @ 24 FPS).

Opens our refined animation-ready 3D Balak Thakur (Thakur_Refined_Master.blend),
adds gentle 68-bone breathing/head-sway animation, drifting 3D golden dust motes,
and a smooth cinematic 3D camera push-in matching 00_Intro.wav (10.1s).

Output:
  - 05_Scene_Compositions/EP01_Blender_Clip/EP01_Shot1_Intro_3D.blend
  - 05_Scene_Compositions/EP01_Blender_Clip/shot1_intro_raw.mp4
  - 05_Scene_Compositions/EP01_Blender_Clip/shot1_preview_f120.png
"""

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
MASTER_BLEND = ROOT / "02_Rigs_And_Armatures" / "Thakur_Refined_Master.blend"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
BLEND_OUT = OUT_DIR / "EP01_Shot1_Intro_3D.blend"
MP4_OUT = OUT_DIR / "shot1_intro_raw.mp4"
STILL_OUT = OUT_DIR / "shot1_preview_f120.png"

FPS = 24
FRAME_START = 1
FRAME_END = 245  # 10.2s matching 00_Intro.wav (10.1s)


def _add_floating_3d_motes():
    mat = bpy.data.materials.new("M_Intro_Motes")
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    tc = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, 0.0, -1.0)
    mp.inputs["Scale"].default_value = (2.0, 1.0, 2.0)
    links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    tr = nodes.new("ShaderNodeBsdfTransparent")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.94, 0.60, 1.0)
    em.inputs["Strength"].default_value = 2.2
    mx = nodes.new("ShaderNodeMixShader")
    links.new(ramp.outputs["Color"], mx.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mx.inputs[1])
    links.new(em.outputs["Emission"], mx.inputs[2])
    links.new(mx.outputs["Shader"], out.inputs["Surface"])

    col = bpy.data.collections.get("Environment_Garden_3D") or bpy.context.scene.collection
    specs = [
        (-0.55, -0.35, 0.25, 0.018), (-0.38, 0.20, 0.58, 0.015), (-0.22, -0.45, 0.72, 0.014),
        (0.42, -0.30, 0.35, 0.019), (0.58, 0.15, 0.62, 0.016), (0.28, 0.35, 0.78, 0.013),
        (-0.48, 0.35, 0.42, 0.015), (0.50, -0.25, 0.18, 0.017), (-0.30, 0.40, 0.15, 0.014),
        (0.18, -0.50, 0.82, 0.012), (-0.62, -0.10, 0.50, 0.018), (0.64, 0.05, 0.45, 0.016),
    ]
    for idx, (bx, by, bz, r) in enumerate(specs, start=1):
        bm = bmesh.new()
        bm.faces.new((
            bm.verts.new((-r, 0, -r)),
            bm.verts.new((r, 0, -r)),
            bm.verts.new((r, 0, r)),
            bm.verts.new((-r, 0, r)),
        ))
        m = bpy.data.meshes.new(f"IntroMote_{idx}_Mesh")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"IntroMote_{idx}", m)
        col.objects.link(o)
        o.data.materials.append(mat)
        for f in (1, 82, 164, FRAME_END):
            t = (f - 1) / float(FRAME_END - 1)
            o.location = (bx + math.sin(t * math.tau + idx) * 0.04, by, bz + t * 0.16)
            o.keyframe_insert(data_path="location", frame=f)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(MASTER_BLEND))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16

    # Gentle meditative breathing & subtle head sway on the 68-bone Thakur_Armature
    arm = bpy.data.objects.get("Thakur_Armature")
    if arm and arm.type == "ARMATURE":
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="POSE")
        pb = arm.pose.bones
        for bname in ("spine_01", "spine_02", "head"):
            if bname in pb:
                pb[bname].rotation_mode = "XYZ"
        for f in range(FRAME_START, FRAME_END + 1, 24):
            t = (f - 1) / float(FRAME_END - 1)
            breath = math.sin(t * math.tau * 2.5)
            sway = math.sin(t * math.tau * 1.0)
            if "spine_02" in pb:
                pb["spine_02"].rotation_euler = (math.radians(1.2 * breath), 0.0, 0.0)
                pb["spine_02"].keyframe_insert(data_path="rotation_euler", frame=f)
            if "head" in pb:
                pb["head"].rotation_euler = (math.radians(-0.8 * breath), math.radians(1.8 * sway), 0.0)
                pb["head"].keyframe_insert(data_path="rotation_euler", frame=f)
        bpy.ops.object.mode_set(mode="OBJECT")

    # Pulse the divine golden halo gently behind Balak Thakur
    halo = bpy.data.objects.get("Env_Divine_Halo")
    if halo:
        for f in range(FRAME_START, FRAME_END + 1, 30):
            t = (f - 1) / float(FRAME_END - 1)
            sc = 1.0 + 0.06 * math.sin(t * math.tau * 2.0)
            halo.scale = (sc, 1.0, sc)
            halo.keyframe_insert(data_path="scale", frame=f)

    _add_floating_3d_motes()

    # Dedicated 16:9 cinematic camera (frames Balak Thakur slightly lower-center so Bengali logo shines cleanly above!)
    cd = bpy.data.cameras.new("Cam_EP01_Intro_16x9")
    cd.lens = 58.0
    cam = bpy.data.objects.new("Cam_EP01_Intro_16x9", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (-0.12, -2.05, 0.56), (0.0, 0.0, 0.44)),
        (122, (0.00, -1.78, 0.52), (0.0, 0.0, 0.42)),
        (FRAME_END, (0.08, -1.58, 0.49), (0.0, 0.0, 0.41)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print("Saved Shot 1 3D blend:", BLEND_OUT)

    # Render verification still
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(120)
    scene.render.filepath = str(STILL_OUT)
    bpy.ops.render.render(write_still=True)

    # Render full 245-frame 1080p MP4
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = str(MP4_OUT)
    bpy.ops.render.render(animation=True)
    print("Rendered Shot 1 3D video:", MP4_OUT)


if __name__ == "__main__":
    main()
