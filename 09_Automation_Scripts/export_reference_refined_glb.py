"""Export the reference-refined seated character for the live HTML viewer.

glTF cannot carry the EEVEE Shader-to-RGB cel graph, so materials are
converted to matching solid colors before export. The .blend is not saved.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_thakur_glb as exp

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_reference_refined.blend"
OUT = ROOT / "06_Render_Outputs" / "thakur_child_reference_refined.glb"

SKIP = ("Garden_Divine_Halo", "Garden_Sunbeam_", "Garden_Bokeh_", "Garden_Backdrop")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    exp._apply_gltf_palette()
    for obj in bpy.data.objects:
        obj.select_set(False)
    kept = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if any(obj.name.startswith(prefix) for prefix in SKIP):
            continue
        if not (obj.name.startswith("Thakur_") or obj.name.startswith("ThakurInk_")):
            continue
        obj.hide_set(False)
        obj.select_set(True)
        kept += 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_animations=False,
        export_morph=True,
    )
    print("exported", OUT, OUT.stat().st_size, "meshes", kept)


if __name__ == "__main__":
    main()
