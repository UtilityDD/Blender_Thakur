"""Shared coordinate space, rich materials, and clean bmesh helpers for Baba Lokenath
matching lokenath.jpg (Pure 3D Blender NPR / Sculpted Pipeline).

Space (meters, Z up, character faces -Y, camera looks from -Y):
  +X character left  (saffron robe shoulder, viewer's right)
  -X character right (bare chest, bare right arm, wooden backrest, viewer's left)
"""

import math
import bmesh
import bpy
from mathutils import Vector


def _srgb(r, g, b):
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))


# Calibrated linear-sRGB palettes sampled directly from lokenath.jpg
SKIN = _srgb(0.80, 0.58, 0.42)
HAIR = _srgb(0.88, 0.87, 0.85)
ROBE = _srgb(0.84, 0.40, 0.14)
WOOD = _srgb(0.40, 0.31, 0.21)
BRASS = _srgb(0.76, 0.60, 0.24)
STONE = _srgb(0.46, 0.43, 0.37)
TILAK_WHITE = _srgb(0.95, 0.93, 0.88)
TILAK_SAFFRON = _srgb(0.86, 0.42, 0.10)
SCLERA = _srgb(0.94, 0.91, 0.86)
IRIS = _srgb(0.18, 0.10, 0.05)
PUPIL = _srgb(0.02, 0.015, 0.01)
LIPS = _srgb(0.64, 0.38, 0.28)


def material(name, rgb, roughness=0.62, metallic=0.0, bump_scale=0.0, bump_str=0.06, ao_dark=0.58):
    """Rich Principled BSDF with Ambient Occlusion crevice shading & optional micro-bump
    (renders beautifully in Blender EEVEE Next AND exports cleanly to glTF/GLB!).
    """
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = mat.node_tree.nodes
    l = mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    bsdf = n.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22 if metallic < 0.5 else 0.65

    # Ambient occlusion mixes warm deeper tone into sculpted folds, beard locks, & eye sockets
    ao = n.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.14
    aom = n.new("ShaderNodeMapRange")
    aom.inputs["To Min"].default_value = ao_dark
    aom.inputs["To Max"].default_value = 1.0
    aom.clamp = True
    l.new(ao.outputs["AO"], aom.inputs["Value"])

    dark_rgb = (rgb[0] * 0.55, rgb[1] * 0.48, rgb[2] * 0.44, 1.0)
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = dark_rgb
    mix.inputs["B"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    l.new(aom.outputs["Result"], mix.inputs["Factor"])
    l.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    if bump_scale > 0.0:
        tc = n.new("ShaderNodeTexCoord")
        ns = n.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = bump_scale
        ns.inputs["Detail"].default_value = 5.0
        bp = n.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_str
        bp.inputs["Distance"].default_value = 0.002
        l.new(tc.outputs["Object"], ns.inputs["Vector"])
        l.new(ns.outputs["Fac"], bp.inputs["Height"])
        l.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    l.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def new_object(name, bm, collection, mat):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def loft_tube(name, points, radii, collection, mat, sides=18, cap_ends=True):
    """Smooth watertight lofted limb/fold tube with optional rounded caps."""
    bm = bmesh.new()
    rings = []
    side_v = None
    for idx, (pt, rad) in enumerate(zip(points, radii)):
        p = Vector(pt)
        if idx == 0:
            t = Vector(points[1]) - p
        elif idx == len(points) - 1:
            t = p - Vector(points[-2])
        else:
            t = Vector(points[idx + 1]) - Vector(points[idx - 1])
        t = t.normalized() if t.length > 1e-6 else Vector((0, 0, 1))
        if side_v is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))
            side_v = t.cross(ref).normalized()
        else:
            side_v = (side_v - t * side_v.dot(t))
            if side_v.length < 1e-6:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))
                side_v = t.cross(ref)
            side_v.normalize()
        bn = t.cross(side_v).normalized()
        rx, ry = (rad, rad) if isinstance(rad, (int, float)) else rad
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ring.append(bm.verts.new(p + side_v * (math.cos(ang) * rx) + bn * (math.sin(ang) * ry)))
        rings.append(ring)

    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))

    if cap_ends:
        c0 = bm.verts.new(Vector(points[0]))
        c1 = bm.verts.new(Vector(points[-1]))
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((c0, rings[0][i2], rings[0][i]))
            bm.faces.new((c1, rings[-1][i], rings[-1][i2]))
    return new_object(name, bm, collection, mat)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-9)))
    return t * t * (3.0 - 2.0 * t)
