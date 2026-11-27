"""Part 01: Sculpted anatomical bare elder sage torso & shoulders for Baba Lokenath
matching lokenath.jpg (broad natural shoulders, subtle chest/clavicle definition, zero gaps).
"""

import math
import bmesh
import spec


def build(col):
    m_skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)

    bm = bmesh.new()
    # Lofted anatomical torso from pelvis (z=0.14) to collarbone/shoulders (z=0.61)
    stations = (
        (0.14, 0.015, 0.165, 0.125),
        (0.24, 0.005, 0.158, 0.118),
        (0.34, -0.005, 0.162, 0.115),
        (0.45, -0.014, 0.184, 0.120),
        (0.54, -0.010, 0.212, 0.112),
        (0.59, -0.004, 0.185, 0.092),
        (0.625, 0.000, 0.085, 0.068),
    )
    sides = 36
    rings = []
    for z, yc, rx, ry in stations:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ca, sa = math.cos(ang), math.sin(ang)
            front = max(0.0, -sa)
            # Subtle chest pectoral swell near z=0.45..0.54 & sternum hollow
            pec = front * math.exp(-((z - 0.48) ** 2) / 0.003) * (0.012 * (1.0 - math.exp(-(ca * ca) / 0.08)))
            x = ca * rx
            y = yc + sa * (ry + pec)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    c0 = bm.verts.new((0.0, 0.015, 0.14))
    c1 = bm.verts.new((0.0, 0.0, 0.625))
    for i in range(sides):
        i2 = (i + 1) % sides
        bm.faces.new((c0, rings[0][i2], rings[0][i]))
        bm.faces.new((c1, rings[-1][i], rings[-1][i2]))

    objs = [spec.new_object("Lokenath_Torso", bm, col, m_skin)]

    # Smooth rounded deltoid shoulder caps tucked cleanly into torso (zero ball-joint seam!)
    for side, sign in (("R", -1.0), ("L", 1.0)):
        bm_d = bmesh.new()
        bmesh.ops.create_uvsphere(bm_d, u_segments=20, v_segments=14, radius=1.0)
        for v in bm_d.verts:
            v.co = (sign * 0.180 + v.co.x * 0.056, -0.008 + v.co.y * 0.056, 0.545 + v.co.z * 0.058)
        objs.append(spec.new_object(f"Lokenath_Shoulder_{side}", bm_d, col, m_skin))

    return objs
