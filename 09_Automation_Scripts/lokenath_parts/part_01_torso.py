"""Skin torso control cage for Baba Lokenath.

Adult elder male, lean, seated upright. Bare chest. Quad cage only.
The neck stays open at the neck-base landmark and both armholes stay
open on the shoulder landmarks so the neck and arms can join.

Character faces -Y. +X is character left (the shoulder the robe will cover).
"""

import math
import os
import sys

import bmesh
import bpy

_PART_DIR = os.path.dirname(os.path.abspath(__file__))
if _PART_DIR not in sys.path:
    sys.path.insert(0, _PART_DIR)

import spec


# Horizontal stations, seat to shoulder yoke. Front-center samples on the
# hip, belly, and chest stations are the surface landmarks.
# side_lift raises the lateral verts; back_lift raises the back.
_STATIONS = (
    {"name": "seat", "z": 0.108, "half_w": 0.138, "y_front": 0.046, "y_back": 0.124, "power": 2.15, "side_lift": 0.0, "back_lift": 0.0},
    {"name": "hip", "z": 0.160, "half_w": 0.160, "y_front": 0.020, "y_back": 0.134, "power": 2.20, "side_lift": 0.0, "back_lift": 0.0},
    {"name": "low", "z": 0.240, "half_w": 0.146, "y_front": -0.012, "y_back": 0.112, "power": 2.05, "side_lift": 0.0, "back_lift": 0.0},
    {"name": "belly", "z": 0.320, "half_w": 0.134, "y_front": -0.050, "y_back": 0.096, "power": 2.00, "side_lift": 0.0, "back_lift": 0.0},
    {"name": "mid", "z": 0.400, "half_w": 0.140, "y_front": -0.070, "y_back": 0.084, "power": 2.15, "side_lift": 0.0, "back_lift": 0.0},
    {"name": "chest", "z": 0.480, "half_w": 0.152, "y_front": -0.090, "y_back": 0.070, "power": 2.45, "side_lift": 0.0, "back_lift": 0.0},
    {"name": "under", "z": 0.516, "half_w": 0.154, "y_front": -0.082, "y_back": 0.068, "power": 2.25, "side_lift": 0.0, "back_lift": 0.0},
    {"name": "axilla", "z": 0.540, "half_w": 0.148, "y_front": -0.072, "y_back": 0.064, "power": 2.15, "side_lift": 0.006, "back_lift": 0.004},
    {"name": "yoke", "z": 0.562, "half_w": 0.140, "y_front": -0.064, "y_back": 0.056, "power": 2.10, "side_lift": 0.046, "back_lift": 0.012},
)

_NX = 8
_NY = 4
_NLOOP = 2 * (_NX + _NY)

# 2x2 side patch removed for each armhole, between these stations.
_ARM_LO = 6  # under
_ARM_MID = 7  # axilla (center vert of the patch is omitted)
_ARM_HI = 8  # yoke

# Collar. Lateral width 0.09, centered on the neck-base landmark.
_NECK_RX = 0.045
_NECK_RY = 0.036
_NECK_Z = 0.56
_NECK_TILT = 0.012

# Armhole rim, character left (+X). An ellipse in the plane of the hanging arm,
# walked in the same order as the side-patch boundary. Equal steps keep the
# centroid on the shoulder landmark.
_ARM_UP = (-0.50, 0.0, 0.78)
_ARM_FRONT = (0.12, -0.96, 0.08)
_ARM_RU = 0.036
_ARM_RV = 0.042
_ARM_ANGLES = (135.0, 180.0, 225.0, 270.0, 315.0, 0.0, 45.0, 90.0)

_SHOULDER_L = (0.20, 0.00, 0.60)
_SHOULDER_R = (-0.20, 0.00, 0.60)

# Extra lift / lateral push for the deltoid loop between ribcage and rim.
_DELT_LIFT = (0.002, 0.000, 0.002, 0.006, 0.012, 0.014, 0.010, 0.004)
_DELT_OUT = (0.004, 0.010, 0.006, 0.002, 0.000, -0.002, 0.000, 0.004)


def _on_oval(x, y, half_w, y_front, y_back, power):
    """Project a point on the station rectangle onto its superellipse."""
    y_mid = 0.5 * (y_front + y_back)
    y_rad = 0.5 * (y_back - y_front)
    nx = 0.0 if half_w == 0.0 else x / half_w
    ny = 0.0 if y_rad == 0.0 else (y - y_mid) / y_rad
    weight = abs(nx) ** power + abs(ny) ** power
    if weight <= 1.0e-12:
        return 0.0, y_mid
    scale = weight ** (-1.0 / power)
    return nx * scale * half_w, y_mid + ny * scale * y_rad


def _z_at(x, y, station):
    half_w = station["half_w"]
    span = station["y_back"] - station["y_front"]
    side = 0.0 if half_w == 0.0 else min(1.0, abs(x) / half_w)
    back = 0.0 if span == 0.0 else (y - station["y_front"]) / span
    back = min(1.0, max(0.0, back))
    return station["z"] + station["side_lift"] * side + station["back_lift"] * back


def _loop_points(station):
    """Closed cross-section, starting at the front-right and walking toward +X."""
    half_w = station["half_w"]
    y_front = station["y_front"]
    y_back = station["y_back"]
    power = station["power"]
    rect = []
    for i in range(_NX):
        t = i / _NX
        rect.append((-half_w + 2.0 * half_w * t, y_front))
    for i in range(_NY):
        t = i / _NY
        rect.append((half_w, y_front + (y_back - y_front) * t))
    for i in range(_NX):
        t = i / _NX
        rect.append((half_w - 2.0 * half_w * t, y_back))
    for i in range(_NY):
        t = i / _NY
        rect.append((-half_w, y_back + (y_front - y_back) * t))
    pts = []
    for x, y in rect:
        ox, oy = _on_oval(x, y, half_w, y_front, y_back, power)
        pts.append((ox, oy, _z_at(ox, oy, station)))
    return pts


def _filled_xy(ix, iy, station):
    """Point inside the station oval. The square border matches the ring."""
    u = ix / _NX * 2.0 - 1.0
    v = iy / _NY * 2.0 - 1.0
    half_w = station["half_w"]
    y_mid = 0.5 * (station["y_front"] + station["y_back"])
    y_rad = 0.5 * (station["y_back"] - station["y_front"])
    au = abs(u)
    av = abs(v)
    reach = max(au, av)
    if reach <= 1.0e-8:
        return 0.0, y_mid
    sx, sy = _on_oval(
        (u / reach) * half_w,
        y_mid + (v / reach) * y_rad,
        half_w,
        station["y_front"],
        station["y_back"],
        station["power"],
    )
    return sx * reach, y_mid + (sy - y_mid) * reach


def _neck_points():
    """Eight collar verts. Centroid is the neck base; lateral width is 0.09."""
    pts = []
    for k in range(8):
        ang = -math.pi / 4.0 + k * math.pi / 4.0
        ca = math.cos(ang)
        sa = math.sin(ang)
        pts.append((
            _NECK_RX * sa,
            -_NECK_RY * ca,
            _NECK_Z - _NECK_TILT * ca,
        ))
    return pts


def _unit(v):
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / length, v[1] / length, v[2] / length)


def _arm_rim(side):
    """Eight rim verts centered exactly on that shoulder landmark."""
    center = _SHOULDER_L if side > 0 else _SHOULDER_R
    up = _unit(_ARM_UP)
    front = _ARM_FRONT
    along = up[0] * front[0] + up[1] * front[1] + up[2] * front[2]
    front = _unit((
        front[0] - up[0] * along,
        front[1] - up[1] * along,
        front[2] - up[2] * along,
    ))
    pts = []
    for deg in _ARM_ANGLES:
        ang = math.radians(deg)
        cu = math.cos(ang)
        cv = math.sin(ang)
        ox = _ARM_RU * cu * up[0] + _ARM_RV * cv * front[0]
        oy = _ARM_RU * cu * up[1] + _ARM_RV * cv * front[1]
        oz = _ARM_RU * cu * up[2] + _ARM_RV * cv * front[2]
        pts.append((center[0] + side * ox, center[1] + oy, center[2] + oz))
    return pts


def _lerp(a, b, t):
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def _newell(coords):
    nx = ny = nz = 0.0
    count = len(coords)
    for i in range(count):
        x1, y1, z1 = coords[i]
        x2, y2, z2 = coords[(i + 1) % count]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    return (nx, ny, nz)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _add_quad(bm, verts, outward):
    """Add a quad. Flip the winding when it faces opposite `outward`."""
    coords = [v.co for v in verts]
    if _dot(_newell(coords), outward) < 0.0:
        verts = (verts[0], verts[3], verts[2], verts[1])
    bm.faces.new(verts)


def _boundary_slots(side):
    """Loop-index slots around the side patch, in rim-role order."""
    if side > 0:
        front, mid, back = 9, 10, 11
    else:
        front, mid, back = 23, 22, 21
    return (
        (_ARM_LO, front),
        (_ARM_LO, mid),
        (_ARM_LO, back),
        (_ARM_MID, back),
        (_ARM_HI, back),
        (_ARM_HI, mid),
        (_ARM_HI, front),
        (_ARM_MID, front),
    )


def _skip_arm_faces():
    """Loft quads that would fill the armhole patches."""
    skip = set()
    for side in (1, -1):
        _front, mid, _back = (9, 10, 11) if side > 0 else (23, 22, 21)
        for ring in (_ARM_LO, _ARM_MID):
            skip.add((ring, mid - 1))
            skip.add((ring, mid))
    return skip


def _deltoid_point(side, body_co, hole_co, slot):
    mid = _lerp(body_co, hole_co, 0.48)
    return (
        mid[0] + side * _DELT_OUT[slot],
        mid[1],
        mid[2] + _DELT_LIFT[slot],
    )


def _centroid(verts):
    count = float(len(verts))
    return (
        sum(v.co[0] for v in verts) / count,
        sum(v.co[1] for v in verts) / count,
        sum(v.co[2] for v in verts) / count,
    )


def _bridge(bm, src, dst):
    """Quad strip. Normals point out of the channel between the two loops."""
    src_c = _centroid(src)
    dst_c = _centroid(dst)
    inside = (
        0.5 * (src_c[0] + dst_c[0]),
        0.5 * (src_c[1] + dst_c[1]),
        0.5 * (src_c[2] + dst_c[2]),
    )
    count = len(src)
    for i in range(count):
        j = (i + 1) % count
        quad = (src[i], src[j], dst[j], dst[i])
        at = (
            0.25 * (src[i].co[0] + src[j].co[0] + dst[j].co[0] + dst[i].co[0]),
            0.25 * (src[i].co[1] + src[j].co[1] + dst[j].co[1] + dst[i].co[1]),
            0.25 * (src[i].co[2] + src[j].co[2] + dst[j].co[2] + dst[i].co[2]),
        )
        _add_quad(bm, quad, (
            at[0] - inside[0],
            at[1] - inside[1],
            at[2] - inside[2],
        ))


def _build_cage(bm):
    skip = _skip_arm_faces()
    omitted = {(_ARM_MID, 10), (_ARM_MID, 22)}

    rings = []
    for station in _STATIONS:
        coords = _loop_points(station)
        ring = []
        for index, co in enumerate(coords):
            if (len(rings), index) in omitted:
                ring.append(None)
            else:
                vert = bm.verts.new(co)
                vert.co = co
                ring.append(vert)
        rings.append(ring)

    # Pin the three front landmarks. The station math already hits them;
    # this keeps the contract obvious if a station is edited later.
    rings[1][4].co = (0.0, 0.020, 0.160)  # hip
    rings[3][4].co = (0.0, -0.050, 0.320)  # belly
    rings[5][4].co = (0.0, -0.090, 0.480)  # chest

    for ring_index in range(len(rings) - 1):
        lower = rings[ring_index]
        upper = rings[ring_index + 1]
        for i in range(_NLOOP):
            if (ring_index, i) in skip:
                continue
            j = (i + 1) % _NLOOP
            bm.faces.new((lower[i], lower[j], upper[j], upper[i]))

    _cap_bottom(bm, rings[0])
    _cap_yoke(bm, rings[_ARM_HI])
    _open_shoulders(bm, rings)
    return rings


def _cap_bottom(bm, seat_ring):
    """Shallow seat. Boundary verts are the lowest body ring."""
    station = _STATIONS[0]
    grid = [[None] * (_NY + 1) for _ in range(_NX + 1)]
    for ix in range(_NX):
        grid[ix][0] = seat_ring[ix]
    for iy in range(_NY):
        grid[_NX][iy] = seat_ring[_NX + iy]
    for step in range(_NX):
        grid[_NX - step][_NY] = seat_ring[_NX + _NY + step]
    for step in range(_NY):
        grid[0][_NY - step] = seat_ring[_NX + _NY + _NX + step]

    for ix in range(1, _NX):
        for iy in range(1, _NY):
            x, y = _filled_xy(ix, iy, station)
            reach = max(abs(ix / _NX * 2.0 - 1.0), abs(iy / _NY * 2.0 - 1.0))
            z = station["z"] - 0.010 * (1.0 - reach) ** 2
            grid[ix][iy] = bm.verts.new((x, y, z))

    for ix in range(_NX):
        for iy in range(_NY):
            # Outward is down.
            bm.faces.new((
                grid[ix][iy],
                grid[ix][iy + 1],
                grid[ix + 1][iy + 1],
                grid[ix + 1][iy],
            ))


def _cap_yoke(bm, yoke_ring):
    """Shoulder yoke with an eight-vert neck hole centered on the neck base."""
    station = _STATIONS[_ARM_HI]
    grid = [[None] * (_NY + 1) for _ in range(_NX + 1)]
    for ix in range(_NX):
        grid[ix][0] = yoke_ring[ix]
    for iy in range(_NY):
        grid[_NX][iy] = yoke_ring[_NX + iy]
    for step in range(_NX):
        grid[_NX - step][_NY] = yoke_ring[_NX + _NY + step]
    for step in range(_NY):
        grid[0][_NY - step] = yoke_ring[_NX + _NY + _NX + step]

    neck = _neck_points()
    neck_at = {
        (3, 1): 0,
        (4, 1): 1,
        (5, 1): 2,
        (5, 2): 3,
        (5, 3): 4,
        (4, 3): 5,
        (3, 3): 6,
        (3, 2): 7,
    }
    for ix in range(1, _NX):
        for iy in range(1, _NY):
            if (ix, iy) == (4, 2):
                continue
            if (ix, iy) in neck_at:
                grid[ix][iy] = bm.verts.new(neck[neck_at[(ix, iy)]])
            else:
                x, y = _filled_xy(ix, iy, station)
                grid[ix][iy] = bm.verts.new((x, y, _z_at(x, y, station)))

    for ix in range(_NX):
        for iy in range(_NY):
            if ix in (3, 4) and iy in (1, 2):
                continue
            bm.faces.new((
                grid[ix][iy],
                grid[ix + 1][iy],
                grid[ix + 1][iy + 1],
                grid[ix][iy + 1],
            ))


def _open_shoulders(bm, rings):
    """Bridge each side patch out to an armhole centered on the shoulder."""
    for side in (1, -1):
        body = []
        for ring_index, loop_index in _boundary_slots(side):
            body.append(rings[ring_index][loop_index])
        hole_co = _arm_rim(side)
        mid = []
        hole = []
        for slot, src in enumerate(body):
            mid.append(bm.verts.new(_deltoid_point(side, src.co, hole_co[slot], slot)))
            hole.append(bm.verts.new(hole_co[slot]))
        _bridge(bm, body, mid)
        _bridge(bm, mid, hole)


def build(collection):
    """Create Lok_Torso in `collection`. Returns the new objects."""
    bm = bmesh.new()
    _build_cage(bm)
    mat = spec.material("M_Lok_Skin", spec.SKIN)
    obj = spec.new_object("Lok_Torso", bm, collection, mat)
    return [obj]
