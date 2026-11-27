"""Nose and closed mouth cages for Baba Lokenath.

Quad sheets in the shared meter space. The character faces -Y, so the nose
tip is the most forward point of the face. The assembler subdivides.

The nose is a long straight bridge from the glabella to a slightly broad
tip, then wraps under into two nostril wings. Each wing carries an open
eight-edge nostril hole. The mouth is a closed lip sheet: a thin upper lip,
a fuller lower lip, and a short crease past each corner. No teeth.

Importing this module does not build anything.
"""

import sys
from pathlib import Path

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec

# Landmarks this part is required to hit.
_BRIDGE = (0.0, -0.090, 0.820)
_TIP = (0.0, -0.125, 0.765)
_MOUTH = (0.0, -0.105, 0.725)

# Seven samples across a row. Index 3 is the midline.
_FRAC = (-1.0, -0.66, -0.32, 0.0, 0.32, 0.66, 1.0)
# Bridge to tip, inclusive. The last sample is the tip.
_DORSUM_T = (0.0, 0.20, 0.40, 0.60, 0.80, 1.0)

# Infratip: the surface has wrapped behind the tip, wings starting to flare.
_INFRA_Y = -0.1175
_INFRA_Z = 0.7575
_INFRA_HALF = 0.0200
_INFRA_BACK = 0.0045
_INFRA_DROP = 0.0022

# Septum under the tip, tapering back toward the lip. (y, z, half_x)
_COLUMELLA = (
    (-0.1125, 0.7520, 0.0058),
    (-0.1070, 0.7470, 0.0050),
    (-0.1015, 0.7420, 0.0042),
)

# Mouth columns. Index 0 and 6 are the corner creases, just outside the lips.
# Index 1 and 5 are the commissures: 0.045 wide.
_MOUTH_X = (-0.0280, -0.0225, -0.0115, 0.0, 0.0115, 0.0225, 0.0280)
# Bottom to top. Index 4 is the closed seam.
_MOUTH_Z = (0.706, 0.710, 0.715, 0.720, 0.725, 0.728, 0.731)
# Centerline Y. The seam sits behind both lips; the lower lip projects more.
_MOUTH_Y = (-0.100, -0.107, -0.112, -0.110, -0.105, -0.108, -0.102)


def build(collection):
    """Create Lok_Nose and Lok_Mouth. Returns the new objects."""
    skin = spec.material("M_Lok_Skin", spec.SKIN)
    return [
        _nose(collection, skin),
        _mouth(collection, skin),
    ]


def _half_width(t):
    """Narrow at the root, slightly broad at the tip."""
    return 0.0115 + 0.0030 * t + 0.0045 * t * t


def _center_yz(t):
    """Straight line from the bridge landmark to the tip landmark."""
    if t >= 1.0:
        return _TIP[1], _TIP[2]
    y = _BRIDGE[1] + (_TIP[1] - _BRIDGE[1]) * t
    z = _BRIDGE[2] + (_TIP[2] - _BRIDGE[2]) * t
    return y, z


def _across(y, z, half, back, drop):
    """One transverse row. Sides fall back and down off a center ridge."""
    row = []
    for f in _FRAC:
        if abs(f) < 1e-9:
            row.append((0.0, y, z))
            continue
        arch = abs(f) ** 1.45
        row.append((f * half, y + arch * back, z - arch * drop))
    return row


def _co(vert):
    return (vert.co[0], vert.co[1], vert.co[2])


def _shift(base, dx, dy, dz):
    return (base[0] + dx, base[1] + dy, base[2] + dz)


def _new(bm, co):
    return bm.verts.new(co)


def _quad(bm, a, b, c, d):
    """CCW when seen from outside. For the front of the face that is -Y."""
    return bm.faces.new((a, b, c, d))


def _hole_ring(bm, outer, scale, tuck):
    """Open 8-edge nostril. outer is CCW seen from outside the hole.

    The boundary loop is the nostril hole edge. Hole verts are pulled
    toward the ring center and tucked into the nose (+Y, +Z).
    """
    coords = [_co(v) for v in outer]
    n = len(coords)
    center = [0.0, 0.0, 0.0]
    for p in coords:
        for i in range(3):
            center[i] += p[i]
    center = [center[i] / n for i in range(3)]
    hole = []
    for p in coords:
        h = tuple(center[i] + (p[i] - center[i]) * scale + tuck[i] for i in range(3))
        hole.append(_new(bm, h))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append(_quad(bm, outer[i], outer[j], hole[j], hole[i]))
    return hole, faces


def _mirror_vert(bm, vert, cache):
    hit = cache.get(vert)
    if hit is not None:
        return hit
    x, y, z = _co(vert)
    made = _new(bm, (-x, y, z))
    cache[vert] = made
    cache[made] = vert
    return made


def _mirror_faces(bm, faces, cache):
    """Reflect faces across X and reverse winding so normals stay outward."""
    made = []
    for face in faces:
        mirrored = [_mirror_vert(bm, v, cache) for v in face.verts]
        mirrored.reverse()
        made.append(bm.faces.new(tuple(mirrored)))
    return made


def _nose(collection, skin):
    bm = bmesh.new()
    rows = []
    for t in _DORSUM_T:
        y, z = _center_yz(t)
        back = 0.0055 + 0.0025 * t
        drop = 0.0036 + 0.0010 * t
        rows.append([_new(bm, p) for p in _across(y, z, _half_width(t), back, drop)])
    # Literal tip, not a computed lerp.
    rows[-1][3].co = _TIP

    infra = [_new(bm, p) for p in _across(
        _INFRA_Y, _INFRA_Z, _INFRA_HALF, _INFRA_BACK, _INFRA_DROP,
    )]
    rows.append(infra)

    for r in range(len(rows) - 1):
        for c in range(6):
            _quad(bm, rows[r][c], rows[r + 1][c], rows[r + 1][c + 1], rows[r][c + 1])

    # Columella: three rows, left / center / right, hanging off the infratip.
    colu = []
    for y, z, half in _COLUMELLA:
        colu.append([
            _new(bm, (-half, y + 0.0010, z - 0.0005)),
            _new(bm, (0.0, y, z)),
            _new(bm, (half, y + 0.0010, z - 0.0005)),
        ])
    septum_top = [infra[2], infra[3], infra[4]]
    bands = [septum_top] + colu
    for upper, lower in zip(bands, bands[1:]):
        _quad(bm, upper[0], lower[0], lower[1], upper[1])
        _quad(bm, upper[1], lower[1], lower[2], upper[2])

    # Left wing and nostril. dx > 0 steps a left-side point toward the midline.
    side = _co(infra[0])
    mid = _co(infra[1])
    inner = _co(infra[2])
    front_lat = _new(bm, _shift(side, 0.0040, 0.0010, -0.0030))
    front = _new(bm, _shift(mid, 0.0032, 0.0015, -0.0028))
    lateral = _new(bm, _shift(side, 0.0005, 0.0065, -0.0070))
    wing = _new(bm, _shift(side, -0.0030, 0.0045, -0.0048))
    back_lat = _new(bm, _shift(side, 0.0028, 0.0120, -0.0120))
    wing_back = _new(bm, _shift(side, -0.0005, 0.0125, -0.0123))
    # Posterior rim sits behind the septum corner so the sill quad stays convex.
    back = _new(bm, _shift(inner, -0.0030, 0.0190, -0.0150))
    alar = _new(bm, _shift(side, 0.0020, 0.0165, -0.0168))
    sill_out = _new(bm, _shift(side, 0.0055, 0.0162, -0.0173))
    sill_in = _new(bm, _shift(inner, 0.0020, 0.0220, -0.0200))

    c7, c8, c9 = colu
    # Around the hole, CCW when looking into it from the front-below.
    outer = [
        front_lat, lateral, back_lat, back,
        c9[0], c8[0], c7[0], front,
    ]
    _holes, ring_faces = _hole_ring(bm, outer, scale=0.58, tuck=(0.0, 0.0032, 0.0022))

    wing_faces = [
        _quad(bm, infra[0], front_lat, front, infra[1]),
        _quad(bm, infra[1], front, c7[0], infra[2]),
        _quad(bm, infra[0], wing, lateral, front_lat),
        _quad(bm, wing, wing_back, back_lat, lateral),
        _quad(bm, wing_back, alar, sill_out, back_lat),
        _quad(bm, sill_out, sill_in, back, back_lat),
        _quad(bm, sill_in, c9[1], c9[0], back),
    ]
    wing_faces.extend(ring_faces)

    cache = {}
    for row in rows:
        for c, vert in enumerate(row):
            cache[vert] = row[6 - c]
    for band in colu:
        cache[band[0]] = band[2]
        cache[band[2]] = band[0]
        cache[band[1]] = band[1]
    _mirror_faces(bm, wing_faces, cache)

    bm.normal_update()
    return spec.new_object("Lok_Nose", bm, collection, skin)


def _mouth_point(ix, iz):
    """Closed lips. Upper lip is a thin band; the lower lip is fuller.

    Columns 0 and 6 pinch back into the cheek as the corner creases.
    The seam center is the mouth landmark.
    """
    x = _MOUTH_X[ix]
    z = _MOUTH_Z[iz]
    y = _MOUTH_Y[iz]
    ax = abs(x)
    fall = min(ax / 0.0225, 1.0) ** 1.6
    z = _MOUTH[2] + (z - _MOUTH[2]) * (1.0 - 0.62 * fall)
    y += 0.008 * fall
    if ax > 0.024:
        z = _MOUTH[2] + (z - _MOUTH[2]) * 0.35
        y += 0.004
    if iz >= 5 and ax < 0.012:
        z += 0.0013 * (1.0 - ax / 0.012)
    if iz in (2, 3) and ax < 0.012:
        z -= 0.0011 * (1.0 - ax / 0.012)
    if ix == 3 and iz == 4:
        return _MOUTH
    return (x, y, z)


def _mouth(collection, skin):
    bm = bmesh.new()
    nx = len(_MOUTH_X)
    nz = len(_MOUTH_Z)
    verts = spec.grid(bm, nx, nz, 1.0, 1.0)
    for ix in range(nx):
        for iz in range(nz):
            verts[ix][iz].co = _mouth_point(ix, iz)
    bm.normal_update()
    return spec.new_object("Lok_Mouth", bm, collection, skin)
