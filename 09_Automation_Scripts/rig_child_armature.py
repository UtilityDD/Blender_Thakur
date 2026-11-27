"""Child skeletal armature, IK/FK limbs, reverse-foot lock, eye look-at rig,
and 4 dynamic uttoriyo cloth bone chains for Balak Thakur (age 6).

Matches the exact world-space geometry of thakur_child_finished.blend:
  - Floor plane: z = 0.0, character faces -Y, character-left is +X
  - Head center: (0.0, -0.020, 0.618), total seated height ~0.73m (2.85H)
  - Supports both seated Sukhasana acting and standing 4.6H articulation

Blender 5.3 compatible (uses Bone Collections, no legacy armature layers).
Importing this module does not modify the scene. Call build_armature() or
bind_character_to_rig(arm_obj).
"""

import math

try:
    import bpy
    from mathutils import Vector
except ImportError:  # pragma: no cover
    bpy = None
    Vector = None


ARMATURE_NAME = "Thakur_Armature"

# Canonical joint positions matching mesh_head.py & mesh_garment.py (meters, +Z up)
JOINTS = {
    "root": ((0.0, 0.0, 0.0), (0.0, -0.14, 0.0)),
    "pelvis_cog": ((0.0, -0.025, 0.115), (0.0, -0.025, 0.185)),
    "spine_01": ((0.0, -0.022, 0.185), (0.0, -0.020, 0.285)),
    "spine_02": ((0.0, -0.020, 0.285), (0.0, -0.018, 0.385)),
    "spine_03": ((0.0, -0.018, 0.385), (0.0, -0.018, 0.485)),
    "neck": ((0.0, -0.018, 0.485), (0.0, -0.020, 0.548)),
    "head": ((0.0, -0.020, 0.548), (0.0, -0.020, 0.725)),
    # Eye look-at targets in front of the character (-Y)
    "eye_target_master": ((0.0, -0.680, 0.612), (0.0, -0.740, 0.612)),
}

# Exact mesh-to-bone rigid bindings for facial & detail pieces
RIGID_HEAD_PREFIXES = (
    "Thakur_Head",
    "Thakur_Hair",
    "Thakur_Eye_",
    "Thakur_Lid_",
    "Thakur_Lash_",
    "Thakur_LowerLid_",
    "Thakur_Crease_",
    "Thakur_Brow_",
    "Thakur_Ear",
    "Thakur_Nose",
    "Thakur_Nostril_",
    "Thakur_Mouth",
)


def _purge_existing_armature(name=ARMATURE_NAME):
    obj = bpy.data.objects.get(name)
    if obj is not None:
        data = obj.data if obj.type == "ARMATURE" else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            bpy.data.armatures.remove(data)


def _add_bone(edit_bones, name, head, tail, parent=None, connect=False, deform=True, roll=0.0):
    bone = edit_bones.new(name)
    bone.head = Vector(head)
    bone.tail = Vector(tail)
    bone.roll = roll
    bone.use_deform = deform
    if parent is not None:
        bone.parent = parent
        bone.use_connect = connect
    return bone


def _assign_collection(arm_data, bone_names, col_name):
    """Assign bones to a Blender 4.0+/5.3 Bone Collection safely."""
    cols = getattr(arm_data, "collections", None)
    if cols is None:
        return
    col = cols.get(col_name) or cols.new(col_name)
    for bname in bone_names:
        bone = arm_data.bones.get(bname)
        if bone is not None:
            col.assign(bone)


def _add_cloth_chain(edit_bones, prefix, points, parent_bone):
    """Create a 4-bone damped-spring-ready chain for an uttoriyo shawl drape."""
    chain = []
    prev = parent_bone
    for idx in range(len(points) - 1):
        bname = "%s.%03d" % (prefix, idx + 1)
        b = _add_bone(
            edit_bones,
            bname,
            points[idx],
            points[idx + 1],
            parent=prev,
            connect=(idx > 0),
            deform=True,
        )
        chain.append(b)
        prev = b
    return chain


def build_armature(name=ARMATURE_NAME):
    """Build the complete Balak Thakur child skeletal rig with IK/FK limbs,
    reverse-foot lock, eye look-at rig, and 4 uttoriyo cloth bone chains.
    Returns the created armature object.
    """
    if bpy is None:
        raise RuntimeError("rig_child_armature.build_armature() must run inside Blender 5.3.")

    if getattr(bpy.context, "mode", "OBJECT") != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    _purge_existing_armature(name)

    arm_data = bpy.data.armatures.new(name + "_Data")
    arm_data.display_type = "OCTAHEDRAL"
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.show_in_front = True

    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones
    collections_map = {
        "Master": [],
        "Spine_Head": [],
        "Arms_IK": [],
        "Arms_FK": [],
        "Legs_IK": [],
        "Legs_FK": [],
        "Fingers": [],
        "Face_Eyes": [],
        "Cloth_Uttoriyo": [],
    }

    # 1. Master Root & Pelvis COG
    root = _add_bone(eb, "root", *JOINTS["root"], deform=False)
    pelvis = _add_bone(eb, "pelvis_cog", *JOINTS["pelvis_cog"], parent=root, deform=True)
    collections_map["Master"].extend(["root", "pelvis_cog"])

    # 2. 3-Segment Flexible Spine + Neck + Head
    sp1 = _add_bone(eb, "spine_01", *JOINTS["spine_01"], parent=pelvis, connect=True)
    sp2 = _add_bone(eb, "spine_02", *JOINTS["spine_02"], parent=sp1, connect=True)
    sp3 = _add_bone(eb, "spine_03", *JOINTS["spine_03"], parent=sp2, connect=True)
    neck = _add_bone(eb, "neck", *JOINTS["neck"], parent=sp3, connect=True)
    head = _add_bone(eb, "head", *JOINTS["head"], parent=neck, connect=True)
    collections_map["Spine_Head"].extend(
        ["spine_01", "spine_02", "spine_03", "neck", "head"]
    )

    # 3. Eye Look-At Rig
    eye_master = _add_bone(
        eb, "eye_target_master", *JOINTS["eye_target_master"], parent=head, deform=False
    )
    collections_map["Face_Eyes"].append("eye_target_master")

    for side, sign in (("L", 1.0), ("R", -1.0)):
        eye_c = (sign * 0.032, -0.088, 0.612)
        eye_b = _add_bone(
            eb,
            "eye.%s" % side,
            eye_c,
            (eye_c[0], eye_c[1] - 0.025, eye_c[2]),
            parent=head,
            deform=True,
        )
        eye_t = _add_bone(
            eb,
            "eye_target.%s" % side,
            (sign * 0.032, -0.680, 0.612),
            (sign * 0.032, -0.720, 0.612),
            parent=eye_master,
            deform=False,
        )
        collections_map["Face_Eyes"].extend([eye_b.name, eye_t.name])

    # 4. Dual IK/FK Arms + Lap Fingers (matching mesh_garment.py forearms/hands)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        clav_h = (sign * 0.028, -0.016, 0.468)
        shld = (sign * 0.118, -0.018, 0.452)
        elbow = (sign * 0.156, -0.042, 0.258)
        wrist = (sign * 0.042, -0.186, 0.138)
        hand_tip = (sign * 0.028, -0.214, 0.128)

        clav = _add_bone(eb, "clavicle.%s" % side, clav_h, shld, parent=sp3)
        uarm = _add_bone(eb, "upper_arm.%s" % side, shld, elbow, parent=clav, connect=True)
        farm = _add_bone(eb, "forearm.%s" % side, elbow, wrist, parent=uarm, connect=True)
        hand = _add_bone(eb, "hand.%s" % side, wrist, hand_tip, parent=farm, connect=True)

        # IK Hand Target & Elbow Pole
        hand_ik = _add_bone(
            eb,
            "hand_ik.%s" % side,
            wrist,
            (wrist[0], wrist[1] - 0.055, wrist[2]),
            parent=root,
            deform=False,
        )
        elbow_pole = _add_bone(
            eb,
            "elbow_pole.%s" % side,
            (sign * 0.26, 0.14, 0.26),
            (sign * 0.26, 0.19, 0.26),
            parent=root,
            deform=False,
        )
        collections_map["Arms_FK"].extend([clav.name, uarm.name, farm.name, hand.name])
        collections_map["Arms_IK"].extend([hand_ik.name, elbow_pole.name])

        # 5 Finger control bones per hand
        hand_c = (sign * 0.038, -0.190, 0.136)
        finger_defs = (
            ("thumb", (-0.016, -0.004, -0.001), (-0.024, -0.018, -0.008)),
            ("index", (-0.019, -0.016, -0.003), (-0.029, -0.039, -0.019)),
            ("middle", (-0.010, -0.016, -0.003), (-0.020, -0.042, -0.019)),
            ("ring", (-0.001, -0.016, -0.003), (-0.011, -0.040, -0.019)),
            ("pinky", (0.007, -0.016, -0.003), (-0.003, -0.035, -0.019)),
        )
        for fname, d0, d1 in finger_defs:
            fh = (hand_c[0] + sign * d0[0], hand_c[1] + d0[1], hand_c[2] + d0[2])
            ft = (hand_c[0] + sign * d1[0], hand_c[1] + d1[1], hand_c[2] + d1[2])
            fb = _add_bone(eb, "finger_%s.%s" % (fname, side), fh, ft, parent=hand)
            collections_map["Fingers"].append(fb.name)

    # 5. Dual IK/FK Legs + Reverse Foot Lock (Sukhasana rest pose, ready for Act 2 stand-up)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        hip = (sign * 0.072, -0.025, 0.105)
        knee = (sign * 0.215, -0.120, 0.078)
        if side == "L":
            # Left foot tucked slightly behind front right foot
            ankle = (-0.035, -0.125, 0.048)
            ball = (-0.095, -0.155, 0.032)
            toe_tip = (-0.125, -0.165, 0.025)
        else:
            # Right foot is the visible bare front foot extending toward +X
            ankle = (-0.045, -0.145, 0.044)
            ball = (0.112, -0.202, 0.035)
            toe_tip = (0.138, -0.212, 0.026)

        thigh = _add_bone(eb, "thigh.%s" % side, hip, knee, parent=pelvis)
        shin = _add_bone(eb, "shin.%s" % side, knee, ankle, parent=thigh, connect=True)
        foot = _add_bone(eb, "foot.%s" % side, ankle, ball, parent=shin, connect=True)
        toe = _add_bone(eb, "toe.%s" % side, ball, toe_tip, parent=foot, connect=True)

        # Reverse Foot Lock Hierarchy: foot_ik -> heel_roll -> toe_pivot -> ball_roll
        heel_pt = (ankle[0], ankle[1] + 0.035, 0.015)
        foot_ik = _add_bone(
            eb,
            "foot_ik.%s" % side,
            ankle,
            (ankle[0], ankle[1] - 0.075, ankle[2]),
            parent=root,
            deform=False,
        )
        heel_roll = _add_bone(
            eb, "heel_roll.%s" % side, heel_pt, ankle, parent=foot_ik, deform=False
        )
        toe_pivot = _add_bone(
            eb, "toe_pivot.%s" % side, toe_tip, ball, parent=heel_roll, deform=False
        )
        ball_roll = _add_bone(
            eb, "ball_roll.%s" % side, ball, ankle, parent=toe_pivot, deform=False
        )
        knee_pole = _add_bone(
            eb,
            "knee_pole.%s" % side,
            (sign * 0.34, -0.34, 0.14),
            (sign * 0.34, -0.39, 0.14),
            parent=root,
            deform=False,
        )

        collections_map["Legs_FK"].extend([thigh.name, shin.name, foot.name, toe.name])
        collections_map["Legs_IK"].extend(
            [foot_ik.name, heel_roll.name, toe_pivot.name, ball_roll.name, knee_pole.name]
        )

    # 6. Four Dynamic Uttoriyo Cloth Bone Chains (Front L/R + Back L/R drapes)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        front_pts = [
            (sign * 0.110, -0.025, 0.455),
            (sign * 0.158, -0.055, 0.340),
            (sign * 0.195, -0.080, 0.215),
            (sign * 0.235, -0.095, 0.105),
            (sign * 0.285, -0.085, 0.022),
        ]
        back_pts = [
            (sign * 0.095, 0.045, 0.455),
            (sign * 0.115, 0.082, 0.355),
            (sign * 0.130, 0.105, 0.255),
            (sign * 0.142, 0.115, 0.165),
            (sign * 0.155, 0.120, 0.080),
        ]
        f_chain = _add_cloth_chain(eb, "cloth_shawl_front.%s" % side, front_pts, sp3)
        b_chain = _add_cloth_chain(eb, "cloth_shawl_back.%s" % side, back_pts, sp3)
        collections_map["Cloth_Uttoriyo"].extend([b.name for b in f_chain + b_chain])

    bpy.ops.object.mode_set(mode="OBJECT")

    # Assign Blender 5.3 Bone Collections
    for col_name, bnames in collections_map.items():
        _assign_collection(arm_data, bnames, col_name)

    # Configure Pose Mode IK, Reverse Foot Lock, Eye Tracking, & Cloth Limits
    _configure_pose_constraints(arm_obj)
    return arm_obj


def _configure_pose_constraints(arm_obj):
    """Set up IK/FK switches (custom properties on root), pole targets,
    eye DAMPED_TRACK constraints, and soft cloth rotation limits.
    """
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pbones = arm_obj.pose.bones

    # Add IK/FK toggle properties on root (0.0 = FK, 1.0 = IK; default 1.0 IK for legs, 0.0 FK for seated arms)
    root_pb = pbones["root"]
    for prop, default in (
        ("ik_arm_L", 0.0),
        ("ik_arm_R", 0.0),
        ("ik_leg_L", 0.0),
        ("ik_leg_R", 0.0),
        ("cloth_sway_L", 0.0),
        ("cloth_sway_R", 0.0),
    ):
        root_pb[prop] = float(default)
        try:
            ui = root_pb.id_properties_ui(prop)
            ui.update(min=-1.0 if "cloth" in prop else 0.0, max=1.0, soft_min=-1.0 if "cloth" in prop else 0.0, soft_max=1.0)
        except Exception:
            pass

    for side in ("L", "R"):
        # Arm IK on forearm -> hand_ik + elbow_pole
        farm = pbones["forearm.%s" % side]
        ik = farm.constraints.new("IK")
        ik.name = "IK_Arm"
        ik.target = arm_obj
        ik.subtarget = "hand_ik.%s" % side
        ik.pole_target = arm_obj
        ik.pole_subtarget = "elbow_pole.%s" % side
        ik.pole_angle = math.radians(-90.0 if side == "L" else 90.0)
        ik.chain_count = 2
        ik.influence = 0.0  # Starts in FK for clean seated lap pose; keyframe to 1.0 for standing/push-off

        # Leg IK on shin -> ball_roll (reverse foot lock) + knee_pole
        shin = pbones["shin.%s" % side]
        lik = shin.constraints.new("IK")
        lik.name = "IK_Leg"
        lik.target = arm_obj
        lik.subtarget = "ball_roll.%s" % side
        lik.pole_target = arm_obj
        lik.pole_subtarget = "knee_pole.%s" % side
        lik.pole_angle = math.radians(90.0 if side == "L" else -90.0)
        lik.chain_count = 2
        lik.influence = 0.0  # Starts in FK for exact seated Sukhasana rest pose; keyframe to 1.0 for Act 2 stand-up

        # Foot copies rotation of ball_roll for smooth heel/ball roll (active when IK is enabled)
        foot = pbones["foot.%s" % side]
        crot = foot.constraints.new("COPY_ROTATION")
        crot.name = "ReverseFoot_Rot"
        crot.target = arm_obj
        crot.subtarget = "ball_roll.%s" % side
        crot.mix_mode = "REPLACE"
        crot.target_space = "LOCAL"
        crot.owner_space = "LOCAL"
        crot.influence = 0.0

        # Eye DAMPED_TRACK toward eye_target
        eye = pbones["eye.%s" % side]
        dt = eye.constraints.new("DAMPED_TRACK")
        dt.name = "Eye_LookAt"
        dt.target = arm_obj
        dt.subtarget = "eye_target.%s" % side
        dt.track_axis = "TRACK_Y"
        dt.influence = 0.85

        # Soft natural rotation limits on cloth chains (prevents wild cloth clipping)
        for prefix in ("cloth_shawl_front.%s" % side, "cloth_shawl_back.%s" % side):
            for idx in range(1, 5):
                cb = pbones.get("%s.%03d" % (prefix, idx))
                if cb is None:
                    continue
                lim = cb.constraints.new("LIMIT_ROTATION")
                lim.name = "Cloth_SoftLimit"
                lim.use_limit_x = True
                lim.use_limit_y = True
                lim.use_limit_z = True
                max_ang = math.radians(18.0 + idx * 7.0)
                lim.min_x, lim.max_x = -max_ang, max_ang
                lim.min_y, lim.max_y = -max_ang * 0.5, max_ang * 0.5
                lim.min_z, lim.max_z = -max_ang, max_ang
                lim.owner_space = "LOCAL"

    bpy.ops.object.mode_set(mode="OBJECT")


def _ensure_armature_modifier(obj, arm_obj):
    """Attach an ARMATURE modifier positioned BEFORE Solidify/InkOutline so
    watertight garments and inverted-hull ink deform together without lag.
    """
    mod = next((m for m in obj.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = obj.modifiers.new("Thakur_Rig", "ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True
    # Move Armature modifier to index 0 (before ClothSolid / InkOutline)
    try:
        idx = list(obj.modifiers).index(mod)
        if idx > 0:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    except Exception:
        pass


def _assign_rigid_weight(obj, bone_name):
    vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
    all_verts = [v.index for v in obj.data.vertices]
    if all_verts:
        vg.add(all_verts, 1.0, "REPLACE")


def _weight_by_z_bands(obj, bands):
    """Smoothly distribute vertex weights across vertical bone bands:
    bands = [(bone_name, z_center, z_falloff), ...]
    """
    vgs = {}
    for bname, _, _ in bands:
        vgs[bname] = obj.vertex_groups.get(bname) or obj.vertex_groups.new(name=bname)

    mat_w = obj.matrix_world
    for v in obj.data.vertices:
        wz = (mat_w @ v.co).z
        weights = []
        total = 0.0
        for bname, zc, zf in bands:
            d = abs(wz - zc) / max(zf, 1e-4)
            w = max(0.0, 1.0 - d)
            w = w * w * (3.0 - 2.0 * w) if w < 1.0 else 1.0
            if w > 0.001:
                weights.append((bname, w))
                total += w
        if total <= 1e-5:
            # Fallback to nearest band
            nearest = min(bands, key=lambda b: abs(wz - b[1]))[0]
            vgs[nearest].add([v.index], 1.0, "REPLACE")
        else:
            for bname, w in weights:
                vgs[bname].add([v.index], w / total, "REPLACE")


def _weight_shawl_panel(obj, side):
    """Weight an uttoriyo shawl panel smoothly across spine_03 + its front/back
    4-bone cloth chains so shoulders stay anchored and lower tails sway organically.
    """
    front_bands = [
        ("spine_03", 0.48, 0.14),
        ("cloth_shawl_front.%s.001" % side, 0.39, 0.14),
        ("cloth_shawl_front.%s.002" % side, 0.27, 0.14),
        ("cloth_shawl_front.%s.003" % side, 0.15, 0.14),
        ("cloth_shawl_front.%s.004" % side, 0.04, 0.14),
    ]
    back_bands = [
        ("spine_03", 0.48, 0.14),
        ("cloth_shawl_back.%s.001" % side, 0.40, 0.14),
        ("cloth_shawl_back.%s.002" % side, 0.30, 0.14),
        ("cloth_shawl_back.%s.003" % side, 0.20, 0.14),
        ("cloth_shawl_back.%s.004" % side, 0.10, 0.14),
    ]
    all_names = {b for b, _, _ in front_bands + back_bands}
    vgs = {n: obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n) for n in all_names}

    mat_w = obj.matrix_world
    for v in obj.data.vertices:
        wco = mat_w @ v.co
        bands = back_bands if wco.y > 0.025 else front_bands
        weights = []
        total = 0.0
        for bname, zc, zf in bands:
            d = abs(wco.z - zc) / zf
            w = max(0.0, 1.0 - d)
            if w > 0.001:
                weights.append((bname, w))
                total += w
        if total <= 1e-5:
            vgs["spine_03"].add([v.index], 1.0, "REPLACE")
        else:
            for bname, w in weights:
                vgs[bname].add([v.index], w / total, "REPLACE")


def _weight_forearm(obj, side):
    vg_arm = obj.vertex_groups.get("forearm.%s" % side) or obj.vertex_groups.new(name="forearm.%s" % side)
    vg_hand = obj.vertex_groups.get("hand.%s" % side) or obj.vertex_groups.new(name="hand.%s" % side)
    mat_w = obj.matrix_world
    for v in obj.data.vertices:
        wy = (mat_w @ v.co).y
        # Elbow near y=-0.042, wrist near y=-0.186
        t = max(0.0, min(1.0, (-0.145 - wy) / 0.045))
        vg_arm.add([v.index], 1.0 - t * 0.65, "REPLACE")
        if t > 0.01:
            vg_hand.add([v.index], t * 0.65, "REPLACE")


def bind_character_to_rig(arm_obj=None):
    """Bind all active Thakur_* character meshes (and their ThakurInk_* shells)
    to Thakur_Armature with clean vertex weights and modifier ordering.
    Returns the number of bound mesh objects.
    """
    if bpy is None:
        raise RuntimeError("bind_character_to_rig() must run inside Blender 5.3.")

    if arm_obj is None:
        arm_obj = bpy.data.objects.get(ARMATURE_NAME)
    if arm_obj is None:
        raise RuntimeError("Armature '%s' not found. Run build_armature() first." % ARMATURE_NAME)

    bound = 0
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        name = obj.name
        if not (name.startswith("Thakur_") or name.startswith("ThakurInk_")):
            continue
        if name.startswith("Thakur_Mat"):
            continue

        # Map ink shells to the same weighting rule as their source mesh
        logical = "Thakur_" + name[len("ThakurInk_"):] if name.startswith("ThakurInk_") else name

        # Clear stale vertex groups before assigning clean rig weights
        obj.vertex_groups.clear()

        if any(logical.startswith(p) for p in RIGID_HEAD_PREFIXES):
            _assign_rigid_weight(obj, "head")
        elif logical == "Thakur_Neck":
            _weight_by_z_bands(obj, [("spine_03", 0.46, 0.08), ("neck", 0.52, 0.07), ("head", 0.58, 0.06)])
        elif logical == "Thakur_Uttoriyo_Inner":
            _weight_by_z_bands(
                obj,
                [
                    ("pelvis_cog", 0.15, 0.10),
                    ("spine_01", 0.24, 0.12),
                    ("spine_02", 0.34, 0.12),
                    ("spine_03", 0.45, 0.13),
                ],
            )
        elif logical == "Thakur_Uttoriyo_Back":
            _weight_by_z_bands(
                obj,
                [
                    ("spine_01", 0.20, 0.12),
                    ("spine_02", 0.32, 0.12),
                    ("spine_03", 0.45, 0.14),
                ],
            )
        elif logical == "Thakur_Uttoriyo_Shawl_L":
            _weight_shawl_panel(obj, "L")
        elif logical == "Thakur_Uttoriyo_Shawl_R":
            _weight_shawl_panel(obj, "R")
        elif logical == "Thakur_Dhoti_Knee_L":
            _assign_rigid_weight(obj, "thigh.L")
        elif logical == "Thakur_Dhoti_Knee_R":
            _assign_rigid_weight(obj, "thigh.R")
        elif logical == "Thakur_Dhoti_Center":
            _assign_rigid_weight(obj, "pelvis_cog")
        elif logical == "Thakur_Forearm_L":
            _weight_forearm(obj, "L")
        elif logical == "Thakur_Forearm_R":
            _weight_forearm(obj, "R")
        elif logical == "Thakur_LapHand_L":
            _assign_rigid_weight(obj, "hand.L")
        elif logical == "Thakur_LapHand_R":
            _assign_rigid_weight(obj, "hand.R")
        elif logical.startswith("Thakur_LapFinger_L_"):
            fname = logical.split("_")[-1].lower()
            _assign_rigid_weight(obj, "finger_%s.L" % fname)
        elif logical.startswith("Thakur_LapFinger_R_"):
            fname = logical.split("_")[-1].lower()
            _assign_rigid_weight(obj, "finger_%s.R" % fname)
        elif logical == "Thakur_FrontFoot_Main":
            _assign_rigid_weight(obj, "foot.R")
        elif logical.startswith("Thakur_FrontToe_"):
            _assign_rigid_weight(obj, "toe.R")
        else:
            _assign_rigid_weight(obj, "pelvis_cog")

        _ensure_armature_modifier(obj, arm_obj)
        # Parent non-ink meshes to armature so moving root keeps hierarchy tidy
        if not name.startswith("ThakurInk_"):
            obj.parent = arm_obj
            obj.parent_type = "OBJECT"
        bound += 1

    return bound
