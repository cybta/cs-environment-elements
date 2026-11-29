"""Fences stay editable (user, 2026-11-28: "since we have the path can we keep the fence editable to slide the
doors along the front side?").

Every build keeps its settings on the fence's root empty (root["fence_settings"], JSON) and the outline's name
(root["fence_outline"]). "Edit This Fence" loads them back into the Fences panel; with Live Update on, moving
the door or the gate (side, position, width, hinge, leaves, mailbox) rebuilds that fence in place at once:
same root, name and collection. Its LODs follow a moment after the last change (they take a while), so
dragging a slider stays smooth.
"""

import json
import time

import bpy
from bpy.types import Operator

SKIP = {"rna_type", "name", "outline", "live"}
LOD_DELAY = 1.0          # s after the last live change before the LODs are rebuilt

_loading = False         # settings being loaded: no live rebuilds meanwhile
_lod_due = {}            # root name -> when to rebuild its LODs


def _props(g):
    """Setting names of the panel's settings, or of a plain object standing in for them (scripts)."""
    if hasattr(g, "bl_rna"):
        return [p.identifier for p in g.bl_rna.properties if p.identifier not in SKIP]
    return [k for k in vars(g) if k not in SKIP]


def store(root, g, outline):
    data = {}
    for k in _props(g):
        v = getattr(g, k)
        data[k] = list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v
    root["fence_settings"] = json.dumps(data)
    root["fence_outline"] = outline.name


def stored(root):
    try:
        return json.loads(root.get("fence_settings", ""))
    except ValueError:
        return None


def load(root, g):
    """Panel settings <- the fence's own. -> its outline object (or None)."""
    global _loading
    data = stored(root) or {}
    _loading = True
    try:
        for k, v in data.items():
            try:
                setattr(g, k, v)
            except (AttributeError, TypeError, ValueError):
                pass
        outline = bpy.data.objects.get(root.get("fence_outline", ""))
        if outline is not None:
            g.outline = outline
    finally:
        _loading = False
    return outline


def root_of(ob):
    """The fence root (top empty) an object belongs to, or None."""
    while ob is not None and ob.parent is not None:
        ob = ob.parent
    if ob is not None and ob.type == "EMPTY" and ob.users_collection and \
            any(c.get("roomgen_fence") for c in ob.users_collection):
        return ob
    return None


def root_for_outline(outline):
    """The root of the fence built on this outline, or None."""
    if outline is None:
        return None
    for c in bpy.data.collections:
        if c.get("roomgen_fence") == outline.name:
            return next((o for o in c.objects if o.type == "EMPTY" and o.parent is None), None)
    return None


def rebuild(context, root, g, lods=True):
    """Rebuild a fence in place from the panel settings -> warnings."""
    from . import fence_build as fb
    outline = g.outline or bpy.data.objects.get(root.get("fence_outline", ""))
    chains = fb.outline_chains(outline, context, sync_edit=False) if outline else []
    if not chains:
        return [f"the outline of {root.name} is missing"]
    coll, warnings = fb.build(context, g, outline, chains, root=root)
    part = next((o for o in root.children if o.name.endswith("_Fence")), None)
    if part is not None:
        for o in context.selected_objects:
            o.select_set(False)
        part.select_set(True)
        context.view_layer.objects.active = part
    if lods:
        from . import lod_ui
        lod_ui.after_build(context, root)
    return warnings


def _lod_timer():
    now = time.time()
    for name, due in list(_lod_due.items()):
        if now >= due:
            del _lod_due[name]
            root = bpy.data.objects.get(name)
            st = getattr(bpy.context.scene, "roomgen_lod", None)
            if root is not None and st is not None and st.auto:
                from . import lod
                root["lod_preview"] = int(st.preview)
                lod.build(root)
    return 0.3 if _lod_due else None


def on_live(self, context):
    """Update callback on the door / gate settings: rebuild the fence being edited, LODs a moment later."""
    if _loading or not isinstance(self.id_data, bpy.types.Scene) or not getattr(self, "live", False):
        return
    root = root_for_outline(self.outline)
    if root is None:
        return
    had_lods = any(o.get("lod", 0) > 0 for o in root.children_recursive)
    rebuild(context, root, self, lods=False)
    if not had_lods and root.name not in _lod_due:    # a fence without LODs stays without
        return
    _lod_due[root.name] = time.time() + LOD_DELAY
    if not bpy.app.timers.is_registered(_lod_timer):
        bpy.app.timers.register(_lod_timer, first_interval=0.3)


class FENCEGEN_OT_edit(Operator):
    bl_idname = "fence_gen.edit"
    bl_label = "Edit This Fence"
    bl_description = ("Load the selected fence's own settings into the panel and turn on Live Update: moving its "
                      "door or gate then rebuilds it at once (same name and collection)")
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        root = root_of(context.active_object)
        if root is None:
            self.report({"WARNING"}, "Select a fence (any of its parts) first")
            return {"CANCELLED"}
        if stored(root) is None:
            self.report({"WARNING"}, f"{root.name} was built before fences kept their settings: set the panel "
                                     "up for it and Generate once")
            return {"CANCELLED"}
        g = context.scene.house_gen.fence
        if load(root, g) is None:
            self.report({"WARNING"}, f"The outline of {root.name} is gone")
            return {"CANCELLED"}
        g.live = True
        self.report({"INFO"}, f"Editing {root.name}: move the door / gate, it rebuilds live")
        return {"FINISHED"}


def draw(layout, context, g):
    """Top of the Fences panel: the fence being edited, or an Edit button for the selected one."""
    editing = root_for_outline(g.outline)
    sel = root_of(context.active_object)
    if sel is not None and sel != editing:
        layout.operator("fence_gen.edit", icon="GREASEPENCIL", text=f"Edit {sel.name}")
    if editing is not None:
        box = layout.box()
        row = box.row()
        row.label(text=f"Editing {editing.name}", icon="MOD_LATTICE")
        row.prop(g, "live", text="Live Update", toggle=True)
        if editing.get("roomgen_hand_edited"):
            box.label(text="Hand edits to this fence are lost on rebuild", icon="ERROR")


classes = (FENCEGEN_OT_edit,)
