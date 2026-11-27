"""Part 03: Serene, deep-set compassionate eyes, hooded upper eyelids, & sculpted eyebrows
for Baba Lokenath matching lokenath.jpg.
"""

import math
import bmesh
import spec


def _sphere(name, center, radii, col, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
    cx, cy, cz = center
    rx, ry, rz = radii
    for v in bm.verts:
        v.co = (cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz)
    return spec.new_object(name, bm, col, mat)


def build(col):
    m_skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    m_sclera = spec.material("M_Lokenath_Sclera", spec.SCLERA, roughness=0.18, ao_dark=0.72)
    m_iris = spec.material("M_Lokenath_Iris", spec.IRIS, roughness=0.15, ao_dark=0.80)
    m_pupil = spec.material("M_Lokenath_Pupil", spec.PUPIL, roughness=0.10, ao_dark=0.90)
    m_brow = spec.material("M_Lokenath_Brow", (0.14, 0.11, 0.09), roughness=0.72, ao_dark=0.50)
    m_lash = spec.material("M_Lokenath_Lash", (0.10, 0.06, 0.04), roughness=0.55, ao_dark=0.60)

    objs = []
    for side, sign in (("L", 1.0), ("R", -1.0)):
        cx = sign * 0.031
        cy = -0.088
        cz = 0.796

        # Eyeball (sclera) + dark soulful iris + pupil
        objs.append(_sphere(f"Lokenath_Eye_{side}_Sclera", (cx, cy, cz), (0.0125, 0.0115, 0.0110), col, m_sclera))
        objs.append(_sphere(f"Lokenath_Eye_{side}_Iris", (cx - sign * 0.001, cy - 0.0082, cz), (0.0068, 0.0042, 0.0068), col, m_iris))
        objs.append(_sphere(f"Lokenath_Eye_{side}_Pupil", (cx - sign * 0.001, cy - 0.0110, cz), (0.0036, 0.0022, 0.0036), col, m_pupil))

        # Calm hooded upper eyelid & gentle lower lid fold (gives serene meditative gaze!)
        up_pts = [
            (cx - sign * 0.015, cy - 0.005, cz - 0.001),
            (cx - sign * 0.006, cy - 0.010, cz + 0.0065),
            (cx + sign * 0.006, cy - 0.0095, cz + 0.0062),
            (cx + sign * 0.015, cy - 0.0035, cz - 0.001),
        ]
        objs.append(spec.loft_tube(f"Lokenath_LidUp_{side}", up_pts, [0.0028, 0.0046, 0.0044, 0.0025], col, m_skin, sides=10))
        objs.append(spec.loft_tube(f"Lokenath_Lash_{side}", [(p[0], p[1] - 0.0022, p[2] - 0.0020) for p in up_pts], [0.0011, 0.0016, 0.0015, 0.0010], col, m_lash, sides=8))

        lo_pts = [
            (cx - sign * 0.014, cy - 0.005, cz - 0.003),
            (cx, cy - 0.0095, cz - 0.0075),
            (cx + sign * 0.014, cy - 0.0035, cz - 0.003),
        ]
        objs.append(spec.loft_tube(f"Lokenath_LidLo_{side}", lo_pts, [0.0024, 0.0034, 0.0022], col, m_skin, sides=10))

        # Dignified gently arched elder eyebrow (dark grey-brown)
        br_pts = [
            (cx - sign * 0.018, cy - 0.011, cz + 0.017),
            (cx - sign * 0.005, cy - 0.013, cz + 0.022),
            (cx + sign * 0.009, cy - 0.010, cz + 0.021),
            (cx + sign * 0.020, cy - 0.003, cz + 0.015),
        ]
        objs.append(spec.loft_tube(f"Lokenath_Brow_{side}", br_pts, [0.0032, 0.0042, 0.0036, 0.0020], col, m_brow, sides=10))

    return objs
