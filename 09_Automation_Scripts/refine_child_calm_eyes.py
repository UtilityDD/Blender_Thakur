"""Restore the calm eye. A fully exposed iris reads as angry.

Undo the wide-open pass, then set a soft upper lid across the top of the iris
so the eyeball is not shown as a complete startled circle.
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


def _scale_z(obj, factor):
    if obj is None:
        return
    center_z = ref._centroids(obj).z

    def _fn(co, center_z=center_z, factor=factor):
        co = co.copy()
        co.z = center_z + (co.z - center_z) * factor
        return co

    ref._edit(obj, _fn)


def main():
    if Path(bpy.data.filepath).name != p2.WORKING_NAME:
        raise RuntimeError("Calm eyes must run on the working blend")

    for side in ("L", "R"):
        hood = bpy.data.objects.get("Thakur_Eye_%s_IrisTop" % side)
        if hood is not None:
            hood.hide_render = False
            hood.hide_viewport = False
        # Reverse the wide-open pass (sclera was scaled 1.34 around its center).
        _scale_z(bpy.data.objects.get("Thakur_Eye_%s_Sclera" % side), 1.0 / 1.34)
        glow = bpy.data.objects.get("Thakur_Eye_%s_IrisGlow" % side)
        if glow is not None:
            _shift_z(glow, 0.0035)
            ref._feature_scale(glow, 1.0 / 0.72)
        _shift_z(bpy.data.objects.get("Thakur_Lash_%s" % side), -0.0042)
        _shift_z(bpy.data.objects.get("Thakur_Crease_%s" % side), -0.0032)
        _shift_z(bpy.data.objects.get("Thakur_LowerLid_%s" % side), 0.0030)
        _shift_z(bpy.data.objects.get("Thakur_Brow_%s" % side), -0.0045)

        # Soft lid over the top of the iris. Less white above the eye, not a scowl.
        _shift_z(bpy.data.objects.get("Thakur_Lash_%s" % side), -0.0024)
        _shift_z(bpy.data.objects.get("Thakur_Crease_%s" % side), -0.0014)
        _shift_z(hood, -0.0016)
        _scale_z(bpy.data.objects.get("Thakur_Eye_%s_Sclera" % side), 0.86)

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
    print("CALM EYES RESTORED")


if __name__ == "__main__":
    main()
