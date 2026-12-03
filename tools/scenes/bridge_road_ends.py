"""One-off (2026-12-03, user, after the river bridge went in): clears the bridge's way in the two road files.

    blender -b "<valey>/East Side/East Side Road and env.blend" --python bridge_road_ends.py -- east
    blender -b "<valey>/West Side (old neighborhood)/West Side Road and env.blend" --python bridge_road_ends.py -- west

east: "remove the broken stairs and let the bridge finish where I am standing": road-main-raster's bank ramp
      (40.5 -> 43.0 m in 12 m of stepped raster cells, from road-curve-main's start at x -104.8) is cut off by a plane
      square to the road at CUT (Blender (-92.0, -17.209), on the flat 42.99 m stretch); the bridge
      (make_river_bridge.py, EAST) now ends there. road-curve-main and the hidden road-follow set are left as they were.
west: "remove this old pole in the middle of the bridge": pole-old-electric-3arm-1 (Blender (-197.1, -39.4), the line's
      last pole, standing on the deck's south lane edge) and its lamp lamp-old-street-1 are deleted, with the
      power-lines wire spans that ran to it from pole-old-electric-3arm-2 (each wire is a loose part of power-lines:
      the parts reaching past x -200 go). pole-old-electric-3arm-2 is now the line's end.
Backups: <side>/backups/<road file>_before_bridge_2026-12-03.blend. Saves the file in place.
"""
import sys

import bmesh
import bpy
from mathutils import Vector

SIDE = sys.argv[sys.argv.index("--") + 1]
CUT = Vector((-92.0, -17.209, 42.992))
CUT_DIR = Vector((2.361, 0.153, 0.0)).normalized()     # road-curve-main's heading there (points 5 -> 6)


def east():
    ob = bpy.data.objects["road-main-raster"]
    me = ob.data
    Mi = ob.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(me)
    before = len(bm.faces)
    co = Mi @ CUT
    no = (Mi.to_3x3() @ CUT_DIR).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no,
                           clear_inner=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges], context="VERTS")
    after = len(bm.faces)
    cut = [ob.matrix_world @ v.co for v in bm.verts if abs((v.co - co).dot(no)) < 1e-3]
    bm.to_mesh(me)
    bm.free()
    me.update()
    near = sorted(cut, key=lambda w: (w - CUT).length)[:3]
    print("EAST road-main-raster: %d -> %d faces; cut edge %d verts, nearest the centre %s"
          % (before, after, len(cut), ["(%.2f, %.2f, %.3f)" % (w.x, w.y, w.z) for w in near]))


def west():
    pole = bpy.data.objects["pole-old-electric-3arm-1"]
    gone = [pole.name] + [c.name for c in pole.children_recursive]
    for o in [pole] + list(pole.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True)
    ob = bpy.data.objects["power-lines"]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    M = ob.matrix_world
    seen, drop = set(), []
    for v in bm.verts:                     # loose parts (one per wire span)
        if v in seen:
            continue
        part, stack = [], [v]
        seen.add(v)
        while stack:
            a = stack.pop()
            part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen:
                    seen.add(b)
                    stack.append(b)
        if max((M @ p.co).x for p in part) > -200.0:
            drop.append(part)
    bmesh.ops.delete(bm, geom=[p for part in drop for p in part], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    print("WEST removed %s; %d wire spans to it" % (", ".join(gone), len(drop)))


east() if SIDE == "east" else west()
bpy.ops.wm.save_mainfile()
print("SAVED", bpy.data.filepath)
