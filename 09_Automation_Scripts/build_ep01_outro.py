"""Episode 1 — Closing Sequential Outro (99_closing_sequential_outro, Pure 3D Blender Pipeline).

Builds:
  - EP01_Outro_Sunrise.blend
  - 06_Render_Outputs/ep01_outro_lotus.glb (3D Sculpted Blooming Sacred Pink-Gold Lotus)
  - outro_preview.png + ep01_outro_sunrise.mp4 (288 frames = 12.0s @ 24 FPS, looped/trimmed smoothly to 31.2s)
    Featuring a sculpted 3D blooming sacred pink-gold lotus floating on gently rippling reflections
    in front of the golden sunrise lotus pond (`plate_99_sunrise_lotus.jpg`), surrounded by 3D
    rising golden divine light motes and a slow majestic 3D camera push-in.

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_outro.py
"""

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "lokenath_parts"))
import build_ep01_cinematic_3d as cin
import spec

ROOT = SCRIPTS.parent
PLATES = Path(
    r"C:\Dipankar\Balak_Thakur_AI_Studio\04_Series_Param_Bismoy\03_Episodes"
    r"\Season_01_Ujanchar_Leela\Episode_01_Prophecies_and_Ancestral_Home\03_Visual_Assets\Plates"
)
PLATE_SUNRISE = PLATES / "plate_99_sunrise_lotus.jpg"

OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Outro"
GLB_OUT = ROOT / "06_Render_Outputs" / "ep01_outro_lotus.glb"
FRAMES = 288


def _make_petal(name, length, width, thickness, curl, col, mat, parent):
    bm = bmesh.new()
    segs_u, segs_v = 10, 14
    grid = []
    for iv in range(segs_v + 1):
        v = iv / float(segs_v)
        # Tapered lotus petal profile
        w = width * math.sin(v * math.pi) ** 0.78
        y = v * length
        z_arch = math.sin(v * math.pi * 0.85) * curl
        row = []
        for iu in range(segs_u + 1):
            u = (iu / float(segs_u)) * 2.0 - 1.0
            x = u * w
            cup = (u * u) * width * 0.28
            row.append(bm.verts.new((x, y, z_arch + cup)))
        grid.append(row)
    for iv in range(segs_v):
        for iu in range(segs_u):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    ob = spec.new_object(name, bm, col, mat)
    ob.parent = parent
    return ob


def _build_3d_lotus(col, frame_end):
    """Sculpted multi-tiered 3D blooming sacred lotus with golden glowing stamen core & lily pads."""
    m_petal_out = spec.material("M_Lotus_Outer", spec._srgb(0.95, 0.44, 0.56), roughness=0.38, ao_dark=0.58)
    m_petal_in = spec.material("M_Lotus_Inner", spec._srgb(1.00, 0.72, 0.76), roughness=0.34, ao_dark=0.65)
    m_pad = spec.material("M_Lotus_Pad", spec._srgb(0.24, 0.48, 0.20), roughness=0.48, ao_dark=0.50)

    m_core = bpy.data.materials.new("M_Lotus_GoldCore")
    m_core.use_nodes = True
    nt = m_core.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.84, 0.28, 1.0)
    em.inputs["Strength"].default_value = 3.2
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    root = bpy.data.objects.new("Sacred_Lotus_3D", None)
    col.objects.link(root)
    root.location = Vector((0.0, -0.35, -0.44))

    # Glowing golden stamen center nestled inside the lotus petals
    bm_c = bmesh.new()
    bmesh.ops.create_uvsphere(bm_c, u_segments=24, v_segments=16, radius=0.068)
    for v in bm_c.verts:
        v.co.z = v.co.z * 0.55 + 0.095
    core = spec.new_object("Lotus_GoldCore", bm_c, col, m_core)
    core.parent = root

    # 3 concentric blooming petal tiers cupped gracefully upward around the golden core
    tiers = (
        ("Inner", 8, 0.21, 0.068, 0.14, 62.0, 0.0, m_petal_in),
        ("Mid", 10, 0.26, 0.082, 0.11, 42.0, 18.0, m_petal_in),
        ("Outer", 12, 0.30, 0.092, 0.08, 24.0, 9.0, m_petal_out),
    )
    for tname, count, length, width, curl, pitch_deg, phase_deg, mat in tiers:
        for i in range(count):
            ang = math.radians(phase_deg + 360.0 * i / count)
            p = _make_petal(f"Lotus_Petal_{tname}_{i}", length, width, 0.01, curl, col, mat, root)
            p.rotation_euler = (math.radians(pitch_deg), 0.0, ang)

    # 3 floating emerald lily pads around the lotus
    for idx, (lx, ly, rad) in enumerate(((-0.46, 0.06, 0.22), (0.48, -0.02, 0.20), (-0.18, 0.32, 0.17))):
        bm_p = bmesh.new()
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=28, radius1=rad, radius2=rad * 0.96, depth=0.012)
        pad = spec.new_object(f"Lotus_Pad_{idx}", bm_p, col, m_pad)
        pad.location = Vector((lx, ly, -0.012))
        pad.parent = root

    # Gentle sacred rotation & floating bob
    for f in range(1, frame_end + 1, 24):
        t = (f - 1) / float(frame_end - 1)
        root.location = Vector((0.0, -0.35, -0.44 + 0.016 * math.sin(t * math.tau)))
        root.rotation_euler = (math.radians(4.0), 0.0, math.radians(18.0 * t))
        root.keyframe_insert(data_path="location", frame=f)
        root.keyframe_insert(data_path="rotation_euler", frame=f)
    return root


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cin._configure_render(scene, FRAMES)
    try:
        scene.eevee.taa_render_samples = 16
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.04
    except Exception:
        pass

    world = bpy.data.worlds.new("World_Sunrise_Outro")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (1.0, 0.85, 0.56, 1.0)
    bg.inputs["Strength"].default_value = 0.32
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    col = bpy.data.collections.new("EP01_Outro_Sacred")
    scene.collection.children.link(col)

    cam_y0 = -3.40
    cin._make_backdrop_card("Outro_Sunrise_BG", PLATE_SUNRISE, cam_y0, y_pos=0.90, width_at_y0=3.45, aspect=16.0 / 9.0, strength=0.96, z_center=0.05)

    _build_3d_lotus(col, FRAMES)
    cin._add_glowing_motes("SacredDawnMote", 32, (1.0, 0.90, 0.52), 3.0, (-1.4, 1.4), (-1.2, 0.5), (-0.5, 0.9), FRAMES, seed=991, rise=0.28)

    # Golden sunrise backlight + soft front lotus rim
    ld_sun = bpy.data.lights.new("Light_Sunrise_Key", "SUN")
    ld_sun.color = (1.0, 0.86, 0.56)
    ld_sun.energy = 2.8
    lo_sun = bpy.data.objects.new("Light_Sunrise_Key", ld_sun)
    lo_sun.rotation_euler = (math.radians(62.0), math.radians(8.0), math.radians(15.0))
    col.objects.link(lo_sun)

    ld_glow = bpy.data.lights.new("Light_Lotus_Aura", "POINT")
    ld_glow.color = (1.0, 0.84, 0.42)
    ld_glow.energy = 28.0
    lo_glow = bpy.data.objects.new("Light_Lotus_Aura", ld_glow)
    lo_glow.location = (0.0, -0.55, -0.10)
    col.objects.link(lo_glow)

    cd = bpy.data.cameras.new("Cam_Outro_Sacred")
    cd.lens = 48.0
    cam = bpy.data.objects.new("Cam_Outro_Sacred", cd)
    col.objects.link(cam)
    scene.camera = cam

    for f, loc, tgt in (
        (1, (0.0, cam_y0, -0.02), (0.0, 0.0, -0.10)),
        (144, (0.0, cam_y0 + 0.24, -0.04), (0.0, 0.0, -0.12)),
        (FRAMES, (0.0, cam_y0 + 0.48, -0.06), (0.0, 0.0, -0.14)),
    ):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "EP01_Outro_Sunrise.blend"))
    cin._render_still_and_mp4(scene, 144, OUT_DIR / "outro_preview.png", OUT_DIR / "ep01_outro_sunrise.mp4")

    for obj in bpy.data.objects:
        obj.select_set(obj.type == "MESH" and obj.name.startswith("Lotus_"))
    bpy.ops.export_scene.gltf(filepath=str(GLB_OUT), export_format="GLB", use_selection=True, export_apply=True)
    print("Exported Outro GLB:", GLB_OUT, GLB_OUT.stat().st_size)


if __name__ == "__main__":
    main()
