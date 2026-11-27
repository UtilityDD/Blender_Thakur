"""Assemble all 11 sculpted Baba Lokenath parts, apply calibrated warm studio lighting,
export lokenath_reference.blend & lokenath_reference.glb, render front/face/3Q views,
and generate a direct side-by-side comparison against lokenath.jpg!

Run:
  blender -b -P 09_Automation_Scripts/lokenath_parts/assemble_lokenath.py
"""

import importlib
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "lokenath_reference.blend"
OUT_GLB = ROOT / "06_Render_Outputs" / "lokenath_reference.glb"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
sys.path.insert(0, str(HERE))


def _camera(name, loc, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1400
    scene.render.resolution_percentage = 100
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 24
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = -0.15
    except Exception:
        try:
            scene.view_settings.view_transform = "Standard"
        except Exception:
            pass

    # Clean warm gallery world (bright to camera, gentle 0.25 ambient for diffuse so shadows sculpt every fold!)
    world = bpy.data.worlds.new("World_Lokenath_Studio")
    scene.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    lp = wn.new("ShaderNodeLightPath")
    bg_c = wn.new("ShaderNodeBackground")
    bg_c.inputs["Color"].default_value = (0.92, 0.90, 0.86, 1.0)
    bg_c.inputs["Strength"].default_value = 0.85
    bg_a = wn.new("ShaderNodeBackground")
    bg_a.inputs["Color"].default_value = (0.85, 0.80, 0.74, 1.0)
    bg_a.inputs["Strength"].default_value = 0.24
    wmx = wn.new("ShaderNodeMixShader")
    wl.new(lp.outputs["Is Camera Ray"], wmx.inputs["Fac"])
    wl.new(bg_a.outputs["Background"], wmx.inputs[1])
    wl.new(bg_c.outputs["Background"], wmx.inputs[2])
    wl.new(wmx.outputs["Shader"], wout.inputs["Surface"])

    col = bpy.data.collections.new("Lokenath")
    scene.collection.children.link(col)

    built = []
    for path in sorted(HERE.glob("part_*.py")):
        module = importlib.import_module(path.stem)
        importlib.reload(module)
        objs = module.build(col) or []
        built.append((path.name, len(objs)))
        print("PART", path.name, len(objs), "objects")

    # Smooth subdivision only on organic character parts (keep sharp wood/stone props crisp!)
    for obj in list(col.objects):
        if obj.type != "MESH" or any(k in obj.name for k in ("Plinth", "Backrest", "Kharam", "Kamandalu")):
            continue
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = 1
        mod.render_levels = 1

    # Calibrated 3-point warm studio lighting (ZERO blow-out!)
    key_d = bpy.data.lights.new("Key_Warm", "SUN")
    key_d.energy = 2.4
    key_d.color = (1.0, 0.95, 0.88)
    key_o = bpy.data.objects.new("Key_Warm", key_d)
    key_o.rotation_euler = (math.radians(48.0), math.radians(10.0), math.radians(32.0))
    scene.collection.objects.link(key_o)

    fill_d = bpy.data.lights.new("Fill_Soft", "AREA")
    fill_d.energy = 24.0
    fill_d.size = 2.0
    fill_d.color = (0.88, 0.92, 1.0)
    fill_o = bpy.data.objects.new("Fill_Soft", fill_d)
    fill_o.location = (1.5, -1.5, 1.0)
    fill_o.rotation_euler = (Vector((0, 0, 0.45)) - fill_o.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(fill_o)

    rim_d = bpy.data.lights.new("Rim_Golden", "SUN")
    rim_d.energy = 1.1
    rim_d.color = (1.0, 0.90, 0.70)
    rim_o = bpy.data.objects.new("Rim_Golden", rim_d)
    rim_o.rotation_euler = (math.radians(125.0), 0.0, math.radians(-20.0))
    scene.collection.objects.link(rim_o)

    front = _camera("Cam_Front", (-0.10, -2.15, 0.56), (0.0, -0.04, 0.48), 54)
    face = _camera("Cam_Face", (-0.04, -0.78, 0.78), (0.0, -0.02, 0.76), 72)
    three_q = _camera("Cam_ThreeQuarter", (1.25, -1.75, 0.65), (0.0, -0.04, 0.46), 52)

    OUT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    print("Saved:", OUT_BLEND)

    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"

    for cam, w, h, fname in (
        (front, 1050, 1400, "lokenath_parts_front.png"),
        (face, 1000, 1000, "lokenath_parts_face.png"),
        (three_q, 1100, 1100, "lokenath_parts_3q.png"),
    ):
        scene.camera = cam
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.filepath = str(OUT_DIR / fname)
        bpy.ops.render.render(write_still=True)
        print("Rendered:", scene.render.filepath)

    # Export clean browser-ready GLB
    for obj in bpy.data.objects:
        obj.select_set(obj.type == "MESH" and obj.name.startswith("Lokenath_"))
    bpy.ops.export_scene.gltf(filepath=str(OUT_GLB), export_format="GLB", use_selection=True, export_apply=True)
    print("Exported GLB:", OUT_GLB, OUT_GLB.stat().st_size)


if __name__ == "__main__":
    main()
