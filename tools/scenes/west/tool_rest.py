"""Shovels and digging forks put to rest in a West Side yard (user, 2026-12-06: "the fork and the shovel are just standing
there in the air"; then, of the first try: "colliding with the firewood storage and each others ... you can sometimes lay
the fork on the ground"). Used by lot_touchup.py.

Each tool is tested with its real mesh against the real meshes round it (BVH overlap), never only its foot:
  lean   rays at handle height find the nearest wall / post / crate (or the fence, which is in the road file: the lot's
         outline); the tool stands upright there, its blade's back to it, and tips toward it a degree at a time until
         its upper half touches (it rests there). A spot is no good if the upright tool already meets something, if it
         first touches low down (the tines in the logs), if it never touches by 22 deg, or if it would touch the other
         tool: then it moves out or in, or the next spot is tried.
  lie    the fork flat on the ground, parallel to the shovel's wall, clear of everything (on odd lots, and wherever it
         can't lean cleanly).
"""
import math

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

TOOLS = ("shovel-old", "fork-old")
NOT_SUPPORTS = TOOLS + ("flowers", "bed-", "shrub", "tree", "bush", "path", "clothesline", "laundry", "campfire",
                        "plants", "grass", "hose")
FLAT = ("flowers-bed", "bed-", "path", "gravel")       # ground patches: a leaning tool's tip may stand on their edge
LEAN0 = math.radians(14.0)
REACH = 1.09


def _root(o):
    while o.parent is not None:
        o = o.parent
    return o


class Tool:
    """A tool's triangles in its own space (origin: the foot, the shaft up +Z, the blade's back to -Y)."""
    def __init__(self, ob):
        self.ob = ob
        me = ob.data
        self.verts = [v.co.copy() for v in me.vertices]
        self.polys = [tuple(p.vertices) for p in me.polygons]
        self.zmid = [sum(self.verts[i].z for i in p) / len(p) for p in self.polys]

    def bvh(self, M, low=0.0):
        """Its triangles placed by M; those whose middle is below `low` (m up the shaft) left out."""
        keep = [p for p, z in zip(self.polys, self.zmid) if z >= low]
        idx = [i for i, z in enumerate(self.zmid) if z >= low]
        return BVHTree.FromPolygons([M @ v for v in self.verts], keep), idx


def _pose(x, y, z, tilt, rz):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")


def _scene_bvh(center, r, skip):
    """The meshes shown within r of center (not `skip`, not the fence guide): one world-space BVH."""
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for o in bpy.context.view_layer.objects:
        if o.type != "MESH" or not o.visible_get() or o in skip or "Guide" in o.name:
            continue
        mw = o.matrix_world
        bb = [mw @ Vector(c) for c in o.bound_box]
        if min(p.x for p in bb) > center.x + r or max(p.x for p in bb) < center.x - r or \
                min(p.y for p in bb) > center.y + r or max(p.y for p in bb) < center.y - r:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        k = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [tuple(k + i for i in p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None


# ------------------------------------------------------------------ finding a wall
def _ray(origin, d, dist, outline, openings):
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    best, o, left = None, origin.copy(), dist
    while left > 0.01:
        ok, loc, nor, _i, ob, _m = sc.ray_cast(dg, o, d, distance=left)
        if not ok:
            break
        n = Vector((nor.x, nor.y, 0.0))
        r = _root(ob.original)
        if not r.name.startswith(NOT_SUPPORTS) and "Guide" not in r.name and n.length > 0.5 \
                and n.normalized().dot(d) < -0.3:
            best = ((loc - origin).length, loc, n.normalized(), False)
            break
        left -= (loc - o).length + 0.01
        o = loc + d * 0.01
    for k in range(len(outline)):
        a, b = Vector(outline[k - 1]).to_3d(), Vector(outline[k]).to_3d()
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-6:
            continue
        w = a - origin
        t = (w.x * e.y - w.y * e.x) / den
        s = (w.x * d.y - w.y * d.x) / den
        if 0 < t < (best[0] if best else dist) and 0 <= s <= 1:
            p = origin + d * t
            if any(math.dist(p.xy, mid) < width / 2 + 0.2 for mid, width in openings):
                continue
            n = Vector((-e.y, e.x, 0)).normalized()
            best = (t, p, n if n.dot(d) < 0 else -n, True)
    return best


def walls(x, y, z0, outline, openings, reach=2.0):
    """The nearest support in each of 72 directions, nearest first: (distance, point, normal, is_fence)."""
    hits = [_ray(Vector((x, y, z0)), Vector((math.cos(a), math.sin(a), 0)), reach, outline, openings)
            for a in (math.radians(k * 5) for k in range(72))]
    return sorted((h for h in hits if h), key=lambda h: h[0])


# ------------------------------------------------------------------ resting
def _fall(tool, x, y, z, rz, env, avoid):
    """Tips the tool from upright toward -Y (turned rz): -> ("blocked" | "avoid" | "none" | "low", deg) or
    ("rest", tilt in radians)."""
    for deg in range(0, 24):
        bt, idx = tool.bvh(_pose(x, y, z, math.radians(deg), rz), low=0.1)
        if avoid and bt.overlap(avoid):
            return "avoid", deg
        pairs = bt.overlap(env) if env else []
        if pairs:
            if deg == 0:
                return "blocked", 0
            top = max(tool.zmid[idx[i]] for i, _j in pairs)
            if top < 0.6:
                return "low", deg
            lo = deg - 1.0                                    # the touch, to a tenth of a degree
            for k in range(1, 10):
                bt2, _ = tool.bvh(_pose(x, y, z, math.radians(deg - 1 + k * 0.1), rz), low=0.1)
                if bt2.overlap(env):
                    break
                lo = deg - 1 + k * 0.1
            return "rest", math.radians(lo)
    return "none", 23


def lean(tool, hit, ground, env, avoid, others_xy):
    """The tool's rest against the support `hit`, or None."""
    _d, p, n, fence, _h = hit
    rz = math.atan2(-n.x, n.y)                                # its -Y (blade's back, the way it tips) to the wall
    gap = REACH * math.sin(LEAN0)
    for _k in range(10):
        x, y = p.x + n.x * gap, p.y + n.y * gap
        if any(math.dist((x, y), q) < 0.45 for q in others_xy):
            return None
        z = ground(x, y)
        if fence:                                             # the fence isn't here: lean it by reckoning, check it
            bt, _ = tool.bvh(_pose(x, y, z, LEAN0, rz), low=0.1)
            if (env and bt.overlap(env)) or (avoid and bt.overlap(avoid)):
                return None
            return x, y, z, LEAN0, rz
        state, v = _fall(tool, x, y, z, rz, env, avoid)
        if state == "rest":
            if v < math.radians(8):
                gap += 0.05
                continue
            return x, y, z, v, rz
        if state == "none" and gap > 0.1:
            gap -= 0.06
            continue
        if state == "blocked":
            gap += 0.06
            continue
        return None
    return None


def lie(tool, around, ground, env, avoid):
    """The tool flat on the ground near `around` ((point, normal) of a wall, or a point): its position or None."""
    p, n = around
    t = Vector((-n.y, n.x, 0)) if n is not None else Vector((1, 0, 0))
    cands = []
    for out in (0.35, 0.5, 0.7, 0.9):
        for s in (0.0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2):
            for flip in (1, -1):
                c = p + (n * out if n is not None else Vector((0, 0, 0))) + t * s
                cands.append((c, t * flip))
    for c, ax in cands:
        rz = math.atan2(-ax.x, ax.y)                          # the shaft (+Z) laid along ax
        x, y = c.x - ax.x * 0.55, c.y - ax.y * 0.55
        z = min(ground(x, y), ground(c.x, c.y), ground(x + ax.x * 1.1, y + ax.y * 1.1)) + 0.024
        M = _pose(x, y, z, -math.pi / 2, rz)
        bt, _ = tool.bvh(M)
        if (env and bt.overlap(env)) or (avoid and bt.overlap(avoid)):
            continue
        return x, y, z, -math.pi / 2, rz
    return None


def rest_tools(yard, outline, openings, ground, n, origin_of):
    """All the yard's shovels and forks: the shovel leans, the fork leans beside it or lies (odd lots: lies)."""
    tools = sorted([o for o in yard.all_objects if o.parent is None and o.name.startswith(TOOLS)],
                   key=lambda o: not o.name.startswith("shovel"))
    done, wall = [], None
    for ob in tools:
        tool = Tool(ob)
        x0, y0 = origin_of(ob)
        env = _scene_bvh(Vector((x0, y0, 0)), 3.5, {ob} | {d for d, _p in done})
        avoid = _scene_bvh(Vector((x0, y0, 0)), 3.5, set(bpy.context.view_layer.objects) - {d for d, _p in done}) \
            if done else None
        others = [(p[0], p[1]) for _d, p in done]
        pose, how = None, ""
        is_fork = ob.name.startswith("fork")
        if not (is_fork and n % 2):
            for h in (1.0, 0.55):
                for hit in walls(x0, y0, ground(x0, y0) + h, outline, openings):
                    pose = lean(tool, hit + (h,), ground, env, avoid, others)
                    if pose:
                        how = "leans on %s" % ("the fence" if hit[3] else "%.2f m" % hit[0])
                        wall = wall or (hit[1], hit[2])
                        break
                if pose:
                    break
        if pose is None:
            pose = lie(tool, wall or (Vector((x0, y0, 0)), None), ground, env, avoid)
            how = "lies on the ground"
        if pose is None:
            print("TOOL %s: no clean spot, left as it was" % ob.name)
            continue
        x, y, z, tilt, rz = pose
        ob.location = Vector((x, y, z))
        ob.rotation_mode = "XYZ"
        ob.rotation_euler = (tilt, 0.0, rz)
        bpy.context.view_layer.update()
        done.append((ob, pose))
        print("TOOL %s %s at %.2f %.2f, %.1f deg" % (ob.name, how, x, y, math.degrees(tilt)))
