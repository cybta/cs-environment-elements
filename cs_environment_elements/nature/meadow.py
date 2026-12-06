"""Meadow plants (user, 2026-12-06: Poly Haven's grass_medium_02, shrub_03 and moss_01, "can we use them in the plugin
nature grass?"): Nature > Bushes > Meadow (nature/bushes_ui.py). Real scanned-looking plants, CC0 from polyhaven.com,
taken apart by tools/make_meadow_assets.py into single pieces (assets/meadow.blend, sizes in assets/meadow.json) and
their pictures (textures/meadow: colour with the alpha cut-out in it, OpenGL normal map; alpha clip 0.5).

  Grass   5 tufts, 12-40 cm (a..e); light: 210-750 triangles, High Detail: Poly Haven's 710-2500
  Shrub   4 slim meadow plants with seed spikes, 25-40 cm; light: their LOD1 1.2-1.7K, High Detail: LOD0 1.8-2.4K
  Moss    12 tiny strands (1-4 cm), scattered thickly over a disc to make a moss patch; 2-8 triangles each light

One piece, or a patch of them over Radius (each turned and sized at random), all one mesh, one draw call; a grass
tuft now and then shows the dry picture (Dry Blades). Light is the default; High Detail keeps Poly Haven's meshes.
Wind animation as the grass's (nature/grass.animate): up to 4 groups SwayN (a patch's clumps; a lone plant by the
side its leaves are on) + Gust, each vertex moved by its height squared (it bends, the base stays). Moss doesn't sway.
Origin: the middle, on the ground.
"""

import json
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import grass

DIR = os.path.dirname(__file__)
BLEND = os.path.join(DIR, "assets", "meadow.blend")
TEX = os.path.join(DIR, "textures", "meadow")
GROUPS = 4
PLANTS = {"GRASS": ("grass", "abcde"), "SHRUB": ("shrub", "abcd"), "MOSS": ("moss", "abcdefghijkl")}
MATS = {"GRASS": ("Nature_MeadowGrass", "grass_diff.png", "grass_nor.png", 0.7),
        "SHRUB": ("Nature_MeadowShrub", "shrub_diff.png", "shrub_nor.png", 0.6),
        "MOSS": ("Nature_MeadowMoss", "moss_diff.png", "moss_nor.png", 0.8)}
DRY = ("Nature_MeadowGrassDry", "grass_dry_diff.png", "grass_nor.png", 0.75)
_INFO = None
_MESHES = {}


def info():
    """{piece name: {tris, height, width}} for every piece in meadow.blend."""
    global _INFO
    if _INFO is None:
        with open(os.path.join(DIR, "assets", "meadow.json")) as f:
            _INFO = json.load(f)
    return _INFO


def piece_name(plant, letter, high):
    return f"meadow_{PLANTS[plant][0]}_{letter}" + ("_hd" if high else "")


def source(name):
    """The piece's mesh, appended from meadow.blend on first use (all of them at once)."""
    me = _MESHES.get(name)
    try:
        if me is not None and me.name:
            return me
    except ReferenceError:            # removed, or a new file loaded
        pass
    with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
        names = [n for n in src.meshes if n.startswith("meadow_")]
        dst.meshes = list(names)
    for n, m in zip(names, dst.meshes):
        if m is not None:
            m.use_fake_user = False
            m["cs_meadow_src"] = n
            _MESHES[n] = m
    return _MESHES[name]


def material(spec):
    name, diff, nor, rough = spec
    return grass.cutout_material(name, os.path.join(TEX, diff), os.path.join(TEX, nor), rough)


def letters(g):
    """The pieces to pick from: all (Mixed, and always for moss) or the one Variant (the shrub has no E: its D)."""
    allowed = PLANTS[g.mp_plant][1]
    if g.mp_variant == "MIX" or g.mp_plant == "MOSS":
        return allowed
    v = g.mp_variant.lower()
    return v if v in allowed else allowed[-1]


def placements(g):
    """[(piece name, x, y, rotation 3x3, scale, dry)] for every piece of the clump or patch. Moss strands also
    lean up to 35 degrees any way, as moss grows (upright they stand like rows of tiny ferns)."""
    rng = random.Random(g.seed * 41 + 9)
    high = g.mp_detail == "HIGH"
    pick = letters(g)
    moss = g.mp_plant == "MOSS"
    n = g.mp_strands if moss else g.mp_count
    out = []
    for _ in range(n):
        if n == 1:
            x = y = 0.0
            s = g.mp_size
        else:
            a, r = rng.uniform(0, math.tau), g.mp_radius * math.sqrt(rng.random())
            x, y = r * math.cos(a), r * math.sin(a)
            s = g.mp_size * rng.uniform(0.75, 1.25 if moss else 1.15)
        dry = g.mp_plant == "GRASS" and rng.random() < g.dry
        rot = Matrix.Rotation(rng.uniform(0, math.tau), 3, "Z")
        if moss:
            axis = Vector((math.cos(a := rng.uniform(0, math.tau)), math.sin(a), 0.0))
            rot = Matrix.Rotation(math.radians(rng.uniform(0.0, 35.0)), 3, axis) @ rot
        out.append((piece_name(g.mp_plant, rng.choice(pick), high), x, y, np.array(rot, np.float32), s, dry))
    return out


def build_mesh(name, places):
    """All the pieces in one mesh (numpy: a moss patch is thousands). -> (mesh, piece index per vertex)."""
    cos, loops, uvs, mats, owner = [], [], [], [], []
    base = 0
    for k, (pn, x, y, rot, s, dry) in enumerate(places):
        src = source(pn)
        nv, nl = len(src.vertices), len(src.loops)
        co = np.empty(nv * 3, np.float32)
        src.vertices.foreach_get("co", co)
        co = (co.reshape(-1, 3) * s) @ rot.T + np.array([x, y, 0.0], np.float32)
        lv = np.empty(nl, np.int32)
        src.loops.foreach_get("vertex_index", lv)
        uv = np.zeros(nl * 2, np.float32)
        if src.uv_layers:
            src.uv_layers[0].data.foreach_get("uv", uv)
        cos.append(co)
        loops.append(lv + base)
        uvs.append(uv)
        mats.append(np.full(len(src.polygons), 1 if dry else 0, np.int32))
        owner.append(np.full(nv, k, np.int32))
        base += nv
    co, lv, uv, mi = np.concatenate(cos), np.concatenate(loops), np.concatenate(uvs), np.concatenate(mats)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(len(lv))
    me.loops.foreach_set("vertex_index", lv)
    me.polygons.add(len(mi))
    me.polygons.foreach_set("loop_start", np.arange(0, len(lv), 3, dtype=np.int32))   # all triangles
    me.polygons.foreach_set("material_index", mi)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv)
    me.update()
    me.validate()
    me.shade_smooth()
    return me, np.concatenate(owner)


def add_keys(ob, places, owner, g):
    """Basis, Sway1..n, Gust -> n. A vertex moves by (its height / its plant's height)^2: the base stays, the top
    swings furthest; a patch sways clump by clump, a lone plant by the side of it each vertex is on."""
    rng = random.Random(g.seed * 23 + 7)
    me = ob.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    heights = np.array([info()[p[0]]["height"] * p[4] for p in places], np.float32)
    H = heights[owner]
    w = np.clip(co[:, 2] / np.maximum(H, 1e-4), 0.0, 1.2) ** 2
    if len(places) > 1:
        units = list(range(len(places)))
        rng.shuffle(units)
        n = min(GROUPS, len(units))
        group = np.array([units.index(k) % n for k in range(len(places))])[owner]
    else:
        n = GROUPS
        ang = np.arctan2(co[:, 1] - places[0][2], co[:, 0] - places[0][1])
        group = ((ang + math.pi) / math.tau * n).astype(np.int32) % n
    ob.shape_key_add(name="Basis", from_mix=False)
    for i in range(n):
        d = np.array([1.0, rng.uniform(-0.5, 0.5), 0.0])
        d = d / np.linalg.norm(d) * 0.25 * g.strength
        sel = (group == i)[:, None]
        push = (d[None, :] * (H * w)[:, None]) * sel
        push[:, 2] = -0.35 * np.linalg.norm(push[:, :2], axis=1)            # bends: the top dips a little
        ob.shape_key_add(name=f"Sway{i + 1}", from_mix=False).data.foreach_set("co", (co + push).ravel())
    push = np.zeros_like(co)
    push[:, 0] = 0.35 * g.strength * H * w
    push[:, 2] = -0.35 * push[:, 0]
    ob.shape_key_add(name="Gust", from_mix=False).data.foreach_set("co", (co + push).ravel())
    return n


def estimate(g):
    """(triangles, pieces) the panel's settings will make: the average of the pieces it picks from."""
    inf, high = info(), g.mp_detail == "HIGH"
    pick = letters(g)
    avg = sum(inf[piece_name(g.mp_plant, c, high)]["tris"] for c in pick) / len(pick)
    n = g.mp_strands if g.mp_plant == "MOSS" else g.mp_count
    return int(round(avg * n)), n


def build(context, g, ob=None, name=None):
    """A new plant or patch at the 3D cursor (in the active collection), or `ob` rebuilt in place -> (object, info)."""
    places = placements(g)
    me, owner = build_mesh(name or (ob.name if ob else "meadow"), places)
    me.materials.append(material(MATS[g.mp_plant]))
    if g.mp_plant == "GRASS":
        me.materials.append(material(DRY))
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
    what = {"GRASS": "tuft", "SHRUB": "shrub", "MOSS": "moss strand"}[g.mp_plant]
    info_ = f"{len(places)} {what}{'s' if len(places) > 1 else ''}, {len(me.polygons):,} triangles"
    if g.animate and g.mp_plant != "MOSS":
        n = add_keys(ob, places, owner, g)
        F = grass.animate(ob, n, g.loop, g.seed)
        info_ += f", {n + 1} shape keys, {F}-frame loop"
    ob[grass.TAG] = "MEADOW"
    ob[grass.KEY] = json.dumps({k: getattr(g, k) for k in g.bl_rna.properties.keys() if k not in ("rna_type", "name")})
    return ob, info_


def draw(layout, g):
    """The Meadow settings (bushes_ui draws the wind box, the estimate and the buttons)."""
    layout.row().prop(g, "mp_plant", expand=True)
    c = layout.column(align=True)
    if g.mp_plant != "MOSS":
        c.prop(g, "mp_variant")
    c.prop(g, "mp_detail")
    c.prop(g, "mp_size")
    if g.mp_plant == "GRASS":
        c.prop(g, "dry")
    c = layout.column(align=True)
    if g.mp_plant == "MOSS":
        c.prop(g, "mp_strands")
        c.prop(g, "mp_radius")
    else:
        c.prop(g, "mp_count")
        sub = c.column(align=True)
        sub.enabled = g.mp_count > 1
        sub.prop(g, "mp_radius")
    c.prop(g, "seed")
