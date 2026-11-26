"""Clean, spike-free seated uttoriyo shawl, crossed-leg dhoti, forearms, hands,
and bare foot for Balak Thakur (age 6).

Matches Divine Glow in a Village Garden.png:
- White cotton uttoriyo draped over both shoulders with inner diagonal chest wrap
  leaving a natural V-patch of warm neck/collarbone skin visible
- Outer shawl panels draping smoothly over the upper arms with soft vertical folds
  and gentle cloth tails resting on the woven mat on both sides
- Soft rounded sukhasana (crossed-leg) dhoti with gentle lap folds
- Bare child forearms emerging from the shawl sleeves into two softly resting hands
- Bare front foot on the woven mat with 5 articulated child toes

Blender 5.3. Meters, +Z up, character faces -Y, floor z = 0, character-left is +X.
Importing this module does not build anything. Call build_garment().
"""

import math

try:
    import bpy
    import bmesh
    from mathutils import Vector
except ImportError:  # pragma: no cover
    bpy = None
    bmesh = None
    Vector = None


CLOTH_RGB = (0.95, 0.92, 0.86)
CLOTH_ROUGHNESS = 0.78
SKIN_RGB = (0.94, 0.75, 0.56)
SKIN_ROUGHNESS = 0.55

_GARMENT_PREFIXES = (
    "Thakur_Uttoriyo_",
    "Thakur_Dhoti_",
    "Thakur_Forearm_",
    "Thakur_LapHand_",
    "Thakur_LapFinger_",
    "Thakur_FrontFoot_",
    "Thakur_FrontToe_",
)


def _clamp(t, lo=0.0, hi=1.0):
    return lo if t < lo else hi if t > hi else t


def _lerp(a, b, t):
    return a + (b - a) * t


def _smoothstep(t):
    t = _clamp(t)
    return t * t * (3.0 - 2.0 * t)


def _purge_garments():
    for obj in list(bpy.data.objects):
        if any(obj.name.startswith(p) for p in _GARMENT_PREFIXES):
            mesh = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh is not None and mesh.users == 0:
                bpy.data.meshes.remove(mesh)


def _get_or_create_material(name, rgb, roughness):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
    return mat


def _emit_object(name, bm, material, solidify=0.0):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for face in bm.faces:
        face.smooth = True
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    if solidify > 0.0:
        mod = obj.modifiers.new("ClothSolid", "SOLIDIFY")
        mod.thickness = solidify
        mod.offset = -1.0
        mod.use_even_offset = False
    return obj


def _bridge_grid(bm, grid, wrap_u=False):
    nv = len(grid)
    nu = len(grid[0])
    i_max = nu if wrap_u else nu - 1
    for j in range(nv - 1):
        for i in range(i_max):
            i2 = (i + 1) % nu
            try:
                bm.faces.new((grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i]))
            except ValueError:
                pass


def _loft_tube(name, points, radii, material, sides=16):
    """Smooth watertight tapered limb tube with rounded caps."""
    bm = bmesh.new()
    rings = []
    side_v = None
    for idx, (pt, rad) in enumerate(zip(points, radii)):
        p = Vector(pt)
        if idx == 0:
            t = Vector(points[1]) - p
        elif idx == len(points) - 1:
            t = p - Vector(points[-2])
        else:
            t = Vector(points[idx + 1]) - Vector(points[idx - 1])
        if t.length < 1e-6:
            t = Vector((0.0, 0.0, 1.0))
        t.normalize()
        if side_v is None:
            ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.85 else Vector((1.0, 0.0, 0.0))
            side_v = t.cross(ref).normalized()
        else:
            side_v = side_v - t * side_v.dot(t)
            if side_v.length < 1e-6:
                ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.85 else Vector((1.0, 0.0, 0.0))
                side_v = t.cross(ref)
            side_v.normalize()
        binorm = t.cross(side_v).normalized()
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            co = p + side_v * (math.cos(ang) * rad) + binorm * (math.sin(ang) * rad)
            ring.append(bm.verts.new(co))
        rings.append(ring)

    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))

    # Rounded end caps
    c0 = bm.verts.new(Vector(points[0]))
    c1 = bm.verts.new(Vector(points[-1]))
    for i in range(sides):
        i2 = (i + 1) % sides
        bm.faces.new((c0, rings[0][i2], rings[0][i]))
        bm.faces.new((c1, rings[-1][i], rings[-1][i2]))

    return _emit_object(name, bm, material)


def _ellipsoid(name, center, radii, material, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    for v in bm.verts:
        x, y, z = v.co.x * rx, v.co.y * ry, v.co.z * rz
        v.co = (cx + x * ca - y * sa, cy + x * sa + y * ca, cz + z)
    return _emit_object(name, bm, material)


def _build_inner_torso_wrap(cloth_mat):
    """Watertight inner cotton wrap crossing diagonally over the chest,
    leaving a clean triangular neckline of warm child skin at the collarbone.
    """
    bm = bmesh.new()
    nu, nv = 36, 28
    grid = []
    for j in range(nv):
        v = j / (nv - 1)  # 0 = waist/lap (z=0.14), 1 = upper chest/shoulder (z=0.49)
        row = []
        for i in range(nu):
            ang = 2.0 * math.pi * i / nu  # 0 = +X, pi/2 = +Y (back), -pi/2 = -Y (front)
            ca, sa = math.cos(ang), math.sin(ang)
            front = max(0.0, -sa)

            # Soft tapered child torso profile with snug upper chest wrap (no gap!)
            rx = _lerp(0.118, 0.098, _smoothstep(v))
            ry = _lerp(0.095, 0.070, _smoothstep(v))
            yc = _lerp(-0.018, -0.015, v)

            # Diagonal neckline dip on the front: higher on character-left (+X), lower on right (-X)
            # Matches the reference's classic diagonal uttoriyo chest fold!
            diag_dip = front * _smoothstep((v - 0.45) / 0.55) * (0.088 * _clamp((0.45 - ca) / 1.25))
            z = _lerp(0.135, 0.478, v) - diag_dip

            # Soft diagonal cotton folds across the front chest
            diag_phase = (v * 4.2 + ca * 1.6) * math.pi
            fold = front * math.sin(v * math.pi) * 0.0065 * math.sin(diag_phase)

            x = ca * rx
            y = yc + sa * (ry + fold)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    _bridge_grid(bm, grid, wrap_u=True)
    # Cap bottom cleanly
    bot = bm.verts.new((0.0, -0.015, 0.135))
    for i in range(nu):
        i2 = (i + 1) % nu
        bm.faces.new((bot, grid[0][i2], grid[0][i]))

    return _emit_object("Thakur_Uttoriyo_Inner", bm, cloth_mat, solidify=0.006)


def _build_shawl_panel(side, sign, cloth_mat):
    """Smooth outer uttoriyo shawl panel draping over one shoulder and upper arm,
    opening in front to reveal the chest wrap and bare forearms, and flaring into
    a soft resting cloth tail on the mat.
    """
    bm = bmesh.new()
    nu, nv = 24, 34
    grid = []

    for j in range(nv):
        v = j / (nv - 1)  # 0 = back hem, 0.34 = top of shoulder, 1.0 = front/side lap hem
        row = []
        for i in range(nu):
            u = i / (nu - 1)  # 0 = inner collar edge, 1 = outer sleeve/arm edge

            if v <= 0.35:
                # Back to softly sloping child shoulder dome
                t = _smoothstep(v / 0.35)
                shoulder_slope = 0.088 * (u ** 1.35) * t
                z = _lerp(0.16, 0.505, t) - shoulder_slope
                y = _lerp(0.115, -0.005, t) - 0.018 * u
                x_in = sign * _lerp(0.015, 0.042, t)
                x_out = sign * _lerp(0.155, 0.162, t)
            else:
                # Shoulder dome cascading smoothly over upper arms to lap & mat tails
                t = (v - 0.35) / 0.65  # 0 = shoulder, 1 = bottom hem
                ts = _smoothstep(t)

                # Inner edge frames the V-neckline cleanly and drapes down to the lap
                x_in = sign * _lerp(0.042, 0.082, _smoothstep(min(1.0, t * 1.35)))
                # Outer edge slopes softly off the shoulder, swells over elbow, settles smoothly onto mat
                sleeve_swell = math.sin(t * math.pi) * 0.062
                mat_flare = _smoothstep((t - 0.58) / 0.42) * 0.135
                x_out = sign * (0.158 + sleeve_swell + mat_flare)

                # Z drops smoothly from collar (0.502) and rounded outer shoulder (0.417) to lap/mat
                z_in = _lerp(0.500, 0.155, ts)
                z_out = _lerp(0.415, 0.022, ts)
                z = _lerp(z_in, z_out, u)

                # Y wraps forward over chest/upper arm then settles softly on the mat
                y_in = _lerp(-0.026, -0.122, _smoothstep(min(1.0, t * 1.25)))
                y_out = _lerp(-0.022, -0.060, ts) - 0.036 * math.sin(t * math.pi)
                y = _lerp(y_in, y_out, u)

            x = _lerp(x_in, x_out, u)

            # Soft Ghibli vertical drapery folds along the hanging shawl
            hang = _smoothstep((v - 0.38) / 0.25)
            fold = 0.0075 * hang * math.sin(u * math.pi * 3.0 + sign * 0.4) * math.sin(u * math.pi)
            y -= fold
            z += abs(fold) * 0.25

            # Ensure inner edge stays cleanly in front of the inner chest wrap
            if v > 0.38 and u < 0.35:
                y -= 0.012 * (1.0 - u / 0.35) * math.sin(min(1.0, (v - 0.38) / 0.62) * math.pi)

            row.append(bm.verts.new((x, y, max(0.016, z))))
        grid.append(row)

    _bridge_grid(bm, grid, wrap_u=False)
    return _emit_object("Thakur_Uttoriyo_Shawl_%s" % side, bm, cloth_mat, solidify=0.007)


def _build_back_shawl_bridge(cloth_mat):
    """Connects the left and right shawl panels smoothly across the back and nape (rounded top)."""
    bm = bmesh.new()
    nu, nv = 20, 18
    grid = []
    for j in range(nv):
        v = j / (nv - 1)  # 0 = lower back, 1 = collar nape
        row = []
        for i in range(nu):
            u = i / (nu - 1) - 0.5  # -0.5 to +0.5
            x = u * 0.21
            z_top = 0.478 - 0.24 * (u * u)
            z = _lerp(0.15, z_top, v)
            y = _lerp(0.110, 0.036, _smoothstep(v)) - (u * u) * 0.055
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    _bridge_grid(bm, grid, wrap_u=False)
    return _emit_object("Thakur_Uttoriyo_Back", bm, cloth_mat, solidify=0.007)


def _build_dhoti_sukhasana(cloth_mat):
    """Sculpted, smooth, spike-free white dhoti draped over crossed sukhasana legs."""
    objects = []

    # 1. Left & Right Crossed Thigh/Knee Volumes (soft rounded pillows in white cotton)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = v.co
            # Elongated soft knee/thigh cushion angled forward-outward
            lx = ux * 0.145
            ly = uy * 0.105
            lz = uz * 0.072
            # Flatten bottom slightly where leg rests on the cane mat
            if lz < -0.038:
                lz = -0.038 + (lz + 0.038) * 0.35
            # Subtle cloth fold ripples over the thigh
            fold = 0.004 * math.sin(ux * 9.0 + uz * 4.0) * max(0.0, uz + 0.4)
            # Rotate outward by 24 degrees
            ang = sign * math.radians(-24.0)
            ca, sa = math.cos(ang), math.sin(ang)
            rx = lx * ca - ly * sa
            ry = lx * sa + ly * ca
            wx = sign * 0.145 + rx
            wy = -0.088 + ry - fold
            wz = 0.082 + lz + fold * 0.5
            v.co = (wx, wy, max(0.016, wz))
        objects.append(_emit_object("Thakur_Dhoti_Knee_%s" % side, bm, cloth_mat))

    # 2. Central Lap & Pleated Front Drape bridging the crossed legs
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = v.co
        lx = ux * 0.155
        ly = uy * 0.125
        lz = uz * 0.078
        if lz < -0.055:
            lz = -0.055 + (lz + 0.055) * 0.25
        # Soft vertical front pleats
        front = max(0.0, -uy)
        pleat = 0.0045 * front * math.sin(ux * 12.0) * max(0.0, 1.0 - abs(uz))
        v.co = (lx, -0.075 + ly - pleat, max(0.016, 0.086 + lz))
    objects.append(_emit_object("Thakur_Dhoti_Center", bm, cloth_mat))

    return objects


def _build_forearms_and_hands(skin_mat):
    """Bare child forearms emerging from the shawl sleeves into two softly resting hands
    in the lap, matching Divine Glow in a Village Garden.png.
    """
    objects = []

    for side, sign in (("L", 1.0), ("R", -1.0)):
        # Forearm emerging seamlessly from inside the shawl sleeve into the palm
        pts = [
            (sign * 0.156, -0.042, 0.258),
            (sign * 0.136, -0.095, 0.210),
            (sign * 0.092, -0.148, 0.168),
            (sign * 0.042, -0.186, 0.138),
        ]
        rads = [0.031, 0.026, 0.022, 0.0175]
        objects.append(_loft_tube("Thakur_Forearm_%s" % side, pts, rads, skin_mat, sides=16))

        # Soft child palm resting on lap (overlapping wrist cleanly — zero gap!)
        hand_c = (sign * 0.038, -0.190, 0.136)
        objects.append(_ellipsoid(
            "Thakur_LapHand_%s" % side,
            hand_c,
            (0.022, 0.025, 0.011),
            skin_mat,
            rot_z=sign * math.radians(28.0),
        ))

        # 4 soft curled fingers + thumb resting gently forward-downward
        finger_offsets = (
            ("Index", -0.013, 0.024, 0.0052),
            ("Middle", -0.004, 0.027, 0.0053),
            ("Ring", 0.005, 0.025, 0.0050),
            ("Pinky", 0.013, 0.020, 0.0044),
        )
        for fname, lat, flen, frad in finger_offsets:
            fx = hand_c[0] + sign * lat - sign * 0.006
            fy = hand_c[1] - 0.016
            fz = hand_c[2] - 0.003
            fpts = [
                (fx, fy, fz),
                (fx - sign * 0.006, fy - flen * 0.55, fz - 0.006),
                (fx - sign * 0.010, fy - flen * 0.95, fz - 0.016),
            ]
            frads = [frad, frad * 0.88, frad * 0.72]
            objects.append(_loft_tube(
                "Thakur_LapFinger_%s_%s" % (side, fname),
                fpts, frads, skin_mat, sides=10,
            ))

        # Soft thumb tucked slightly inward
        tpts = [
            (hand_c[0] - sign * 0.016, hand_c[1] - 0.004, hand_c[2] - 0.001),
            (hand_c[0] - sign * 0.024, hand_c[1] - 0.018, hand_c[2] - 0.008),
        ]
        objects.append(_loft_tube(
            "Thakur_LapFinger_%s_Thumb" % side,
            tpts, [0.0060, 0.0048], skin_mat, sides=10,
        ))

    return objects


def _build_front_bare_foot(skin_mat):
    """Bare child foot resting naturally in front on the cane mat (viewer's right / +X side),
    with 5 clearly articulated child toes matching the reference.
    """
    objects = []

    # Ankle/arch/forefoot emerging seamlessly from inside the dhoti fold toward +X (viewer's right)
    foot_pts = [
        (-0.045, -0.145, 0.044),
        (0.015, -0.180, 0.042),
        (0.070, -0.198, 0.039),
        (0.112, -0.202, 0.035),
    ]
    foot_rads = [0.024, 0.026, 0.027, 0.024]
    objects.append(_loft_tube("Thakur_FrontFoot_Main", foot_pts, foot_rads, skin_mat, sides=18))

    # 5 articulated toes curving gently forward-right on the mat
    # Big toe on top/inner side, pinky toe on outer/lower side (matching ref!)
    toe_specs = (
        (1, 0.022, 0.0082, 0.014, 0.008),   # Big toe
        (2, 0.020, 0.0062, 0.005, 0.004),
        (3, 0.018, 0.0056, -0.004, 0.000),
        (4, 0.015, 0.0050, -0.012, -0.003),
        (5, 0.012, 0.0044, -0.019, -0.006), # Little toe
    )
    for idx, tlen, trad, dz, dy_off in toe_specs:
        base = (0.116, -0.202 + dy_off, 0.035 + dz * 0.55)
        mid = (base[0] + tlen * 0.58, base[1] - 0.006, base[2] - 0.002)
        tip = (base[0] + tlen, base[1] - 0.011, max(0.020, base[2] - 0.006))
        objects.append(_loft_tube(
            "Thakur_FrontToe_%d" % idx,
            [base, mid, tip],
            [trad, trad * 0.90, trad * 0.78],
            skin_mat,
            sides=10,
        ))

    return objects


def build_garment():
    """Build clean uttoriyo, crossed-leg dhoti, bare forearms/hands, and bare front foot."""
    if bpy is None or bmesh is None:
        raise RuntimeError("mesh_garment.build_garment() must run inside Blender 5.3.")
    if getattr(bpy.context, "mode", "OBJECT") != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    _purge_garments()

    cloth = _get_or_create_material("M_Ghibli_Cloth_White", CLOTH_RGB, CLOTH_ROUGHNESS)
    skin = _get_or_create_material("M_Ghibli_Skin", SKIN_RGB, SKIN_ROUGHNESS)

    objects = []
    objects.append(_build_inner_torso_wrap(cloth))
    objects.append(_build_shawl_panel("L", 1.0, cloth))
    objects.append(_build_shawl_panel("R", -1.0, cloth))
    objects.append(_build_back_shawl_bridge(cloth))
    objects.extend(_build_dhoti_sukhasana(cloth))
    objects.extend(_build_forearms_and_hands(skin))
    objects.extend(_build_front_bare_foot(skin))
    return objects
