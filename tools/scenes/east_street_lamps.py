"""Street lamps along the east side's streets (user, 2026-12-07: "no street lamps at all after the shops parking space"),
built into "East Side Road and env.blend" (collection "ES Street Lamps" under "East Side", so export_env.py ships them).

    blender -b --factory-startup "<East Side>/East Side Road and env.blend" --python east_street_lamps.py -- [out.blend]

Saves to out.blend, or over the file it opened (backup in East Side/backups, once). A rerun replaces the collection.

The lamp is the bridge's single-arm lamp (Props > Street Lamps > New, lamp-new-street; arm 2 m out to its -Y). Along each
road curve (road-curve-main / -loop / -link) one every SPACING m, sides alternating; each stands on the raised sidewalk
BACK from the kerb, its arm over the road. The surfaces are ray-cast on the baked road-*-raster meshes (the ones shown in
the game; the procedural road-follow set has no gate cuts). A spot is used only if:
  - the sidewalk is there under the pole and +-1.2 m along the road (no driveway / gate / door cut, no parking slab),
  - no junction asphalt within JUNCTION_CLEAR m along the centre line, no crosswalk within 4 m,
  - nothing else stands there (every other object visible: the first hit down must be the road raster),
  - it is MIN_GAP m from every other lamp (the parking lots' double lamps too).
Near the target the spot slides up to SLIDE m along the road; failing that the other side is tried, then it is skipped.
"""
import math
import os
import shutil
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sc = bpy.context.scene
COLL = "ES Street Lamps"
CURVES = ["road-curve-main", "road-curve-loop", "road-curve-link"]
SPACING = 30.0
SLIDE = 7.0
MIN_GAP = 16.0
BACK = 0.5                      # pole centre behind the kerb's top edge
ALONG = 1.2                     # sidewalk needed either side of the pole, along the road
JUNCTION_CLEAR = 9.0
ASPHALT_MAX = 43.04             # below: asphalt (42.992), above: the raised sidewalk (43.092)
START = 6.0                     # first target, m from a curve's start


def is_raster(o):
    return o is not None and o.name.endswith("-raster") and o.name.startswith("road-")


class Ground:
    def __init__(self):
        self.hidden = {}
        for o in bpy.data.objects:
            self.hidden[o.name] = o.hide_viewport
        self.road_only()

    def road_only(self):
        for o in bpy.data.objects:
            o.hide_viewport = not (is_raster(o) or o.name == "crosswalks" or o.name.startswith("road-parking"))
        bpy.context.view_layer.update()
        self.dg = bpy.context.evaluated_depsgraph_get()

    def everything(self):
        for o in bpy.data.objects:
            o.hide_viewport = self.hidden.get(o.name, False)
            if o.name.startswith(("road-curve", "road-main", "road-loop", "road-link", "road-junctions")) \
                    and not is_raster(o):
                o.hide_viewport = True          # the procedural set lies on the raster: not an obstacle
            if o.name.startswith("Fence Outline") or o.name == "road-junctions-cutter":
                o.hide_viewport = True
        bpy.context.view_layer.update()
        self.dg = bpy.context.evaluated_depsgraph_get()

    def hit(self, p, top=200.0):
        h, loc, nor, idx, ob, mt = sc.ray_cast(self.dg, Vector((p.x, p.y, top)), Vector((0, 0, -1)))
        return (loc.z, ob) if h else (None, None)


def polyline(name):
    """The curve as evenly spaced (point, unit tangent) every 0.5 m, flat (xy)."""
    o = bpy.data.objects[name]
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    vs = [o.matrix_world @ v.co for v in me.vertices]
    # the vertices of a converted curve come in order along each spline; join neighbours by the edges
    nxt = {}
    for e in me.edges:
        a, b = e.vertices
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    ends = [k for k, v in nxt.items() if len(v) == 1] or [0]
    order, seen, k = [], set(), ends[0]
    while k is not None and k not in seen:
        order.append(k)
        seen.add(k)
        k = next((j for j in nxt.get(k, []) if j not in seen), None)
    o.evaluated_get(dg).to_mesh_clear()
    pts = [Vector((vs[i].x, vs[i].y, 0.0)) for i in order]
    out, acc = [], 0.0
    for a, b in zip(pts, pts[1:]):
        L = (b - a).length
        if L < 1e-6:
            continue
        t = (b - a) / L
        while acc <= L:
            out.append((a + t * acc, t))
            acc += 0.5
        acc -= L
    return out


def sidewalk_edge(g, p, side_n):
    """From the centre p outward along side_n: (kerb distance, sidewalk z) or None."""
    d = 2.5
    while d < 14.0:
        z, ob = g.hit(p + side_n * d)
        if z is not None and z > ASPHALT_MAX:
            return (d, z) if is_raster(ob) else None
        d += 0.05
    return None


def spot_ok(g, line, i, side):
    p, t = line[i]
    n = Vector((-t.y, t.x, 0.0)) * side
    kerb = sidewalk_edge(g, p, n)
    if kerb is None:
        return None
    pos = p + n * (kerb[0] + BACK)
    for a in (-ALONG, 0.0, ALONG):
        z, ob = g.hit(pos + t * a)
        if z is None or z <= ASPHALT_MAX or not is_raster(ob):
            return None
    z0, _ = g.hit(pos)
    for k in range(-int(JUNCTION_CLEAR * 2), int(JUNCTION_CLEAR * 2) + 1):
        j = i + k
        if 0 <= j < len(line):
            zc, ob = g.hit(line[j][0])
            if ob is not None and ob.name.startswith("road-junctions"):
                return None
            if ob is not None and ob.name == "crosswalks" and abs(k) <= 8:
                return None
    return pos, z0, -n


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    src = bpy.data.filepath
    out = argv[0] if argv else src
    over = os.path.normcase(os.path.abspath(out)) == os.path.normcase(os.path.abspath(src))
    import cs_environment_elements as pkg
    pkg.register()
    from cs_environment_elements import props
    from cs_environment_elements.core import library
    old = bpy.data.collections.get(COLL)
    if old is not None:
        for o in list(old.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old)
    coll = bpy.data.collections.new(COLL)
    bpy.data.collections["East Side"].children.link(coll)
    g = Ground()
    lamps = [o.matrix_world.translation.copy() for o in bpy.data.objects
             if o.name.startswith("lamp-new-street") and o.parent is None]
    print("existing lamps:", len(lamps))
    plans = []                                  # (pos, z, toward-road)
    for name in CURVES:
        line = polyline(name)
        L = len(line) * 0.5
        print("%s: %.0f m" % (name, L))
        side = 1
        s = START
        while s < L - 3.0:
            i0 = int(s / 0.5)
            got = None
            for sd in (side, -side):
                for off in [0.0] + [x * 0.5 * sgn for x in range(1, int(SLIDE / 0.5) + 1) for sgn in (1, -1)]:
                    i = int(i0 + off / 0.5)
                    if not (0 <= i < len(line)):
                        continue
                    r = spot_ok(g, line, i, sd)
                    if r is None:
                        continue
                    pos = r[0]
                    if any((Vector((q.x, q.y, 0)) - pos).length < MIN_GAP for q in lamps):
                        continue
                    got = r
                    break
                if got:
                    break
            if got:
                lamps.append(got[0])
                plans.append(got)
            s += SPACING
            side = -side
    # obstacles: with everything visible the first thing hit straight down must be the road raster
    g.everything()
    keep = []
    for pos, z, d in plans:
        clear = True
        for dx, dy in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25)):
            zz, ob = g.hit(pos + Vector((dx, dy, 0)))
            if not is_raster(ob):
                clear = False
                print("   skipped (%.1f %.1f): %s stands there" % (pos.x, pos.y, ob.name if ob else None))
                break
        if clear:
            keep.append((pos, z, d))
    for o in bpy.data.objects:
        o.hide_viewport = g.hidden.get(o.name, False)
    cat = props.CATALOG
    item = cat.find("LAMPS", "NEW", "street_lamp_bridge")
    for k, (pos, z, d) in enumerate(keep, 1):
        rot = math.atan2(d.y, d.x) + math.pi / 2          # local -Y (the arm) toward the road
        o = library.place(item, cat.folder, coll, Vector((pos.x, pos.y, z)), rot)
        o.name = "lamp-new-street-east-%d" % k
        print("LAMP %d at (%.1f, %.1f, %.3f) arm toward (%.2f, %.2f)" % (k, pos.x, pos.y, z, d.x, d.y))
    print("PLACED %d street lamps (%d planned)" % (len(keep), len(plans)))
    libc = bpy.data.collections.get(library.LIB_NAME)
    if libc is not None:
        for c in list(libc.children_recursive):
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
        bpy.data.collections.remove(libc)
    if over:
        folder = os.path.join(os.path.dirname(src), "backups")
        os.makedirs(folder, exist_ok=True)
        backup = os.path.join(folder, "East Side Road and env_before_street_lamps_2026-12-07.blend")
        if not os.path.exists(backup):
            shutil.copy2(src, backup)
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=not over)
    print("SAVED", out)


if __name__ == "__main__":
    main()
