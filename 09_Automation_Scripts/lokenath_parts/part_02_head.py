"""Baba Lokenath head control cage.

Elder skull, longer than the child head. Quad faces only. The assembler
owns the Subdivision Surface. Sockets, the nose-bridge ridge, and the
mouth opening are seats for later parts: this module does not build
eyes, lids, nose, mouth, or hair.

Space matches spec.py: meters, Z up, the face looks down -Y.
  crown        (0, 0, 0.90)
  head center  (0, -0.01, 0.78)
  chin         (0, -0.04, 0.67)
  eye R / L    (-0.032, -0.095, 0.805) / (0.032, -0.095, 0.805)
  mouth        (0, -0.105, 0.725)
"""

import math
import os
import sys

import bmesh

_PART_DIR = os.path.dirname(os.path.abspath(__file__))
if _PART_DIR not in sys.path:
    sys.path.insert(0, _PART_DIR)

import spec


# Column azimuth around the skull. 0 is the face (-Y), positive turns
# toward +X (character left), pi is the occiput. 28 columns, mirrored.
_PHI_DEG = (0, 10, 18, 27, 38, 52, 68, 90, 110, 130, 148, 162, 172, 176, 180)

# Seventeen horizontal loops, crown boundary down to the neck stump.
# zf/zs/zb and yf/ys/yb are front, side, and back. xw is the half-width
# at the side. exp flattens the face when it is below 1. hollow sinks the
# cheek, jaw holds the gonial angle, bridge is the nasal ridge (meters
# forward), arch lifts the brow over the socket.
_KEYS = (
    "zf", "zs", "zb", "yf", "ys", "yb", "xw",
    "exp", "hollow", "jaw", "bridge", "arch",
)
_ROW_DATA = (
    # 0 crown boundary, start of the high forehead
    (0.862, 0.848, 0.820, -0.052, -0.008, 0.062, 0.064, 0.42, 0.00, 0.00, 0.000, 0.000),
    # 1 high forehead
    (0.846, 0.828, 0.798, -0.070, -0.010, 0.072, 0.072, 0.40, 0.00, 0.00, 0.003, 0.000),
    # 2 mid forehead, still behind the brow
    (0.834, 0.812, 0.782, -0.084, -0.010, 0.078, 0.075, 0.42, 0.00, 0.00, 0.006, 0.002),
    # 3 brow shelf
    (0.826, 0.802, 0.770, -0.102, -0.008, 0.078, 0.075, 0.48, 0.05, 0.00, 0.008, 0.006),
    # 4 upper socket
    (0.816, 0.790, 0.760, -0.096, -0.006, 0.074, 0.075, 0.55, 0.10, 0.00, 0.012, 0.000),
    # 5 eye line
    (0.805, 0.778, 0.752, -0.092, -0.004, 0.070, 0.074, 0.60, 0.22, 0.00, 0.015, 0.000),
    # 6 lower socket
    (0.794, 0.768, 0.744, -0.086, -0.002, 0.066, 0.072, 0.62, 0.48, 0.05, 0.014, 0.000),
    # 7 cheekbone
    (0.780, 0.756, 0.732, -0.076, 0.000, 0.058, 0.068, 0.72, 0.72, 0.18, 0.009, 0.000),
    # 8 hollow cheek
    (0.764, 0.742, 0.718, -0.068, 0.002, 0.050, 0.060, 0.78, 1.00, 0.35, 0.005, 0.000),
    # 9 nose base, ridge fading out
    (0.750, 0.730, 0.706, -0.084, 0.002, 0.042, 0.056, 0.70, 0.78, 0.52, 0.002, 0.000),
    # 10 above the mouth
    (0.736, 0.716, 0.692, -0.098, 0.000, 0.034, 0.052, 0.58, 0.35, 0.72, 0.000, 0.000),
    # 11 mouth
    (0.725, 0.706, 0.680, -0.104, -0.002, 0.028, 0.050, 0.55, 0.18, 0.82, 0.000, 0.000),
    # 12 below the mouth, jaw beginning to flare
    (0.712, 0.694, 0.668, -0.090, -0.004, 0.020, 0.058, 0.55, 0.06, 0.95, 0.000, 0.000),
    # 13 jaw
    (0.694, 0.680, 0.656, -0.064, -0.006, 0.014, 0.050, 0.60, 0.00, 0.72, 0.000, 0.000),
    # 14 chin
    (0.670, 0.666, 0.648, -0.040, -0.008, 0.008, 0.034, 0.65, 0.00, 0.28, 0.000, 0.000),
    # 15 under the chin
    (0.656, 0.650, 0.642, -0.022, -0.008, 0.004, 0.032, 0.72, 0.00, 0.08, 0.000, 0.000),
    # 16 neck stump
    (0.646, 0.642, 0.638, -0.012, -0.008, 0.000, 0.040, 0.82, 0.00, 0.00, 0.000, 0.000),
)
_RINGS = [dict(zip(_KEYS, row)) for row in _ROW_DATA]

_NX = 9
_NY = 7
_NCOL = 28
_EYE_L = (0.032, -0.095, 0.805)
_EYE_R = (-0.032, -0.095, 0.805)
_MOUTH = (0.0, -0.105, 0.725)

# 3x5 grid boundary walked in ear-loop order (12 verts).
_EAR_CAP = (
    (0, 0), (1, 0), (2, 0),
    (2, 1), (2, 2), (2, 3), (2, 4),
    (1, 4), (0, 4),
    (0, 3), (0, 2), (0, 1),
)


def _phi(index):
    if index <= 14:
        return math.radians(_PHI_DEG[index])
    return -math.radians(_PHI_DEG[_NCOL - index])


def _boundary_map():
    """Ring-column index to a corner of the 9 by 7 polar grid."""
    pairs = []
    for ix in range(4, 9):
        pairs.append((ix, 0))
    for iy in range(1, 7):
        pairs.append((8, iy))
    for ix in range(7, -1, -1):
        pairs.append((ix, 6))
    for iy in range(5, -1, -1):
        pairs.append((0, iy))
    for ix in range(1, 4):
        pairs.append((ix, 0))
    return pairs


def _point(ring, phi):
    """Skull surface point for one loop and one azimuth."""
    p = _RINGS[ring]
    sign = 1.0 if phi >= 0.0 else -1.0
    ap = abs(phi)
    s = math.sin(ap)
    c = math.cos(ap)
    x = p["xw"] * s
    if c >= 0.0:
        y = p["ys"] + (p["yf"] - p["ys"]) * (c ** p["exp"])
        z = p["zs"] + (p["zf"] - p["zs"]) * (c ** 0.80)
    else:
        y = p["ys"] + (p["yb"] - p["ys"]) * ((-c) ** 0.78)
        z = p["zs"] + (p["zb"] - p["zs"]) * ((-c) ** 0.72)

    if ap < math.pi * 0.5:
        hang = math.sin(2.0 * ap)
        h = p["hollow"] * hang
        x *= 1.0 - 0.08 * h
        y += 0.012 * h
        z -= 0.003 * h

    jaw = p["jaw"] * math.exp(-((ap - 1.15) ** 2) / 0.20)
    x += 0.008 * jaw
    y += 0.012 * jaw
    z -= 0.008 * jaw

    if p["bridge"] > 0.0 and ap < math.radians(18.0):
        fall = 1.0 - ap / math.radians(18.0)
        y -= p["bridge"] * fall
        x *= 1.0 - 0.40 * fall

    if p["arch"] > 0.0:
        arch = p["arch"] * math.exp(-((ap - 0.47) ** 2) / 0.055)
        z += arch
        y -= arch * 0.85

    return (sign * x, y, z)


def _dome(ix, iy):
    if ix == 4 and iy == 3:
        return (0.0, 0.0, 0.90)
    du = ix - 4
    dv = iy - 3
    phi = math.atan2(float(du), float(-dv))
    span = max(abs(du) / 4.0, abs(dv) / 3.0)
    bx, by, bz = _point(0, phi)
    k = span ** 0.62
    bulge = math.sin(span * math.pi) * 0.011
    return (
        bx * k + bulge * math.sin(phi) * 0.45,
        by * k - bulge * math.cos(phi) * 0.55,
        0.90 * (1.0 - k) + bz * k + bulge * 0.25,
    )


def _floor(ix, iy):
    du = ix - 4
    dv = iy - 3
    if du == 0 and dv == 0:
        return (0.0, -0.008, 0.634)
    phi = math.atan2(float(du), float(-dv))
    span = max(abs(du) / 4.0, abs(dv) / 3.0)
    bx, by, bz = _point(16, phi)
    k = span ** 0.85
    return (
        bx * k,
        -0.008 * (1.0 - k) + by * k,
        0.634 * (1.0 - k) + bz * k,
    )


def _quad(bm, verts):
    bm.faces.new(verts)


def _drop_faces(bm, faces):
    """Remove faces and any edges that no longer belong to a face."""
    edges = set()
    for face in faces:
        edges.update(face.edges)
    for face in faces:
        bm.faces.remove(face)
    for edge in edges:
        if edge.is_valid and not edge.link_faces:
            bm.edges.remove(edge)


def _require_quads(bm):
    for face in bm.faces:
        if len(face.verts) != 4:
            raise RuntimeError("head cage produced a non-quad face")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def _new_grid(bm, place):
    """9x7 quad cap. Boundary verts are the caller-supplied ring."""
    bmap = _boundary_map()
    grid = [[None] * _NY for _ in range(_NX)]
    ring = [None] * _NCOL
    for index, (ix, iy) in enumerate(bmap):
        vert = bm.verts.new(place(ix, iy, True, index))
        grid[ix][iy] = vert
        ring[index] = vert
    for ix in range(_NX):
        for iy in range(_NY):
            if grid[ix][iy] is None:
                grid[ix][iy] = bm.verts.new(place(ix, iy, False, None))
    for ix in range(_NX - 1):
        for iy in range(_NY - 1):
            _quad(bm, (
                grid[ix][iy],
                grid[ix + 1][iy],
                grid[ix + 1][iy + 1],
                grid[ix][iy + 1],
            ))
    return grid, ring


def _build_head_shell():
    bm = bmesh.new()
    loops = []

    def place_crown(ix, iy, on_rim, index):
        if on_rim:
            return _point(0, _phi(index))
        return _dome(ix, iy)

    _grid, ring0 = _new_grid(bm, place_crown)
    _grid[4][3].co = (0.0, 0.0, 0.90)
    loops.append(ring0)

    for ring in range(1, 16):
        loops.append([bm.verts.new(_point(ring, _phi(i))) for i in range(_NCOL)])

    neck = [bm.verts.new(_point(16, _phi(i))) for i in range(_NCOL)]
    loops.append(neck)
    floor = [[None] * _NY for _ in range(_NX)]
    for index, (ix, iy) in enumerate(_boundary_map()):
        floor[ix][iy] = neck[index]
    for ix in range(_NX):
        for iy in range(_NY):
            if floor[ix][iy] is None:
                floor[ix][iy] = bm.verts.new(_floor(ix, iy))
    for ix in range(_NX - 1):
        for iy in range(_NY - 1):
            # Outward under the jaw.
            _quad(bm, (
                floor[ix][iy],
                floor[ix][iy + 1],
                floor[ix + 1][iy + 1],
                floor[ix + 1][iy],
            ))

    eye_faces = {"L": [], "R": []}
    mouth_faces = []
    for ring in range(len(loops) - 1):
        upper = loops[ring]
        lower = loops[ring + 1]
        for i in range(_NCOL):
            j = (i + 1) % _NCOL
            face = bm.faces.new((lower[i], lower[j], upper[j], upper[i]))
            if ring in (4, 5) and i in (2, 3):
                eye_faces["L"].append(face)
            elif ring in (4, 5) and i in (24, 25):
                eye_faces["R"].append(face)
            elif ring in (10, 11) and i in (25, 26, 27, 0, 1, 2):
                mouth_faces.append(face)

    # Firm chin, pinned to the landmark, a little wider than a point.
    loops[14][0].co = (0.0, -0.040, 0.670)
    loops[14][1].co = (0.013, -0.036, 0.672)
    loops[14][27].co = (-0.013, -0.036, 0.672)

    if len(eye_faces["L"]) != 4 or len(eye_faces["R"]) != 4 or len(mouth_faces) != 12:
        raise RuntimeError("eye or mouth patch did not land on the cage loops")
    _carve_eye(bm, loops, (2, 3, 4), _EYE_L, eye_faces["L"])
    _carve_eye(bm, loops, (24, 25, 26), _EYE_R, eye_faces["R"])
    _carve_mouth(bm, loops, mouth_faces)
    _require_quads(bm)
    return bm


def _carve_eye(bm, loops, cols, eye, faces):
    """Two edge loops around the socket, bowl recessed behind the landmark."""
    left, mid, right = cols
    r0, r1, r2 = 4, 5, 6
    v00, v10, v20 = loops[r0][left], loops[r0][mid], loops[r0][right]
    v01, v11, v21 = loops[r1][left], loops[r1][mid], loops[r1][right]
    v02, v12, v22 = loops[r2][left], loops[r2][mid], loops[r2][right]
    # CCW when looking at the face from -Y: bottom-left, around, to mid-left.
    boundary = [v02, v12, v22, v21, v20, v10, v00, v01]
    _drop_faces(bm, faces)

    ex, ey, ez = eye
    outer_sign = 1.0 if ex > 0.0 else -1.0
    radii = ((0.0145, 0.0110, 0.0), (0.0092, 0.0070, 0.0045), (0.0050, 0.0038, 0.0085))
    loops_v = []
    for rx, rz, recess in radii:
        made = []
        for k in range(8):
            ang = math.radians(-135.0 + 45.0 * k)
            droop = 0.0014 * max(0.0, math.cos(ang) * outer_sign)
            co = (
                ex + math.cos(ang) * rx,
                ey + recess,
                ez + math.sin(ang) * rz - droop * (rx / 0.0145),
            )
            if recess == 0.0:
                boundary[k].co = co
                made.append(boundary[k])
            else:
                made.append(bm.verts.new(co))
        loops_v.append(made)
    v11.co = (ex, ey + 0.0115, ez)

    outer, middle, inner = loops_v
    for k in range(8):
        k2 = (k + 1) % 8
        _quad(bm, (outer[k], outer[k2], middle[k2], middle[k]))
        _quad(bm, (middle[k], middle[k2], inner[k2], inner[k]))
    center = v11
    _quad(bm, (inner[0], inner[1], center, inner[7]))
    _quad(bm, (inner[1], inner[2], inner[3], center))
    _quad(bm, (center, inner[3], inner[4], inner[5]))
    _quad(bm, (inner[7], center, inner[5], inner[6]))


def _mouth_boundary(loops):
    cols = (25, 26, 27, 0, 1, 2, 3)
    bottom = [loops[12][c] for c in cols]
    right = [loops[11][cols[-1]]]
    top = [loops[10][c] for c in reversed(cols)]
    left = [loops[11][cols[0]]]
    return bottom + right + top + left


def _carve_mouth(bm, loops, faces):
    """Oval opening edge centered on the mouth landmark, floor recessed."""
    boundary = _mouth_boundary(loops)
    interior = [loops[11][c] for c in (26, 27, 0, 1, 2)]
    _drop_faces(bm, faces)
    for vert in interior:
        if vert.link_faces:
            raise RuntimeError("mouth interior vert is still attached")
        for edge in list(vert.link_edges):
            bm.edges.remove(edge)
        bm.verts.remove(vert)

    start = math.radians(-157.5)
    step = math.radians(22.5)
    opening = []
    for k, vert in enumerate(boundary):
        ang = start + k * step
        vert.co = (
            math.cos(ang) * 0.023,
            -0.101,
            _MOUTH[2] + math.sin(ang) * 0.0115,
        )
        opening.append(bm.verts.new((
            math.cos(ang) * 0.016,
            _MOUTH[1],
            _MOUTH[2] + math.sin(ang) * 0.0065,
        )))

    # 7 across by 3 tall. The rim is the opening loop; the middle row sinks.
    grid = [[None] * 3 for _ in range(7)]
    slot = 0
    for ix in range(7):
        grid[ix][0] = opening[slot]
        slot += 1
    grid[6][1] = opening[slot]
    slot += 1
    for ix in range(6, -1, -1):
        grid[ix][2] = opening[slot]
        slot += 1
    grid[0][1] = opening[slot]
    for ix in range(1, 6):
        u = (ix - 3) / 3.0
        grid[ix][1] = bm.verts.new((u * 0.009, -0.096, _MOUTH[2]))

    for k in range(16):
        k2 = (k + 1) % 16
        _quad(bm, (boundary[k], boundary[k2], opening[k2], opening[k]))
    for iy in range(2):
        for ix in range(6):
            _quad(bm, (
                grid[ix][iy],
                grid[ix + 1][iy],
                grid[ix + 1][iy + 1],
                grid[ix][iy + 1],
            ))


def _ear_point(a, ring, side):
    theta = 2.0 * math.pi * (a / 12.0)
    lobe = max(0.0, -math.cos(theta))
    radial = (1.00, 0.90, 0.72, 0.58, 0.40)[ring]
    y = math.sin(theta) * 0.0138 * radial
    z = math.cos(theta) * 0.0295 * radial
    y *= 1.0 - 0.30 * lobe
    z = z * (1.0 - 0.06 * lobe) - 0.0015 * lobe
    y += z * 0.22
    protrude = (0.0030, 0.0112, 0.0040, 0.0082, 0.0026)[ring]
    protrude *= 1.0 - 0.55 * lobe
    protrude *= 1.0 - 0.20 * max(0.0, -math.sin(theta))
    if ring == 1:
        y += math.sin(theta) * 0.0015 * radial
        z += math.cos(theta) * 0.0016 * radial
    return ((0.0686 + protrude) * side, -0.01 + y, 0.76 + z)


def _ear_face(bm, verts, side):
    if side < 0.0:
        verts = tuple(reversed(verts))
    bm.faces.new(verts)


def _build_ear(side):
    """Shelled ear. The second loop is the helix crest, not a ball."""
    bm = bmesh.new()
    rings = []
    for ring in range(5):
        rings.append([
            bm.verts.new(_ear_point(a, ring, side)) for a in range(12)
        ])
    for ring in range(4):
        outer = rings[ring]
        inner = rings[ring + 1]
        for a in range(12):
            b = (a + 1) % 12
            _ear_face(bm, (outer[a], outer[b], inner[b], inner[a]), side)

    _ear_cap(bm, rings[4], side, 0.0690, front=True)
    _ear_cap(bm, rings[0], side, 0.0650, front=False)
    _require_quads(bm)
    return bm


def _ear_cap(bm, rim, side, depth_x, front):
    grid = [[None] * 5 for _ in range(3)]
    for a, (ix, iy) in enumerate(_EAR_CAP):
        grid[ix][iy] = rim[a]
    # iy 0 is the top of the loop, iy 4 the lobe.
    for iy, t in ((1, 0.50), (2, 0.0), (3, -0.50)):
        z = 0.76 + t * 0.013
        y = -0.01 + (z - 0.76) * 0.22 + t * 0.003
        grid[1][iy] = bm.verts.new((depth_x * side, y, z))
    for ix in range(2):
        for iy in range(4):
            verts = (
                grid[ix][iy],
                grid[ix + 1][iy],
                grid[ix + 1][iy + 1],
                grid[ix][iy + 1],
            )
            if not front:
                verts = (
                    grid[ix][iy],
                    grid[ix][iy + 1],
                    grid[ix + 1][iy + 1],
                    grid[ix + 1][iy],
                )
            _ear_face(bm, verts, side)


def build(collection):
    """Create Lok_Head, Lok_Ear_R, and Lok_Ear_L. Return the objects."""
    mat = spec.material("M_Lok_Skin", spec.SKIN)
    made = []
    head = spec.new_object("Lok_Head", _build_head_shell(), collection, mat)
    if len(head.data.vertices) != 594:
        raise RuntimeError("Lok_Head vertex count drifted from the cage")
    made.append(head)
    for name, side in (("Lok_Ear_R", -1.0), ("Lok_Ear_L", 1.0)):
        ear = spec.new_object(name, _build_ear(side), collection, mat)
        if len(ear.data.vertices) != 66:
            raise RuntimeError("%s vertex count drifted from the cage" % name)
        made.append(ear)
    return made
