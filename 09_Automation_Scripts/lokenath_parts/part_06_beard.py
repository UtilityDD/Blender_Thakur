"""Beard, mustache, and forehead tilak cages for Baba Lokenath.

Quad sheets only. The assembler adds the Subdivision Surface.
Meters, Z up, character faces -Y. Importing this module does not build anything.
"""

import math
import os
import sys

import bmesh

_PARTS = os.path.dirname(os.path.abspath(__file__))
if _PARTS not in sys.path:
    sys.path.insert(0, _PARTS)

import spec


def build(collection):
    """Create the mustache, beard, and tilak. Return the new objects."""
    hair = spec.material("M_Lok_Hair", spec.HAIR)
    return [
        _mustache(collection, hair),
        _beard(collection, hair),
        _tilak_white(collection),
        _tilak_saffron(collection),
    ]


def _sheet(name, nx, nz, coord, collection, mat):
    """nx by nz vertex grid. iz increases with +Z so faces point toward -Y."""
    bm = bmesh.new()
    verts = spec.grid(bm, nx, nz, 1.0, 1.0)
    for ix in range(nx):
        for iz in range(nz):
            verts[ix][iz].co = coord(ix, iz, nx, nz)
    return spec.new_object(name, bm, collection, mat)


def _mustache(collection, hair):
    """Upper-lip band. Outer top corners sit on the given span and droop."""

    def coord(ix, iz, nx, nz):
        t = ix / (nx - 1)
        arch = math.sin(math.pi * t)
        x = -0.04 + 0.08 * t
        y = -0.11 - 0.008 * arch
        z_top = 0.735 + 0.005 * arch
        z_bot = z_top - 0.012 - 0.003 * (1.0 - arch)
        fz = iz / (nz - 1)
        z = z_bot + (z_top - z_bot) * fz
        y -= 0.003 * math.sin(math.pi * fz)
        if ix in (0, nx - 1) and iz == nz - 1:
            x = -0.04 if ix == 0 else 0.04
            y = -0.11
            z = 0.735
        return (x, y, z)

    return _sheet("Lok_Mustache", 9, 3, coord, collection, hair)


def _beard(collection, hair):
    """Long tapered sheet: wide at the cheeks, rounded at the chest, center part."""

    def coord(ix, iz, nx, nz):
        mid = (nx - 1) // 2
        # Tip row is a shallow arc so the end is round, not a cut-off board.
        if iz == 0:
            ang = ((ix - mid) / mid) * (math.pi * 0.5)
            lift = 1.0 - math.cos(ang)
            return (
                math.sin(ang) * 0.008,
                -0.07 + lift * 0.003,
                0.42 + lift * 0.014,
            )
        t = 1.0 - iz / (nz - 1)  # 0 at the cheeks, 1 at the tip
        u = (ix - mid) / mid
        k = abs(u)
        half = 0.0425 * ((1.0 - t) ** 1.45) + 0.0075
        x = u * half
        if iz in (3, 4, 5):
            x += 0.004 if iz % 2 == 0 else -0.004
        z_c = 0.70 * (1.0 - t) + 0.42 * t
        z_e = 0.716 * (1.0 - t) + 0.436 * t
        z = z_c + (z_e - z_c) * (k ** 0.9)
        y_c = -0.106 * (1.0 - t) - 0.07 * t - 0.020 * math.sin(math.pi * t)
        y_e = -0.096 * (1.0 - t) - 0.068 * t
        y = y_c + (y_e - y_c) * (k ** 1.1)
        if ix == mid:
            y += min(0.006, half * 0.18)
        return (x, y, z)

    # 8 vertical loops -> 7 quad rows (within the 6..8 cage range).
    return _sheet("Lok_Beard", 9, 8, coord, collection, hair)


def _tilak_white(collection):
    """U of thin quad strips, centered on the forehead."""
    mat = spec.material("M_Lok_TilakWhite", spec.TILAK_WHITE)
    radius = 0.0064
    half = 0.0016
    z_top = 0.859
    z_join = 0.839
    pts = []
    for i in range(4):
        f = i / 4.0
        pts.append((-radius, z_top + (z_join - z_top) * f))
    for k in range(5):
        ang = math.pi + math.pi * k / 4.0
        pts.append((radius * math.cos(ang), z_join + radius * math.sin(ang)))
    for i in range(1, 5):
        f = i / 4.0
        pts.append((radius, z_join + (z_top - z_join) * f))

    tang = []
    n = len(pts)
    for i in range(n):
        i0 = 0 if i == 0 else i - 1
        i1 = n - 1 if i == n - 1 else i + 1
        dx = pts[i1][0] - pts[i0][0]
        dz = pts[i1][1] - pts[i0][1]
        length = math.hypot(dx, dz) or 1.0
        tang.append((dx / length, dz / length))

    bm = bmesh.new()
    outer = []
    inner = []
    for (x, z), (tx, tz) in zip(pts, tang):
        px, pz = tz, -tx
        y = -0.095 - 0.004 * (1.0 - min(1.0, (x / 0.008) ** 2))
        outer.append(bm.verts.new((x + px * half, y, z + pz * half)))
        inner.append(bm.verts.new((x - px * half, y, z - pz * half)))
    for i in range(n - 1):
        bm.faces.new((outer[i], outer[i + 1], inner[i + 1], inner[i]))
    return spec.new_object("Lok_TilakWhite", bm, collection, mat)


def _tilak_saffron(collection):
    """Vertical stroke in the middle of the U, set just in front of it."""
    mat = spec.material("M_Lok_TilakSaffron", spec.TILAK_SAFFRON)

    def coord(ix, iz, nx, nz):
        fz = iz / (nz - 1)
        z = 0.838 + 0.018 * fz
        half = 0.0012 + 0.0004 * math.sin(math.pi * fz)
        x = -half if ix == 0 else half
        return (x, -0.103, z)

    return _sheet("Lok_TilakSaffron", 2, 6, coord, collection, mat)
