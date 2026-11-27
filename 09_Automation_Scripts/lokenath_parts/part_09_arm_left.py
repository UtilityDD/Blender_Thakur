"""Left arm and palm-up left hand of Baba Lokenath.

Character faces -Y, so this is the +X arm. The saffron robe covers the
shoulder; the forearm and the open hand in the lap stay bare skin.

Arm: open tube, 8 quads around, 4 quads along the upper arm and 4 along
the forearm. Landmarks: shoulder (0.20, 0.00, 0.60), elbow (0.22, -0.02, 0.34),
wrist (0.04, -0.12, 0.18).

Hand: flat quad slab (not a sphere), palm toward +Z, centered just below
(0.02, -0.14, 0.18). Fingers lie together pointing -X. The thumb leaves
the palm toward the viewer (-Y). Each finger is 3 quad segments.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

_PARTS = os.path.dirname(os.path.abspath(__file__))
if _PARTS not in sys.path:
    sys.path.insert(0, _PARTS)

import spec

_SHOULDER = Vector((0.20, 0.00, 0.60))
_ELBOW = Vector((0.22, -0.02, 0.34))
_WRIST = Vector((0.04, -0.12, 0.18))

_AROUND = 8
_ALONG = 4

# Just under the stacked hands. Palm faces +Z.
_PALM_C = Vector((0.020, -0.140, 0.166))
_PALM_LEN = 0.078
_PALM_WID = 0.066
_PALM_THK = 0.013
_PALM_NU = 5
_PALM_NV = 4
_PALM_NW = 2

# Proximal phalanx is the long segment. Tip stays open enough to cap with a quad.
_FINGER_T = (0.0, 0.46, 0.75, 1.0)
_FINGER_S = (1.0, 0.90, 0.74, 0.56)


def _tangents(points):
    tangents = []
    last = len(points) - 1
    for i in range(len(points)):
        if i == 0:
            edge = points[1] - points[0]
        elif i == last:
            edge = points[last] - points[last - 1]
        else:
            edge = points[i + 1] - points[i - 1]
        tangents.append(edge.normalized())
    return tangents


def _frames(tangents):
    """Parallel-transport a ring frame so the elbow does not twist the tube."""
    side = None
    frames = []
    for tangent in tangents:
        if side is None:
            ref = Vector((0.0, -1.0, 0.0))
            if abs(tangent.dot(ref)) > 0.85:
                ref = Vector((1.0, 0.0, 0.0))
            side = tangent.cross(ref).normalized()
        else:
            side = side - tangent * side.dot(tangent)
            if side.length < 1e-8:
                side = tangent.cross(Vector((0.0, -1.0, 0.0)))
            side.normalize()
        frames.append((side, tangent.cross(side).normalized()))
    return frames


def _bridge(bm, rings):
    around = len(rings[0])
    for j in range(len(rings) - 1):
        for i in range(around):
            i2 = (i + 1) % around
            bm.faces.new((
                rings[j][i],
                rings[j][i2],
                rings[j + 1][i2],
                rings[j + 1][i],
            ))


def _arm_chain():
    """5 stations on the upper arm, 4 more on the forearm (elbow shared)."""
    upper_r = (0.052, 0.047, 0.044, 0.042, 0.043)
    lower_r = (0.039, 0.036, 0.031, 0.024)
    points = []
    radii = []
    for i in range(_ALONG + 1):
        points.append(_SHOULDER.lerp(_ELBOW, i / float(_ALONG)))
        radii.append(upper_r[i])
    for i in range(1, _ALONG + 1):
        points.append(_ELBOW.lerp(_WRIST, i / float(_ALONG)))
        radii.append(lower_r[i - 1])
    return points, radii


def _build_arm(collection, mat):
    points, radii = _arm_chain()
    frames = _frames(_tangents(points))
    # Last rings flatten in Z so the wrist meets the flat palm.
    z_scale = [1.0] * len(points)
    z_scale[-2] = 0.88
    z_scale[-1] = 0.70

    bm = bmesh.new()
    rings = []
    for center, radius, (side, bitangent), scale in zip(points, radii, frames, z_scale):
        ring = []
        for i in range(_AROUND):
            ang = 2.0 * math.pi * i / _AROUND
            co = center + side * (math.cos(ang) * radius) + bitangent * (math.sin(ang) * radius)
            if scale != 1.0:
                co = Vector((co.x, co.y, center.z + (co.z - center.z) * scale))
            ring.append(bm.verts.new(co))
        rings.append(ring)
    _bridge(bm, rings)
    bm.normal_update()
    return spec.new_object("Lok_Arm_L", bm, collection, mat)


def _palm_point(ix, iy, iz):
    """u = 0 at the knuckles (-X), v = 0 on the thumb edge (-Y), w = 1 is the palm."""
    u = ix / float(_PALM_NU - 1)
    v = iy / float(_PALM_NV - 1)
    w = iz / float(_PALM_NW - 1)

    half_w = (_PALM_WID * 0.5) * (1.0 - 0.18 * u)
    y = _PALM_C.y + (v - 0.5) * 2.0 * half_w
    thumb = max(0.0, 1.0 - v / 0.67)
    y -= 0.009 * math.sin(math.pi * u) * thumb * thumb

    x = _PALM_C.x + (u - 0.5) * _PALM_LEN
    z = _PALM_C.z + (w - 0.5) * _PALM_THK
    if iz == _PALM_NW - 1:
        cup = 0.0022 * math.sin(math.pi * u) * math.sin(math.pi * v)
        z += 0.0016 * (1.0 - u) - cup
    return (x, y, z)


def _build_hand(collection, mat):
    """Thin quad slab. The top is the open palm; the volume is one quad thick."""
    bm = bmesh.new()
    verts = [[[None] * _PALM_NW for _ in range(_PALM_NV)] for _ in range(_PALM_NU)]
    for ix in range(_PALM_NU):
        for iy in range(_PALM_NV):
            for iz in range(_PALM_NW):
                verts[ix][iy][iz] = bm.verts.new(_palm_point(ix, iy, iz))

    for ix in range(_PALM_NU - 1):
        for iy in range(_PALM_NV - 1):
            bm.faces.new((
                verts[ix][iy][1],
                verts[ix][iy + 1][1],
                verts[ix + 1][iy + 1][1],
                verts[ix + 1][iy][1],
            ))
            bm.faces.new((
                verts[ix][iy][0],
                verts[ix + 1][iy][0],
                verts[ix + 1][iy + 1][0],
                verts[ix][iy + 1][0],
            ))
    for iy in range(_PALM_NV - 1):
        bm.faces.new((
            verts[0][iy][0],
            verts[0][iy + 1][0],
            verts[0][iy + 1][1],
            verts[0][iy][1],
        ))
        ix = _PALM_NU - 1
        bm.faces.new((
            verts[ix][iy][0],
            verts[ix][iy][1],
            verts[ix][iy + 1][1],
            verts[ix][iy + 1][0],
        ))
    for ix in range(_PALM_NU - 1):
        bm.faces.new((
            verts[ix][0][0],
            verts[ix][0][1],
            verts[ix + 1][0][1],
            verts[ix + 1][0][0],
        ))
        iy = _PALM_NV - 1
        bm.faces.new((
            verts[ix][iy][0],
            verts[ix + 1][iy][0],
            verts[ix + 1][iy][1],
            verts[ix][iy][1],
        ))

    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return spec.new_object("Lok_Hand_L", bm, collection, mat)


def _rect_ring(bm, center, direction, width, thick):
    """Four corners, flat on top, so a subdivided finger stays palm-up."""
    up = Vector((0.0, 0.0, 1.0))
    up = up - direction * up.dot(direction)
    if up.length < 1e-8:
        up = Vector((0.0, 1.0, 0.0))
        up = up - direction * up.dot(direction)
    up.normalize()
    side = up.cross(direction).normalized()
    bitangent = direction.cross(side).normalized()
    hw = width * 0.5
    ht = thick * 0.5
    # Increasing angle in the (side, bitangent) plane. Bridge winding then faces out.
    corners = ((hw, -ht), (hw, ht), (-hw, ht), (-hw, -ht))
    return [bm.verts.new(center + side * u + bitangent * v) for u, v in corners]


def _finger(name, collection, mat, origin, direction, length, width, thick):
    direction = Vector(direction).normalized()
    origin = Vector(origin)
    bm = bmesh.new()
    rings = []
    for t, scale in zip(_FINGER_T, _FINGER_S):
        center = origin + direction * (length * t)
        rings.append(_rect_ring(bm, center, direction, width * scale, thick * scale))
    _bridge(bm, rings)
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return spec.new_object(name, bm, collection, mat)


def _build_fingers(collection, mat):
    knuckle_x = _PALM_C.x - _PALM_LEN * 0.5
    embed = 0.005
    z = _PALM_C.z
    finger_dir = (-1.0, 0.0, -0.04)
    # y from the thumb side (-Y) toward the pinky. Gaps keep the cages from intersecting.
    digits = (
        ("Lok_Finger_L_Index", -0.160, 0.050, 0.0120, 0.0105),
        ("Lok_Finger_L_Middle", -0.145, 0.055, 0.0130, 0.0115),
        ("Lok_Finger_L_Ring", -0.130, 0.049, 0.0120, 0.0105),
        ("Lok_Finger_L_Pinky", -0.117, 0.038, 0.0100, 0.0090),
    )
    objects = [
        _finger(
            "Lok_Finger_L_Thumb",
            collection,
            mat,
            (0.030, -0.166, z + 0.001),
            (-0.24, -0.95, 0.16),
            0.046,
            0.016,
            0.012,
        )
    ]
    for name, y, length, width, thick in digits:
        objects.append(_finger(
            name,
            collection,
            mat,
            (knuckle_x + embed, y, z),
            finger_dir,
            length + embed,
            width,
            thick,
        ))
    return objects


def build(collection):
    """Create the left arm, palm, and five fingers. Returns the new objects."""
    mat = spec.material("M_Lok_Skin", spec.SKIN)
    objects = [
        _build_arm(collection, mat),
        _build_hand(collection, mat),
    ]
    objects.extend(_build_fingers(collection, mat))
    return objects
