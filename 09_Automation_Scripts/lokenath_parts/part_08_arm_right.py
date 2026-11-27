"""Part 08: Bare sculpted right arm, elbow, forearm & palm-up Dhyana Mudra right hand
resting in the lap for Baba Lokenath matching lokenath.jpg (-X, viewer's left).
"""

import bmesh
import spec


def build(col):
    m_skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    objs = []

    # Continuous sculpted arm: shoulder -> relaxed upper arm -> bent elbow -> forearm -> wrist in lap
    pts = [
        (-0.205, -0.008, 0.552),
        (-0.236, -0.018, 0.455),
        (-0.238, -0.048, 0.352),
        (-0.202, -0.105, 0.278),
        (-0.135, -0.158, 0.226),
        (-0.062, -0.184, 0.198),
    ]
    rads = [0.054, 0.046, 0.040, 0.036, 0.031, 0.026]
    objs.append(spec.loft_tube("Lokenath_Arm_Right", pts, rads, col, m_skin, sides=20))

    # Palm-up meditative right hand resting softly in lap
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    for v in bm.verts:
        v.co = (-0.018 + v.co.x * 0.044, -0.196 + v.co.y * 0.034, 0.192 + v.co.z * 0.014)
    objs.append(spec.new_object("Lokenath_Hand_Right", bm, col, m_skin))

    # 4 gracefully curved fingers extending rightward across the lap
    for idx, (dy, flen, r) in enumerate(((0.016, 0.046, 0.0072), (0.005, 0.050, 0.0074), (-0.006, 0.046, 0.0068), (-0.016, 0.038, 0.0060))):
        fpts = [
            (0.016, -0.196 + dy, 0.190),
            (0.016 + flen * 0.5, -0.198 + dy, 0.192),
            (0.016 + flen, -0.196 + dy, 0.197),
        ]
        objs.append(spec.loft_tube(f"Lokenath_Finger_R_{idx}", fpts, [r, r * 0.9, r * 0.72], col, m_skin, sides=10))

    return objs
