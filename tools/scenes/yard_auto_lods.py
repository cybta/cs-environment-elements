"""LOD1-3 for yard props without far versions of their own (user, 2026-12-01), made at export by export_house.py, in memory:
armchairs, outdoor kitchen, firewood shed, hoses... From the prop itself: the faces nobody sees go (buildings/lod.cull_hidden),
the thin sides of slats too, then it is decimated to SHARES of its triangles. Props sharing a mesh share their LODs.

The game reads a prop's LODs from the children of its top node, so a prop that is one mesh gets an empty of its name over it.
"""
import bpy
from mathutils import Matrix

from cs_environment_elements.buildings import lod

MIN_TRIS = 150                       # lighter props stay as they are
SKIP = ("bed-", "gravel-", "path-")
SHARES = {1: .6, 2: .3, 3: .16}
OWN_SHARES = {"woodshed-": {1: .75, 2: .55, 3: .45}, "fern-": {1: .6, 2: .4, 3: .4}}      # by name
WHOLE = ("arch-", "arbor-", "trellis-")      # cards: left alone
SIMPLE = 320                         # props under this only lose hidden faces: decimated, they come apart
SLIM = {1: .03, 2: .06, 3: .06}      # m: a part thinner than this keeps its broad faces and its top
DROP = {1: (0, 0), 2: (.004, .0015), 3: (.012, .006)}      # parts thinner than / smaller (longest x middle) than these go


def _cutout(ob):
    for m in ob.data.materials:
        nt = m.node_tree if m and m.use_nodes else None
        b = nt.nodes.get("Principled BSDF") if nt else None
        if b is not None and b.inputs["Alpha"].is_linked:
            return True
    return False


def _meshes(p):
    return [o for o in [p] + list(p.children_recursive) if o.type == "MESH" and o.get("lod", 0) >= 0]


def _decimate(me, target):
    n = lod.tris(me)
    if n <= target:
        return me
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = target / n
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
    return out


def _level(p, obs, lv, total):
    soup = lod.Soup()
    lod.gather(p, obs, dict(thin=0 if total < SIMPLE else DROP[lv][0], area=0 if total < SIMPLE else DROP[lv][1], cards=False, slim=SLIM[1 if total < SIMPLE else lv]), soup)
    me = lod.to_mesh("%s_LOD%d" % (p.name, lv), soup, lod.cull_hidden(soup))
    if total < SIMPLE and not p.name.startswith("fern-"):
        return me
    shares = next((v for k, v in OWN_SHARES.items() if p.name.startswith(k)), SHARES)
    return _decimate(me, round(total * shares[lv]))


def build(props):
    """-> (props done, triangles at LOD0, at their last level)."""
    cache, done, before, after = {}, 0, 0, 0
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    for p in props:
        obs = _meshes(p)
        total = sum(lod.tris(o.data) for o in obs)
        if total < MIN_TRIS or p.name.startswith(SKIP + WHOLE) or any("_LOD" in c.name[-5:] for c in p.children_recursive):
            continue
        inv = p.matrix_world.inverted()
        key = tuple(sorted((o.data.name, tuple(round(v, 3) for r in inv @ o.matrix_world for v in r)) for o in obs))
        if key not in cache:
            for o in obs:
                if _cutout(o):
                    o["lod_cutout"] = True
                if any(f.use_smooth for f in o.data.polygons):
                    o["lod_smooth"] = 40
            levels, last = {}, total
            for lv in (1, 2, 3):
                me = _level(p, obs, lv, total)
                n = lod.tris(me)
                if 0 < n <= .9 * last:
                    levels[lv], last = me, n
            cache[key] = levels, last
            print("   AUTO %-34s %5d -> %s" % (p.name, total, [lod.tris(m) for m in levels.values()]))
        levels, last = cache[key]
        if not levels:
            continue
        if p.type == "MESH":                                     # an empty over it, with its name
            name, M, parent_coll = p.name, p.matrix_world.copy(), list(p.users_collection)
            kids = list(p.children)
            p.name = name + "_Near"
            top = bpy.data.objects.new(name, None)
            for c in parent_coll:
                c.objects.link(top)
            top.matrix_world = M
            for o in [p] + kids:
                W = o.matrix_world.copy()
                o.parent = top
                o.matrix_parent_inverse = Matrix()
                o.matrix_basis = M.inverted() @ W
        else:
            top = p
        for lv, me in levels.items():
            ob = bpy.data.objects.new("%s_LOD%d" % (top.name, lv), me)
            ob["lod"] = lv
            ob.parent = top
            (top.users_collection[0] if top.users_collection else scene.collection).objects.link(ob)
        done, before, after = done + 1, before + total, after + last
    bpy.context.view_layer.update()
    return done, before, after
