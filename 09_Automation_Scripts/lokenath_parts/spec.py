"""Shared space for the Lokenath subdivision cages.

Every part module exposes build(collection) and creates objects in THIS
coordinate system. Do not load or save a blend. Do not import the child
Thakur file. Quads only. The assembler adds the Subdivision Surface.

Space (meters, Z up, character faces -Y, camera looks from -Y):
  +X character left  (robe shoulder, viewer's right)
  -X character right (bare arm and bare chest, viewer's left)

Landmarks the parts must meet:
  crown            (0.00,  0.00, 0.90)
  head center      (0.00, -0.01, 0.78)
  chin             (0.00, -0.04, 0.67)
  eye R / L        (-0.032, -0.095, 0.805) / (0.032, -0.095, 0.805)
  nose tip         (0.00, -0.125, 0.765)
  mouth            (0.00, -0.105, 0.725)
  topknot base     (0.00,  0.01, 0.91)
  topknot tip      (0.00,  0.00, 1.02)
  beard top        (0.00, -0.10, 0.70)
  beard tip        (0.00, -0.07, 0.42)
  neck top         (0.00, -0.01, 0.66)
  neck base        (0.00,  0.00, 0.56)
  shoulder R / L   (-0.20, 0.00, 0.60) / (0.20, 0.00, 0.60)
  chest            (0.00, -0.09, 0.48)
  belly            (0.00, -0.05, 0.32)
  hip              (0.00,  0.02, 0.16)
  elbow R          (-0.24, -0.04, 0.36)
  hands (lap)      (0.02, -0.14, 0.20)
  knee R / L       (-0.12, -0.02, 0.20) / (0.16, 0.06, 0.15)
  feet             (0.04, -0.30, 0.03)
"""

import bmesh
import bpy


def material(name, rgb):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.55
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


SKIN = (0.78, 0.50, 0.32)
HAIR = (0.82, 0.80, 0.76)
ROBE = (0.86, 0.36, 0.07)
WOOD = (0.42, 0.26, 0.12)
TILAK_WHITE = (0.94, 0.92, 0.86)
TILAK_SAFFRON = (0.86, 0.42, 0.08)
SCLERA = (0.93, 0.90, 0.84)
IRIS = (0.25, 0.16, 0.08)
PUPIL = (0.04, 0.03, 0.02)


def new_object(name, bm, collection, mat):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def grid(bm, nx, nz, sx, sz):
    """Quad grid on the local XY... returns verts[ix][iz], x across, z up, y = 0."""
    verts = []
    for ix in range(nx):
        col = []
        x = -sx * 0.5 + sx * ix / (nx - 1)
        for iz in range(nz):
            z = -sz * 0.5 + sz * iz / (nz - 1)
            col.append(bm.verts.new((x, 0.0, z)))
        verts.append(col)
    bm.verts.ensure_lookup_table()
    for ix in range(nx - 1):
        for iz in range(nz - 1):
            bm.faces.new((verts[ix][iz], verts[ix + 1][iz], verts[ix + 1][iz + 1], verts[ix][iz + 1]))
    return verts
