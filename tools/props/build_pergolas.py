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

Saves cs_environment_elements/props/assets/garden/pergolas.blend and, unless RENDER=0, render/pergolas.png.
Headless:  blender -b --factory-startup --python build_pergolas.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pkg_props as pp   # noqa: E402
import random   # noqa: E402
import numpy as np   # noqa: E402

MATS = ["C_villa_trim", "C_villa_cladding"]
STEEL, OAK = 0, 1
UP = Vector((0, 0, 1))

CLEAR = 2.5                  # underside of the frame
BEAM_W, BEAM_D = 0.12, 0.24  # frame: width, depth
TOP = CLEAR + BEAM_D
POST = 0.12                  # square steel posts
PLATE, PLATE_T = 0.24, 0.012
SLAT_W, SLAT_D, PITCH = 0.04, 0.12, 0.16     # oak slats on edge, centre to centre
RAFTER_W, RAFTER_D = 0.08, 0.2
HUB_R = 0.16                 # the hub's corner radius (under the roof's peak)
ROOF_PITCH = 30.0            # degrees, the houses' default
OVER = 0.35                  # eaves past the frame, square to each side
ROOF_T = 0.06
ROOFS = list(pp.nm.ROOFS + pp.nm.SHINGLES + pp.nm.METAL_ROOFS)   # the houses' roofs: (key, label, material)


def oak_boards():
    """The boards of the oak cladding sheet (C_villa_cladding: upright boards with dark joints) as UV ranges in
    metres [(u0, u1)], the inner 70 % of each, found from the picture's dark joint columns."""
    rec = pp.nm.RECIPES["C_villa_cladding"]
    img = bpy.data.images.load(os.path.join(pp.nm.TEX_DIR, rec["tex"] + "_diff.jpg"))
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., :3].mean(2)
    bpy.data.images.remove(img)
    col = px.mean(0)
    joint = col < (np.median(col) * 0.6)
    boards, start = [], None
    for x in range(w + 1):
        if x < w and not joint[x]:
            start = x if start is None else start
        elif start is not None:
            if x - start > w / 40:
                m = (x - start) * 0.15
                boards.append(((start + m) / w / rec["scale"], (x - m) / w / rec["scale"]))
            start = None
    print("oak boards", len(boards))
    return boards


BOARDS = oak_boards()
_rng = random.Random(5)


def slat(P, center, a, b, L):
    """An oak slat on edge, its length along a: every face mapped onto one board of the sheet, grain along it
    (metric UVs would cut across the sheet's joints and stripe the slat)."""
    first = len(P.faces)
    P.box(center, a, b, L, SLAT_W, SLAT_D, OAK, uv="metric")
    a = a.normalized()
    c = a.cross(b).normalized()
    b = c.cross(a)
    u0, u1 = _rng.choice(BOARDS)
    v_off = _rng.uniform(0.0, 4.0)
    for fi in range(first, len(P.faces)):
        pts = [Vector(P.verts[i]) for i in P.faces[fi]]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        across, size = (c, SLAT_D) if abs(n.dot(b)) > 0.9 else (b, SLAT_W)
        uvs = []
        for p in pts:
            d = p - Vector(center)
            uvs.append((u0 + (u1 - u0) * (d.dot(across) / size + 0.5), v_off + d.dot(a)))
        P.uvs[fi] = uvs


def corners(n, R):
    """Corners of a regular n-gon of corner radius R, counter-clockwise, one side facing -Y."""
    return [Vector((R * math.cos(a), R * math.sin(a), 0.0))
            for a in (-math.pi / 2 + math.pi / n + 2 * math.pi * k / n for k in range(n))]


def frame(P, outer, inner, z0, z1):
    """A ring beam: one mitred prism per side between the outer and inner polygon."""
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        ring = [outer[i], outer[j], inner[j], inner[i]]
        P.prism([(p.x, p.y) for p in ring], [z0] * 4, [z1] * 4, STEEL)


def post(P, at, b):
    """A post from the ground to the frame, its faces square to the horizontal unit b, on a base plate."""
    P.box(Vector((at.x, at.y, PLATE_T / 2)), b, b.cross(UP), PLATE, PLATE, PLATE_T, STEEL, uv="metric")
    P.box(Vector((at.x, at.y, CLEAR / 2)), UP, b, CLEAR, POST, POST, STEEL, uv="metric")


def square(S=3.6):
    P = pp.parts(3)
    outer = corners(4, S / math.sqrt(2))
    inner = corners(4, (S - 2 * BEAM_W) / math.sqrt(2))
    frame(P, outer, inner, CLEAR, TOP)
    h = S / 2 - BEAM_W / 2                                 # posts under the frame's centre line
    for sx in (-1, 1):
        for sy in (-1, 1):
            post(P, Vector((sx * h, sy * h, 0)), Vector((1, 0, 0)))
    span = S / 2 - BEAM_W                                  # slats along X, inside the frame, tops flush
    n = int((2 * span - SLAT_W) // PITCH)
    y0 = -(n - 1) * PITCH / 2
    for k in range(n):
        slat(P, Vector((0, y0 + k * PITCH, TOP - SLAT_D / 2)), Vector((1, 0, 0)), Vector((0, 1, 0)), 2 * span)
    return P


def roof(P, n, R, roof_slot, edge_slot):
    """A pitched roof over the n-sided frame, as the houses' hip roofs: one sloping face per side meeting at a peak,
    the eaves OVER past the frame. Tiles / shingles / metal on top (roof_slot), oak boards underneath, the eave edges in
    the roof's edge strip (edge_slot; houses: core/neighborhood_materials.ROOF_EDGES, UVs as buildings/roof_edge),
    a cap along every hip, steel hip rafters from the frame's corners to a hub under the peak, a steel finial on it."""
    half = math.pi / n
    tn = math.tan(math.radians(ROOF_PITCH))
    apo = R * math.cos(half)
    apo_e = apo + OVER
    z_e = TOP - OVER * tn                                  # the underside meets the frame's outer top edge
    dt = ROOF_T / math.cos(math.radians(ROOF_PITCH))       # the top skin = the underside lifted straight up
    lo = [e + UP * z_e for e in corners(n, apo_e / math.cos(half))]
    hi = [p + UP * dt for p in lo]
    peak = UP * (z_e + apo_e * tn)
    for i in range(n):
        j = (i + 1) % n
        P.poly([hi[i], hi[j], peak + UP * dt], roof_slot)
        P.poly([peak, lo[j], lo[i]], OAK)
        P.poly([lo[i], lo[j], hi[j], hi[i]], edge_slot)
        t = (lo[j] - lo[i]).normalized()
        P.uvs[-1] = [(lo[i].dot(t), 0.0), (lo[j].dot(t), 0.0), (hi[j].dot(t), 1.0), (hi[i].dot(t), 1.0)]
        hip = (peak + UP * dt) - hi[i]                     # hip cap: a ridge of roofing along the hip
        a = hip.normalized()
        b = a.cross(UP).normalized()
        P.box(hi[i] + hip * 0.5 + a.cross(b).normalized() * -0.025, a, b, hip.length, 0.14, 0.05, roof_slot,
              uv="metric")

    def hip_under(r):                                      # the underside's height over a hip, r from the centre
        return z_e + (apo_e - r * math.cos(half)) * tn

    r0 = R * (apo - BEAM_W / 2) / apo                      # rafters: the frame's corner -> the hub
    r1 = HUB_R
    for c in corners(n, 1.0):
        A = c * r0 + UP * (hip_under(r0) - RAFTER_D / 2)
        B = c * r1 + UP * (hip_under(r1) - RAFTER_D / 2)
        a = (B - A).normalized()
        P.box((A + B) / 2, a, c.cross(UP), (B - A).length, RAFTER_W, RAFTER_D, STEEL, uv="metric")
    hub = [(p.x, p.y) for p in corners(n, HUB_R)]
    P.prism(hub, [hip_under(HUB_R) - RAFTER_D - 0.1] * n, [hip_under(HUB_R)] * n, STEEL)
    fin = [(p.x, p.y) for p in corners(n, 0.05)]
    P.prism(fin, [peak.z] * n, [peak.z + dt + 0.3] * n, STEEL)


def polygon(n, roof_slot, edge_slot, R=2.1):
    P = pp.parts(n)
    half = math.pi / n
    apo = R * math.cos(half)                               # centre to the middle of a side
    frame(P, corners(n, R), corners(n, R * (apo - BEAM_W) / apo), CLEAR, TOP)
    for c in corners(n, R * (apo - BEAM_W / 2) / apo):     # the frame's centre line: posts under its corners
        post(P, c, c.normalized())
    roof(P, n, R, roof_slot, edge_slot)
    return P


obs = {"PergolaSquare": pp.to_object(square(), "PergolaSquare", MATS)}
for n, shape in ((5, "Pentagon"), (6, "Hexagon")):
    for key, _label, mat in ROOFS:
        edge = pp.nm.ROOF_EDGES.get(mat, mat)
        mats = MATS + [mat] + ([edge] if edge != mat else [])
        name = f"Pergola{shape}_{key.title()}"
        obs[name] = pp.to_object(polygon(n, 2, 3 if edge != mat else 2), name, mats)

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
