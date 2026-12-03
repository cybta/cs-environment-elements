"""The modern playground (user, 2026-12-01, after their picture: red plastic, blue posts, yellow rails): Props > New >
Playground. Geometry in playground_new/: pg_kit.py (meshes, materials), tower.py, games.py. From the picture: the tower
with its spiral and double slides, the swings, the merry-go-round, the spring rider; added in its style: a slide, a
seesaw, monkey bars, a climbing dome. No platforms or sand (they come with the sand area).

Each piece is an empty with, all on one palette (C_playground_new), steel and the chain's cutout:
  <piece>_Fixed / <piece>_<part>   LOD0; moving parts have their origin on their pivot
  <piece>_Mid, <piece>_Far         the whole piece with fewer sides: LOD1, LOD2-3
Saves props/assets/playground/playground_new.blend.
    blender -b --factory-startup --python build_playground_new.py      (-- render: previews into render/ too)
"""
import os
import sys

import bpy

sys.dont_write_bytecode = True
bpy.ops.wm.read_factory_settings(use_empty=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "playground_new")]
import pkg_props as pp   # noqa: E402
import games             # noqa: E402
import pg_kit            # noqa: E402

TEX = os.path.join(pp.ASSETS, "playground", "textures")
pg_kit.textures(TEX)
mats = pg_kit.materials(TEX)
coll = bpy.context.scene.collection
tris = lambda ob: sum(len(p.vertices) - 2 for p in ob.data.polygons)
roots = {}
for name, make in games.PIECES.items():
    root = bpy.data.objects.new(name, None)
    root.empty_display_size = .3
    coll.objects.link(root)
    parts, log = make(), []

    def add(label, mesh, origin=(0, 0, 0), **props):
        ob = mesh.build(f"{name}_{label}", mats, coll, origin)
        ob.parent = root
        for k, v in dict(props, roomgen_prop_part=True, lod_keep=True, lod_normals=True).items():
            ob[k] = v
        if props.get("lod_from"):                           # a far stand-in: never shown at LOD0
            ob["lod"] = -1
            ob.hide_render = True
        log.append(f"{label} {tris(ob)}")
        return ob
    for label, (draw, origin) in parts.items():
        m = pg_kit.Mesh(0)
        draw(m)
        add(label or "Fixed", m, origin, lod_to=0)
    for lod, label, props in ((1, "Mid", dict(lod_from=1, lod_to=1)), (2, "Far", dict(lod_from=2))):
        m = pg_kit.Mesh(lod)
        for draw, _origin in parts.values():
            draw(m)
        add(label, m, **props)
    obs = [o for o in root.children if not o.get("lod_from")]
    pts = [o.matrix_basis @ v.co for o in obs for v in o.data.vertices]
    print("PIECE", name, log, "size", [round(max(p[k] for p in pts) - min(p[k] for p in pts), 2) for k in range(3)],
          "lowest", round(min(p.z for p in pts), 3))
    roots[name] = root
pp.save(os.path.join(pp.ASSETS, "playground", "playground_new.blend"))

if "render" in sys.argv:
    at = {"PlayTowerNew": (0, 0), "SwingSetNew": (5.4, 0), "MerryGoRoundNew": (9.2, 0), "SpringRiderNew": (11.3, 0),
          "SlideNew": (2, -7), "SeesawNew": (5, -7), "MonkeyBarsNew": (8.6, -7), "ClimbingDomeNew": (12.4, -7), "SandboxNew": (16.4, -7)}
    for k, (x, y) in at.items():
        roots[k].location = (x, y, 0)
    shots = [("pg_all.png", (5.2, -22, 5.2), (5.4, -2.5, 1.0), 42), ("pg_tower.png", (-1.2, -6.4, 2.2), (-.05, -.4, 1.75), 32),
             ("pg_tower_back.png", (4.6, 5.2, 3.6), (0, 0, 1.6), 32), ("pg_ref.png", (8.4, -5.6, 1.7), (8.2, 0, .85), 30),
             ("pg_new.png", (7, -13.6, 2.6), (7.2, -7, .75), 30), ("pg_rider.png", (9.9, -2.1, 1.1), (11.2, 0, .5), 38),
             ("pg_spiral.png", (-5.2, -3.6, 2.6), (-1.2, -.3, 1.4), 32), ("pg_dome.png", (12.6, -12.2, 2.2), (12.2, -7, .6), 32),
             ("pg_sandbox.png", (16.4, -11.8, 2.6), (16.4, -7, .1), 34), ("pg_slide.png", (4.6, -4.6, 1.9), (2, -6.8, 1.0), 28), ("pg_double.png", (2.2, -5.6, 1.9), (1.4, -.6, 1.0), 38)]
    pp.render(shots, ground=(-30, -30, 40, 30), samples=24, size=(1300, 750))
    for o in bpy.data.objects:
        if o.parent and o.type == "MESH":
            o.hide_render = not o.name.endswith("_Far")
    cam = bpy.context.scene.camera
    cam.location, bpy.data.objects["CamTarget"].location, cam.data.lens = shots[0][1], shots[0][2], 42
    bpy.context.scene.render.filepath = os.path.join(HERE, "render", "pg_far.png")
    bpy.ops.render.render(write_still=True)
print("PLAYGROUND DONE")
