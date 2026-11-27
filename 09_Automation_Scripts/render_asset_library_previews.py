"""Render clean studio preview thumbnails for all .blend files in 01_3D_Models/Asset_Library/.

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/render_asset_library_previews.py
"""

import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "01_3D_Models" / "Asset_Library"
OUT = ROOT / "06_Render_Outputs" / "Previews"

TARGETS = (
    (LIB / "Environments" / "Rural_Village_Set" / "RuralVillageSet.blend", "asset_rural_village_set.png"),
    (LIB / "Environments" / "Rural_Village_Set" / "RuralVillageSetDemo.blend", "asset_rural_village_demo.png"),
    (LIB / "Foliage" / "Howea_Forsteriana_Palm" / "Blender" / "Hoewa_Forsteriana_BLEND" / "hoewa_Forsteriana.blend", "asset_howea_palm.png"),
)


def _scene_bounds():
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    found = False
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        for corner in obj.bound_box:
            w = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, w.x)
            mins.y = min(mins.y, w.y)
            mins.z = min(mins.z, w.z)
            maxs.x = max(maxs.x, w.x)
            maxs.y = max(maxs.y, w.y)
            maxs.z = max(maxs.z, w.z)
            found = True
    if not found:
        return Vector((0, 0, 0)), 2.0
    center = (mins + maxs) * 0.5
    radius = max((maxs - mins).length * 0.5, 0.5)
    return center, radius


def _render_one(blend_path, out_name):
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        pass
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_file_extension = True

    # Auto-relink any textures inside the asset's folder or Textures/ subfolder
    tex_dir = blend_path.parent / "Textures"
    if tex_dir.exists():
        try:
            bpy.ops.file.find_missing_files(directory=str(tex_dir))
        except Exception:
            pass

    # Ensure warm daylight world
    world = scene.world or bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value = (0.86, 0.90, 0.95, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    center, radius = _scene_bounds()

    # Add a clean sun light if scene has no bright light
    sun_data = bpy.data.lights.new("PreviewSun", "SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_obj = bpy.data.objects.new("PreviewSun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(12), math.radians(32))

    # Frame entire asset cleanly at 3/4 elevated angle
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 42.0
    cam_data.clip_end = max(500.0, radius * 20.0)
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)

    dist = radius * 2.15
    cam_pos = center + Vector((dist * 0.65, -dist * 0.85, dist * 0.48))
    cam_obj.location = cam_pos
    direction = center - cam_pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    OUT.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(OUT / out_name)
    bpy.ops.render.render(write_still=True)
    print("rendered asset preview:", scene.render.filepath)


def main():
    for path, name in TARGETS:
        if path.exists():
            _render_one(path, name)


if __name__ == "__main__":
    main()
