"""Hair cap and coiled topknot for Baba Lokenath.

Quad cages in the shared landmark space. Character faces -Y.
The cap is a thin shell combed back over the cranium. The bun is a
lathed stack of quad rings, not a sphere.
"""

import math
import sys
from pathlib import Path

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec


# Center column. v = 0 is the forehead hairline; v = 1 is the nape. Value is (y, z).
_SPINE = (
    (0.00, (-0.070, 0.860)),
    (0.12, (-0.042, 0.892)),
    (0.24, (-0.014, 0.904)),
    (0.36, (0.004, 0.910)),
    (0.48, (0.020, 0.908)),
    (0.60, (0.038, 0.898)),
    (0.72, (0.052, 0.872)),
    (0.84, (0.064, 0.828)),
    (0.92, (0.072, 0.798)),
    (1.00, (0.078, 0.774)),
)
# Half-width. Widest point stays inside x = ±0.08.
_WIDTH = (
    (0.00, 0.050),
    (0.20, 0.068),
    (0.40, 0.075),
    (0.60, 0.064),
    (0.80, 0.046),
    (1.00, 0.032),
)
# How far the lateral edge drops below the spine, in metres.
_DROP = (
    (0.00, 0.012),
    (0.20, 0.034),
    (0.40, 0.048),
    (0.58, 0.044),
    (0.76, 0.028),
    (1.00, 0.010),
)
# Temples sit behind the forehead center; the nape sides sit in front of the occiput.
_SIDE_Y = (
    (0.00, 0.024),
    (0.28, 0.010),
    (0.52, -0.006),
    (0.76, -0.014),
    (1.00, -0.018),
)

_CAP_U = 13
_CAP_V = 12
_HAIR_THICK = 0.006

_BUN_RINGS = 8
_BUN_SEGS = 8
_BUN_BASE = (0.0, 0.01, 0.91)
_BUN_TIP = (0.0, 0.00, 1.02)


def _lerp(a, b, t):
    return a + (b - a) * t


def _sample(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            if isinstance(v0, tuple):
                return tuple(_lerp(v0[i], v1[i], u) for i in range(len(v0)))
            return _lerp(v0, v1, u)
    return keys[-1][1]


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _seat_under_bun(x, y, z):
    """A low smooth pad so the bun's flat base sinks into the crown."""
    rad = math.hypot(x - _BUN_BASE[0], y - _BUN_BASE[1])
    reach = 0.066
    if rad >= reach:
        return (x, y, z)
    dome = 0.916 - (rad / 0.058) ** 2 * 0.018
    if dome <= z:
        return (x, y, z)
    if rad <= 0.040:
        return (x, y, dome)
    u = (rad - 0.040) / (reach - 0.040)
    w = 0.5 + 0.5 * math.cos(math.pi * min(1.0, u))
    return (x, y, z + (dome - z) * w)


def _cap_point(u, v):
    spine_y, spine_z = _sample(_SPINE, v)
    width = _sample(_WIDTH, v)
    drop = _sample(_DROP, v)
    side_y = _sample(_SIDE_Y, v)
    ang = math.pi * (u - 0.5)
    blend = math.cos(ang)
    x = math.sin(ang) * width
    y = spine_y + (1.0 - blend) * side_y
    z = spine_z - (1.0 - blend) * drop
    return _seat_under_bun(x, y, z)


def _cap_grid():
    grid = []
    for i in range(_CAP_U):
        u = i / (_CAP_U - 1)
        col = []
        for j in range(_CAP_V):
            v = j / (_CAP_V - 1)
            col.append(_cap_point(u, v))
        grid.append(col)
    return grid


def _outward_normals(grid):
    nu = len(grid)
    nv = len(grid[0])
    normals = []
    for i in range(nu):
        col = []
        i0, i1 = max(0, i - 1), min(nu - 1, i + 1)
        for j in range(nv):
            j0, j1 = max(0, j - 1), min(nv - 1, j + 1)
            du = _sub(grid[i1][j], grid[i0][j])
            dv = _sub(grid[i][j1], grid[i][j0])
            n = _cross(du, dv)
            length = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
            if length < 1e-8:
                p = grid[i][j]
                n = (p[0], p[1] + 0.01, p[2] - 0.78)
                length = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
            n = (n[0] / length, n[1] / length, n[2] / length)
            p = grid[i][j]
            away = (p[0], p[1] + 0.01, p[2] - 0.78)
            if n[0] * away[0] + n[1] * away[1] + n[2] * away[2] < 0.0:
                n = (-n[0], -n[1], -n[2])
            col.append(n)
        normals.append(col)
    return normals


def _offset(grid, normals, scale):
    out = []
    for i, col in enumerate(grid):
        shifted = []
        for j, p in enumerate(col):
            n = normals[i][j]
            shifted.append((p[0] + n[0] * scale, p[1] + n[1] * scale, p[2] + n[2] * scale))
        out.append(shifted)
    return out


def _new_verts(bm, grid):
    verts = []
    for col in grid:
        verts.append([bm.verts.new(p) for p in col])
    return verts


def _quad(bm, a, b, c, d):
    bm.faces.new((a, b, c, d))


def _grid_faces(bm, verts, outward):
    nu = len(verts)
    nv = len(verts[0])
    for i in range(nu - 1):
        for j in range(nv - 1):
            a = verts[i][j]
            b = verts[i + 1][j]
            c = verts[i + 1][j + 1]
            d = verts[i][j + 1]
            if outward:
                _quad(bm, a, b, c, d)
            else:
                _quad(bm, a, d, c, b)


def _bridge(bm, loop_a, loop_b, flip):
    """Quad strip. loop_a is the outer rim, loop_b the matching inner rim."""
    for i in range(len(loop_a) - 1):
        a0, a1 = loop_a[i], loop_a[i + 1]
        b0, b1 = loop_b[i], loop_b[i + 1]
        if flip:
            _quad(bm, a0, a1, b1, b0)
        else:
            _quad(bm, a0, b0, b1, a1)


def _column(verts, index):
    return [row[index] for row in verts]


def _orient_outward(bm):
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    top = max(bm.faces, key=lambda face: face.calc_center_median().z)
    if top.normal.z < 0.0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.normal_update()


def _hair_cap(collection, mat):
    outer = _cap_grid()
    normals = _outward_normals(outer)
    inner = _offset(outer, normals, -_HAIR_THICK)

    bm = bmesh.new()
    ov = _new_verts(bm, outer)
    iv = _new_verts(bm, inner)
    bm.verts.ensure_lookup_table()
    _grid_faces(bm, ov, True)
    _grid_faces(bm, iv, False)
    # Flip the rims whose boundary edge runs against the outer-face winding.
    _bridge(bm, ov[0], iv[0], True)
    _bridge(bm, _column(ov, 0), _column(iv, 0), False)
    _bridge(bm, ov[-1], iv[-1], False)
    _bridge(bm, _column(ov, _CAP_V - 1), _column(iv, _CAP_V - 1), True)
    _orient_outward(bm)
    return spec.new_object("Lok_HairCap", bm, collection, mat)


def _bun_radius(t, angle, ring_index):
    """Wide at the base (~0.045) and gathered toward the tip. Two soft coil turns."""
    if t <= 0.55:
        taper = _lerp(0.045, 0.040, t / 0.55)
    else:
        u = (t - 0.55) / 0.45
        taper = _lerp(0.040, 0.010, u ** 1.35)
    damp = math.sin(math.pi * t)
    lobe = 0.07 * damp * math.sin(2.0 * angle + ring_index * 0.95)
    groove = 0.0045 * damp * math.sin(4.0 * math.pi * t)
    return max(0.006, taper * (1.0 + lobe) + groove)


def _bun_center(t):
    amp = 0.0032 * math.sin(math.pi * t)
    phase = t * 2.0 * math.pi * 1.5
    return (
        _lerp(_BUN_BASE[0], _BUN_TIP[0], t) + amp * math.cos(phase),
        _lerp(_BUN_BASE[1], _BUN_TIP[1], t) + amp * math.sin(phase),
        _lerp(_BUN_BASE[2], _BUN_TIP[2], t),
    )


def _end_cap(bm, ring, center, upward):
    """Four quads closing an 8-vertex ring. No triangles."""
    for k in range(0, _BUN_SEGS, 2):
        a = ring[k]
        b = ring[(k + 1) % _BUN_SEGS]
        prev = ring[(k - 1) % _BUN_SEGS]
        if upward:
            _quad(bm, a, b, center, prev)
        else:
            _quad(bm, a, prev, center, b)


def _topknot(collection, mat):
    bm = bmesh.new()
    rings = []
    for i in range(_BUN_RINGS):
        t = i / _BUN_RINGS
        center = _bun_center(t)
        ring = []
        for s in range(_BUN_SEGS):
            angle = 2.0 * math.pi * s / _BUN_SEGS
            radius = _bun_radius(t, angle, i)
            ring.append(bm.verts.new((
                center[0] + radius * math.cos(angle),
                center[1] + radius * math.sin(angle),
                center[2],
            )))
        rings.append(ring)
    tip = bm.verts.new(_BUN_TIP)
    base = bm.verts.new(_BUN_BASE)
    bm.verts.ensure_lookup_table()

    for i in range(_BUN_RINGS - 1):
        for s in range(_BUN_SEGS):
            s2 = (s + 1) % _BUN_SEGS
            _quad(bm, rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s])
    _end_cap(bm, rings[-1], tip, True)
    _end_cap(bm, rings[0], base, False)
    _orient_outward(bm)
    return spec.new_object("Lok_Topknot", bm, collection, mat)


def build(collection):
    mat = spec.material("M_Lok_Hair", spec.HAIR)
    return [
        _hair_cap(collection, mat),
        _topknot(collection, mat),
    ]
