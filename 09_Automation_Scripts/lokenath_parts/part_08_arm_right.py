"""Bare right arm and right hand of Baba Lokenath.

Character faces -Y, so character-right is -X. The arm is a quad tube,
eight around and four bands along the upper arm plus four along the
forearm. The hand lies palm-down on the lap, fingers toward +X.
"""

import math
import os
import sys

import bmesh

_DIR = os.path.dirname(os.path.abspath(__file__))
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)

import spec


SHOULDER = (-0.20, 0.00, 0.60)
ELBOW = (-0.24, -0.04, 0.36)
WRIST = (0.00, -0.13, 0.22)
HAND = (0.02, -0.14, 0.20)

_AROUND = 8
_ALONG = 4


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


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


def _len(a):
    return math.sqrt(_dot(a, a))


def _norm(a):
    length = _len(a)
    if length < 1e-10:
        return (0.0, 0.0, 0.0)
    return _mul(a, 1.0 / length)


def _lerp(a, b, t):
    return _add(_mul(a, 1.0 - t), _mul(b, t))


def _rodrigues(v, axis, ang):
    axis = _norm(axis)
    c = math.cos(ang)
    s = math.sin(ang)
    return _add(
        _add(_mul(v, c), _mul(_cross(axis, v), s)),
        _mul(axis, _dot(axis, v) * (1.0 - c)),
    )


def _centroid(verts):
    acc = (0.0, 0.0, 0.0)
    for vert in verts:
        acc = _add(acc, vert.co)
    return _mul(acc, 1.0 / float(len(verts)))


def _tangents(points):
    tangents = []
    last = len(points) - 1
    for i in range(len(points)):
        if i == 0:
            tangent = _sub(points[1], points[0])
        elif i == last:
            tangent = _sub(points[last], points[last - 1])
        else:
            tangent = _add(_sub(points[i], points[i - 1]), _sub(points[i + 1], points[i]))
        tangents.append(_norm(tangent))
    return tangents


def _transport_frames(points, hint):
    """Right-handed frames. Ring angle increases around the tangent."""
    tangents = _tangents(points)
    normal = _sub(hint, _mul(tangents[0], _dot(hint, tangents[0])))
    if _len(normal) < 1e-6:
        normal = _sub((0.0, 0.0, 1.0), _mul(tangents[0], tangents[0][2]))
    normal = _norm(normal)
    normals = [normal]
    for i in range(1, len(points)):
        prev_t = tangents[i - 1]
        tangent = tangents[i]
        axis = _cross(prev_t, tangent)
        sine = _len(axis)
        cosine = max(-1.0, min(1.0, _dot(prev_t, tangent)))
        if sine < 1e-8:
            carried = normals[-1]
        else:
            carried = _rodrigues(normals[-1], _mul(axis, 1.0 / sine), math.atan2(sine, cosine))
        carried = _sub(carried, _mul(tangent, _dot(carried, tangent)))
        normals.append(_norm(carried))
    binormals = [_norm(_cross(tangents[i], normals[i])) for i in range(len(points))]
    return tangents, normals, binormals


def _bridge(bm, rings):
    around = len(rings[0])
    for i in range(len(rings) - 1):
        for k in range(around):
            k2 = (k + 1) % around
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))


def _cap_octagon(bm, ring, at_start):
    """Four quads over an 8-vert ring. No triangles."""
    center = bm.verts.new(_centroid(ring))
    quarters = ((7, 0, 1), (1, 2, 3), (3, 4, 5), (5, 6, 7))
    for a, b, c in quarters:
        if at_start:
            bm.faces.new((center, ring[c], ring[b], ring[a]))
        else:
            bm.faces.new((ring[a], ring[b], ring[c], center))
    return center


def _bow_dir(a, b, prefer):
    tangent = _norm(_sub(b, a))
    direction = _sub(prefer, _mul(tangent, _dot(prefer, tangent)))
    if _len(direction) < 1e-6:
        direction = _cross(tangent, (1.0, 0.0, 0.0))
    return _norm(direction)


def _bone_points(a, b, bow_dir, bow):
    points = []
    for i in range(_ALONG + 1):
        t = i / float(_ALONG)
        point = _lerp(a, b, t)
        point = _add(point, _mul(bow_dir, math.sin(math.pi * t) * bow))
        points.append(point)
    return points


def _arm_centers():
    upper_bow = _bow_dir(SHOULDER, ELBOW, (-1.0, -0.25, 0.0))
    fore_bow = _bow_dir(ELBOW, WRIST, (0.0, -0.15, -1.0))
    upper = _bone_points(SHOULDER, ELBOW, upper_bow, 0.012)
    fore = _bone_points(ELBOW, WRIST, fore_bow, 0.008)
    return upper + fore[1:]


def _build_arm(collection, skin):
    bm = bmesh.new()
    centers = _arm_centers()
    radii = (0.050, 0.047, 0.044, 0.040, 0.035, 0.039, 0.035, 0.030, 0.025)
    _tangents_arm, normals, binormals = _transport_frames(centers, (0.0, -1.0, 0.0))
    rings = []
    for i, center in enumerate(centers):
        ring = []
        for k in range(_AROUND):
            ang = 2.0 * math.pi * k / float(_AROUND)
            point = _add(
                center,
                _add(
                    _mul(normals[i], math.cos(ang) * radii[i]),
                    _mul(binormals[i], math.sin(ang) * radii[i]),
                ),
            )
            ring.append(bm.verts.new(point))
        rings.append(ring)
    _bridge(bm, rings)
    _cap_octagon(bm, rings[0], at_start=True)
    _cap_octagon(bm, rings[-1], at_start=False)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return spec.new_object("Lok_Arm_R", bm, collection, skin)


def _palm_axes(tangent):
    up = _sub((0.0, 0.0, 1.0), _mul(tangent, tangent[2]))
    up = _norm(up)
    side = _norm(_cross(tangent, up))
    if _dot(side, (0.0, -1.0, 0.0)) < 0.0:
        side = _mul(side, -1.0)
        up = _mul(up, -1.0)
    return up, side


def _hand_layout():
    """Palm centerline. Station 2 is the lap landmark. +side faces -Y."""
    forearm = _norm(_sub(WRIST, ELBOW))
    sleeve = _sub(WRIST, _mul(forearm, 0.014))
    axis = _norm((1.0, -0.16, -0.05))
    knuckle = _add(HAND, _mul(axis, 0.046))
    heel = _lerp(sleeve, HAND, 0.42)
    distal = _lerp(HAND, knuckle, 0.55)
    centers = [sleeve, heel, HAND, distal, knuckle]
    tangents = _tangents(centers)
    ups = []
    sides = []
    for tangent in tangents:
        up, side = _palm_axes(tangent)
        ups.append(up)
        sides.append(side)
    ry = (0.031, 0.038, 0.043, 0.045, 0.042)
    rz = (0.020, 0.016, 0.0135, 0.012, 0.011)
    thenar = (0.0, 0.007, 0.009, 0.004, 0.0)
    return centers, tangents, ups, sides, ry, rz, thenar


def _oval_ring(bm, center, up, side, ry, rz, thenar):
    points = []
    for k in range(_AROUND):
        ang = (k + 0.5) * 2.0 * math.pi / float(_AROUND)
        point = _add(center, _add(_mul(up, math.cos(ang) * rz), _mul(side, math.sin(ang) * ry)))
        if thenar and math.sin(ang) > 0.35:
            weight = math.sin(ang)
            point = _add(point, _mul(side, thenar * weight))
            point = _add(point, _mul(up, -thenar * 0.45 * weight))
        points.append(point)
    return [bm.verts.new(point) for point in points]


def _build_hand(collection, skin):
    bm = bmesh.new()
    centers, _tangents_h, ups, sides, ry, rz, thenar = _hand_layout()
    rings = []
    for i, center in enumerate(centers):
        rings.append(_oval_ring(bm, center, ups[i], sides[i], ry[i], rz[i], thenar[i]))
    _bridge(bm, rings)
    _cap_octagon(bm, rings[0], at_start=True)
    _cap_octagon(bm, rings[-1], at_start=False)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return spec.new_object("Lok_Hand_R", bm, collection, skin)


def _finger_radii(base):
    # Root is the knuckle. The tip ring is the nail: smaller, and flatter.
    side = (base * 1.20, base * 0.92, base * 0.76, base * 0.56)
    up = (base * 0.82, base * 0.66, base * 0.54, base * 0.34)
    return side, up


def _make_finger(bm, origin, direction, up, length, base_r, curls):
    """Three quad bands, four around. Tip face is the nail, flatter than the pad."""
    direction = _norm(direction)
    up = _norm(_sub(up, _mul(direction, _dot(up, direction))))
    axis = _norm(_cross(direction, up))
    up = _norm(_cross(axis, direction))
    side_r, up_r = _finger_radii(base_r)
    fracs = (0.46, 0.32, 0.22)
    lifts = (base_r * 0.38, base_r * 0.14, base_r * 0.05, 0.0)

    positions = [origin]
    dirs = [direction]
    point = origin
    heading = direction
    for frac, curl in zip(fracs, curls):
        # Positive curl pitches the finger toward the palm (down).
        heading = _norm(_rodrigues(heading, axis, -math.radians(curl)))
        point = _add(point, _mul(heading, length * frac))
        positions.append(point)
        dirs.append(heading)

    local_up = _norm(_cross(axis, dirs[3]))
    if _dot(local_up, up) < 0.0:
        local_up = _mul(local_up, -1.0)
    nail_heading = _norm(_add(_mul(dirs[3], 0.72), _mul(local_up, 0.58)))
    positions[3] = _add(positions[3], _mul(local_up, up_r[3] * 0.45))

    rings = []
    for i in range(4):
        if i == 3:
            forward = nail_heading
        else:
            forward = dirs[i]
        ring_up = _norm(_cross(axis, forward))
        if _dot(ring_up, up) < 0.0:
            ring_up = _mul(ring_up, -1.0)
        ring_side = _norm(_cross(forward, ring_up))
        center = _add(positions[i], _mul(ring_up, lifts[i]))
        ring = []
        for k in range(4):
            ang = math.pi / 4.0 + k * math.pi / 2.0
            vert = _add(
                center,
                _add(
                    _mul(ring_up, math.cos(ang) * up_r[i]),
                    _mul(ring_side, math.sin(ang) * side_r[i]),
                ),
            )
            ring.append(bm.verts.new(vert))
        rings.append(ring)
    _bridge(bm, rings)
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))


def _build_fingers(collection, skin):
    centers, tangents, ups, sides, _ry, rz, _thenar = _hand_layout()
    knuckle = centers[-1]
    tangent = tangents[-1]
    up = ups[-1]
    side = sides[-1]
    seat = _add(knuckle, _mul(up, rz[-1] * 0.50))

    specs = (
        ("Lok_Finger_R_Index", 0.026, -0.002, 0.051, 0.0094, 6.0, (8.0, 11.0, 14.0)),
        ("Lok_Finger_R_Middle", 0.008, 0.004, 0.055, 0.0098, 1.5, (7.0, 10.0, 13.0)),
        ("Lok_Finger_R_Ring", -0.010, 0.000, 0.048, 0.0086, -3.0, (8.0, 12.0, 15.0)),
        ("Lok_Finger_R_Pinky", -0.026, -0.007, 0.039, 0.0068, -7.0, (9.0, 13.0, 16.0)),
    )
    objects = []
    for name, side_off, along_off, length, radius, yaw, curls in specs:
        origin = _add(seat, _mul(side, side_off))
        origin = _add(origin, _mul(tangent, -0.010 + along_off))
        direction = _norm(_rodrigues(tangent, up, math.radians(-yaw)))
        bm = bmesh.new()
        _make_finger(bm, origin, direction, up, length, radius, curls)
        objects.append(spec.new_object(name, bm, collection, skin))

    thumb_origin = _lerp(centers[1], centers[2], 0.58)
    thumb_origin = _add(thumb_origin, _mul(sides[1], 0.027))
    thumb_origin = _add(thumb_origin, _mul(ups[1], rz[1] * 0.18))
    thumb_dir = _norm(_add(_mul(tangent, 0.93), _mul(side, 0.30)))
    thumb_origin = _add(thumb_origin, _mul(tangent, 0.014))
    thumb_origin = _add(thumb_origin, _mul(thumb_dir, -0.006))
    bm = bmesh.new()
    _make_finger(bm, thumb_origin, thumb_dir, up, 0.038, 0.0110, (10.0, 14.0, 16.0))
    objects.append(spec.new_object("Lok_Finger_R_Thumb", bm, collection, skin))

    by_name = {obj.name: obj for obj in objects}
    order = (
        "Lok_Finger_R_Thumb",
        "Lok_Finger_R_Index",
        "Lok_Finger_R_Middle",
        "Lok_Finger_R_Ring",
        "Lok_Finger_R_Pinky",
    )
    return [by_name[name] for name in order]


def build(collection):
    skin = spec.material("M_Lok_Skin", spec.SKIN)
    arm = _build_arm(collection, skin)
    hand = _build_hand(collection, skin)
    fingers = _build_fingers(collection, skin)
    return [arm, hand] + fingers
