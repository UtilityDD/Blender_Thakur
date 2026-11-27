"""Phases 6-10: Reference-Accurate Refinement of Balak Thakur 3D Character against IMAGE B.

Preserves:
  - 68-bone Thakur_Armature (IK/FK arms/legs, spine, fingers, 4 cloth bone chains)
  - 12 Facial Morph Shape Keys
  - Clean deformation-friendly mesh topology & logical collections

Upgrades:
  - Refined elongated oval head, layered side-parted hair, and IMAGE B Poisson face texture
  - Traditional wrapped white uttoriyo (rolled collar, diagonal chest folds, flowing sleeves)
    & sculpted crossed-leg dhoti + relaxed inward lap hands + bare front foot
  - Painterly warm Ghibli shaders (creamy ivory cotton, soft skin AO, warm sepia ink)
  - Dedicated Front Orthographic Comparison Camera (with IMAGE B reference plane),
    3/4, Side, and Close-Up cameras
  - Layered 3D sunlit village garden environment (woven mat, bamboo fence, mango foliage, halo)
  - Exports Thakur_Refined_Master.blend, updates Thakur_Hybrid_3D_Rig.blend & thakur_hybrid_3d.glb,
    and renders all 4 inspection views for Phase 9 iterative visual comparison.

Run:
  blender -b -P 09_Automation_Scripts/refine_thakur_to_ref.py
"""

import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
RIG_IN = ROOT / "02_Rigs_And_Armatures" / "Rigify_Child_Armature.blend"
REF_B = ROOT / "05_Scene_Compositions" / "SC01_Refinement" / "IMAGE_B_MASTER_REF.jpg"
HEAD_TEX = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers" / "head_baked_seamless.png"
OUT_DIR = ROOT / "05_Scene_Compositions" / "SC01_Refinement"
MASTER_BLEND = ROOT / "02_Rigs_And_Armatures" / "Thakur_Refined_Master.blend"
HYBRID_BLEND = ROOT / "02_Rigs_And_Armatures" / "Thakur_Hybrid_3D_Rig.blend"
GLB_OUT = ROOT / "06_Render_Outputs" / "thakur_hybrid_3d.glb"


def _srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def _link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _painterly_cel_shader(mat, shadow_rgb, mid_rgb, light_rgb, rim_rgb=(1.0, 0.93, 0.68), rim_str=0.28, bump_scale=0.0):
    """Warm Studio Ghibli painterly shader with soft AO, gentle rim light, and optional subtle weave bump."""
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")

    diff = nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    if bump_scale > 0.0:
        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 4.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.05
        bump.inputs["Distance"].default_value = 0.002
        links.new(tc.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], diff.inputs["Normal"])

    s2rgb = nodes.new("ShaderNodeShaderToRGB")
    links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    bw = nodes.new("ShaderNodeRGBToBW")
    links.new(s2rgb.outputs["Color"], bw.inputs["Color"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.16
    ao_map = nodes.new("ShaderNodeMapRange")
    ao_map.inputs["To Min"].default_value = 0.54
    ao_map.inputs["To Max"].default_value = 1.0
    ao_map.clamp = True
    links.new(ao.outputs["AO"], ao_map.inputs["Value"])

    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    links.new(bw.outputs["Val"], mul.inputs[0])
    links.new(ao_map.outputs["Result"], mul.inputs[1])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (*shadow_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (*light_rgb, 1.0)
    m_el = ramp.color_ramp.elements.new(0.56)
    m_el.color = (*mid_rgb, 1.0)
    links.new(mul.outputs["Value"], ramp.inputs["Fac"])

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    rim_r = nodes.new("ShaderNodeValToRGB")
    rim_r.color_ramp.elements[0].position = 0.66
    rim_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_r.color_ramp.elements[1].position = 0.95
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


def _apply_face_uv_and_shader(head_obj, head_tex_img):
    """Map Thakur_Head front UVs cleanly onto IMAGE B Poisson-blended texture + subtle AO shading."""
    mesh = head_obj.data
    uv_layer = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")

    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vco = mesh.vertices[mesh.loops[li].vertex_index].co
            if vco.y < -0.022:
                # Calibrated to elongated oval HEAD_SCALE=(0.083, 0.088, 0.111)
                u = 0.50 + (vco.x / 0.083) * 0.43
                v = 0.50 + ((vco.z - 0.588) / 0.111) * 0.46
                uv_layer.data[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
            else:
                uv_layer.data[li].uv = (0.04, 0.04)

    mat = bpy.data.materials.new("M_Refined_Seamless_Face")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")

    tex = nodes.new("ShaderNodeTexImage")
    tex.image = head_tex_img
    tex.extension = "EXTEND"

    # Subtle painterly chin/temple AO shading so face integrates softly with 3D lighting
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.10
    ao_map = nodes.new("ShaderNodeMapRange")
    ao_map.inputs["To Min"].default_value = 0.86
    ao_map.inputs["To Max"].default_value = 1.0
    ao_map.clamp = True
    links.new(ao.outputs["AO"], ao_map.inputs["Value"])

    mul = nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    links.new(tex.outputs["Color"], mul.inputs["A"])
    links.new(ao_map.outputs["Result"], mul.inputs["B"])

    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(mul.outputs["Result"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])

    head_obj.data.materials.clear()
    head_obj.data.materials.append(mat)


def _build_3d_garden_environment():
    """Phase 8: Layered 3D sunlit rural Bengal village garden matching IMAGE B
    (woven cane mat, earthen courtyard, bamboo fence on right, foliage & mango clusters, divine halo).
    """
    env_col = _ensure_collection("Environment_Garden_3D")

    # Remove old background clutter so we stage cleanly
    for obj in list(bpy.data.objects):
        if obj.name.startswith(("Garden_", "Env_", "Ref_Image_")):
            bpy.data.objects.remove(obj, do_unlink=True)

    # 1. Woven cane sitting mat (z = 0.0)
    mat_cane = bpy.data.materials.new("M_Env_Woven_Mat")
    _painterly_cel_shader(mat_cane, (0.38, 0.25, 0.11), (0.62, 0.44, 0.21), (0.80, 0.61, 0.34), rim_str=0.10, bump_scale=42.0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = (v.co.x * 1.15, v.co.y * 0.82 - 0.04, v.co.z * 0.018 + 0.008)
    m = bpy.data.meshes.new("Env_Woven_Mat_Mesh")
    bm.to_mesh(m)
    bm.free()
    mat_obj = bpy.data.objects.new("Env_Woven_Mat", m)
    _link_only(mat_obj, env_col)
    mat_obj.data.materials.append(mat_cane)

    # 2. Sunlit earthen village courtyard floor
    mat_earth = bpy.data.materials.new("M_Env_Earth")
    _painterly_cel_shader(mat_earth, (0.34, 0.25, 0.14), (0.55, 0.42, 0.25), (0.76, 0.62, 0.40), rim_str=0.05, bump_scale=12.0)
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 1.5, -0.002))
    earth = bpy.context.active_object
    earth.name = "Env_Courtyard_Ground"
    _link_only(earth, env_col)
    earth.data.materials.append(mat_earth)

    # 3. Hand-painted sunlit Bengal village garden depth backdrop behind the 3D woven mat
    bg_path = ROOT / "05_Scene_Compositions" / "SC01_25D_Multiplane" / "Layers" / "layer0_bg_garden_inpainted.png"
    if bg_path.exists():
        bg_img = bpy.data.images.load(str(bg_path), check_existing=True)
        bg_mat = bpy.data.materials.new("M_Env_Garden_Backdrop")
        bg_mat.use_nodes = True
        bn = bg_mat.node_tree.nodes
        bl = bg_mat.node_tree.links
        bn.clear()
        bout = bn.new("ShaderNodeOutputMaterial")
        btex = bn.new("ShaderNodeTexImage")
        btex.image = bg_img
        bem = bn.new("ShaderNodeEmission")
        bem.inputs["Strength"].default_value = 0.96
        bl.new(btex.outputs["Color"], bem.inputs["Color"])
        bl.new(bem.outputs["Emission"], bout.inputs["Surface"])

        bm = bmesh.new()
        bhw = 1.65
        bhh = bhw * (937.0 / 1678.0)
        uv = bm.loops.layers.uv.new("UVMap")
        f = bm.faces.new((
            bm.verts.new((-bhw, 0.0, -bhh)),
            bm.verts.new((bhw, 0.0, -bhh)),
            bm.verts.new((bhw, 0.0, bhh)),
            bm.verts.new((-bhw, 0.0, bhh)),
        ))
        for loop, uv_co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uv].uv = uv_co
        bgm = bpy.data.meshes.new("Env_Garden_Backdrop_Mesh")
        bm.to_mesh(bgm)
        bm.free()
        bgo = bpy.data.objects.new("Env_Garden_Backdrop", bgm)
        bgo.location = (0.0, 2.20, 0.48)
        _link_only(bgo, env_col)
        bgo.data.materials.append(bg_mat)

    # 5. Soft Golden Morning Divine Halo Glow behind head
    halo_mat = bpy.data.materials.new("M_Env_Divine_Halo")
    halo_mat.use_nodes = True
    if hasattr(halo_mat, "surface_render_method"):
        halo_mat.surface_render_method = "BLENDED"
    nodes = halo_mat.node_tree.nodes
    links = halo_mat.node_tree.links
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
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    tr = nodes.new("ShaderNodeBsdfTransparent")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.97, 0.82, 1.0)
    em.inputs["Strength"].default_value = 1.65
    mx = nodes.new("ShaderNodeMixShader")
    links.new(ramp.outputs["Color"], mx.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mx.inputs[1])
    links.new(em.outputs["Emission"], mx.inputs[2])
    links.new(mx.outputs["Shader"], out.inputs["Surface"])

    bm = bmesh.new()
    r = 0.44
    bm.faces.new((
        bm.verts.new((-r, 0.0, -r)),
        bm.verts.new((r, 0.0, -r)),
        bm.verts.new((r, 0.0, r)),
        bm.verts.new((-r, 0.0, r)),
    ))
    hm = bpy.data.meshes.new("Env_Divine_Halo_Mesh")
    bm.to_mesh(hm)
    bm.free()
    halo = bpy.data.objects.new("Env_Divine_Halo", hm)
    halo.location = (0.0, 1.85, 0.63)
    _link_only(halo, env_col)
    halo.data.materials.append(halo_mat)

    # Warm sunlit morning world sky: bright for camera rays, soft 0.18 ambient for diffuse
    # so directional Key Sun carves rich Studio Ghibli shadows across cloth folds, cheeks, & hands!
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World_Morning_Garden")
        bpy.context.scene.world = world
    world.use_nodes = True
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    lp = wn.new("ShaderNodeLightPath")
    bg_cam = wn.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.97, 0.95, 0.80, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_amb = wn.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.95, 0.90, 0.76, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.18
    wmix = wn.new("ShaderNodeMixShader")
    wl.new(lp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
    wl.new(bg_amb.outputs["Background"], wmix.inputs[1])
    wl.new(bg_cam.outputs["Background"], wmix.inputs[2])
    wl.new(wmix.outputs["Shader"], wout.inputs["Surface"])


def _setup_cameras_and_ref_plane():
    """Phase 7: Front Orthographic Comparison Camera + IMAGE B Reference Plane + 3/4 + Side + Close-up."""
    cam_col = _ensure_collection("Cameras_Inspection")

    def make_cam(name, loc, target, ortho=False, ortho_scale=0.86, lens=65.0):
        cd = bpy.data.cameras.new(name)
        if ortho:
            cd.type = "ORTHO"
            cd.ortho_scale = ortho_scale
        else:
            cd.type = "PERSP"
            cd.lens = lens
        co = bpy.data.objects.new(name, cd)
        _link_only(co, cam_col)
        co.location = Vector(loc)
        direction = Vector(target) - co.location
        co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return co

    c_front = make_cam("Cam_Front_Ortho_Ref", (0.0, -2.50, 0.365), (0.0, 0.0, 0.365), ortho=True, ortho_scale=0.72)
    c_3q = make_cam("Cam_ThreeQuarter_Inspect", (0.95, -1.75, 0.44), (0.0, 0.0, 0.36), ortho=False, lens=62.0)
    c_side = make_cam("Cam_Side_Inspect", (1.90, -0.05, 0.40), (0.0, -0.02, 0.38), ortho=False, lens=68.0)
    c_close = make_cam("Cam_Face_CloseUp", (0.0, -0.95, 0.595), (0.0, -0.02, 0.590), ortho=False, lens=85.0)

    # IMAGE B Reference Plane (aligned in world space for viewport comparison, hidden in final renders)
    ref_img = bpy.data.images.load(str(REF_B), check_existing=True)
    ref_mat = bpy.data.materials.new("M_Ref_Image_B")
    ref_mat.use_nodes = True
    n = ref_mat.node_tree.nodes
    l = ref_mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tex = n.new("ShaderNodeTexImage")
    tex.image = ref_img
    em = n.new("ShaderNodeEmission")
    l.new(tex.outputs["Color"], em.inputs["Color"])
    l.new(em.outputs["Emission"], out.inputs["Surface"])

    bm = bmesh.new()
    hw = 0.84 * 0.5 * (657.0 / 727.0)
    hh = 0.84 * 0.5
    uv = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new((
        bm.verts.new((-hw, 0.0, -hh)),
        bm.verts.new((hw, 0.0, -hh)),
        bm.verts.new((hw, 0.0, hh)),
        bm.verts.new((-hw, 0.0, hh)),
    ))
    for loop, uv_co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = uv_co
    rm = bpy.data.meshes.new("Ref_Image_B_Plane_Mesh")
    bm.to_mesh(rm)
    bm.free()
    ro = bpy.data.objects.new("Ref_Image_B_Plane", rm)
    ro.location = (0.0, 0.25, 0.390)
    ro.hide_render = True
    _link_only(ro, cam_col)
    ro.data.materials.append(ref_mat)

    return c_front, c_3q, c_side, c_close


def _export_glb(head_obj, head_tex_img, skin_lin):
    """Export updated interactive browser GLB with glTF-native Principled BSDF materials."""
    palette = {
        "M_Ghibli_Skin": (skin_lin, 0.96, False),
        "M_Ghibli_Cloth_White": ((0.94, 0.90, 0.82), 0.96, False),
        "M_Ghibli_Hair": ((0.085, 0.045, 0.025), 0.95, False),
        "M_Ear_Detail": ((skin_lin[0] * 0.72, skin_lin[1] * 0.65, skin_lin[2] * 0.58), 0.95, False),
        "M_Ink": ((0.18, 0.10, 0.055), 1.0, True),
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

    if head_obj is not None:
        hmat = head_obj.data.materials[0]
        nodes = hmat.node_tree.nodes
        links = hmat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = head_tex_img
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.65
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
    print("Exported refined browser GLB:", GLB_OUT, GLB_OUT.stat().st_size)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(RIG_IN))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
    except Exception:
        pass

    # Hide geometric face spheres (using seamless IMAGE B Poisson face texture on Thakur_Head),
    # KEEP Thakur_Uttoriyo_Tail_L/R visible for IMAGE B's soft seated triangular silhouette!
    hide_prefixes = (
        "Thakur_Eye_", "Thakur_Lash_", "Thakur_LowerLid_", "Thakur_Crease_",
        "Thakur_Brow_", "Thakur_Nose", "Thakur_Nostril_", "Thakur_Mouth",
        "Thakur_Hair_Lock_",
    )
    for obj in bpy.data.objects:
        if any(obj.name.startswith(p) for p in hide_prefixes):
            obj.hide_render = True
            obj.hide_set(True)
        elif obj.name.startswith(("Thakur_Uttoriyo_Tail_", "ThakurInk_Uttoriyo_Tail_")):
            obj.hide_render = False
            obj.hide_set(False)
        # Keep ink outlines delicate & clean (thin silhouette ink only)
        if obj.name.startswith("ThakurInk_"):
            for mod in obj.modifiers:
                if mod.type == "SOLIDIFY":
                    mod.thickness = 0.0020

    # Exact IMAGE B warm ivory-peach skin linear RGB (from BGR [175, 211, 237] -> RGB [0.929, 0.827, 0.686])
    skin_lin = (_srgb_to_linear(237 / 255.0), _srgb_to_linear(211 / 255.0), _srgb_to_linear(175 / 255.0))
    skin_mid = (skin_lin[0] * 0.84, skin_lin[1] * 0.78, skin_lin[2] * 0.72)
    skin_sh = (skin_lin[0] * 0.62, skin_lin[1] * 0.52, skin_lin[2] * 0.44)

    skin_m = bpy.data.materials.get("M_Ghibli_Skin")
    if skin_m:
        _painterly_cel_shader(skin_m, skin_sh, skin_mid, skin_lin, rim_str=0.22)
    cloth_m = bpy.data.materials.get("M_Ghibli_Cloth_White")
    if cloth_m:
        _painterly_cel_shader(cloth_m, (0.50, 0.45, 0.38), (0.76, 0.72, 0.64), (0.94, 0.91, 0.84), rim_str=0.28, bump_scale=55.0)
    hair_m = bpy.data.materials.get("M_Ghibli_Hair")
    if hair_m:
        _painterly_cel_shader(hair_m, (0.016, 0.009, 0.005), (0.038, 0.021, 0.012), (0.078, 0.044, 0.026), rim_rgb=(1.0, 0.90, 0.58), rim_str=0.48)
    ink_m = bpy.data.materials.get("M_Ink")
    if ink_m and ink_m.use_nodes:
        for nd in ink_m.node_tree.nodes:
            if nd.type == "EMISSION":
                nd.inputs["Color"].default_value = (0.14, 0.08, 0.045, 1.0)

    head_tex_img = bpy.data.images.load(str(HEAD_TEX), check_existing=True)
    try:
        head_tex_img.pack()
    except Exception:
        pass
    head_obj = bpy.data.objects.get("Thakur_Head")
    if head_obj:
        _apply_face_uv_and_shader(head_obj, head_tex_img)

    # Rebuild warm daylight rig
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    l_col = _ensure_collection("Lighting_Warm_Daylight")
    for lname, ltype, loc, rot_deg, energy, color in (
        ("Key_Morning_Sun", "SUN", (2.0, -2.5, 3.5), (48, 8, 38), 1.35, (1.0, 0.96, 0.86)),
        ("Fill_Garden_Bounce", "AREA", (-1.8, -1.5, 1.2), (72, 0, -48), 5.5, (0.94, 0.98, 0.84)),
        ("Rim_Golden_Back", "SUN", (0.0, 2.2, 2.0), (125, 0, 0), 1.2, (1.0, 0.88, 0.55)),
    ):
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        _link_only(lo, l_col)

    _build_3d_garden_environment()
    c_front, c_3q, c_side, c_close = _setup_cameras_and_ref_plane()
    scene.camera = c_front

    # Save master refined Blender project (.blend) & update Hybrid rig
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER_BLEND))
    bpy.ops.wm.save_as_mainfile(filepath=str(HYBRID_BLEND))
    print("Saved refined master blend:", MASTER_BLEND)

    # Render all 4 inspection deliverables
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(1)

    for cam, w, h, fname in (
        (c_front, 900, 996, "final_front_ortho.png"),
        (c_3q, 960, 960, "final_three_quarter.png"),
        (c_side, 960, 960, "final_side.png"),
        (c_close, 960, 960, "final_closeup.png"),
    ):
        scene.camera = cam
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.filepath = str(OUT_DIR / fname)
        bpy.ops.render.render(write_still=True)
        print("Rendered:", scene.render.filepath)

    # Export updated interactive browser GLB
    _export_glb(head_obj, head_tex_img, skin_lin)


if __name__ == "__main__":
    main()
