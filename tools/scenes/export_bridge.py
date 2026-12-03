"""Exports the valley's river bridge (make_river_bridge.py) to the game. Run by export_valley.py bridge, or:

    blender -b --factory-startup "Bridge/river-bridge.blend" --python export_bridge.py -- <out .gltf> <texture dir>

Every bridge root in the file (an empty with bridge_style, in world coordinates: it lands in the game where it stands
in Blender) with its LOD0 meshes and its LOD1-3; not the far stand-ins (lod = -1, used only to build the LODs), not
the path curve, not the terrain context. glTF SEPARATE, pictures in the shared texture dir, like the houses.
In Godot, ValleyBridge (scripts/world/valley_bridge.gd) loads it. Nothing is saved back into the .blend.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import cs_environment_elements as pkg     # noqa: E402
pkg.register()

OUT, TEX = sys.argv[sys.argv.index("--") + 1:][:2]

roots = [o for o in bpy.data.objects if o.get("bridge_style") and o.parent is None]
if not roots:
    print("ERROR no bridge in %s" % bpy.data.filepath)
    sys.exit(1)

for mat in bpy.data.materials:            # glTF has no bump (see export_house.py)
    if mat.library or not mat.use_nodes or mat.node_tree is None:
        continue
    links = mat.node_tree.links
    for ln in list(links):
        if ln.from_node.bl_idname != "ShaderNodeBump" or ln.to_socket.name != "Normal":
            continue
        src = ln.from_node.inputs["Normal"].links
        to = ln.to_socket
        links.remove(ln)
        if src:
            links.new(src[0].from_socket, to)

scene = bpy.context.scene
bpy.ops.object.select_all(action="DESELECT")
objs = []
for r in roots:
    for o in [r] + list(r.children_recursive):
        if o.get("lod", 0) == -1:          # a far stand-in: only an input of the LODs
            continue
        if o.name not in scene.objects:    # a LOD lod.build left out of the scene
            scene.collection.objects.link(o)
        o.hide_viewport = False
        o.hide_render = False
        o.hide_set(False)
        o.select_set(True)
        objs.append(o)
sys.path.insert(0, HERE)
import export_uv_math   # noqa: E402
baked = export_uv_math.bake(objs)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
kw = dict(filepath=OUT, use_selection=True, export_yup=True, export_format="GLTF_SEPARATE", export_texture_dir=TEX,
          export_apply=True, export_extras=False)
try:
    bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
print("EXPORTED %s: %d bridge(s), %d objects; UV math baked %s"
      % (os.path.basename(OUT), len(roots), len(objs), baked))
