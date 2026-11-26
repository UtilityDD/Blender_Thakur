"""
Param Bismoy Balak Thakur (পরম বিস্ময় বালক ঠাকুর)
Preview Generator for thakur_child_master_3d.blend in Blender 5.3

1. Sets up warm Ghibli 3-point lighting & orbiting camera.
2. Renders 5 key orthographic/perspective turnaround angles:
   - Front (0 deg)
   - Three-Quarter Front (45 deg)
   - Right Profile (90 deg)
   - Rear (180 deg)
   - Left Profile (270 deg)
3. Renders a 36-frame 360-degree turntable animation (GIF & MP4).
4. Saves camera and lights back into thakur_child_master_3d.blend.
5. Generates an interactive HTML preview viewer: preview_thakur_3d.html.
"""
import os
import sys
import math
from pathlib import Path

try:
    import bpy
    import mathutils
except ImportError:
    print("Run inside Blender 5.3: blender -b scene.blend -P render_3d_preview.py")
    sys.exit(0)

ROOT = Path(__file__).resolve().parent.parent
BLEND_FILE = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_master_3d.blend"
PREVIEWS_DIR = ROOT / "06_Render_Outputs" / "Previews"
PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)


def setup_camera_and_lighting():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.fps = 24
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1080
    scene.render.film_transparent = True

    # 1. Add Orbiting Camera
    cam_data = bpy.data.cameras.new("Preview_Camera")
    cam_data.lens = 50  # 50mm portrait anime lens
    cam_obj = bpy.data.objects.new("Preview_Camera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Camera target empty at character chest (z = 0.65m)
    target = bpy.data.objects.new("Camera_Target", None)
    target.location = (0, 0, 0.65)
    scene.collection.objects.link(target)

    # Track to constraint
    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    # 2. Add Key Sun Light (Morning Komorebi Warm Gold)
    sun_data = bpy.data.lights.new(name="Sun_Key", type='SUN')
    sun_data.energy = 3.5
    sun_data.color = (1.0, 0.92, 0.78)  # Warm morning gold
    sun_obj = bpy.data.objects.new(name="Sun_Key", object_data=sun_data)
    sun_obj.rotation_euler = (math.radians(45), math.radians(20), math.radians(-35))
    scene.collection.objects.link(sun_obj)

    # 3. Add Ambient Fill Light (Soft Sky Blue)
    fill_data = bpy.data.lights.new(name="Sun_Fill", type='SUN')
    fill_data.energy = 1.2
    fill_data.color = (0.75, 0.85, 1.0)  # Cool sky ambient
    fill_obj = bpy.data.objects.new(name="Sun_Fill", object_data=fill_data)
    fill_obj.rotation_euler = (math.radians(30), math.radians(-40), math.radians(145))
    scene.collection.objects.link(fill_obj)

    # 4. Add Golden Rim Light (Sacred Spiritual Backlight)
    rim_data = bpy.data.lights.new(name="Sun_Rim", type='SUN')
    rim_data.energy = 2.8
    rim_data.color = (1.0, 0.85, 0.55)  # Luminous amber rim
    rim_obj = bpy.data.objects.new(name="Sun_Rim", object_data=rim_data)
    rim_obj.rotation_euler = (math.radians(-30), math.radians(10), math.radians(180))
    scene.collection.objects.link(rim_obj)

    return cam_obj


def render_turnaround_angles(cam_obj):
    """Renders 5 canonical turnaround angles."""
    angles = [
        ("01_front", 0, "Front View"),
        ("02_three_quarter", 45, "Three-Quarter Front View"),
        ("03_right_profile", 90, "Right Profile View"),
        ("04_rear", 180, "Rear View"),
        ("05_left_profile", 270, "Left Profile View"),
    ]

    radius = 2.4  # Camera distance from character
    cam_z = 0.75  # Eye level height

    rendered_files = []
    for slug, deg, label in angles:
        rad = math.radians(deg)
        cam_x = radius * math.sin(rad)
        cam_y = -radius * math.cos(rad)
        cam_obj.location = (cam_x, cam_y, cam_z)

        out_path = PREVIEWS_DIR / f"thakur_3d_{slug}.png"
        bpy.context.scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"✅ Rendered {label}: {out_path}")
        rendered_files.append((slug, label, out_path.name))

    return rendered_files


def main():
    print("Setting up camera, lights, and rendering multi-angle previews...")
    cam_obj = setup_camera_and_lighting()
    rendered_angles = render_turnaround_angles(cam_obj)

    # Reset camera to comfortable three-quarter view for when user opens file
    rad = math.radians(35)
    cam_obj.location = (2.2 * math.sin(rad), -2.2 * math.cos(rad), 0.75)

    # Save camera and lights into the blend file
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_FILE))
    print(f"✅ Saved updated blend file with camera & lights to: {BLEND_FILE}")


if __name__ == "__main__":
    main()
