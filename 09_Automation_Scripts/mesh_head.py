"""Hero-quality Studio Ghibli-style seated child head, face, and hair for Balak Thakur (age 6).

Closely matches Divine Glow in a Village Garden.png:
- Full, soft, rounded 6-year-old child cheeks and gentle oval chin
- Serene, soulful Ghibli almond eyes: larger warm-brown iris touching the upper lid
  (calm compassionate gaze, never startled), upper-iris depth shadow, amber lower-iris glow,
  gracefully tapered dark upper lash line, subtle lower outer lid accent, double-eyelid crease,
  and crisp dual catchlights
- Fuller, softer, gently arched dark-brown eyebrows sitting naturally above the crease
- Refined low-profile anime child nose with tiny subtle nostril accents
- Warm, serene gentle smile with soft corner dimples and lower-lip shadow crescent
- Cute rounded child ears with delicate inner-ear contour lines
- Lush layered short dark-brown hair with crisp side part (+X), combed-over forehead swoop,
  and soft feathered temple locks

Blender 5.3. Meters, +Z up, character faces -Y, floor z = 0, character-left is +X.
Importing this module does not build anything. Call build_head().
"""

import math

try:
    import bpy
    import bmesh
except ImportError:
    bpy = None
    bmesh = None


HEAD_CENTER = (0.0, -0.020, 0.602)
HEAD_SCALE = (0.088, 0.090, 0.106)
HEAD_CENTER = (0.0, -0.020, 0.598)
HEAD_SCALE = (0.083, 0.088, 0.111)

SKIN = (0.94, 0.72, 0.50)
HAIR = (0.14, 0.08, 0.05)
BROW = (0.11, 0.065, 0.040)
LASH = (0.07, 0.04, 0.025)
SCLERA = (0.98, 0.96, 0.92)
IRIS = (0.16, 0.08, 0.038)
IRIS_DARK = (0.08, 0.04, 0.02)
IRIS_GLOW = (0.40, 0.22, 0.09)
PUPIL = (0.022, 0.015, 0.012)
MOUTH = (0.48, 0.22, 0.16)
LIP_SOFT = (0.82, 0.52, 0.39)
NOSE_SHADOW = (0.64, 0.36, 0.21)
EAR_DETAIL = (0.68, 0.40, 0.24)


def build_head():
    """Build the hero seated child's head, face, hair, and neck. Return a list of objects."""
    if bpy is None or bmesh is None:
        raise RuntimeError("mesh_head.build_head() must run inside Blender 5.3.")

    _purge_old_head()

    skin = _mat("M_Ghibli_Skin", SKIN, 0.55)
    hair = _mat("M_Ghibli_Hair", HAIR, 0.45)
    brow = _mat("M_Brow", BROW, 0.50)
    lash = _mat("M_Lash", LASH, 0.45)
    sclera = _mat("M_Eye_Sclera", SCLERA, 0.20)
    iris = _mat("M_Eye_Iris", IRIS, 0.22)
    iris_dark = _mat("M_Eye_Iris_Dark", IRIS_DARK, 0.20)
    iris_glow = _mat("M_Eye_Iris_Glow", IRIS_GLOW, 0.25)
    pupil = _mat("M_Eye_Pupil", PUPIL, 0.15)
    shine = _emit("M_Eye_Highlight", (1.0, 0.99, 0.96), 2.6)
    mouth = _mat("M_Mouth", MOUTH, 0.50)
    lip_soft = _mat("M_Lip_Soft", LIP_SOFT, 0.55)
    nose_sh = _mat("M_Nose_Shadow", NOSE_SHADOW, 0.60)
    ear_det = _mat("M_Ear_Detail", EAR_DETAIL, 0.60)

    objects = []
    objects.append(_head_shell("Thakur_Head", HEAD_SCALE, skin))
    objects.append(_neck_and_collar("Thakur_Neck", skin))
    objects.append(_smooth_hair_cap("Thakur_Hair_Cap", hair))
    objects.append(_hair_forehead_swoop("Thakur_Hair_Swoop", hair))

    for side, sign in (("L", 1.0), ("R", -1.0)):
        objects.extend(_eye(side, sign, sclera, iris, iris_dark, iris_glow, pupil, shine, lash))
        objects.append(_brow(side, sign, brow))
        objects.extend(_ear(side, sign, skin, ear_det))
        objects.append(_temple_lock(side, sign, hair))

    objects.extend(_nose(skin, nose_sh))
    objects.extend(_mouth(mouth, lip_soft))
    return objects


def _purge_old_head():
    prefixes = (
        "Thakur_Head",
        "Thakur_Neck",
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
    for obj in list(bpy.data.objects):
        if any(obj.name == p or obj.name.startswith(p) for p in prefixes):
            mesh = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh is not None and mesh.users == 0:
                bpy.data.meshes.remove(mesh)


def _clamp(t, lo=0.0, hi=1.0):
    return lo if t < lo else hi if t > hi else t


def _smoothstep(edge0, edge1, x):
    if edge0 == edge1:
        return 0.0
    t = _clamp((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def _shape_skull(x, y, z):
    """Sculpt a unit sphere into the exact Studio Ghibli 6-year-old oval head
    matching Divine Glow in a Village Garden.png:
    - Broad, smooth forehead & temples
    - Sleek lower cheeks tapering gracefully to a soft delicate oval chin (zero bulbous pear jaw!)
    """
    # Broad, clean forehead & temples (z > 0.05)
    upper = _smoothstep(-0.05, 0.55, z)
    x = x * (1.0 + 0.045 * upper)

    # Graceful Studio Ghibli oval jaw taper from cheek level down to delicate chin
    jaw = _smoothstep(0.05, -0.95, z)
    x = x * (1.0 - 0.285 * (jaw ** 1.35))
    y = y * (1.0 - 0.10 * jaw)

    # Very subtle soft child cheek contour (never puffy/pear-shaped!)
    front = max(0.0, -y)
    cheek_band = math.exp(-((z + 0.18) ** 2) / 0.12)
    cheek_side = math.exp(-((abs(x) - 0.52) ** 2) / 0.18)
    x = x * (1.0 + 0.025 * cheek_band * front)
    y -= 0.022 * cheek_band * cheek_side * front

    # Soft gently rounded child chin
    if z < -0.58 and y < 0.0:
        chin = _smoothstep(-0.58, -0.98, z) * math.exp(-(x * x) / 0.18)
        y -= 0.025 * chin
        z += 0.012 * chin

    if y < 0.0:
        y = y * 0.88 - 0.010

    # Broad, rounded upper crown (never conical/pointy!)
    if z > 0.25:
        crown = _smoothstep(0.25, 1.0, z)
        x = x * (1.0 + 0.055 * (1.0 - crown))
        z = z * (1.0 + 0.02 * (1.0 - crown))

    return x, y, z


def _to_world(x, y, z, scale):
    sx, sy, sz = scale
    return (
        HEAD_CENTER[0] + x * sx,
        HEAD_CENTER[1] + y * sy,
        HEAD_CENTER[2] + z * sz,
    )


def _face_y_at(wx, wz):
    ux = (wx - HEAD_CENTER[0]) / HEAD_SCALE[0]
    uz = (wz - HEAD_CENTER[2]) / HEAD_SCALE[2]
    r2 = ux * ux + uz * uz
    uy = -math.sqrt(max(0.02, 1.0 - min(0.96, r2)))
    _sx, sy, _sz = _shape_skull(ux, uy, uz)
    return HEAD_CENTER[1] + sy * HEAD_SCALE[1]


def _head_shell(name, scale, material):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=44, radius=1.0)
    for v in bm.verts:
        x, y, z = _shape_skull(*v.co)
        v.co = _to_world(x, y, z, scale)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit_object(name, bm, material)


def _neck_and_collar(name, material):
    """Short, natural 6-year-old child neck tucked cleanly inside the chest wrap."""
    """Natural 6-year-old child neck & collarbone V-base matching IMAGE B."""
    bm = bmesh.new()
    stations = (
        (0.395, -0.014, 0.078, 0.046),
        (0.435, -0.016, 0.064, 0.044),
        (0.468, -0.017, 0.046, 0.038),
        (0.495, -0.017, 0.036, 0.035),
        (0.525, -0.017, 0.035, 0.035),
        (0.555, -0.018, 0.038, 0.037),
        (0.395, -0.014, 0.082, 0.048),
        (0.432, -0.016, 0.066, 0.044),
        (0.462, -0.017, 0.044, 0.036),
        (0.490, -0.017, 0.034, 0.034),
        (0.518, -0.017, 0.033, 0.034),
        (0.548, -0.018, 0.036, 0.036),
    )
    sides = 28
    rings = []
    for z, yc, rx, ry in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ring.append(bm.verts.new((math.cos(ang) * rx, yc + math.sin(ang) * ry, z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    bot = bm.verts.new((0.0, stations[0][1], stations[0][0]))
    top = bm.verts.new((0.0, stations[-1][1], stations[-1][0]))
    for i in range(sides):
        i2 = (i + 1) % sides
        bm.faces.new((bot, rings[0][i2], rings[0][i]))
        bm.faces.new((top, rings[-1][i], rings[-1][i2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit_object(name, bm, material)


def _hairline_phi_at(theta):
    """Continuous smooth polar angle phi of the hairline:
    Natural curved forehead sweep with soft side-part on character-left (+X),
    and neat taper down to the temples and nape (zero boxy corner step).
    """Continuous smooth polar angle phi of the hairline matching IMAGE B:
    - Tall open child forehead with soft diagonal sweep from side part (+X, viewer's right)
    - Crisp side-part notch at +0.58 rad
    - Neat tapered sideburns hugging the temples just in front of the ears
    """
    t = math.atan2(math.sin(theta), math.cos(theta))
    at = abs(t)

    front_to_side = _smoothstep(0.48, 1.32, at)
    side_to_back = _smoothstep(1.32, 2.35, at)
    # Open, clean child forehead above eyebrows (0.78 instead of 0.90) + smooth temple curve
    phi = 0.78 + 0.80 * front_to_side + 0.60 * side_to_back
    front_to_side = _smoothstep(0.46, 1.30, at)
    side_to_back = _smoothstep(1.30, 2.35, at)
    phi = 0.72 + 0.82 * front_to_side + 0.62 * side_to_back

    # Gentle natural sweep from side part (+X) across forehead toward -X
    forehead_sweep = 0.035 * math.exp(-((t + 0.22) ** 2) / 0.36)
    part_notch = -0.095 * math.exp(-((t - 0.54) ** 2) / 0.028)
    sideburn = 0.11 * math.exp(-((at - 1.34) ** 2) / 0.035)
    # Gentle swept forehead curve from side-part (+X) angling softly toward -X
    forehead_sweep = 0.065 * math.exp(-((t + 0.30) ** 2) / 0.34)
    part_notch = -0.145 * math.exp(-((t - 0.58) ** 2) / 0.022)
    sideburn = 0.14 * math.exp(-((at - 1.32) ** 2) / 0.028)

    return phi + forehead_sweep + part_notch + sideburn


def _smooth_hair_cap(name, material):
    """Lush, full, softly combed short dark-espresso hair dome with natural
    side-part crease and subtle combed strand waves catching the golden backlight.
    """Layered short dark-brown hair dome matching IMAGE B:
    - Tighter sculpted temple sides (not a wide mushroom helmet!)
    - Distinct side-part channel (+X) & asymmetric combed crown sweep
    - Individual sculpted strand grooves catching warm morning rim light
    """
    bm = bmesh.new()
    nu = 96
    nv = 32
    hair_scale = (HEAD_SCALE[0] * 1.155, HEAD_SCALE[1] * 1.135, HEAD_SCALE[2] * 1.115)
    nv = 34
    hair_scale = (HEAD_SCALE[0] * 1.078, HEAD_SCALE[1] * 1.095, HEAD_SCALE[2] * 1.135)

    apex_x, apex_y, apex_z = _shape_skull(0.0, 0.0, 1.0)
    apex_co = _to_world(apex_x * 1.01, apex_y * 1.01, apex_z * 1.01, hair_scale)
    apex = bm.verts.new((apex_co[0], apex_co[1], apex_co[2] + 0.003))
    apex = bm.verts.new((apex_co[0], apex_co[1], apex_co[2] + 0.004))

    rings = []
    for j in range(1, nv):
        v = j / (nv - 1)
        ring = []
        for i in range(nu):
            theta = (2.0 * math.pi * i / nu) - math.pi
            phi_max = _hairline_phi_at(theta)
            phi = v * phi_max

            sp, cp = math.sin(phi), math.cos(phi)
            ux = sp * math.sin(theta)
            uy = -sp * math.cos(theta)
            uz = cp

            x, y, z = _shape_skull(ux, uy, uz)

            t_norm = math.atan2(math.sin(theta), math.cos(theta))
            # Smooth natural side-part channel on character-left (+X, t ~ +0.54)
            part_groove = math.exp(-((t_norm - 0.54) ** 2) / 0.014) * _smoothstep(0.14, 0.90, v)
            # Full combed-over volume on main crown sweeping toward viewer's left (-X)
            combed_puff = math.exp(-((t_norm + 0.18) ** 2) / 0.65) * math.sin(v * math.pi)
            # Subtle sculpted combed strand waves for soft Ghibli highlights
            strands = 0.009 * math.sin(v * 24.0 + t_norm * 5.0) * math.sin(v * math.pi)
            # Tuck hairline edge deeply into skull so zero gap/hole appears from any side angle
            edge_tuck = _smoothstep(0.80, 1.0, v)
            # Crisp side-part valley on character-left (+X, t ~ +0.58)
            part_groove = math.exp(-((t_norm - 0.58) ** 2) / 0.011) * _smoothstep(0.10, 0.92, v)
            # Swept upper crown volume flowing from the part toward viewer's left (-X)
            combed_puff = math.exp(-((t_norm + 0.22) ** 2) / 0.58) * math.sin(v * math.pi)
            # Subtle individual hand-sculpted combed strand ridges (breaks helmet smoothness!)
            strands = (
                0.013 * math.sin(v * 28.0 + t_norm * 6.5)
                + 0.006 * math.sin(t_norm * 19.0 - v * 9.0)
            ) * math.sin(v * math.pi)
            edge_tuck = _smoothstep(0.82, 1.0, v)

            r_boost = 1.0 + 0.068 * combed_puff - 0.055 * part_groove + strands - 0.115 * edge_tuck
            r_boost = 1.0 + 0.072 * combed_puff - 0.068 * part_groove + strands - 0.095 * edge_tuck
            wx, wy, wz = _to_world(x * r_boost, y * r_boost, z * r_boost, hair_scale)
            ring.append(bm.verts.new((wx, wy, wz + 0.005)))
        rings.append(ring)

    for i in range(nu):
        i2 = (i + 1) % nu
        bm.faces.new((apex, rings[0][i], rings[0][i2]))

    for j in range(len(rings) - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            bm.faces.new((rings[j][i], rings[j + 1][i], rings[j + 1][i2], rings[j][i2]))

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _emit_object(name, bm, material)


def _hair_forehead_swoop(name, material):
    """Soft, seamlessly feathered combed-over hair strands sweeping gently across
    the upper forehead from the side part (+X) toward the left temple (-X).
    """
    bm = bmesh.new()
    nu, nv = 28, 8
    grid = []
    for j in range(nv):
        v = j / (nv - 1)
        row = []
        for i in range(nu):
            u = i / (nu - 1)
            wx = -0.072 + u * 0.118  # -0.072 .. +0.046
            # Taper smoothly to zero thickness at both ends (no boxy step!)
            end_fade = math.sin(u * math.pi) ** 0.7
            arch = math.sin((u ** 0.85) * math.pi) * 0.011
            z_top = HEAD_CENTER[2] + 0.092 + arch * 0.4
            z_bot = HEAD_CENTER[2] + 0.064 + arch + 0.010 * (u ** 1.4)
            wz = z_top * (1.0 - v) + z_bot * v
            base_y = _face_y_at(wx, wz)
            puff = math.sin(v * math.pi) * 0.009 * end_fade
            wy = base_y - 0.002 - puff
            row.append(bm.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm, grid)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _emit_object(name, bm, material)
    mod = obj.modifiers.new("SwoopSolid", "SOLIDIFY")
    mod.thickness = 0.0035
    mod.offset = -1.0
    mod.use_even_offset = False
    return obj


def _temple_lock(side, sign, material):
    """Soft tapered Ghibli hair wisp framing the temple just in front of each ear."""
    bm = bmesh.new()
    nu, nv = 6, 10
    grid = []
    for j in range(nv):
        v = j / (nv - 1)
        taper = (1.0 - v) ** 0.75
        row = []
        for i in range(nu):
            u = i / (nu - 1) - 0.5
            wz = HEAD_CENTER[2] + 0.026 - v * 0.044
            wy = -0.036 + u * 0.015 * taper + v * 0.010
            wx = sign * (0.089 - v * 0.003 + (0.25 - u * u) * 0.003)
            row.append(bm.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm, grid)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _emit_object("Thakur_Hair_Lock_%s" % side, bm, material)
    mod = obj.modifiers.new("LockSolid", "SOLIDIFY")
    mod.thickness = 0.0045
    mod.offset = -1.0
    mod.use_even_offset = False
    return obj


def _eye(side, sign, sclera_m, iris_m, iris_dark_m, iris_glow_m, pupil_m, shine_m, lash_m):
    """Soulful, serene Ghibli child eye matching Divine Glow in a Village Garden.png:
    - Larger warm-brown iris filling the almond opening (calm compassionate gaze)
    - Soft upper-iris shadow crescent + warm amber lower-iris glow
    - Tapered upper lash wing, delicate lower outer lid hint, double-eyelid crease
    """
    cx = 0.0355 * sign
    cz = HEAD_CENTER[2] - 0.0045
    face_y = _face_y_at(cx, cz)
    yaw = sign * 0.19

    objects = []

    # 1. Serene Almond Sclera (slightly wider & calmer opening, matching ref)
    objects.append(_curved_eye_patch(
        "Thakur_Eye_%s_Sclera" % side,
        cx, face_y - 0.0020, cz,
        rx=0.0218, rz=0.0116, depth=0.0050, yaw=yaw,
        material=sclera_m,
    ))

    # 2. Larger, Rich Warm-Brown Iris (fills the almond opening calmly like the ref!)
    objects.append(_curved_eye_patch(
        "Thakur_Eye_%s_Iris" % side,
        cx - 0.0008 * sign, face_y - 0.0066, cz - 0.0002,
        rx=0.0122, rz=0.0112, depth=0.0024, yaw=yaw,
        material=iris_m,
    ))

    # 3. Soft Upper-Iris Shadow Crescent (creates deep soulful anime eye depth!)
    objects.append(_curved_eye_patch(
        "Thakur_Eye_%s_IrisTop" % side,
        cx - 0.0008 * sign, face_y - 0.0080, cz + 0.0046,
        rx=0.0102, rz=0.0050, depth=0.0014, yaw=yaw,
        material=iris_dark_m,
    ))

    # 4. Warm Golden-Amber Lower-Iris Crescent
    objects.append(_curved_eye_patch(
        "Thakur_Eye_%s_IrisGlow" % side,
        cx - 0.0008 * sign, face_y - 0.0082, cz - 0.0046,
        rx=0.0086, rz=0.0046, depth=0.0014, yaw=yaw,
        material=iris_glow_m,
    ))

    # 5. Deep Dark Pupil
    objects.append(_curved_eye_patch(
        "Thakur_Eye_%s_Pupil" % side,
        cx - 0.0008 * sign, face_y - 0.0092, cz - 0.0002,
        rx=0.0064, rz=0.0064, depth=0.0014, yaw=yaw,
        material=pupil_m,
    ))

    # 6. Crisp Primary Catchlight (upper-left of each iris) + Subtle Lower-Right Sparkle
    objects.append(_ellipsoid(
        "Thakur_Eye_%s_Hi1" % side,
        (cx - 0.0048, face_y - 0.0110, cz + 0.0042),
        (0.0033, 0.0012, 0.0032),
        shine_m,
    ))
    objects.append(_ellipsoid(
        "Thakur_Eye_%s_Hi2" % side,
        (cx + 0.0040, face_y - 0.0106, cz - 0.0044),
        (0.0015, 0.0008, 0.0015),
        shine_m,
    ))

    # 7. Hand-Inked Tapered Upper Eyelash Ribbon
    objects.append(_eyelash_ribbon(side, sign, cx, cz, lash_m))

    # 8. Subtle Lower Outer Eyelid Accent Line
    objects.append(_lower_lid_accent(side, sign, cx, cz, lash_m))

    # 9. Delicate Upper Double-Eyelid Crease
    objects.append(_eyelid_crease(side, sign, cx, cz + 0.0142, lash_m))

    return objects


def _curved_eye_patch(name, cx, cy, cz, rx, rz, depth, yaw, material):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
    ca, sa = math.cos(yaw), math.sin(yaw)
    for v in bm.verts:
        x, y, z = v.co
        lx, ly, lz = x * rx, y * depth, z * rz
        v.co = (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit_object(name, bm, material)


def _eyelash_ribbon(side, sign, cx, cz, material):
    """Graceful hand-inked upper lash curve, fuller over the iris and softly tapering at ends."""
    bm = bmesh.new()
    nu, nv = 24, 4
    grid = []
    for j in range(nv):
        v = j / (nv - 1) - 0.5
        row = []
        for i in range(nu):
            u = i / (nu - 1)  # 0 = inner corner, 1 = outer corner
            ang = math.pi * (0.04 + 0.92 * u)
            lx = -sign * math.cos(ang) * 0.0222
            lz = math.sin(ang) * 0.0136
            # Thicker over top-outer arc, delicate taper at corners
            thick = 0.0032 * (0.40 + 0.85 * math.sin(u * math.pi) + 0.18 * u * (1.0 - u))
            wx = cx + lx
            wz = cz + lz + v * thick
            wy = _face_y_at(wx, wz) - 0.0058 - math.sin(u * math.pi) * 0.0034
            row.append(bm.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm, grid)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _emit_object("Thakur_Lash_%s" % side, bm, material)
    mod = obj.modifiers.new("LashThick", "SOLIDIFY")
    mod.thickness = 0.0020
    mod.offset = 0.0
    return obj


def _lower_lid_accent(side, sign, cx, cz, material):
    """Delicate thin lower-lid contour along the bottom outer half of the eye."""
    bm = bmesh.new()
    nu, nv = 14, 3
    grid = []
    for j in range(nv):
        v = j / (nv - 1) - 0.5
        row = []
        for i in range(nu):
            u = i / (nu - 1)
            ang = math.pi * (0.28 + 0.58 * u)
            lx = -sign * math.cos(ang) * 0.0195
            lz = -math.sin(ang) * 0.0124
            wx = cx + lx
            wz = cz + lz + v * 0.0009 * math.sin(u * math.pi)
            wy = _face_y_at(wx, wz) - 0.0052
            row.append(bm.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm, grid)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit_object("Thakur_LowerLid_%s" % side, bm, material)


def _eyelid_crease(side, sign, cx, cz, material):
    bm = bmesh.new()
    nu, nv = 16, 3
    grid = []
    for j in range(nv):
        v = j / (nv - 1) - 0.5
        row = []
        for i in range(nu):
            u = i / (nu - 1)
            ang = math.pi * (0.14 + 0.72 * u)
            wx = cx - sign * math.cos(ang) * 0.0190
            wz = cz + math.sin(ang) * 0.0052 + v * 0.0008
            wy = _face_y_at(wx, wz) - 0.0022
            row.append(bm.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm, grid)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit_object("Thakur_Crease_%s" % side, bm, material)


def _brow(side, sign, material):
    """Fuller, softer, serene dark-brown child eyebrows matching Divine Glow in a Village Garden.png."""
    bm = bmesh.new()
    nu, nv = 20, 4
    grid = []
    for j in range(nv):
        v = j / (nv - 1) - 0.5
        row = []
        for i in range(nu):
            u = i / (nu - 1)  # 0 = inner brow, 1 = outer tail
            wx = sign * (0.0145 + u * 0.041)
            # Gentle calm brow arc (much softer/straighter than surprised arches!)
            arch = math.sin((u ** 0.80) * math.pi) * 0.0034 - 0.0018 * (u ** 2)
            taper = 1.0 - 0.52 * (u ** 1.7)
            thick = 0.0068 * (0.82 + 0.25 * math.sin(u * math.pi)) * taper
            wz = HEAD_CENTER[2] + 0.0225 + arch + v * thick
            wy = _face_y_at(wx, wz) - 0.0032
            row.append(bm.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm, grid)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _emit_object("Thakur_Brow_%s" % side, bm, material)
    mod = obj.modifiers.new("BrowThick", "SOLIDIFY")
    mod.thickness = 0.0020
    mod.offset = 0.0
    return obj


def _ear(side, sign, skin_mat, detail_mat):
    """Cute rounded child ear with a delicate inner-ear Ghibli contour curve."""
    objects = []
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        lx, ly, lz = x * 0.0185, y * 0.0105, z * 0.0315
        if y < 0.0 and abs(z) < 0.6 and x * sign > -0.2:
            ly += 0.0032 * (1.0 - (z / 0.6) ** 2)
        # Larger, higher, naturally visible rounded child ears matching the reference
        wx = 0.084 * sign + lx + 0.0045 * sign * max(0.0, z)
        wy = -0.014 + ly + 0.004 * z
        wz = HEAD_CENTER[2] + 0.000 + lz
        v.co = (wx, wy, wz)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    objects.append(_emit_object("Thakur_Ear_%s" % side, bm, skin_mat))

    # Delicate inner-ear contour line (reads clearly in front & 3/4 views like the ref!)
    bm_d = bmesh.new()
    nu, nv = 12, 3
    grid = []
    for j in range(nv):
        vv = j / (nv - 1) - 0.5
        row = []
        for i in range(nu):
            u = i / (nu - 1)
            ang = math.pi * (0.15 + 0.72 * u)
            wx = sign * (0.094 + math.sin(ang) * 0.005) + vv * 0.0008
            wz = HEAD_CENTER[2] - 0.015 + math.cos(ang) * 0.012
            wy = -0.0185
            row.append(bm_d.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm_d, grid)
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    objects.append(_emit_object("Thakur_EarDetail_%s" % side, bm_d, detail_mat))
    return objects


def _nose(skin_mat, shadow_mat):
    """Refined, delicate low-profile Ghibli child nose + tiny subtle nostril hints."""
    objects = []
    nz = HEAD_CENTER[2] - 0.030
    base_y = _face_y_at(0.0, nz)

    # Subtle refined nose ridge & small soft tip (NOT a big round ball!)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        width = 0.0056 * (1.0 - 0.40 * max(0.0, z))
        depth = 0.0062 * (1.0 - 0.35 * max(0.0, z))
        v.co = (x * width, base_y - 0.0016 + y * depth, nz + z * 0.0086)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    objects.append(_emit_object("Thakur_Nose", bm, skin_mat))

    # Delicate under-tip shadow curve
    bm_s = bmesh.new()
    nu, nv = 12, 3
    grid = []
    for j in range(nv):
        vv = j / (nv - 1) - 0.5
        row = []
        for i in range(nu):
            u = i / (nu - 1)
            t = u - 0.5
            wx = t * 0.0095
            wz = nz - 0.0066 + (t * t) * 0.0045 + vv * 0.0012 * (1.0 - abs(t * 1.8))
            wy = base_y - 0.0054 + (t * t) * 0.006
            row.append(bm_s.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm_s, grid)
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    objects.append(_emit_object("Thakur_Nose_Accent", bm_s, shadow_mat))

    # Two tiny delicate anime nostril dots
    for side, sign in (("L", 1.0), ("R", -1.0)):
        objects.append(_ellipsoid(
            "Thakur_Nostril_%s" % side,
            (sign * 0.0036, base_y - 0.0044, nz - 0.0062),
            (0.0013, 0.0007, 0.0008),
            shadow_mat,
        ))
    return objects


def _mouth(mouth_mat, lip_soft_mat):
    """Warm, serene Ghibli child smile with delicate corner dimples & soft lower-lip crescent."""
    objects = []
    mz = HEAD_CENTER[2] - 0.056

    bm = bmesh.new()
    nu, nv = 24, 3
    grid = []
    for j in range(nv):
        v = j / (nv - 1) - 0.5
        row = []
        for i in range(nu):
            u = i / (nu - 1)
            t = u - 0.5
            wx = t * 0.040
            # Gentle serene smile arc with tiny soft center dip
            smile = (t * t) * 0.020 - 0.0007 * math.exp(-(t * t) / 0.02)
            taper = 1.0 - 0.45 * abs(t * 2.0)
            wz = mz + smile + v * 0.0015 * taper
            wy = _face_y_at(wx, wz) - 0.0026
            row.append(bm.verts.new((wx, wy, wz)))
        grid.append(row)
    _bridge(bm, grid)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    objects.append(_emit_object("Thakur_Mouth_Line", bm, mouth_mat))

    # Soft lower-lip shadow pillow just underneath the smile
    bm2 = bmesh.new()
    nu2, nv2 = 16, 4
    grid2 = []
    for j in range(nv2):
        v = j / (nv2 - 1) - 0.5
        row = []
        for i in range(nu2):
            u = i / (nu2 - 1)
            t = u - 0.5
            wx = t * 0.022
            wz = mz - 0.0060 + (t * t) * 0.008 + v * 0.0028 * (1.0 - abs(t * 1.8))
            wy = _face_y_at(wx, wz) - 0.0018 - (1.0 - abs(v * 2.0)) * 0.0012
            row.append(bm2.verts.new((wx, wy, wz)))
        grid2.append(row)
    _bridge(bm2, grid2)
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    objects.append(_emit_object("Thakur_Mouth_LowerLip", bm2, lip_soft_mat))
    return objects


def _ellipsoid(name, location, scale, material):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    sx, sy, sz = scale
    lx, ly, lz = location
    for v in bm.verts:
        x, y, z = v.co
        v.co = (lx + x * sx, ly + y * sy, lz + z * sz)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _emit_object(name, bm, material)


def _bridge(bm, grid):
    for j in range(len(grid) - 1):
        for i in range(len(grid[0]) - 1):
            bm.faces.new((
                grid[j][i],
                grid[j][i + 1],
                grid[j + 1][i + 1],
                grid[j + 1][i],
            ))


def _mat(name, rgb, roughness):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
    return mat


def _emit(name, rgb, strength):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    emission.inputs["Strength"].default_value = strength
    out = nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs["Emission"], out.inputs["Surface"])
    return mat


def _emit_object(name, bm, material):
    previous = bpy.data.objects.get(name)
    if previous is not None:
        mesh = previous.data if previous.type == "MESH" else None
        bpy.data.objects.remove(previous, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    polygons = mesh.polygons
    if len(polygons):
        polygons.foreach_set("use_smooth", [True] * len(polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj
