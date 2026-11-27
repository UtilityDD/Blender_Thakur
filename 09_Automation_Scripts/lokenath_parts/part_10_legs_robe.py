"""Part 10: Sculpted crossed-leg Sukhasana/Padmasana legs, bare feet with 5 toes, and
richly folded saffron-terracotta robe draped diagonally over the left shoulder (+X)
matching lokenath.jpg.
"""

import math
import bmesh
import spec


def _build_bare_foot(side, sign, base_pos, col, m_skin):
    objs = []
    bx, by, bz = base_pos
    pts = [
        (bx, by, bz + 0.012),
        (bx + sign * 0.045, by - 0.010, bz + 0.008),
        (bx + sign * 0.095, by - 0.016, bz + 0.004),
        (bx + sign * 0.132, by - 0.018, bz + 0.002),
    ]
    rads = [(0.032, 0.026), (0.034, 0.025), (0.038, 0.021), (0.032, 0.016)]
    objs.append(spec.loft_tube(f"Lokenath_Foot_{side}", pts, rads, col, m_skin, sides=18))

    # 5 sculpted toes
    toe_specs = (
        (0.030, 0.011, 0.018),
        (0.028, 0.0082, 0.007),
        (0.025, 0.0074, -0.004),
        (0.021, 0.0066, -0.014),
        (0.016, 0.0058, -0.022),
    )
    for idx, (tlen, trad, dy) in enumerate(toe_specs, start=1):
        tpts = [
            (bx + sign * 0.130, by - 0.018 + dy, bz + 0.003),
            (bx + sign * (0.130 + tlen * 0.55), by - 0.020 + dy, bz + 0.002),
            (bx + sign * (0.130 + tlen), by - 0.021 + dy, bz),
        ]
        objs.append(spec.loft_tube(f"Lokenath_Toe_{side}_{idx}", tpts, [trad, trad * 0.95, trad * 0.72], col, m_skin, sides=10))
    return objs


def _build_folded_saffron_robe(col, m_robe):
    """Deeply sculpted diagonal saffron-terracotta robe draped over left shoulder (+X, viewer's right)
    sweeping across the chest with 7 curved hand-sculpted drapery pleats + hanging left shawl drape!
    """
    objs = []

    # 1. Diagonal chest & torso wrap (high over left shoulder +X, sweeping diagonally below right pec -X)
    bm = bmesh.new()
    nu, nv = 56, 40
    grid = []
    for j in range(nv):
        v = j / (nv - 1)  # 0 = lower lap (z=0.12), 1 = left shoulder crest (z=0.61)
        row = []
        for i in range(nu):
            ang = 2.0 * math.pi * i / nu  # 0 = +X (left), -pi/2 = -Y (front), pi = -X (right)
            ca, sa = math.cos(ang), math.sin(ang)
            front = max(0.0, -sa)

            # Authentic lokenath.jpg diagonal neckline: high over +X left shoulder (0.625),
            # wrapping HIGH right under the bare right armpit (0.485) so full chest is covered in folds!
            bare_right = spec.smoothstep(0.55, -0.85, ca)
            z_top = 0.625 - 0.145 * bare_right * (0.30 + 0.70 * front)
            z = 0.125 * (1.0 - v) + z_top * v

            rx = 0.194 + 0.034 * math.sin(v * math.pi)
            ry = 0.136 + 0.020 * math.sin(v * math.pi)
            yc = -0.005 - 0.012 * v

            # 8 crisp diagonal sculpted drapery pleats sweeping from left shoulder down-right across chest!
            diag_phase = (v * 7.8 - ca * 2.35) * math.pi
            pleat = (0.0155 * math.sin(diag_phase) + 0.0060 * math.sin(diag_phase * 2.0 + 0.7)) * math.sin(v * math.pi)
            pleat *= (0.45 + 0.55 * front)

            x = ca * (rx + pleat * 0.55)
            y = yc + sa * (ry + pleat)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for j in range(nv - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            bm.faces.new((grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i]))
    obj_chest = spec.new_object("Lokenath_Robe_Chest", bm, col, m_robe)
    sol = obj_chest.modifiers.new("RobeThick", "SOLIDIFY")
    sol.thickness = 0.008
    sol.offset = 1.0
    objs.append(obj_chest)

    # 2. Generous folded saffron shawl draping completely OVER the left shoulder & upper arm (+X, zero poke-through!)
    bm2 = bmesh.new()
    nu2, nv2 = 24, 34
    g2 = []
    for j in range(nv2):
        v = j / (nv2 - 1)  # 0 = top-back of left shoulder (z=0.635), 1 = lower draped hem (z=0.14)
        vs = spec.smoothstep(0.0, 1.0, v)
        row = []
        for i in range(nu2):
            u = i / (nu2 - 1)  # 0 = inner chest edge, 1 = outer shoulder/arm edge
            x_in = 0.072 + 0.042 * vs
            x_out = 0.242 + 0.062 * math.sin(vs * math.pi * 0.85) + 0.028 * vs
            x = x_in * (1.0 - u) + x_out * u
            z = 0.632 * (1.0 - vs) + (0.145 + 0.032 * u) * vs - 0.042 * (u ** 1.3) * (1.0 - vs)
            y_base = -0.048 * (1.0 - vs) - 0.145 * vs - 0.034 * math.sin(u * math.pi)
            fold = 0.014 * math.sin(u * math.pi * 3.5) * math.sin(vs * math.pi)
            row.append(bm2.verts.new((x, y_base - fold, z)))
        g2.append(row)
    for j in range(nv2 - 1):
        for i in range(nu2 - 1):
            bm2.faces.new((g2[j][i], g2[j][i + 1], g2[j + 1][i + 1], g2[j + 1][i]))
    obj_shawl = spec.new_object("Lokenath_Robe_LeftDrape", bm2, col, m_robe)
    sol2 = obj_shawl.modifiers.new("DrapeThick", "SOLIDIFY")
    sol2.thickness = 0.008
    sol2.offset = -1.0
    objs.append(obj_shawl)

    return objs


def build(col):
    m_skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    m_robe = spec.material("M_Lokenath_Robe", spec.ROBE, roughness=0.76, bump_scale=72.0, bump_str=0.055, ao_dark=0.44)
    objs = []

    # Sculpted folded saffron robe over chest & left arm
    objs.extend(_build_folded_saffron_robe(col, m_robe))

    # Crossed bare legs (thighs + rounded knees + shins matching lokenath.jpg!)
    # Right leg (lower front shin sweeping toward +X)
    r_leg = [
        (-0.12, -0.02, 0.155),
        (-0.22, -0.14, 0.135),
        (-0.08, -0.22, 0.115),
        (0.10, -0.21, 0.095),
        (0.24, -0.17, 0.088),
    ]
    objs.append(spec.loft_tube("Lokenath_Leg_Right", r_leg, [0.088, 0.074, 0.062, 0.052, 0.042], col, m_skin, sides=20))

    # Left leg (upper crossed thigh/knee sweeping toward -X)
    l_leg = [
        (0.12, -0.01, 0.165),
        (0.23, -0.14, 0.160),
        (0.08, -0.23, 0.135),
        (-0.12, -0.22, 0.105),
        (-0.26, -0.17, 0.090),
    ]
    objs.append(spec.loft_tube("Lokenath_Leg_Left", l_leg, [0.088, 0.076, 0.064, 0.052, 0.042], col, m_skin, sides=20))

    # Bare feet emerging at outer left & right edges with 5 toes each
    objs.extend(_build_bare_foot("R", 1.0, (0.24, -0.16, 0.082), col, m_skin))
    objs.extend(_build_bare_foot("L", -1.0, (-0.26, -0.16, 0.084), col, m_skin))

    return objs
