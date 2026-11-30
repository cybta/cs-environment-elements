"""Fern: a clump of fronds (user, 2026-11-30: "create this fern frond, around 40 cm diameter by 20 cm height", after
Desktop/ref/fren frond: a bushy fern, fronds fanning out all round, the outer ones arching down). Nature > Bushes >
Fern (nature/bushes_ui.py).

Each frond is one card of the frond picture (textures/fern/fern_frond_diff.png + _nor.png: the user's texture set cut
out by tools/make_fern_textures.py; alpha clip 0.5), stem at the base, 4 segments along it and a fold down the midrib
(3 vertices across), so it can arch: 16 triangles a frond. A third of them stand up in the middle, the rest fan out
in a ring and arch over towards the ground (Droop). The clump is then fitted to the Diameter and Height exactly.

Wind animation as the grass's (nature/grass.animate): the fronds in 4 groups, each a shape key SwayN that bends its
fronds (more towards the tip) downwind and up or down a little, plus Gust; one looping action, <object>_Sway-loop.
Origin: the middle of the clump, on the ground.
"""

import json
import math
import os
import random

import bpy
from mathutils import Vector

from . import grass

ROWS = 5                      # rows of vertices along a frond (4 segments)
FOLD = 0.1                    # the midrib's fold, x the card's width
ASPECT = 0.5                  # card width / length (the picture is 512 x 1024)
GROUPS = 4
UP = Vector((0, 0, 1))
TEX = os.path.join(os.path.dirname(__file__), "textures", "fern")
MAT = "Nature_FernFrond"


def fronds(n, droop, seed):
    """[(rows of (left, mid, right), length)] in an unscaled clump about 1 m long a frond."""
    rng = random.Random(seed * 11 + 7)
    inner = max(3, round(n * 0.3))
    out = []
    for ring, count in ((0, inner), (1, n - inner)):
        a0 = rng.uniform(0, math.tau)
        for i in range(count):
            a = a0 + i * math.tau / count + rng.uniform(-0.2, 0.2)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            if ring == 0:                                 # upright in the middle
                e0, bend, L = rng.uniform(55, 75), rng.uniform(40, 70), rng.uniform(0.7, 0.85)
            else:                                         # fanning out, arching over
                e0, bend, L = rng.uniform(25, 45), rng.uniform(70, 110), rng.uniform(0.9, 1.1)
            e0, bend = math.radians(e0), math.radians(bend)
            bend *= droop
            roll = math.radians(rng.uniform(-15, 15))
            side = Vector((-d.y, d.x, 0.0)) * math.cos(roll) + UP * math.sin(roll)
            w = L * ASPECT
            p = d * 0.03 + UP * 0.01
            rows = []
            for k in range(ROWS):
                s = k / (ROWS - 1)
                e = e0 - bend * s
                t = d * math.cos(e) + UP * math.sin(e)
                nrm = side.cross(t)
                if nrm.z < 0:
                    nrm = -nrm
                half = side * (w / 2)
                rows.append((p - half, p + nrm * (w * FOLD), p + half))
                p = p + t * (L / (ROWS - 1))
            out.append((rows, L))
    return out


def build_mesh(name, fr, diameter, height):
    """The fronds as one mesh, fitted to diameter x height (tips kept off the ground); UVs: the picture along each
    frond (v 0 at the stem). -> (mesh, [(vertex index per row and column, length) per frond])."""
    pts = [p for rows, _L in fr for row in rows for p in row]
    rmax = max(math.hypot(p.x, p.y) for p in pts)
    zmax = max(p.z for p in pts)
    sxy, sz = (diameter / 2) / rmax, height / zmax
    verts, faces, uvs, index = [], [], [], []
    for rows, L in fr:
        ids = []
        for k, row in enumerate(rows):
            r = []
            for p in row:
                r.append(len(verts))
                verts.append((p.x * sxy, p.y * sxy, max(p.z * sz, 0.004)))
            ids.append(r)
        for k in range(ROWS - 1):
            for c in range(2):
                faces.append((ids[k][c], ids[k][c + 1], ids[k + 1][c + 1], ids[k + 1][c]))
                uvs.append([(c / 2, k / (ROWS - 1)), ((c + 1) / 2, k / (ROWS - 1)),
                            ((c + 1) / 2, (k + 1) / (ROWS - 1)), (c / 2, (k + 1) / (ROWS - 1))])
        index.append((ids, L * sxy))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly, quad in zip(me.polygons, uvs):
        for li, u in zip(poly.loop_indices, quad):
            uv.data[li].uv = u
    me.update()
    return me, index


def material():
    """The frond picture, alpha clipped, with its normal map (grass.cutout_material)."""
    return grass.cutout_material(MAT, os.path.join(TEX, "fern_frond_diff.png"),
                                 os.path.join(TEX, "fern_frond_nor.png"))


def add_keys(ob, index, strength, seed):
    """Basis, Sway1..4 (each bends a quarter of the fronds), Gust (all of them downwind)."""
    rng = random.Random(seed * 17 + 9)
    ob.shape_key_add(name="Basis", from_mix=False)
    order = list(range(len(index)))
    rng.shuffle(order)
    groups = [order[g::GROUPS] for g in range(GROUPS)]

    def bend(kb, f, push):
        ids, _L = index[f]
        for k, row in enumerate(ids):
            w = (k / (ROWS - 1)) ** 2
            for vi in row:
                v = kb.data[vi]
                v.co = Vector(v.co) + push * w

    for g, members in enumerate(groups):
        kb = ob.shape_key_add(name=f"Sway{g + 1}", from_mix=False)
        for f in members:
            L = index[f][1]
            push = (grass.WIND * 0.7 + Vector((0, rng.uniform(-0.4, 0.4), rng.uniform(-0.5, 0.3)))).normalized()
            bend(kb, f, push * (0.3 * L * strength))
    gust = ob.shape_key_add(name="Gust", from_mix=False)
    for f in range(len(index)):
        bend(gust, f, (grass.WIND + Vector((0, 0, -0.2))).normalized() * (0.3 * index[f][1] * strength))


def build(context, g, ob=None, name=None):
    """A new fern at the 3D cursor (in the active collection), or `ob` rebuilt in place -> (object, summary)."""
    fr = fronds(g.fern_fronds, g.fern_droop, g.seed)
    me, index = build_mesh(name or (ob.name if ob else "fern"), fr, g.fern_diameter, g.fern_height)
    me.materials.append(material())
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
    info = f"{len(me.polygons) * 2} triangles, {g.fern_diameter:.2f} m across, {g.fern_height:.2f} m high"
    if g.animate:
        add_keys(ob, index, g.strength, g.seed)
        F = grass.animate(ob, GROUPS, g.loop, g.seed)
        info += f", {GROUPS + 1} shape keys, {F}-frame loop"
    ob[grass.TAG] = "FERN"
    ob[grass.KEY] = json.dumps({k: getattr(g, k) for k in g.bl_rna.properties.keys() if k not in ("rna_type", "name")})
    return ob, info
