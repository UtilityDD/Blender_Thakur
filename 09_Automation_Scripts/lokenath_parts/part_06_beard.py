"""Part 06: Lush sculpted silver-white flowing beard (with wavy lock grooves) and
sweeping curved mustache for Baba Lokenath matching lokenath.jpg.
"""

import math
import bmesh
import spec


def build(col):
    m_hair = spec.material("M_Lokenath_Hair", spec.HAIR, roughness=0.68, bump_scale=65.0, bump_str=0.055, ao_dark=0.48)
    objs = []

    # 1. Lush rounded-U sculpted beard wrapping jaw & flowing gracefully to upper chest (z = 0.72 -> 0.56)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=44, v_segments=28, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = v.co
        # Elongated full rounded-U beard volume (wider at cheeks, full rounded bottom)
        bx = ux * 0.084 * (1.0 - 0.16 * max(0.0, -uz))
        by = uy * 0.064 * (1.0 - 0.25 * max(0.0, -uz))
        bz = uz * 0.105

        # Carve natural vertical flowing wavy beard locks on front surface (like lokenath.jpg!)
        front = max(0.0, -uy)
        lock_wave = 0.0075 * math.sin(ux * 22.0 + math.sin(uz * 5.0) * 1.1) * front * (1.0 - abs(uz) * 0.45)
        # Subtle gentle cleft/parting at bottom center of beard matching lokenath.jpg
        cleft = 0.012 * math.exp(-(ux * ux) / 0.06) * spec.smoothstep(-0.35, -1.0, uz)
        by -= lock_wave
        bz += cleft

        # Curve upper beard smoothly around cheeks up to sideburns
        side_lift = 0.028 * (ux * ux) * max(0.0, uz + 0.2)
        v.co = (bx, -0.058 + by, 0.650 + bz + side_lift)
    objs.append(spec.new_object("Lokenath_Beard_Main", bm, col, m_hair))

    # 2. Continuous sweeping sculpted mustache curving gracefully across upper lip into beard
    for side, sign in (("L", 1.0), ("R", -1.0)):
        pts = [
            (0.0, -0.110, 0.742),
            (sign * 0.016, -0.110, 0.743),
            (sign * 0.036, -0.104, 0.738),
            (sign * 0.052, -0.094, 0.729),
            (sign * 0.064, -0.083, 0.717),
        ]
        rads = [0.0085, 0.0110, 0.0105, 0.0086, 0.0060]
        objs.append(spec.loft_tube(f"Lokenath_Mustache_{side}", pts, rads, col, m_hair, sides=12))

    return objs
