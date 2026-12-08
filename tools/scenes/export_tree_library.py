"""Builds the shared yard-tree variants of tree_library.VARIANTS that live in the opened file (a villa, or Trees/tree-library) (export_valley.py
"trees" runs it once per source file):

    blender -b --factory-startup "<villa>.blend" --python export_tree_library.py

Per variant: its LOD0-2 meshes (nature/core.lod_meshes) and the LOD3 impostor card, at the origin, written as
data/models/valley/trees/tree-lib-<variant>.gltf (+ .bin; pictures in the shared ../textures) with the nodes
tree-lib-<variant>_Crown / _LOD1 / _LOD2 / _LOD3, and its kind (treegen species) + height merged into library.json.
Nothing is saved back into the .blend.
"""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, HERE)
import cs_environment_elements as pkg     # noqa: E402
pkg.register()
from cs_environment_elements.nature import core as tcore   # noqa: E402
import tree_library as L   # noqa: E402

scene = bpy.context.scene
villa = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
os.makedirs(L.LIB_DIR, exist_ok=True)
lib = L.load() if os.path.exists(L.LIB_JSON) else {}
for mat in bpy.data.materials:            # glTF has no bump: the exporter would ship the bark's height map as a normal map
    if not mat.use_nodes or mat.node_tree is None:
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
for variant, (src, tree) in sorted(L.VARIANTS.items()):
    if src.split("/")[-1] != villa:      # a villa name, or a path under the valley folder (tree_library.source_blend)
        continue
    t = bpy.data.objects[tree]
    t.hide_viewport = False
    t.hide_set(False)
    name = L.lib_name(variant)
    height = t.dimensions.z    # as export_house.py measures the trees it maps: before lod_meshes (which leaves it changed)
    meshes = tcore.lod_meshes(t, bpy.context, name)
    if tcore.has_impostor(t):
        mesh, _image = tcore._impostor(t, bpy.context, meshes[0], name)
        meshes.append(mesh)
    objs = []
    for lv, mesh in enumerate(meshes):
        ob = bpy.data.objects.new("%s_%s" % (name, "Crown" if lv == 0 else "LOD%d" % lv), mesh)
        scene.collection.objects.link(ob)
        objs.append(ob)
    for o in scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    out = os.path.join(L.LIB_DIR, name + ".gltf")
    kw = dict(filepath=out, use_selection=True, export_yup=True, export_format="GLTF_SEPARATE",
              export_texture_dir="../textures", export_apply=True, export_extras=False)
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    lib[variant] = {"kind": t.treegen.species, "height": round(height, 3)}
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    print("EXPORTED %s (%s, %.2f m, %d levels)" % (name, t.treegen.species, height, len(meshes)))
with open(L.LIB_JSON, "w", encoding="utf-8") as f:
    json.dump(lib, f, indent=1, sort_keys=True)
