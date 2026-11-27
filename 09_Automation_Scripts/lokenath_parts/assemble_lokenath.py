"""Assemble every Lokenath part cage, subdivide, and render a front and a face.

Run:
  blender -b -P 09_Automation_Scripts/lokenath_parts/assemble_lokenath.py
"""

import importlib
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "lokenath_reference.blend"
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
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    for node in world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Color"].default_value = (0.78, 0.76, 0.72, 1.0)
            node.inputs["Strength"].default_value = 0.9

    col = bpy.data.collections.new("Lokenath")
    scene.collection.children.link(col)

    built = []
    for path in sorted(HERE.glob("part_*.py")):
        module = importlib.import_module(path.stem)
        objs = module.build(col) or []
        built.append((path.name, [o.name for o in objs]))
        print("PART", path.name, [o.name for o in objs])

    for obj in list(col.objects):
        if obj.type != "MESH":
            continue
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = 2
        mod.render_levels = 2

    key = bpy.data.lights.new("Key", "AREA")
    key.energy = 180
    key.size = 1.4
    key_ob = bpy.data.objects.new("Key", key)
    key_ob.location = (-0.8, -1.6, 1.4)
    scene.collection.objects.link(key_ob)
    fill = bpy.data.lights.new("Fill", "AREA")
    fill.energy = 60
    fill.size = 1.6
    fill_ob = bpy.data.objects.new("Fill", fill)
    fill_ob.location = (1.2, -1.2, 0.8)
    scene.collection.objects.link(fill_ob)

    front = _camera("Cam_Front", (0.0, -2.4, 0.55), (0.0, 0.0, 0.42), 48)
    face = _camera("Cam_Face", (0.05, -0.85, 0.80), (0.0, 0.0, 0.78), 62)

    OUT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    scene.render.image_settings.file_format = "PNG"
    scene.camera = front
    scene.render.filepath = str(OUT_DIR / "lokenath_parts_front.png")
    bpy.ops.render.render(write_still=True)
    scene.camera = face
    scene.render.filepath = str(OUT_DIR / "lokenath_parts_face.png")
    bpy.ops.render.render(write_still=True)
    print("BUILT", built)


if __name__ == "__main__":
    main()
