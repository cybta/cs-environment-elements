"""Helpers of east_villa2_lot.py: everything is placed in the villa's own space (its root at the origin, front to -Y)
and filed under "<villa> Yard" / "<villa> <zone>", the collection the valley's exporter takes yard props from.
Rotations are in degrees: 0 faces the front (-Y), 90 faces +X, -90 faces -X, 180 faces the back (+Y).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import cs_environment_elements as pkg     # noqa: E402
from cs_environment_elements.core import library, naming     # noqa: E402

VILLA = "villa-gable-2"
YARD = VILLA + " Yard"
GROUND = 0.02                 # the levelled ground in the villa's space: the villa stands 2 cm into it
ctx = bpy.context


def _child(parent, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        parent.children.link(c)
    return c


def zone(name):
    return _child(_child(bpy.data.collections[VILLA], YARD), "%s %s" % (VILLA, name))


def _file(ob, z):
    """An object and all under it into the zone's collection; far stand-ins (lod -1) hidden so a linked instance of the
    villa hides them too (hide_set only works in the file itself). LODs are left to the Build LODs button."""
    for o in [ob] + list(ob.children_recursive):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        zone(z).objects.link(o)
        if o.get("lod_from"):
            o["lod"] = -1
        if o.get("lod", 0):
            o.hide_viewport = o.hide_render = True
    return ob


def place(z, kind, piece, x, y, rot=0.0, h=GROUND, style="NEW", catalog=None):
    """A catalog piece."""
    from cs_environment_elements import props
    cat = catalog or props.CATALOG
    item = cat.find(kind, style, piece)
    ob = library.place(item, cat.folder, zone(z), Vector((x, y, h)), math.radians(rot))
    return _file(ob, z)


def _set(g, kw):
    """The panel's settings from their defaults every time (nothing carries over from the last piece), then kw."""
    for k in g.bl_rna.properties.keys():
        if k not in ("rna_type", "name", "curve", "live") and not g.bl_rna.properties[k].is_readonly:
            g.property_unset(k)
    for k, v in kw.items():
        if not hasattr(g, k):
            raise KeyError(k)
        setattr(g, k, v)


def gen(z, what, x, y, rot=0.0, h=GROUND, **kw):
    """One of the generators: what = table / pergola / firepit / planter / hedge / shrub / flowerbed / pool / greenhouse /
    beds."""
    from cs_environment_elements.nature import flower_bed, hedge, shrubs
    from cs_environment_elements.props import firepit, pergola, plantation, planter, pool, table
    sc = ctx.scene
    sc.cursor.location = (0, 0, 0)
    if what in ("greenhouse", "beds"):
        g, kind = sc.cs_plantation, what.upper()
        _set(g, kw)
        root, info = plantation.build(ctx, g, kind, name=naming.next_name(plantation.prefix(kind, g)))
    else:
        mod, g, pre = {"table": (table, sc.cs_table, table.prefix), "pergola": (pergola, sc.cs_pergola, pergola.prefix),
                       "firepit": (firepit, sc.cs_firepit, lambda _g: firepit.PREFIX),
                       "planter": (planter, sc.cs_planter, planter.prefix),
                       "hedge": (hedge, sc.cs_hedge, lambda _g: "hedge"),
                       "shrub": (shrubs, sc.cs_shrub, lambda _g: "shrub"),
                       "flowerbed": (flower_bed, sc.cs_flower_bed, lambda _g: "flowers-bed"),
                       "pool": (pool, sc.cs_pool, lambda _g: pool.PREFIX)}[what]
        _set(g, kw)
        root, info = mod.build(ctx, g, name=naming.next_name(pre(g)))
    root.location = (x, y, h)
    root.rotation_euler.z = math.radians(rot)
    print("   %-28s %s" % (root.name, info))
    old = root.users_collection[0]
    _file(root, z)
    if not old.objects:
        bpy.data.collections.remove(old)
    return root


def hedge_line(z, a, b, **kw):
    """A hedge from a to b."""
    a, b = Vector(a), Vector(b)
    d, m = b - a, (a + b) / 2
    return gen(z, "hedge", m.x, m.y, math.degrees(math.atan2(d.y, d.x)), length=d.length, **kw)


def path(z, pts, h=GROUND, **kw):
    """A garden path through the points (smooth if there are more than two), at the ground's height."""
    from cs_environment_elements.props import garden_path as gp
    g = ctx.scene.cs_garden_path
    g.live = False
    _set(g, dict(ground="CURVE", **kw))
    cu = bpy.data.curves.new(VILLA + "-path", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for p, q in zip(sp.bezier_points, pts):
        p.co = (q[0], q[1], h)
        p.handle_left_type = p.handle_right_type = "AUTO" if len(pts) > 2 else "VECTOR"
    ob = bpy.data.objects.new(naming.next_name("path-curve"), cu)
    zone(z).objects.link(ob)
    ob.hide_render = True
    ctx.view_layer.update()
    root, info, warn = gp.build(ctx, g, ob)
    print("   %-28s %s %s" % (root.name, info, warn or ""))
    old = root.users_collection[0]
    _file(root, z)
    if not old.objects:
        bpy.data.collections.remove(old)
    return root


def _into(z):
    """Make the zone's collection the active one (the nature generators link there)."""
    want = zone(z)

    def find(lc):
        if lc.collection == want:
            return lc
        return next((r for r in map(find, lc.children) if r), None)
    ctx.view_layer.active_layer_collection = find(ctx.view_layer.layer_collection)


def tree(z, species, x, y, height, canopy, seed, **kw):
    from cs_environment_elements.nature import core
    from cs_environment_elements.nature.species import budget, start_values
    _into(z)
    v = {k: getattr(ctx.scene.treegen, k) for k in core.COPIED_PROPS}
    v.update(start_values(species, False))
    v["tri_min"], v["tri_max"] = budget(species, False)
    k = height / v["height"]
    v.update(species=species, hero=False, height=height, canopy=canopy, seed=seed,
             bole=v["bole"] * k, trunk_radius=v["trunk_radius"] * k)
    v.update(kw)
    ob = core.create_tree(ctx, v, Vector((x, y, GROUND)))
    print("   %-28s %s triangles" % (ob.name, ob.treegen.tri_count))
    return ob


def plant(z, kind, x, y, seed, **kw):
    """FERN / GRASS / CARDS of Nature > Bushes, still (no shape keys)."""
    from cs_environment_elements.nature import bushes_ui
    _into(z)
    g = ctx.scene.cs_bushes
    _set(g, dict(kind=kind, seed=seed, animate=False, **kw))
    ctx.scene.cursor.location = (x, y, GROUND)
    ob, _info = bushes_ui._module(kind).build(ctx, g, name=naming.next_name(bushes_ui.NAMES[kind]))
    return ob


def wipe():
    """Remove a yard built before (a rerun)."""
    yard = bpy.data.collections.get(YARD)
    if yard is None:
        return
    for c in [yard] + list(yard.children_recursive):
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(yard.children_recursive) + [yard]:
        bpy.data.collections.remove(c)


def tidy(keep):
    """The add-on's hidden model library and the empty "Props" collection don't stay in the villa's file. keep: the
    collections there before."""
    lib = bpy.data.collections.get(library.LIB_NAME)
    if lib is not None and lib.name not in keep:
        for c in list(lib.children_recursive):
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
        bpy.data.collections.remove(lib)
    props = bpy.data.collections.get("Props")
    if props is not None and not props.all_objects and not props.children:
        bpy.data.collections.remove(props)
    for img in bpy.data.images:
        if img.source == "FILE" and not img.packed_file and img.filepath.startswith("//"):
            img.filepath = bpy.path.abspath(img.filepath)
        if img.packed_file and img.filepath and os.path.exists(bpy.path.abspath(img.filepath)):
            img.unpack(method="REMOVE")              # the trees pack 22 MB of pictures the add-on has on disk
