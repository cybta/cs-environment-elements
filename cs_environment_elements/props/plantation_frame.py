"""Shared by the plantation builders (greenhouse_build, leanto_build, plantation_beds): the meshes of one build by
what the LODs do with them, timbers in the oak cladding's boards, see-through panels with their normals out, and a
framed glazed door.

Kit.objects() -> [(label, Parts, custom properties)] for props/generated.add_meshes:
  Frame   timber, boards, soil, metal: every part kept at every level (thin posts must not leave a roof floating)
  Panels  polycarbonate / glass: kept, and turned into an opaque far material in the LODs (lod_mat, see lod.py)
  Plants  near only (LOD0 - LOD1)
  Far     the planted beds' stand-in from LOD2 (a green mound per bed)
"""

import math
import random

from mathutils import Vector

from ..buildings import fence_geom as fg
from . import plantation_mats as pm
from .pergola_build import oak_slat

UP = Vector((0, 0, 1))


def new_parts(seed):
    P = fg.Parts(random.Random(seed))
    P.smooth = []
    return P


class Kit:
    def __init__(self, seed=1, panel_lod=pm.POLY_LOD):
        self.frame, self.panels = new_parts(seed), new_parts(seed + 1)
        self.plants, self.far = new_parts(seed + 2), new_parts(seed + 3)
        self.rng = random.Random(seed * 13 + 5)          # boards: which board of the sheet, where along it
        self.prng = random.Random(seed * 7 + 1)          # plants
        self.panel_lod = panel_lod
        self.old_wood = False                            # timbers in the old fences' planks instead of oak
        self.notes = []

    def objects(self):
        out = [("Frame", self.frame, {"lod_keep": True})]
        if self.panels.faces:
            out.append(("Panels", self.panels, {"lod_keep": True, "lod_mat": self.panel_lod}))
        if self.plants.faces:
            props = {"lod_to": 1}
            if {pm.GRASS, pm.LETTUCE, pm.PIC, pm.PIC_DARK, pm.MARIGOLD} & set(self.plants.mats):     # leaf pictures with holes
                props["lod_cutout"] = True
            out.append(("Plants", self.plants, props))
        if self.far.faces:
            out.append(("PlantsFar", self.far, {"lod_from": 2, "lod_keep": True}))
        return out

    # -- timber ------------------------------------------------------------------------
    def beam(self, p0, p1, w, d, side, mat=pm.WOOD):
        """A timber from p0 to p1 (its centre line): `w` across `side` (any direction not along it; squared up to
        it), `d` across both. The grain runs along it, one board of the oak sheet."""
        p0, p1 = Vector(p0), Vector(p1)
        a = p1 - p0
        L = a.length
        if L < 1e-3:
            return
        a /= L
        b = Vector(side)
        b = (b - a * b.dot(a)).normalized()
        if self.old_wood and mat == pm.WOOD:              # one plank strip of the fence sheet, grain along it
            self.frame.box((p0 + p1) / 2, a, b, L, w, d, pm.OLD_WOOD)
            return
        oak_slat(self.frame, self.rng, (p0 + p1) / 2, a, b, L, w, d, mat)

    def box(self, center, a, b, L, W, T, mat):
        """A plain box (metal, hardware) in metre UVs."""
        self.frame.box(Vector(center), Vector(a), Vector(b), L, W, T, mat, uv="metric")

    # -- panels ------------------------------------------------------------------------
    def panel(self, pts, out, mat=pm.POLY):
        """A flat see-through panel (a convex outline), its face toward `out`."""
        face(self.panels, pts, mat, out)

    # -- door ------------------------------------------------------------------------
    def door(self, o, h, out, width, height, mat=pm.POLY, hinge_left=True):
        """A closed framed door: o = the bottom of the opening's left edge (seen from outside), h = unit along the
        wall to the right, out = the wall's outward normal. Oak stiles and rails, two see-through panes, black
        hinges on the hinge side and a handle on the other."""
        o, h, out = Vector(o), Vector(h).normalized(), Vector(out).normalized()
        S, T = 0.065, 0.04

        def at(u, z, n=0.0):
            return o + h * u + UP * z + out * n

        self.beam(at(S / 2, 0), at(S / 2, height), S, T, h)
        self.beam(at(width - S / 2, 0), at(width - S / 2, height), S, T, h)
        rails = ((0.0, 0.14), (height * 0.47 - 0.04, height * 0.47 + 0.04), (height - 0.075, height))
        for z0, z1 in rails:
            self.beam(at(S, (z0 + z1) / 2), at(width - S, (z0 + z1) / 2), z1 - z0, T, UP)
        for (_a, z0), (z1, _b) in zip(rails, rails[1:]):
            self.panel([at(S, z0), at(width - S, z0), at(width - S, z1), at(S, z1)], out, mat)
        u_h, u_k = (0.0, width - S / 2) if hinge_left else (width, S / 2)
        for z in (0.22, height - 0.22):
            self.box(at(u_h, z, T / 2 + 0.004), h, UP, 0.14, 0.05, 0.008, pm.DARK)
        self.box(at(u_k, 1.0, T / 2 + 0.02), UP, h, 0.12, 0.02, 0.02, pm.DARK)   # the handle


def newell(pts):
    n = Vector()
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return n


def face(P, pts, mat, out=None):
    """One face, wound so its normal points along `out` (the LODs' culling keeps a face whose front can be seen)."""
    pts = [Vector(p) for p in pts]
    if out is not None and newell(pts).dot(Vector(out)) < 0:
        pts.reverse()
    P.poly(pts, mat)


def fit(span, most):
    """How many equal bays of at most `most` fill `span` -> (bays, bay length)."""
    n = max(1, math.ceil(span / most - 1e-6))
    return n, span / n
