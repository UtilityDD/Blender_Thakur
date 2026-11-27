"""Part 02: Sculpted noble elder sage head, brow ridge, cheekbones, ears & forehead tilak
for Baba Lokenath matching lokenath.jpg.
"""

import math
import bmesh
import spec


HEAD_CENTER = (0.0, -0.012, 0.785)
HEAD_SCALE = (0.082, 0.094, 0.112)


def _sculpt_head_point(ux, uy, uz):
    """Sculpt unit sphere into Baba Lokenath's serene, dignified elder sage cranium:
    - Broad calm forehead, subtle brow ridge & gentle sunken eye sockets
    - Defined noble cheekbones tapering into a mature jaw under the beard
    """
    x, y, z = ux, uy, uz
    front = max(0.0, -y)

    # Slight cranial narrowing at temples & clean jaw taper
    jaw = spec.smoothstep(0.05, -0.95, z)
    x *= 1.0 - 0.20 * (jaw ** 1.2)
    y *= 1.0 - 0.08 * jaw

    # Subtle brow ridge (z ~ 0.22) and gentle recessed orbital eye sockets (z ~ 0.06..0.18)
    brow_ridge = math.exp(-((z - 0.24) ** 2) / 0.015) * math.exp(-(x * x) / 0.42) * front
    y -= 0.045 * brow_ridge

    for sign in (-1.0, 1.0):
        socket = math.exp(-((x - sign * 0.36) ** 2) / 0.032) * math.exp(-((z - 0.11) ** 2) / 0.018) * front
        y += 0.068 * socket

    # Defined cheekbones (z ~ -0.10, |x| ~ 0.56)
    cheek = math.exp(-((z + 0.10) ** 2) / 0.035) * math.exp(-((abs(x) - 0.56) ** 2) / 0.055) * front
    y -= 0.038 * cheek
    x *= 1.0 + 0.035 * cheek

    # Subtle nasolabial / lower-face depth
    if z < -0.55 and y < 0.0:
        chin = spec.smoothstep(-0.55, -0.98, z) * math.exp(-(x * x) / 0.22)
        y -= 0.04 * chin

    return (
        HEAD_CENTER[0] + x * HEAD_SCALE[0],
        HEAD_CENTER[1] + y * HEAD_SCALE[1],
        HEAD_CENTER[2] + z * HEAD_SCALE[2],
    )


def _build_ear(side, sign, col, skin_mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=14, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = v.co
        # Elongated sculpted ear lobe & helix angled slightly back
        ex = ux * 0.011
        ey = uy * 0.020
        ez = uz * 0.034
        # Slight hollow concha on front-outer face
        if uy < 0.0 and abs(uz) < 0.55:
            ex -= sign * 0.004 * (1.0 - abs(uz))
        ang = sign * math.radians(-16.0)
        ca, sa = math.cos(ang), math.sin(ang)
        rx = ex * ca - ey * sa
        ry = ex * sa + ey * ca
        v.co = (
            HEAD_CENTER[0] + sign * 0.081 + rx,
            HEAD_CENTER[1] + 0.008 + ry,
            HEAD_CENTER[2] - 0.005 + ez,
        )
    return spec.new_object(f"Lokenath_Ear_{side}", bm, col, skin_mat)


def _build_tilak(col):
    """Authentic vertical double-bar Brahmin/Vaishnava forehead tilak from lokenath.jpg."""
    m_white = spec.material("M_Lokenath_TilakWhite", spec.TILAK_WHITE, roughness=0.50, ao_dark=0.85)
    m_saff = spec.material("M_Lokenath_TilakSaffron", spec.TILAK_SAFFRON, roughness=0.50, ao_dark=0.80)
    objs = []
    # Two fine outer white vertical strokes + inner saffron streak curving gently over forehead
    for name, dx, w, mat in (
        ("Lokenath_Tilak_L", 0.0052, 0.0020, m_white),
        ("Lokenath_Tilak_R", -0.0052, 0.0020, m_white),
        ("Lokenath_Tilak_Center", 0.0, 0.0022, m_saff),
    ):
        pts = [
            (dx, -0.0985, 0.818),
            (dx, -0.0998, 0.834),
            (dx, -0.0975, 0.850),
            (dx, -0.0928, 0.864),
        ]
        o = spec.loft_tube(name, pts, [w * 0.65, w * 0.9, w * 0.9, w * 0.6], col, mat, sides=8)
        o.visible_shadow = False
        objs.append(o)
    return objs


def build(col):
    skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=34, radius=1.0)
    for v in bm.verts:
        v.co = _sculpt_head_point(*v.co)
    objs = [spec.new_object("Lokenath_Head", bm, col, skin)]
    objs.append(_build_ear("L", 1.0, col, skin))
    objs.append(_build_ear("R", -1.0, col, skin))
    objs.extend(_build_tilak(col))
    return objs
