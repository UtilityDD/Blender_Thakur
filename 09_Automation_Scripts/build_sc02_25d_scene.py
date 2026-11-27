"""Episode 1 — Scene 2: Village Courtyard Morning Path (2.5D Multiplane + Natural Blink).
144 Frames = 6.0s @ 24 FPS, 1920x1080 H.264 MP4.

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/build_sc02_25d_scene.py
"""

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ROOT / "05_Scene_Compositions" / "SC02_Village_Path" / "Layers"
SCENE_OUT = ROOT / "05_Scene_Compositions" / "SC02_Village_Path" / "THAKUR_SC02_25D_V001.blend"
PREVIEWS = ROOT / "06_Render_Outputs" / "Previews"
MP4_OUT = ROOT / "06_Render_Outputs" / "1080p_MP4" / "THAKUR_SC02_25D_GHIBLI.mp4"

FPS = 24
FRAME_START = 1
FRAME_END = 144
CAM_Y0 = -4.20
PLANE_W = 3.20
PLANE_H = 3.20 * (1080.0 / 1920.0)  # Exact 16:9 aspect ratio


def _make_subdivided_card(name, width, height, nx=1, nz=1, y_pos=0.0):
    persp_scale = (y_pos - CAM_Y0) / (0.0 - CAM_Y0)
    hw = width * 0.5 * persp_scale
    hh = height * 0.5 * persp_scale

    bm = bmesh.new()
    grid = []
    for j in range(nz + 1):
        v = j / nz
        z = -hh + v * (2.0 * hh)
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = -hw + u * (2.0 * hw)
            row.append(bm.verts.new((x, y_pos, z)))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            uvs = [
                (i / nx, j / nz),
                ((i + 1) / nx, j / nz),
                ((i + 1) / nx, (j + 1) / nz),
                (i / nx, (j + 1) / nz),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _make_image_material(name, img_path, use_alpha=True):
    img = bpy.data.images.load(str(img_path), check_existing=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if use_alpha:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if hasattr(mat, "blend_method"):
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(tex.outputs["Color"], emit.inputs["Color"])

    if use_alpha:
        tr = nodes.new("ShaderNodeBsdfTransparent")
        mix = nodes.new("ShaderNodeMixShader")
        links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
        links.new(tr.outputs["BSDF"], mix.inputs[1])
        links.new(emit.outputs["Emission"], mix.inputs[2])
        links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_blinking_thakur_material(name):
    """Pixel-locked 3-stage natural Studio Ghibli blink shader for standing Balak Thakur."""
    img_open = bpy.data.images.load(str(LAYERS / "layer1_thakur_standing.png"), check_existing=True)
    img_half = bpy.data.images.load(str(LAYERS / "layer1_thakur_standing_halfblink.png"), check_existing=True)
    img_closed = bpy.data.images.load(str(LAYERS / "layer1_thakur_standing_closed.png"), check_existing=True)

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        try:
            mat.blend_method = "BLEND"
        except Exception:
            pass

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")

    t_open = nodes.new("ShaderNodeTexImage")
    t_open.image = img_open
    t_open.extension = "CLIP"

    t_half = nodes.new("ShaderNodeTexImage")
    t_half.image = img_half
    t_half.extension = "CLIP"

    t_closed = nodes.new("ShaderNodeTexImage")
    t_closed.image = img_closed
    t_closed.extension = "CLIP"

    mix_half = nodes.new("ShaderNodeMix")
    mix_half.data_type = "RGBA"
    mix_half.name = "Blink_Half_Mix"
    mix_half.inputs["Factor"].default_value = 0.0
    links.new(t_open.outputs["Color"], mix_half.inputs["A"])
    links.new(t_half.outputs["Color"], mix_half.inputs["B"])

    mix_closed = nodes.new("ShaderNodeMix")
    mix_closed.data_type = "RGBA"
    mix_closed.name = "Blink_Closed_Mix"
    mix_closed.inputs["Factor"].default_value = 0.0
    links.new(mix_half.outputs["Result"], mix_closed.inputs["A"])
    links.new(t_closed.outputs["Color"], mix_closed.inputs["B"])

    # 2 natural meditative blinks over 6.0s (144 frames @ 24 FPS):
    # Blink 1: f41(open) -> f42(half) -> f43-45(closed) -> f46(half) -> f47(open)
    # Blink 2: f105(open) -> f106(half) -> f107-109(closed) -> f110(half) -> f111(open)
    blink_schedule = (
        (1, 0.0, 0.0),
        (41, 0.0, 0.0), (42, 1.0, 0.0), (43, 0.0, 1.0), (45, 0.0, 1.0), (46, 1.0, 0.0), (47, 0.0, 0.0),
        (105, 0.0, 0.0), (106, 1.0, 0.0), (107, 0.0, 1.0), (109, 0.0, 1.0), (110, 1.0, 0.0), (111, 0.0, 0.0),
        (144, 0.0, 0.0),
    )
    for f, f_half, f_closed in blink_schedule:
        mix_half.inputs["Factor"].default_value = f_half
        mix_half.inputs["Factor"].keyframe_insert(data_path="default_value", frame=f)
        mix_closed.inputs["Factor"].default_value = f_closed
        mix_closed.inputs["Factor"].keyframe_insert(data_path="default_value", frame=f)

    if mat.node_tree.animation_data and mat.node_tree.animation_data.action:
        try:
            for fc in mat.node_tree.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
        except Exception:
            pass

    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(mix_closed.outputs["Result"], emit.inputs["Color"])

    tr = nodes.new("ShaderNodeBsdfTransparent")
    mix_a = nodes.new("ShaderNodeMixShader")
    links.new(t_open.outputs["Alpha"], mix_a.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mix_a.inputs[1])
    links.new(emit.outputs["Emission"], mix_a.inputs[2])
    links.new(mix_a.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_standing_25d_rig(thakur_card):
    """2.5D Armature: anchors bare feet on earthen path, breathes torso, gently sways head
    and gives a soft living blessing sway to the raised Abhaya Mudra right hand!
    """
    arm_data = bpy.data.armatures.new("Thakur_SC02_Rig_Data")
    arm_obj = bpy.data.objects.new("Thakur_SC02_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_b(name, h, t, parent=None):
        b = eb.new(name)
        b.head = Vector(h)
        b.tail = Vector(t)
        if parent:
            b.parent = parent
        return b

    # Card spans x in [-1.6, +1.6], z in [-0.9, +0.9]; standing Thakur centered at x ~ +0.04
    feet = add_b("feet_anchor", (0.04, 0.0, -0.84), (0.04, 0.0, -0.45))
    torso = add_b("torso_breath", (0.04, 0.0, -0.45), (0.04, 0.0, 0.30), feet)
    head = add_b("head_sway", (0.04, 0.0, 0.30), (0.04, 0.0, 0.72), torso)
    hand = add_b("hand_blessing", (-0.16, 0.0, -0.02), (-0.25, 0.0, 0.24), torso)
    bpy.ops.object.mode_set(mode="OBJECT")

    vg_feet = thakur_card.vertex_groups.new(name="feet_anchor")
    vg_torso = thakur_card.vertex_groups.new(name="torso_breath")
    vg_head = thakur_card.vertex_groups.new(name="head_sway")
    vg_hand = thakur_card.vertex_groups.new(name="hand_blessing")

    for v in thakur_card.data.vertices:
        x, z = v.co.x, v.co.z
        w_feet = max(0.0, min(1.0, (-0.42 - z) / 0.28))
        w_head = max(0.0, min(1.0, (z - 0.28) / 0.16)) * max(0.0, min(1.0, (x + 0.14) / 0.14))
        # Raised right hand sits around x in [-0.34, -0.14], z in [-0.04, +0.34]
        dx = (x - (-0.24)) / 0.12
        dz = (z - 0.14) / 0.22
        w_hand = max(0.0, min(1.0, 1.0 - math.sqrt(dx * dx + dz * dz)))
        w_torso = max(0.0, 1.0 - w_feet - w_head - w_hand)
        tot = w_feet + w_torso + w_head + w_hand + 1e-6
        vg_feet.add([v.index], w_feet / tot, "REPLACE")
        vg_torso.add([v.index], w_torso / tot, "REPLACE")
        vg_head.add([v.index], w_head / tot, "REPLACE")
        vg_hand.add([v.index], w_hand / tot, "REPLACE")

    mod = thakur_card.modifiers.new("Rig25D", "ARMATURE")
    mod.object = arm_obj
    thakur_card.parent = arm_obj

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones
    for bn in ("torso_breath", "head_sway", "hand_blessing"):
        pb[bn].rotation_mode = "XYZ"

    for f in range(FRAME_START, FRAME_END + 1, 12):
        t = (f - 1) / float(FRAME_END - 1)
        breath = math.sin(t * math.tau * 2.0)
        sway = math.sin(t * math.tau * 1.0)
        pb["torso_breath"].scale = (1.0 + 0.006 * breath, 1.0, 1.0 + 0.010 * breath)
        pb["torso_breath"].keyframe_insert(data_path="scale", frame=f)
        pb["head_sway"].rotation_euler = (0.0, math.radians(1.5 * sway), 0.0)
        pb["head_sway"].keyframe_insert(data_path="rotation_euler", frame=f)
        pb["hand_blessing"].rotation_euler = (0.0, math.radians(2.8 * math.sin(t * math.tau * 1.0 + 0.6)), 0.0)
        pb["hand_blessing"].keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _build_3d_golden_bokeh():
    mat = bpy.data.materials.new("M_SC02_Bokeh")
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
    ramp.color_ramp.elements[1].color = (0.70, 0.70, 0.70, 1.0)
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    tr = nodes.new("ShaderNodeBsdfTransparent")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.94, 0.56, 1.0)
    em.inputs["Strength"].default_value = 2.0
    mx = nodes.new("ShaderNodeMixShader")
    links.new(ramp.outputs["Color"], mx.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mx.inputs[1])
    links.new(em.outputs["Emission"], mx.inputs[2])
    links.new(mx.outputs["Shader"], out.inputs["Surface"])

    coords = [
        (-1.25, -0.20, -0.35, 0.044), (-0.82, 0.35, 0.15, 0.036), (-0.48, 0.45, 0.42, 0.032),
        (-1.05, -0.15, 0.25, 0.034), (-0.60, 0.25, -0.52, 0.040), (-0.25, 0.50, 0.62, 0.028),
        (0.45, 0.35, 0.48, 0.036), (0.85, -0.18, 0.20, 0.044), (1.15, -0.25, -0.25, 0.040),
        (0.62, 0.42, -0.20, 0.030), (0.35, 0.55, 0.68, 0.032), (-0.72, 0.45, -0.12, 0.028),
        (0.95, 0.25, 0.55, 0.036), (-1.32, 0.15, -0.05, 0.042), (0.72, -0.15, -0.48, 0.032),
        (-0.42, -0.20, -0.55, 0.030), (0.22, 0.44, 0.72, 0.026), (-0.88, 0.38, 0.48, 0.034),
    ]
    for idx, (bx, by, bz, r) in enumerate(coords, start=1):
        bm = bmesh.new()
        bm.faces.new((
            bm.verts.new((-r, 0, -r)),
            bm.verts.new((r, 0, -r)),
            bm.verts.new((r, 0, r)),
            bm.verts.new((-r, 0, r)),
        ))
        m = bpy.data.meshes.new("SC02_Bokeh_%d_Mesh" % idx)
        bm.to_mesh(m)
        bm.free()
        obj = bpy.data.objects.new("SC02_Bokeh_%d" % idx, m)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(mat)
        for f in (1, 48, 96, 144):
            t = (f - 1) / float(FRAME_END - 1)
            obj.location = (
                bx + math.sin(t * math.tau + idx * 0.75) * 0.05,
                by,
                bz + t * 0.17,
            )
            obj.keyframe_insert(data_path="location", frame=f)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        pass
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
    except Exception:
        pass

    # 1. Multiplane Layers (clean BG + standing rigged Thakur hero; spotless edges!)
    bg = _make_subdivided_card("Layer0_BG_Courtyard", PLANE_W, PLANE_H, nx=1, nz=1, y_pos=0.90)
    bg.data.materials.append(_make_image_material("M_SC02_BG", LAYERS / "layer0_bg_courtyard_inpainted.png", use_alpha=False))

    thakur = _make_subdivided_card("Layer1_Thakur_Standing", PLANE_W, PLANE_H, nx=28, nz=28, y_pos=0.0)
    thakur.data.materials.append(_make_blinking_thakur_material("M_SC02_Thakur"))

    # 2. Standing 2.5D Rig + Golden Morning Bokeh
    _build_standing_25d_rig(thakur)
    _build_3d_golden_bokeh()

    # 3. Studio Ghibli Camera: gentle slow push-in along the sunlit village path
    cam_d = bpy.data.cameras.new("Cam_SC02_Hero")
    cam_d.lens = 47.0
    cam = bpy.data.objects.new("Cam_SC02_Hero", cam_d)
    scene.collection.objects.link(cam)
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = cam

    for f, cx, cy, cz in (
        (1, -0.025, CAM_Y0, 0.0),
        (72, 0.015, CAM_Y0 + 0.14, 0.018),
        (144, 0.030, CAM_Y0 + 0.24, 0.012),
    ):
        cam.location = (cx, cy, cz)
        cam.keyframe_insert(data_path="location", frame=f)

    SCENE_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT))
    print("Saved Scene 2 Blender file:", SCENE_OUT)

    # Verification stills
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    for f, fname in (
        (1, "sc02_f001_calm.png"),
        (44, "sc02_f044_blink.png"),
        (120, "sc02_f120_parallax.png"),
    ):
        scene.frame_set(f)
        scene.render.filepath = str(PREVIEWS / fname)
        bpy.ops.render.render(write_still=True)
        print("Rendered Scene 2 still:", scene.render.filepath)

    # Render full 144-frame (6.0s @ 24 FPS) 1080p H.264 MP4
    MP4_OUT.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = str(MP4_OUT)
    bpy.ops.render.render(animation=True)
    print("Rendered Scene 2 1080p MP4:", MP4_OUT)


if __name__ == "__main__":
    main()
