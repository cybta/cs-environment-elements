"""Car platform, door landing, walk and steps of the east houses 7-17 (user, 2026-12-02: "a platform for the parking entrance and the doors from
the road, 6 to 7 depth for the cars, and the door from the road to the house door, same as the Villas; make sure the paths don't collide with
the car platform"). Solid slab blocks like the villas' Driveway / FrontPath (buildings/villa.py _site), built in the house's space and filed under
"east-house-N Yard" / "east-house-N Entrance":

  Drive      the gate's width, from the road's edge () DEPTH m inward, stopping
             0.3 m short of the sidewalk ring where the gate is in front of the house; paving "C_path" (the villas' drive)
  Landing    1.8 x 1.6 m at the road's edge in front of the fence door
  Walk       1.4 m wide from the landing to the front door, in straight runs meeting square (a jog where the doors are not in line)
  Steps      two low steps from the walk up to the sidewalk ring (its top is 0.2 m: level with the floor)

    blender -b --factory-startup "<East Side>/houses/east-house-N.blend" --python east_house_entrance_run.py -- N     (houses without a yard: 12-17)
build(N) is also called by east_house_lot.py / east_house7_lot.py. rects(N, turned) gives the footprints [(name, x0, y0, x1, y1)] for the lots'
own paths to keep clear of (turned: in the 180-degree frame east_house_lot.py builds house 10's yard in).
"""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from east_entrance_data import DATA     # noqa: E402
from east_entrance_edges import EDGES     # noqa: E402

ROAD_OUT, DEPTH = 1.2, 6.5
TOP, BASE = 0.04, -0.06
WALK, LAND_D = 1.4, 1.0
RING_TOP = 0.2
IN_PAST = 0.10                                          # the aprons end this far inside the fence line, where the blocks begin


def cuts(N):
    """The road's sidewalk cuts of the house with their asphalt edge (east_entrance_edges.py), edge samples on raised sidewalk dropped."""
    out = []
    for c in EDGES[N]:
        pts = sorted(p for p in c["pts"] if p[2] < 0.05)
        out.append(dict(c, pts=pts or [(c["el"][0], c["uf"] - ROAD_OUT, 0.01), (c["el"][1], c["uf"] - ROAD_OUT, 0.01)]))
    return out


def _edge_u(c, x):
    pts = c["pts"]
    if x <= pts[0][0]:
        return pts[0][1], pts[0][2]
    for p, q in zip(pts, pts[1:]):
        if x <= q[0]:
            t = (x - p[0]) / max(q[0] - p[0], 1e-6)
            return p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t
    return pts[-1][1], pts[-1][2]


def _cut_of(N, kind):
    for c in cuts(N):
        if kind in c["kinds"]:
            return c
    return None


def parts(N):
    """[(name, x0, y0, x1, y1, top, kind, extra)] in house space; kind "ramp" carries its columns in `extra`."""
    D = DATA[N]
    i = -D["d"]                                         # inward
    sx, sy = D["sx"], D["sy"]
    ring_u = -sy                                        # the ring's street edge, u = inward distance coordinate (u = i * y)
    g0, g1 = D["gate"]
    xf, xd = D["xf"], D["xd"]
    gc, dc = _cut_of(N, "gate"), _cut_of(N, "door")
    out = []
    # aprons: each cut filled from the asphalt's edge (flush with it) rising to the block level at the fence line
    for k, c in enumerate(cuts(N)):
        uin = c["uf"] + IN_PAST
        m = max(2, int(round((c["el"][1] - c["el"][0]) / 0.25)))
        cols = []
        for j in range(m + 1):
            t = j / m
            xe = c["el"][0] + (c["el"][1] - c["el"][0]) * t
            xi = c["fl"][0] + (c["fl"][1] - c["fl"][0]) * t
            ue, ze = _edge_u(c, xe)
            cols.append(((xe, i * ue, ze), (xi, i * uin, TOP)))
        us_ = [q[1] for q, _ in [(a, b) for a, b in cols]]
        ys = [p[1] for pair in cols for p in pair]
        xs = [p[0] for pair in cols for p in pair]
        out.append(("Apron%d" % (k + 1), min(xs), min(ys), max(xs), max(ys), TOP, "ramp", cols))
    # the car platform: the gate's width (the cut's sides), from the fence line 6.5 m in from the road's edge
    ue_mean = sum(p[1] for p in gc["pts"]) / len(gc["pts"])
    ustart = gc["uf"] + IN_PAST
    uend = ue_mean + DEPTH
    if g1 > -sx and g0 < sx:
        uend = min(uend, ring_u - 0.3)
    x0 = gc["fl"][0] if abs(gc["fl"][0] - g0) < 0.15 else g0
    x1 = gc["fl"][1] if abs(gc["fl"][1] - g1) < 0.15 else g1
    seg = [("Drive", x0, ustart, x1, uend, TOP, "drive")]
    # the door: a landing as wide as the cut, then the walk
    lu = dc["uf"] + IN_PAST
    lx0, lx1 = (dc["fl"][0], dc["fl"][1]) if abs(dc["fl"][1] - dc["fl"][0] - 1.0) < 0.15 else (xf - 0.5, xf + 0.5)
    seg.append(("Landing", lx0, lu, lx1, lu + LAND_D, TOP, "walk"))
    wend = ring_u - 0.7                                 # the walk ends where the steps begin
    w0 = lu + LAND_D
    if abs(xd - xf) <= 0.35:
        xm = (xf + xd) / 2
        seg.append(("Walk", xm - WALK / 2, w0, xm + WALK / 2, wend, TOP, "walk"))
        xs_ = xm
    else:
        uj = (w0 + wend) / 2
        seg.append(("Walk-1", xf - WALK / 2, w0, xf + WALK / 2, uj + WALK / 2, TOP, "walk"))
        seg.append(("Walk-2", min(xf, xd) - WALK / 2, uj - WALK / 2, max(xf, xd) + WALK / 2, uj + WALK / 2, TOP, "walk"))
        seg.append(("Walk-3", xd - WALK / 2, uj - WALK / 2, xd + WALK / 2, wend, TOP, "walk"))
        xs_ = xd
    seg.append(("Step-1", xs_ - 0.9, ring_u - 0.7, xs_ + 0.9, ring_u - 0.35, 0.10, "walk"))
    seg.append(("Step-2", xs_ - 0.9, ring_u - 0.35, xs_ + 0.9, ring_u, 0.15, "walk"))
    for name, a, u0, b, u1, top, kind in seg:
        y0, y1 = sorted((i * u0, i * u1))
        out.append((name, a, y0, b, y1, top, kind, None))
    return out


def rects(N, turned=False):
    """[(name, x0, y0, x1, y1)] of everything built (turned: x, y -> -x, -y)."""
    out = []
    for name, x0, y0, x1, y1, _t, _k, _e in parts(N):
        if turned:
            x0, y0, x1, y1 = -x1, -y1, -x0, -y0
        out.append((name, x0, y0, x1, y1))
    return out


def _ramp_mesh(label, cols):
    """A closed block whose top slopes from the road's edge row (first point of each column) to the inner row; the sides drop to BASE."""
    import bmesh
    bm = bmesh.new()
    top = [(bm.verts.new(e), bm.verts.new(n)) for e, n in cols]
    bot = [(bm.verts.new((e[0], e[1], BASE)), bm.verts.new((n[0], n[1], BASE))) for e, n in cols]
    for j in range(len(cols) - 1):
        (e0, n0), (e1, n1), (be0, bn0), (be1, bn1) = top[j], top[j + 1], bot[j], bot[j + 1]
        for f in ((e0, e1, n1, n0), (be0, bn0, bn1, be1), (e0, be0, be1, e1), (n0, n1, bn1, bn0)):
            bm.faces.new(f)
    for j in (0, len(cols) - 1):
        e, n = top[j]
        be, bn = bot[j]
        bm.faces.new((e, n, bn, be))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(label)
    bm.to_mesh(me)
    bm.free()
    return me


def build(N, kit):
    """The blocks, into the kit's yard zone "Entrance"."""
    from cs_environment_elements.buildings.mesh_utils import _boxes_mesh
    from cs_environment_elements.core import neighborhood_materials as nm
    from cs_environment_elements.core.materials import _uv_metric
    zone = kit.zone("Entrance")
    mats = {"drive": nm.ensure("C_path"), "walk": nm.ensure("C_sidewalk"), "ramp": nm.ensure("C_path")}
    for name, x0, y0, x1, y1, top, kind, cols in parts(N):
        label = "east-house-%d_Entrance%s" % (N, name.replace("-", ""))
        me = _ramp_mesh(label, cols) if kind == "ramp" else _boxes_mesh(label, [(x0, y0, BASE, x1, y1, top)], Vector())
        me.materials.append(mats[kind])
        _uv_metric(me, nm.uv_scale, 0.0, nm.uv_from_floor)
        ob = bpy.data.objects.new(label, me)
        ob["roomgen_prop_part"] = True
        zone.objects.link(ob)
        print("   %-34s x %.2f..%.2f  y %.2f..%.2f  top %.2f" % (label, x0, x1, y0, y1, top))


def overlaps(a, b, eps=0.02):
    return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps


def check(N, kit):
    """Report every yard object whose footprint overlaps the entrance's blocks (the entrance's own pieces touch, they may not overlap)."""
    R = rects(N)
    bad = []
    names = {o.name for o in kit.zone("Entrance").objects}
    for top in bpy.data.collections[kit.YARD].all_objects:
        if top.parent is not None or top.name in names or top.type == "CURVE":
            continue
        pts = []
        for o in [top] + list(top.children_recursive):
            if o.type == "MESH" and not o.hide_viewport:
                pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
        if not pts:
            pts = [top.matrix_world.translation + Vector(v) for v in ((-.3, -.3, 0), (.3, .3, 0))]
        if top.name.startswith("tree-"):                         # the trunk only
            c = top.matrix_world.translation
            pts = [c + Vector((-.4, -.4, 0)), c + Vector((.4, .4, 0))]
        fp = (min(p.x for p in pts), min(p.y for p in pts), max(p.x for p in pts), max(p.y for p in pts))
        for n, x0, y0, x1, y1 in R:
            if overlaps(fp, (x0, y0, x1, y1)):
                bad.append("%s overlaps %s %s" % (top.name, n, [round(v, 2) for v in fp]))
    return bad
