"""Seated body and cloth for Balak Thakur (age 6).

Blender 5.3. The figure is modeled already sitting in sukhasana, facing -Y,
with the floor at z = 0. Units are meters. Character-left is +X.

    Pelvis center     (0, 0.02, 0.16)
    Shoulder line     z = 0.48, about 0.30 m across (x = ±0.15)
    Neck opening      (0, -0.01, 0.52)  — left open for the head mesh
    Hands in the lap  around (0, -0.08, 0.20), palms down
    Knees             x = ±0.16, z = 0.12, ankles crossing near the center

The uttoriyo is one subdivided grid (32×28) draped over both shoulders, the
back, the chest, and the lap. The dhoti is a wrapped grid over the crossed
legs with vertical front pleats. Skin shows at the neck opening, the hands,
and the feet.

Importing this module does not build anything. Call build_body().
"""

import math

try:
    import bpy
    import bmesh
    from mathutils import Matrix, Vector
except ImportError:  # pragma: no cover - module is executed inside Blender
    bpy = None
    bmesh = None
    Matrix = None
    Vector = None


# ---------------------------------------------------------------------------
# Pose contract
# ---------------------------------------------------------------------------

PELVIS = (0.0, 0.02, 0.16)
NECK_OPENING = (0.0, -0.01, 0.52)
SHOULDER_Z = 0.48
SHOULDER_X = 0.15  # half of the 0.30 m shoulder width

KNEE_L = (0.16, -0.050, 0.120)
KNEE_R = (-0.16, -0.040, 0.122)
ANKLE_L = (0.028, -0.136, 0.044)
ANKLE_R = (-0.012, -0.110, 0.058)

# Uttoriyo base profile. v = 0 is the back hem, v = 1 is the front hem.
# Columns: v, y_center, z_center, y_edge, z_edge, half_width
_UTT_KEYS = (
    (0.00, 0.125, 0.275, 0.055, 0.215, 0.155),
    (0.16, 0.095, 0.385, 0.035, 0.325, 0.170),
    (0.28, 0.055, 0.470, 0.010, 0.405, 0.180),
    (0.38, 0.015, 0.510, -0.010, 0.455, 0.195),
    (0.46, -0.010, 0.525, -0.035, 0.400, 0.205),
    (0.56, -0.062, 0.450, -0.055, 0.340, 0.185),
    (0.68, -0.088, 0.360, -0.070, 0.275, 0.170),
    (0.80, -0.100, 0.250, -0.085, 0.200, 0.185),
    (0.90, -0.108, 0.178, -0.095, 0.155, 0.205),
    (1.00, -0.178, 0.128, -0.140, 0.112, 0.225),
)

_UTT_U = 32
_UTT_V = 28
_DHOTI_U = 40
_DHOTI_V = 18

CLOTH_COLOR = (0.93, 0.91, 0.86)
CLOTH_ROUGHNESS = 0.72
SKIN_COLOR = (0.89, 0.62, 0.45)
SKIN_ROUGHNESS = 0.55

_OWN_EXACT = (
    "Thakur_Torso",
    "Thakur_Uttoriyo",
    "Thakur_Dhoti",
    "Thakur_Arm_L",
    "Thakur_Arm_R",
    "Thakur_Hand_L",
    "Thakur_Hand_R",
    "Thakur_Leg_L",
    "Thakur_Leg_R",
    "Thakur_Foot_L",
    "Thakur_Foot_R",
)


# ---------------------------------------------------------------------------
# Small math (kept free of bpy so the drape can be reasoned about)
# ---------------------------------------------------------------------------

def _clamp(t, lo=0.0, hi=1.0):
    return lo if t < lo else hi if t > hi else t


def _lerp(a, b, t):
    return a + (b - a) * t


def _smoothstep(t):
    t = _clamp(t)
    return t * t * (3.0 - 2.0 * t)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _add(a, b, scale=1.0):
    return (a[0] + b[0] * scale, a[1] + b[1] * scale, a[2] + b[2] * scale)


def _mul(a, scale):
    return (a[0] * scale, a[1] * scale, a[2] * scale)


def _norm(t):
    m = math.sqrt(t[0] * t[0] + t[1] * t[1] + t[2] * t[2])
    if m < 1e-8:
        return (0.0, 0.0, 1.0)
    return (t[0] / m, t[1] / m, t[2] / m)


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _basis(origin, forward, up):
    """Right-handed frame. Local +Y is forward, local +Z is up, local +X is right."""
    f = _norm(forward)
    r = _norm(_cross(f, _norm(up)))
    u = _norm(_cross(r, f))
    return origin, r, f, u


def _xform(origin, right, forward, up, local):
    return (
        origin[0] + right[0] * local[0] + forward[0] * local[1] + up[0] * local[2],
        origin[1] + right[1] * local[0] + forward[1] * local[1] + up[1] * local[2],
        origin[2] + right[2] * local[0] + forward[2] * local[1] + up[2] * local[2],
    )


def _interp_keys(keys, v):
    if v <= keys[0][0]:
        return keys[0][1:]
    if v >= keys[-1][0]:
        return keys[-1][1:]
    for i in range(len(keys) - 1):
        v0 = keys[i][0]
        v1 = keys[i + 1][0]
        if v <= v1:
            t = _smoothstep((v - v0) / (v1 - v0)) if v1 > v0 else 0.0
            return tuple(_lerp(keys[i][k], keys[i + 1][k], t) for k in range(1, 6))
    return keys[-1][1:]


def _dist_to_segment(u, v, u0, v0, u1, v1):
    du = u1 - u0
    dv = v1 - v0
    denom = du * du + dv * dv
    if denom < 1e-8:
        return math.hypot(u - u0, v - v0), 0.0
    s = _clamp(((u - u0) * du + (v - v0) * dv) / denom)
    return math.hypot(u - (u0 + du * s), v - (v0 + dv * s)), s


# ---------------------------------------------------------------------------
# Uttoriyo drape
# ---------------------------------------------------------------------------

def _shoulder_pad(x, y, z, v):
    """Lift the cloth onto each shoulder joint and let the outer edge droop."""
    if not (0.30 <= v <= 0.54):
        return x, y, z
    band = math.exp(-((v - 0.42) ** 2) / 0.0032)
    for sx in (SHOULDER_X, -SHOULDER_X):
        w = band * math.exp(-((x - sx) ** 2) / 0.0036)
        z += 0.085 * w
        y -= 0.012 * w
    return x, y, z


def _arm_wrap(x, y, z, side, ax, v):
    """Outer columns fall forward over the upper arms."""
    if ax < 0.58 or not (0.28 <= v <= 0.64):
        return x, y, z
    wrap = _smoothstep((ax - 0.58) / 0.42)
    band = math.sin(math.pi * _clamp((v - 0.28) / 0.36))
    w = wrap * band
    return (
        x + side * 0.030 * w,
        y - 0.040 * w,
        z - 0.070 * w,
    )


def _sternum(x, y, z, v):
    """Soft hollow where the shawl settles on the chest. The chest stays covered."""
    if not (0.50 <= v <= 0.78):
        return y, z
    center = 1.0 - _clamp(abs(x) / 0.11)
    vv = _clamp((v - 0.50) / 0.28)
    env = math.sin(vv * math.pi) * center
    return y - 0.016 * env, z - 0.028 * env


def _panel_cross(x, y, z, u, v):
    """Character-left panel drifts across the chest, the way the shawl overlaps."""
    if not (0.50 <= v <= 0.86):
        return x, y, z
    panel = math.exp(-((u - 0.70) ** 2) / 0.018)
    band = _smoothstep((v - 0.50) / 0.10) * (1.0 - _smoothstep((v - 0.78) / 0.10))
    w = panel * band
    return x - 0.040 * w, y - 0.016 * w, z + 0.008 * w


def _vertical_folds(u, v, y, z):
    """A few broad cloth channels, stronger where the shawl hangs."""
    if v < 0.46:
        amp = 0.0045 * (1.0 - v / 0.46)
        wave = math.sin(u * math.pi * 3.0)
        return y + wave * amp, z + abs(wave) * amp * 0.25
    hang = _smoothstep((v - 0.46) / 0.22)
    fade = 1.0 - 0.40 * _smoothstep((v - 0.90) / 0.10)
    amp = 0.012 * hang * fade
    wave = math.sin(u * math.pi * 3.0 + 0.35)
    return y - wave * amp, z + max(wave, 0.0) * amp * 0.40


def _diagonal_fold(x, y, z, u, v):
    """Overlap ridge from the character-left shoulder down across the chest."""
    dist, s = _dist_to_segment(u, v, 0.80, 0.40, 0.46, 0.78)
    ridge = math.exp(-(dist * dist) / 0.0015) * math.sin(s * math.pi)
    dist_v, sv = _dist_to_segment(u, v, 0.72, 0.44, 0.40, 0.80)
    valley = math.exp(-(dist_v * dist_v) / 0.0018) * math.sin(sv * math.pi)
    # Quieter companion fold off the character-right shoulder.
    dist_r, sr = _dist_to_segment(u, v, 0.20, 0.42, 0.50, 0.72)
    ridge_r = math.exp(-(dist_r * dist_r) / 0.0024) * math.sin(sr * math.pi)
    y += -0.018 * ridge + 0.007 * valley - 0.008 * ridge_r
    z += 0.013 * ridge - 0.005 * valley + 0.006 * ridge_r
    return x, y, z


def _back_sag(u, v, y, z):
    if v > 0.32:
        return y, z
    center = max(0.0, 1.0 - abs(u - 0.5) * 2.0)
    sag = 0.014 * center * (1.0 - v / 0.32)
    return y + 0.004 * sag, z - sag


def _lap_pool(x, y, z, u, v):
    """Horizontal rolls where the shawl settles over the crossed legs."""
    if v < 0.82:
        return x, y, z
    t = (v - 0.82) / 0.18
    center = 1.0 - _clamp(abs(u - 0.5) * 1.6)
    roll = math.sin(t * math.pi * 2.0)
    z += roll * 0.009 * center
    y -= 0.012 * t * (0.45 + 0.55 * center)
    return x, y, z


def _knee_rest(x, y, z, v):
    """The lap cloth rides up slightly over each knee."""
    if v < 0.78:
        return x, y, z
    knee = math.exp(-((abs(x) - 0.16) ** 2) / 0.0028)
    w = knee * _smoothstep((v - 0.78) / 0.14)
    return x, y - 0.006 * w, z + 0.022 * w


def _hem_scallop(u, v, y, z):
    if v < 0.93:
        return y, z
    w = (v - 0.93) / 0.07
    scallop = math.sin(u * math.pi * 4.0) * 0.006 * w
    return y - abs(scallop) * 0.4, z + scallop


def _clear_hands(x, y, z):
    """Keep the lap cloth under the palms so the hands read on top of it."""
    for hx, hy, hz, rx, ry in (
        (0.030, -0.102, 0.200, 0.060, 0.055),
        (-0.014, -0.086, 0.190, 0.055, 0.050),
    ):
        d2 = ((x - hx) / rx) ** 2 + ((y - hy) / ry) ** 2
        if d2 < 1.0 and z > hz - 0.03:
            w = (1.0 - d2) ** 1.2
            target = hz - 0.020
            if z > target:
                z -= (z - target) * w
    return z


def _push_outside_body(x, y, z):
    """If a drape vertex landed inside the torso, move it out to the surface."""
    if z < 0.20 or z > 0.54:
        return x, y, z
    # Leave the neck cap alone so the opening can be cut.
    if z > 0.46 and math.hypot(x, y + 0.01) < 0.07:
        return x, y, z
    t = _clamp((z - 0.16) / 0.36)
    cy = _lerp(0.02, -0.01, t)
    rx = _lerp(0.108, 0.058, t)
    ry = _lerp(0.086, 0.050, t)
    dx = x
    dy = y - cy
    e2 = (dx / rx) ** 2 + (dy / ry) ** 2
    if 1e-8 < e2 < 1.0:
        scale = 1.0 / math.sqrt(e2)
        x = dx * scale
        y = cy + dy * scale
    return x, y, z


def _uttoriyo_point(u, v):
    """Point on the shawl. u = 0 is character-right, u = 1 is character-left."""
    side = (u - 0.5) * 2.0
    ax = abs(side)
    yc, zc, ye, ze, half_w = _interp_keys(_UTT_KEYS, v)
    x = side * half_w
    y = _lerp(yc, ye, ax)
    z = _lerp(zc, ze, ax)
    x, y, z = _shoulder_pad(x, y, z, v)
    x, y, z = _arm_wrap(x, y, z, side, ax, v)
    y, z = _sternum(x, y, z, v)
    x, y, z = _panel_cross(x, y, z, u, v)
    y, z = _vertical_folds(u, v, y, z)
    x, y, z = _diagonal_fold(x, y, z, u, v)
    y, z = _back_sag(u, v, y, z)
    x, y, z = _lap_pool(x, y, z, u, v)
    x, y, z = _knee_rest(x, y, z, v)
    y, z = _hem_scallop(u, v, y, z)
    x, y, z = _push_outside_body(x, y, z)
    z = _clear_hands(x, y, z)
    if z < 0.090:
        z = 0.090
    return (x, y, z)


# ---------------------------------------------------------------------------
# Dhoti
# ---------------------------------------------------------------------------

def _dhoti_point(u, v):
    """Wrapped knee-length dhoti. u runs around the body, v from waist to hem.

    u = 0 and u = 1 meet on the back seam. u = 0.5 is the front, where the
    vertical pleats are.
    """
    ang = (u - 0.5) * 2.0 * math.pi
    s = abs(math.sin(ang))          # 1 at the knees
    front = max(0.0, math.cos(ang))  # 1 at the front
    back = max(0.0, -math.cos(ang))  # 1 at the back

    if v <= 0.55:
        t = _smoothstep(v / 0.55)
        rx = _lerp(0.108, 0.190, t)
        ry = _lerp(0.090, 0.112, t)
        knee_forward = _lerp(0.0, -0.068, t)
    else:
        t = _smoothstep((v - 0.55) / 0.45)
        rx = _lerp(0.190, 0.148, t)
        ry = _lerp(0.112, 0.158, t)
        knee_forward = _lerp(-0.068, -0.030, t)

    x = math.sin(ang) * rx
    y = 0.02 - math.cos(ang) * ry + knee_forward * s

    if v <= 0.55:
        t = _smoothstep(v / 0.55)
        z_front = _lerp(0.210, 0.150, t)
        z_side = _lerp(0.205, 0.136, t)
        z_back = _lerp(0.198, 0.145, t)
    else:
        t = _smoothstep((v - 0.55) / 0.45)
        z_front = _lerp(0.150, 0.056, t)
        z_side = _lerp(0.136, 0.082, t)
        z_back = _lerp(0.145, 0.100, t)
    wsum = front + s + back
    z = (z_front * front + z_side * s + z_back * back) / wsum

    # Soft knee bump so the crossed legs read under the wrap.
    knee_env = math.exp(-((v - 0.52) ** 2) / 0.018) * s
    x *= 1.0 + 0.035 * knee_env
    z += 0.014 * knee_env

    # Vertical pleat ridges on the front panel.
    if front > 0.35:
        env = _smoothstep((front - 0.35) / 0.65)
        along = _smoothstep(min(1.0, v / 0.22))
        along *= 1.0 - 0.30 * _smoothstep(_clamp((v - 0.88) / 0.12))
        wave = math.sin(ang * 9.0)
        ridge = math.copysign(abs(wave) ** 0.62, wave)
        amp = 0.011 * env * along
        y += -ridge * amp
        z += max(ridge, 0.0) * amp * 0.40

    # Slight gather around the waist.
    if v < 0.16:
        gather = math.sin(ang * 8.0) * 0.004 * (1.0 - v / 0.16)
        x += math.sin(ang) * gather
        y += -math.cos(ang) * gather

    # Hem rolls outward a few millimeters.
    if v > 0.94:
        roll = (v - 0.94) / 0.06
        z += 0.005 * roll
        outward = 0.010 * roll
        x += math.sin(ang) * outward
        y += -math.cos(ang) * outward

    if z < 0.048:
        z = 0.048
    return (x, y, z)


# ---------------------------------------------------------------------------
# Hands, feet, limbs (landmark data)
# ---------------------------------------------------------------------------

def _hand_specs():
    """Palms down, left hand slightly over the right, fingers toward the camera."""
    return (
        {
            "side": "L",
            "center": (0.034, -0.090, 0.206),
            "forward": _norm((-0.30, -0.91, -0.28)),
            "up": _norm((0.05, -0.16, 0.98)),
            "outer": 1.0,
        },
        {
            "side": "R",
            "center": (-0.018, -0.072, 0.194),
            "forward": _norm((0.28, -0.92, -0.26)),
            "up": _norm((-0.05, -0.14, 0.99)),
            "outer": -1.0,
        },
    )


def _finger_specs():
    """Local palm space: +Y toward the fingertips, +X toward the hand's right."""
    return (
        ("Index", 0.030, 0.0062, 20.0, -0.016),
        ("Middle", 0.035, 0.0065, 18.0, -0.005),
        ("Ring", 0.032, 0.0061, 22.0, 0.006),
        ("Pinky", 0.025, 0.0053, 26.0, 0.016),
    )


def _foot_specs():
    """Left sole tips toward the camera (-Y). Right foot sits slightly behind."""
    return (
        {
            "side": "L",
            "origin": (0.042, -0.140, 0.016),
            "forward": _norm((0.24, -0.95, -0.08)),
            "up": _norm((0.16, 0.42, 0.89)),
        },
        {
            "side": "R",
            "origin": (-0.016, -0.114, 0.034),
            "forward": _norm((-0.50, -0.85, -0.12)),
            "up": _norm((-0.08, 0.20, 0.97)),
        },
    )


def _toe_specs():
    """Big toe first. local_x is multiplied by the inner-side sign."""
    return (
        (0.022, 0.0080, 0.020),
        (0.018, 0.0064, 0.010),
        (0.017, 0.0060, 0.000),
        (0.015, 0.0055, -0.010),
        (0.013, 0.0049, -0.018),
    )


def _arm_paths():
    """Shoulder at x = ±0.15, z = 0.48. Forearms come forward into the lap."""
    left = {
        "side": "L",
        "points": (
            (0.075, 0.000, 0.455),
            (SHOULDER_X, -0.010, SHOULDER_Z),
            (0.140, -0.055, 0.390),
            (0.120, -0.100, 0.320),
            (0.055, -0.108, 0.240),
            (0.040, -0.078, 0.214),
        ),
        "radii": (0.034, 0.031, 0.026, 0.021, 0.017, 0.014),
    }
    right = {
        "side": "R",
        "points": (
            (-0.075, 0.002, 0.455),
            (-SHOULDER_X, -0.008, SHOULDER_Z),
            (-0.138, -0.042, 0.388),
            (-0.115, -0.078, 0.318),
            (-0.040, -0.086, 0.236),
            (-0.022, -0.060, 0.206),
        ),
        "radii": (0.034, 0.031, 0.026, 0.021, 0.017, 0.014),
    }
    return (left, right)


def _leg_paths():
    """Hips under the pelvis, knees wide, ankles crossing near the center."""
    left = {
        "side": "L",
        "points": (
            (0.055, 0.018, 0.150),
            (0.110, -0.010, 0.140),
            KNEE_L,
            (0.095, -0.100, 0.078),
            ANKLE_L,
        ),
        "radii": (0.050, 0.044, 0.036, 0.026, 0.020),
    }
    right = {
        "side": "R",
        "points": (
            (-0.055, 0.022, 0.152),
            (-0.112, -0.004, 0.142),
            KNEE_R,
            (-0.090, -0.062, 0.092),
            ANKLE_R,
        ),
        "radii": (0.050, 0.044, 0.036, 0.026, 0.020),
    }
    return (left, right)


def _torso_stations():
    """Ellipse centers from the pelvis up to the open neck ring."""
    return (
        # y, z, rx, ry
        (0.020, 0.125, 0.088, 0.070),
        (PELVIS[1], PELVIS[2], 0.096, 0.075),
        (0.016, 0.210, 0.086, 0.066),
        (0.010, 0.280, 0.074, 0.058),
        (0.004, 0.360, 0.088, 0.064),
        (-0.002, 0.430, 0.100, 0.070),
        (-0.006, 0.475, 0.072, 0.054),
        (-0.008, 0.500, 0.044, 0.038),
        (NECK_OPENING[1], NECK_OPENING[2], 0.037, 0.033),
    )


def _sample_polyline(points, radii, count):
    lengths = []
    total = 0.0
    for a, b in zip(points, points[1:]):
        d = math.dist(a, b)
        lengths.append(d)
        total += d
    if total < 1e-8:
        return [(points[0], radii[0], (0.0, 0.0, 1.0))]
    samples = []
    for i in range(count):
        dist = total * (i / (count - 1))
        acc = 0.0
        for seg, dlen in enumerate(lengths):
            if acc + dlen >= dist - 1e-8 or seg == len(lengths) - 1:
                t = 0.0 if dlen < 1e-8 else _clamp((dist - acc) / dlen)
                p = tuple(_lerp(points[seg][k], points[seg + 1][k], t) for k in range(3))
                r = _lerp(radii[seg], radii[seg + 1], t)
                tangent = tuple(points[seg + 1][k] - points[seg][k] for k in range(3))
                samples.append((p, r, tangent))
                break
            acc += dlen
    return samples


def _foot_sections():
    """Local foot: heel at y = 0, toes toward +Y, sole near z = 0."""
    return (
        # y, rx, rz, z_center
        (-0.012, 0.014, 0.012, 0.020),
        (0.000, 0.022, 0.018, 0.022),
        (0.030, 0.026, 0.016, 0.020),
        (0.062, 0.029, 0.015, 0.018),
        (0.092, 0.030, 0.013, 0.016),
        (0.116, 0.026, 0.011, 0.014),
    )


# ---------------------------------------------------------------------------
# Blender helpers
# ---------------------------------------------------------------------------

def _require_blender():
    if bpy is None or bmesh is None:
        raise RuntimeError("mesh_body_cloth.build_body() must run inside Blender 5.3.")


def _link(obj):
    scene = bpy.context.scene if bpy.context.scene is not None else bpy.data.scenes[0]
    col = scene.collection
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _purge_named(name):
    obj = bpy.data.objects.get(name)
    if obj is not None:
        mesh = obj.data if obj.type == "MESH" else None
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        bpy.data.objects.remove(obj)
        if mesh is not None and getattr(mesh, "users", 1) == 0:
            bpy.data.meshes.remove(mesh)
    mesh = bpy.data.meshes.get(name)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def _is_ours(name):
    if name in _OWN_EXACT:
        return True
    return name.startswith("Thakur_Finger_") or name.startswith("Thakur_Toe_")


def _purge_previous():
    names = [obj.name for obj in bpy.data.objects if _is_ours(obj.name)]
    names.sort(key=lambda n: 0 if ("Finger" in n or "Toe" in n) else 1)
    for name in names:
        _purge_named(name)


def _smooth(mesh):
    polygons = mesh.polygons
    count = len(polygons)
    if count:
        polygons.foreach_set("use_smooth", [True] * count)
    if hasattr(mesh, "shade_smooth"):
        try:
            mesh.shade_smooth()
        except (RuntimeError, TypeError, AttributeError):
            pass
    mesh.update()


def _vec(t):
    return Vector((t[0], t[1], t[2]))


def _orient_outward(bm, interior_points):
    """Flip the sheet if its normals point toward the body instead of away."""
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    if not bm.faces or not interior_points:
        return
    score = 0.0
    for face in bm.faces:
        c = face.calc_center_median()
        best = interior_points[0]
        best_d = (c.x - best[0]) ** 2 + (c.y - best[1]) ** 2 + (c.z - best[2]) ** 2
        for p in interior_points[1:]:
            d = (c.x - p[0]) ** 2 + (c.y - p[1]) ** 2 + (c.z - p[2]) ** 2
            if d < best_d:
                best_d = d
                best = p
        score += (
            face.normal.x * (c.x - best[0])
            + face.normal.y * (c.y - best[1])
            + face.normal.z * (c.z - best[2])
        )
    if score < 0.0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.normal_update()


def _solidify(bm, thickness):
    if thickness <= 0.0 or not bm.faces:
        return
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=thickness)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()


def _object_from_bmesh(name, bm, material, interior=None, thickness=0.0):
    if interior is not None:
        _orient_outward(bm, interior)
    if thickness > 0.0:
        _solidify(bm, thickness)
    for face in bm.faces:
        face.smooth = True
    _purge_named(name)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    _link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def _parent(child, parent):
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_world = world


def _new_face(bm, verts):
    try:
        return bm.faces.new(tuple(verts))
    except ValueError:
        return None


def _get_or_create_material(name, rgb, roughness):
    found = bpy.data.materials.get(name)
    if found is not None:
        return found
    mat = bpy.data.materials.new(name=name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    tree = mat.node_tree
    bsdf = None
    output = None
    if tree is not None:
        for node in tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and bsdf is None:
                bsdf = node
            elif node.type == "OUTPUT_MATERIAL" and output is None:
                output = node
    if tree is None:
        raise RuntimeError("Could not create a node tree for %s" % name)
    if bsdf is None:
        bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    if output is None:
        output = tree.nodes.new("ShaderNodeOutputMaterial")
    if not bsdf.outputs["BSDF"].is_linked:
        tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    color = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)
    base = bsdf.inputs.get("Base Color")
    if base is not None and not base.is_linked:
        base.default_value = color
    rough = bsdf.inputs.get("Roughness")
    if rough is not None and not rough.is_linked:
        rough.default_value = float(roughness)
    metal = bsdf.inputs.get("Metallic")
    if metal is not None and not metal.is_linked:
        metal.default_value = 0.0
    return mat


# ---------------------------------------------------------------------------
# Mesh builders
# ---------------------------------------------------------------------------

def _grid_sheet(point_fn, nu, nv, wrap_u=False):
    bm = bmesh.new()
    grid = []
    u_denom = nu if wrap_u else (nu - 1)
    for j in range(nv):
        v = j / (nv - 1)
        row = []
        for i in range(nu):
            u = i / u_denom
            row.append(bm.verts.new(point_fn(u, v)))
        grid.append(row)
    for j in range(nv - 1):
        i_max = nu if wrap_u else nu - 1
        for i in range(i_max):
            i2 = (i + 1) % nu
            _new_face(bm, (grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i]))
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    return bm


def _cut_neck_opening(bm):
    """Open the shawl around the neck so the head mesh can meet z = 0.52."""
    bm.faces.ensure_lookup_table()
    kill = []
    for face in bm.faces:
        c = face.calc_center_median()
        if c.z < 0.468:
            continue
        dx = c.x - NECK_OPENING[0]
        dy = c.y - NECK_OPENING[1]
        if (dx / 0.040) ** 2 + (dy / 0.036) ** 2 <= 1.0:
            kill.append(face)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    for vert in bm.verts:
        if not any(edge.is_boundary for edge in vert.link_edges):
            continue
        dx = vert.co.x - NECK_OPENING[0]
        dy = vert.co.y - NECK_OPENING[1]
        dist = math.hypot(dx, dy)
        if vert.co.z < 0.45 or dist > 0.078 or dist < 1e-6:
            continue
        ang = math.atan2(dy, dx)
        vert.co.x = NECK_OPENING[0] + math.cos(ang) * 0.050
        vert.co.y = NECK_OPENING[1] + math.sin(ang) * 0.044
        vert.co.z = NECK_OPENING[2] + 0.014 * math.sin(ang)
    loose = [vert for vert in bm.verts if not vert.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    tiny = [face for face in bm.faces if face.calc_area() < 1e-7]
    if tiny:
        bmesh.ops.delete(bm, geom=tiny, context="FACES")
    bm.normal_update()


def _loft_tube(points, radii, sides, samples):
    """Tapered tube along a polyline. Returns (bmesh, sample positions)."""
    bm = bmesh.new()
    sampled = _sample_polyline(points, radii, samples)
    rings = []
    side = None
    for center, radius, tangent in sampled:
        tangent_v = _vec(tangent)
        if tangent_v.length < 1e-8:
            tangent_v = Vector((0.0, 0.0, 1.0))
        tangent_v.normalize()
        if side is None:
            ref = Vector((0.0, 0.0, 1.0))
            if abs(tangent_v.dot(ref)) > 0.85:
                ref = Vector((0.0, 1.0, 0.0))
            side = tangent_v.cross(ref).normalized()
        else:
            side = side - tangent_v * side.dot(tangent_v)
            if side.length < 1e-6:
                ref = Vector((0.0, 0.0, 1.0))
                side = tangent_v.cross(ref)
            side.normalize()
        binormal = tangent_v.cross(side).normalized()
        center_v = _vec(center)
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            co = center_v + side * (math.cos(ang) * radius) + binormal * (math.sin(ang) * radius)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            _new_face(bm, (rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    # Round caps so the limb ends are not open holes.
    for ring, center, sign in (
        (rings[0], sampled[0][0], -1.0),
        (rings[-1], sampled[-1][0], 1.0),
    ):
        cap = bm.verts.new(center)
        n = len(ring)
        for i in range(n):
            a = ring[i]
            b = ring[(i + 1) % n]
            if sign > 0:
                _new_face(bm, (cap, a, b))
            else:
                _new_face(bm, (cap, b, a))
    bm.faces.ensure_lookup_table()
    return bm, [p for p, _r, _t in sampled]


def _ellipse_ring(bm, y, rx, rz, zc, sides):
    verts = []
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        verts.append(bm.verts.new((math.cos(ang) * rx, y, zc + math.sin(ang) * rz)))
    return verts


def _build_torso(material):
    stations = _torso_stations()
    sides = 16
    bm = bmesh.new()
    rings = []
    for y, z, rx, ry in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ring.append(bm.verts.new((math.cos(ang) * rx, y + math.sin(ang) * ry, z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            _new_face(bm, (rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    # Close the pelvis. The neck ring stays open at (0, -0.01, 0.52).
    bottom = bm.verts.new((0.0, stations[0][0], stations[0][1]))
    for i in range(sides):
        _new_face(bm, (bottom, rings[0][(i + 1) % sides], rings[0][i]))
    interior = [(0.0, y, z) for y, z, _rx, _ry in stations]
    return _object_from_bmesh("Thakur_Torso", bm, material, interior=interior)


def _build_uttoriyo(material):
    bm = _grid_sheet(_uttoriyo_point, _UTT_U, _UTT_V, wrap_u=False)
    _cut_neck_opening(bm)
    interior = [(0.0, 0.0, 0.36), (0.0, 0.02, 0.22), (0.0, -0.04, 0.46)]
    return _object_from_bmesh(
        "Thakur_Uttoriyo", bm, material, interior=interior, thickness=0.0045
    )


def _build_dhoti(material):
    bm = _grid_sheet(_dhoti_point, _DHOTI_U, _DHOTI_V, wrap_u=True)
    interior = [(0.0, 0.02, 0.16), (0.0, -0.02, 0.12)]
    return _object_from_bmesh(
        "Thakur_Dhoti", bm, material, interior=interior, thickness=0.004
    )


def _digit(name, origin, direction, bend_axis, length, radius, curl_deg, material, parent):
    """Short tapered digit with a rounded tip. Curl drops toward the palm or sole."""
    direction = _norm(direction)
    axis = _norm(bend_axis)
    steps = 4
    pts = [origin]
    radii = []
    heading = direction
    cursor = origin
    step = length / steps
    curl = math.radians(curl_deg) / steps
    for i in range(steps):
        heading = _norm(_add(
            _mul(heading, math.cos(curl)),
            _cross(axis, heading),
            math.sin(curl),
        ))
        # Rodrigues needs the full formula when the axis isn't perpendicular; rebuild.
        heading = _norm(_rodrigues(direction if i == 0 else heading, axis, curl if i else curl))
        cursor = _add(cursor, heading, step)
        pts.append(cursor)
        t = (i + 1) / steps
        radii.append(_lerp(radius, radius * 0.78, t))
    # The loop above double-rotates. Build the arc cleanly instead.
    pts = [origin]
    radii = [radius]
    heading = direction
    cursor = origin
    turned = 0.0
    for i in range(steps):
        turned += curl
        heading = _norm(_rodrigues(direction, axis, turned))
        cursor = _add(pts[-1], heading, step)
        pts.append(cursor)
        radii.append(_lerp(radius, radius * 0.76, (i + 1) / steps))
    radii[0] = radius
    bm, axis_pts = _loft_tube(pts, radii, sides=8, samples=6)
    # Rounded tip.
    tip = pts[-1]
    tip_r = radii[-1]
    ball = bmesh.ops.create_uvsphere(
        bm, u_segments=8, v_segments=6, radius=tip_r * 0.98
    )
    offset = _vec(tip)
    for vert in ball["verts"]:
        vert.co += offset
    obj = _object_from_bmesh(name, bm, material, interior=axis_pts)
    _parent(obj, parent)
    return obj


def _rodrigues(vec, axis, angle):
    k = _norm(axis)
    c = math.cos(angle)
    s = math.sin(angle)
    return _add(_add(_mul(vec, c), _cross(k, vec), s), _mul(k, _dot(k, vec) * (1.0 - c)))


def _build_hand(spec, material):
    side = spec["side"]
    origin, right, forward, up = _basis(spec["center"], spec["forward"], spec["up"])
    # Mitten palm: a soft ellipsoid, longer toward the fingers, thin vertically.
    bm = bmesh.new()
    ball = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    half = (0.022, 0.027, 0.009)  # width, length, thickness
    for vert in ball["verts"]:
        local = (vert.co.x * half[0], vert.co.y * half[1], vert.co.z * half[2])
        vert.co = _vec(_xform(origin, right, forward, up, local))
    hand = _object_from_bmesh(
        "Thakur_Hand_%s" % side,
        bm,
        material,
        interior=[origin],
    )
    objects = [hand]
    # Four fingers along the front edge, sunk a little into the palm.
    for fname, length, radius, curl, spread in _finger_specs():
        base = _xform(origin, right, forward, up, (spread, 0.018, 0.0))
        # Bend axis across the finger so a positive curl drops toward -up (the lap).
        bend = right if _dot(_rodrigues(forward, right, math.radians(10.0)), up) < _dot(forward, up) else _mul(right, -1.0)
        # Force the curl toward the palm: test one degree and flip if the tip rises.
        trial = _rodrigues(forward, right, math.radians(8.0))
        bend = right if trial[2] < forward[2] else _mul(right, -1.0)
        objects.append(_digit(
            "Thakur_Finger_%s_%s" % (side, fname),
            base,
            forward,
            bend,
            length,
            radius,
            curl,
            material,
            hand,
        ))
    # Thumb on the outer side of the palm, angled across the fingers.
    outer = spec["outer"]
    thumb_base = _xform(origin, right, forward, up, (outer * 0.016, -0.002, 0.0))
    thumb_dir = _norm(_add(_add(_mul(right, outer * 0.55), forward, 0.75), up, -0.25))
    trial = _rodrigues(thumb_dir, forward, math.radians(8.0))
    thumb_bend = forward if trial[2] < thumb_dir[2] else _mul(forward, -1.0)
    objects.append(_digit(
        "Thakur_Finger_%s_Thumb" % side,
        thumb_base,
        thumb_dir,
        thumb_bend,
        0.022,
        0.0074,
        16.0,
        material,
        hand,
    ))
    return objects


def _build_foot(spec, material):
    side = spec["side"]
    origin, right, forward, up = _basis(spec["origin"], spec["forward"], spec["up"])
    sections = _foot_sections()
    sides = 12
    bm = bmesh.new()
    rings = []
    for y, rx, rz, zc in sections:
        local_ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            local_ring.append((math.cos(ang) * rx, y, zc + math.sin(ang) * rz))
        ring = [bm.verts.new(_xform(origin, right, forward, up, local)) for local in local_ring]
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            _new_face(bm, (rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    heel_c = _xform(origin, right, forward, up, (0.0, sections[0][0], sections[0][3]))
    toe_c = _xform(origin, right, forward, up, (0.0, sections[-1][0], sections[-1][3]))
    heel = bm.verts.new(heel_c)
    toe = bm.verts.new(toe_c)
    n = sides
    for i in range(n):
        _new_face(bm, (heel, rings[0][(i + 1) % n], rings[0][i]))
        _new_face(bm, (toe, rings[-1][i], rings[-1][(i + 1) % n]))
    interior = [
        _xform(origin, right, forward, up, (0.0, y, zc))
        for y, _rx, _rz, zc in sections
    ]
    foot = _object_from_bmesh("Thakur_Foot_%s" % side, bm, material, interior=interior)
    objects = [foot]

    # Big toe on the inner side (toward the body center).
    inner = -1.0 if _dot(right, (1.0, 0.0, 0.0)) >= 0.0 else 1.0
    if spec["origin"][0] < 0.0:
        inner = -inner
    for index, (length, radius, local_x) in enumerate(_toe_specs(), start=1):
        local = (inner * local_x, 0.108, 0.015)
        base = _xform(origin, right, forward, up, local)
        direction = _norm(_add(forward, up, -0.22))
        trial = _rodrigues(direction, right, math.radians(8.0))
        bend = right if _dot(trial, up) < _dot(direction, up) else _mul(right, -1.0)
        objects.append(_digit(
            "Thakur_Toe_%s_%d" % (side, index),
            base,
            direction,
            bend,
            length,
            radius,
            8.0,
            material,
            foot,
        ))
    return objects


def _ensure_object_mode():
    mode = getattr(bpy.context, "mode", "OBJECT")
    if mode and mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def build_body():
    """Build seated torso, arms, hands, crossed legs, feet, uttoriyo, and dhoti. Return a list of bpy objects."""
    _require_blender()
    _ensure_object_mode()
    _purge_previous()

    cloth = _get_or_create_material("M_Ghibli_Cloth_White", CLOTH_COLOR, CLOTH_ROUGHNESS)
    skin = _get_or_create_material("M_Ghibli_Skin", SKIN_COLOR, SKIN_ROUGHNESS)

    objects = []
    objects.append(_build_torso(skin))

    for spec in _arm_paths():
        bm, interior = _loft_tube(spec["points"], spec["radii"], sides=12, samples=14)
        objects.append(_object_from_bmesh(
            "Thakur_Arm_%s" % spec["side"], bm, skin, interior=interior
        ))

    for spec in _hand_specs():
        objects.extend(_build_hand(spec, skin))

    for spec in _leg_paths():
        bm, interior = _loft_tube(spec["points"], spec["radii"], sides=12, samples=16)
        objects.append(_object_from_bmesh(
            "Thakur_Leg_%s" % spec["side"], bm, skin, interior=interior
        ))

    for spec in _foot_specs():
        objects.extend(_build_foot(spec, skin))

    objects.append(_build_uttoriyo(cloth))
    objects.append(_build_dhoti(cloth))
    return objects
