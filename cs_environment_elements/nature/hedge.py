"""Hedge, built to size (user, 2026-11-30: "a chamfered box inside of a chamfered box on all edges and add some posters
sticking out on some of the places", from their hedge.png): Nature > Bushes > Hedge (nature/bushes_ui.py draws draw()).

  Outer   a chamfered box in the leaf picture, cut out: its gaps are holes
  Lining  the outer box turned inside out, 2 mm in, in darker leaves without holes, seen only from inside (backface
          culled): what shows through the gaps. (The smaller box that stood inside was removed, user, 2026-11-30.)
  Cards   sprigs of whole leaves standing out of the surface and of its edges, in patches (Cards), 2 triangles each; the
          top has more of them, standing up straighter (Cards on Top; user, 2026-11-30)
  Far     LOD2-3: one box with the gaps painted in; LOD2 keeps a few of the top's cards (FAR_CARDS_PER_M)

Every vertex of a box belongs to one of its six big faces and takes that face's normal, so the chamfers shade round and
the big faces flat; the cards are lit mostly like the face they stand on. The leaves run on over the top and the front
corners without a seam. Textures: tools/make_hedge_textures.py.

A hedge is a root empty named hedge-<n> (origin on the ground in the middle, length along X) in its own collection
under "Props", with LODs.
"""

import math
import os
import random

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, PropertyGroup
from mathutils import Vector, noise

from . import grass

TAG, KEY = "hedge_gen", "hedge_settings"
TEX = os.path.join(os.path.dirname(__file__), "textures", "hedge")
OUTER, SPRIGS, INNER, FAR = range(4)
CARDS_PER_M2 = 20.0
CARDS_PER_M = 7.0             # along the top and upright edges
TOP_SKIP = 7                  # every 7th of the top's cards is left out (user, 2026-11-30: 10-20 % fewer)
FAR_CARDS_PER_M = 10.0        # top cards still there at LOD2, per metre of hedge
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# label, length, width, height, chamfer
SIZES = (("Low", 1.5, 0.35, 0.4, 0.05), ("Garden", 2.0, 0.5, 1.0, 0.08), ("Tall", 2.0, 0.6, 1.8, 0.1),
         ("Cube", 0.8, 0.8, 0.8, 0.08))


class HEDGE_Settings(PropertyGroup):
    length: FloatProperty(name="Length (m)", default=2.0, min=0.2, max=30.0, step=10, precision=2)
    width: FloatProperty(name="Width (m)", default=0.5, min=0.15, max=4.0, step=5, precision=2)
    height: FloatProperty(name="Height (m)", default=1.0, min=0.15, max=5.0, step=5, precision=2)
    chamfer: FloatProperty(name="Chamfer (m)", default=0.08, min=0.005, max=0.6, step=1, precision=3,
                           description="Of every edge")
    leaf: FloatProperty(name="Leaf Size (cm)", default=7.0, min=2.0, max=20.0, step=50, precision=1,
                        description="A leaf's length; the picture and the cards follow it")
    cards: FloatProperty(name="Cards", default=1.0, min=0.0, max=4.0, step=10, precision=2,
                         description="How many leaf sprigs stand out of the surface (0 = none, only the boxes)")
    top: FloatProperty(name="Cards on Top", default=3.0, min=0.0, max=8.0, step=25, precision=2,
                       description="How many times as many stand on the top and its edges as elsewhere (0 = a bare top)")
    card_size: FloatProperty(name="Card Size", default=1.0, min=0.4, max=3.0, step=10, precision=2)
    stick: FloatProperty(name="Stick Out", default=1.0, min=0.0, max=2.0, step=10, precision=2,
                         description="How steeply the cards stand out (0 = lying on the surface)")
    ends: BoolProperty(name="Cards on the Ends", default=True,
                       description="Off for a hedge that goes on into another one at its ends")
    seed: IntProperty(name="Seed", default=1, min=1, description="Where the cards stand, how the leaves lie")


KEYS = list(HEDGE_Settings.__annotations__)


def _settings(context):
    return context.scene.cs_hedge


def selected_hedge(context):
    from ..props import generated as gen
    return gen.selected(context, TAG)


# --------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------

def _solid(name, tint):
    """The leaves with the gaps painted in, times `tint`: opaque."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    from ..core import neighborhood_materials as nm
    mat, nt, bsdf = nm._new(name, (0.05, 0.13, 0.03), 0.7)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX, "hedge_solid_diff.jpg"), check_existing=True)
    tex.location = (-500, 200)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.location = (-150, 200)
    nm._sock(mix.inputs, "Factor_Float").default_value = 1.0
    nm._sock(mix.inputs, "B_Color").default_value = (*tint, 1.0)
    nt.links.new(tex.outputs["Color"], nm._sock(mix.inputs, "A_Color"))
    nt.links.new(nm._sock(mix.outputs, "Result_Color"), bsdf.inputs["Base Color"])
    mat.use_backface_culling = True                      # one-sided (the lining is only seen from inside)
    return mat


def inner_material():
    """The lining's leaves: dark, without holes (also inside the planters' clipped greens)."""
    return _solid("Nature_HedgeInner", (0.42, 0.46, 0.4))


def far_material():
    """The whole hedge from LOD2 (and the planters' clipped greens)."""
    return _solid("Nature_HedgeFar", (1.0, 1.0, 1.0))


def materials():
    """[outer, sprigs, inner, far]"""
    cut = grass.cutout_material
    return [cut("Nature_HedgeLeaves", os.path.join(TEX, "hedge_leaves_diff.png"),
                os.path.join(TEX, "hedge_leaves_nor.png"), 0.55),
            cut("Nature_HedgeSprigs", os.path.join(TEX, "hedge_sprigs_diff.png"), None, 0.55),
            inner_material(), far_material()]


def tile(g):
    """Metres of one picture tile: the leaves in it are about a tenth of its width."""
    return g.leaf / 100.0 * 10.0


# --------------------------------------------------------------------------
# Geometry
# --------------------------------------------------------------------------

def parts(seed):
    from ..buildings import fence_geom as fg
    P = fg.Parts(random.Random(seed))
    P.smooth, P.nors = [], []
    return P


def _face(P, pts, uvs, nors, mat):
    """One face turned to face along its normals' sum."""
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
    if n.dot(sum(nors, Vector())) < 0:
        pts, uvs, nors = pts[::-1], uvs[::-1], nors[::-1]
    b = len(P.verts)
    P.verts += [tuple(p) for p in pts]
    P.smooth.append(len(P.faces))
    P.faces.append(list(range(b, b + len(pts))))
    P.uvs.append(list(uvs))
    P.mats.append(mat)
    P.nors.append(list(nors))


class Box:
    """A box with all its edges chamfered: 6 faces, 12 edges, 8 corners (44 triangles). z0: its underside."""

    def __init__(self, L, W, H, c, z0=0.0):
        self.h = Vector((L / 2, W / 2, H / 2))
        self.c = min(c, 0.45 * min(L, W, H))
        self.mid = Vector((0, 0, z0 + H / 2))

    def corner(self, axis, s):
        """The corner with signs s = (sx, sy, sz) of the big face across `axis`."""
        return self.mid + Vector([s[k] * (self.h[k] - (0.0 if k == axis else self.c)) for k in range(3)])

    def uv(self, axis, sign, p):
        """Metres on the leaf picture. The front is x, z; the top and the ends go on from it over the chamfer."""
        q, h, c = p - self.mid, self.h, self.c
        r = c * math.sqrt(2)
        if axis == 1:
            return (q.x if sign < 0 else -q.x), q.z
        if axis == 2:
            return q.x, sign * (h.z - c + r + (q.y + h.y - c))
        return sign * (h.x - c + r + (q.y + h.y - c)), q.z

    def step(self, axis, sign, other, osign):
        """Which way (in UV) the face across `axis` goes on over its chamfer toward the face across `other`."""
        if axis == 1:
            return (osign if sign < 0 else -osign, 0) if other == 0 else (0, osign)
        return (osign, 0)                                     # the top or bottom, toward an end

    def build(self, P, mat, scale, off, inside=False):
        """inside: turned inside out (faces and normals toward the middle)."""
        def put(pts, uvs, nors):
            if inside:
                nors = [-n for n in nors]
            _face(P, pts, [(u / scale + off[0], v / scale + off[1]) for u, v in uvs], nors, mat)

        def nor(axis, sign):
            return Vector([sign if k == axis else 0.0 for k in range(3)])

        r = self.c * math.sqrt(2)
        for a in range(3):
            b, d = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                ring = []
                for sb, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sg = [0, 0, 0]
                    sg[a], sg[b], sg[d] = s, sb, sd
                    ring.append(self.corner(a, sg))
                put(ring, [self.uv(a, s, p) for p in ring], [nor(a, s)] * 4)
        for a, b in ((1, 2), (1, 0), (2, 0)):                  # the edges: each goes on from its first face
            d = 3 - a - b
            for sa in (-1, 1):
                for sb in (-1, 1):
                    sg = [[0, 0, 0], [0, 0, 0]]
                    for k, sd in enumerate((-1, 1)):
                        sg[k][a], sg[k][b], sg[k][d] = sa, sb, sd
                    pts = [self.corner(a, sg[0]), self.corner(a, sg[1]), self.corner(b, sg[1]), self.corner(b, sg[0])]
                    uv0, uv1 = self.uv(a, sa, pts[0]), self.uv(a, sa, pts[1])
                    st = self.step(a, sa, b, sb)
                    ext = [(u + st[0] * r, v + st[1] * r) for u, v in (uv1, uv0)]
                    put(pts, [uv0, uv1] + ext, [nor(a, sa)] * 2 + [nor(b, sb)] * 2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    s = (sx, sy, sz)
                    pts = [self.corner(1, s), self.corner(0, s), self.corner(2, s)]
                    u, v = self.uv(1, sy, pts[0])
                    e, t = self.step(1, sy, 0, sx), self.step(1, sy, 2, sz)
                    put(pts, [(u, v), (u + e[0] * r, v), (u, v + t[1] * r)], [nor(1, sy), nor(0, sx), nor(2, sz)])


def card(P, rng, p, n, L, stick, mat, tilts=(22, 62)):
    """A sprig standing on the surface at p (normal n): stem inside, growing up (any way on top), its tip out; how
    steeply (degrees off the surface) within `tilts`."""
    if abs(n.z) > 0.7:                                        # on top: any way round
        a = rng.uniform(0, math.tau)
        up = Vector((math.cos(a), math.sin(a), 0.0))
    else:                                                     # on a side: mostly upward
        a = rng.gauss(0.0, 0.75)
        up = (Z * math.cos(a) + n.cross(Z) * math.sin(a))
    up = (up - n * up.dot(n)).normalized()
    tilt = min(math.radians(rng.uniform(*tilts)) * stick, math.radians(85))
    d = up * math.cos(tilt) + n * math.sin(tilt)
    out = n * math.cos(tilt) - up * math.sin(tilt)            # the card's face
    side = d.cross(out).normalized()
    roll = rng.uniform(-0.45, 0.45)
    side, out = side * math.cos(roll) + out * math.sin(roll), out * math.cos(roll) - side * math.sin(roll)
    w = side * (L * 0.76 / 2)                                 # the sprigs take the middle 76 % of their cell
    foot = p - d * (L * 0.28) - n * 0.01
    bend = -out * (L * rng.uniform(0.02, 0.08)) if rng.random() < 0.7 else Vector()
    tip = foot + d * L + bend
    cell = rng.randrange(4)
    u0, v0 = (cell % 2) * 0.5, (1 - cell // 2) * 0.5
    ua, ub = u0 + 0.06, u0 + 0.44
    if rng.random() < 0.5:
        ua, ub = ub, ua
    va, vb = v0 + 0.004, v0 + 0.496
    nor = (n * 0.75 + out * 0.25 + Z * 0.15).normalized()
    if min(tip.z, (foot + d * (L * 0.55)).z) < 0.03:
        return
    _face(P, [foot - w, foot + w, tip + w, tip - w], [(ua, va), (ub, va), (ub, vb), (ua, vb)], [nor] * 4, mat)


def add_cards(P, Q, g, far=None):
    """Cards over the front, back, ends and top, in patches; half of them into Q (LOD0 only). A few of the top's that
    P has too go into `far` (LOD2)."""
    tops, spare = [], parts(0)

    def place(dst, on_top, *args):
        """A card into dst; on the top, every TOP_SKIP-th nowhere (drawn all the same: the others stay put)."""
        if on_top:
            place.n += 1
            if place.n % TOP_SKIP == 0:
                dst = spare
        card(dst, *args)
        if on_top and dst is P:
            tops.append(len(P.faces) - 1)
    place.n = 0

    rng = random.Random(g.seed * 17 + 3)
    box = Box(g.length, g.width, g.height, g.chamfer)
    h, c = box.h, box.c
    L0 = g.leaf / 100.0 * 3.1 * g.card_size
    shift = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))
    faces = [(-Y, X, Z), (Y, X, Z), (Z, X, Y)] + ([(-X, Y, Z), (X, Y, Z)] if g.ends else [])
    rng_top = random.Random(g.seed * 23 + 9)                  # its own: the sides stay as they are
    sides = rng
    for n, a, b in faces:
        on_top = n.z > 0.5
        rng, bare, tilts = (rng_top, -0.22, (38, 78)) if on_top else (sides, -0.06, (22, 62))
        hn = abs(n.x) * h.x + abs(n.y) * h.y + abs(n.z) * h.z
        ha, hb = abs(a.dot(h)) - 0.3 * c, abs(b.dot(h)) - 0.3 * c      # a little onto the chamfers
        want = 4 * ha * hb * CARDS_PER_M2 * g.cards * (g.top if on_top else 1.0) / (g.card_size ** 1.5 * (g.leaf / 7.0) ** 1.5)
        tries = int(want * 1.8) + (1 if rng.random() < (want * 1.8) % 1 else 0)
        for k in range(tries):
            p = a * (ha * (2 * ((k + 0.5) / tries) - 1)) + b * (hb * (2 * ((k * 0.6180339887 + 0.37 * g.seed) % 1.0) - 1))
            p += a * rng.uniform(-0.04, 0.04) + b * rng.uniform(-0.04, 0.04)
            over = max(abs(p.dot(a)) - (abs(a.dot(h)) - c), abs(p.dot(b)) - (abs(b.dot(h)) - c), 0.0)
            at = box.mid + p + n * (hn - min(over, c))
            if noise.noise(at * 2.3 + shift) + rng.uniform(-0.25, 0.25) < bare:       # bare stretches between
                continue
            place(Q if rng.random() < 0.5 else P, on_top, rng, at, n, L0 * rng.uniform(0.75, 1.2), g.stick, SPRIGS, tilts)
    edges = [(a, b, 1) for a, b in ((-Y, X), (Y, X))] +         ([(a, b, 1) for a, b in ((-X, Y), (X, Y))] + [(a, b, 0) for a, b in ((-X, -Y), (X, -Y), (-X, Y), (X, Y))]
         if g.ends else [])
    for a, b, top in edges:                                  # sprigs on the top edges and the upright ones
        n = ((a + Z) if top else (a + b)).normalized()
        rng, bare, tilts = (rng_top, -0.25, (30, 72)) if top else (sides, -0.1, (22, 62))
        along = b if top else Z
        half = abs(along.dot(h)) - c
        want = 2 * half * CARDS_PER_M * g.cards * (min(g.top, 0.5 + g.top / 2) if top else 1.0) / (
            g.card_size * g.leaf / 7.0)
        tries = int(want) + (1 if rng.random() < want % 1 else 0)
        for k in range(tries):
            p = along * (half * (2 * (k + rng.uniform(0.1, 0.9)) / tries - 1))
            second = Z if top else b
            at = box.mid + p + a * (abs(a.dot(h)) - c / 2) + second * (abs(second.dot(h)) - c / 2)
            if noise.noise(at * 2.3 + shift) + rng.uniform(-0.3, 0.3) < bare:
                continue
            place(Q if rng.random() < 0.4 else P, bool(top), rng, at, n, L0 * rng.uniform(0.8, 1.2), g.stick, SPRIGS, tilts)
    if far is None or not tops:
        return
    n = min(len(tops), max(4, round(FAR_CARDS_PER_M * g.length)))
    tall = {fi: max(P.verts[i][2] for i in P.faces[fi]) for fi in tops}
    bins = {}                                                # the tallest in each stretch of the length, then the
    for fi in tops:                                          # tallest of the rest for the stretches without one
        x = sum(P.verts[i][0] for i in P.faces[fi]) / 4
        bins.setdefault(min(n - 1, max(0, int((x / g.length + 0.5) * n))), []).append(fi)
    keep = [max(b, key=tall.get) for b in bins.values()]
    keep += sorted(set(tops) - set(keep), key=lambda fi: (-tall[fi], fi))[:n - len(keep)]
    for fi in keep:
        _face(far, [Vector(P.verts[i]) for i in P.faces[fi]], P.uvs[fi], P.nors[fi], P.mats[fi])


def _normals(ob, nors):
    ob.data.normals_split_custom_set([tuple(n) for f in nors for n in f])


def build(context, g, name=None, root=None):
    from ..buildings import lod
    from ..props import generated as gen
    rng = random.Random(g.seed * 5 + 1)
    scale = tile(g)
    off = (rng.random(), rng.random())
    outer, lining, near, far_cards, far, far_top = (parts(k) for k in range(6))
    Box(g.length, g.width, g.height, g.chamfer).build(outer, OUTER, scale, off)
    c = Box(g.length, g.width, g.height, g.chamfer).c
    Box(g.length - 0.004, g.width - 0.004, g.height - 0.004, c, 0.002).build(
        lining, INNER, scale, (off[0] + 0.61, off[1] + 0.29), inside=True)
    Box(g.length, g.width, g.height, g.chamfer).build(far, FAR, scale, off)
    if g.cards > 0:
        add_cards(far_cards, near, g, far_top)
    keep = {"lod_keep": True, "lod_normals": True}
    objects = [("Outer", outer, {**keep, "lod_to": 1, "lod_cutout": True}),
               ("Lining", lining, {**keep, "lod_to": 1, "lod_cutout": True})]
    if far_cards.faces:
        objects.append(("Cards", far_cards, {**keep, "lod_to": 1, "lod_cutout": True}))
    if near.faces:
        objects.append(("CardsNear", near, {"lod_to": 0}))
    objects.append(("Far", far, {**keep, "lod_from": 2}))
    if far_top.faces:
        objects.append(("CardsFar", far_top, {**keep, "lod_from": 2, "lod_to": 2, "lod_cutout": True}))
    root = gen.root_for(context, name, root)
    gen.add_meshes(root, objects, materials())
    for label, P, _p in objects:
        ob = next(o for o in root.children_recursive if o.name == f"{root.name}_{label}")
        _normals(ob, P.nors)
        lod._drop_unused_materials(ob.data)
    gen.store(root, TAG, KEY, g, KEYS)
    tris = sum(len(f) - 2 for _l, P, pr in objects if not pr.get("lod_from") for f in P.faces)
    cards = len(near.faces) + len(far_cards.faces)
    return root, f"{g.length:.2f} x {g.width:.2f} x {g.height:.2f} m, {cards} cards, {tris:,} triangles"


# --------------------------------------------------------------------------
# Operators, panel
# --------------------------------------------------------------------------

class HEDGE_OT_generate(Operator):
    bl_idname = "hedge_gen.generate"
    bl_label = "Generate Hedge"
    bl_description = "Build a new hedge at the 3D cursor, named hedge-<n>"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from ..core import naming
        from ..props import generated as gen
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        root, info = build(context, _settings(context), name=naming.next_name("hedge"))
        return gen.finish(self, context, root, info)


class HEDGE_OT_rebuild(Operator):
    bl_idname = "hedge_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected hedge with the settings shown, where it stands"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_hedge(context) is not None

    def execute(self, context):
        from ..props import generated as gen
        root, info = build(context, _settings(context), root=selected_hedge(context))
        return gen.finish(self, context, root, info)


class HEDGE_OT_load(Operator):
    bl_idname = "hedge_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected hedge's settings back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_hedge(context) is not None

    def execute(self, context):
        from ..props import generated as gen
        gen.load(selected_hedge(context), KEY, _settings(context), KEYS)
        return {"FINISHED"}


class HEDGE_OT_curve(Operator):
    bl_idname = "hedge_gen.curve"
    bl_label = "Hedge Along Curve"
    bl_description = "Build the hedge along the selected curve, in straight pieces (Piece) that run into each other"
    bl_options = {"REGISTER", "UNDO"}

    piece: FloatProperty(name="Piece (m)", default=1.4, min=0.5, max=10.0)

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == "CURVE" and context.mode == "OBJECT"

    def execute(self, context):
        from ..buildings import lod_ui
        from ..core import naming
        from . import flower_bed
        g, pts = _settings(context), None
        pts, closed = flower_bed.curve_points(context, context.active_object, self.piece)
        pts = pts + pts[:1] if closed else pts
        keep = g.length, g.ends, g.seed
        n = 0
        for a, b in zip(pts, pts[1:]):
            d = Vector((b.x - a.x, b.y - a.y, 0.0))
            if d.length < 0.2:
                continue
            g.length, g.ends, g.seed = d.length + 0.12, False, keep[2] + n
            root, _info = build(context, g, name=naming.next_name("hedge"))
            root.location, root.rotation_euler.z = (a + b) / 2, math.atan2(d.y, d.x)
            lod_ui.after_build(context, root)
            n += 1
        g.length, g.ends, g.seed = keep
        self.report({"INFO"}, f"{n} hedge pieces")
        return {"FINISHED"}


class HEDGE_OT_size(Operator):
    bl_idname = "hedge_gen.size"
    bl_label = "Size"
    bl_description = "A usual hedge size"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty()

    def execute(self, context):
        g = _settings(context)
        _label, g.length, g.width, g.height, g.chamfer = SIZES[self.index]
        return {"FINISHED"}


def draw(layout, context):
    """The Hedge type's panel (drawn by Nature > Bushes)."""
    from ..props import generated as gen
    g = _settings(context)
    row = layout.row(align=True)
    for i, s in enumerate(SIZES):
        row.operator("hedge_gen.size", text=s[0]).index = i
    c = layout.column(align=True)
    for k in ("length", "width", "height", "chamfer"):
        c.prop(g, k)
    layout.prop(g, "leaf")
    c = layout.column(align=True)
    c.prop(g, "cards")
    sub = c.column(align=True)
    sub.enabled = g.cards > 0
    for k in ("top", "card_size", "stick", "ends"):
        sub.prop(g, k)
    layout.prop(g, "seed")
    big = layout.row()
    big.scale_y = 1.5
    big.operator("hedge_gen.generate", icon="ADD")
    layout.operator("hedge_gen.curve", icon="CURVE_DATA")
    root = selected_hedge(context)
    if root is not None:
        row = layout.row(align=True)
        row.operator("hedge_gen.rebuild", icon="FILE_REFRESH")
        row.operator("hedge_gen.load", icon="IMPORT")
    gen.draw_lods(layout, context, root)


classes = (HEDGE_Settings, HEDGE_OT_generate, HEDGE_OT_rebuild, HEDGE_OT_load, HEDGE_OT_curve, HEDGE_OT_size)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_hedge = PointerProperty(type=HEDGE_Settings)


def unregister():
    del bpy.types.Scene.cs_hedge
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
