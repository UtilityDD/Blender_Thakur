"""Render 3 live Studio Ghibli workflow samples in Blender 5.3 so the user can
visually compare Option 1 (2.5D Multiplane), Option 2 (Hybrid 3D + UV-Projected
2D Face), and Option 3 (Grease Pencil / Cel-Inked 2D Look).

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/render_option_samples.py
"""

import math
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parent.parent
REF_IMG = ROOT / "Divine Glow in a Village Garden.png"
HERO_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_finished.blend"
OUT = ROOT / "06_Render_Outputs" / "Previews"


def _setup_png(scene, w=1280, h=720):
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        pass
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
    except Exception:
        pass


def render_option1_multiplane():
    """Option 1: 2.5D Multiplane Painted Card + 3D Depth Bokeh & Sunbeams in Blender."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _setup_png(scene)

    img = bpy.data.images.load(str(REF_IMG), check_existing=True)

    # 2.5D Painted Plane (16:9 matching reference aspect ratio)
    bm = bmesh.new()
    hw, hh = 1.6, 0.9
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new("PaintedCard_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    card = bpy.data.objects.new("PaintedCard", mesh)
    scene.collection.objects.link(card)

    mat = bpy.data.materials.new("M_PaintedCard")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(tex.outputs["Color"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    card.data.materials.append(mat)

    # Add real 3D foreground golden bokeh motes floating in front of the painted art!
    bmat = bpy.data.materials.new("M_FG_Bokeh")
    bmat.use_nodes = True
    if hasattr(bmat, "surface_render_method"):
        bmat.surface_render_method = "BLENDED"
    bn = bmat.node_tree.nodes
    bl = bmat.node_tree.links
    bn.clear()
    bout = bn.new("ShaderNodeOutputMaterial")
    tc = bn.new("ShaderNodeTexCoord")
    mp = bn.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    bl.new(tc.outputs["Generated"], mp.inputs["Vector"])
    grad = bn.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    bl.new(mp.outputs["Vector"], grad.inputs["Vector"])
    ramp = bn.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.75, 0.75, 0.75, 1.0)
    bl.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    tr = bn.new("ShaderNodeBsdfTransparent")
    em = bn.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.94, 0.56, 1.0)
    em.inputs["Strength"].default_value = 2.4
    mx = bn.new("ShaderNodeMixShader")
    bl.new(ramp.outputs["Color"], mx.inputs["Fac"])
    bl.new(tr.outputs["BSDF"], mx.inputs[1])
    bl.new(em.outputs["Emission"], mx.inputs[2])
    bl.new(mx.outputs["Shader"], bout.inputs["Surface"])

    motes = [
        (-0.85, -0.45, 0.25, 0.065), (-0.52, -0.35, -0.15, 0.048),
        (0.68, -0.40, 0.32, 0.055), (0.45, -0.30, -0.22, 0.042),
        (-0.30, -0.50, 0.45, 0.050), (0.88, -0.45, -0.05, 0.060),
    ]
    for i, (mx_p, my_p, mz_p, r) in enumerate(motes):
        bm2 = bmesh.new()
        bm2.faces.new((
            bm2.verts.new((-r, 0, -r)),
            bm2.verts.new((r, 0, -r)),
            bm2.verts.new((r, 0, r)),
            bm2.verts.new((-r, 0, r)),
        ))
        m2 = bpy.data.meshes.new("FG_Bokeh_%d" % i)
        bm2.to_mesh(m2)
        bm2.free()
        o2 = bpy.data.objects.new("FG_Bokeh_%d" % i, m2)
        o2.location = (mx_p, my_p, mz_p)
        scene.collection.objects.link(o2)
        o2.data.materials.append(bmat)

    # Slight 3D parallax camera
    cam_d = bpy.data.cameras.new("Cam_Opt1")
    cam_d.lens = 50.0
    cam = bpy.data.objects.new("Cam_Opt1", cam_d)
    cam.location = (0.04, -4.30, 0.02)
    cam.rotation_euler = (math.radians(90.0), 0.0, math.radians(-0.6))
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.filepath = str(OUT / "sample_opt1_25d_multiplane.png")
    bpy.ops.render.render(write_still=True)
    print("rendered Option 1:", scene.render.filepath)


def render_option2_hybrid_projected_face():
    """Option 2: Hybrid 3D Body + UV-Projected Hand-Painted Calm Smiling Face from Reference."""
    bpy.ops.wm.open_mainfile(filepath=str(HERO_BLEND))
    scene = bpy.context.scene
    _setup_png(scene)

    # Hide geometric 3D facial feature primitives (keep Head, Hair, Ears, Neck, Body, Garden!)
    hide_prefixes = (
        "Thakur_Eye_", "Thakur_Lash_", "Thakur_LowerLid_", "Thakur_Crease_",
        "Thakur_Brow_", "Thakur_Nose", "Thakur_Nostril_", "Thakur_Mouth",
    )
    for obj in bpy.data.objects:
        if any(obj.name.startswith(p) for p in hide_prefixes):
            obj.hide_render = True
            obj.hide_set(True)

    head = bpy.data.objects.get("Thakur_Head")
    if head is not None and head.type == "MESH":
        img = bpy.data.images.load(str(REF_IMG), check_existing=True)

        # Project front face UVs directly onto the calm smiling face region in Divine Glow in a Village Garden.png
        # Reference face center is at u ~ 0.500, v ~ 0.728; face width ~ 0.120, height ~ 0.228
        mesh = head.data
        uv_layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                vco = mesh.vertices[mesh.loops[li].vertex_index].co
                # Map world head coords (x in [-0.088..0.088], z in [0.50..0.70]) -> reference face UV box
                u = 0.500 + (vco.x / 0.088) * 0.062
                v = 0.728 + ((vco.z - 0.602) / 0.104) * 0.118
                uv_layer.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))

        # Create projected-face Ghibli shader (blending crisp reference face front with warm skin sides/back)
        mat = bpy.data.materials.new("M_Hybrid_Projected_Face")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = "EXTEND"

        # Soft golden backlit rim on top of the painted face
        lw = nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.25
        rim_r = nodes.new("ShaderNodeValToRGB")
        rim_r.color_ramp.elements[0].position = 0.65
        rim_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        rim_r.color_ramp.elements[1].position = 0.92
        rim_r.color_ramp.elements[1].color = (0.40, 0.40, 0.40, 1.0)
        links.new(lw.outputs["Facing"], rim_r.inputs["Fac"])

        mix_rim = nodes.new("ShaderNodeMix")
        mix_rim.data_type = "RGBA"
        mix_rim.blend_type = "SCREEN"
        mix_rim.inputs["B"].default_value = (1.0, 0.92, 0.58, 1.0)
        links.new(rim_r.outputs["Color"], mix_rim.inputs["Factor"])
        links.new(tex.outputs["Color"], mix_rim.inputs["A"])

        emit = nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 1.0
        links.new(mix_rim.outputs["Result"], emit.inputs["Color"])
        links.new(emit.outputs["Emission"], out.inputs["Surface"])

        head.data.materials.clear()
        head.data.materials.append(mat)

    scene.camera = bpy.data.objects["Cam_Hero"]
    scene.render.filepath = str(OUT / "sample_opt2_hybrid_3d_2dface.png")
    bpy.ops.render.render(write_still=True)
    print("rendered Option 2:", scene.render.filepath)


def render_option3_grease_pencil_2d():
    """Option 3: 2D Cel + Blender 5.3 Grease Pencil LineArt Hand-Inked Look."""
    bpy.ops.wm.open_mainfile(filepath=str(HERO_BLEND))
    scene = bpy.context.scene
    _setup_png(scene)

    # Remove inverted-hull meshes so pure Grease Pencil LineArt draws crisp variable-width 2D ink!
    for obj in list(bpy.data.objects):
        if obj.name.startswith("ThakurInk_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Flatten skin/cloth ramps to crisp 2-tone hand-painted Studio Ghibli cel style
    for mname in ("M_Ghibli_Skin", "M_Ghibli_Cloth_White", "M_Ghibli_Hair"):
        mat = bpy.data.materials.get(mname)
        if mat and mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == "VALTORGB" and len(n.color_ramp.elements) >= 2:
                    n.color_ramp.interpolation = "CONSTANT"

    # Add native Blender 5.3 Grease Pencil (GREASEPENCIL) object with LineArt modifier
    try:
        gp_data = bpy.data.grease_pencils.new("GP_Ghibli_Ink")
        gp_obj = bpy.data.objects.new("GP_Ghibli_Ink", gp_data)
        scene.collection.objects.link(gp_obj)
        layer = gp_data.layers.new("Ink_Lines")
        layer.frames.new(1)

        gp_mat = bpy.data.materials.new("M_GP_SepiaInk")
        bpy.data.materials.create_gpencil_data(gp_mat)
        gp_mat.grease_pencil.color = (0.12, 0.06, 0.035, 1.0)
        gp_obj.data.materials.append(gp_mat)

        mod = gp_obj.modifiers.new("LineArt", "LINEART")
        mod.source_type = "SCENE"
        mod.target_layer = "Ink_Lines"
        mod.target_material = gp_mat
        mod.thickness = 14
        mod.use_contour = True
        mod.use_crease = True
        mod.use_material = True
        mod.crease_threshold = math.radians(115.0)
    except Exception as exc:
        print("GP LineArt note:", exc)

    scene.camera = bpy.data.objects["Cam_Hero"]
    scene.render.filepath = str(OUT / "sample_opt3_grease_pencil_2d.png")
    bpy.ops.render.render(write_still=True)
    print("rendered Option 3:", scene.render.filepath)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    render_option1_multiplane()
    render_option2_hybrid_projected_face()
    render_option3_grease_pencil_2d()


if __name__ == "__main__":
    main()

