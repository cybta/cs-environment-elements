"""Free-standing garden pergolas (user, 2026-11-29: "pergola either square or hexagon, 5 and 6 sides"), in the
modern villa terrace's look: black steel posts and frame, oak slats on top, open to the sky.

  PergolaSquare    3.6 x 3.6 m: 4 posts, a mitred frame, oak slats along X across it
  PergolaPentagon  5 sides of 2.47 m (2.1 m from the centre to a corner): a post at every corner
  PergolaHexagon   6 sides of 2.1 m (4.2 m across the corners)
The 5- and 6-sided ones are roofed (user, 2026-11-29: "a gable roof same as the houses... different materials"): a
30 degree roof like the houses' hip roofs, one face per side up to a peak with a steel finial, eaves 35 cm out, oak
boards underneath on steel hip rafters, caps along the hips. One object per roof material of the houses
(Pergola<Shape>_<Roof>: Red, Dark, Teal, Brick_Shingle, Black_Shingle, Metal); the panel's Roof list picks it.
Clear height under the frame 2.5 m, frame top 2.74 m.

Origin: the ground, centre. A side faces the front (-Y). Slots: 0 C_villa_trim (anthracite steel: posts, base
plates, frame, rafters, hub, finial), 1 C_villa_cladding (oak slats / roof underside), 2 the roof, 3 its edge strip
(shingles only; neighborhood_materials.ROOF_EDGES).

The geometry is the add-on's own (cs_environment_elements/props/pergola_build.py, which the Pergola panel uses to
build one of any size); this script only builds the catalog's fixed sizes from it.

Saves cs_environment_elements/props/assets/garden/pergolas.blend and, unless RENDER=0, render/pergolas.png.
Headless:  blender -b --factory-startup --python build_pergolas.py
"""
import math
import os
import sys

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pkg_props as pp   # noqa: E402
from cs_environment_elements.props import pergola_build as pb   # noqa: E402

ROOFS = pb.roofs()           # the houses' roofs: (key, label, material)
SQUARE = 3.6                 # side of the square one
R = 2.1                      # centre to a corner of the 5- and 6-sided ones

P, mats = pb.build(4, SQUARE * math.sqrt(2), top="SLATS", seed=3)
obs = {"PergolaSquare": pp.to_object(P, "PergolaSquare", mats[:2])}
for n, shape in ((5, "Pentagon"), (6, "Hexagon")):
    for key, _label, mat in ROOFS:
        name = f"Pergola{shape}_{key.title()}"
        P, mats = pb.build(n, 2 * R, roof_mat=mat, seed=n)
        obs[name] = pp.to_object(P, name, mats)

pp.save(os.path.join(pp.ASSETS, "garden", "pergolas.blend"))

if os.environ.get("RENDER", "1") != "0":
    for ob in obs.values():
        ob.hide_render = True
    row = [("PergolaSquare", -5.5, 0.0), ("PergolaPentagon_Red", 0.0, 0.0), ("PergolaHexagon_Black_Shingle", 5.5, 0.0)]
    for i, (key, _l, _m) in enumerate(ROOFS):              # every roof on the hexagon, a row behind
        row.append((f"PergolaHexagon_{key.title()}", -13.75 + 5.5 * i, 9.0))
    for name, x, y in row:
        obs[name].location = (x, y, 0.0)
        obs[name].hide_render = False
    pp.render([("pergolas.png", (2.0, -14.5, 6.5), (0.0, 0.0, 2.0), 30),
               ("pergolas_roofs.png", (0.0, -6.0, 10.0), (0.0, 9.0, 2.0), 22),
               ("pergolas_under.png", (-1.0, -1.2, 1.6), (0.3, 0.5, 3.2), 18)], ground=(-20, -12, 20, 16))
print("PERGOLAS DONE")
