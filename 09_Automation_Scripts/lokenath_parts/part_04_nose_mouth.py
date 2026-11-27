"""Part 04: Noble straight elder Indian nose with sculpted bridge/alae and serene mouth
for Baba Lokenath matching lokenath.jpg.
"""

import bmesh
import spec


def _sphere(name, center, radii, col, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=14, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for v in bm.verts:
        v.co = (cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz)
    return spec.new_object(name, bm, col, mat)


def build(col):
    m_skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    m_lips = spec.material("M_Lokenath_Lips", spec.LIPS, roughness=0.52, ao_dark=0.58)
    objs = []

    # Sculpted nose bridge tapering smoothly from glabella down to refined rounded tip
    bridge_pts = [
        (0.0, -0.098, 0.802),
        (0.0, -0.107, 0.786),
        (0.0, -0.116, 0.768),
        (0.0, -0.119, 0.758),
    ]
    objs.append(spec.loft_tube(
        "Lokenath_Nose_Bridge",
        bridge_pts,
        [(0.0085, 0.008), (0.0088, 0.009), (0.0102, 0.010), (0.0092, 0.0085)],
        col, m_skin, sides=14,
    ))
    # Soft nostril wings (alae)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        objs.append(_sphere(
            f"Lokenath_Nose_Ala_{side}",
            (sign * 0.0115, -0.108, 0.758),
            (0.0072, 0.0085, 0.0062),
            col, m_skin,
        ))

    # Calm serene lower lip peeking naturally beneath the sweeping silver mustache
    lip_pts = [
        (-0.016, -0.098, 0.731),
        (-0.007, -0.104, 0.728),
        (0.007, -0.104, 0.728),
        (0.016, -0.098, 0.731),
    ]
    objs.append(spec.loft_tube("Lokenath_LowerLip", lip_pts, [0.0032, 0.0046, 0.0046, 0.0032], col, m_lips, sides=10))
    return objs
