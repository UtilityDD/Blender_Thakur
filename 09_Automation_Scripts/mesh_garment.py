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
    """Traditional Indian inner white cotton wrap crossing diagonally over the chest
    from character-left shoulder (+X, viewer's right) down-right (-X, viewer's left),
    with 3 crisp hand-sculpted diagonal folds and clean collarbone V-skin opening.
    """
    bm = bmesh.new()
    nu, nv = 48, 36
    nu, nv = 52, 38
    grid = []
    for j in range(nv):
        v = j / (nv - 1)  # 0 = waist/lap (z=0.14), 1 = upper chest/shoulder (z=0.49)
        v = j / (nv - 1)  # 0 = lap/waist (z=0.125), 1 = upper chest/shoulder (z=0.468)
        row = []
        for i in range(nu):
            ang = 2.0 * math.pi * i / nu  # 0 = +X, pi/2 = +Y (back), -pi/2 = -Y (front)
            ca, sa = math.cos(ang), math.sin(ang)
            front = max(0.0, -sa)

            # Soft tapered child torso profile with snug upper chest wrap (no gap!)
            rx = _lerp(0.118, 0.098, _smoothstep(v))
            ry = _lerp(0.095, 0.070, _smoothstep(v))
            rx = _lerp(0.122, 0.096, _smoothstep(v))
            ry = _lerp(0.098, 0.072, _smoothstep(v))
            yc = _lerp(-0.018, -0.015, v)

            # Diagonal neckline dip on the front: higher on character-left (+X), lower on right (-X)
            diag_dip = front * _smoothstep((v - 0.45) / 0.55) * (0.088 * _clamp((0.45 - ca) / 1.25))
            z = _lerp(0.135, 0.478, v) - diag_dip
            # Authentic IMAGE B diagonal neckline: high on character-left (+X), sweeping cleanly down on right (-X)
            diag_dip = front * _smoothstep((v - 0.36) / 0.64) * (0.115 * _clamp((0.55 - ca) / 1.25))
            z = _lerp(0.125, 0.468, v) - diag_dip

            # Layered hand-sculpted Studio Ghibli diagonal cotton pleats across chest & waist
            diag_u = v * 4.4 + ca * 1.55
            fold_primary = 0.0105 * math.sin(diag_u * math.pi)
            fold_secondary = 0.0045 * math.sin(diag_u * math.pi * 2.0 + 0.8)
            waist_gather = 0.0040 * (1.0 - v) * math.sin(ca * 7.0)
            # 3 crisp diagonal cotton wrap pleats sweeping across chest (matching IMAGE B)
            diag_u = v * 4.8 + ca * 1.85
            fold_primary = 0.0125 * math.sin(diag_u * math.pi)
            fold_secondary = 0.0050 * math.sin(diag_u * math.pi * 2.0 + 0.6)
            waist_gather = 0.0045 * (1.0 - v) * math.sin(ca * 7.5)
            fold = front * math.sin(v * math.pi) * (fold_primary + fold_secondary) + front * waist_gather

            x = ca * rx
            y = yc + sa * (ry + fold)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    _bridge_grid(bm, grid, wrap_u=True)
    # Cap bottom cleanly
    bot = bm.verts.new((0.0, -0.015, 0.135))
    bot = bm.verts.new((0.0, -0.015, 0.125))
    for i in range(nu):
        i2 = (i + 1) % nu
        bm.faces.new((bot, grid[0][i2], grid[0][i]))

    return _emit_object("Thakur_Uttoriyo_Inner", bm, cloth_mat, solidify=0.006)


def _build_shawl_panel(side, sign, cloth_mat):
    """Natural Studio Ghibli outer uttoriyo shawl panel draping smoothly over a
    slender child shoulder and upper arm, opening cleanly at the elbow cuff so the
    bare forearm emerges organically (never poking through a flat wall).
    """Authentic IMAGE B flowing outer white cotton uttoriyo shawl panel:
    - Soft rounded rolled collar fold hugging each side of the neck (NO upturned boxy funnel!)
    - Naturally sloped child shoulders draping all the way down over elbows onto the knees
    - Smooth rounded lower drape opening so bare wrists/hands emerge cleanly into central lap
    """
    bm = bmesh.new()
    nu, nv = 24, 34
    nu, nv = 28, 38
    grid = []

    for j in range(nv):
        v = j / (nv - 1)  # 0 = back hem, 0.34 = top of shoulder, 1.0 = sleeve cuff / lap drape
        v = j / (nv - 1)  # 0 = back hem, 0.34 = shoulder crest, 1.0 = lower elbow/knee drape
        row = []
        for i in range(nu):
            u = i / (nu - 1)  # 0 = inner collar edge, 1 = outer sleeve/arm edge
            u = i / (nu - 1)  # 0 = inner rolled collar/lap edge, 1 = outer shoulder/sleeve edge

            if v <= 0.35:
                # Back to softly sloping natural child shoulder
                t = _smoothstep(v / 0.35)
                shoulder_slope = 0.072 * (u ** 1.30) * t
                z = _lerp(0.16, 0.492, t) - shoulder_slope
                y = _lerp(0.112, -0.006, t) - 0.015 * u
                x_in = sign * _lerp(0.016, 0.044, t)
                x_out = sign * _lerp(0.145, 0.142, t)
            if v <= 0.34:
                t = _smoothstep(v / 0.34)
                shoulder_slope = 0.068 * (u ** 1.35) * t
                z = _lerp(0.15, 0.478, t) - shoulder_slope
                y = _lerp(0.112, -0.010, t) - 0.014 * u
                x_in = sign * _lerp(0.022, 0.046, t)
                x_out = sign * _lerp(0.145, 0.148, t)
            else:
                # Shoulder draping naturally over upper arm into an open elbow cuff
                t = (v - 0.35) / 0.65  # 0 = shoulder, 1 = sleeve cuff / lower drape
                t = (v - 0.34) / 0.66  # 0 = shoulder crest, 1 = lower sleeve/knee hem
                ts = _smoothstep(t)

                # Inner edge frames the V-neckline and drapes neatly along the torso
                x_in = sign * _lerp(0.044, 0.088, _smoothstep(min(1.0, t * 1.30)))
                # Natural child arm silhouette (NOT a wide dome!): gentle flare toward elbow cuff
                arm_curve = math.sin(t * math.pi) * 0.032 + _smoothstep((t - 0.45) / 0.55) * 0.052
                x_out = sign * (0.140 + arm_curve)
                # Inner vertical shawl edge frames the collarbone V cleanly and drapes down to lap
                x_in = sign * _lerp(0.046, 0.082, _smoothstep(min(1.0, t * 1.15)))
                # Generous flowing outer silhouette widening smoothly toward elbows/knees (matching IMAGE B!)
                flare = math.sin(t * math.pi * 0.85) * 0.042 + _smoothstep((t - 0.30) / 0.70) * 0.088
                x_out = sign * (0.148 + flare)

                # Z drops from collar (0.490) to lap (0.150) inside, and ends at clean open elbow cuff (0.248) outside
                z_in = _lerp(0.490, 0.152, ts)
                z_out = _lerp(0.422, 0.248, ts)
                z = _lerp(z_in, z_out, u)
                # Reaches cleanly down to lap/knee level (z ~ 0.145 inside, 0.165 outside — NO jagged cutout!)
                z_in = _lerp(0.478, 0.142, ts)
                z_out = _lerp(0.410, 0.168, ts)
                # Gentle curved bottom cuff arch over the emerging forearm/wrist
                cuff_lift = _smoothstep((t - 0.72) / 0.28) * math.sin(u * math.pi) * 0.024
                z = _lerp(z_in, z_out, u) + cuff_lift

                # Y wraps over upper arm; arches slightly forward at cuff opening so forearm sits cleanly inside
                cuff_arch = _smoothstep((t - 0.55) / 0.45) * math.sin(u * math.pi) * 0.022
                y_in = _lerp(-0.024, -0.116, _smoothstep(min(1.0, t * 1.25)))
                y_out = _lerp(-0.020, -0.055, ts) - 0.028 * math.sin(t * math.pi)
                y_in = _lerp(-0.026, -0.128, _smoothstep(min(1.0, t * 1.15)))
                y_out = _lerp(-0.022, -0.072, ts) - 0.026 * math.sin(t * math.pi)
                cuff_arch = _smoothstep((t - 0.58) / 0.42) * math.sin(u * math.pi) * 0.026
                y = _lerp(y_in, y_out, u) - cuff_arch

            x = _lerp(x_in, x_out, u)

            # Crisp Ghibli vertical drapery folds along the hanging shawl
            hang = _smoothstep((v - 0.36) / 0.24)
            fold = 0.0085 * hang * math.sin(u * math.pi * 3.0 + sign * 0.5) * math.sin(u * math.pi)
            y -= fold
            z += abs(fold) * 0.25
            # Soft rolled lapel thickness along inner edge (u < 0.22) + diagonal elbow crease folds
            lapel_roll = math.sin(min(1.0, u / 0.22) * math.pi) * 0.012 if (v > 0.34 and u < 0.22) else 0.0
            hang = _smoothstep((v - 0.34) / 0.22)
            vert_fold = 0.008 * hang * math.sin(u * math.pi * 2.5 + sign * 0.4) * math.sin(u * math.pi)
            elbow_fold = 0.009 * _smoothstep((v - 0.65) / 0.35) * math.sin((v * 5.0 - u * 1.8) * math.pi) * u
            y -= (lapel_roll + vert_fold + elbow_fold)
            z += abs(vert_fold) * 0.22

            # Ensure inner edge stays cleanly in front of the inner chest wrap
            if v > 0.36 and u < 0.35:
                y -= 0.014 * (1.0 - u / 0.35) * math.sin(min(1.0, (v - 0.36) / 0.64) * math.pi)

            row.append(bm.verts.new((x, y, max(0.018, z))))
        grid.append(row)

    _bridge_grid(bm, grid, wrap_u=False)
    return _emit_object("Thakur_Uttoriyo_Shawl_%s" % side, bm, cloth_mat, solidify=0.007)


def _build_shawl_collar_and_tails(cloth_mat):
    """Graceful curved cloth tails resting softly on the woven cane mat outside
    both knees (matching reference without protruding collar tubes or pointy skis).
    """
    objects = []

    # Soft organic draped cloth pools resting on the mat outside each knee
    for side, sign in (("L", 1.0), ("R", -1.0)):
        bm = bmesh.new()
        nu, nv = 16, 14
        grid = []
        for j in range(nv):
            v = j / (nv - 1)  # 0 = tucked against knee, 1 = soft rounded outer hem on mat
            vs = _smoothstep(v)
            row = []
            for i in range(nu):
                u = i / (nu - 1) - 0.5  # -0.5 front .. +0.5 back
                # Soft rounded drape profile (curved tip, never a sharp ski!)
                round_tip = math.sqrt(max(0.05, 1.0 - (2.0 * u) ** 2 * 0.65))
                x = sign * _lerp(0.195, 0.305 + 0.035 * round_tip, vs)
                y_span = _lerp(0.15, 0.085, vs)
                y = _lerp(-0.058, -0.072, vs) + u * y_span
                z_base = _lerp(0.095, 0.019, vs ** 0.72)
                fold = 0.006 * math.sin(v * math.pi) * math.cos(u * math.pi * 2.5)
                z = max(0.018, z_base + fold * (1.0 - 0.6 * vs))
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)
        _bridge_grid(bm, grid, wrap_u=False)
        objects.append(_emit_object("Thakur_Uttoriyo_Tail_%s" % side, bm, cloth_mat, solidify=0.005))

    return objects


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
    """Sculpted, organically wrapped white cotton dhoti over crossed sukhasana legs
    matching IMAGE B (fuller rounded thighs, natural cloth creases, soft floor pooling).
    """
    objects = []

    # 1. Left & Right Crossed Thigh/Knee Volumes (soft rounded pillows in white cotton)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
        bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=24, radius=1.0)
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
            lx = ux * 0.152
            ly = uy * 0.118
            lz = uz * 0.088
            if lz < -0.044:
                lz = -0.044 + (lz + 0.044) * 0.32
            # Natural knee & shin wrap folds
            fold = 0.0065 * math.sin(ux * 8.5 + uz * 4.5) * max(0.0, uz + 0.45)
            ang = sign * math.radians(-22.0)
            ca, sa = math.cos(ang), math.sin(ang)
            rx = lx * ca - ly * sa
            ry = lx * sa + ly * ca
            wx = sign * 0.145 + rx
            wy = -0.088 + ry - fold
            wz = 0.082 + lz + fold * 0.5
            wx = sign * 0.150 + rx
            wy = -0.092 + ry - fold
            wz = 0.092 + lz + fold * 0.45
            v.co = (wx, wy, max(0.016, wz))
        objects.append(_emit_object("Thakur_Dhoti_Knee_%s" % side, bm, cloth_mat))

    # 2. Central Lap & Pleated Front Drape bridging the crossed legs
    # Central lap & folded shin bridge
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
    bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=24, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = v.co
        lx = ux * 0.155
        ly = uy * 0.125
        lz = uz * 0.078
        if lz < -0.055:
            lz = -0.055 + (lz + 0.055) * 0.25
        # Soft vertical front pleats
        lx = ux * 0.162
        ly = uy * 0.132
        lz = uz * 0.086
        if lz < -0.058:
            lz = -0.058 + (lz + 0.058) * 0.24
        front = max(0.0, -uy)
        pleat = 0.0045 * front * math.sin(ux * 12.0) * max(0.0, 1.0 - abs(uz))
        v.co = (lx, -0.075 + ly - pleat, max(0.016, 0.086 + lz))
        pleat = 0.006 * front * math.sin(ux * 11.0 + uz * 3.0) * max(0.0, 1.0 - abs(uz))
        v.co = (lx, -0.078 + ly - pleat, max(0.016, 0.092 + lz))
    objects.append(_emit_object("Thakur_Dhoti_Center", bm, cloth_mat))

    return objects


def _build_forearms_and_hands(skin_mat):
    """Detailed bare child forearms, wrists, sculpted palms (with thumb pad),
    and 4-segment articulated curved fingers resting softly in the lap.
    """Relaxed child wrists & hands emerging softly from beneath the flowing shawl cuffs
    and resting gently together in the central lap (matching IMAGE B's inward finger curve).
    """
    objects = []

    for side, sign in (("L", 1.0), ("R", -1.0)):
        # Smooth anatomical forearm with subtle elbow curve & gentle wrist taper
        # Forearm emerging lower from beneath the relaxed shawl sleeve into central lap
        pts = [
            (sign * 0.158, -0.038, 0.264),
            (sign * 0.142, -0.082, 0.222),
            (sign * 0.112, -0.128, 0.184),
            (sign * 0.075, -0.164, 0.154),
            (sign * 0.042, -0.186, 0.138),
            (sign * 0.152, -0.064, 0.218),
            (sign * 0.130, -0.102, 0.186),
            (sign * 0.098, -0.142, 0.158),
            (sign * 0.064, -0.174, 0.138),
            (sign * 0.036, -0.194, 0.126),
        ]
        rads = [0.032, 0.0285, 0.0245, 0.0205, 0.0170]
        rads = [0.029, 0.026, 0.0225, 0.0195, 0.0165]
        objects.append(_loft_tube("Thakur_Forearm_%s" % side, pts, rads, skin_mat, sides=20))

        # Sculpted child palm + soft thumb-base pad (thenar eminence)
        hand_c = (sign * 0.038, -0.192, 0.136)
        # Sculpted child hand resting gently inward toward lap center
        hand_c = (sign * 0.030, -0.200, 0.122)
        objects.append(_ellipsoid(
            "Thakur_LapHand_%s" % side,
            hand_c,
            (0.0235, 0.0265, 0.0115),
            (0.022, 0.025, 0.0115),
            skin_mat,
            rot_z=sign * math.radians(26.0),
            rot_z=sign * math.radians(38.0),
        ))

        # 4 articulated child fingers (knuckle -> proximal -> middle -> rounded fingertip pad)
        # 4 gently curved child fingers angling softly inward/downward together (NO stiff splayed prongs!)
        finger_offsets = (
            ("Index", -0.014, 0.027, 0.0053),
            ("Middle", -0.0045, 0.030, 0.0054),
            ("Ring", 0.005, 0.0275, 0.0050),
            ("Pinky", 0.0135, 0.022, 0.0044),
            ("Index", -0.012, 0.024, 0.0050),
            ("Middle", -0.0035, 0.0265, 0.0051),
            ("Ring", 0.0045, 0.024, 0.0048),
            ("Pinky", 0.0115, 0.0195, 0.0042),
        )
        for fname, lat, flen, frad in finger_offsets:
            fx = hand_c[0] + sign * lat - sign * 0.005
            fy = hand_c[1] - 0.017
            fx = hand_c[0] + sign * lat - sign * 0.006
            fy = hand_c[1] - 0.015
            fz = hand_c[2] - 0.002
            fpts = [
                (fx, fy, fz),
                (fx - sign * 0.004, fy - flen * 0.36, fz - 0.003),
                (fx - sign * 0.008, fy - flen * 0.72, fz - 0.009),
                (fx - sign * 0.011, fy - flen * 1.00, fz - 0.017),
                (fx - sign * 0.006, fy - flen * 0.34, fz - 0.005),
                (fx - sign * 0.012, fy - flen * 0.66, fz - 0.013),
                (fx - sign * 0.016, fy - flen * 0.88, fz - 0.022),
            ]
            frads = [frad * 1.04, frad * 0.94, frad * 0.84, frad * 0.68]
            frads = [frad * 1.02, frad * 0.94, frad * 0.84, frad * 0.70]
            objects.append(_loft_tube(
                "Thakur_LapFinger_%s_%s" % (side, fname),
                fpts, frads, skin_mat, sides=12,
            ))

        # Articulated 3-point thumb tucked naturally beside the index finger
        tpts = [
            (hand_c[0] - sign * 0.015, hand_c[1] - 0.003, hand_c[2] - 0.001),
            (hand_c[0] - sign * 0.021, hand_c[1] - 0.013, fz - 0.004),
            (hand_c[0] - sign * 0.025, hand_c[1] - 0.022, fz - 0.010),
            (hand_c[0] - sign * 0.013, hand_c[1] - 0.004, hand_c[2] - 0.001),
            (hand_c[0] - sign * 0.019, hand_c[1] - 0.012, hand_c[2] - 0.006),
            (hand_c[0] - sign * 0.022, hand_c[1] - 0.020, hand_c[2] - 0.012),
        ]
        objects.append(_loft_tube(
            "Thakur_LapFinger_%s_Thumb" % side,
            tpts, [0.0066, 0.0058, 0.0046], skin_mat, sides=12,
            tpts, [0.0062, 0.0055, 0.0045], skin_mat, sides=12,
        ))

    return objects


def _build_front_bare_foot(skin_mat):
    """Anatomically sculpted bare child foot (tapered ankle, medial arch, broader
    forefoot cushion, and 5 naturally fanned child toes with rounded pads).
    """
    objects = []

    # Sculpted ankle -> midfoot arch -> broader forefoot ball
    bm = bmesh.new()
    stations = (
        (-0.052, -0.142, 0.044, 0.022, 0.021),
        (-0.005, -0.168, 0.043, 0.025, 0.022),
        (0.048, -0.190, 0.040, 0.029, 0.020),
        (0.095, -0.200, 0.036, 0.032, 0.017),
        (0.118, -0.202, 0.033, 0.028, 0.014),
    )
    sides = 24
    rings = []
    for sx, sy, sz, ry, rz in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ly = math.cos(ang) * ry
            lz = math.sin(ang) * rz
            # Gently flatten sole against the cane mat
            if lz < -0.010:
                lz = -0.010 + (lz + 0.010) * 0.45
            ring.append(bm.verts.new((sx, sy + ly, max(0.017, sz + lz))))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    c0 = bm.verts.new((stations[0][0], stations[0][1], stations[0][2]))
    c1 = bm.verts.new((stations[-1][0] + 0.006, stations[-1][1], stations[-1][2]))
    for i in range(sides):
        i2 = (i + 1) % sides
        bm.faces.new((c0, rings[0][i2], rings[0][i]))
        bm.faces.new((c1, rings[-1][i], rings[-1][i2]))
    objects.append(_emit_object("Thakur_FrontFoot_Main", bm, skin_mat))

    # 5 organically shaped child toes (wider big toe + gentle rounded toe pads)
    toe_specs = (
        (1, 0.025, 0.0092, 0.016, 0.012),   # Big toe
        (2, 0.023, 0.0066, 0.006, 0.004),
        (3, 0.020, 0.0058, -0.004, -0.004),
        (4, 0.017, 0.0052, -0.012, -0.011),
        (5, 0.013, 0.0046, -0.019, -0.017), # Little toe
    )
    for idx, tlen, trad, dz, dy_off in toe_specs:
        base = (0.116, -0.200 + dy_off, 0.034 + dz * 0.42)
        knuckle = (base[0] + tlen * 0.45, base[1] - 0.004, base[2] - 0.001)
        pad = (base[0] + tlen * 0.85, base[1] - 0.008, max(0.019, base[2] - 0.004))
        tip = (base[0] + tlen, base[1] - 0.010, max(0.019, base[2] - 0.006))
        objects.append(_loft_tube(
            "Thakur_FrontToe_%d" % idx,
            [base, knuckle, pad, tip],
            [trad, trad * 0.94, trad * 0.98, trad * 0.72],
            skin_mat,
            sides=12,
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
    objects.extend(_build_shawl_collar_and_tails(cloth))
    objects.append(_build_back_shawl_bridge(cloth))
    objects.extend(_build_dhoti_sukhasana(cloth))
    objects.extend(_build_forearms_and_hands(skin))
    objects.extend(_build_front_bare_foot(skin))
    return objects
