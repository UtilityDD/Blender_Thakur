"""Part 09: Left arm emerging from beneath the draped saffron shawl & palm-up Dhyana Mudra
left hand resting gently over the right hand in the lap (+X, viewer's right).
"""

import bmesh
import spec


def build(col):
    m_skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    objs = []

    pts = [
        (0.205, -0.008, 0.552),
        (0.232, -0.020, 0.452),
        (0.228, -0.052, 0.352),
        (0.190, -0.108, 0.285),
        (0.125, -0.158, 0.236),
        (0.058, -0.184, 0.214),
    ]
    rads = [0.052, 0.045, 0.039, 0.035, 0.030, 0.025]
    objs.append(spec.loft_tube("Lokenath_Arm_Left", pts, rads, col, m_skin, sides=20))

    # Left hand resting softly palm-up slightly above right hand
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    for v in bm.verts:
        v.co = (0.018 + v.co.x * 0.042, -0.194 + v.co.y * 0.032, 0.210 + v.co.z * 0.013)
    objs.append(spec.new_object("Lokenath_Hand_Left", bm, col, m_skin))

    for idx, (dy, flen, r) in enumerate(((0.015, 0.044, 0.0070), (0.005, 0.048, 0.0072), (-0.006, 0.044, 0.0066), (-0.015, 0.036, 0.0058))):
        fpts = [
            (-0.014, -0.194 + dy, 0.209),
            (-0.014 - flen * 0.5, -0.196 + dy, 0.211),
            (-0.014 - flen, -0.194 + dy, 0.216),
        ]
        objs.append(spec.loft_tube(f"Lokenath_Finger_L_{idx}", fpts, [r, r * 0.9, r * 0.72], col, m_skin, sides=10))

    return objs
