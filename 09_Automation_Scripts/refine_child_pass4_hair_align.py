"""Seat the restored hair on the already-warped head.

Pass 3 put the original hair back onto a head that had been reshaped, which
opened a skin gap at the hairline. Re-apply only the smooth head warp.
Do not split vertices into a fringe.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refine_child_pass2 as p2
import refine_child_to_reference as ref

HAIR = (
    "Thakur_Hair_Cap",
    "Thakur_Hair_Swoop",
    "Thakur_Hair_Lock_L",
    "Thakur_Hair_Lock_R",
)


def main():
    if Path(bpy.data.filepath).name != p2.WORKING_NAME:
        raise RuntimeError("Hair align must open the working blend")
    for name in HAIR:
        ref._edit(bpy.data.objects.get(name), ref._face_warp)
    ref._delete_ink()
    ref._rebuild_ink()
    bpy.context.view_layer.update()
    bpy.ops.wm.save_mainfile()

    ref._prepare_render()
    halo = bpy.data.objects.get("Light_Halo")
    halo_energy = halo.data.energy if halo else 0.0
    ref._set_garden_visible(False)
    if halo:
        halo.data.energy = 0.0
    ref._world_color((0.80, 0.78, 0.74), 1.0)
    ref._render("Cam_Ref_Front", ref.OUT / "front_reference_comparison.png")
    ref._render("Cam_Ref_Face", ref.OUT / "face_closeup.png")
    ref._render("Cam_Ref_ThreeQuarter", ref.OUT / "three_quarter.png")
    ref._render("Cam_Ref_Side", ref.OUT / "side.png")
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
    print("HAIR ALIGNED")


if __name__ == "__main__":
    main()
