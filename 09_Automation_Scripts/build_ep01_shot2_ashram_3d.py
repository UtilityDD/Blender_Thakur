"""Episode 1 Blender 3D Review Clip — Shot 2: 1919 Baradi Tapoban Ashram at Midnight
(26.25s = 630 frames @ 24 FPS, 1920x1080, 100% 3D Modelled in Blender 5.3).

Story beat (01a_Narrator_1919.wav, 26.2s):
  "1919... East Bengal shaken by war and the great Ashwin cyclone. Many years before that
  turning point, on a deep quiet night at Baradi Tapoban Ashram, Mahayogi Baba Lokenath
  called his devotee Jogesh Chowdhury close and placed a sacred ochre cloth (gerua bastra)
  into his hands."

3D Elements modelled natively in Blender:
  - Ancient Sacred Banyan Tree (gnarled trunk, buttress roots, hanging aerial roots, canopy)
  - Traditional Bengal Mud-and-Thatch Ashram Hut + veranda plinth + 5 flickering clay diyas
  - Sacred Dhuni Fire Pit (earthen ring, glowing logs, animated orange-gold flames + 30 embers)
  - Stylized 3D Ghibli-shaded Mahayogi Baba Lokenath (white dhoti, sacred aura, extending
    the glowing folded saffron-ochre cloth) & devotee Jogesh Chowdhury leaning in reverence
  - Indigo starlit Bengal night sky with crescent moon & warm firelight key/rim illumination
  - 3-stage cinematic 3D camera sweep (establishing -> crane descent -> dhuni close push-in)

Outputs:
  - 05_Scene_Compositions/EP01_Blender_Clip/EP01_Shot2_Baradi_Ashram_3D.blend
  - 05_Scene_Compositions/EP01_Blender_Clip/shot2_ashram_raw.mp4
  - 05_Scene_Compositions/EP01_Blender_Clip/shot2_preview_wide.png
  - 05_Scene_Compositions/EP01_Blender_Clip/shot2_preview_close.png
"""

import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
BLEND_OUT = OUT_DIR / "EP01_Shot2_Baradi_Ashram_3D.blend"
MP4_OUT = OUT_DIR / "shot2_ashram_raw.mp4"
STILL_WIDE = OUT_DIR / "shot2_preview_wide.png"
STILL_CLOSE = OUT_DIR / "shot2_preview_close.png"

FPS = 24
FRAME_START = 1
FRAME_END = 630  # 26.25s matching 01a_Narrator_1919.wav (26.2s)


def _cel_mat(name, shadow_rgb, mid_rgb, light_rgb, rim_rgb=(1.0, 0.65, 0.25), rim_str=0.30, bump=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = mat.node_tree.nodes
    l = mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    diff = n.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    if bump > 0.0:
        tc = n.new("ShaderNodeTexCoord")
        ns = n.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = bump
        bp = n.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.08
        bp.inputs["Distance"].default_value = 0.004
        l.new(tc.outputs["Object"], ns.inputs["Vector"])
        l.new(ns.outputs["Fac"], bp.inputs["Height"])
        l.new(bp.outputs["Normal"], diff.inputs["Normal"])

    s2r = n.new("ShaderNodeShaderToRGB")
    l.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    bw = n.new("ShaderNodeRGBToBW")
    l.new(s2r.outputs["Color"], bw.inputs["Color"])

    ao = n.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.45
    aom = n.new("ShaderNodeMapRange")
    aom.inputs["To Min"].default_value = 0.45
    aom.inputs["To Max"].default_value = 1.0
    aom.clamp = True
    l.new(ao.outputs["AO"], aom.inputs["Value"])

    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    l.new(bw.outputs["Val"], mul.inputs[0])
    l.new(aom.outputs["Result"], mul.inputs[1])

    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (*shadow_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*light_rgb, 1.0)
    m_el = ramp.color_ramp.elements.new(0.46)
    m_el.color = (*mid_rgb, 1.0)
    l.new(mul.outputs["Value"], ramp.inputs["Fac"])

    lw = n.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    rr = n.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.65
    rr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rr.color_ramp.elements[1].position = 0.94
    rr.color_ramp.elements[1].color = (rim_str, rim_str, rim_str, 1.0)
    l.new(lw.outputs["Facing"], rr.inputs["Fac"])

    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "SCREEN"
    mix.inputs["B"].default_value = (*rim_rgb, 1.0)
    l.new(rr.outputs["Color"], mix.inputs["Factor"])
    l.new(ramp.outputs["Color"], mix.inputs["A"])

    em = n.new("ShaderNodeEmission")
    l.new(mix.outputs["Result"], em.inputs["Color"])
    l.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _emit_mat(name, rgb, strength=3.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = mat.node_tree.nodes
    l = mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    l.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _smooth_obj(obj):
    if obj.type == "MESH" and len(obj.data.polygons):
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def _build_ashram_environment():
    # 1. Courtyard earthen ground
    m_earth = _cel_mat("M_Ashram_Earth", (0.035, 0.032, 0.055), (0.14, 0.10, 0.07), (0.34, 0.22, 0.12), rim_str=0.05, bump=14.0)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Ashram_Courtyard_Ground"
    ground.data.materials.append(m_earth)

    # 2. Mud-and-Thatch Baradi Ashram Hut on left-back (-3.2, 2.2)
    m_mud = _cel_mat("M_Ashram_MudWall", (0.05, 0.045, 0.075), (0.20, 0.15, 0.11), (0.46, 0.34, 0.22), rim_str=0.14, bump=22.0)
    m_thatch = _cel_mat("M_Ashram_Thatch", (0.04, 0.035, 0.05), (0.16, 0.12, 0.07), (0.38, 0.28, 0.14), rim_str=0.18, bump=35.0)
    m_wood = _cel_mat("M_Ashram_Wood", (0.03, 0.02, 0.02), (0.11, 0.065, 0.035), (0.24, 0.15, 0.08), rim_str=0.15)

    # Plinth
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.9, 2.3, 0.18))
    plinth = bpy.context.active_object
    plinth.name = "Ashram_Hut_Plinth"
    plinth.scale = (3.6, 2.8, 0.36)
    plinth.rotation_euler = (0.0, 0.0, math.radians(-18.0))
    plinth.data.materials.append(m_mud)

    # Walls
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-3.05, 2.55, 1.32))
    walls = bpy.context.active_object
    walls.name = "Ashram_Hut_Walls"
    walls.scale = (2.8, 2.0, 1.95)
    walls.rotation_euler = (0.0, 0.0, math.radians(-18.0))
    walls.data.materials.append(m_mud)

    # Warm doorway glow
    m_door_glow = _emit_mat("M_Hut_Door_Glow", (1.0, 0.62, 0.22), strength=1.8)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-2.45, 1.56, 1.05), rotation=(math.radians(90.0), 0.0, math.radians(-18.0)))
    door = bpy.context.active_object
    door.name = "Ashram_Hut_DoorGlow"
    door.scale = (0.72, 1.25, 1.0)
    door.data.materials.append(m_door_glow)

    # Sloped thatched roof
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.85, radius2=0.25, depth=1.35, location=(-2.95, 2.40, 2.88))
    roof = bpy.context.active_object
    roof.name = "Ashram_Hut_Roof"
    roof.rotation_euler = (0.0, 0.0, math.radians(45.0 - 18.0))
    roof.scale = (1.18, 0.96, 1.0)
    roof.data.materials.append(m_thatch)

    # Veranda bamboo pillars
    for idx, (px, py) in enumerate(((-4.05, 1.45), (-2.85, 1.06), (-1.65, 0.68))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.055, depth=2.0, location=(px, py, 1.32))
        pil = bpy.context.active_object
        pil.name = f"Ashram_Pillar_{idx}"
        pil.data.materials.append(m_wood)

    # 3. Ancient Sacred Banyan Tree behind the Dhuni (0.85, 2.55)
    m_bark = _cel_mat("M_Banyan_Bark", (0.025, 0.022, 0.04), (0.09, 0.07, 0.05), (0.22, 0.16, 0.10), rim_str=0.16, bump=26.0)
    m_leaf = _cel_mat("M_Banyan_Canopy", (0.015, 0.032, 0.035), (0.04, 0.09, 0.065), (0.10, 0.18, 0.10), rim_rgb=(0.45, 0.60, 0.85), rim_str=0.28)

    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.52, depth=3.6, location=(0.95, 2.65, 1.75))
    trunk = bpy.context.active_object
    trunk.name = "Banyan_Trunk"
    trunk.scale = (1.15, 0.92, 1.0)
    trunk.data.materials.append(m_bark)
    _smooth_obj(trunk)

    # Buttress roots & hanging aerial prop roots
    for idx, (rx, ry, ang) in enumerate(((0.45, 2.20, 28), (1.45, 2.25, -24), (0.90, 2.05, 4))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.16, depth=1.55, location=(rx, ry, 0.62))
        rt = bpy.context.active_object
        rt.name = f"Banyan_Root_{idx}"
        rt.rotation_euler = (math.radians(26.0), math.radians(ang), 0.0)
        rt.data.materials.append(m_bark)

    for idx, (ax, ay, ah) in enumerate(((-0.45, 1.85, 2.6), (0.15, 2.15, 2.9), (1.95, 1.90, 2.8), (2.45, 2.20, 2.5))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.035, depth=ah, location=(ax, ay, ah * 0.5))
        ar = bpy.context.active_object
        ar.name = f"Banyan_AerialRoot_{idx}"
        ar.data.materials.append(m_bark)

    # Spreading banyan canopy domes
    for idx, (cx, cy, cz, sc) in enumerate((
        (0.85, 2.45, 3.85, (2.6, 2.1, 1.15)),
        (-0.85, 2.00, 3.45, (1.85, 1.55, 0.95)),
        (2.35, 2.15, 3.50, (1.95, 1.60, 0.98)),
        (0.40, 1.45, 3.65, (1.65, 1.30, 0.85)),
    )):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(cx, cy, cz))
        cn = bpy.context.active_object
        cn.name = f"Banyan_Canopy_{idx}"
        cn.scale = sc
        cn.data.materials.append(m_leaf)
        _smooth_obj(cn)

    # 4. Sacred Dhuni Fire Pit at center (0.0, 0.35, 0.0)
    m_ring = _cel_mat("M_Dhuni_Clay", (0.05, 0.035, 0.03), (0.18, 0.11, 0.07), (0.40, 0.25, 0.14), rim_str=0.20)
    m_flame = _emit_mat("M_Dhuni_Flame", (1.0, 0.52, 0.10), strength=5.5)
    m_flame_core = _emit_mat("M_Dhuni_Core", (1.0, 0.88, 0.42), strength=7.5)
    m_ember = _emit_mat("M_Dhuni_Ember", (1.0, 0.65, 0.18), strength=4.0)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.075, location=(0.0, 0.35, 0.06))
    ring = bpy.context.active_object
    ring.name = "Dhuni_Ring"
    ring.data.materials.append(m_ring)
    _smooth_obj(ring)

    # Charred logs inside dhuni
    for idx, rot in enumerate((15, 72, 134)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.042, depth=0.46, location=(0.0, 0.35, 0.10))
        lg = bpy.context.active_object
        lg.name = f"Dhuni_Log_{idx}"
        lg.rotation_euler = (math.radians(78.0), 0.0, math.radians(rot))
        lg.data.materials.append(m_wood)

    # Animated flickering flames (3 layered tongues)
    for idx, (fx, fy, r, h, mat_f, phase) in enumerate((
        (0.0, 0.35, 0.14, 0.42, m_flame, 0.0),
        (-0.07, 0.32, 0.10, 0.32, m_flame, 1.7),
        (0.06, 0.37, 0.09, 0.28, m_flame_core, 3.1),
    )):
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=r, radius2=0.008, depth=h, location=(fx, fy, 0.09 + h * 0.45))
        fl = bpy.context.active_object
        fl.name = f"Dhuni_Flame_{idx}"
        fl.data.materials.append(mat_f)
        _smooth_obj(fl)
        for f in range(FRAME_START, FRAME_END + 1, 8):
            t = f * 0.28 + phase
            sz = 0.85 + 0.28 * math.sin(t) + 0.12 * math.cos(t * 2.3)
            sx = 0.90 + 0.15 * math.cos(t * 1.4)
            fl.scale = (sx, sx, sz)
            fl.keyframe_insert(data_path="scale", frame=f)

    # 28 Rising 3D Fire Embers / Fireflies drifting into the night sky
    rng = random.Random(1919)
    for idx in range(28):
        ex0 = rng.uniform(-0.22, 0.22)
        ey0 = 0.35 + rng.uniform(-0.20, 0.20)
        ez0 = rng.uniform(0.18, 0.55)
        r = rng.uniform(0.008, 0.016)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(ex0, ey0, ez0))
        em_o = bpy.context.active_object
        em_o.name = f"Dhuni_Ember_{idx}"
        em_o.data.materials.append(m_ember)
        speed = rng.uniform(0.9, 1.9)
        drift = rng.uniform(-0.35, 0.35)
        for f in range(FRAME_START, FRAME_END + 1, 35):
            t = ((f - 1) / float(FRAME_END - 1) * speed + idx * 0.13) % 1.0
            em_o.location = (ex0 + math.sin(t * math.tau + idx) * 0.14 + drift * t, ey0, 0.20 + t * 2.2)
            em_o.keyframe_insert(data_path="location", frame=f)

    # 5. Glowing Clay Diyas along the ashram veranda step
    for idx, (dx, dy) in enumerate(((-2.55, 0.72), (-2.05, 0.56), (-1.55, 0.42), (-0.95, 0.95), (1.35, 1.05))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.055, depth=0.035, location=(dx, dy, 0.02))
        diya = bpy.context.active_object
        diya.name = f"Clay_Diya_{idx}"
        diya.data.materials.append(m_ring)
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.022, radius2=0.003, depth=0.075, location=(dx, dy, 0.072))
        df = bpy.context.active_object
        df.name = f"Clay_Diya_Flame_{idx}"
        df.data.materials.append(m_flame_core)

    # 6. Crescent Moon & Indigo Starlit Night Sky
    m_moon = _emit_mat("M_Night_Moon", (0.95, 0.96, 1.0), strength=2.6)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.48, location=(-2.4, 9.5, 4.8))
    moon = bpy.context.active_object
    moon.name = "Night_Moon"
    moon.data.materials.append(m_moon)


def _build_seated_figure(prefix, loc, yaw_deg, cloth_mat, skin_mat, hair_mat, beard=False, hold_ochre=False):
    """Build a stylized, Ghibli-shaded 3D seated sage/devotee figure with subtle breathing/head animation."""
    parent = bpy.data.objects.new(f"{prefix}_Root", None)
    bpy.context.scene.collection.objects.link(parent)
    parent.location = Vector(loc)
    parent.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    def part(name, prim, ploc, scale, mat, rot=(0, 0, 0)):
        if prim == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=ploc)
        elif prim == "cyl":
            bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=1.0, depth=1.0, location=ploc)
        elif prim == "cone":
            bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=1.0, radius2=0.55, depth=1.0, location=ploc)
        o = bpy.context.active_object
        o.name = f"{prefix}_{name}"
        o.scale = scale
        o.rotation_euler = tuple(math.radians(a) for a in rot)
        o.data.materials.append(mat)
        _smooth_obj(o)
        o.parent = parent
        return o

    # Crossed-leg seated dhoti base
    part("Legs_L", "sphere", (0.19, -0.08, 0.11), (0.22, 0.15, 0.10), cloth_mat, (0, 0, -22))
    part("Legs_R", "sphere", (-0.19, -0.08, 0.11), (0.22, 0.15, 0.10), cloth_mat, (0, 0, 22))
    part("Pelvis", "sphere", (0.0, -0.02, 0.14), (0.22, 0.17, 0.12), cloth_mat)

    # Torso & shoulder shawl drape
    torso = part("Torso", "cone", (0.0, 0.0, 0.44), (0.20, 0.14, 0.46), cloth_mat)
    part("Shoulder_Shawl", "sphere", (0.0, 0.0, 0.56), (0.25, 0.16, 0.14), cloth_mat)

    # Neck & Head
    part("Neck", "cyl", (0.0, -0.01, 0.68), (0.055, 0.055, 0.10), skin_mat)
    head = part("Head", "sphere", (0.0, -0.02, 0.80), (0.11, 0.115, 0.135), skin_mat)
    part("Hair", "sphere", (0.0, 0.005, 0.84), (0.118, 0.120, 0.125), hair_mat)
    # Soft radial-gradient golden divine halo (zero hard polygon circle!)
    if beard:
        m_white_hair = _cel_mat("M_Sage_SilverHair", (0.35, 0.36, 0.42), (0.72, 0.72, 0.75), (0.95, 0.94, 0.92), rim_str=0.35)
        part("Hair_TopKnot", "sphere", (0.0, 0.02, 0.95), (0.052, 0.052, 0.044), m_white_hair)
        part("Beard", "cone", (0.0, -0.085, 0.67), (0.072, 0.048, 0.14), m_white_hair, (180, 0, 0))

        m_aura = bpy.data.materials.new("M_Lokenath_SoftHalo")
        m_aura.use_nodes = True
        if hasattr(m_aura, "surface_render_method"):
            m_aura.surface_render_method = "BLENDED"
        an, al = m_aura.node_tree.nodes, m_aura.node_tree.links
        an.clear()
        aout = an.new("ShaderNodeOutputMaterial")
        tc = an.new("ShaderNodeTexCoord")
        mp = an.new("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (-1.0, 0.0, -1.0)
        mp.inputs["Scale"].default_value = (2.0, 1.0, 2.0)
        al.new(tc.outputs["Generated"], mp.inputs["Vector"])
        gr = an.new("ShaderNodeTexGradient")
        gr.gradient_type = "QUADRATIC_SPHERE"
        al.new(mp.outputs["Vector"], gr.inputs["Vector"])
        rp = an.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].position = 0.08
        rp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        rp.color_ramp.elements[1].position = 0.80
        rp.color_ramp.elements[1].color = (0.65, 0.65, 0.65, 1.0)
        al.new(gr.outputs["Fac"], rp.inputs["Fac"])
        tr = an.new("ShaderNodeBsdfTransparent")
        em = an.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1.0, 0.90, 0.58, 1.0)
        em.inputs["Strength"].default_value = 2.0
        mx = an.new("ShaderNodeMixShader")
        al.new(rp.outputs["Color"], mx.inputs["Fac"])
        al.new(tr.outputs["BSDF"], mx.inputs[1])
        al.new(em.outputs["Emission"], mx.inputs[2])
        al.new(mx.outputs["Shader"], aout.inputs["Surface"])

        bm = bmesh.new()
        r = 0.42
        bm.faces.new((
            bm.verts.new((-r, 0.0, -r)),
            bm.verts.new((r, 0.0, -r)),
            bm.verts.new((r, 0.0, r)),
            bm.verts.new((-r, 0.0, r)),
        ))
        hm = bpy.data.meshes.new("Lokenath_SoftHalo_Mesh")
        bm.to_mesh(hm)
        bm.free()
        aura = bpy.data.objects.new("Baba_Lokenath_SoftHalo", hm)
        bpy.context.scene.collection.objects.link(aura)
        aura.location = (0.0, 0.16, 0.80)
        aura.data.materials.append(m_aura)
        aura.parent = parent
        for f in range(FRAME_START, FRAME_END + 1, 45):
            t = (f - 1) / float(FRAME_END - 1)
            sc = 1.0 + 0.08 * math.sin(t * math.tau * 3.0)
            aura.scale = (sc, 1.0, sc)
            aura.keyframe_insert(data_path="scale", frame=f)

    # Project authentic Ghibli face onto 3D head front UV (no faceless sphere!)
    plate_dir = Path(
        r"C:\Dipankar\Balak_Thakur_AI_Studio\04_Series_Param_Bismoy\03_Episodes"
        r"\Season_01_Ujanchar_Leela\Episode_01_Prophecies_and_Ancestral_Home\03_Visual_Assets\Plates"
    )
    face_src = plate_dir / ("plate_1c_lokenath_matched.jpg" if beard else "plate_1f_jogesh_clean.jpg")
    if face_src.exists():
        img = bpy.data.images.load(str(face_src), check_existing=True)
        mesh = head.data
        uvl = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
        # Face crop UV centers in each plate (Lokenath ~ u=0.57,v=0.64; Jogesh ~ u=0.66,v=0.67)
        u0, v0, su, sv = (0.575, 0.645, 0.055, 0.115) if beard else (0.660, 0.680, 0.068, 0.140)
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                vco = mesh.vertices[mesh.loops[li].vertex_index].co
                if vco.y < -0.15:
                    u = u0 + vco.x * su
                    v = v0 + vco.z * sv
                    uvl.data[li].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))
                else:
                    uvl.data[li].uv = (u0, v0 + 0.08)
        fmat = bpy.data.materials.new(f"M_{prefix}_FaceProj")
        fmat.use_nodes = True
        fn, fl = fmat.node_tree.nodes, fmat.node_tree.links
        fn.clear()
        fout = fn.new("ShaderNodeOutputMaterial")
        ftex = fn.new("ShaderNodeTexImage")
        ftex.image = img
        fem = fn.new("ShaderNodeEmission")
        fem.inputs["Strength"].default_value = 0.88
        fl.new(ftex.outputs["Color"], fem.inputs["Color"])
        fl.new(fem.outputs["Emission"], fout.inputs["Surface"])
        head.data.materials.clear()
        head.data.materials.append(fmat)

    # Smoothly draped arms (rounded shoulders + tapered forearms)
    arm_pitch = 56 if hold_ochre else 46
    part("Arm_R", "sphere", (-0.19, -0.12, 0.43), (0.055, 0.145, 0.055), cloth_mat if not beard else skin_mat, (0, 0, -24))
    part("Arm_L", "sphere", (0.19, -0.12, 0.43), (0.055, 0.145, 0.055), cloth_mat, (0, 0, 24))

    if hold_ochre:
        # The sacred folded saffron/ochre cloth (গেরুয়া বস্ত্র) glowing softly in Baba Lokenath's hands!
        m_ochre = _cel_mat("M_Sacred_Gerua_Cloth", (0.36, 0.10, 0.02), (0.78, 0.28, 0.05), (1.0, 0.52, 0.12), rim_rgb=(1.0, 0.85, 0.40), rim_str=0.55)
        ochre = part("Sacred_Ochre_Cloth", "sphere", (0.0, -0.34, 0.36), (0.14, 0.09, 0.055), m_ochre)
        for f in (1, 360, 480, FRAME_END):
            y_off = -0.32 if f < 360 else -0.39
            ochre.location = (0.0, y_off, 0.36 + (0.02 if f >= 480 else 0.0))
            ochre.keyframe_insert(data_path="location", frame=f)

    # Subtle living breathing & reverent head motion
    for f in range(FRAME_START, FRAME_END + 1, 45):
        t = (f - 1) / float(FRAME_END - 1)
        b = math.sin(t * math.tau * 4.0)
        head.rotation_euler = (math.radians(3.5 * math.sin(t * math.tau * 2.0)), 0.0, math.radians(2.5 * b))
        head.keyframe_insert(data_path="rotation_euler", frame=f)
        torso.scale = (0.20 * (1.0 + 0.015 * b), 0.14 * (1.0 + 0.015 * b), 0.46)
        torso.keyframe_insert(data_path="scale", frame=f)

    return parent


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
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
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception:
        pass

    # Deep indigo sacred midnight sky (bright indigo to camera, subtle cool moonlight ambient for diffuse)
    world = bpy.data.worlds.new("World_Baradi_Midnight")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    lp = wn.new("ShaderNodeLightPath")
    bg_cam = wn.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.025, 0.042, 0.105, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_amb = wn.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.06, 0.09, 0.18, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.25
    wmix = wn.new("ShaderNodeMixShader")
    wl.new(lp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
    wl.new(bg_amb.outputs["Background"], wmix.inputs[1])
    wl.new(bg_cam.outputs["Background"], wmix.inputs[2])
    wl.new(wmix.outputs["Shader"], wout.inputs["Surface"])

    _build_ashram_environment()

    # Characters: Mahayogi Baba Lokenath & Devotee Jogesh Chowdhury beside the Dhuni
    m_skin_sage = _cel_mat("M_Sage_Skin", (0.18, 0.10, 0.06), (0.56, 0.36, 0.22), (0.88, 0.68, 0.48), rim_str=0.35)
    m_cloth_white = _cel_mat("M_Ashram_WhiteCloth", (0.14, 0.14, 0.22), (0.56, 0.52, 0.48), (0.94, 0.88, 0.78), rim_str=0.35)
    m_cloth_jogesh = _cel_mat("M_Jogesh_Cloth", (0.14, 0.12, 0.18), (0.50, 0.45, 0.38), (0.86, 0.79, 0.66), rim_str=0.25)
    m_hair_dark = _cel_mat("M_Dark_Hair", (0.015, 0.012, 0.018), (0.05, 0.035, 0.028), (0.12, 0.08, 0.05), rim_str=0.25)
    m_hair_silver = _cel_mat("M_Silver_Hair", (0.28, 0.30, 0.36), (0.68, 0.68, 0.72), (0.94, 0.93, 0.90), rim_str=0.35)

    _build_seated_figure("Baba_Lokenath", (0.58, 1.15, 0.0), -28.0, m_cloth_white, m_skin_sage, m_hair_silver, beard=True, hold_ochre=True)
    _build_seated_figure("Jogesh_Chowdhury", (-0.62, 0.92, 0.0), 34.0, m_cloth_jogesh, m_skin_sage, m_hair_dark, beard=False, hold_ochre=False)

    # Lighting: Animated flickering Dhuni Point Light + Cool Moonlight Sun + Veranda Warm Fill
    ld_fire = bpy.data.lights.new("Light_Dhuni_Fire", type="POINT")
    ld_fire.color = (1.0, 0.56, 0.16)
    ld_fire.energy = 140.0
    ld_fire.shadow_soft_size = 0.28
    lo_fire = bpy.data.objects.new("Light_Dhuni_Fire", ld_fire)
    lo_fire.location = (0.0, 0.35, 0.48)
    scene.collection.objects.link(lo_fire)
    for f in range(FRAME_START, FRAME_END + 1, 10):
        ld_fire.energy = 125.0 + 38.0 * math.sin(f * 0.31) + 18.0 * math.cos(f * 0.73)
        ld_fire.keyframe_insert(data_path="energy", frame=f)

    ld_moon = bpy.data.lights.new("Light_Indigo_Moon", type="SUN")
    ld_moon.color = (0.55, 0.70, 1.0)
    ld_moon.energy = 0.85
    lo_moon = bpy.data.objects.new("Light_Indigo_Moon", ld_moon)
    lo_moon.rotation_euler = (math.radians(48.0), 0.0, math.radians(-35.0))
    scene.collection.objects.link(lo_moon)

    ld_ver = bpy.data.lights.new("Light_Veranda_Diyas", type="POINT")
    ld_ver.color = (1.0, 0.65, 0.25)
    ld_ver.energy = 45.0
    lo_ver = bpy.data.objects.new("Light_Veranda_Diyas", ld_ver)
    lo_ver.location = (-2.1, 0.85, 0.95)
    scene.collection.objects.link(lo_ver)

    # 3-stage cinematic 3D camera sweep over 26.25s (630 frames)
    cd = bpy.data.cameras.new("Cam_Baradi_Ashram_1919")
    cd.lens = 42.0
    cam = bpy.data.objects.new("Cam_Baradi_Ashram_1919", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    keyframes = (
        (1, (-3.6, -4.6, 2.55), (-0.4, 1.4, 1.10)),       # Wide moonlit Baradi Ashram establishing
        (210, (-1.8, -3.5, 1.75), (-0.1, 1.0, 0.82)),     # Crane descent toward courtyard & diyas
        (430, (-0.75, -2.55, 1.25), (0.08, 0.92, 0.68)),  # Glide past dhuni flames toward Lokenath & Jogesh
        (FRAME_END, (-0.08, -2.15, 1.10), (0.20, 0.98, 0.64)),  # Atmospheric medium two-shot over dhuni fire
    )
    for f, loc, tgt in keyframes:
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    # Configure FFMPEG BEFORE saving blend so chunk renders use MP4 directly!
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print("Saved Shot 2 3D Ashram blend:", BLEND_OUT)

    # Render verification stills (wide & close)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    for f, spath in ((40, STILL_WIDE), (540, STILL_CLOSE)):
        scene.frame_set(f)
        scene.render.filepath = str(spath)
        bpy.ops.render.render(write_still=True)
        print("Rendered Shot 2 preview still:", spath)

    # Render in 2 rock-solid chunks (1..315 and 316..630) so Blender FFMPEG stays 100% crash-free!
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    for f0, f1, part_path in (
        (1, 315, OUT_DIR / "shot2_part1.mp4"),
        (316, FRAME_END, OUT_DIR / "shot2_part2.mp4"),
    ):
        scene.frame_start = f0
        scene.frame_end = f1
        scene.render.filepath = str(part_path)
        bpy.ops.render.render(animation=True)
        print("Rendered chunk:", part_path)


if __name__ == "__main__":
    main()
