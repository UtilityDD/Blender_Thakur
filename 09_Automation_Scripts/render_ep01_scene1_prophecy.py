"""Render the 3 cinematic cameras (Wide Two-Shot, Baba Lokenath CU, Jogesh CU) from
EP01_Cin_Lokenath_Jogesh.blend at 1920x1080 @ 24 FPS H.264 MP4 for Episode 1 Scene 1.
"""

from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
CLIP_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
BLEND = CLIP_DIR / "EP01_Cin_Lokenath_Jogesh.blend"


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"

    for cam_name, f0, f1, out_name in (
        ("Cam_Wide_TwoShot", 1, 240, "ep01_sc1_wide.mp4"),
        ("Cam_Lokenath_CU", 1, 240, "ep01_sc1_lokenath_cu.mp4"),
        ("Cam_Jogesh_CU", 1, 240, "ep01_sc1_jogesh_cu.mp4"),
    ):
        cam = bpy.data.objects.get(cam_name)
        if cam is None:
            raise RuntimeError(f"Camera not found: {cam_name}")
        scene.camera = cam
        scene.frame_start = f0
        scene.frame_end = f1
        scene.render.filepath = str(CLIP_DIR / out_name)
        bpy.ops.render.render(animation=True)
        print("Rendered:", scene.render.filepath)


if __name__ == "__main__":
    main()
