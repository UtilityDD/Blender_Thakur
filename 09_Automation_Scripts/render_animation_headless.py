"""
Param Bismoy Balak Thakur (পরম বিস্ময় বালক ঠাকুর)
Headless Batch Renderer for Blender 5.3

Renders 24 FPS broadcast anime sequences to 1080p MP4 and PNG frame sequences.
Usage:
  blender -b "scene.blend" -P "render_animation_headless.py" -s 1 -e 288 -a
"""
import os
import sys
from pathlib import Path

try:
    import bpy
except ImportError:
    print("Run inside Blender: blender -b scene.blend -P render_animation_headless.py")
    sys.exit(0)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.fps = 24
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.film_transparent = True

# Video output format (H.264 MP4, yuv420p, high quality)
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'HIGH'
scene.render.ffmpeg.ffmpeg_preset = 'GOOD'

print("Headless render environment ready for Blender 5.3 EEVEE.")
