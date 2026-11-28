"""TV-Grade Step 2: Reusable True 3D Bengal Heritage Courtyard Set (ZERO Flat Backdrop Plates!)
+ Staged TV-Rigged Lip-Syncing Charubala Devi & Pagol Mystic with Real Shadows,
Wet Brick Puddle Reflections, 3D Tulsi Mancha, Hanging Brass Lantern & Compositor Glare.

Outputs:
  - Reusable Master Set: `01_3D_Models/Asset_Library/Bengal_Courtyard_3D_Set.blend`
  - Interactive 3D Set GLB: `06_Render_Outputs/bengal_courtyard_3d_set.glb`
  - Staged Shot Blend: `05_Scene_Compositions/EP01_TV_Step2_3DSet/EP01_TV_Step2_Courtyard.blend`
  - Verification Stills: `set3d_wide_preview.png`, `set3d_veranda_preview.png`
  - True 3D Parallax GPU Render: `ep01_tv_step2_3dset.mp4` (288 frames = 12.0s @ 24 FPS)

Run:
  blender -b -P 09_Automation_Scripts/build_bengal_3d_courtyard_set.py
"""

import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "lokenath_parts"))
import build_ep01_cinematic_3d as cin
import build_ep01_sc03_monsoon as sc03
import spec

ROOT = SCRIPTS.parent
RIGS_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "charu_pagol_tv_rigged.blend"
SET_BLEND = ROOT / "01_3D_Models" / "Asset_Library" / "Bengal_Courtyard_3D_Set.blend"
SET_GLB = ROOT / "06_Render_Outputs" / "bengal_courtyard_3d_set.glb"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_TV_Step2_3DSet"
FPS = 24
FRAMES = 288


def _box(name, loc, size, col, mat, rot=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co = (v.co.x * sx, v.co.y * sy, v.co.z * sz)
    ob = spec.new_object(name, bm, col, mat)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    return ob


def _cyl(name, loc, radius, depth, col, mat, segs=20, rot=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius * 0.96, depth=depth)
    ob = spec.new_object(name, bm, col, mat)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    return ob


def _mat_brick(name, c1, c2, scale=14.0, rough=0.72):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = (*c1, 1.0)
    brick.inputs["Color2"].default_value = (*c2, 1.0)
    brick.inputs["Mortar"].default_value = (0.14, 0.11, 0.09, 1.0)
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.025
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _mat_wet_courtyard():
    """Wet monsoon Bengal brick courtyard with glossy rain puddles reflecting lantern light!"""
    m = bpy.data.materials.new("M_Set_WetCourtyard")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = (0.20, 0.11, 0.08, 1.0)
    brick.inputs["Color2"].default_value = (0.14, 0.08, 0.06, 1.0)
    brick.inputs["Mortar"].default_value = (0.07, 0.06, 0.05, 1.0)
    brick.inputs["Scale"].default_value = 9.0
    brick.inputs["Mortar Size"].default_value = 0.03

    # Puddle mask via low-frequency noise -> ultra-glossy puddles (0.04 rough) vs damp brick (0.38)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.4
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.60
    ramp.color_ramp.elements[1].color = (0.38, 0.38, 0.38, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22

    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _mat_emit(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def build_bengal_courtyard_set(col):
    """Build complete reusable 3D Heritage Bengal Baidik Bari Courtyard & Veranda Set."""
    m_ground = _mat_wet_courtyard()
    m_brick = _mat_brick("M_Set_HeritageBrick", (0.42, 0.19, 0.13), (0.31, 0.14, 0.10), scale=8.5, rough=0.76)
    m_plaster = spec.material("M_Set_OchrePlaster", spec._srgb(0.68, 0.56, 0.40), roughness=0.78, bump_scale=32.0, bump_str=0.05, ao_dark=0.45)
    m_wood = spec.material("M_Set_TeakWood", spec._srgb(0.24, 0.13, 0.08), roughness=0.62, bump_scale=44.0, bump_str=0.04, ao_dark=0.42)
    m_tile = _mat_brick("M_Set_RoofTile", (0.38, 0.16, 0.11), (0.28, 0.12, 0.08), scale=14.0, rough=0.58)
    m_brass = spec.material("M_Set_Brass", spec._srgb(0.84, 0.64, 0.22), roughness=0.26, metallic=0.88, ao_dark=0.50)
    m_leaf = spec.material("M_Set_MonsoonLeaf", spec._srgb(0.11, 0.26, 0.12), roughness=0.36, ao_dark=0.42)
    m_tulsi = spec.material("M_Set_TulsiLeaf", spec._srgb(0.18, 0.38, 0.16), roughness=0.42, ao_dark=0.48)
    m_flame = _mat_emit("M_Set_Flame", (1.0, 0.72, 0.22), 14.0)

    # 1. Wet Brick Courtyard Ground Plane (16m x 14m)
    _box("Set_Courtyard_Ground", (0.0, 0.8, -0.05), (16.0, 14.0, 0.10), col, m_ground)

    # 2. Raised Heritage Veranda Plinth & Steps (behind characters at y = +1.35..+3.60)
    _box("Set_Veranda_Plinth", (-0.6, 2.35, 0.14), (7.6, 2.5, 0.28), col, m_plaster)
    _box("Set_Veranda_Step1", (-0.6, 1.02, 0.07), (2.4, 0.34, 0.14), col, m_brick)

    # Back Wall of Veranda (y = 3.45) with recessed doorway & 2 classic wooden louvered windows
    _box("Set_BackWall_Main", (-0.6, 3.45, 1.85), (7.6, 0.32, 3.4), col, m_brick)
    _box("Set_Door_Frame", (-1.1, 3.27, 1.28), (1.05, 0.10, 2.02), col, m_wood)
    for wx in (0.75, 2.15):
        _box(f"Set_Window_Frame_{wx:.1f}", (wx, 3.27, 1.60), (0.85, 0.10, 1.15), col, m_wood)
        _box(f"Set_ShutterL_{wx:.1f}", (wx - 0.54, 3.16, 1.60), (0.36, 0.05, 1.10), col, m_wood, (0.0, 0.0, math.radians(24.0)))
        _box(f"Set_ShutterR_{wx:.1f}", (wx + 0.54, 3.16, 1.60), (0.36, 0.05, 1.10), col, m_wood, (0.0, 0.0, math.radians(-24.0)))

    # 3. Classic Bengal Arched Colonnade (4 Pillars + Arch Cornice + Sloped Terracotta Roof!)
    pillar_xs = (-3.6, -1.6, 0.4, 2.4)
    for idx, px in enumerate(pillar_xs):
        _box(f"Set_PillarBase_{idx}", (px, 1.25, 0.38), (0.42, 0.42, 0.24), col, m_plaster)
        _cyl(f"Set_PillarShaft_{idx}", (px, 1.25, 1.50), 0.145, 2.10, col, m_plaster, segs=20)
        _box(f"Set_PillarCap_{idx}", (px, 1.25, 2.60), (0.44, 0.44, 0.18), col, m_plaster)

    # Sculpted semicircular arches spanning between the pillars
    for idx in range(len(pillar_xs) - 1):
        cx = 0.5 * (pillar_xs[idx] + pillar_xs[idx + 1])
        arch_pts = []
        for k in range(13):
            a = math.pi * k / 12.0
            arch_pts.append((cx - 0.92 * math.cos(a), 1.25, 2.52 + 0.55 * math.sin(a)))
        spec.loft_tube(f"Set_Arch_{idx}", arch_pts, [(0.14, 0.16)] * 13, col, m_brick, sides=10)

    # Upper cornice beam + Sloped Terracotta Tiled Veranda Roof
    _box("Set_Cornice_Beam", (-0.6, 1.25, 3.18), (7.8, 0.42, 0.34), col, m_brick)
    _box("Set_Veranda_Roof", (-0.6, 2.35, 3.45), (8.2, 3.1, 0.16), col, m_tile, (math.radians(-14.0), 0.0, 0.0))

    # Compound Courtyard Side Wall on right (x = +3.6) + distant compound wall
    _box("Set_RightWall", (3.6, 1.4, 1.10), (0.34, 6.2, 2.2), col, m_brick)
    _box("Set_RightWall_Cap", (3.6, 1.4, 2.25), (0.44, 6.3, 0.12), col, m_plaster)

    # 4. Sculpted 3D Tulsi Mancha (Courtyard right-midground at x = 1.65, y = 0.72) + Glowing Diya!
    tx, ty = 1.65, 0.72
    _box("Set_Tulsi_Base1", (tx, ty, 0.12), (0.86, 0.86, 0.24), col, m_plaster)
    _box("Set_Tulsi_Base2", (tx, ty, 0.42), (0.64, 0.64, 0.38), col, m_brick)
    _box("Set_Tulsi_TopRim", (tx, ty, 0.65), (0.72, 0.72, 0.10), col, m_plaster)
    # 3D Sacred Tulsi Plant (branching stem + 18 sculpted leaves)
    rng = random.Random(77)
    for k in range(18):
        ang = rng.uniform(0.0, math.tau)
        r = rng.uniform(0.05, 0.22)
        h = rng.uniform(0.76, 1.06)
        bm_l = bmesh.new()
        bmesh.ops.create_uvsphere(bm_l, u_segments=10, v_segments=8, radius=1.0)
        for v in bm_l.verts:
            v.co = (v.co.x * 0.042, v.co.y * 0.062, v.co.z * 0.016)
        lf = spec.new_object(f"Set_TulsiLeaf_{k}", bm_l, col, m_tulsi)
        lf.location = Vector((tx + math.cos(ang) * r, ty + math.sin(ang) * r, h))
        lf.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), ang)
    # Glowing Clay Pradip Diya on Tulsi Mancha
    _cyl("Set_Tulsi_DiyaCup", (tx - 0.18, ty - 0.22, 0.72), 0.055, 0.032, col, m_brick, segs=14)
    bm_f = bmesh.new()
    bmesh.ops.create_uvsphere(bm_f, u_segments=12, v_segments=10, radius=1.0)
    for v in bm_f.verts:
        v.co = (v.co.x * 0.016, v.co.y * 0.016, v.co.z * 0.038)
    fl = spec.new_object("Set_Tulsi_Flame", bm_f, col, m_flame)
    fl.location = Vector((tx - 0.18, ty - 0.22, 0.765))

    # 5. Hanging Brass Veranda Lantern (suspended in left arch at x = -0.82, y = 1.12, z = 2.05)
    lx, ly, lz = -0.82, 1.12, 2.02
    _cyl("Set_Lantern_Chain", (lx, ly, lz + 0.55), 0.008, 0.95, col, m_brass, segs=8)
    _cyl("Set_Lantern_Cap", (lx, ly, lz + 0.12), 0.09, 0.04, col, m_brass, segs=14)
    _cyl("Set_Lantern_Base", (lx, ly, lz - 0.12), 0.085, 0.04, col, m_brass, segs=14)
    bm_lg = bmesh.new()
    bmesh.ops.create_uvsphere(bm_lg, u_segments=16, v_segments=12, radius=1.0)
    for v in bm_lg.verts:
        v.co = (v.co.x * 0.055, v.co.y * 0.055, v.co.z * 0.085)
    l_glow = spec.new_object("Set_Lantern_Flame", bm_lg, col, m_flame)
    l_glow.location = Vector((lx, ly, lz))

    # 6. Lush 3D Monsoon Banana Palms & Courtyard Foliage framing right/back edge
    for p_idx, (bx, by) in enumerate(((2.9, 1.6), (3.1, 2.6), (-3.8, 1.8))):
        _cyl(f"Set_BananaTrunk_{p_idx}", (bx, by, 1.15), 0.11, 2.3, col, m_leaf, segs=12)
        for f_idx in range(6):
            ang = math.radians(f_idx * 60.0 + p_idx * 25.0)
            pts = [
                (bx, by, 2.25),
                (bx + math.cos(ang) * 0.55, by + math.sin(ang) * 0.55, 2.55),
                (bx + math.cos(ang) * 1.15, by + math.sin(ang) * 1.15, 2.28),
                (bx + math.cos(ang) * 1.48, by + math.sin(ang) * 1.48, 1.85),
            ]
            spec.loft_tube(f"Set_BananaFrond_{p_idx}_{f_idx}", pts, [(0.05, 0.015), (0.16, 0.016), (0.18, 0.014), (0.04, 0.010)], col, m_leaf, sides=8)


def _setup_compositor_bloom(scene):
    """Enable Blender 5.3 Compositor with subtle Filmic Fog Glow Glare on lantern & diya!"""
    try:
        scene.use_nodes = True
        nt = scene.node_tree
        if nt is None:
            return
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.glare_type = "FOG_GLOW"
        glare.quality = "HIGH"
        glare.threshold = 1.15
        glare.size = 7
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception as e:
        print("Compositor setup skipped:", e)


def main():
    SET_BLEND.parent.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cin._configure_render(scene, FRAMES)
    try:
        scene.eevee.taa_render_samples = 24
        scene.eevee.use_raytracing = True
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.view_settings.exposure = 0.08
    except Exception:
        pass

    # Moody Monsoon Twilight Sky World
    world = bpy.data.worlds.new("World_Monsoon_3DSet")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.05, 0.09, 0.18, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    set_col = bpy.data.collections.new("Bengal_Courtyard_3D_Set")
    scene.collection.children.link(set_col)
    build_bengal_courtyard_set(set_col)

    # Save the clean reusable 3D Environment Library .blend + GLB BEFORE appending characters!
    bpy.ops.wm.save_as_mainfile(filepath=str(SET_BLEND))
    for o in bpy.data.objects:
        o.select_set(o.type == "MESH" and o.name.startswith("Set_"))
    bpy.ops.export_scene.gltf(filepath=str(SET_GLB), export_format="GLB", use_selection=True, export_apply=True)
    print("Saved reusable 3D Bengal Courtyard Set:", SET_BLEND, "GLB:", SET_GLB.stat().st_size)

    # Append our TV-Grade Rigged Lip-Syncing Charubala Devi & Pagol Mystic directly into the TRUE 3D set!
    with bpy.data.libraries.load(str(RIGS_BLEND), link=False) as (data_from, data_to):
        data_to.collections = ["Charu_Pagol_TV_Rigs"]
    for c in data_to.collections:
        if c:
            scene.collection.children.link(c)

    # Add 3D slanted monsoon rain falling across the real 3D courtyard!
    fx_col = bpy.data.collections.new("Monsoon_FX")
    scene.collection.children.link(fx_col)
    sc03._add_3d_rain(fx_col, 70, (-2.6, 2.8), (-1.4, 2.2), (0.0, 3.0), FRAMES, seed=404)

    # Real 3D Practical Lights:
    # 1. Hanging Veranda Brass Lantern (warm golden key casting real shadows across courtyard!)
    ld_lan = bpy.data.lights.new("Light_Veranda_Lantern_3D", "POINT")
    ld_lan.color = (1.0, 0.68, 0.28)
    ld_lan.energy = 140.0
    ld_lan.shadow_soft_size = 0.22
    lo_lan = bpy.data.objects.new("Light_Veranda_Lantern_3D", ld_lan)
    lo_lan.location = (-0.82, 1.05, 1.98)
    fx_col.objects.link(lo_lan)

    # 2. Tulsi Mancha Diya Glow (warm orange bounce on right side!)
    ld_diya = bpy.data.lights.new("Light_Tulsi_Diya_3D", "POINT")
    ld_diya.color = (1.0, 0.60, 0.18)
    ld_diya.energy = 42.0
    ld_diya.shadow_soft_size = 0.14
    lo_diya = bpy.data.objects.new("Light_Tulsi_Diya_3D", ld_diya)
    lo_diya.location = (1.47, 0.50, 0.82)
    fx_col.objects.link(lo_diya)

    # 3. Cool Monsoon Moonlight Sun (blue-silver rim light & real ground shadows!)
    ld_moon = bpy.data.lights.new("Light_Monsoon_Moon_3D", "SUN")
    ld_moon.color = (0.58, 0.76, 1.0)
    ld_moon.energy = 1.9
    lo_moon = bpy.data.objects.new("Light_Monsoon_Moon_3D", ld_moon)
    lo_moon.rotation_euler = (math.radians(42.0), math.radians(-16.0), math.radians(-38.0))
    fx_col.objects.link(lo_moon)

    # 4. Soft Front Courtyard Bounce so faces read clearly in close-up & wide
    ld_fill = bpy.data.lights.new("Light_Courtyard_Bounce", "AREA")
    ld_fill.color = (0.94, 0.85, 0.74)
    ld_fill.energy = 28.0
    ld_fill.size = 2.4
    lo_fill = bpy.data.objects.new("Light_Courtyard_Bounce", ld_fill)
    lo_fill.location = (-0.1, -2.4, 1.55)
    lo_fill.rotation_euler = (Vector((0.0, 0.2, 1.2)) - lo_fill.location).to_track_quat("-Z", "Y").to_euler()
    fx_col.objects.link(lo_fill)

    _setup_compositor_bloom(scene)

    # True 3D Parallax Sweeping Camera (Arcing from Left-Front to Right-Front, revealing 3D Arches, Wet Puddles & Tulsi!)
    cd = bpy.data.cameras.new("Cam_3DSet_Parallax")
    cd.lens = 38.0
    cd.dof.use_dof = True
    cd.dof.focus_distance = 3.1
    cd.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new("Cam_3DSet_Parallax", cd)
    fx_col.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (-1.45, -2.85, 1.42), (0.05, 0.35, 1.12)),
        (144, (0.00, -2.65, 1.32), (0.05, 0.35, 1.14)),
        (FRAMES, (1.35, -2.45, 1.38), (0.00, 0.35, 1.16)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_TV_Step2_Courtyard.blend"))

    # Render mid-orbit still + full 288-frame true-3D parallax GPU MP4
    cin._render_still_and_mp4(scene, 144, OUT_DIR / "set3d_wide_preview.png", OUT_DIR / "ep01_tv_step2_3dset.mp4")

    # Also render a second angle still (frame 260) showing the 3D veranda arches + wet puddles + Tulsi parallax!
    scene.frame_set(260)
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT_DIR / "set3d_angle2_preview.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
