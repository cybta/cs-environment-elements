"""Grass cards (user, 2026-11-30: "can you add this crosscard to the bushes?"): the cheapest grass, Nature > Bushes >
Grass Cards (nature/bushes_ui.py). A clump is 1-4 flat cards (1 = a single card, 2 = an X, 3 or more = leaning outward
all round), each showing a picture of a whole clump of blades (textures/grass/grass_cards_diff.png, made
by tools/make_grass_cards.py from the grass atlas: cell 0 green, cell 1 with dry blades; alpha clip 0.5). 2 triangles
a card.

Three cards or more don't all cross in the middle (user, same day: grass.blend, cards turned 10 degrees and moved in x
and y, so that "looking at the grass from the top you can still see the grass"): they lean outward all round the clump
by Tilt, each turned about its mid-height and moved off the middle by Off Center (a share of the width: about half of
it outward, the rest along the card, by seed). Their feet stay on the ground.

Clumps: one, or a patch of them scattered over a disc (Radius), each turned and sized at random, all in one mesh
(one draw call). Dry Blades: the share of cards showing the dry picture.

Wind animation as the grass's (nature/grass.animate): each card's top edge sways, its foot stays; the cards in up to 4
groups (the cards of one clump together in a patch), each a shape key SwayN, plus Gust; one looping action.
Origin: the middle, on the ground.
"""

import json
import math
import os
import random

import bpy
from mathutils import Vector

from . import grass

MAT = "Nature_GrassCards"
GROUPS = 4
UP = Vector((0, 0, 1))


def leaning(g):
    return g.cc_cards >= 3 and (g.cc_tilt > 0.0 or g.cc_offset > 0.0)


def lean_angle(k, n):
    """Which way card k of n faces, all round the clump. An even count would stand in parallel pairs, so half of
    them are turned one way and half the other."""
    a = k * math.tau / n
    if n % 2 == 0:
        a += math.radians(15.0) * (1 if k < n // 2 else -1)
    return a


def cards(g):
    """[(clump index, base left, base right, top right, top left, cell)] for every card."""
    rng = random.Random(g.seed * 19 + 3)
    rng_lean = random.Random(g.seed * 29 + 11)          # its own: the clumps stay put whatever the tilt
    lean = leaning(g)
    out = []
    for c in range(g.cc_count):
        if g.cc_count == 1:
            at, s = Vector(), 1.0
        else:
            a, r = rng.uniform(0, math.tau), g.cc_radius * math.sqrt(rng.random())
            at, s = Vector((r * math.cos(a), r * math.sin(a), 0.0)), rng.uniform(0.75, 1.15)
        rot = rng.uniform(0, math.pi)
        for k in range(g.cc_cards):
            a = rot + (lean_angle(k, g.cc_cards) if lean else k * math.pi / g.cc_cards)
            d = Vector((math.cos(a), math.sin(a), 0.0)) * (g.cc_width * s / 2)
            top = UP * (g.cc_height * s)
            cell = 1 if rng.random() < g.dry else 0
            foot = at
            if lean:
                out_dir = Vector((-math.sin(a), math.cos(a), 0.0))
                w, h = g.cc_width * s, g.cc_height * s
                top = (UP * math.cos(g.cc_tilt) + out_dir * math.sin(g.cc_tilt)) * h
                mid = out_dir * (w * g.cc_offset * rng_lean.uniform(0.35, 0.65))
                slide = d.normalized() * (w * g.cc_offset * rng_lean.uniform(-0.6, 0.6))
                foot = at + mid + slide - out_dir * (h / 2 * math.sin(g.cc_tilt))
            out.append((c, foot - d, foot + d, foot + d + top, foot - d + top, cell))
    return out


def build_mesh(name, cs):
    verts, faces, uvs = [], [], []
    for _c, a, b, c, d, cell in cs:
        i = len(verts)
        verts += [a, b, c, d]
        faces.append((i, i + 1, i + 2, i + 3))
        u0, u1 = cell * 0.5 + 0.002, cell * 0.5 + 0.498              # inside the cell: no bleed from the next
        uvs.append([(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly, quad in zip(me.polygons, uvs):
        for li, u in zip(poly.loop_indices, quad):
            uv.data[li].uv = u
    me.update()
    return me


def add_keys(ob, cs, g):
    """Basis, Sway1..n (each moves the top edges of its group's cards), Gust (every card downwind). -> groups.
    A leaning card sways partly the way it leans, and the gust moves it less the more it leans upwind: straight
    downwind would stand it upright again, edge-on from above."""
    rng = random.Random(g.seed * 23 + 7)
    ob.shape_key_add(name="Basis", from_mix=False)
    clumps = g.cc_count > 1
    units = list(range(g.cc_count if clumps else len(cs)))       # a clump sways as one; a lone clump card by card
    rng.shuffle(units)
    n = min(GROUPS, len(units))
    group_of = {u: i % n for i, u in enumerate(units)}

    def move(kb, ci, push):
        H = (cs[ci][3] - cs[ci][2]).length
        up = cs[ci][3] - cs[ci][2]
        by = (up + push).normalized() * H - up                     # keep its length: the top dips a little
        for vi in (4 * ci + 2, 4 * ci + 3):
            v = kb.data[vi]
            v.co = Vector(v.co) + by

    def lean_of(card):
        """The unit way a card leans, or zero for an upright one."""
        up = card[3] - card[2]
        flat = Vector((up.x, up.y, 0.0))
        return flat.normalized() if flat.length > 1e-5 else Vector((0.0, 0.0, 0.0))

    keys = [ob.shape_key_add(name=f"Sway{i + 1}", from_mix=False) for i in range(n)]
    pushes = {u: (grass.WIND * 0.7 + Vector((0, rng.uniform(-0.5, 0.5), 0))).normalized() for u in units}
    for ci, card in enumerate(cs):
        u = card[0] if clumps else ci
        H = (card[3] - card[2]).length
        ln = lean_of(card)
        push = pushes[u] * 0.4 + ln * 0.6 if ln.length else pushes[u]
        move(keys[group_of[u]], ci, push * (0.25 * H * g.strength))
    gust = ob.shape_key_add(name="Gust", from_mix=False)
    for ci, card in enumerate(cs):
        hold = 1.0 - 0.6 * max(0.0, -lean_of(card).dot(grass.WIND))
        move(gust, ci, grass.WIND * (0.35 * (card[3] - card[2]).length * g.strength * hold))
    return n


def build(context, g, ob=None, name=None):
    """A new clump or patch at the 3D cursor (in the active collection), or `ob` rebuilt in place -> (object, info)."""
    cs = cards(g)
    me = build_mesh(name or (ob.name if ob else "grass-cards"), cs)
    me.materials.append(grass.cutout_material(MAT, os.path.join(grass.TEX, "grass_cards_diff.png")))
    if ob is None:
        ob = bpy.data.objects.new(name, me)
        context.collection.objects.link(ob)
        ob.location = context.scene.cursor.location
    else:
        keys = ob.data.shape_keys
        old_action = keys.animation_data.action if keys and keys.animation_data else None
        old_me = ob.data
        ob.data = me
        if old_me.users == 0:
            bpy.data.meshes.remove(old_me)
        if old_action is not None and old_action.users == 0:
            bpy.data.actions.remove(old_action)
        if name and name != ob.name:
            ob.name = me.name = name
    clumps = f"{g.cc_count} clumps" if g.cc_count > 1 else "1 clump"
    info = f"{clumps} of {g.cc_cards} cards, {len(me.polygons) * 2} triangles"
    if g.animate:
        n = add_keys(ob, cs, g)
        F = grass.animate(ob, n, g.loop, g.seed)
        info += f", {n + 1} shape keys, {F}-frame loop"
    ob[grass.TAG] = "CARDS"
    ob[grass.KEY] = json.dumps({k: getattr(g, k) for k in g.bl_rna.properties.keys() if k not in ("rna_type", "name")})
    return ob, info
