"""12 Canonical Studio Ghibli Facial Morph Shape Keys + Eyelid Blink & Lip-Sync
Visemes for Balak Thakur (age 6).

Matches WORK_PIPELINE.md Phase 2:
  - 12 master expression morphs: 01_neutral .. 12_determined
  - Sub-pixel eyelid blink curves: blink_L, blink_R, blink_both
  - Gentle speaking visemes: viseme_AA, viseme_EE, viseme_OO
  - Custom-property drivers on Thakur_Armature.pose.bones['head'] so animators
    can dial expressions directly in Pose Mode.

Blender 5.3 compatible. Does not run on import. Call build_facial_morphs().
"""

import math

try:
    import bpy
except ImportError:  # pragma: no cover
    bpy = None


# 12 canonical expression profiles:
#   (name, smile_lift, mouth_open, brow_raise, brow_tilt, cheek_puff, eye_squint)
CANONICAL_EXPRESSIONS = (
    ("01_neutral", 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    ("02_serene_smile", 0.55, 0.00, 0.12, 0.05, 0.35, 0.15),
    ("03_joyful_laugh", 1.00, 0.65, 0.35, 0.10, 0.75, 0.55),
    ("04_compassionate", 0.30, 0.00, 0.25, 0.45, 0.15, 0.10),
    ("05_curious_wonder", 0.15, 0.25, 0.65, 0.15, 0.10, -0.15),
    ("06_deep_contemplation", 0.08, 0.00, -0.10, 0.12, 0.00, 0.40),
    ("07_blessing_grace", 0.45, 0.00, 0.18, 0.20, 0.25, 0.25),
    ("08_gentle_concern", -0.25, 0.00, 0.30, 0.65, 0.00, 0.05),
    ("09_devotional_awe", 0.25, 0.20, 0.55, 0.30, 0.20, -0.10),
    ("10_shy_warmth", 0.48, 0.00, 0.10, 0.28, 0.45, 0.20),
    ("11_surprised", 0.00, 0.55, 0.85, 0.00, 0.00, -0.25),
    ("12_determined", -0.10, 0.00, -0.35, -0.55, 0.00, 0.15),
)

BLINK_AND_VISEME_KEYS = (
    "blink_L",
    "blink_R",
    "blink_both",
    "viseme_AA",
    "viseme_EE",
    "viseme_OO",
)

# Facial coordinate anchors matching mesh_head.py (HEAD_CENTER = (0.0, -0.020, 0.618))
MOUTH_Z = 0.558
EYE_Z = 0.612
BROW_Z = 0.642
CHEEK_Z = 0.585


def _ensure_basis(obj):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    return obj.data.shape_keys


def _get_or_create_key(obj, key_name):
    sk = _ensure_basis(obj)
    kb = sk.key_blocks.get(key_name)
    if kb is None:
        kb = obj.shape_key_add(name=key_name, from_mix=False)
    else:
        # Reset to Basis before sculpting so re-runs are idempotent
        basis = sk.key_blocks["Basis"].data
        for i, pt in enumerate(basis):
            kb.data[i].co = pt.co.copy()
    kb.value = 0.0
    return kb


def _deform_mouth_mesh(obj, key_name, smile_lift, mouth_open, spread=0.0):
    kb = _get_or_create_key(obj, key_name)
    basis = obj.data.shape_keys.key_blocks["Basis"].data
    is_lower = "LowerLip" in obj.name
    for i, pt in enumerate(basis):
        co = pt.co.copy()
        ax = abs(co.x)
        # Corners lift on smile, dip slightly on concern
        corner_w = min(1.0, (ax / 0.018) ** 1.4)
        co.z += smile_lift * 0.0055 * corner_w
        co.x *= 1.0 + smile_lift * 0.08 + spread * 0.12
        # Mouth opening drops the lower lip / lower portion of mouth arc
        if mouth_open != 0.0:
            drop_w = 1.0 if is_lower else max(0.0, 1.0 - corner_w * 0.85)
            co.z -= mouth_open * (0.0095 if is_lower else 0.0045) * drop_w
            co.y += mouth_open * 0.0020 * drop_w
        kb.data[i].co = co


def _deform_brow_mesh(obj, key_name, brow_raise, brow_tilt, sign):
    kb = _get_or_create_key(obj, key_name)
    basis = obj.data.shape_keys.key_blocks["Basis"].data
    for i, pt in enumerate(basis):
        co = pt.co.copy()
        # Inner end is near |x| ~ 0.015, outer end near |x| ~ 0.052
        t_out = max(0.0, min(1.0, (abs(co.x) - 0.015) / 0.037))
        inner_w = 1.0 - t_out
        co.z += brow_raise * 0.0065 + brow_tilt * 0.0045 * (inner_w - 0.45)
        kb.data[i].co = co


def _deform_lid_mesh(obj, key_name, close_amount, is_upper=True):
    kb = _get_or_create_key(obj, key_name)
    basis = obj.data.shape_keys.key_blocks["Basis"].data
    for i, pt in enumerate(basis):
        co = pt.co.copy()
        if is_upper:
            co.z -= close_amount * 0.0155
            co.y -= close_amount * 0.0018
        else:
            co.z += close_amount * 0.0040
        kb.data[i].co = co


def _deform_head_cheeks(obj, key_name, cheek_puff, smile_lift):
    """Subtle Ghibli cheek fullness & gentle chin follow on Thakur_Head."""
    kb = _get_or_create_key(obj, key_name)
    basis = obj.data.shape_keys.key_blocks["Basis"].data
    for i, pt in enumerate(basis):
        co = pt.co.copy()
        if co.y < -0.055:
            # Soft cheek pillows near |x| ~ 0.048, z ~ 0.585
            dx = (abs(co.x) - 0.048) / 0.032
            dz = (co.z - CHEEK_Z) / 0.026
            r2 = dx * dx + dz * dz
            if r2 < 1.0:
                falloff = (1.0 - r2) ** 2
                co.y -= cheek_puff * 0.0038 * falloff
                co.z += (cheek_puff * 0.0028 + smile_lift * 0.0015) * falloff
        kb.data[i].co = co


def _wire_driver(shape_key_block, arm_obj, prop_name):
    """Drive a shape key directly from a custom property on head pose bone."""
    try:
        shape_key_block.driver_remove("value")
    except Exception:
        pass
    fcurve = shape_key_block.driver_add("value")
    drv = fcurve.driver
    drv.type = "AVERAGE"
    var = drv.variables.new()
    var.name = "val"
    var.type = "SINGLE_PROP"
    tgt = var.targets[0]
    tgt.id = arm_obj
    tgt.data_path = 'pose.bones["head"]["%s"]' % prop_name


def build_facial_morphs(arm_obj=None):
    """Create the 12 canonical expression morphs, blink keys, and lip-sync
    visemes across Balak Thakur's head/face meshes. If arm_obj is provided
    (or Thakur_Armature exists), wires custom-property drivers onto head bone.
    Returns a summary dict of created keys per mesh.
    """
    if bpy is None:
        raise RuntimeError("rig_facial_morphs.build_facial_morphs() must run inside Blender 5.3.")

    if arm_obj is None:
        arm_obj = bpy.data.objects.get("Thakur_Armature")

    head_obj = bpy.data.objects.get("Thakur_Head")
    mouth_objs = [
        o for o in (
            bpy.data.objects.get("Thakur_Mouth_Line"),
            bpy.data.objects.get("Thakur_Mouth_LowerLip"),
        )
        if o is not None and o.type == "MESH"
    ]
    brow_objs = [
        (bpy.data.objects.get("Thakur_Brow_%s" % s), 1.0 if s == "L" else -1.0)
        for s in ("L", "R")
    ]
    brow_objs = [(o, s) for o, s in brow_objs if o is not None and o.type == "MESH"]

    upper_lids = [
        (bpy.data.objects.get("Thakur_Lash_%s" % s), s)
        for s in ("L", "R")
    ]
    upper_lids += [
        (bpy.data.objects.get("Thakur_Crease_%s" % s), s)
        for s in ("L", "R")
    ]
    upper_lids = [(o, s) for o, s in upper_lids if o is not None and o.type == "MESH"]

    lower_lids = [
        (bpy.data.objects.get("Thakur_LowerLid_%s" % s), s)
        for s in ("L", "R")
    ]
    lower_lids = [(o, s) for o, s in lower_lids if o is not None and o.type == "MESH"]

    # 1. Create the 12 canonical expression morphs
    for name, smile, m_open, b_raise, b_tilt, cheek, squint in CANONICAL_EXPRESSIONS:
        if head_obj is not None:
            _deform_head_cheeks(head_obj, name, cheek, smile)
        for mobj in mouth_objs:
            _deform_mouth_mesh(mobj, name, smile, m_open)
        for bobj, sign in brow_objs:
            _deform_brow_mesh(bobj, name, b_raise, b_tilt, sign)
        for lobj, _ in upper_lids:
            _deform_lid_mesh(lobj, name, max(0.0, squint) * 0.45, is_upper=True)
        for lobj, _ in lower_lids:
            _deform_lid_mesh(lobj, name, max(0.0, squint) * 0.65, is_upper=False)

    # 2. Eyelid Blink Shape Keys (blink_L, blink_R, blink_both)
    for lobj, side in upper_lids:
        _deform_lid_mesh(lobj, "blink_%s" % side, 1.0, is_upper=True)
        _deform_lid_mesh(lobj, "blink_both", 1.0, is_upper=True)
    for lobj, side in lower_lids:
        _deform_lid_mesh(lobj, "blink_%s" % side, 0.35, is_upper=False)
        _deform_lid_mesh(lobj, "blink_both", 0.35, is_upper=False)

    # 3. Lip-Sync Visemes (viseme_AA, viseme_EE, viseme_OO)
    viseme_specs = (
        ("viseme_AA", 0.15, 0.85, 0.05),
        ("viseme_EE", 0.45, 0.30, 0.75),
        ("viseme_OO", -0.10, 0.65, -0.65),
    )
    for mobj in mouth_objs:
        for vname, smile, m_open, spread in viseme_specs:
            _deform_mouth_mesh(mobj, vname, smile, m_open, spread=spread)

    # 4. Wire custom-property controls onto Thakur_Armature.pose.bones["head"]
    all_props = [e[0] for e in CANONICAL_EXPRESSIONS] + list(BLINK_AND_VISEME_KEYS)
    if arm_obj is not None and arm_obj.type == "ARMATURE" and "head" in arm_obj.pose.bones:
        head_pb = arm_obj.pose.bones["head"]
        for prop in all_props:
            head_pb[prop] = 0.0
            try:
                ui = head_pb.id_properties_ui(prop)
                ui.update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0)
            except Exception:
                pass

        driven_meshes = (
            ([head_obj] if head_obj else [])
            + mouth_objs
            + [o for o, _ in brow_objs]
            + [o for o, _ in upper_lids]
            + [o for o, _ in lower_lids]
        )
        for obj in driven_meshes:
            sk = obj.data.shape_keys
            if sk is None:
                continue
            for prop in all_props:
                kb = sk.key_blocks.get(prop)
                if kb is not None:
                    _wire_driver(kb, arm_obj, prop)

    summary = {}
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.data.shape_keys is not None and obj.name.startswith("Thakur_"):
            summary[obj.name] = len(obj.data.shape_keys.key_blocks)
    return summary
