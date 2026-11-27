"""Studio Ghibli NPR cel-shading, warm sepia ink outlines, divine golden halo,
woven cane mat, and morning lighting for Balak Thakur.

Matches the exact visual warmth of Divine Glow in a Village Garden.png.
Call polish_look() inside an open Blender file. This module does not run on import.
"""

try:
    import bpy
    import bmesh
    import mathutils
except ImportError:
    bpy = None
    bmesh = None
    mathutils = None


KEY_ENERGY = 1.65
KEY_COLOR = (1.0, 0.94, 0.78)

HALO_ENERGY = 16.0
HALO_COLOR = (1.0, 0.84, 0.48)
HALO_AREA_SIZE = 1.3

FILL_ENERGY = 0.24
FILL_COLOR = (0.98, 0.94, 0.86)

CHEST_ENERGY = 0.65
WORLD_GOLD = (0.96, 0.88, 0.60)

INK_RGB = (0.14, 0.070, 0.040)
INK_PUSH = 0.0024

_INK_ALLOW_PREFIXES = (
    "Thakur_Head",
    "Thakur_Neck",
    "Thakur_Hair_Cap",
    "Thakur_Ear_",
    "Thakur_Uttoriyo_",
    "Thakur_Dhoti_",
    "Thakur_Forearm_",
    "Thakur_LapHand_",
    "Thakur_FrontFoot_",
)

_HIDE_LEGACY = (
    "Thakur_Hand_L",
    "Thakur_Hand_R",
    "Thakur_Foot_L",
    "Thakur_Foot_R",
)


def _hide_legacy_limbs():
    for obj in list(bpy.data.objects):
        if obj.name in _HIDE_LEGACY or obj.name.startswith("Thakur_Toe_"):
            obj.hide_render = True
            obj.hide_set(True)


def _delete_ink_shells():
    for obj in list(bpy.data.objects):
        if not obj.name.startswith("ThakurInk_"):
            continue
        try:
            mesh = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh is not None and mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        except (ReferenceError, RuntimeError):
            pass


def _build_ghibli_cel_shader(
    mat,
    shadow_rgb,
    mid_rgb,
    light_rgb,
    rim_rgb=(1.0, 0.88, 0.50),
    rim_strength=0.35,
    grain_amount=0.045,
    cheek_blush=False,
    ao_weight=0.45,
):
    """True Studio Ghibli EEVEE NPR shader:
    Diffuse -> ShaderToRGB * AmbientOcclusion -> 3-tone warm ColorRamp
    + watercolor paper grain + golden backlit Fresnel rim.
    """
    mat.use_nodes = True
    tree = mat.node_tree
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)

    # 1. Diffuse luminance from scene lighting
    diff = nodes.new("ShaderNodeBsdfDiffuse")
    diff.location = (-600, 140)
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.70

    s2rgb = nodes.new("ShaderNodeShaderToRGB")
    s2rgb.location = (-400, 140)
    links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    rgb2bw = nodes.new("ShaderNodeRGBToBW")
    rgb2bw.location = (-210, 140)
    links.new(s2rgb.outputs["Color"], rgb2bw.inputs["Color"])

    # 2. Multiply real-time Ambient Occlusion so folds, chin, neck, and knees have rich warm shadows!
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-400, -40)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.18

    ao_mix = nodes.new("ShaderNodeMapRange")
    ao_mix.location = (-210, -40)
    ao_mix.inputs["From Min"].default_value = 0.0
    ao_mix.inputs["From Max"].default_value = 1.0
    ao_mix.inputs["To Min"].default_value = 1.0 - ao_weight
    ao_mix.inputs["To Max"].default_value = 1.0
    ao_mix.clamp = True
    links.new(ao.outputs["AO"], ao_mix.inputs["Value"])

    mul_shade = nodes.new("ShaderNodeMath")
    mul_shade.operation = "MULTIPLY"
    mul_shade.location = (-40, 120)
    links.new(rgb2bw.outputs["Val"], mul_shade.inputs[0])
    links.new(ao_mix.outputs["Result"], mul_shade.inputs[1])

    # 3. Calibrated 3-tone Ghibli gouache ColorRamp
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (120, 160)
    ramp.color_ramp.interpolation = "B_SPLINE"
    el0 = ramp.color_ramp.elements[0]
    el0.position = 0.32
    el0.color = (*shadow_rgb, 1.0)
    el1 = ramp.color_ramp.elements[1]
    el1.position = 0.84
    el1.color = (*light_rgb, 1.0)
    el_mid = ramp.color_ramp.elements.new(0.58)
    el_mid.color = (*mid_rgb, 1.0)
    links.new(mul_shade.outputs["Value"], ramp.inputs["Fac"])

    base_out = ramp.outputs["Color"]

    # Optional rosy child cheek blush for skin
    if cheek_blush:
        tex_coord = nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-520, -260)
        blush_sum = None
        for idx, cx in enumerate((-0.046, 0.046)):
            vmath = nodes.new("ShaderNodeVectorMath")
            vmath.operation = "DISTANCE"
            vmath.location = (-280, -240 - idx * 140)
            vmath.inputs[1].default_value = (cx, -0.098, 0.588)
            links.new(tex_coord.outputs["Object"], vmath.inputs[0])

            mrange = nodes.new("ShaderNodeMapRange")
            mrange.location = (-80, -240 - idx * 140)
            mrange.inputs["From Min"].default_value = 0.008
            mrange.inputs["From Max"].default_value = 0.038
            mrange.inputs["To Min"].default_value = 0.28
            mrange.inputs["To Max"].default_value = 0.0
            mrange.clamp = True
            links.new(vmath.outputs["Value"], mrange.inputs["Value"])

            if blush_sum is None:
                blush_sum = mrange.outputs["Result"]
            else:
                add_b = nodes.new("ShaderNodeMath")
                add_b.operation = "MAXIMUM"
                add_b.location = (120, -280)
                links.new(blush_sum, add_b.inputs[0])
                links.new(mrange.outputs["Result"], add_b.inputs[1])
                blush_sum = add_b.outputs["Value"]

        mix_blush = nodes.new("ShaderNodeMix")
        mix_blush.data_type = "RGBA"
        mix_blush.location = (340, 60)
        mix_blush.inputs["B"].default_value = (0.94, 0.44, 0.32, 1.0)
        links.new(blush_sum, mix_blush.inputs["Factor"])
        links.new(base_out, mix_blush.inputs["A"])
        base_out = mix_blush.outputs["Result"]

    # 4. Subtle hand-painted watercolor paper grain
    if grain_amount > 0.0:
        tex_coord_g = nodes.new("ShaderNodeTexCoord")
        tex_coord_g.location = (-120, -40)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (60, -40)
        noise.inputs["Scale"].default_value = 42.0
        noise.inputs["Detail"].default_value = 4.0
        noise.inputs["Roughness"].default_value = 0.6
        links.new(tex_coord_g.outputs["Object"], noise.inputs["Vector"])

        grain_range = nodes.new("ShaderNodeMapRange")
        grain_range.location = (240, -40)
        grain_range.inputs["From Min"].default_value = 0.25
        grain_range.inputs["From Max"].default_value = 0.75
        grain_range.inputs["To Min"].default_value = 1.0 - grain_amount
        grain_range.inputs["To Max"].default_value = 1.0 + grain_amount * 0.35
        grain_range.clamp = True
        links.new(noise.outputs["Fac"], grain_range.inputs["Value"])

        mix_grain = nodes.new("ShaderNodeMix")
        mix_grain.data_type = "RGBA"
        mix_grain.blend_type = "MULTIPLY"
        mix_grain.location = (500, 120)
        mix_grain.inputs["Factor"].default_value = 1.0
        links.new(base_out, mix_grain.inputs["A"])
        links.new(grain_range.outputs["Result"], mix_grain.inputs["B"])
        base_out = mix_grain.outputs["Result"]

    # 5. Warm golden backlit Fresnel rim
    if rim_strength > 0.0:
        lw = nodes.new("ShaderNodeLayerWeight")
        lw.location = (240, 330)
        lw.inputs["Blend"].default_value = 0.30

        rim_ramp = nodes.new("ShaderNodeValToRGB")
        rim_ramp.location = (420, 330)
        rim_ramp.color_ramp.elements[0].position = 0.56
        rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        rim_ramp.color_ramp.elements[1].position = 0.90
        rim_ramp.color_ramp.elements[1].color = (rim_strength, rim_strength, rim_strength, 1.0)
        links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

        mix_rim = nodes.new("ShaderNodeMix")
        mix_rim.data_type = "RGBA"
        mix_rim.blend_type = "SCREEN"
        mix_rim.location = (670, 180)
        mix_rim.inputs["B"].default_value = (*rim_rgb, 1.0)
        links.new(rim_ramp.outputs["Color"], mix_rim.inputs["Factor"])
        links.new(base_out, mix_rim.inputs["A"])
        base_out = mix_rim.outputs["Result"]

    emit = nodes.new("ShaderNodeEmission")
    emit.location = (820, 120)
    emit.inputs["Strength"].default_value = 1.0
    links.new(base_out, emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _build_flat_emit(mat, rgb, strength=1.0):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*rgb, 1.0)
    emit.inputs["Strength"].default_value = strength
    links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _polish_materials():
    specs = {
        # Rich warm golden-peach Indian child skin (matches reference warmth!)
        "M_Ghibli_Skin": dict(
            shadow_rgb=(0.56, 0.28, 0.14),
            mid_rgb=(0.82, 0.50, 0.28),
            light_rgb=(0.98, 0.72, 0.46),
            rim_rgb=(1.0, 0.92, 0.60),
            rim_strength=0.45,
            grain_amount=0.035,
            cheek_blush=True,
            ao_weight=0.52,
        ),
        # Warm unbleached cotton with unmistakable Ghibli taupe-ochre fold shadows
        "M_Ghibli_Cloth_White": dict(
            shadow_rgb=(0.48, 0.40, 0.34),
            mid_rgb=(0.76, 0.70, 0.63),
            light_rgb=(0.98, 0.95, 0.88),
            rim_rgb=(1.0, 0.95, 0.72),
            rim_strength=0.55,
            grain_amount=0.045,
            cheek_blush=False,
            ao_weight=0.58,
        ),
        # Rich deep espresso-black hair with luminous golden backlit crown rim
        "M_Ghibli_Hair": dict(
            shadow_rgb=(0.018, 0.010, 0.006),
            mid_rgb=(0.048, 0.026, 0.014),
            light_rgb=(0.115, 0.064, 0.034),
            rim_rgb=(1.0, 0.82, 0.38),
            rim_strength=0.78,
            grain_amount=0.030,
            cheek_blush=False,
            ao_weight=0.45,
        ),
        "M_Earth": dict(
            shadow_rgb=(0.28, 0.18, 0.08),
            mid_rgb=(0.58, 0.41, 0.19),
            light_rgb=(0.86, 0.66, 0.32),
            rim_strength=0.0,
            grain_amount=0.09,
            ao_weight=0.45,
        ),
        "M_Bamboo": dict(
            shadow_rgb=(0.24, 0.18, 0.08),
            mid_rgb=(0.54, 0.42, 0.18),
            light_rgb=(0.82, 0.66, 0.30),
            rim_rgb=(1.0, 0.88, 0.50),
            rim_strength=0.25,
            grain_amount=0.07,
            ao_weight=0.45,
        ),
        "M_Bamboo_Node": dict(
            shadow_rgb=(0.16, 0.11, 0.05),
            mid_rgb=(0.36, 0.26, 0.11),
            light_rgb=(0.56, 0.42, 0.18),
            rim_strength=0.1,
            grain_amount=0.06,
            ao_weight=0.45,
        ),
        "M_Thatch": dict(
            shadow_rgb=(0.25, 0.18, 0.08),
            mid_rgb=(0.52, 0.38, 0.16),
            light_rgb=(0.76, 0.56, 0.26),
            rim_strength=0.15,
            grain_amount=0.10,
            ao_weight=0.45,
        ),
        "M_Leaf": dict(
            shadow_rgb=(0.10, 0.26, 0.07),
            mid_rgb=(0.30, 0.52, 0.13),
            light_rgb=(0.64, 0.78, 0.22),
            rim_rgb=(0.95, 0.92, 0.40),
            rim_strength=0.35,
            grain_amount=0.06,
            ao_weight=0.35,
        ),
        "M_Leaf_Deep": dict(
            shadow_rgb=(0.06, 0.18, 0.05),
            mid_rgb=(0.18, 0.38, 0.09),
            light_rgb=(0.44, 0.60, 0.16),
            rim_rgb=(0.85, 0.85, 0.32),
            rim_strength=0.25,
            grain_amount=0.06,
            ao_weight=0.35,
        ),
        "M_Banana_Leaf": dict(
            shadow_rgb=(0.14, 0.34, 0.08),
            mid_rgb=(0.38, 0.62, 0.14),
            light_rgb=(0.76, 0.88, 0.24),
            rim_rgb=(1.0, 0.96, 0.45),
            rim_strength=0.45,
            grain_amount=0.06,
            ao_weight=0.32,
        ),
        "M_Plinth_Earth": dict(
            shadow_rgb=(0.30, 0.20, 0.10),
            mid_rgb=(0.58, 0.42, 0.20),
            light_rgb=(0.86, 0.68, 0.36),
            rim_rgb=(1.0, 0.88, 0.52),
            rim_strength=0.18,
            grain_amount=0.09,
            ao_weight=0.50,
        ),
        "M_Bamboo_Fence": dict(
            shadow_rgb=(0.24, 0.17, 0.08),
            mid_rgb=(0.52, 0.39, 0.18),
            light_rgb=(0.78, 0.60, 0.28),
            rim_strength=0.15,
            grain_amount=0.08,
            ao_weight=0.48,
        ),
        "M_Tree_Bark": dict(
            shadow_rgb=(0.14, 0.09, 0.05),
            mid_rgb=(0.30, 0.20, 0.11),
            light_rgb=(0.50, 0.35, 0.18),
            rim_strength=0.15,
            grain_amount=0.08,
            ao_weight=0.50,
        ),
        "M_Mango_Fruit": dict(
            shadow_rgb=(0.48, 0.28, 0.05),
            mid_rgb=(0.86, 0.58, 0.10),
            light_rgb=(1.0, 0.84, 0.26),
            rim_rgb=(1.0, 0.95, 0.55),
            rim_strength=0.40,
            grain_amount=0.04,
            ao_weight=0.30,
        ),
        "M_Backdrop": dict(
            shadow_rgb=(0.22, 0.40, 0.14),
            mid_rgb=(0.52, 0.66, 0.26),
            light_rgb=(0.94, 0.90, 0.52),
            rim_strength=0.0,
            grain_amount=0.08,
            ao_weight=0.15,
        ),
    }

    for name, kwargs in specs.items():
        mat = bpy.data.materials.get(name)
        if mat is not None:
            _build_ghibli_cel_shader(mat, **kwargs)

    # Translucent glowing divine sunbeams & soft radial-gradient golden bokeh discs
    for mat_name, alpha, strength, radial in (
        ("M_Sunbeam", 0.14, 1.9, False),
        ("M_Bokeh", 0.82, 2.4, True),
    ):
        mat = bpy.data.materials.get(mat_name)
        if mat is None:
            continue
        mat.use_nodes = True
        if hasattr(mat, "surface_render_method"):
            try:
                mat.surface_render_method = "BLENDED"
            except Exception:
                pass
        if hasattr(mat, "blend_method"):
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        transp = nodes.new("ShaderNodeBsdfTransparent")
        emit = nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = (1.0, 0.94, 0.56, 1.0)
        emit.inputs["Strength"].default_value = strength
        mix_s = nodes.new("ShaderNodeMixShader")
        if radial:
            tc = nodes.new("ShaderNodeTexCoord")
            mp = nodes.new("ShaderNodeMapping")
            mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
            mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
            links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            grad = nodes.new("ShaderNodeTexGradient")
            grad.gradient_type = "QUADRATIC_SPHERE"
            links.new(mp.outputs["Vector"], grad.inputs["Vector"])
            ramp = nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.05
            ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
            ramp.color_ramp.elements[1].position = 0.85
            ramp.color_ramp.elements[1].color = (alpha, alpha, alpha, 1.0)
            links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
            links.new(ramp.outputs["Color"], mix_s.inputs["Fac"])
        else:
            mix_s.inputs["Fac"].default_value = alpha
        links.new(transp.outputs["BSDF"], mix_s.inputs[1])
        links.new(emit.outputs["Emission"], mix_s.inputs[2])
        links.new(mix_s.outputs["Shader"], out.inputs["Surface"])

    flat_specs = {
        "M_Brow": (0.08, 0.045, 0.025),
        "M_Lash": (0.05, 0.028, 0.018),
        "M_Eye_Sclera": (0.97, 0.95, 0.90),
        "M_Eye_Iris": (0.14, 0.068, 0.030),
        "M_Eye_Iris_Dark": (0.07, 0.032, 0.015),
        "M_Eye_Iris_Glow": (0.38, 0.20, 0.078),
        "M_Eye_Pupil": (0.018, 0.012, 0.010),
        "M_Mouth": (0.44, 0.20, 0.14),
        "M_Lip_Soft": (0.78, 0.48, 0.35),
        "M_Nose_Shadow": (0.64, 0.36, 0.21),
        "M_Ear_Detail": (0.66, 0.38, 0.22),
    }
    for name, rgb in flat_specs.items():
        mat = bpy.data.materials.get(name)
        if mat is not None:
            _build_flat_emit(mat, rgb, strength=1.0)


def _upgrade_woven_mat():
    """Replace the round disc mat with a rectangular woven cane madur matching the reference."""
    for name in ("Thakur_Mat", "Thakur_Mat_Ring_1", "Thakur_Mat_Ring_2", "Thakur_Mat_Ring_3"):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            mesh = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh is not None and mesh.users == 0:
                bpy.data.meshes.remove(mesh)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 1.38
        v.co.y *= 0.86
        v.co.z = (v.co.z + 0.5) * 0.016
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new("Thakur_Mat_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mat_obj = bpy.data.objects.new("Thakur_Mat", mesh)
    bpy.context.scene.collection.objects.link(mat_obj)

    mat = bpy.data.materials.get("M_Mat") or bpy.data.materials.new("M_Mat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    tc = nodes.new("ShaderNodeTexCoord")
    wave_x = nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "Y"
    wave_x.inputs["Scale"].default_value = 24.0
    wave_x.inputs["Distortion"].default_value = 1.6
    links.new(tc.outputs["Object"], wave_x.inputs["Vector"])

    wave_y = nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "X"
    wave_y.inputs["Scale"].default_value = 9.0
    wave_y.inputs["Distortion"].default_value = 0.6
    links.new(tc.outputs["Object"], wave_y.inputs["Vector"])

    mix_w = nodes.new("ShaderNodeMix")
    mix_w.data_type = "FLOAT"
    mix_w.inputs["Factor"].default_value = 0.35
    links.new(wave_x.outputs["Fac"], mix_w.inputs["A"])
    links.new(wave_y.outputs["Fac"], mix_w.inputs["B"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.46, 0.28, 0.11, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.86, 0.66, 0.32, 1.0)
    links.new(mix_w.outputs["Result"], ramp.inputs["Fac"])

    bsdf = nodes.new("ShaderNodeBsdfDiffuse")
    links.new(ramp.outputs["Color"], bsdf.inputs["Color"])
    s2rgb = nodes.new("ShaderNodeShaderToRGB")
    links.new(bsdf.outputs["BSDF"], s2rgb.inputs["Shader"])

    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(s2rgb.outputs["Color"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])

    mat_obj.data.materials.append(mat)


def _build_divine_halo():
    """Soft radial golden divine glow behind Balak Thakur's head, matching the reference."""
    old = bpy.data.objects.get("Garden_Divine_Halo")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    bm = bmesh.new()
    s = 1.15
    v0 = bm.verts.new((-s, 0.0, -s))
    v1 = bm.verts.new((s, 0.0, -s))
    v2 = bm.verts.new((s, 0.0, s))
    v3 = bm.verts.new((-s, 0.0, s))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new("Garden_Divine_Halo_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    halo = bpy.data.objects.new("Garden_Divine_Halo", mesh)
    halo.location = (0.0, 0.78, 0.60)
    bpy.context.scene.collection.objects.link(halo)
    try:
        halo.visible_shadow = False
    except Exception:
        pass

    mat = bpy.data.materials.get("M_Divine_Halo") or bpy.data.materials.new("M_Divine_Halo")
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            pass
    if hasattr(mat, "blend_method"):
        try:
            mat.blend_method = "BLEND"
        except Exception:
            pass

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    tc = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.95, 0.95, 0.95)
    links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    links.new(mapping.outputs["Vector"], grad.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])

    transp = nodes.new("ShaderNodeBsdfTransparent")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.0, 0.93, 0.58, 1.0)
    emit.inputs["Strength"].default_value = 1.85

    mix_s = nodes.new("ShaderNodeMixShader")
    links.new(ramp.outputs["Color"], mix_s.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    links.new(emit.outputs["Emission"], mix_s.inputs[2])
    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])

    halo.data.materials.append(mat)


def _add_clean_ink_outlines():
    """Bulletproof bmesh inverted-hull warm-sepia ink outlines for Blender 5.3 EEVEE Next."""
    ink = bpy.data.materials.get("M_Ink") or bpy.data.materials.new("M_Ink")
    ink.use_nodes = True
    if hasattr(ink, "use_backface_culling"):
        ink.use_backface_culling = True
    if hasattr(ink, "use_backface_culling_shadow"):
        ink.use_backface_culling_shadow = True
    nodes = ink.node_tree.nodes
    links = ink.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*INK_RGB, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    links.new(emit.outputs["Emission"], out.inputs["Surface"])

    depsgraph = bpy.context.evaluated_depsgraph_get()

    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        if not any(obj.name.startswith(p) for p in _INK_ALLOW_PREFIXES):
            continue

        # Evaluate mesh with modifiers, push outward along vertex normals, flip faces
        eval_obj = obj.evaluated_get(depsgraph)
        temp_mesh = eval_obj.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(temp_mesh)
        eval_obj.to_mesh_clear()

        bm.normal_update()
        push = INK_PUSH * (0.85 if "Head" in obj.name or "Ear" in obj.name else 1.0)
        for v in bm.verts:
            v.co += v.normal * push
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))

        shell_name = "ThakurInk_" + obj.name[len("Thakur_"):]
        shell_mesh = bpy.data.meshes.new(shell_name + "_Mesh")
        bm.to_mesh(shell_mesh)
        bm.free()
        if len(shell_mesh.polygons):
            shell_mesh.polygons.foreach_set("use_smooth", [True] * len(shell_mesh.polygons))
        shell_mesh.update()

        shell = bpy.data.objects.new(shell_name, shell_mesh)
        shell.matrix_world = obj.matrix_world.copy()
        bpy.context.scene.collection.objects.link(shell)
        shell.data.materials.append(ink)
        try:
            shell.visible_shadow = False
        except Exception:
            pass


def _set_light(name, *, energy=None, color=None, area_size=None):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "LIGHT":
        return
    light = obj.data
    if energy is not None:
        light.energy = energy
    if color is not None:
        light.color = color
    if area_size is not None and light.type == "AREA":
        light.size = area_size


def _polish_world(scene):
    world = getattr(scene, "world", None)
    if world is None or not getattr(world, "use_nodes", False):
        return
    for node in world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Color"].default_value = (*WORLD_GOLD, 1.0)
            node.inputs["Strength"].default_value = 0.42
            break


def _polish_cameras():
    """Frame the entire seated child from halo top to bare foot on the woven cane mat."""
    focus = bpy.data.objects.get("Focus_Hero")
    if focus is not None:
        focus.location = (0.0, 0.0, 0.36)
    hero = bpy.data.objects.get("Cam_Hero")
    if hero is not None:
        hero.location = (0.0, -1.88, 0.46)
        hero.data.lens = 46.0
    tq = bpy.data.objects.get("Cam_ThreeQuarter")
    if tq is not None:
        tq.location = (0.95, -1.60, 0.56)
        tq.data.lens = 46.0


def _polish_color_management(scene):
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.10
    except Exception:
        pass


def polish_look():
    """Apply Studio Ghibli NPR cel-shading, warm sepia ink, divine halo, woven mat, and balanced light."""
    if bpy is None:
        raise RuntimeError("polish_look() must be called inside Blender.")

    scene = bpy.context.scene
    _hide_legacy_limbs()
    _delete_ink_shells()
    _upgrade_woven_mat()
    _build_divine_halo()

    _set_light("Light_Key", energy=KEY_ENERGY, color=KEY_COLOR)
    _set_light("Light_Halo", energy=HALO_ENERGY, color=HALO_COLOR, area_size=HALO_AREA_SIZE)
    _set_light("Light_Fill", energy=FILL_ENERGY, color=FILL_COLOR)
    _set_light("Light_Chest", energy=CHEST_ENERGY)

    _polish_materials()
    _add_clean_ink_outlines()
    _polish_world(scene)
    _polish_cameras()
    _polish_color_management(scene)

    print("polish_look: Ghibli NPR cel shaders, bmesh sepia ink, woven mat, and divine halo applied")
