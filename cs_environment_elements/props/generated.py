"""Shared by the generated props (pool.py, pergola.py): a root empty in its own collection under "Props" (tagged
roomgen_prop, so buildings/lod.py builds LOD1-3 for it like for a building), the meshes under it, the settings kept on
the root as JSON so they can be loaded back into the panel, rebuilt in place.
"""

import json

import bpy

COLLECTION = "Props"


def selected(context, tag):
    """The generated root (custom property `tag`) the active object belongs to, or None."""
    ob = context.active_object
    while ob is not None and ob.parent is not None:
        ob = ob.parent
    return ob if ob is not None and ob.get(tag) else None


def clear(root):
    """Empty a root for a rebuild: its LODs and meshes go, the root and its collection stay."""
    from ..buildings import lod
    lod.clear(root)
    for ob in list(root.children_recursive):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)


def root_for(context, name=None, root=None):
    """A new root named `name` at the 3D cursor in a new collection, or `root` emptied for a rebuild (renamed to
    `name` if given)."""
    from ..core import library
    if root is not None:
        clear(root)
        if name and name != root.name:
            root.name = root.users_collection[0].name = name
        return root
    coll = bpy.data.collections.new(name)
    library.target_collection(context, COLLECTION).children.link(coll)
    coll["roomgen_prop"] = True
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = "PLAIN_AXES"
    coll.objects.link(root)
    root.location = context.scene.cursor.location
    return root


def add_meshes(root, objects, mats):
    """objects: [(label, Parts with .smooth, custom properties for lod.py)] -> mesh objects under root. A stand-in
    (lod_from) is hidden."""
    from ..buildings import bridge_geom as bg
    coll = root.users_collection[0]
    for label, parts, props in objects:
        ob = bg.to_object(parts, f"{root.name}_{label}", mats, coll, root, parts.smooth)
        del ob["roomgen_bridge_part"]
        ob["roomgen_prop_part"] = True
        for k, v in props.items():
            ob[k] = v
        if props.get("lod_from"):                      # a far stand-in: never shown at LOD0 (as bridge.py)
            ob["lod"] = -1
            ob.hide_render = True
            ob.hide_set(True)


def store(root, tag, key, settings, keys):
    """Mark the root (custom property `tag`) and keep the settings as JSON in root[key]."""
    root[tag] = True
    root[key] = json.dumps({k: (list(v) if not isinstance(v, (int, float, str, bool)) else v)
                            for k in keys for v in [getattr(settings, k)]})


def load(root, key, settings, keys):
    for k, v in json.loads(root.get(key, "{}")).items():
        if k in keys:
            try:
                setattr(settings, k, v)
            except (TypeError, ValueError):
                pass


def finish(op, context, root, info):
    """LODs (if on), select the root, report."""
    from ..buildings import lod_ui
    lod_ui.after_build(context, root)
    for o in context.selected_objects:
        o.select_set(False)
    root.select_set(True)
    context.view_layer.objects.active = root
    op.report({"INFO"}, f"{root.name}: {info}")
    return {"FINISHED"}


def draw_lods(layout, context, root):
    if root is not None and "lod0_tris" in root:
        layout.label(text="  /  ".join(f"LOD{i} {root.get(f'lod{i}_tris', 0):,}" for i in range(4)), icon="MESH_DATA")
    lod = context.scene.roomgen_lod
    row = layout.row(align=True)
    row.prop(lod, "auto", text="LODs on Generate")
    row.operator("lod_gen.build", text="Build LODs", icon="MOD_DECIM").everything = False
    layout.row(align=True).prop(lod, "preview", expand=True)
