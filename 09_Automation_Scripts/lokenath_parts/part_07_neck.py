"""Part 07: Sculpted natural neck connecting collarbone smoothly to jaw for Baba Lokenath."""

import math
import bmesh
import spec


def build(col):
    m_skin = spec.material("M_Lokenath_Skin", spec.SKIN, roughness=0.58, bump_scale=48.0, bump_str=0.025, ao_dark=0.52)
    pts = [
        (0.0, -0.002, 0.590),
        (0.0, -0.006, 0.628),
        (0.0, -0.010, 0.665),
        (0.0, -0.012, 0.700),
    ]
    rads = [(0.064, 0.056), (0.054, 0.050), (0.050, 0.048), (0.052, 0.050)]
    return [spec.loft_tube("Lokenath_Neck", pts, rads, col, m_skin, sides=22)]
