"""Render a fast 12-second (288-frame @ 24 FPS, 1280x720) EEVEE Next MP4 preview
of THAKUR_SCENE_DEPARTURE_V001.blend (Act 1 Sit -> Act 2 Stand -> Act 3 Turn -> Act 4 Walk).
"""

from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
BLEND = ROOT / "05_Scene_Compositions" / "SC01_Courtyard_Departure" / "THAKUR_SCENE_DEPARTURE_V001.blend"
OUT_MP4 = ROOT / "06_Render_Outputs" / "1080p_MP4" / "THAKUR_3D_DEPARTURE_PREVIEW.mp4"


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 288
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16

    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = str(OUT_MP4)
    bpy.ops.render.render(animation=True)
    print("Rendered 3D Departure preview:", OUT_MP4)


if __name__ == "__main__":
    main()
