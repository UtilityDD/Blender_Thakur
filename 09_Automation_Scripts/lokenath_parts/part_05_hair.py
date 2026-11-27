"""Part 05: Wavy coiled silver-white Jata hair cap & spiral topknot bun
for Baba Lokenath matching lokenath.jpg (broad, sculpted coiled waves — NOT a tall snowman cone!).
"""

import math
import bmesh
import spec


def build(col):
    m_hair = spec.material("M_Lokenath_Hair", spec.HAIR, roughness=0.68, bump_scale=65.0, bump_str=0.055, ao_dark=0.48)
    objs = []

    # 1. Swept-back silver-white wavy hair cap hugging crown, temples & nape
    bm = bmesh.new()
    nu, nv = 48, 22
    cx, cy, cz = 0.0, -0.008, 0.790
    sx, sy, sz = 0.091, 0.102, 0.118

    apex = bm.verts.new((cx, cy + 0.004, cz + sz * 1.04))
    rings = []
    for j in range(1, nv):
        v = j / (nv - 1)
        ring = []
        for i in range(nu):
            theta = (2.0 * math.pi * i / nu) - math.pi
            at = abs(theta)
            # High calm forehead (phi_max ~ 0.62 in front), sweeping back over temples & down to nape (2.05)
            f2s = spec.smoothstep(0.45, 1.30, at)
            s2b = spec.smoothstep(1.30, 2.35, at)
            phi_max = 0.62 + 0.72 * f2s + 0.68 * s2b
            phi = v * phi_max
            sp, cp = math.sin(phi), math.cos(phi)
            ux, uy, uz = sp * math.sin(theta), -sp * math.cos(theta), cp
            # Sculpted swept-back wavy hair ridges catching soft AO shadows
            wave = 0.032 * math.sin(theta * 14.0 + v * 5.0) * math.sin(v * math.pi)
            tuck = spec.smoothstep(0.84, 1.0, v)
            rb = 1.0 + wave - 0.06 * tuck
            ring.append(bm.verts.new((cx + ux * sx * rb, cy + uy * sy * rb, cz + uz * sz * rb)))
        rings.append(ring)

    for i in range(nu):
        i2 = (i + 1) % nu
        bm.faces.new((apex, rings[0][i], rings[0][i2]))
    for j in range(len(rings) - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            bm.faces.new((rings[j][i], rings[j + 1][i], rings[j + 1][i2], rings[j][i2]))
    objs.append(spec.new_object("Lokenath_Hair_Cap", bm, col, m_hair))

    # 2. Coiled Jata Topknot (3 stacked spiral rope coils like lokenath.jpg!)
    coil_specs = (
        ("Lokenath_Jata_Coil1", 0.916, 0.044, 0.017, 0.0),
        ("Lokenath_Jata_Coil2", 0.942, 0.034, 0.015, 0.6),
        ("Lokenath_Jata_Coil3", 0.964, 0.021, 0.013, 1.2),
    )
    for cname, zc, maj_r, min_r, phase in coil_specs:
        pts = []
        rads = []
        n_seg = 24
        for k in range(n_seg + 1):
            t = k / float(n_seg)
            ang = t * math.tau + phase
            pts.append((
                math.cos(ang) * maj_r,
                0.002 + math.sin(ang) * maj_r * 0.95,
                zc + 0.008 * math.sin(ang * 2.0),
            ))
            rads.append(min_r * (0.92 + 0.14 * math.sin(ang * 5.0)))
        objs.append(spec.loft_tube(cname, pts, rads, col, m_hair, sides=12, cap_ends=False))

    return objs
