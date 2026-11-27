"""Pass 2 corrections after inspecting the validation renders.

The five largest differences versus the master illustration were:
  1. Lap fingers collapsed into unreadable skin flecks.
  2. Uttoriyo read as a flat poncho with a rectangular chest slot and a side gap.
  3. Hair was still a smooth helmet, with no side part or swept fringe.
  4. The nose had been reduced until it disappeared, and the ears stuck out.
  5. The front foot was swallowed by the dhoti instead of resting in front of it.

This pass restores the damaged cloth, hands, hair and foot from the untouched original,
then applies a smaller correction. It opens only thakur_child_reference_refined.blend.
"""

import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refine_child_to_reference as ref

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_finished.blend"
WORKING_NAME = "thakur_child_reference_refined.blend"

RESTORE = (
    "Thakur_Uttoriyo_Inner",
    "Thakur_Uttoriyo_Shawl_L",
    "Thakur_Uttoriyo_Shawl_R",
    "Thakur_Uttoriyo_Back",
    "Thakur_Uttoriyo_Tail_L",
    "Thakur_Uttoriyo_Tail_R",
    "Thakur_Dhoti_Center",
    "Thakur_Dhoti_Knee_L",
    "Thakur_Dhoti_Knee_R",
    "Thakur_Forearm_L",
    "Thakur_Forearm_R",
    "Thakur_LapHand_L",
    "Thakur_LapHand_R",
    "Thakur_LapFinger_L_Index",
    "Thakur_LapFinger_L_Middle",
    "Thakur_LapFinger_L_Ring",
    "Thakur_LapFinger_L_Pinky",
    "Thakur_LapFinger_L_Thumb",
    "Thakur_LapFinger_R_Index",
    "Thakur_LapFinger_R_Middle",
    "Thakur_LapFinger_R_Ring",
    "Thakur_LapFinger_R_Pinky",
    "Thakur_LapFinger_R_Thumb",
    "Thakur_FrontFoot_Main",
    "Thakur_FrontToe_1",
    "Thakur_FrontToe_2",
    "Thakur_FrontToe_3",
    "Thakur_FrontToe_4",
    "Thakur_FrontToe_5",
    "Thakur_Hair_Cap",
    "Thakur_Hair_Swoop",
    "Thakur_Hair_Lock_L",
    "Thakur_Hair_Lock_R",
    "Thakur_Nose",
    "Thakur_Nose_Accent",
    "Thakur_Nostril_L",
    "Thakur_Nostril_R",
)


def _restore_mesh(name):
    dest = bpy.data.objects.get(name)
    if dest is None or dest.type != "MESH":
        print("skip missing", name)
        return
    directory = str(ORIGINAL) + "\\Object\\"
    bpy.ops.wm.append(filepath=str(ORIGINAL / "Object" / name), directory=directory, filename=name)
    source = bpy.data.objects.get(name + ".001")
    if source is None:
        print("append failed", name)
        return
    if len(source.data.vertices) != len(dest.data.vertices):
        print("vert mismatch", name, len(source.data.vertices), len(dest.data.vertices))
        mesh = source.data
        bpy.data.objects.remove(source, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        return
    for index, vert in enumerate(dest.data.vertices):
        vert.co = source.data.vertices[index].co
    dest.data.update()
    mesh = source.data
    bpy.data.objects.remove(source, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    print("restored", name)


def _neckline(co):
    co = co.copy()
    front = ref._smoothstep(0.01, -0.07, co.y)
    center = 1.0 - min(1.0, abs(co.x) / 0.12)
    if 0.30 < co.z < 0.47:
        co.z += 0.028 * front * (0.35 + 0.65 * center)
    return co


def _wrap_shawl(co):
    co = co.copy()
    if co.y > 0.03:
        co.y -= (co.y - 0.015) * 0.42
    if co.z > 0.455 and co.y > -0.01:
        co.z -= (co.z - 0.44) * 0.62
    if abs(co.x) > 0.15 and 0.12 < co.z < 0.36:
        co.x *= 0.94
        co.y -= 0.012
    return co


def _fringe(co):
    co = co.copy()
    if co.y < -0.015 and 0.56 < co.z < 0.70 and abs(co.x) < 0.09:
        if co.x > 0.004:
            co.z += 0.016
            co.x += 0.008
        else:
            co.z -= 0.014
            co.y -= 0.010
    if co.z > 0.66:
        co.x += 0.0035 * math.sin(co.z * 70.0 + co.y * 20.0)
    return co


def _swoop(co):
    co = co.copy()
    sweep = ref._smoothstep(0.045, -0.07, co.x)
    co.z -= 0.016 * sweep
    co.z += 0.006 * (1.0 - sweep)
    co.y -= 0.010 * sweep
    return co


def _shift(obj, dx, dy, dz):
    if obj is None:
        return

    def _fn(co):
        co = co.copy()
        co.x += dx
        co.y += dy
        co.z += dz
        return co

    ref._edit(obj, _fn)


def _bury_forearm(co):
    co = co.copy()
    co.x *= 0.80
    co.y += 0.018
    co.z += 0.008
    return co


def _foot_forward(co):
    co = co.copy()
    co.y -= 0.030
    co.z += 0.008
    return co


def _tuck_ear(co):
    co = co.copy()
    co.y += 0.008
    co.x *= 0.90
    return co


def main():
    if Path(bpy.data.filepath).name != WORKING_NAME:
        raise RuntimeError("Pass 2 must open %s" % WORKING_NAME)

    for name in RESTORE:
        _restore_mesh(name)

    ref._edit(bpy.data.objects.get("Thakur_Uttoriyo_Inner"), _neckline)
    for name in ("Thakur_Uttoriyo_Shawl_L", "Thakur_Uttoriyo_Shawl_R", "Thakur_Uttoriyo_Back"):
        ref._edit(bpy.data.objects.get(name), _wrap_shawl)
    ref._edit(bpy.data.objects.get("Thakur_Hair_Cap"), _fringe)
    ref._edit(bpy.data.objects.get("Thakur_Hair_Swoop"), _swoop)
    for name in ("Thakur_Forearm_L", "Thakur_Forearm_R"):
        ref._edit(bpy.data.objects.get(name), _bury_forearm)
    for name in ("Thakur_LapHand_L", "Thakur_LapFinger_L_Index", "Thakur_LapFinger_L_Middle", "Thakur_LapFinger_L_Ring", "Thakur_LapFinger_L_Pinky", "Thakur_LapFinger_L_Thumb"):
        _shift(bpy.data.objects.get(name), -0.006, 0.010, -0.004)
    for name in ("Thakur_LapHand_R", "Thakur_LapFinger_R_Index", "Thakur_LapFinger_R_Middle", "Thakur_LapFinger_R_Ring", "Thakur_LapFinger_R_Pinky", "Thakur_LapFinger_R_Thumb"):
        _shift(bpy.data.objects.get(name), 0.006, 0.010, -0.004)
    for name in ("Thakur_FrontFoot_Main",) + tuple("Thakur_FrontToe_%d" % i for i in range(1, 6)):
        ref._edit(bpy.data.objects.get(name), _foot_forward)
    for name in ("Thakur_FrontToe_%d" % i for i in range(1, 6)):
        ref._feature_scale(bpy.data.objects.get(name), 1.18)
    for name in ("Thakur_Ear_L", "Thakur_Ear_R", "Thakur_EarDetail_L", "Thakur_EarDetail_R"):
        ref._edit(bpy.data.objects.get(name), _tuck_ear)

    ref._delete_ink()
    ref._rebuild_ink()
    bpy.context.view_layer.update()
    bpy.ops.wm.save_mainfile()

    ref._prepare_render()
    halo = bpy.data.objects.get("Light_Halo")
    halo_energy = halo.data.energy if halo else 0.0
    key = bpy.data.objects.get("Light_Key")
    chest = bpy.data.objects.get("Light_Chest")
    key_energy = key.data.energy if key else 0.0
    chest_energy = chest.data.energy if chest else 0.0
    if key:
        key.data.energy = key_energy * 1.15
    if chest:
        chest.data.energy = max(chest_energy, 1.1)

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
    if key:
        key.data.energy = key_energy
    if chest:
        chest.data.energy = chest_energy
    ref._world_color((0.96, 0.88, 0.60), 0.42)
    try:
        bpy.context.scene.view_settings.exposure = -0.08
    except Exception:
        pass
    ref._render("Cam_Hero", ref.OUT / "cinematic_garden.png")
    bpy.ops.wm.save_mainfile()
    print("PASS2 SAVED")


if __name__ == "__main__":
    main()
