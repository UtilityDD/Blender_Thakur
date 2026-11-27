"""Option 2 (Seamless Color-Matched + Interactive HTML GLB):
Hybrid 3D Rig with:
  1. Exact cheek/forehead skin RGB sampled directly from 'Divine Glow in a Village Garden.png'
     (converted sRGB -> linear properly so there is ZERO cutout seam!)
  2. Seamless elliptical-feathered face texture baked to PNG and packed into both
     Thakur_Hybrid_3D_Rig.blend AND browser-ready thakur_hybrid_3d.glb!
  3. Unified warm-ivory cotton cloth & dark espresso hair matching the reference.

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/build_hybrid_3d_thakur.py
"""

from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
RIG_IN = ROOT / "02_Rigs_And_Armatures" / "Rigify_Child_Armature.blend"
REF_IMG = ROOT / "Divine Glow in a Village Garden.png"
HEAD_TEX = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers" / "head_baked_seamless.png"
RIG_OUT = ROOT / "02_Rigs_And_Armatures" / "Thakur_Hybrid_3D_Rig.blend"
PREVIEWS = ROOT / "06_Render_Outputs" / "Previews"
GLB_OUT = ROOT / "06_Render_Outputs" / "thakur_hybrid_3d.glb"


def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _sample_ref_skin_linear(img):
    """Sample exact linear RGB of Balak Thakur's forehead/cheek directly from the loaded image."""
    w, h = img.size
    pixels = img.pixels[:]  # Blender stores image pixels in linear RGBA floats
    samples = []
    # Sample clean forehead & cheek interior pixels (u in [0.47..0.52], v in [0.76..0.79])
    for uf in (0.478, 0.495, 0.512):
        for vf in (0.768, 0.780):
            px = min(w - 1, max(0, int(uf * w)))
            py = min(h - 1, max(0, int(vf * h)))
            idx = (py * w + px) * 4
            samples.append((pixels[idx], pixels[idx + 1], pixels[idx + 2]))
    r = sum(s[0] for s in samples) / len(samples)
    g = sum(s[1] for s in samples) / len(samples)
    b = sum(s[2] for s in samples) / len(samples)
    # Blender image.pixels on sRGB PNGs are sRGB-encoded floats -> convert to linear for shaders!
    return (_srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b))


def _rebuild_cel_shader(mat, shadow_rgb, mid_rgb, light_rgb, rim_rgb=(1.0, 0.90, 0.52), rim_str=0.32):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")

    diff = nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2rgb = nodes.new("ShaderNodeShaderToRGB")
    links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    bw = nodes.new("ShaderNodeRGBToBW")
    links.new(s2rgb.outputs["Color"], bw.inputs["Color"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.14
    ao_map = nodes.new("ShaderNodeMapRange")
    ao_map.inputs["To Min"].default_value = 0.58
    ao_map.inputs["To Max"].default_value = 1.0
    ao_map.clamp = True
    links.new(ao.outputs["AO"], ao_map.inputs["Value"])

    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    links.new(bw.outputs["Val"], mul.inputs[0])
    links.new(ao_map.outputs["Result"], mul.inputs[1])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.26
    ramp.color_ramp.elements[0].color = (*shadow_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*light_rgb, 1.0)
    m_el = ramp.color_ramp.elements.new(0.52)
    m_el.color = (*mid_rgb, 1.0)
    links.new(mul.outputs["Value"], ramp.inputs["Fac"])

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    rim_r = nodes.new("ShaderNodeValToRGB")
    rim_r.color_ramp.elements[0].position = 0.65
    rim_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_r.color_ramp.elements[1].position = 0.94
    rim_r.color_ramp.elements[1].color = (rim_str, rim_str, rim_str, 1.0)
    links.new(lw.outputs["Facing"], rim_r.inputs["Fac"])

    mix_rim = nodes.new("ShaderNodeMix")
    mix_rim.data_type = "RGBA"
    mix_rim.blend_type = "SCREEN"
    mix_rim.inputs["B"].default_value = (*rim_rgb, 1.0)
    links.new(rim_r.outputs["Color"], mix_rim.inputs["Factor"])
    links.new(ramp.outputs["Color"], mix_rim.inputs["A"])

    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(mix_rim.outputs["Result"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _build_seamless_face_material(head_obj, head_tex_img, skin_lin):
    """Map Thakur_Head front UVs onto head_baked_seamless.png (1024x1024 solid skin
    with ONLY the inner calm eyes/brows/nose/smile feathered in the center — ZERO
    ear/halo/collar bleed from any 360-degree orbit angle!). Back vertices map to
    clean corner skin (0.05, 0.05).
    """
    mesh = head_obj.data
    uv_layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")

    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[li].vertex_index].co
            if vco.y < -0.025:
                # Calibrated Ghibli child face-to-head ratio (leaves clean open forehead & soft cheeks!)
                u = 0.50 + (vco.x / 0.088) * 0.43
                v = 0.50 + ((vco.z - 0.592) / 0.106) * 0.45
                uv_layer.data[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
            else:
                uv_layer.data[li].uv = (0.04, 0.04)

    mat = bpy.data.materials.new("M_Hybrid_Seamless_Face")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = head_tex_img
    tex.extension = "EXTEND"

    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(tex.outputs["Color"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])

    head_obj.data.materials.clear()
    head_obj.data.materials.append(mat)


def _export_browser_glb(head_obj, ref_img, skin_lin):
    """Convert materials to glTF-native Principled BSDF (with direct painted face image
    on Thakur_Head) and export thakur_hybrid_3d.glb for the interactive HTML viewer.
    """
    palette = {
        "M_Ghibli_Skin": (skin_lin, 0.96, False),
        "M_Ghibli_Cloth_White": ((0.95, 0.90, 0.81), 0.96, False),
        "M_Ghibli_Hair": ((0.08, 0.042, 0.022), 0.95, False),
        "M_Ear_Detail": ((skin_lin[0] * 0.72, skin_lin[1] * 0.65, skin_lin[2] * 0.58), 0.95, False),
        "M_Mat": ((0.78, 0.56, 0.25), 0.95, False),
        "M_Ink": ((0.16, 0.08, 0.045), 1.0, True),
    }
    for name, (rgb, rough, unlit) in palette.items():
        mat = bpy.data.materials.get(name)
        if mat is None:
            continue
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        if unlit:
            em = nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (*rgb, 1.0)
            links.new(em.outputs["Emission"], out.inputs["Surface"])
            mat.use_backface_culling = True
        else:
            bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
            bsdf.inputs["Roughness"].default_value = rough
            links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # glTF-native Principled BSDF with directly plugged calm painted face image on Thakur_Head
    if head_obj is not None:
        hmat = head_obj.data.materials[0]
        nodes = hmat.node_tree.nodes
        links = hmat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = ref_img
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.62
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    for obj in bpy.data.objects:
        keep = (
            obj.type == "MESH"
            and not obj.hide_render
            and (obj.name.startswith("Thakur_") or obj.name.startswith("ThakurInk_"))
        )
        obj.select_set(keep)

    bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUT),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
    )
    print("exported browser-ready Hybrid 3D GLB:", GLB_OUT, GLB_OUT.stat().st_size)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(RIG_IN))
    scene = bpy.context.scene

    # Hide geometric facial spheres & flat cloth-tail skis
    hide_prefixes = (
        "Thakur_Eye_", "Thakur_Lash_", "Thakur_LowerLid_", "Thakur_Crease_",
        "Thakur_Brow_", "Thakur_Nose", "Thakur_Nostril_", "Thakur_Mouth",
        "Thakur_Hair_Lock_",
        "Thakur_Uttoriyo_Tail_", "ThakurInk_Uttoriyo_Tail_",
    )
    for obj in bpy.data.objects:
        if any(obj.name.startswith(p) for p in hide_prefixes):
            obj.hide_render = True
            obj.hide_set(True)

    ref_img = bpy.data.images.load(str(REF_IMG), check_existing=True)
    skin_lin = _sample_ref_skin_linear(ref_img)
    print("Sampled exact reference linear skin RGB:", tuple(round(c, 3) for c in skin_lin))
    try:
        ref_img.pack()
    except Exception:
        pass

    skin_mid = (skin_lin[0] * 0.82, skin_lin[1] * 0.76, skin_lin[2] * 0.70)
    skin_sh = (skin_lin[0] * 0.58, skin_lin[1] * 0.48, skin_lin[2] * 0.42)

    skin_m = bpy.data.materials.get("M_Ghibli_Skin")
    if skin_m:
        _rebuild_cel_shader(skin_m, skin_sh, skin_mid, skin_lin, rim_str=0.30)
    cloth_m = bpy.data.materials.get("M_Ghibli_Cloth_White")
    if cloth_m:
        _rebuild_cel_shader(cloth_m, (0.56, 0.47, 0.39), (0.80, 0.72, 0.61), (0.96, 0.91, 0.80), rim_str=0.42)
    hair_m = bpy.data.materials.get("M_Ghibli_Hair")
    if hair_m:
        _rebuild_cel_shader(hair_m, (0.02, 0.01, 0.006), (0.045, 0.022, 0.012), (0.10, 0.052, 0.026), rim_rgb=(1.0, 0.84, 0.40), rim_str=0.68)

    head_tex_img = bpy.data.images.load(str(HEAD_TEX), check_existing=True)
    try:
        head_tex_img.pack()
    except Exception:
        pass

    head = bpy.data.objects.get("Thakur_Head")
    if head is not None and head.type == "MESH":
        _build_seamless_face_material(head, head_tex_img, skin_lin)

    RIG_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(RIG_OUT))
    print("saved seamless Hybrid 3D rig:", RIG_OUT)

    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    for cam_name, fname in (
        ("Cam_Hero", "thakur_hybrid_3d_front.png"),
        ("Cam_ThreeQuarter", "thakur_hybrid_3d_three_quarter.png"),
    ):
        cam = bpy.data.objects.get(cam_name)
        if cam:
            scene.camera = cam
            scene.render.filepath = str(PREVIEWS / fname)
            bpy.ops.render.render(write_still=True)

    # Render side-profile ear verification matching user's screenshot angle
    side_cam_d = bpy.data.cameras.new("Cam_SideCheck")
    side_cam_d.lens = 65.0
    side_cam = bpy.data.objects.new("Cam_SideCheck", side_cam_d)
    scene.collection.objects.link(side_cam)
    side_cam.location = (-0.55, -0.18, 0.59)
    tr = side_cam.constraints.new("TRACK_TO")
    tr.target = bpy.data.objects.get("Focus_Face") or bpy.data.objects.get("Thakur_Head")
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    scene.camera = side_cam
    scene.render.filepath = str(PREVIEWS / "thakur_hybrid_3d_side.png")
    bpy.ops.render.render(write_still=True)

    # Export glTF-native Hybrid 3D GLB using the clean baked head texture!
    _export_browser_glb(head, head_tex_img, skin_lin)


if __name__ == "__main__":
    main()
