"""Baba Lokenath eyes and brows.

Deep-set calm elder. Quad cages in the shared meter space (character faces -Y).
The assembler subdivides. Call build(collection); nothing is built on import.
"""

import math
import sys
from pathlib import Path

import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec

EYE_R = (-0.032, -0.095, 0.805)
EYE_L = (0.032, -0.095, 0.805)
EYE_Y = -0.095
EYE_Z = 0.805

SCLERA_W = 0.022
SCLERA_H = 0.012
IRIS_R = 0.00455
PUPIL_R = 0.00125
# High in the opening: the lid crosses the iris, so no white band sits above it.
IRIS_Z = 0.00085

BROW = (0.25, 0.16, 0.08)
CATCH = (0.96, 0.95, 0.90)


def _sign(cx):
    return 1.0 if cx > 0.0 else -1.0


def _face_y(x, forward):
    """Skull near the eye. forward > 0 moves toward the camera (-Y)."""
    return EYE_Y - forward + (abs(x) - 0.032) * 0.30


def _cage(nu, nv, point, name, collection, mat):
    bm = bmesh.new()
    verts = spec.grid(bm, nu, nv, 1.0, 1.0)
    for i in range(nu):
        u = i / (nu - 1.0)
        for j in range(nv):
            v = j / (nv - 1.0)
            verts[i][j].co = point(u, v)
    return spec.new_object(name, bm, collection, mat)


def _disc_uv(u, v):
    """Square grid corner pulled onto the unit disc. Quads stay non-degenerate."""
    x = (u - 0.5) * 2.0
    z = (v - 0.5) * 2.0
    ax = abs(x)
    az = abs(z)
    m = ax if ax > az else az
    if m < 1e-8:
        return 0.0, 0.0
    return x * (m / math.sqrt(x * x + z * z)), z * (m / math.sqrt(x * x + z * z))


def _sclera_point(u, v, cx):
    lx = (u - 0.5) * SCLERA_W
    pinch = (2.0 * u - 1.0) ** 2
    half_h = (SCLERA_H * 0.5) * (1.0 - 0.76 * pinch)
    lz = (v - 0.5) * 2.0 * half_h
    outer = max(0.0, lx * _sign(cx))
    lz -= outer * 0.06
    dome = (1.0 - pinch) * (1.0 - (2.0 * v - 1.0) ** 2)
    x = cx + lx
    return (x, _face_y(x, 0.0006 + 0.0032 * dome), EYE_Z + lz)


def _iris_point(u, v, cx):
    dx, dz = _disc_uv(u, v)
    x = cx + dx * IRIS_R
    dome = max(0.0, 1.0 - dx * dx - dz * dz)
    return (x, _face_y(x, 0.0048 + 0.0015 * dome), EYE_Z + IRIS_Z + dz * IRIS_R)


def _pupil_point(u, v, cx):
    dx, dz = _disc_uv(u, v)
    x = cx + dx * PUPIL_R
    dome = max(0.0, 1.0 - dx * dx - dz * dz)
    return (x, _face_y(x, 0.0066 + 0.0007 * dome), EYE_Z + IRIS_Z + dz * PUPIL_R)


def _highlight_point(u, v, cx):
    # Tiny quad on the iris, viewer's upper left on both eyes (light from -X).
    x = cx - 0.00205 + (u - 0.5) * 0.00150
    z = EYE_Z + IRIS_Z + 0.00105 + (v - 0.5) * 0.00100
    return (x, _face_y(x, 0.0081), z)


def _inner_t(u, cx):
    """Grid u runs -X to +X so faces point toward the camera. t runs inner to outer."""
    return u if cx > 0.0 else 1.0 - u


def _lid_point(u, v, cx):
    t = _inner_t(u, cx)
    width = 0.0255
    lx = (u - 0.5) * width
    pinch = (2.0 * t - 1.0) ** 2
    outer_t = max(0.0, (t - 0.5) * 2.0)
    z_lo = 0.00345 - 0.0046 * pinch - 0.00115 * outer_t
    z_hi = 0.0086 - 0.0032 * pinch - 0.0015 * t
    lz = z_lo * (1.0 - v) + z_hi * v
    forward = 0.0084 * (1.0 - v) + 0.0036 * v + 0.0007 * math.sin(math.pi * v)
    x = cx + lx
    return (x, _face_y(x, forward), EYE_Z + lz)


def _brow_point(u, v, cx):
    t = _inner_t(u, cx)
    inner = 0.0145
    outer = 0.0455
    x_abs = inner + (outer - inner) * t - (1.0 - t) ** 2 * 0.0012
    arch = math.sin((t ** 0.9) * math.pi) * 0.00155
    gathered = (1.0 - t) ** 1.35 * 0.0025
    tail = max(0.0, (t - 0.68) / 0.32) * 0.0014
    thick = 0.0024 * (0.62 + 0.38 * math.sin(t * math.pi)) * (1.0 - 0.42 * t * t)
    lz = 0.0126 + arch - gathered - tail + (v - 0.5) * thick
    forward = 0.0075 + math.sin(t * math.pi) * 0.0042 - t * 0.0048
    x = _sign(cx) * x_abs
    return (x, _face_y(x, forward), EYE_Z + lz)


def _catch_material():
    """Principled white with a small emission so the quad reads as a catchlight."""
    mat = spec.material("M_Lok_EyeHi", CATCH)
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF") if tree is not None else None
    if bsdf is None:
        return mat
    color = (CATCH[0], CATCH[1], CATCH[2], 1.0)
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.08
    emission = bsdf.inputs.get("Emission Color")
    if emission is None:
        emission = bsdf.inputs.get("Emission")
    if emission is not None:
        emission.default_value = color
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 1.5
    return mat


def build(collection):
    """Create both eyes and brows. Returns the new objects."""
    sclera_m = spec.material("M_Lok_Sclera", spec.SCLERA)
    iris_m = spec.material("M_Lok_Iris", spec.IRIS)
    pupil_m = spec.material("M_Lok_Pupil", spec.PUPIL)
    skin_m = spec.material("M_Lok_Skin", spec.SKIN)
    brow_m = spec.material("M_Lok_Brow", BROW)
    hi_m = _catch_material()

    objects = []
    for side, cx in (("R", EYE_R[0]), ("L", EYE_L[0])):
        objects.append(_cage(
            9, 5, lambda u, v, cx=cx: _sclera_point(u, v, cx),
            "Lok_Sclera_%s" % side, collection, sclera_m,
        ))
        objects.append(_cage(
            7, 7, lambda u, v, cx=cx: _iris_point(u, v, cx),
            "Lok_Iris_%s" % side, collection, iris_m,
        ))
        objects.append(_cage(
            5, 5, lambda u, v, cx=cx: _pupil_point(u, v, cx),
            "Lok_Pupil_%s" % side, collection, pupil_m,
        ))
        objects.append(_cage(
            2, 2, lambda u, v, cx=cx: _highlight_point(u, v, cx),
            "Lok_EyeHi_%s" % side, collection, hi_m,
        ))
        objects.append(_cage(
            9, 4, lambda u, v, cx=cx: _lid_point(u, v, cx),
            "Lok_Lid_%s" % side, collection, skin_m,
        ))
        objects.append(_cage(
            10, 3, lambda u, v, cx=cx: _brow_point(u, v, cx),
            "Lok_Brow_%s" % side, collection, brow_m,
        ))
    return objects
