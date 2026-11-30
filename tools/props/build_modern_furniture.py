"""Modern backyard furniture (user, 2026-11-29: "a modern bench for the backyard and a modern chaise longue"), in the
pergolas' / modern villa terrace's look: anthracite steel and oak slats, off-white cushions.

  BenchModern          1.8 m backless bench: 7 oak slats along it on two closed square-tube loop legs and a spine,
                       seat 0.45 m high, 0.42 m deep
  SofaModern3          3-seat garden sofa, 1.96 x 0.82 m (user's picture, 2026-11-29; it replaced the bench with a
                       back): steel side loops, oak armrest pads, a back of level slats (one box, C_oak_slats) in a
                       thick oak border with a steel strap, grey cushions; props/furniture_geom.sofa
  ChaiseLongueModern   2.0 x 0.7 m sun lounger: a low steel frame on four legs, the bed and the backrest (raised 40 deg
                       on its own frame and strut, head to +Y) each a slat panel in a thick oak border like the sofa's
                       back (user, 2026-11-29), seat + back cushions and a head pillow
  OutdoorKitchenModern 3.27 x 0.65 m, worktop 0.9 m (user's picture, 2026-11-29): sink / grill / storage modules,
                       steel frames, slatted oak doors, concrete worktops; props/kitchen_geom (its own 7 slots)
  ArmchairModern       the matching armchair (user's picture, 2026-11-29), also the fire pit lounge's: the same
                       frame, a back of upright slats in the border; props/furniture_geom.armchair

Origin: the floor, centre of the footprint; front to -Y (the lounger's foot to -Y). Slots: 0 C_villa_trim (steel),
1 C_villa_cladding (oak: every slat mapped onto one board of the sheet, props/pergola_build.oak_slat), 2 C_cushion
(the sofa and armchair: C_cushion_grey), 3 C_oak_slats (their slatted panels, one box each).

Saves cs_environment_elements/props/assets/garden/modern_furniture.blend and, unless RENDER=0,
render/modern_furniture.png. Headless:  blender -b --factory-startup --python build_modern_furniture.py
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pkg_props as pp   # noqa: E402
from cs_environment_elements.props.furniture_geom import (BORDER_T, STEEL, TUBE, X, Y, armchair, block,   # noqa
                                                            bordered_panel, soft_box, sofa)
from cs_environment_elements.props.pergola_build import oak_slat   # noqa: E402
from cs_environment_elements.props import kitchen_geom   # noqa: E402

MATS = ["C_villa_trim", "C_villa_cladding", "C_cushion"]
rng = random.Random(11)


# --------------------------------------------------------------------------
# Benches
# --------------------------------------------------------------------------

def bench():
    P = pp.parts(20)
    L, D, H = 1.8, 0.42, 0.45
    slat_w, gap, slat_t = 0.05, 0.012, 0.035
    for k in range(7):                                      # the seat: slats along the bench
        y = -D / 2 + slat_w / 2 + k * (slat_w + gap)
        oak_slat(P, rng, Vector((0, y, H - slat_t / 2)), X, Y, L, slat_w, slat_t)
    zt = H - slat_t - TUBE / 2                              # the loop legs' top bar, under the slats
    yv = D / 2 - 0.02 - TUBE / 2                            # their uprights, just inside the seat's edges
    for x in (-0.68, 0.68):
        block(P, (x, 0, zt), (TUBE, 2 * yv + TUBE, TUBE))                     # top bar
        block(P, (x, 0, TUBE / 2), (TUBE, 2 * yv + TUBE, TUBE))               # foot bar on the ground
        for y in (-yv, yv):
            block(P, (x, y, zt / 2), (TUBE, TUBE, zt))                        # uprights
    block(P, (0, 0, zt), (1.36 - TUBE, TUBE, TUBE))                           # spine between the legs
    return P


# --------------------------------------------------------------------------
# Chaise longue
# --------------------------------------------------------------------------

def chaise():
    P = pp.parts(22)
    W, L = 0.7, 2.0
    xr = W / 2 - 0.025                                      # side rails' centre line
    rail_lo, rail_hi = 0.2, 0.3
    zr = (rail_lo + rail_hi) / 2
    for x in (-xr, xr):
        block(P, (x, 0, zr), (0.05, L, rail_hi - rail_lo))                    # side rails
        for y in (-L / 2 + 0.06, L / 2 - 0.06):
            block(P, (x, y, rail_lo / 2), (0.05, 0.05, rail_lo))              # legs
    for y in (-L / 2 + 0.025, L / 2 - 0.025):
        block(P, (0, y, zr), (2 * xr - 0.05, 0.05, rail_hi - rail_lo))        # end rails
    hinge_y, top = 0.3, rail_hi + BORDER_T
    y0 = -L / 2 + 0.02
    bordered_panel(P, rng, Vector((0, (y0 + hinge_y) / 2, rail_hi + BORDER_T / 2)), X, Y, W - 0.02,
                   hinge_y - y0)                                                                           # the flat bed
    ang = math.radians(40)                                   # the backrest, raised on its own frame
    u = Vector((0, math.cos(ang), math.sin(ang)))
    n = X.cross(u)
    hinge = Vector((0, hinge_y, top))
    back_len = 0.72
    bordered_panel(P, rng, hinge + u * (back_len / 2) - n * (BORDER_T / 2), X, u, W - 0.06, back_len)
    for x in (-xr + 0.06, xr - 0.06):                        # its two rails, under the border
        p0 = hinge + X * x - n * (BORDER_T + 0.015)
        P.beam(p0, p0 + u * back_len, X, 0.04, 0.03, STEEL, uv="metric")
        s0 = p0 + u * (back_len * 0.62)                       # the strut down to the side rail
        s1 = Vector((x, hinge_y + 0.62, rail_hi))
        P.beam(s0, s1, X, 0.03, 0.03, STEEL, uv="metric")
    # cushions: the seat, the back (on the raised section), a head pillow
    soft_box(P, Vector((0, (y0 + 0.01 + hinge_y) / 2, top + 0.04)), X, Y, (W - 0.06, hinge_y - y0 - 0.03, 0.08), 0.03)
    soft_box(P, hinge + u * (back_len / 2 + 0.01) + n * 0.04, X, u, (W - 0.1, back_len - 0.02, 0.08), 0.03)
    soft_box(P, hinge + u * (back_len - 0.12) + n * 0.125, X, u, (0.46, 0.2, 0.1), 0.045)
    return P


SEATING = MATS[:2] + ["C_cushion_grey", "C_oak_slats"]
obs = [pp.to_object(bench(), "BenchModern", MATS[:2])]
P = pp.parts(21)
sofa(P, rng, 3)
obs.append(pp.to_object(P, "SofaModern3", SEATING))
obs.append(pp.to_object(chaise(), "ChaiseLongueModern", MATS + ["C_oak_slats"]))
P = pp.parts(23)
armchair(P, rng)
obs.append(pp.to_object(P, "ArmchairModern", SEATING))
P = pp.parts(25)
kitchen_geom.outdoor_kitchen(P, rng)
obs.append(pp.to_object(P, "OutdoorKitchenModern", kitchen_geom.MAT_NAMES))
pp.save(os.path.join(pp.ASSETS, "garden", "modern_furniture.blend"))

if os.environ.get("RENDER", "1") != "0":
    for ob, loc in zip(obs, ((-2.7, 0, 0), (0, 0, 0), (2.4, 0.4, 0), (4.2, -0.2, 0), (0.5, 3.4, 0))):
        ob.location = loc
    pp.render([("modern_furniture.png", (3.2, -6.2, 2.6), (0.9, 0.1, 0.4), 30),
               ("modern_furniture_armchair.png", (5.3, -2.0, 1.2), (4.2, -0.2, 0.45), 35),
               ("modern_furniture_armchair_back.png", (5.0, 1.8, 1.3), (4.2, -0.2, 0.5), 35),
               ("modern_furniture_kitchen.png", (3.0, 0.4, 2.1), (0.4, 3.4, 0.6), 30),
               ("modern_furniture_kitchen_grill.png", (1.0, 1.9, 1.5), (0.4, 3.3, 0.8), 35),
               ("modern_furniture_sofa.png", (1.4, -3.2, 1.3), (0, 0, 0.45), 35),
               ("modern_furniture_back.png", (-1.4, 3.0, 1.4), (0, 0, 0.5), 32),
               ("modern_furniture_chaise.png", (4.6, -1.8, 1.3), (2.4, 0.4, 0.4), 32),
               ("modern_furniture_chaise_back.png", (3.9, 2.9, 1.5), (2.4, 0.5, 0.4), 32)], ground=(-6, -5, 6, 5))
print("MODERN FURNITURE DONE")
