"""Helpers for furnishing one West Side cottage lot (user, 2026-12-06: lots C1..C20, starting with one). Wraps
villa2_lot_kit (the East Side lots' kit) for a cottage: everything goes into "<cottage> Yard" in the cottage's own file
(houses/<cottage>.blend), in the cottage's space (front, the road, to -Y), standing on the real ground: heights come from
out/west_lot_<nn>.json (west/probe_lot.py reads them off the road file's terrain and ground meshes).

    import cottage_lot_kit as ck
    ck.setup(1)                       # the lot's json; kit.VILLA / kit.YARD = the cottage
    ck.put("Back", "GARDEN", "outhouse", x, y, rot, style="OLD")
    ck.mailbox("Front", "PIPE", "C1", x, y, rot)
    ck.save()                         # report overlaps, tidy, back up once, save over the opened file

Rotations in degrees: 0 faces the front (-Y, the road), 90 faces +X, -90 faces -X, 180 faces the back.
"""
import json
import math
import os
import shutil
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.dirname(HERE)
sys.path.insert(0, SCENES)
import villa2_lot_kit as kit     # noqa: E402

LOT = {}
DEFAULT_VARIANTS = {"outhouse": "WEATHERED"}     # user, 2026-12-06: the grey Weathered outhouse on every West Side lot
_grid = None
_placed = []                     # (root, zone) of everything put
HOUSE = (-3.6, 3.6, -4.8, 3.2)    # the cottage's footprint for overlaps() (lot_auto sets the real one)


def setup(n):
    global _grid
    LOT.clear()
    LOT.update(json.load(open(os.path.join(SCENES, "out", "west_lot_%02d.json" % n))))
    kit.VILLA = LOT["cottage"]
    kit.YARD = kit.VILLA + " Yard"
    _grid = LOT["ground"]
    _flatten_bumps(_grid["z"])
    kit.pkg.register()
    if bpy.data.objects.get(kit.VILLA) is None:
        raise SystemExit("open houses/%s.blend first" % kit.VILLA)
    bpy.context.scene.roomgen_lod.auto = False
    return LOT


def _flatten_bumps(z, lift=0.12):
    """The probe's rays also hit the old yard (the road file shows each cottage's yard: a collection instance), which
    kit.wipe() takes away: a cell standing more than `lift` above the median of its neighbours gets that median."""
    import statistics
    src = [row[:] for row in z]
    for j in range(len(z)):
        for i in range(len(z[0])):
            v = src[j][i]
            nb = [src[b][a] for b in range(j - 1, j + 2) for a in range(i - 1, i + 2)
                  if (a, b) != (i, j) and 0 <= b < len(z) and 0 <= a < len(z[0]) and src[b][a] is not None
                  and src[b][a] < 1.0]
            if v is not None and len(nb) >= 3:
                m = statistics.median(nb)
                if v - m > lift:
                    z[j][i] = m


def _z(i, j):
    z = _grid["z"]
    if 0 <= j < len(z) and 0 <= i < len(z[0]):
        v = z[j][i]
        if v is not None and v < 1.0:            # higher: a ray that hit the cottage (it isn't ground)
            return v
    return None


def ground(x, y):
    """The ground's height at (x, y), cottage space: bilinear on the probe's grid, nearest good cell where the cottage
    hid it."""
    s = _grid["step"]
    fx, fy = (x - _grid["x0"]) / s, (y - _grid["y0"]) / s
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    c = [(_z(i, j), (1 - tx) * (1 - ty)), (_z(i + 1, j), tx * (1 - ty)), (_z(i, j + 1), (1 - tx) * ty),
         (_z(i + 1, j + 1), tx * ty)]
    w = sum(k for v, k in c if v is not None)
    if w > 1e-6:
        return sum(v * k for v, k in c if v is not None) / w
    for r in range(1, 12):
        vals = [_z(i + a, j + b) for a in range(-r, r + 1) for b in range(-r, r + 1)]
        vals = [v for v in vals if v is not None]
        if vals:
            return sum(vals) / len(vals)
    return 0.0


def footprint_ground(x, y, rx=0.4, ry=0.4):
    """The lowest ground under a footprint: a prop stands on it, its other side a little into the slope."""
    return min(ground(x + a, y + b) for a in (-rx, 0, rx) for b in (-ry, 0, ry))


def put(z, kind, piece, x, y, rot=0.0, style="OLD", size=0.4, dz=0.0, catalog=None, variant=None):
    """A catalog piece (`variant`: its paint / roof / wood choice) on the lowest ground under +-size round (x, y)."""
    from cs_environment_elements import props
    cat = catalog or props.CATALOG
    item = cat.find(kind, style, piece)
    if item is None:
        raise LookupError("%s / %s / %s not in the catalog" % (kind, style, piece))
    variant = variant or DEFAULT_VARIANTS.get(piece)
    if variant:
        item = item.pick(variant)
    h = footprint_ground(x, y, size, size) + dz
    ob = kit.library.place(item, cat.folder, kit.zone(z), Vector((x, y, h)), math.radians(rot))
    kit._file(ob, z)
    _placed.append((ob, z))
    return ob


def interior(z, kind, piece, x, y, rot=0.0, style="OLD", size=0.4):
    from cs_environment_elements import interior as it
    return put(z, kind, piece, x, y, rot, style, size, catalog=it.CATALOG)


def mailbox(z, style, lot, x, y, rot=0.0):
    from cs_environment_elements.props import mailbox as mb
    root = mb.place(bpy.context, style, lot, location=Vector((x, y, footprint_ground(x, y, 0.15, 0.3))),
                    rotation=math.radians(rot))
    kit._file(root, z)
    _placed.append((root, z))
    return root


def path(z, pts, **kw):
    """Concrete slabs (the project's paths are always slabs), straight runs; each point at the ground's height."""
    kw = dict(dict(style="SLABS", irregular=0.0, slab_mat="CONCRETE", rise=0.03, width=0.8, slab=0.5, gap=0.07), **kw)
    h = sum(ground(*p) for p in pts) / len(pts)
    root = kit.path(z, pts, h=h, **kw)
    return root


class _on_ground:
    """kit.GROUND (the villa kit's flat ground height) set to `h` for the generators that read it."""
    def __init__(self, h):
        self.h = h

    def __enter__(self):
        self.old, kit.GROUND = kit.GROUND, self.h

    def __exit__(self, *_a):
        kit.GROUND = self.old


def flower_bed(z, name, pts, mix, seed, avoid=(), n=5, **kw):
    """A planting bed (soil, stone edging, the Flowers generator's plants: villa2_garden.bed) through `pts`, its soil
    on the mean ground under them less 2 cm (the slope here is a few cm a bed)."""
    import villa2_garden as vg
    from cs_environment_elements.props import plantation_mats      # noqa: F401   (registers C_bed_soil)
    h = sum(ground(*p) for p in pts) / len(pts) - 0.02
    with _on_ground(h):
        vg.bed(name, pts, mix, seed, avoid, n, z=z, **kw)


def tree(species, x, y, height, canopy, seed, **kw):
    """A tree of Nature > Trees in "Trees (placed in Godot)" (as on the East Side lots: not shipped with the house)."""
    with _on_ground(ground(x, y) - 0.05):
        return kit.tree("Trees (placed in Godot)", species, x, y, height, canopy, seed, **kw)


def shrub(x, y, size, seed, z="Shrubs"):
    """A shrub of Nature > Bushes > Shrub in the yard where a bush of `size` m would stand (user, 2026-12-06: "replace
    all the bush-flowering with something else"): mostly a round mound, every third a cypress; some with light leaves."""
    if seed % 3 == 2:
        kw = dict(kind="CYPRESS", width=round(0.65 + 0.05 * (seed % 4), 2), height=round(min(2.4, 1.1 * size), 2))
    else:
        w = round(max(0.9, min(1.5, 0.75 * size)), 2)
        kw = dict(kind="ROUND", width=w, height=round(w * (0.75 + 0.05 * (seed % 3)), 2), light=seed % 4 == 0)
    d, (ex, ey) = _fence(x, y)                       # inside the fence: narrower, then moved off it (bushes stood close)
    if kw["kind"] == "ROUND" and d < 0.72 * kw["width"] + 0.05:
        kw["width"] = w = round(max(0.9, (d - 0.05) / 0.72), 2)
        kw["height"] = round(w * 0.8, 2)
    need = 0.72 * kw["width"] + 0.05 - d
    if need > 0:
        L = math.hypot(x - ex, y - ey) or 1.0
        x, y = x + (x - ex) / L * need, y + (y - ey) / L * need
    r = kw["width"] / 2
    ob = kit.gen(z, "shrub", x, y, (seed * 47) % 360, h=footprint_ground(x, y, r, r) - 0.03, leaf=6.0, seed=seed, **kw)
    _placed.append((ob, z))
    return ob


def beds(z, x, y, rot=0.0, size=(2.0, 1.0), **kw):
    """Raised beds (Props > Plantation): rows x columns round (x, y), on the lowest ground under them."""
    ob = kit.gen(z, "beds", x, y, rot, h=footprint_ground(x, y, size[0], size[1]) - 0.03, **kw)
    _placed.append((ob, z))
    return ob


def _rect(root):
    """The footprint of a placed thing's shown meshes (hidden LODs keep a stale world matrix: left out)."""
    pts = [o.matrix_world @ Vector(c) for o in [root] + list(root.children_recursive)
           if o.type == "MESH" and not o.hide_viewport for c in o.bound_box]
    if not pts:
        lo, hi = kit.library.bounds(root)
        return lo.x, hi.x, lo.y, hi.y
    return min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)


def _obb(root):
    """The footprint of a placed thing's shown meshes as a rectangle turned with it: its 4 corners (x, y)."""
    a = root.matrix_world.to_euler().z
    c, s_ = math.cos(-a), math.sin(-a)
    o = root.matrix_world.translation
    pts = [o2.matrix_world @ Vector(k) for o2 in [root] + list(root.children_recursive)
           if o2.type == "MESH" and not o2.hide_viewport for k in o2.bound_box]
    if not pts:
        x0, x1, y0, y1 = _rect(root)
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    loc = [((p.x - o.x) * c - (p.y - o.y) * s_, (p.x - o.x) * s_ + (p.y - o.y) * c) for p in pts]
    x0, x1 = min(q[0] for q in loc), max(q[0] for q in loc)
    y0, y1 = min(q[1] for q in loc), max(q[1] for q in loc)
    c, s_ = math.cos(a), math.sin(a)
    return [(o.x + x * c - y * s_, o.y + x * s_ + y * c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def _sat(A, B):
    """How far two convex quads overlap (the least overlap over their edge normals; <= 0: apart)."""
    least = 1e9
    for poly in (A, B):
        for k in range(4):
            (ax, ay), (bx, by) = poly[k], poly[(k + 1) % 4]
            nx, ny = ay - by, bx - ax
            L = math.hypot(nx, ny) or 1.0
            nx, ny = nx / L, ny / L
            pa = [x * nx + y * ny for x, y in A]
            pb = [x * nx + y * ny for x, y in B]
            least = min(least, min(max(pa), max(pb)) - max(min(pa), min(pb)))
    return least


def overlaps():
    """Pairs of placed things whose footprints overlap (mailbox and paths aside), things on the cottage, and
    things through the fence."""
    bpy.context.view_layer.update()
    quads = [(r.name, _obb(r)) for r, _z in _placed]
    bad = []
    for i in range(len(quads)):
        for j in range(i + 1, len(quads)):
            d = _sat(quads[i][1], quads[j][1])
            if d > 0.05:
                bad.append("%s x %s (%.2f m)" % (quads[i][0], quads[j][0], d))
    h = HOUSE
    house = [(h[0], h[2]), (h[1], h[2]), (h[1], h[3]), (h[0], h[3])]
    for n, q in quads:
        if _sat(q, house) > 0.05:
            bad.append("%s x the cottage" % n)
        if not n.startswith("mailbox"):           # (the mailbox stands outside the fence)
            out = max(_outside(x, y) for x, y in q)
            if out > 0.05:
                bad.append("%s %.2f m through the fence" % (n, out))
    return bad


def _outside(x, y):
    """How far (x, y) is outside the lot's outline (0 inside)."""
    poly = LOT["outline"]
    inside, d = False, 1e9
    for k in range(len(poly)):
        (ax, ay), (bx, by) = poly[k], poly[k - 1]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
        ex, ey = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey)))
        d = min(d, math.hypot(x - ax - t * ex, y - ay - t * ey))
    return 0.0 if inside else d


def _fence(x, y):
    """Distance from (x, y) inside the lot to its outline, and the nearest point on it."""
    poly, best = LOT["outline"], (1e9, (x, y))
    for k in range(len(poly)):
        (ax, ay), (bx, by) = poly[k], poly[k - 1]
        ex, ey = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey)))
        px, py = ax + t * ex, ay + t * ey
        best = min(best, (math.hypot(x - px, y - py), (px, py)))
    return best


def save(tag, out=None):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = out or (argv[0] if argv else src)
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    print("OVERLAPS", overlaps() or "none")
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)   # the wiped yard's meshes
    for o in bpy.data.collections[kit.YARD].all_objects:      # so the fresh ones keep their names (no .001)
        me = o.data if o.type == "MESH" else None
        base, dot, num = me.name.rpartition(".") if me else ("", "", "")
        if dot and num.isdigit() and base not in bpy.data.meshes:
            me.name = base
    bpy.context.scene.cursor.location = (0, 0, 0)
    if over:
        folder = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
        os.makedirs(folder, exist_ok=True)
        backup = os.path.join(folder, "%s_before_%s.blend" % (kit.VILLA, tag))
        if not os.path.exists(backup):
            shutil.copy2(src, backup)
            print("backup", backup)
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=not over)
    yard = bpy.data.collections[kit.YARD]
    tris, n = 0, 0
    for o in yard.all_objects:
        if o.type == "MESH" and not o.hide_viewport:
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
            n += 1
    print("YARD saved to %s: %d meshes, %s triangles" % (out, n, format(tris, ",")))
