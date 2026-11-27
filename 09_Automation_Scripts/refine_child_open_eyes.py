"""Open the eyes so the full iris is visible and the face reads less sleepy.

The calm look comes from Thakur_Eye_*_IrisTop, a dark crescent lying across
the top of the iris, plus a short sclera and lashes that sit on the eyeball.
Hide that hood, open the sclera vertically, and lift the lash, crease and brows.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refine_child_pass2 as p2
import refine_child_to_reference as ref


def _edit_keys(obj, fn):
    if obj is None or obj.type != "MESH":
        return
    keys = obj.data.shape_keys
    if keys is None:
        ref._edit(obj, fn)
        return
    for block in keys.key_blocks:
        for point in block.data:
            point.co = fn(point.co.copy())
    obj.data.update()


def _shift_z(obj, dz):
    def _fn(co):
        co = co.copy()
        co.z += dz
        return co

    _edit_keys(obj, _fn)


def main():
    if Path(bpy.data.filepath).name != p2.WORKING_NAME:
        raise RuntimeError("Eye open must run on the working blend")

    for side in ("L", "R"):
        hood = bpy.data.objects.get("Thakur_Eye_%s_IrisTop" % side)
        if hood is not None:
            hood.hide_render = True
            hood.hide_viewport = True
        ref._feature_scale(bpy.data.objects.get("Thakur_Eye_%s_Sclera" % side), 1.0)
        sclera = bpy.data.objects.get("Thakur_Eye_%s_Sclera" % side)
        if sclera is not None:
            center_z = ref._centroids(sclera).z

            def _open(co, center_z=center_z):
                co = co.copy()
                co.z = center_z + (co.z - center_z) * 1.34
                return co

            ref._edit(sclera, _open)
        glow = bpy.data.objects.get("Thakur_Eye_%s_IrisGlow" % side)
        if glow is not None:
            ref._feature_scale(glow, 0.72)
            _shift_z(glow, -0.0035)
        _shift_z(bpy.data.objects.get("Thakur_Lash_%s" % side), 0.0042)
        _shift_z(bpy.data.objects.get("Thakur_Crease_%s" % side), 0.0032)
        _shift_z(bpy.data.objects.get("Thakur_LowerLid_%s" % side), -0.0030)
        _shift_z(bpy.data.objects.get("Thakur_Brow_%s" % side), 0.0045)

    bpy.context.view_layer.update()
    bpy.ops.wm.save_mainfile()

    ref._prepare_render()
    halo = bpy.data.objects.get("Light_Halo")
    halo_energy = halo.data.energy if halo else 0.0
    ref._set_garden_visible(False)
    if halo:
        halo.data.energy = 0.0
    ref._world_color((0.80, 0.78, 0.74), 1.0)
    ref._render("Cam_Ref_Face", ref.OUT / "face_closeup.png")
    ref._render("Cam_Ref_Front", ref.OUT / "front_reference_comparison.png")
    ref._set_garden_visible(True)
    if halo:
        halo.data.energy = halo_energy
    ref._world_color((0.96, 0.88, 0.60), 0.42)
    try:
        bpy.context.scene.view_settings.exposure = -0.08
    except Exception:
        pass
    ref._render("Cam_Hero", ref.OUT / "cinematic_garden.png")
    bpy.ops.wm.save_mainfile()
    print("EYES OPENED")


if __name__ == "__main__":
    main()
