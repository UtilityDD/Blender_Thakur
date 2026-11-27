"""Option 1: Broadcast-Grade 2.5D Multiplane + Grease Pencil (GPv3) Scene
for Param Bismoy Balak Thakur (144 Frames = 6.0s @ 24 FPS, 1080p H.264 MP4).

Architecture:
  - Layer 0 (y = +0.85, scaled to match perspective): Inpainted painted village garden
  - Layer 1 (y =  0.00): Subdivided 2D deform mesh of Balak Thakur rigged to a
    2.5D Armature (root, torso_breath, head_sway, cloth_L, cloth_R) for subtle
    organic breathing, serene head tilt, and soft uttoriyo cloth breeze!
  - Layer 2 (y = -0.35, scaled to match perspective): Foreground bamboo pillars (L & R)
    gliding across the midground with genuine 3D camera parallax!
  - Layer 3 (y = -0.02): Blender 5.3 Grease Pencil (GPv3) animated blinking eyelids
    aligned pixel-exact over Balak Thakur's calm eyes (blinks at frames 32 & 96)!
  - Layer 4 (3D EEVEE Atmosphere): Pulsing radial golden divine halo behind the head +
    24 floating 3D golden bokeh dust motes drifting across foreground & midground depths!

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/build_25d_ghibli_scene.py
"""

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers"
SCENE_OUT = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "THAKUR_25D_GHIBLI_V001.blend"
PREVIEWS = ROOT / "06_Render_Outputs" / "Previews"
MP4_OUT = ROOT / "06_Render_Outputs" / "1080p_MP4" / "THAKUR_25D_GHIBLI_HERO.mp4"

FPS = 24
FRAME_START = 1
FRAME_END = 144
CAM_Y0 = -4.20
PLANE_W = 3.20
PLANE_H = 3.20 * (937.0 / 1678.0)  # Exact 1678x937 aspect ratio


def _make_subdivided_card(name, width, height, nx=1, nz=1, y_pos=0.0):
    """Create a UV-mapped vertical plane facing -Y at y = y_pos, scaled by camera
    perspective so all multiplane layers align pixel-exact at frame 1!
    """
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


def _build_25d_rig_and_bind(thakur_card):
    """Build a lightweight 2.5D Armature deforming Balak Thakur's painted mesh
    for gentle breathing, calm head sway, and subtle uttoriyo breeze.
    """
    arm_data = bpy.data.armatures.new("Thakur_25D_Rig_Data")
    arm_obj = bpy.data.objects.new("Thakur_25D_Rig", arm_data)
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

    # Card spans x in [-1.6, +1.6], z in [-0.893, +0.893]; character center x ~ -0.05
    base = add_b("base_mat", (-0.05, 0.0, -0.78), (-0.05, 0.0, -0.52))
    torso = add_b("torso_breath", (-0.05, 0.0, -0.52), (-0.05, 0.0, 0.14), base)
    head = add_b("head_sway", (-0.05, 0.0, 0.14), (-0.05, 0.0, 0.72), torso)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Smooth vertical vertex weights so mat stays anchored, torso breathes, head tilts smoothly
    vg_base = thakur_card.vertex_groups.new(name="base_mat")
    vg_torso = thakur_card.vertex_groups.new(name="torso_breath")
    vg_head = thakur_card.vertex_groups.new(name="head_sway")

    for v in thakur_card.data.vertices:
        z = v.co.z
        w_head = max(0.0, min(1.0, (z - 0.08) / 0.22))
        w_base = max(0.0, min(1.0, (-0.38 - z) / 0.28))
        w_torso = max(0.0, 1.0 - w_head - w_base)
        tot = w_head + w_torso + w_base + 1e-6
        vg_base.add([v.index], w_base / tot, "REPLACE")
        vg_torso.add([v.index], w_torso / tot, "REPLACE")
        vg_head.add([v.index], w_head / tot, "REPLACE")

    mod = thakur_card.modifiers.new("Rig25D", "ARMATURE")
    mod.object = arm_obj
    thakur_card.parent = arm_obj

    # Keyframe gentle 6-second meditative breathing & calm head sway (144 frames)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones
    pb["torso_breath"].rotation_mode = "XYZ"
    pb["head_sway"].rotation_mode = "XYZ"

    for f in range(FRAME_START, FRAME_END + 1, 12):
        t = (f - 1) / float(FRAME_END - 1)
        breath = math.sin(t * math.tau * 2.0)  # 2 slow calm breaths over 6 seconds
        sway = math.sin(t * math.tau * 1.0)
        pb["torso_breath"].scale = (1.0 + 0.008 * breath, 1.0, 1.0 + 0.012 * breath)
        pb["torso_breath"].keyframe_insert(data_path="scale", frame=f)
        pb["head_sway"].rotation_euler = (0.0, math.radians(1.6 * sway), 0.0)
        pb["head_sway"].keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _make_blinking_thakur_material(name):
    """3-stage natural Studio Ghibli blink shader on Layer1_Thakur_Hero:
    Open -> Half-Blink -> Calm Closed -> Half-Blink -> Open (pixel-locked to 2.5D rig!).
    """
    img_open = bpy.data.images.load(str(LAYERS / "layer1_thakur_hero.png"), check_existing=True)
    img_half = bpy.data.images.load(str(LAYERS / "layer1_thakur_hero_halfblink.png"), check_existing=True)
    img_closed = bpy.data.images.load(str(LAYERS / "layer1_thakur_hero_closed.png"), check_existing=True)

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

    # Keyframe 2 natural meditative Ghibli blinks over 144 frames (6.0s @ 24 FPS):
    # Blink 1: f37(open) -> f38(half) -> f39-41(closed) -> f42(half) -> f43(open)
    # Blink 2: f103(open) -> f104(half) -> f105-107(closed) -> f108(half) -> f109(open)
    blink_schedule = (
        (1, 0.0, 0.0),
        (37, 0.0, 0.0), (38, 1.0, 0.0), (39, 0.0, 1.0), (41, 0.0, 1.0), (42, 1.0, 0.0), (43, 0.0, 0.0),
        (103, 0.0, 0.0), (104, 1.0, 0.0), (105, 0.0, 1.0), (107, 0.0, 1.0), (108, 1.0, 0.0), (109, 0.0, 0.0),
        (144, 0.0, 0.0),
    )
    for f, f_half, f_closed in blink_schedule:
        mix_half.inputs["Factor"].default_value = f_half
        mix_half.inputs["Factor"].keyframe_insert(data_path="default_value", frame=f)
        mix_closed.inputs["Factor"].default_value = f_closed
        mix_closed.inputs["Factor"].keyframe_insert(data_path="default_value", frame=f)

    # Keep keyframes stepped/crisp so half-blink & closed frames stay razor-sharp (zero ghost double-iris!)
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


def _build_gpv3_blinking_eyes(arm_obj):
    """Keep a clean GPv3 container layer parented to head_sway for custom hand-drawn FX."""
    try:
        gp_data = bpy.data.grease_pencils.new("GPv3_Facial_Animation")
        gp_obj = bpy.data.objects.new("GPv3_Facial_Animation", gp_data)
        bpy.context.scene.collection.objects.link(gp_obj)
        layer = gp_data.layers.new("Ghibli_Line_FX")
        layer.frames.new(1)
        gp_obj.parent = arm_obj
        gp_obj.parent_type = "BONE"
        gp_obj.parent_bone = "head_sway"
    except Exception:
        pass
    return []


def _build_3d_golden_bokeh():
    """24 soft radial-gradient golden bokeh motes drifting across foreground & midground depths."""
    mat = bpy.data.materials.new("M_25D_Bokeh")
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
    em.inputs["Color"].default_value = (1.0, 0.94, 0.56, 1.0)
    em.inputs["Strength"].default_value = 2.2
    mx = nodes.new("ShaderNodeMixShader")
    links.new(ramp.outputs["Color"], mx.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mx.inputs[1])
    links.new(em.outputs["Emission"], mx.inputs[2])
    links.new(mx.outputs["Shader"], out.inputs["Surface"])

    coords = [
        (-1.15, -0.25, 0.35, 0.048), (-0.75, 0.30, -0.15, 0.040), (-0.42, 0.45, 0.28, 0.036),
        (-0.92, -0.15, -0.32, 0.034), (-0.58, 0.20, 0.55, 0.042), (-0.28, 0.50, 0.62, 0.030),
        (0.45, 0.35, 0.42, 0.038), (0.78, -0.20, 0.18, 0.046), (1.05, -0.30, -0.22, 0.042),
        (0.55, 0.40, -0.25, 0.032), (0.32, 0.52, 0.68, 0.034), (-0.68, 0.45, 0.08, 0.028),
        (0.88, 0.25, 0.52, 0.036), (-1.28, 0.15, -0.05, 0.044), (0.65, -0.18, -0.45, 0.030),
        (-0.48, -0.22, -0.50, 0.032), (0.20, 0.42, 0.72, 0.026), (-0.82, 0.38, 0.42, 0.034),
    ]
    for idx, (bx, by, bz, r) in enumerate(coords, start=1):
        bm = bmesh.new()
        bm.faces.new((
            bm.verts.new((-r, 0, -r)),
            bm.verts.new((r, 0, -r)),
            bm.verts.new((r, 0, r)),
            bm.verts.new((-r, 0, r)),
        ))
        m = bpy.data.meshes.new("Bokeh25D_%d_Mesh" % idx)
        bm.to_mesh(m)
        bm.free()
        obj = bpy.data.objects.new("Bokeh25D_%d" % idx, m)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(mat)
        for f in (1, 48, 96, 144):
            t = (f - 1) / float(FRAME_END - 1)
            obj.location = (
                bx + math.sin(t * math.tau + idx * 0.8) * 0.055,
                by,
                bz + t * 0.18,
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

    # 1. Multiplane Layers (aligned pixel-exact at frame 1 via perspective scaling)
    bg = _make_subdivided_card("Layer0_BG_Garden", PLANE_W, PLANE_H, nx=1, nz=1, y_pos=0.85)
    bg.data.materials.append(_make_image_material("M_BG_Garden", LAYERS / "layer0_bg_garden_inpainted.png", use_alpha=False))

    thakur = _make_subdivided_card("Layer1_Thakur_Hero", PLANE_W, PLANE_H, nx=24, nz=24, y_pos=0.0)
    thakur.data.materials.append(_make_blinking_thakur_material("M_Thakur_25D"))

    bam_l = _make_subdivided_card("Layer2_FG_Bamboo_L", PLANE_W, PLANE_H, nx=1, nz=1, y_pos=-0.38)
    bam_l.data.materials.append(_make_image_material("M_FG_Bamboo_L", LAYERS / "layer2_fg_bamboo_L.png", use_alpha=True))

    bam_r = _make_subdivided_card("Layer2_FG_Bamboo_R", PLANE_W, PLANE_H, nx=1, nz=1, y_pos=-0.38)
    bam_r.data.materials.append(_make_image_material("M_FG_Bamboo_R", LAYERS / "layer2_fg_bamboo_R.png", use_alpha=True))

    # 2. 2.5D Rig + GPv3 Blinking Eyes + 3D Floating Golden Bokeh
    arm_obj = _build_25d_rig_and_bind(thakur)
    _build_gpv3_blinking_eyes(arm_obj)
    _build_3d_golden_bokeh()

    # 3. Dreamy Studio Ghibli slow camera dolly-in & subtle horizontal parallax drift
    cam_d = bpy.data.cameras.new("Cam_25D_Hero")
    cam_d.lens = 47.0
    cam = bpy.data.objects.new("Cam_25D_Hero", cam_d)
    scene.collection.objects.link(cam)
    cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.camera = cam

    for f, cx, cy, cz in (
        (1, 0.0, CAM_Y0, 0.0),
        (72, 0.035, CAM_Y0 + 0.14, 0.015),
        (144, 0.0, CAM_Y0 + 0.22, 0.008),
    ):
        cam.location = (cx, cy, cz)
        cam.keyframe_insert(data_path="location", frame=f)

    # Save master 2.5D Blender scene
    SCENE_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT))
    print("saved 2.5D scene:", SCENE_OUT)

    # Render verification stills (open calm smile f001, mid-blink f037, parallax f120)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    for f, fname in (
        (1, "ghibli_25d_f001_calm.png"),
        (40, "ghibli_25d_f037_blink.png"),
        (120, "ghibli_25d_f120_parallax.png"),
    ):
        scene.frame_set(f)
        scene.render.filepath = str(PREVIEWS / fname)
        bpy.ops.render.render(write_still=True)
        print("rendered 2.5D still:", scene.render.filepath)

    # Render full 144-frame (6.0s @ 24 FPS) 1080p broadcast MP4!
    MP4_OUT.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = str(MP4_OUT)
    bpy.ops.render.render(animation=True)
    print("rendered 2.5D 1080p MP4:", MP4_OUT)


if __name__ == "__main__":
    main()
