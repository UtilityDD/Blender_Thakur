"""Episode 1 — Scene 1: Baradi Tapoban Ashram (1919) — Baba Lokenath & Jogesh Chowdhury.

Pure 3D Blender scene using:
  - Our upgraded 11-part sculpted 3D Baba Lokenath (lokenath_reference.blend)
  - A matching sculpted 3D Jogesh Chowdhury (traditional Bengali cream kurta, uttoriyo,
    dhoti, sculpted head/hair/face, and hands reverently holding the folded Gerua Bastra)
  - Full-frame Baradi Ashram Dhuni veranda staging with animated flickering 3D firelight,
    cool indigo moonlight rim, grounded contact shadows, and rising 3D fire embers
  - 3 cinematic 3D cameras: Wide Two-Shot, Baba Lokenath Medium Close-Up, Jogesh Awe Close-Up

Outputs:
  - 05_Scene_Compositions/EP01_Blender_Clip/EP01_Cin_Lokenath_Jogesh.blend
  - 05_Scene_Compositions/EP01_Blender_Clip/cin_lokenath_jogesh_preview.png
  - 05_Scene_Compositions/EP01_Blender_Clip/ep01_lokenath_cu.png
  - 05_Scene_Compositions/EP01_Blender_Clip/ep01_jogesh_cu.png
  - 06_Render_Outputs/ep01_lokenath_jogesh.glb

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_lokenath_jogesh.py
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
PLATE_DHUNI = PLATES / "plate_1b1_ashram_dhuni.jpg"
LOKENATH_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "lokenath_reference.blend"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
BLEND_OUT = OUT_DIR / "EP01_Cin_Lokenath_Jogesh.blend"
GLB_OUT = ROOT / "06_Render_Outputs" / "ep01_lokenath_jogesh.glb"

FPS = 24
FRAME_END = 240


def _sphere(name, center, radii, col, mat, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for v in bm.verts:
        v.co = (cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz)
    o = spec.new_object(name, bm, col, mat)
    if parent:
        o.parent = parent
    return o


def _place_lokenath_from_reference(col):
    """Append our upgraded 11-part sculpted 3D Baba Lokenath (excluding the studio plinth)."""
    if not LOKENATH_BLEND.exists():
        raise FileNotFoundError(LOKENATH_BLEND)

    with bpy.data.libraries.load(str(LOKENATH_BLEND), link=False) as (df, dt):
        dt.objects = [n for n in df.objects if n.startswith("Lokenath_") and "Plinth" not in n]

    root = bpy.data.objects.new("Baba_Lokenath_Root", None)
    col.objects.link(root)
    root.location = Vector((-0.40, 0.08, -0.055))
    root.rotation_euler = (0.0, 0.0, math.radians(22.0))
    root.scale = Vector((0.92, 0.92, 0.92))

    head_parts = []
    for obj in dt.objects:
        if obj is None:
            continue
        col.objects.link(obj)
        obj.parent = root
        if any(k in obj.name for k in ("Head", "Eye", "Lid", "Lash", "Brow", "Nose", "Lip", "Hair", "Jata", "Beard", "Mustache", "Ear", "Tilak")):
            head_parts.append(obj)

    # Gentle living meditative breathing & speaking cadence on Baba Lokenath
    for f in range(1, FRAME_END + 1, 24):
        t = (f - 1) / float(FRAME_END - 1)
        breath = math.sin(t * math.tau * 2.0)
        root.scale = Vector((0.92, 0.92, 0.92 * (1.0 + 0.008 * breath)))
        root.keyframe_insert(data_path="scale", frame=f)
    return root


def _build_sculpted_jogesh(col):
    """Build a matching sculpted 3D Jogesh Chowdhury (traditional Bengali cream-white kurta,
    folded shoulder uttoriyo, crossed-leg dhoti, sculpted face & dark side-parted hair,
    hands reverently cradling the sacred folded Gerua Bastra).
    """
    m_skin = spec.material("M_Jogesh_Skin", spec._srgb(0.82, 0.60, 0.44), roughness=0.58, bump_scale=48.0, bump_str=0.02, ao_dark=0.54)
    m_kurta = spec.material("M_Jogesh_Kurta", spec._srgb(0.92, 0.87, 0.76), roughness=0.78, bump_scale=64.0, bump_str=0.04, ao_dark=0.48)
    m_dhoti = spec.material("M_Jogesh_Dhoti", spec._srgb(0.88, 0.82, 0.70), roughness=0.80, bump_scale=64.0, bump_str=0.04, ao_dark=0.46)
    m_hair = spec.material("M_Jogesh_Hair", spec._srgb(0.11, 0.08, 0.06), roughness=0.62, ao_dark=0.45)
    m_sclera = spec.material("M_Lokenath_Sclera", spec.SCLERA, roughness=0.18, ao_dark=0.72)
    m_iris = spec.material("M_Lokenath_Iris", spec.IRIS, roughness=0.15, ao_dark=0.80)
    m_pupil = spec.material("M_Lokenath_Pupil", spec.PUPIL, roughness=0.10, ao_dark=0.90)
    m_lips = spec.material("M_Lokenath_Lips", spec.LIPS, roughness=0.52, ao_dark=0.58)
    m_gerua = spec.material("M_Sacred_Gerua_Folded", spec._srgb(0.92, 0.48, 0.14), roughness=0.74, bump_scale=72.0, bump_str=0.05, ao_dark=0.45)

    root = bpy.data.objects.new("Jogesh_Chowdhury_Root", None)
    col.objects.link(root)
    root.location = Vector((0.46, 0.08, 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(-36.0))
    root.scale = Vector((0.88, 0.88, 0.88))

    # 1. Crossed-leg seated dhoti base (sculpted thighs/knees)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        leg_pts = [
            (sign * 0.09, 0.01, 0.115),
            (sign * 0.21, -0.10, 0.095),
            (sign * 0.08, -0.19, 0.078),
            (-sign * 0.10, -0.17, 0.065),
        ]
        o = spec.loft_tube(f"Jogesh_Dhoti_Leg_{side}", leg_pts, [0.085, 0.074, 0.062, 0.048], col, m_dhoti, sides=20)
        o.parent = root

    # 2. Sculpted cream Bengali kurta torso with soft folds
    bm_t = bmesh.new()
    stations = (
        (0.11, 0.01, 0.172, 0.128),
        (0.24, 0.00, 0.162, 0.118),
        (0.38, -0.01, 0.168, 0.115),
        (0.50, -0.01, 0.192, 0.108),
        (0.56, 0.00, 0.165, 0.090),
        (0.59, 0.00, 0.072, 0.064),
    )
    sides = 32
    rings = []
    for z, yc, rx, ry in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ca, sa = math.cos(ang), math.sin(ang)
            fold = 0.006 * math.sin(ang * 5.0 + z * 12.0) * max(0.0, -sa)
            ring.append(bm_t.verts.new((ca * rx, yc + sa * (ry + fold), z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm_t.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    c0 = bm_t.verts.new((0.0, 0.01, 0.11))
    c1 = bm_t.verts.new((0.0, 0.0, 0.59))
    for i in range(sides):
        i2 = (i + 1) % sides
        bm_t.faces.new((c0, rings[0][i2], rings[0][i]))
        bm_t.faces.new((c1, rings[-1][i], rings[-1][i2]))
    torso = spec.new_object("Jogesh_Kurta_Torso", bm_t, col, m_kurta)
    torso.parent = root

    # Folded uttoriyo shawl draped neatly over both shoulders
    for side, sign in (("L", 1.0), ("R", -1.0)):
        s_pts = [
            (sign * 0.085, 0.055, 0.56),
            (sign * 0.095, -0.045, 0.56),
            (sign * 0.105, -0.108, 0.44),
            (sign * 0.115, -0.128, 0.28),
        ]
        o = spec.loft_tube(f"Jogesh_Uttoriyo_{side}", s_pts, [(0.036, 0.014)] * 4, col, m_kurta, sides=14)
        o.parent = root

    # 3. Neck, Sculpted Head, Hair, Eyes, Brows, Nose & Mouth (tucked seamlessly into jaw & collar!)
    neck = spec.loft_tube("Jogesh_Neck", [(0.0, 0.0, 0.55), (0.0, -0.008, 0.695)], [0.052, 0.046], col, m_skin, sides=20)
    neck.parent = root

    head_root = bpy.data.objects.new("Jogesh_Head_Pivot", None)
    col.objects.link(head_root)
    head_root.location = Vector((0.0, -0.012, 0.725))
    head_root.parent = root

    # Sculpted young man oval head
    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=40, v_segments=28, radius=1.0)
    for v in bm_h.verts:
        ux, uy, uz = v.co
        jaw = spec.smoothstep(0.05, -0.95, uz)
        x = ux * 0.078 * (1.0 - 0.22 * (jaw ** 1.3))
        y = uy * 0.090 * (1.0 - 0.08 * jaw)
        z = uz * 0.104
        v.co = (x, y, z)
    spec.new_object("Jogesh_Head", bm_h, col, m_skin).parent = head_root

    # Smooth side-parted dark Bengali hair cap
    bm_hr = bmesh.new()
    nu, nv = 40, 20
    apex = bm_hr.verts.new((0.0, 0.005, 0.114))
    h_rings = []
    for j in range(1, nv):
        vf = j / (nv - 1)
        ring = []
        for i in range(nu):
            th = (2.0 * math.pi * i / nu) - math.pi
            at = abs(th)
            phi_max = 0.68 + 0.76 * spec.smoothstep(0.45, 1.30, at) + 0.66 * spec.smoothstep(1.30, 2.35, at)
            phi = vf * phi_max
            sp, cp = math.sin(phi), math.cos(phi)
            ux, uy, uz = sp * math.sin(th), -sp * math.cos(th), cp
            tuck = spec.smoothstep(0.84, 1.0, vf)
            rb = 1.0 - 0.07 * tuck
            ring.append(bm_hr.verts.new((ux * 0.085 * rb, uy * 0.096 * rb + 0.004, uz * 0.112 * rb)))
        h_rings.append(ring)
    for i in range(nu):
        i2 = (i + 1) % nu
        bm_hr.faces.new((apex, h_rings[0][i], h_rings[0][i2]))
    for j in range(len(h_rings) - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            bm_hr.faces.new((h_rings[j][i], h_rings[j + 1][i], h_rings[j + 1][i2], h_rings[j][i2]))
    spec.new_object("Jogesh_Hair", bm_hr, col, m_hair).parent = head_root

    # Ears, Eyes (tucked cleanly into sockets), Brows, Nose & Reverent Mouth
    for side, sign in (("L", 1.0), ("R", -1.0)):
        _sphere(f"Jogesh_Ear_{side}", (sign * 0.077, 0.008, -0.005), (0.011, 0.018, 0.030), col, m_skin, head_root)
        cx, cy, cz = sign * 0.028, -0.075, 0.012
        _sphere(f"Jogesh_Eye_{side}_Sclera", (cx, cy, cz), (0.0115, 0.0095, 0.0095), col, m_sclera, head_root)
        _sphere(f"Jogesh_Eye_{side}_Iris", (cx - sign * 0.001, cy - 0.0068, cz), (0.0062, 0.0038, 0.0062), col, m_iris, head_root)
        _sphere(f"Jogesh_Eye_{side}_Pupil", (cx - sign * 0.001, cy - 0.0092, cz), (0.0032, 0.0018, 0.0032), col, m_pupil, head_root)
        br = spec.loft_tube(
            f"Jogesh_Brow_{side}",
            [(cx - sign * 0.015, cy - 0.006, cz + 0.016), (cx, cy - 0.009, cz + 0.019), (cx + sign * 0.015, cy - 0.004, cz + 0.014)],
            [0.0026, 0.0032, 0.0018], col, m_hair, sides=8,
        )
        br.parent = head_root

    spec.loft_tube("Jogesh_Nose", [(0.0, -0.084, 0.014), (0.0, -0.098, -0.012), (0.0, -0.095, -0.020)], [0.0065, 0.0082, 0.0068], col, m_skin, sides=12).parent = head_root
    spec.loft_tube("Jogesh_Mouth", [(-0.015, -0.083, -0.044), (0.0, -0.088, -0.046), (0.015, -0.083, -0.044)], [0.0028, 0.0040, 0.0028], col, m_lips, sides=10).parent = head_root

    # 4. Rounded kurta shoulders + sleeves extending reverently forward to cradle the folded Gerua Bastra!
    for side, sign in (("L", 1.0), ("R", -1.0)):
        _sphere(f"Jogesh_Shoulder_{side}", (sign * 0.175, -0.008, 0.515), (0.056, 0.056, 0.056), col, m_kurta, root)
        arm_pts = [
            (sign * 0.178, -0.010, 0.510),
            (sign * 0.195, -0.055, 0.405),
            (sign * 0.168, -0.145, 0.340),
            (sign * 0.112, -0.225, 0.335),
        ]
        spec.loft_tube(f"Jogesh_Arm_{side}", arm_pts, [0.048, 0.044, 0.039, 0.035], col, m_kurta, sides=16).parent = root
        _sphere(f"Jogesh_Hand_{side}", (sign * 0.092, -0.255, 0.335), (0.028, 0.038, 0.016), col, m_skin, root)

    # 5. Sculpted Folded Sacred Gerua Bastra (saffron cloth) cradled in Jogesh's hands!
    bm_g = bmesh.new()
    bmesh.ops.create_cube(bm_g, size=1.0)
    bmesh.ops.subdivide_edges(bm_g, edges=list(bm_g.edges), cuts=6, use_grid_fill=True)
    for v in bm_g.verts:
        x, y, z = v.co.x * 0.24, v.co.y * 0.105, v.co.z * 0.052
        # Soft pillowed cloth folds along the folded stack
        fold = 0.007 * math.sin(v.co.z * 16.0) + 0.005 * math.sin(v.co.x * 10.0)
        v.co = (x, -0.265 + y + fold, 0.365 + z + 0.006 * math.cos(v.co.x * 4.0))
    gerua = spec.new_object("Sacred_Gerua_Bastra", bm_g, col, m_gerua)
    gerua.parent = root

    # Gentle reverent head tilt & breathing
    for f in range(1, FRAME_END + 1, 24):
        t = (f - 1) / float(FRAME_END - 1)
        awe = math.sin(t * math.tau * 1.0)
        head_root.rotation_euler = (math.radians(3.0 + 3.0 * awe), 0.0, math.radians(-4.0 * awe))
        head_root.keyframe_insert(data_path="rotation_euler", frame=f)

    return root


def _make_cam(name, loc, tgt, lens, col):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    co = bpy.data.objects.new(name, cd)
    col.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
    return co


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = FRAME_END
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 20
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.05
    except Exception:
        pass

    # Subtle indigo night world (bright enough to read silhouettes, dark enough for rich firelight!)
    world = bpy.data.worlds.new("World_Baradi_Veranda")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.10, 0.14, 0.26, 1.0)
    bg.inputs["Strength"].default_value = 0.30
    wl.new(bg.outputs["Background"], wout.inputs["Surface"])

    col = bpy.data.collections.new("EP01_Baradi_Scene")
    scene.collection.children.link(col)

    # Full-frame Baradi Veranda backdrop (oversized generously so ZERO gray margin appears on any camera!)
    cam_y0 = -2.25
    cin._make_backdrop_card(
        "Cin_Baradi_Veranda",
        PLATE_DHUNI,
        cam_y0,
        y_pos=1.45,
        width_at_y0=2.55,
        aspect=16.0 / 9.0,
        strength=0.92,
        z_center=0.45,
    )

    _place_lokenath_from_reference(col)
    _build_sculpted_jogesh(col)

    # Soft grounded contact shadows on the woven veranda mats + floating 3D Dhuni fire embers
    cin._add_soft_ground_shadow("Shadow_Lokenath", loc=(-0.38, 0.04, 0.010), rx=0.38, ry=0.22, darkness=0.55)
    cin._add_soft_ground_shadow("Shadow_Jogesh", loc=(0.44, 0.04, 0.010), rx=0.30, ry=0.20, darkness=0.52)
    cin._add_glowing_motes("DhuniEmber", 24, (1.0, 0.68, 0.22), 3.4, (-0.10, 0.25), (-0.15, 0.35), (0.06, 0.55), FRAME_END, seed=1919, rise=0.45)

    # Animated flickering Dhuni Firelight + Veranda Brass Lantern + Cool Indigo Moonlight Rim
    ld_fire = bpy.data.lights.new("Light_Dhuni_Fire", "POINT")
    ld_fire.color = (1.0, 0.58, 0.20)
    ld_fire.energy = 115.0
    ld_fire.shadow_soft_size = 0.25
    lo_fire = bpy.data.objects.new("Light_Dhuni_Fire", ld_fire)
    lo_fire.location = (0.05, -0.35, 0.34)
    col.objects.link(lo_fire)
    for f in range(1, FRAME_END + 1, 12):
        ld_fire.energy = 105.0 + 26.0 * math.sin(f * 0.32) + 12.0 * math.cos(f * 0.71)
        ld_fire.keyframe_insert(data_path="energy", frame=f)

    ld_lant = bpy.data.lights.new("Light_Veranda_Lantern", "AREA")
    ld_lant.color = (1.0, 0.84, 0.52)
    ld_lant.energy = 26.0
    ld_lant.size = 1.2
    lo_lant = bpy.data.objects.new("Light_Veranda_Lantern", ld_lant)
    lo_lant.location = (0.18, -0.75, 1.45)
    lo_lant.rotation_euler = (Vector((0.0, 0.0, 0.45)) - lo_lant.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(lo_lant)

    ld_moon = bpy.data.lights.new("Light_Indigo_Moon", "SUN")
    ld_moon.color = (0.55, 0.72, 1.0)
    ld_moon.energy = 0.95
    lo_moon = bpy.data.objects.new("Light_Indigo_Moon", ld_moon)
    lo_moon.rotation_euler = (math.radians(125.0), 0.0, math.radians(-20.0))
    col.objects.link(lo_moon)

    # 3 Cinematic 3D Cameras
    c_wide = _make_cam("Cam_Wide_TwoShot", (0.02, -2.25, 0.56), (0.02, 0.06, 0.42), 42.0, col)
    c_lok = _make_cam("Cam_Lokenath_CU", (-0.18, -1.18, 0.62), (-0.36, 0.04, 0.56), 54.0, col)
    c_jog = _make_cam("Cam_Jogesh_CU", (0.16, -1.18, 0.58), (0.44, 0.04, 0.52), 54.0, col)

    # Subtle push-in on the wide shot
    for f, loc in ((1, (0.02, -2.28, 0.57)), (FRAME_END, (0.00, -2.02, 0.54))):
        c_wide.location = Vector(loc)
        c_wide.rotation_euler = (Vector((0.02, 0.06, 0.42)) - c_wide.location).to_track_quat("-Z", "Y").to_euler()
        c_wide.keyframe_insert(data_path="location", frame=f)
        c_wide.keyframe_insert(data_path="rotation_euler", frame=f)

    scene.camera = c_wide
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print("Saved master Baradi scene:", BLEND_OUT)

    # Render all 3 camera verification stills
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(72)
    for cam, fname in (
        (c_wide, "cin_lokenath_jogesh_preview.png"),
        (c_lok, "ep01_lokenath_cu.png"),
        (c_jog, "ep01_jogesh_cu.png"),
    ):
        scene.camera = cam
        scene.render.filepath = str(OUT_DIR / fname)
        bpy.ops.render.render(write_still=True)
        print("Rendered:", scene.render.filepath)

    # Export updated interactive 3D GLB (both Baba Lokenath & Jogesh with Sacred Gerua Bastra!)
    for obj in bpy.data.objects:
        keep = (
            obj.type == "MESH"
            and not obj.hide_render
            and obj.name.startswith(("Lokenath_", "Jogesh_", "Sacred_Gerua_"))
        )
        obj.select_set(keep)
    bpy.ops.export_scene.gltf(filepath=str(GLB_OUT), export_format="GLB", use_selection=True, export_apply=True)
    print("Exported GLB:", GLB_OUT, GLB_OUT.stat().st_size)


if __name__ == "__main__":
    main()
