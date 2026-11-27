"""Part 11: Iconic sacred props from lokenath.jpg:
  - Weathered angled wooden backrest plank behind right shoulder (-X)
  - Circular sculpted stone/earthen meditation plinth (z = 0.0..0.06)
  - Two polished brass Kamandalu water pots (left & right, right with ribbed cover)
  - Pair of wooden Kharam (toe-peg sandals) in front-right
"""

import math
import bmesh
import spec


def _lathe(name, profile_rz, center, col, mat, sides=28):
    bm = bmesh.new()
    cx, cy, cz = center
    rings = []
    for r, z in profile_rz:
        ring = []
        for i in range(sides):
            ang = 2.0 * math.pi * i / sides
            ring.append(bm.verts.new((cx + math.cos(ang) * r, cy + math.sin(ang) * r, cz + z)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    c0 = bm.verts.new((cx, cy, cz + profile_rz[0][1]))
    c1 = bm.verts.new((cx, cy, cz + profile_rz[-1][1]))
    for i in range(sides):
        i2 = (i + 1) % sides
        bm.faces.new((c0, rings[0][i2], rings[0][i]))
        bm.faces.new((c1, rings[-1][i], rings[-1][i2]))
    return spec.new_object(name, bm, col, mat)


def build(col):
    m_wood = spec.material("M_Lokenath_Wood", spec.WOOD, roughness=0.78, bump_scale=32.0, bump_str=0.09, ao_dark=0.45)
    m_brass = spec.material("M_Lokenath_Brass", spec.BRASS, roughness=0.28, metallic=0.88, ao_dark=0.55)
    m_stone = spec.material("M_Lokenath_Stone", spec.STONE, roughness=0.85, bump_scale=28.0, bump_str=0.08, ao_dark=0.48)
    objs = []

    # 1. Circular textured stone meditation plinth
    plinth_prof = [(0.58, 0.0), (0.60, 0.025), (0.59, 0.055), (0.54, 0.068)]
    objs.append(_lathe("Lokenath_Plinth", plinth_prof, (0.0, -0.08, 0.0), col, m_stone, sides=40))

    # 2. Weathered angled wooden backrest plank behind right shoulder (-X, viewer's left)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    ang_z = math.radians(12.0)
    ang_y = math.radians(-16.0)
    cz_c, sz_c = math.cos(ang_z), math.sin(ang_z)
    cy_c, sy_c = math.cos(ang_y), math.sin(ang_y)
    for v in bm.verts:
        x, y, z = v.co.x * 0.16, v.co.y * 0.042, v.co.z * 0.62
        # Tilt backward/outward gently like lokenath.jpg
        x1 = x * cy_c + z * sy_c
        z1 = -x * sy_c + z * cy_c
        x2 = x1 * cz_c - y * sz_c
        y2 = x1 * sz_c + y * cz_c
        v.co = (-0.28 + x2, 0.12 + y2, 0.38 + z1)
    objs.append(spec.new_object("Lokenath_Backrest_Plank", bm, col, m_wood))

    # 3. Brass Kamandalu pots (left & right on plinth)
    pot_prof = [
        (0.036, 0.00), (0.064, 0.030), (0.072, 0.065), (0.056, 0.100),
        (0.034, 0.122), (0.044, 0.138), (0.038, 0.145),
    ]
    objs.append(_lathe("Lokenath_Kamandalu_Left", pot_prof, (-0.43, -0.16, 0.065), col, m_brass))
    objs.append(_lathe("Lokenath_Kamandalu_Right", pot_prof, (0.42, -0.14, 0.065), col, m_brass))

    # 4. Pair of sculpted rounded wooden Kharam (sandals with toe-peg knob) in front-right
    for idx, (kx, ky, rot_deg) in enumerate(((0.22, -0.44, -14.0), (0.34, -0.42, -18.0))):
        bm_k = bmesh.new()
        bmesh.ops.create_uvsphere(bm_k, u_segments=20, v_segments=12, radius=1.0)
        ca, sa = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
        for v in bm_k.verts:
            x, y, z = v.co.x * 0.040, v.co.y * 0.095, v.co.z * 0.012
            v.co = (kx + x * ca - y * sa, ky + x * sa + y * ca, 0.078 + z)
        objs.append(spec.new_object(f"Lokenath_Kharam_{idx}", bm_k, col, m_wood))
        # Iconic wooden toe-peg knob
        peg_prof = [(0.008, 0.0), (0.006, 0.012), (0.013, 0.020), (0.009, 0.025)]
        objs.append(_lathe(f"Lokenath_KharamPeg_{idx}", peg_prof, (kx - sa * 0.045, ky + ca * 0.045, 0.086), col, m_wood, sides=14))

    return objs
