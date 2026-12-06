"""East yards, round 2 (user, 2026-12-06, in-game pictures of houses 12 / 13):

1. "these sections still have the old texture": the kitchen gardens' ground (gravel-kitchen-garden's gravel faces,
   C_world_gravel) gets the plantations' farm soil (C_bed_soil, props/plantation_mats.py: "for everything inside of the
   plantations"). Its kerb and square stepping stones (C_villa_stone) stay. Every east house / villa with a kitchen garden.
   Later the same day (user, picture of villa 2's arbor: "in Villa nbr 2, 3, 4 and 6 we need to change the material for
   this"): the arbors' circles (gravel-arbor) too. The garden generators build both as soil now (villa_lot_garden.SOIL).
2. Houses 12 / 13: "rotate the wood logs section and put it near the wall in House 13 (only put it near the wall house 12)":
   woodshed-new-1 turned to rot 0 in 13 (its slatted back had faced the house), then both pushed back (+Y) to GAP m from
   the back hedge (rays from its back face).
3. Houses 12 / 13: path 7 (house -> kitchen garden) ran on over the gravel's square stepping stones: its slabs past the
   gravel's edge removed (as house 17, east_house17_declutter.trim_path7), its hidden _Far strip shortened to match.
4. Houses 12 / 13: "move the plant away from the slabs": shrub-6 stood on path 7 at the gravel's edge: moved to the
   nearest spot clear of everything (slabs and gravel included; east_house17_declutter.free_spot).

    blender -b --factory-startup --python east_yard_fixes_2026_12_06.py -- "<East Side>/houses" "<East Side>/Villas" [dry]

Backup once per changed file: East Side/backups/<name>_before_yard_2026-12-06.blend. Rerunnable (a rerun finds nothing
left to do, except it re-seats the wood stores at GAP).
"""
import math
import os
import shutil
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import east_house17_declutter as h17                                       # noqa: E402  (registers the add-on)
from cs_environment_elements.core import neighborhood_materials as nm      # noqa: E402
from cs_environment_elements.props import plantation_mats  # noqa: E402,F401  (the C_bed_soil recipe)

GARDEN, SHED, SHRUB = "gravel-kitchen-garden", "woodshed-new-1", "shrub-6"
SOIL = (GARDEN, "gravel-arbor")                            # their gravel faces -> farm soil
YARDS = {"east-house-12": 0.0, "east-house-13": 0.0}      # wood store's rot z wanted (back to +Y, to the hedge)
GAP = 0.25                                                 # wood store's back -> hedge


def soil():
    done = 0
    for name in SOIL:
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        new = nm.ensure("C_bed_soil")
        n = 0
        for s in o.material_slots:
            if s.material and s.material.name.startswith("C_world_gravel"):
                s.material = new
                n += 1
        print("   %s: %d gravel slot(s) -> %s" % (name, n, new.name))
        done += n
    return done > 0


def trim_path7(edge):
    o = bpy.data.objects["path-slabs-7_Path"]
    M = o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(o.data)
    isl = h17.islands(bm)
    dead = [v for i in isl if max((M @ v.co).y for v in i) > edge for v in i]
    n = len(isl)
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="VERTS")
        bm.to_mesh(o.data)
    left = len(h17.islands(bm))
    end = max((M @ v.co).y for v in bm.verts)
    bm.free()
    far = bpy.data.objects["path-slabs-7_Far"]
    Fi = far.matrix_world.inverted()
    for v in far.data.vertices:
        w = far.matrix_world @ v.co
        if w.y > end:
            w.y = end
            v.co = Fi @ w
    bpy.context.view_layer.update()
    print("   path-slabs-7: %d -> %d slabs, ends at y %.2f (gravel from %.2f)" % (n, left, end, edge))


def world_box(o):
    pts = [c.matrix_world @ Vector(v) for c in h17.lod0(o) for v in c.bound_box]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


def seat_shed(rot):
    o = bpy.data.objects[SHED]
    if abs(o.rotation_euler.z % 6.283185 - rot) > 1e-3:
        lo, hi = world_box(o)
        mid = (lo + hi) / 2
        o.rotation_euler.z = rot
        bpy.context.view_layer.update()
        lo, hi = world_box(o)
        o.location += Vector((mid.x - (lo.x + hi.x) / 2, mid.y - (lo.y + hi.y) / 2, 0))     # turned on the spot
        bpy.context.view_layer.update()
        print("   %s turned to rot z %.3f" % (SHED, rot))
    lo, hi = world_box(o)
    own = h17.lod0(o)
    for c in own:
        c.hide_viewport = True                                 # the rays must not hit the store itself
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    best, what = 99.0, None
    for i in range(9):
        x = lo.x + 0.05 + (hi.x - lo.x - 0.1) * i / 8
        for z in (0.3, 1.0, 1.6):
            ok, loc, _n, _i, ob, _m = bpy.context.scene.ray_cast(dg, Vector((x, hi.y - 0.02, z)), Vector((0, 1, 0)),
                                                                 distance=8.0)
            if ok and loc.y - hi.y < best:
                best, what = loc.y - hi.y, ob.name
    for c in own:
        c.hide_viewport = False
    if what is None:
        print("   %s: nothing behind it within 8 m: left" % SHED)
        return
    o.location.y += best - GAP
    bpy.context.view_layer.update()
    print("   %s moved %.2f m back, %.2f m from %s (x %.2f..%.2f)" % (SHED, best - GAP, GAP, what, lo.x, hi.x))


def slab_rects():
    out = []
    for o in bpy.data.objects:
        if o.name.startswith("path-slabs") and o.name.endswith("_Path"):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            for i in h17.islands(bm):
                ps = [o.matrix_world @ v.co for v in i]
                out.append((min(p.x for p in ps), max(p.x for p in ps), min(p.y for p in ps), max(p.y for p in ps)))
            bm.free()
    lo, hi = world_box(bpy.data.objects[GARDEN])
    return out + [(lo.x, hi.x, lo.y, hi.y)]


def shrub_off_slabs(tops, dg, trunks, clear=0.1):
    """free_spot, but the shrub's whole footprint (its ball overhangs its foot) also stays clear of every slab and of
    the gravel bed."""
    o = bpy.data.objects[SHRUB]
    rects = slab_rects()
    lo, hi = world_box(o)

    def free(d):
        return not any(lo.x + d.x - clear < r[1] and hi.x + d.x + clear > r[0] and
                       lo.y + d.y - clear < r[3] and hi.y + d.y + clear > r[2] for r in rects)
    start = o.location.copy()
    r = 0.0
    while r <= h17.REACH:
        k = max(1, int(2 * math.pi * r / h17.STEP))
        for i in range(k):
            a = 2 * math.pi * i / k
            d = Vector((r * math.cos(a), r * math.sin(a), 0))
            if free(d):
                o.location = start + d
                bpy.context.view_layer.update()
                h17.REACH, keep = 0.5, h17.REACH                # then only nudge it off any solid thing there
                h17.free_spot(o, tops, dg, trunks)
                h17.REACH = keep
                print("   %s off the slabs: (%.2f, %.2f) -> (%.2f, %.2f), clear of slabs / gravel: %s" % (
                    SHRUB, start.x, start.y, o.location.x, o.location.y, free(o.location - start)))
                return
        r += h17.STEP
    print("   %s: no spot clear of the slabs within %.1f m: left" % (SHRUB, h17.REACH))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    dry = "dry" in args
    files = []
    for a in args:
        if os.path.isdir(a):
            files += sorted(os.path.join(a, f) for f in os.listdir(a) if f.endswith(".blend"))
        elif a.endswith(".blend"):
            files.append(a)
    for path in files:
        bpy.ops.wm.open_mainfile(filepath=path)
        name = os.path.splitext(os.path.basename(path))[0]
        print("FILE", name)
        changed = soil()
        if name in YARDS:
            edge = world_box(bpy.data.objects[GARDEN])[0].y
            trim_path7(edge)
            h17.LOT = (-1e3, 1e3, -1e3, 1e3)                   # the hedges are obstacles anyway
            h17.NOT_OBSTACLE = ("tree-", "rock-")              # gravel and slabs are obstacles for the shrub
            dg = bpy.context.evaluated_depsgraph_get()
            tops = [o for o in bpy.context.scene.objects if o.parent is None and h17.lod0(o)]
            trunks = [(o.location.x, o.location.y) for o in tops if o.name.startswith("tree-")]
            shrub_off_slabs(tops, dg, trunks)
            seat_shed(YARDS[name])
            changed = True
        if not changed:
            print("   nothing to do")
            continue
        if dry:
            print("   DRY: not saved")
            continue
        bak = os.path.join(os.path.dirname(os.path.dirname(path)), "backups", name + "_before_yard_2026-12-06.blend")
        if not os.path.exists(bak):
            shutil.copy2(path, bak)
            print("   BACKUP", bak)
        bpy.ops.wm.save_mainfile()
        print("   SAVED", path)


if __name__ == "__main__":
    main()
