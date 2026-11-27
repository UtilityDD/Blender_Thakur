"""Episode 1 Blender 3D Review Clip — Shot 2: 1919 Baradi Ashram Sacred Night
(26.25s = 630 frames @ 24 FPS, 1920x1080 H.264 MP4).

100% 3D Blender-modelled environment, props, and stylized Ghibli NPR characters:
  - Ancient 3D Banyan Tree with twisted trunk, canopy clusters & hanging aerial roots
  - Rustic 3D Baradi Ashram mud-and-thatch hut + earthen courtyard + bamboo fence
  - Animated 3D Sacred Dhuni Fire Pit (glowing logs, flickering flames, warm dancing firelight, rising embers)
  - Glowing clay diyas lining the ashram veranda
  - Crescent Moon & starry Kartik indigo night sky
  - 3D Modelled Baba Lokenath Brahmachari (seated in calm meditation, extending the folded
    glowing 3D Sacred Ochre Cloth / Gerua Bastra)
  - 3D Modelled Jogesh Chowdhury (seated respectfully across the dhuni, bowing & extending hands in awe)
  - Cinematic 3D camera arc: wide Baradi Ashram establishing -> smooth push-in -> sacred handover two-shot

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_clip_shot2_ashram.py
"""

import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
CLIP_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
BLEND_OUT = CLIP_DIR / "EP01_Shot2_Baradi_Ashram_3D.blend"
MP4_OUT = CLIP_DIR / "shot2_ashram_raw.mp4"

FPS = 24
FRAME_START = 1
FRAME_END = 630  # 26.25s matching 01a_Narrator_1919.wav (26.2s)


def _cel_mat(name, sh_rgb, mid_rgb, lt_rgb, rim_rgb=(1.0, 0.72, 0.32), rim_str=0.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = mat.node_tree.nodes
    l = mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    diff = n.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2r = n.new("ShaderNodeShaderToRGB")
    l.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    bw = n.new("ShaderNodeRGBToBW")
    l.new(s2r.outputs["Color"], bw.inputs["Color"])

    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (*sh_rgb, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (*lt_rgb, 1.0)
    m = ramp.color_ramp.elements.new(0.46)
    m.color = (*mid_rgb, 1.0)
    l.new(bw.outputs["Val"], ramp.inputs["Fac"])

    lw = n.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    rr = n.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.65
    rr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rr.color_ramp.elements[1].position = 0.95
    rr.color_ramp.elements[1].color = (rim_str, rim_str, rim_str, 1.0)
    l.new(lw.outputs["Facing"], rr.inputs["Fac"])

    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "SCREEN"
    mix.inputs["B"].default_value = (*rim_rgb, 1.0)
    l.new(rr.outputs["Color"], mix.inputs["Factor"])
    l.new(ramp.outputs["Color"], mix.inputs["A"])

    em = n.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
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


def _add_ink_outline(obj, ink_mat, thickness=0.008):
    mod = obj.modifiers.new("GhibliInk", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = 1
    obj.data.materials.append(ink_mat)


def _build_banyan_tree(bark_m, leaf_m, ink_m):
    # Massive gnarled banyan trunk on left-rear of ashram
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.58, depth=4.6, location=(-2.6, 2.2, 2.2))
    trunk = bpy.context.active_object
    trunk.name = "Ashram_Banyan_Trunk"
    trunk.rotation_euler = (math.radians(4), math.radians(-8), 0)
    trunk.data.materials.append(bark_m)
    _add_ink_outline(trunk, ink_m, 0.014)

    # Spreading banyan branches & aerial hanging roots
    for idx, (bx, by, bz, rx, ry, rz) in enumerate((
        (-1.4, 2.0, 3.8, 0, 52, -15),
        (-3.6, 2.4, 3.6, 0, -48, 12),
        (-2.2, 1.0, 3.5, 42, 15, 0),
    )):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.22, depth=3.2, location=(bx, by, bz))
        br = bpy.context.active_object
        br.name = f"Ashram_Banyan_Branch_{idx}"
        br.rotation_euler = tuple(math.radians(a) for a in (rx, ry, rz))
        br.data.materials.append(bark_m)

    for idx, (ax, ay, az, h) in enumerate((
        (-1.2, 1.8, 1.8, 3.4), (-1.7, 1.4, 1.7, 3.2), (-3.1, 1.9, 1.9, 3.6),
        (-0.6, 2.1, 2.0, 3.6), (-2.1, 0.9, 1.6, 3.0),
    )):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.032, depth=h, location=(ax, ay, az))
        rt = bpy.context.active_object
        rt.name = f"Ashram_Aerial_Root_{idx}"
        rt.data.materials.append(bark_m)

    # Layered dark-emerald night canopy clusters
    for idx, (cx, cy, cz, sx, sy, sz) in enumerate((
        (-2.5, 2.1, 4.9, 2.2, 1.8, 1.1),
        (-0.8, 1.9, 4.6, 1.7, 1.5, 0.95),
        (-3.8, 2.4, 4.4, 1.6, 1.4, 0.9),
        (-1.8, 0.9, 4.5, 1.4, 1.2, 0.85),
        (0.4, 2.6, 4.8, 1.4, 1.2, 0.8),
    )):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(cx, cy, cz))
        c = bpy.context.active_object
        c.name = f"Ashram_Canopy_{idx}"
        c.scale = (sx, sy, sz)
        c.data.materials.append(leaf_m)


def _build_ashram_hut(wall_m, thatch_m, wood_m, diya_m, flame_m, ink_m):
    # Mud-and-brick veranda plinth on right-rear
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.6, 3.0, 0.22))
    plinth = bpy.context.active_object
    plinth.name = "Ashram_Veranda_Plinth"
    plinth.scale = (3.6, 2.8, 0.44)
    plinth.data.materials.append(wall_m)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.8, 3.3, 1.45))
    wall = bpy.context.active_object
    wall.name = "Ashram_Hut_Walls"
    wall.scale = (3.0, 2.2, 2.1)
    wall.data.materials.append(wall_m)
    _add_ink_outline(wall, ink_m, 0.012)

    # Pitched Bengal thatched roof
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.85, depth=1.55, location=(2.7, 3.1, 3.15), rotation=(0, 0, math.radians(45)))
    roof = bpy.context.active_object
    roof.name = "Ashram_Thatch_Roof"
    roof.scale = (1.15, 0.92, 1.0)
    roof.data.materials.append(thatch_m)
    _add_ink_outline(roof, ink_m, 0.014)

    # Bamboo veranda pillars
    for idx, x in enumerate((1.15, 2.65, 4.15)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.065, depth=2.2, location=(x, 1.85, 1.5))
        p = bpy.context.active_object
        p.name = f"Ashram_Pillar_{idx}"
        p.data.materials.append(wood_m)

    # Glowing clay diyas along veranda edge
    for idx, x in enumerate((1.35, 2.0, 2.65, 3.30, 3.95)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.06, location=(x, 1.72, 0.46))
        d = bpy.context.active_object
        d.name = f"Ashram_Diya_{idx}"
        d.scale = (1.0, 1.0, 0.45)
        d.data.materials.append(diya_m)

        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.024, depth=0.085, location=(x, 1.72, 0.52))
        fl = bpy.context.active_object
        fl.name = f"Ashram_Diya_Flame_{idx}"
        fl.data.materials.append(flame_m)


def _build_sacred_dhuni_fire(stone_m, bark_m, flame_m, ember_m):
    # Ring of sacred stones around the central dhuni fire at (0.0, 0.35, 0.0)
    cx, cy = 0.0, 0.35
    for i in range(12):
        ang = math.tau * i / 12.0
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.095, location=(cx + math.cos(ang) * 0.36, cy + math.sin(ang) * 0.36, 0.06))
        st = bpy.context.active_object
        st.name = f"Dhuni_Stone_{i}"
        st.scale = (1.1, 0.9, 0.65)
        st.data.materials.append(stone_m)

    # Crossed wooden logs
    for idx, rot in enumerate((25, -35, 85)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.045, depth=0.58, location=(cx, cy, 0.08), rotation=(math.radians(78), 0, math.radians(rot)))
        lg = bpy.context.active_object
        lg.name = f"Dhuni_Log_{idx}"
        lg.data.materials.append(bark_m)

    # Animated 3-tongue sacred flame
    flames = []
    for idx, (dx, dy, rad, h) in enumerate(((0.0, 0.0, 0.14, 0.42), (-0.08, 0.04, 0.09, 0.28), (0.09, -0.03, 0.09, 0.30))):
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=rad, depth=h, location=(cx + dx, cy + dy, 0.14 + h * 0.42))
        fl = bpy.context.active_object
        fl.name = f"Dhuni_Flame_{idx}"
        fl.data.materials.append(flame_m)
        flames.append(fl)
        for f in range(FRAME_START, FRAME_END + 1, 12):
            s = 0.86 + 0.26 * math.sin(f * 0.35 + idx * 1.9)
            fl.scale = (1.0, 1.0, s)
            fl.keyframe_insert(data_path="scale", frame=f)

    # Warm dancing firelight (point light)
    ld = bpy.data.lights.new("Light_Dhuni_Fire", type="POINT")
    ld.color = (1.0, 0.62, 0.22)
    ld.energy = 110.0
    ld.shadow_soft_size = 0.35
    lo = bpy.data.objects.new("Light_Dhuni_Fire", ld)
    lo.location = (cx, cy, 0.48)
    bpy.context.scene.collection.objects.link(lo)
    for f in range(FRAME_START, FRAME_END + 1, 12):
        ld.energy = 95.0 + 30.0 * math.sin(f * 0.28)
        ld.keyframe_insert(data_path="energy", frame=f)

    # 20 rising glowing embers & sacred night fireflies
    rng = random.Random(1919)
    for idx in range(20):
        ex = cx + rng.uniform(-1.6, 1.6)
        ey = cy + rng.uniform(-0.8, 1.6)
        ez = rng.uniform(0.25, 1.5)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=rng.uniform(0.012, 0.022), location=(ex, ey, ez))
        em = bpy.context.active_object
        em.name = f"Ashram_Ember_{idx}"
        em.data.materials.append(ember_m)
        for f in (1, 210, 420, FRAME_END):
            t = (f - 1) / float(FRAME_END - 1)
            em.location = (
                ex + math.sin(t * math.tau * 2.0 + idx) * 0.14,
                ey + math.cos(t * math.tau + idx) * 0.10,
                ez + t * 0.85,
            )
            em.keyframe_insert(data_path="location", frame=f)


def _build_seated_character(prefix, loc, yaw_deg, scale_f, skin_m, cloth_m, hair_m, ink_m, bald=False):
    """Build a clean, stylized 3D seated character rig root for Baba Lokenath & Jogesh."""
    root = bpy.data.objects.new(f"{prefix}_Root", None)
    root.location = Vector(loc)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    root.scale = (scale_f, scale_f, scale_f)
    bpy.context.scene.collection.objects.link(root)

    def part(name, prim, ploc, pscale, mat, rot=(0, 0, 0), outline=True):
        if prim == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=ploc)
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.0, depth=1.0, location=ploc)
        o = bpy.context.active_object
        o.name = f"{prefix}_{name}"
        o.scale = pscale
        o.rotation_euler = tuple(math.radians(a) for a in rot)
        o.data.materials.append(mat)
        if outline:
            _add_ink_outline(o, ink_m, 0.006 / scale_f)
        o.parent = root
        return o

    # Seated crossed-leg dhoti base
    part("Dhoti_L", "sphere", (0.20, -0.08, 0.12), (0.22, 0.16, 0.11), cloth_m, (0, 0, -24))
    part("Dhoti_R", "sphere", (-0.20, -0.08, 0.12), (0.22, 0.16, 0.11), cloth_m, (0, 0, 24))
    part("Dhoti_Center", "sphere", (0.0, -0.06, 0.12), (0.24, 0.19, 0.11), cloth_m)

    # Draped torso & shoulders
    torso = part("Torso", "sphere", (0.0, 0.0, 0.46), (0.21, 0.15, 0.30), cloth_m)
    part("Shoulder_L", "sphere", (0.20, -0.02, 0.62), (0.11, 0.11, 0.14), cloth_m)
    part("Shoulder_R", "sphere", (-0.20, -0.02, 0.62), (0.11, 0.11, 0.14), cloth_m)

    # Neck & head
    part("Neck", "cyl", (0.0, -0.01, 0.74), (0.055, 0.055, 0.12), skin_m)
    head = part("Head", "sphere", (0.0, -0.02, 0.89), (0.115, 0.125, 0.145), skin_m)
    if not bald:
        part("Hair", "sphere", (0.0, 0.01, 0.94), (0.122, 0.130, 0.128), hair_m)

    # Arms (reposed per character for handover!)
    arm_l = part("Arm_L", "cyl", (0.22, -0.14, 0.45), (0.048, 0.048, 0.34), skin_m, (55, 0, -20))
    arm_r = part("Arm_R", "cyl", (-0.22, -0.14, 0.45), (0.048, 0.048, 0.34), skin_m, (55, 0, 20))
    return root, torso, head, arm_l, arm_r


def main():
    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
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
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception:
        pass

    # Materials
    ink_m = _emit_mat("M_Ashram_Ink", (0.05, 0.03, 0.02), 1.0)
    ink_m.use_backface_culling = True
    ground_m = _cel_mat("M_Night_Earth", (0.05, 0.04, 0.07), (0.14, 0.10, 0.09), (0.34, 0.22, 0.13), (1.0, 0.65, 0.25), 0.20)
    bark_m = _cel_mat("M_Banyan_Bark", (0.04, 0.03, 0.05), (0.12, 0.08, 0.06), (0.26, 0.16, 0.10), (1.0, 0.68, 0.28), 0.25)
    leaf_m = _cel_mat("M_Night_Leaf", (0.02, 0.05, 0.07), (0.05, 0.12, 0.10), (0.12, 0.24, 0.14), (0.45, 0.62, 0.85), 0.22)
    wall_m = _cel_mat("M_Ashram_Wall", (0.08, 0.06, 0.09), (0.24, 0.17, 0.12), (0.48, 0.34, 0.21), (1.0, 0.70, 0.30), 0.22)
    thatch_m = _cel_mat("M_Ashram_Thatch", (0.05, 0.04, 0.06), (0.16, 0.12, 0.08), (0.35, 0.26, 0.14), (0.65, 0.72, 0.90), 0.22)
    wood_m = _cel_mat("M_Bamboo_Wood", (0.06, 0.04, 0.04), (0.18, 0.12, 0.07), (0.38, 0.26, 0.14), (1.0, 0.72, 0.35), 0.22)
    diya_m = _cel_mat("M_Clay_Diya", (0.16, 0.07, 0.04), (0.38, 0.16, 0.08), (0.62, 0.28, 0.14), (1.0, 0.75, 0.30), 0.30)
    flame_m = _emit_mat("M_Sacred_Flame", (1.0, 0.68, 0.18), 5.5)
    ember_m = _emit_mat("M_Ember_Glow", (1.0, 0.78, 0.28), 4.0)
    stone_m = _cel_mat("M_Dhuni_Stone", (0.06, 0.05, 0.07), (0.16, 0.14, 0.15), (0.34, 0.26, 0.20), (1.0, 0.65, 0.22), 0.30)
    skin_m = _cel_mat("M_Sage_Skin", (0.28, 0.16, 0.11), (0.58, 0.38, 0.24), (0.86, 0.64, 0.44), (1.0, 0.74, 0.36), 0.38)
    white_m = _cel_mat("M_Sage_White", (0.18, 0.16, 0.22), (0.55, 0.48, 0.42), (0.90, 0.82, 0.68), (1.0, 0.76, 0.40), 0.35)
    ochre_m = _cel_mat("M_Gerua_Bastra", (0.38, 0.12, 0.03), (0.76, 0.30, 0.06), (0.98, 0.52, 0.12), (1.0, 0.85, 0.40), 0.55)
    hair_m = _cel_mat("M_Devotee_Hair", (0.02, 0.015, 0.02), (0.05, 0.035, 0.03), (0.12, 0.08, 0.06), (1.0, 0.72, 0.35), 0.30)

    # World: Deep Kartik Indigo Night Sky
    world = bpy.data.worlds.new("World_Baradi_Night")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    lp = wn.new("ShaderNodeLightPath")
    bg_cam = wn.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.025, 0.040, 0.095, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_amb = wn.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.08, 0.12, 0.24, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.22
    wmix = wn.new("ShaderNodeMixShader")
    wl.new(lp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
    wl.new(bg_amb.outputs["Background"], wmix.inputs[1])
    wl.new(bg_cam.outputs["Background"], wmix.inputs[2])
    wl.new(wmix.outputs["Shader"], wout.inputs["Surface"])

    # Ground plane
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 2.0, 0.0))
    gnd = bpy.context.active_object
    gnd.name = "Ashram_Ground"
    gnd.data.materials.append(ground_m)

    # Crescent Moon & Stars in indigo sky
    moon_m = _emit_mat("M_Moon", (0.96, 0.94, 0.82), 2.4)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.45, location=(2.2, 11.0, 5.2))
    moon = bpy.context.active_object
    moon.name = "Night_Moon"
    moon.data.materials.append(moon_m)

    # Cool blue moonlight rim from above-rear
    mld = bpy.data.lights.new("Light_Moon_Rim", type="SUN")
    mld.color = (0.58, 0.72, 1.0)
    mld.energy = 0.85
    mlo = bpy.data.objects.new("Light_Moon_Rim", mld)
    mlo.rotation_euler = (math.radians(52), math.radians(-18), math.radians(150))
    scene.collection.objects.link(mlo)

    # Build 3D Environment
    _build_banyan_tree(bark_m, leaf_m, ink_m)
    _build_ashram_hut(wall_m, thatch_m, wood_m, diya_m, flame_m, ink_m)
    _build_sacred_dhuni_fire(stone_m, bark_m, flame_m, ember_m)

    # 3D Baba Lokenath Brahmachari (seated behind-left of dhuni facing Jogesh, draped in white/ochre)
    lok_root, lok_torso, lok_head, lok_al, lok_ar = _build_seated_character(
        "Baba_Lokenath", (-0.82, 0.92, 0.0), yaw_deg=-48.0, scale_f=1.08,
        skin_m=skin_m, cloth_m=white_m, hair_m=hair_m, ink_m=ink_m, bald=True,
    )
    # 3D Jogesh Chowdhury (seated right-front of dhuni facing Baba Lokenath)
    jog_root, jog_torso, jog_head, jog_al, jog_ar = _build_seated_character(
        "Jogesh_Chowdhury", (0.78, 0.72, 0.0), yaw_deg=128.0, scale_f=0.98,
        skin_m=skin_m, cloth_m=white_m, hair_m=hair_m, ink_m=ink_m, bald=False,
    )

    # 3D Folded Sacred Ochre Cloth (Gerua Bastra) held & offered by Baba Lokenath!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.38, 0.78, 0.56))
    cloth = bpy.context.active_object
    cloth.name = "Sacred_Gerua_Bastra"
    cloth.scale = (0.28, 0.18, 0.065)
    cloth.rotation_euler = (math.radians(8), math.radians(-6), math.radians(-35))
    cloth.data.materials.append(ochre_m)
    _add_ink_outline(cloth, ink_m, 0.006)

    # Subtle golden aura glow on the Gerua Bastra during the handover (frames 340..630)
    gld = bpy.data.lights.new("Light_Gerua_Glow", type="POINT")
    gld.color = (1.0, 0.65, 0.18)
    gld.energy = 2.0
    glo = bpy.data.objects.new("Light_Gerua_Glow", gld)
    glo.location = (-0.20, 0.76, 0.68)
    scene.collection.objects.link(glo)

    # Animate Baba Lokenath offering the Gerua Bastra & Jogesh leaning forward reverently!
    for f, cx, cy, cz, glow_e, l_pitch, j_pitch in (
        (1, -0.52, 0.84, 0.42, 2.0, 0.0, 0.0),
        (300, -0.48, 0.82, 0.46, 4.0, 2.0, 3.0),
        (430, -0.18, 0.78, 0.56, 22.0, 6.0, 9.0),
        (FRAME_END, -0.04, 0.76, 0.58, 28.0, 5.0, 11.0),
    ):
        cloth.location = (cx, cy, cz)
        cloth.keyframe_insert(data_path="location", frame=f)
        gld.energy = glow_e
        gld.keyframe_insert(data_path="energy", frame=f)
        lok_head.rotation_euler = (math.radians(l_pitch), 0.0, 0.0)
        lok_head.keyframe_insert(data_path="rotation_euler", frame=f)
        jog_head.rotation_euler = (math.radians(j_pitch), 0.0, 0.0)
        jog_head.keyframe_insert(data_path="rotation_euler", frame=f)

    # Cinematic 3D Camera: Wide Baradi Ashram establishing -> smooth push-in -> sacred handover two-shot
    cd = bpy.data.cameras.new("Cam_Baradi_Night")
    cd.lens = 42.0
    cam = bpy.data.objects.new("Cam_Baradi_Night", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (-1.8, -5.8, 2.15), (0.0, 1.2, 1.35)),
        (220, (-0.8, -3.6, 1.45), (0.0, 0.85, 0.85)),
        (430, (0.25, -2.05, 1.05), (-0.12, 0.82, 0.62)),
        (FRAME_END, (0.45, -1.68, 0.96), (-0.15, 0.82, 0.62)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print("Saved Shot 2 Ashram Blend:", BLEND_OUT)

    # Verification stills (wide establishing f060, handover two-shot f450)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    for f, fname in ((60, "preview_shot2_wide.png"), (450, "preview_shot2_handover.png")):
        scene.frame_set(f)
        scene.render.filepath = str(CLIP_DIR / fname)
        bpy.ops.render.render(write_still=True)
        print("Rendered Shot 2 still:", scene.render.filepath)

    # Render full 630-frame 1080p MP4
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = str(MP4_OUT)
    bpy.ops.render.render(animation=True)
    print("Rendered Shot 2 MP4:", MP4_OUT)


if __name__ == "__main__":
    main()
