"""Build & Render 3D Balak Thakur Inside Cinematic Studio Ghibli Views (Blender 5.3 EEVEE Next).

Produces 3 cinematic 1080p @ 24 FPS shots using our refined 68-bone 3D character
(Thakur_Refined_Master.blend) seamlessly integrated into full-frame painted Ghibli plates
with perspective-matched 3D cameras, grounded contact shadows, directional/firelight
lighting on the 3D character, and floating 3D embers/fireflies:

  - Shot 1  (245 frames = 10.2s): 3D Balak Thakur inside Sunlit Village Garden (with FG bamboo parallax)
  - Shot 2A (240 frames = 10.0s): Cinematic 3D push-in through Baradi Ashram Banyan Gate + 3D fireflies
  - Shot 2B (410 frames = 17.1s): 3D Balak Thakur (radiant vision) seated on the woven mat beside the
                                  flickering Dhuni fire inside Baradi Ashram Veranda + 3D embers!

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_cinematic_3d.py
"""

import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
MASTER_BLEND = ROOT / "02_Rigs_And_Armatures" / "Thakur_Refined_Master.blend"
GARDEN_BG = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers" / "layer0_bg_garden_inpainted.png"
BAM_L = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers" / "layer2_fg_bamboo_L.png"
BAM_R = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers" / "layer2_fg_bamboo_R.png"
PLATES_DIR = Path(
    r"C:\Dipankar\Balak_Thakur_AI_Studio\04_Series_Param_Bismoy\03_Episodes"
    r"\Season_01_Ujanchar_Leela\Episode_01_Prophecies_and_Ancestral_Home\03_Visual_Assets\Plates"
)
PLATE_GATE = PLATES_DIR / "plate_1b0_ashram_banyan.jpg"
PLATE_DHUNI = PLATES_DIR / "plate_1b1_ashram_dhuni.jpg"

OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
FPS = 24


def _make_backdrop_card(name, img_path, cam_y, y_pos, width_at_y0, aspect=16.0 / 9.0, use_alpha=False, strength=1.0, z_center=0.40):
    persp = (y_pos - cam_y) / (0.0 - cam_y)
    hw = width_at_y0 * 0.5 * persp
    hh = (width_at_y0 / aspect) * 0.5 * persp

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new((
        bm.verts.new((-hw, y_pos, z_center - hh)),
        bm.verts.new((hw, y_pos, z_center - hh)),
        bm.verts.new((hw, y_pos, z_center + hh)),
        bm.verts.new((-hw, y_pos, z_center + hh)),
    ))
    for loop, uv_co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = uv_co
    m = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(obj)

    img = bpy.data.images.load(str(img_path), check_existing=True)
    mat = bpy.data.materials.new("M_" + name)
    mat.use_nodes = True
    if use_alpha and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tex = n.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    em = n.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    l.new(tex.outputs["Color"], em.inputs["Color"])
    if use_alpha:
        tr = n.new("ShaderNodeBsdfTransparent")
        mx = n.new("ShaderNodeMixShader")
        l.new(tex.outputs["Alpha"], mx.inputs["Fac"])
        l.new(tr.outputs["BSDF"], mx.inputs[1])
        l.new(em.outputs["Emission"], mx.inputs[2])
        l.new(mx.outputs["Shader"], out.inputs["Surface"])
    else:
        l.new(em.outputs["Emission"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj


def _add_soft_ground_shadow(name, loc=(0.0, -0.02, 0.012), rx=0.34, ry=0.22, darkness=0.36):
    """Soft grounded oval contact shadow beneath the seated 3D character on painted floors/mats."""
    mat = bpy.data.materials.new("M_" + name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    l.new(tc.outputs["Generated"], mp.inputs["Vector"])
    gr = n.new("ShaderNodeTexGradient")
    gr.gradient_type = "QUADRATIC_SPHERE"
    l.new(mp.outputs["Vector"], gr.inputs["Vector"])
    rp = n.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.05
    rp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rp.color_ramp.elements[1].position = 0.85
    rp.color_ramp.elements[1].color = (darkness, darkness, darkness, 1.0)
    l.new(gr.outputs["Fac"], rp.inputs["Fac"])
    tr = n.new("ShaderNodeBsdfTransparent")
    sh = n.new("ShaderNodeBsdfDiffuse")
    sh.inputs["Color"].default_value = (0.04, 0.02, 0.01, 1.0)
    mx = n.new("ShaderNodeMixShader")
    l.new(rp.outputs["Color"], mx.inputs["Fac"])
    l.new(tr.outputs["BSDF"], mx.inputs[1])
    l.new(sh.outputs["BSDF"], mx.inputs[2])
    l.new(mx.outputs["Shader"], out.inputs["Surface"])

    bm = bmesh.new()
    bm.faces.new((
        bm.verts.new((-rx, -ry, 0.0)),
        bm.verts.new((rx, -ry, 0.0)),
        bm.verts.new((rx, ry, 0.0)),
        bm.verts.new((-rx, ry, 0.0)),
    ))
    m = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(m)
    bm.free()
    obj = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.data.materials.append(mat)
    return obj


def _add_glowing_motes(prefix, count, rgb, strength, x_range, y_range, z_range, frame_end, seed=42, rise=0.22):
    mat = bpy.data.materials.new("M_" + prefix)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, 0.0, -1.0)
    mp.inputs["Scale"].default_value = (2.0, 1.0, 2.0)
    l.new(tc.outputs["Generated"], mp.inputs["Vector"])
    gr = n.new("ShaderNodeTexGradient")
    gr.gradient_type = "QUADRATIC_SPHERE"
    l.new(mp.outputs["Vector"], gr.inputs["Vector"])
    rp = n.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.08
    rp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rp.color_ramp.elements[1].position = 0.85
    rp.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)
    l.new(gr.outputs["Fac"], rp.inputs["Fac"])
    tr = n.new("ShaderNodeBsdfTransparent")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    mx = n.new("ShaderNodeMixShader")
    l.new(rp.outputs["Color"], mx.inputs["Fac"])
    l.new(tr.outputs["BSDF"], mx.inputs[1])
    l.new(em.outputs["Emission"], mx.inputs[2])
    l.new(mx.outputs["Shader"], out.inputs["Surface"])

    rng = random.Random(seed)
    for idx in range(count):
        bx = rng.uniform(*x_range)
        by = rng.uniform(*y_range)
        bz = rng.uniform(*z_range)
        r = rng.uniform(0.014, 0.030)
        bm = bmesh.new()
        bm.faces.new((
            bm.verts.new((-r, 0, -r)),
            bm.verts.new((r, 0, -r)),
            bm.verts.new((r, 0, r)),
            bm.verts.new((-r, 0, r)),
        ))
        m = bpy.data.meshes.new(f"{prefix}_{idx}_Mesh")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"{prefix}_{idx}", m)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mat)
        for f in range(1, frame_end + 1, max(24, frame_end // 6)):
            t = (f - 1) / float(frame_end - 1)
            o.location = (
                bx + math.sin(t * math.tau * 1.5 + idx) * 0.06,
                by,
                bz + t * rise + math.cos(t * math.tau + idx * 0.7) * 0.03,
            )
            o.keyframe_insert(data_path="location", frame=f)


def _animate_thakur_breathing(frame_end):
    arm = bpy.data.objects.get("Thakur_Armature")
    if not arm or arm.type != "ARMATURE":
        return
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm.pose.bones
    for bname in ("spine_01", "spine_02", "head"):
        if bname in pb:
            pb[bname].rotation_mode = "XYZ"
    step = 24
    for f in range(1, frame_end + 1, step):
        t = (f - 1) / float(frame_end - 1)
        breath = math.sin(t * math.tau * 2.5)
        sway = math.sin(t * math.tau * 1.0)
        if "spine_02" in pb:
            pb["spine_02"].rotation_euler = (math.radians(1.3 * breath), 0.0, 0.0)
            pb["spine_02"].keyframe_insert(data_path="rotation_euler", frame=f)
        if "head" in pb:
            pb["head"].rotation_euler = (math.radians(-0.8 * breath), math.radians(1.8 * sway), 0.0)
            pb["head"].keyframe_insert(data_path="rotation_euler", frame=f)
    bpy.ops.object.mode_set(mode="OBJECT")


def _configure_render(scene, frame_end):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = frame_end
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
    except Exception:
        pass


def _render_still_and_mp4(scene, still_frame, still_path, mp4_path):
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(still_frame)
    scene.render.filepath = str(still_path)
    bpy.ops.render.render(write_still=True)
    print("Saved preview still:", still_path)

    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = str(mp4_path)
    bpy.ops.render.render(animation=True)
    print("Rendered MP4:", mp4_path)


def build_shot1_cinematic_garden():
    """Shot 1 (245 frames = 10.2s): 3D Balak Thakur seated inside the full-frame painted
    Sunlit Bengal Village Garden with foreground bamboo parallax & golden dust motes.
    """
    bpy.ops.wm.open_mainfile(filepath=str(MASTER_BLEND))
    scene = bpy.context.scene
    _configure_render(scene, 245)

    # Remove bare beige floor & solid mat box so the full-frame painted garden mat shows cleanly!
    for name in ("Env_Courtyard_Ground", "Env_Woven_Mat", "Env_Garden_Backdrop", "Thakur_Mat"):
        o = bpy.data.objects.get(name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    cam_y0 = -2.10
    _make_backdrop_card("Cin_Garden_BG", GARDEN_BG, cam_y0, y_pos=1.20, width_at_y0=1.80, aspect=1678.0 / 937.0, use_alpha=False, z_center=0.42)
    _make_backdrop_card("Cin_FG_Bamboo_L", BAM_L, cam_y0, y_pos=-0.32, width_at_y0=1.80, aspect=1678.0 / 937.0, use_alpha=True, z_center=0.42)
    _make_backdrop_card("Cin_FG_Bamboo_R", BAM_R, cam_y0, y_pos=-0.32, width_at_y0=1.80, aspect=1678.0 / 937.0, use_alpha=True, z_center=0.42)

    _add_soft_ground_shadow("Shadow_Garden_Mat", loc=(0.0, -0.02, 0.015), rx=0.35, ry=0.22, darkness=0.38)
    _add_glowing_motes("GardenMote", 20, (1.0, 0.94, 0.56), 2.3, (-0.85, 0.85), (-0.30, 0.55), (0.10, 0.88), 245, seed=11, rise=0.18)
    _animate_thakur_breathing(245)

    # Position divine halo right behind 3D Thakur's head
    halo = bpy.data.objects.get("Env_Divine_Halo")
    if halo:
        halo.location = (0.0, 0.45, 0.58)
        halo.scale = (0.85, 1.0, 0.85)

    cd = bpy.data.cameras.new("Cam_Cin_Shot1")
    cd.lens = 46.0
    cam = bpy.data.objects.new("Cam_Cin_Shot1", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (-0.06, cam_y0, 0.45), (0.0, 0.0, 0.41)),
        (122, (0.02, cam_y0 + 0.16, 0.44), (0.0, 0.0, 0.41)),
        (245, (0.06, cam_y0 + 0.28, 0.43), (0.0, 0.0, 0.41)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Cin_Shot1_Garden3D.blend"))
    _render_still_and_mp4(scene, 120, OUT_DIR / "cin_shot1_preview.png", OUT_DIR / "cin_shot1.mp4")


def build_shot2a_ashram_gate():
    """Shot 2A (240 frames = 10.0s): Cinematic 3D push-in through Baradi Ashram Banyan Gate
    with drifting 3D golden fireflies & flickering diya light atmosphere.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _configure_render(scene, 240)

    cam_y0 = -3.80
    _make_backdrop_card("Cin_Ashram_Gate_BG", PLATE_GATE, cam_y0, y_pos=0.60, width_at_y0=3.10, aspect=16.0 / 9.0, use_alpha=False, z_center=0.0)
    _add_glowing_motes("AshramFirefly", 26, (1.0, 0.88, 0.42), 2.8, (-1.45, 1.45), (-0.45, 0.35), (-0.75, 0.72), 240, seed=1919, rise=0.14)

    cd = bpy.data.cameras.new("Cam_Cin_Shot2A")
    cd.lens = 47.0
    cam = bpy.data.objects.new("Cam_Cin_Shot2A", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (-0.08, cam_y0, 0.03), (0.0, 0.60, 0.0)),
        (120, (0.0, cam_y0 + 0.24, 0.01), (0.0, 0.60, 0.0)),
        (240, (0.05, cam_y0 + 0.45, -0.02), (0.0, 0.60, -0.02)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Cin_Shot2A_Gate3D.blend"))
    _render_still_and_mp4(scene, 120, OUT_DIR / "cin_shot2a_preview.png", OUT_DIR / "cin_shot2a.mp4")


def build_shot2b_thakur_at_dhuni():
    """Shot 2B (410 frames = 17.1s): Real 3D Balak Thakur seated inside the Cinematic Baradi Ashram
    Veranda right on the painted woven mat beside the glowing Dhuni fire, illuminated by real
    animated flickering 3D firelight + cool indigo moonlight rim + 3D rising embers!
    """
    bpy.ops.wm.open_mainfile(filepath=str(MASTER_BLEND))
    scene = bpy.context.scene
    _configure_render(scene, 410)

    # Remove daytime environment objects
    for name in ("Env_Courtyard_Ground", "Env_Woven_Mat", "Env_Garden_Backdrop", "Thakur_Mat"):
        o = bpy.data.objects.get(name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    # Replace daytime lights with warm flickering Dhuni Firelight (right-front) + Indigo Moonlight Rim (back-left)
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    # Subtle indigo night ambient for diffuse rays so firelight carves warm orange-gold glow across 3D Thakur!
    world = scene.world
    if world and world.use_nodes:
        for nd in world.node_tree.nodes:
            if nd.type == "BACKGROUND":
                nd.inputs["Color"].default_value = (0.14, 0.16, 0.28, 1.0)
                nd.inputs["Strength"].default_value = 0.26

    # Animated Dhuni Firelight coming from the fire pit to Thakur's right (+X, front-right)
    ld_fire = bpy.data.lights.new("Light_Dhuni_Fire", type="POINT")
    ld_fire.color = (1.0, 0.62, 0.26)
    ld_fire.energy = 85.0
    ld_fire.shadow_soft_size = 0.25
    lo_fire = bpy.data.objects.new("Light_Dhuni_Fire", ld_fire)
    lo_fire.location = (0.58, -0.55, 0.38)
    scene.collection.objects.link(lo_fire)
    for f in range(1, 411, 12):
        ld_fire.energy = 78.0 + 22.0 * math.sin(f * 0.30) + 10.0 * math.cos(f * 0.71)
        ld_fire.keyframe_insert(data_path="energy", frame=f)

    # Soft cool moonlight rim from the starry ashram archways behind
    ld_moon = bpy.data.lights.new("Light_Moon_ArchRim", type="SUN")
    ld_moon.color = (0.62, 0.76, 1.0)
    ld_moon.energy = 0.85
    lo_moon = bpy.data.objects.new("Light_Moon_ArchRim", ld_moon)
    lo_moon.rotation_euler = (math.radians(125.0), 0.0, math.radians(-22.0))
    scene.collection.objects.link(lo_moon)

    # Warm overhead lantern fill from the hanging brass lantern in the veranda
    ld_lant = bpy.data.lights.new("Light_Veranda_Lantern", type="AREA")
    ld_lant.color = (1.0, 0.80, 0.45)
    ld_lant.energy = 14.0
    lo_lant = bpy.data.objects.new("Light_Veranda_Lantern", ld_lant)
    lo_lant.location = (0.35, -0.30, 1.45)
    lo_lant.rotation_euler = (math.radians(18.0), math.radians(14.0), 0.0)
    scene.collection.objects.link(lo_lant)

    # Stage 3D Balak Thakur + ALL ThakurInk_* shells cleanly together on the foreground-left woven mat!
    arm = bpy.data.objects.get("Thakur_Armature")
    if arm:
        # Ensure every Thakur_* and ThakurInk_* mesh moves in lockstep with Thakur_Armature
        for obj in bpy.data.objects:
            if obj.type == "MESH" and obj.name.startswith(("Thakur_", "ThakurInk_")) and obj.parent is None:
                obj.parent = arm
                obj.matrix_parent_inverse = arm.matrix_world.inverted()
        arm.location = (-0.28, 0.02, 0.0)
        arm.rotation_euler = (0.0, 0.0, math.radians(-16.0))
        arm.scale = (0.82, 0.82, 0.82)

    halo = bpy.data.objects.get("Env_Divine_Halo")
    if halo:
        halo.location = (-0.28, 0.32, 0.50)
        halo.scale = (0.72, 1.0, 0.72)

    cam_y0 = -2.35
    _make_backdrop_card("Cin_Ashram_Dhuni_BG", PLATE_DHUNI, cam_y0, y_pos=1.25, width_at_y0=2.05, aspect=16.0 / 9.0, use_alpha=False, strength=0.95, z_center=0.45)
    _add_soft_ground_shadow("Shadow_Dhuni_Mat", loc=(-0.28, 0.00, 0.012), rx=0.31, ry=0.20, darkness=0.52)

    # Floating 3D glowing fire embers rising from the Dhuni pit (right-center of frame)
    _add_glowing_motes("DhuniEmber", 28, (1.0, 0.68, 0.22), 3.4, (-0.10, 0.42), (-0.25, 0.35), (0.08, 0.55), 410, seed=77, rise=0.48)
    _animate_thakur_breathing(410)

    cd = bpy.data.cameras.new("Cam_Cin_Shot2B")
    cd.lens = 45.0
    cam = bpy.data.objects.new("Cam_Cin_Shot2B", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (0.04, cam_y0, 0.52), (-0.02, 0.0, 0.44)),
        (205, (-0.04, cam_y0 + 0.22, 0.48), (-0.12, 0.0, 0.43)),
        (410, (-0.12, cam_y0 + 0.42, 0.45), (-0.20, 0.0, 0.42)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Cin_Shot2B_Dhuni3D.blend"))

    # Render still + 2 clean chunks (1..205 & 206..410) for crash-free FFMPEG
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(260)
    scene.render.filepath = str(OUT_DIR / "cin_shot2b_preview.png")
    bpy.ops.render.render(write_still=True)
    print("Saved preview still:", OUT_DIR / "cin_shot2b_preview.png")

    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    for f0, f1, ppath in (
        (1, 205, OUT_DIR / "cin_shot2b_p1.mp4"),
        (206, 410, OUT_DIR / "cin_shot2b_p2.mp4"),
    ):
        scene.frame_start = f0
        scene.frame_end = f1
        scene.render.filepath = str(ppath)
        bpy.ops.render.render(animation=True)
        print("Rendered chunk:", ppath)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_shot1_cinematic_garden()
    build_shot2a_ashram_gate()
    build_shot2b_thakur_at_dhuni()


if __name__ == "__main__":
    main()
