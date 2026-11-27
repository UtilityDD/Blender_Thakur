"""Neck cage for Baba Lokenath.

Open quad tube from the jaw down to the collar. Long and thin. The jaw ring
and the collar ring stay circular so they can meet the head and the torso.
Two front verts pull toward -Y into a pair of shallow throat cords.
The character faces -Y.
"""

import math
import os
import sys

import bmesh

_PARTS = os.path.dirname(os.path.abspath(__file__))
if _PARTS not in sys.path:
    sys.path.insert(0, _PARTS)

import spec

_RINGS = 7
_AROUND = 12
_TOP = (0.0, -0.01, 0.66)
_BASE = (0.0, 0.00, 0.56)
_TOP_R = 0.040
_BASE_R = 0.048
_CORD = 0.004


def _ring_angles():
    """Twelve angles in radians, CCW from +X, mirrored across X = 0.

    The front midline is -Y. Two cord verts sit 18 degrees off that midline,
    close enough that a 0.004 move toward -Y puts them in front of it. The
    rest of the ring is spaced evenly around the back.
    """
    front = -90.0
    back = 90.0
    cord = 18.0
    steps = 5
    span = back - (front + cord)
    left = [front + cord + span * i / steps for i in range(steps)]
    right = [180.0 - a for a in left]
    degrees = [front]
    degrees.extend(left)
    degrees.append(back)
    degrees.extend(reversed(right))
    return [math.radians(a) for a in degrees]


def _cord_indices(angles):
    """The two verts flanking the front midline. The midline stays on the circle."""
    front = -math.pi / 2.0

    def offset(angle):
        return abs((angle - front + math.pi) % (2.0 * math.pi) - math.pi)

    nearest = sorted(range(len(angles)), key=lambda i: offset(angles[i]))
    return nearest[1], nearest[2]


def build(collection):
    mat = spec.material("M_Lok_Skin", spec.SKIN)
    angles = _ring_angles()
    cord_at = _cord_indices(angles)
    bm = bmesh.new()
    rings = []
    for j in range(_RINGS):
        t = j / (_RINGS - 1)
        y_c = _BASE[1] + (_TOP[1] - _BASE[1]) * t
        z_c = _BASE[2] + (_TOP[2] - _BASE[2]) * t
        radius = _BASE_R + (_TOP_R - _BASE_R) * t
        # Full strength mid-neck. Jaw and collar rings stay round.
        cord = _CORD * math.sin(math.pi * t)
        row = []
        for i, angle in enumerate(angles):
            x = radius * math.cos(angle)
            y = y_c + radius * math.sin(angle)
            if i in cord_at:
                y -= cord
            row.append(bm.verts.new((x, y, z_c)))
        rings.append(row)

    for j in range(_RINGS - 1):
        for i in range(_AROUND):
            i2 = (i + 1) % _AROUND
            bm.faces.new((
                rings[j][i],
                rings[j][i2],
                rings[j + 1][i2],
                rings[j + 1][i],
            ))

    bm.normal_update()
    obj = spec.new_object("Lok_Neck", bm, collection, mat)
    return [obj]
