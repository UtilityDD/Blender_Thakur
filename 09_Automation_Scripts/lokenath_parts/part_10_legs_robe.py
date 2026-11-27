"""Crossed legs, feet, saffron robe, and wooden backrest for Baba Lokenath.

Quad cages only. The assembler adds the Subdivision Surface.
Meters, Z up, character faces -Y. +X is character left (robe shoulder).
Importing this module does not build anything.
"""

import math
import os
import sys

import bmesh

_PARTS = os.path.dirname(os.path.abspath(__file__))
if _PARTS not in sys.path:
    sys.path.insert(0, _PARTS)

import spec

HIP = (0.0, 0.02, 0.16)
KNEE_R = (-0.12, -0.02, 0.20)
KNEE_L = (0.16, 0.06, 0.15)
FOOT_R = (0.04, -0.30, 0.03)
FOOT_L = (0.08, -0.26, 0.03)
SOLE_Z = 0.02

# 8-sided tubes. Thigh is Lok_Leg. Shin, folding forward, is Lok_Knee.
_AROUND = 8
# Intervals per centerline span. Every control point, including each knee, stays a ring.
_THIGH_STEPS = (2, 1, 1)
_SHIN_STEPS = (1, 2, 2, 1)

# Foot placement. The shin ends in the heel of the same foot.
_FOOT_SPEC = (
    ("R", FOOT_R[0], FOOT_R[1], 0.08),
    ("L", FOOT_L[0], FOOT_L[1], -0.12),
)

# Flat-soled foot: local +Y toward the toes, sole at local z = 0.
_FOOT_STATIONS = (
    # y, half-width, height
    (-0.066, 0.030, 0.052),
    (-0.038, 0.034, 0.050),
    (-0.004, 0.032, 0.044),
    (0.030, 0.037, 0.036),
    (0.056, 0.034, 0.026),
    (0.074, 0.030, 0.020),
)

# Big toe first. length, width, height. Soles sit on SOLE_Z.
_TOES = (
    (0.028, 0.016, 0.013),
    (0.022, 0.012, 0.011),
    (0.020, 0.011, 0.010),
    (0.018, 0.010, 0.010),
    (0.015, 0.009, 0.009),
)

# Robe sheet, hem at t = 0 up to the left shoulder at t = 1.
# Each key is (t, x, y, z) on the diagonal bare-chest edge, then on the outer edge.
_ROBE_U = 21
_ROBE_V = 15
_ROBE_KEYS = (
    (0.00, -0.05, -0.175, 0.060, 0.12, -0.135, 0.060),
    (0.10, -0.14, -0.145, 0.100, 0.16, -0.085, 0.095),
    (0.20, -0.175, -0.115, 0.165, 0.195, -0.045, 0.155),
    (0.32, -0.15, -0.095, 0.230, 0.210, -0.025, 0.215),
    (0.44, -0.06, -0.115, 0.340, 0.220, -0.045, 0.325),
    (0.54, -0.006, -0.120, 0.405, 0.230, -0.050, 0.400),
    (0.66, 0.015, -0.125, 0.475, 0.245, -0.035, 0.465),
    (0.78, 0.045, -0.105, 0.535, 0.265, -0.005, 0.525),
    (12.0 / 14.0, 0.080, -0.070, 0.590, 0.280, 0.030, 0.570),
    (1.00, 0.110, -0.065, 0.630, 0.255, 0.055, 0.605),
)
# Five horizontal ridges over the crossed legs. iz 0 is the hem.
_ROBE_FOLDS = (1, 3, 4, 5, 6)

_PLANK_BOTTOM = (-0.16, 0.10, 0.08)
_PLANK_TOP = (-0.10, 0.08, 0.72)
_PLANK_WIDTH = 0.10
_PLANK_THICK = 0.025
_PLANK_ALONG = 6
_PLANK_ACROSS = 4


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _length(a):
    return math.sqrt(_dot(a, a))


def _norm(a):
    m = _length(a)
    if m < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / m, a[1] / m, a[2] / m)


def _lerp(a, b, t):
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def _subdivide(points, radii, steps):
    """One sample at every control point, plus even intervals along each span."""
    samples = []
    for seg, n in enumerate(steps):
        for i in range(n):
            t = i / n
            samples.append((
                _lerp(points[seg], points[seg + 1], t),
                radii[seg] + (radii[seg + 1] - radii[seg]) * t,
                _sub(points[seg + 1], points[seg]),
            ))
    samples.append((points[-1], radii[-1], _sub(points[-1], points[-2])))
    return samples


def _tube(name, points, radii, steps, collection, mat):
    """Open quad tube. No caps, so the cage stays all quads."""
    bm = bmesh.new()
    samples = _subdivide(points, radii, steps)
    side = None
    loops = []
    for center, radius, tangent in samples:
        tangent = _norm(tangent)
        if side is None:
            ref = (0.0, 0.0, 1.0) if abs(tangent[2]) < 0.82 else (1.0, 0.0, 0.0)
            side = _norm(_cross(tangent, ref))
        else:
            side = _sub(side, _mul(tangent, _dot(side, tangent)))
            if _dot(side, side) < 1e-10:
                side = _cross(tangent, (0.0, 0.0, 1.0))
            side = _norm(side)
        binormal = _norm(_cross(tangent, side))
        loop = []
        for i in range(_AROUND):
            ang = 2.0 * math.pi * i / _AROUND
            co = _add(center, _add(
                _mul(side, math.cos(ang) * radius),
                _mul(binormal, math.sin(ang) * radius),
            ))
            loop.append(bm.verts.new(co))
        loops.append(loop)
    for j in range(len(loops) - 1):
        for i in range(_AROUND):
            i2 = (i + 1) % _AROUND
            bm.faces.new((
                loops[j][i],
                loops[j][i2],
                loops[j + 1][i2],
                loops[j + 1][i],
            ))
    bm.normal_update()
    return spec.new_object(name, bm, collection, mat)


def _legs(collection, skin):
    """Thigh Lok_Leg from the hip out to the knee. Shin Lok_Knee folds to the heel."""
    objects = []
    for side, hip, mid, knee, folds, heel in _leg_paths():
        past = _lerp(mid, knee, 1.22)
        before = _lerp(knee, mid, 0.28)
        objects.append(_tube(
            "Lok_Leg_%s" % side,
            (hip, mid, knee, past),
            (0.050, 0.046, 0.042, 0.042),
            _THIGH_STEPS,
            collection,
            skin,
        ))
        objects.append(_tube(
            "Lok_Knee_%s" % side,
            (before, knee, folds[0], folds[1], heel),
            (0.042, 0.042, 0.036, 0.031, 0.024),
            _SHIN_STEPS,
            collection,
            skin,
        ))
    return objects


def _leg_paths():
    """World-space centerlines. Heels are the back of each foot."""
    heels = {side: _heel(ox, oy, yaw) for side, ox, oy, yaw in _FOOT_SPEC}
    right = (
        "R",
        HIP,
        (-0.074, 0.000, 0.180),
        KNEE_R,
        ((-0.055, -0.075, 0.138), (0.000, -0.155, 0.084)),
        heels["R"],
    )
    left = (
        "L",
        HIP,
        (0.096, 0.046, 0.154),
        KNEE_L,
        ((0.145, -0.005, 0.108), (0.112, -0.105, 0.072)),
        heels["L"],
    )
    return (right, left)


def _foot_axes(yaw):
    """yaw 0 points the toes at -Y. Positive yaw swings them toward +X."""
    forward = (math.sin(yaw), -math.cos(yaw), 0.0)
    width = (math.cos(yaw), math.sin(yaw), 0.0)
    return forward, width


def _foot_co(ox, oy, forward, width, lx, ly, z):
    return (
        ox + width[0] * lx + forward[0] * ly,
        oy + width[1] * lx + forward[1] * ly,
        z,
    )


def _heel(ox, oy, yaw):
    forward, width = _foot_axes(yaw)
    # Ankle center sits inside the heel. Radius 0.024 keeps the ring above the sole.
    return _foot_co(ox, oy, forward, width, 0.0, -0.050, 0.048)


def _foot_profile(half_w, height):
    """CCW looking toward the toes, so the loft faces outward. Sole is z = 0."""
    return (
        (half_w, 0.0),
        (half_w * 0.88, height * 0.42),
        (half_w * 0.40, height),
        (-half_w * 0.40, height),
        (-half_w * 0.88, height * 0.42),
        (-half_w, 0.0),
        (-half_w * 0.42, 0.0),
        (half_w * 0.42, 0.0),
    )


def _feet(collection, skin):
    objects = []
    for side, ox, oy, yaw in _FOOT_SPEC:
        objects.append(_foot(side, ox, oy, yaw, collection, skin))
        objects.extend(_toes(side, ox, oy, yaw, collection, skin))
    return objects


def _foot(side, ox, oy, yaw, collection, skin):
    forward, width = _foot_axes(yaw)
    bm = bmesh.new()
    loops = []
    for ly, half_w, height in _FOOT_STATIONS:
        loop = []
        for px, pz in _foot_profile(half_w, height):
            loop.append(bm.verts.new(
                _foot_co(ox, oy, forward, width, px, ly, SOLE_Z + pz)
            ))
        loops.append(loop)
    around = len(loops[0])
    for j in range(len(loops) - 1):
        for i in range(around):
            i2 = (i + 1) % around
            bm.faces.new((
                loops[j][i],
                loops[j][i2],
                loops[j + 1][i2],
                loops[j + 1][i],
            ))
    bm.normal_update()
    return spec.new_object("Lok_Foot_%s" % side, bm, collection, skin)


def _toes(side, ox, oy, yaw, collection, skin):
    """Five quad patches. Toe 1 is the big toe, on the inner (-X) side."""
    forward, width = _foot_axes(yaw)
    gap = 0.0016
    total = sum(wide for _toe_len, wide, _toe_h in _TOES) + gap * (len(_TOES) - 1)
    cursor = -0.5 * total
    # forward × up, so the toe box triad stays right-handed.
    ux_dir = _norm(_cross(forward, (0.0, 0.0, 1.0)))
    objects = []
    for index, (length, wide, height) in enumerate(_TOES, start=1):
        lx = cursor + wide * 0.5
        cursor += wide + gap
        ly = _FOOT_STATIONS[-1][0] + length * 0.5 - 0.008
        center = _foot_co(ox, oy, forward, width, lx, ly, SOLE_Z + height * 0.5)
        bm = bmesh.new()
        _quad_box(
            bm,
            center,
            _mul(ux_dir, wide * 0.5),
            _mul(forward, length * 0.5),
            (0.0, 0.0, height * 0.5),
        )
        bm.normal_update()
        objects.append(spec.new_object(
            "Lok_Toe_%s_%d" % (side, index), bm, collection, skin
        ))
    return objects


def _quad_box(bm, center, ux, uy, uz):
    """Closed quad box. ux × uy points along uz, so each face faces outward."""
    corners = []
    for sz in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sx in (-1.0, 1.0):
                corners.append(bm.verts.new(_add(
                    center,
                    _add(_add(_mul(ux, sx), _mul(uy, sy)), _mul(uz, sz)),
                )))
    for quad in (
        (0, 2, 3, 1),
        (4, 5, 7, 6),
        (0, 1, 5, 4),
        (2, 6, 7, 3),
        (0, 4, 6, 2),
        (1, 3, 7, 5),
    ):
        bm.faces.new(tuple(corners[i] for i in quad))


def _robe_edge(t):
    keys = _ROBE_KEYS
    if t <= keys[0][0]:
        return keys[0][1:4], keys[0][4:7]
    if t >= keys[-1][0]:
        return keys[-1][1:4], keys[-1][4:7]
    for a, b in zip(keys, keys[1:]):
        if b[0] >= t:
            span = b[0] - a[0]
            u = 0.0 if span < 1e-8 else (t - a[0]) / span
            return _lerp(a[1:4], b[1:4], u), _lerp(a[4:7], b[4:7], u)
    return keys[-1][1:4], keys[-1][4:7]


def _robe_point(ix, iz, nx, nz):
    """One sheet. iz 0 is the hem. Above z = 0.40 the cloth stays at x >= -0.02."""
    u = ix / (nx - 1)
    t = iz / (nz - 1)
    edge_a, edge_b = _robe_edge(t)
    x, y, z = _lerp(edge_a, edge_b, u)
    # Belly the sheet toward the camera, except on the shoulder and the hem.
    if 0.04 < t < 0.70:
        arch = math.sin(math.pi * u)
        y -= 0.016 * arch
        z -= 0.005 * arch
    if iz in _ROBE_FOLDS:
        y -= 0.01
    if z > 0.40 and x < -0.02:
        x = -0.02
    return (x, y, z)


def _robe(collection, cloth):
    """Quad sheet over the left shoulder, across the chest, and over both legs."""
    bm = bmesh.new()
    verts = spec.grid(bm, _ROBE_U, _ROBE_V, 1.0, 1.0)
    for ix in range(_ROBE_U):
        for iz in range(_ROBE_V):
            verts[ix][iz].co = _robe_point(ix, iz, _ROBE_U, _ROBE_V)
    bm.normal_update()
    return spec.new_object("Lok_Robe", bm, collection, cloth)


def _backrest(collection, wood):
    """Flat plank behind the right shoulder. Across-loops are the vertical grain."""
    bottom = _PLANK_BOTTOM
    top = _PLANK_TOP
    tangent = _norm(_sub(top, bottom))
    front = (0.0, -1.0, 0.0)
    normal = _norm(_sub(front, _mul(tangent, _dot(front, tangent))))
    if normal[1] > 0.0:
        normal = _mul(normal, -1.0)
    across = _norm(_cross(tangent, normal))
    bm = bmesh.new()
    n_i, n_j, n_k = _PLANK_ALONG, _PLANK_ACROSS, 1
    verts = []
    for i in range(n_i + 1):
        plane = []
        origin = _lerp(bottom, top, i / n_i)
        for j in range(n_j + 1):
            row = []
            w = (j / n_j - 0.5) * _PLANK_WIDTH
            for k in range(n_k + 1):
                th = (k / n_k - 0.5) * _PLANK_THICK
                row.append(bm.verts.new(_add(origin, _add(_mul(across, w), _mul(normal, th)))))
            plane.append(row)
        verts.append(plane)

    def quad(a, b, c, d):
        bm.faces.new((a, b, c, d))

    for i in range(n_i):
        for j in range(n_j):
            # Wide faces. +normal points toward the camera.
            quad(verts[i][j][1], verts[i][j + 1][1], verts[i + 1][j + 1][1], verts[i + 1][j][1])
            quad(verts[i + 1][j][0], verts[i + 1][j + 1][0], verts[i][j + 1][0], verts[i][j][0])
    for i in range(n_i):
        quad(verts[i][0][0], verts[i][0][1], verts[i + 1][0][1], verts[i + 1][0][0])
        j = n_j
        quad(verts[i][j][0], verts[i + 1][j][0], verts[i + 1][j][1], verts[i][j][1])
    for j in range(n_j):
        quad(verts[0][j][0], verts[0][j + 1][0], verts[0][j + 1][1], verts[0][j][1])
        i = n_i
        quad(verts[i][j][0], verts[i][j][1], verts[i][j + 1][1], verts[i][j + 1][0])
    bm.normal_update()
    return spec.new_object("Lok_Backrest", bm, collection, wood)


def build(collection):
    """Crossed legs, feet, robe, and backrest. Returns the new objects."""
    skin = spec.material("M_Lok_Skin", spec.SKIN)
    cloth = spec.material("M_Lok_Robe", spec.ROBE)
    wood = spec.material("M_Lok_Wood", spec.WOOD)
    objects = []
    objects.extend(_legs(collection, skin))
    objects.extend(_feet(collection, skin))
    objects.append(_robe(collection, cloth))
    objects.append(_backrest(collection, wood))
    return objects
