"""Garden Path panel (under Props; user, 2026-11-30: "can we generate paths on a bezier"): flagstones or rectangular
slabs laid along a curve (props/path_build.py), with LOD1-3.

Workflow: "New Path Curve" adds a Bezier at the 3D cursor with a path on it, or select any curve and Generate. With
Live Update on, the path is laid again while the curve's points are dragged (Edit Mode too), and while the settings
of the path being edited change (while it is selected); its LODs follow a moment later. Every spline of the curve gets a path (forks: the
stones of the later ones stop where an earlier one runs). A point's radius (Alt+S) widens or narrows the path there.

A path is a root empty named path-stones-<n> / path-slabs-<n> (at the curve's start) in its own collection under
"Props" (tagged roomgen_prop), one mesh and a far stand-in under it. Its settings and its curve's name are kept on
the root. Rebuilds refill the same meshes, so they are safe while the curve is in Edit Mode.
"""

import json
import time
from types import SimpleNamespace

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup
from mathutils import Vector

from ..core import neighborhood_materials as nm
from ..core import ui as cs_ui
from . import generated as gen

TAG, KEY, CURVE = "garden_path", "garden_path_settings", "garden_path_curve"
SIG = "garden_path_sig"                 # what the curve looked like when the path was laid
PART = "garden_path_part"
LIVE_DELAY, LOD_DELAY = 0.04, 1.0       # s

# key, label, description, material
STONE_MATS = (
    ("ROCK", "Split Stone", "Grey-beige split sandstone with ochre patches", "C_path_rock"),
    ("SAND", "Warm Sandstone", "The same stone, warmer", "C_path_rock_warm"),
    ("DARK", "Dark Slate", "The same stone, dark grey", "C_path_rock_dark"),
)
SLAB_MATS = (
    ("CONCRETE_LIGHT", "Light Concrete", "Cast pale concrete", "C_planter_concrete_light"),
    ("CONCRETE", "Concrete", "Cast grey concrete", "C_planter_concrete"),
    ("CONCRETE_DARK", "Dark Concrete", "Cast anthracite concrete", "C_planter_concrete_dark"),
    ("LIMESTONE", "Fine Limestone", "Pale textured limestone", "C_limestone_fine"),
    ("TRAVERTINE", "Travertine", "Warm travertine", "C_villa_travertine"),
    ("ROCK", "Split Stone", "Grey-beige split sandstone", "C_path_rock"),
)
for _n, _tint in (("C_path_rock", None), ("C_path_rock_warm", (1.12, 0.98, 0.76)), ("C_path_rock_dark", (0.42, 0.43, 0.45))):
    nm.RECIPES.setdefault(_n, dict(tex="path_rock", scale=1 / 1.5, base=(0.35, 0.32, 0.27), rough=0.85,
                                   **({"tint": _tint} if _tint else {})))
from . import planter_mats      # noqa: E402,F401  (adds the planters' concretes to the recipes)

_loading = False
_due = {}                       # root name -> when to lay it again
_lod_due = {}                   # root name -> when to rebuild its LODs


def _on_setting(self, context):
    """A slider moved: lay the path being edited again (Live Update), if it is the selected one."""
    if _loading or not isinstance(self.id_data, bpy.types.Scene) or not self.live:
        return
    root = edited_path(context)
    if root is not None:
        gen.store(root, TAG, KEY, self, KEYS)
        _queue(root, force=True)


def _on_live(self, context):
    if self.live and self.curve is not None:
        _on_setting(self, context)


def _prop(kind, name, default, **k):
    return kind(name=name, default=default, update=_on_setting, **k)


class PATHGEN_Settings(PropertyGroup):
    curve: PointerProperty(name="Curve", type=bpy.types.Object, poll=lambda self, ob: ob.type == "CURVE",
                           description="The curve the path follows (every spline of it)")
    live: BoolProperty(name="Live Update", default=True, update=_on_live,
                       description="Lay the path again while its curve or its settings change")
    style: _prop(EnumProperty, "Style", "STONES", items=[
        ("STONES", "Stones", "Irregular flagstones fitted to each other"),
        ("SLABS", "Slabs", "Rectangular slabs across the path")])
    width: _prop(FloatProperty, "Width (m)", 1.1, min=0.2, max=8.0, step=5, precision=2,
                 description="Across the path; a curve point's radius (Alt+S in Edit Mode) scales it there")
    ground: _prop(EnumProperty, "Ground", "SCENE", items=[
        ("SCENE", "Scene", "Every stone lies on whatever is under the curve (2 m above it and down); the curve's own "
                           "height where there is nothing"),
        ("CURVE", "Curve", "The ground is at the curve's own height")])
    stone: _prop(FloatProperty, "Stone Size (m)", 0.6, min=0.12, max=3.0, step=5, precision=2)
    joint: _prop(FloatProperty, "Joint (m)", 0.05, min=0.0, max=0.4, step=1, precision=3)
    small: _prop(FloatProperty, "Small Stones", 0.35, min=0.0, max=1.0, subtype="FACTOR",
                 description="How often a small stone is pushed in at the edge")
    slab: _prop(FloatProperty, "Slab Length (m)", 0.35, min=0.08, max=3.0, step=5, precision=2,
                description="Along the path (its other side is the path's width)")
    gap: _prop(FloatProperty, "Gap (m)", 0.14, min=0.0, max=1.0, step=1, precision=3,
               description="Between slabs; evened out so the last slab ends the path, wider in tight bends")
    irregular: _prop(FloatProperty, "Irregular", 0.8, min=0.0, max=1.0, subtype="FACTOR",
                     description="Stones: uneven rows, edges and corners. Slabs: slightly turned and shifted")
    rise: _prop(FloatProperty, "Height (m)", 0.035, min=0.004, max=0.3, step=1, precision=3,
                description="Top of the stones above the ground")
    embed: _prop(FloatProperty, "Depth (m)", 0.06, min=0.0, max=0.5, step=1, precision=3,
                 description="How far the sides go into the ground (more on bumpy ground)")
    stone_mat: _prop(EnumProperty, "Material", "ROCK", items=[m[:3] for m in STONE_MATS])
    slab_mat: _prop(EnumProperty, "Material", "CONCRETE_LIGHT", items=[m[:3] for m in SLAB_MATS])
    seed: _prop(IntProperty, "Seed", 1, min=0)
    length: FloatProperty(name="Length (m)", default=10.0, min=1.0, max=200.0, step=100,
                          description="Length of a new path curve")


KEYS = [k for k in PATHGEN_Settings.__annotations__ if k not in ("curve", "live", "length")]


def _settings(context):
    return context.scene.cs_garden_path


# --------------------------------------------------------------------------
# Finding paths and curves
# --------------------------------------------------------------------------

def roots():
    return [o for o in bpy.data.objects if o.type == "EMPTY" and o.get(TAG)]


def root_for_curve(curve):
    return None if curve is None else next((r for r in roots() if r.get(CURVE) == curve.name), None)


def selected_path(context):
    """The path of the selected object: one of its parts, or its curve."""
    ob = _selected(context)
    if ob is not None and ob.type == "CURVE":
        return root_for_curve(ob)
    while ob is not None and not ob.get(TAG):
        ob = ob.parent
    return ob


def _selected(context):
    """The active object if it is selected (Blender keeps it active after a deselect), else a selected one."""
    obs = context.view_layer.objects
    ob = obs.active
    return ob if ob is not None and (ob.select_get() or ob.mode != "OBJECT") else next(iter(obs.selected), None)


def edited_path(context):
    """The path the panel's settings belong to: the one in Curve, while it is selected."""
    root = root_for_curve(_settings(context).curve)
    return root if root is not None and root == selected_path(context) else None


def target_curve(context):
    """The curve Generate works on: the selected one, the selected path's, or the one in Curve if it has no path."""
    ob, sel, curve = _selected(context), selected_path(context), _settings(context).curve
    if ob is not None and ob.type == "CURVE":
        return ob
    if sel is not None:
        return curve_of(sel)
    return curve if root_for_curve(curve) is None else None


def curve_of(root):
    ob = bpy.data.objects.get(root.get(CURVE, ""))
    return ob if ob is not None and ob.type == "CURVE" else None


def signature(curve):
    """Changes whenever the curve's shape or place does."""
    v = [round(c, 4) for row in curve.matrix_world for c in row]
    for sp in curve.data.splines:
        v.append(sp.use_cyclic_u)
        for p in sp.bezier_points:
            v += [round(c, 4) for q in (p.co, p.handle_left, p.handle_right) for c in q] + [round(p.radius, 3)]
        for p in sp.points:
            v += [round(c, 4) for c in p.co] + [round(p.radius, 3)]
    return str(hash(tuple(v)))


def prefix(g):
    return "path-stones" if g.style == "STONES" else "path-slabs"


def stored(root):
    """The root's own settings, standing in for the panel's."""
    d = {k: PATHGEN_Settings.bl_rna.properties[k].default for k in KEYS}
    d.update({k: v for k, v in json.loads(root.get(KEY, "{}")).items() if k in d})
    return SimpleNamespace(**d)


# --------------------------------------------------------------------------
# Building
# --------------------------------------------------------------------------

def _part(root, label):
    ob = next((o for o in root.children if o.get(PART) == label), None)
    if ob is None:
        name = f"{root.name}_{label}"
        ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        root.users_collection[0].objects.link(ob)
        ob.parent = root
        ob[PART] = label
        ob["roomgen_prop_part"] = True
        ob["lod_keep"] = True
    return ob


def lay(context, root, curve, g):
    """Lay the path (again) into the root's own meshes -> (summary, warnings). No LODs here."""
    from . import path_build as pb
    if curve.mode == "EDIT":
        curve.update_from_editmode()
    geo, far, count, length, warn = pb.build(context, curve, g)
    paths = pb.curve_paths(curve)
    origin = paths[0].pts[0] if paths else curve.matrix_world.translation
    stones = g.style == "STONES"
    root.location = origin
    root[SIG] = signature(curve)
    mats = STONE_MATS if stones else SLAB_MATS
    key = g.stone_mat if stones else g.slab_mat
    mat = nm.ensure(next(m[3] for m in mats if m[0] == key))
    near, dist = _part(root, "Path"), _part(root, "Far")
    for ob, data, crease in ((near, geo, 34.0 if stones else None), (dist, far, None)):
        pb.fill(ob.data, data, Vector(origin), crease)
        if list(ob.data.materials) != [mat]:
            ob.data.materials.clear()
            ob.data.materials.append(mat)
    near["lod_to"] = 1
    near["lod_smooth"] = 34 if stones else 0
    dist["lod_from"], dist["lod_nocull"] = 2, True      # far away only the tops are left
    if dist.get("lod") != -1:
        dist["lod"] = -1
        dist.hide_render = True
        dist.hide_set(True)
    root["path_info"] = f"{length:.1f} m, {count} {'stones' if stones else 'slabs'}, {pb.triangles(geo):,} tris"
    return root["path_info"], warn


def build(context, g, curve, root=None):
    """A new path on the curve, or `root` laid again with g (renamed if its style changed)."""
    from ..core import library, naming
    if root is None:
        name = naming.next_name(prefix(g))
        coll = bpy.data.collections.new(name)
        library.target_collection(context, gen.COLLECTION).children.link(coll)
        coll["roomgen_prop"] = True
        root = bpy.data.objects.new(name, None)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.3
        coll.objects.link(root)
    root[CURVE] = curve.name
    gen.store(root, TAG, KEY, g, KEYS)
    _follow_name(root, g)
    return (root, *lay(context, root, curve, g))


def _follow_name(root, g):
    from ..core import naming
    new = naming.keep_or_next(root.name, prefix(g)) if naming.prefix_of(root.name) else root.name
    if new != root.name:
        old = root.name
        coll = root.users_collection[0]
        root.name = new
        if coll.name == old:
            coll.name = new
        for o in root.children:
            if o.get(PART):
                o.name = o.data.name = f"{new}_{o[PART]}"


# --------------------------------------------------------------------------
# Live update
# --------------------------------------------------------------------------

def _queue(root, force=False):
    if force:
        root[SIG] = ""
    _due.setdefault(root.name, time.time() + LIVE_DELAY)
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=LIVE_DELAY)


def _tick():
    """Lay what has changed; a moment after the last change, rebuild its LODs."""
    now, context = time.time(), bpy.context
    for name in [n for n, t in _due.items() if now >= t]:
        del _due[name]
        root = bpy.data.objects.get(name)
        curve = curve_of(root) if root is not None and root.get(TAG) else None
        if curve is None or context.scene.objects.get(root.name) is None:
            continue
        if curve.mode == "EDIT":
            curve.update_from_editmode()
        if root.get(SIG) == signature(curve):
            continue
        g = stored(root)
        _follow_name(root, g)
        lay(context, root, curve, g)
        if any(o.get("lod", 0) > 0 for o in root.children_recursive):
            _lod_due[root.name] = now + LOD_DELAY
    for name in [n for n, t in _lod_due.items() if now >= t]:
        del _lod_due[name]
        root = bpy.data.objects.get(name)
        if root is not None:
            from ..buildings import lod_ui
            lod_ui.after_build(context, root)
    if _due:
        return LIVE_DELAY
    return 0.25 if _lod_due else None


@persistent
def _on_depsgraph(scene, dg):
    st = getattr(scene, "cs_garden_path", None)
    if st is None or not st.live:
        return
    hit = False
    for u in dg.updates:
        if isinstance(u.id, bpy.types.Curve) or (isinstance(u.id, bpy.types.Object) and u.id.type == "CURVE"):
            hit = True
            break
    if hit:
        for root in roots():
            if root.name not in _due and curve_of(root) is not None:
                _queue(root)


# --------------------------------------------------------------------------
# Operators
# --------------------------------------------------------------------------

def _edit(context, root):
    """The panel <- this path's settings and curve."""
    global _loading
    _loading = True
    try:
        g = _settings(context)
        gen.load(root, KEY, g, KEYS)
        g.curve = curve_of(root)
    finally:
        _loading = False


def _finish(op, context, root, info, warn, select):
    from ..buildings import lod_ui
    lod_ui.after_build(context, root)
    for o in context.selected_objects:
        o.select_set(False)
    select.select_set(True)
    context.view_layer.objects.active = select
    op.report({"WARNING"} if warn else {"INFO"}, "; ".join([f"{root.name}: {info}"] + sorted(set(warn))))
    return {"FINISHED"}


class PATHGEN_OT_new(Operator):
    bl_idname = "path_gen.new_curve"
    bl_label = "New Path Curve"
    bl_description = "Add a gently winding Bezier at the 3D cursor with a path on it: bend it in Edit Mode"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        cu = bpy.data.curves.new("path-curve", "CURVE")
        cu.dimensions = "3D"
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(3)
        L = g.length
        for i, p in enumerate(sp.bezier_points):
            p.co = ((0.0, 0.07, -0.07, 0.0)[i] * L, L * i / 3, 0.0)
            p.handle_left_type = p.handle_right_type = "AUTO"
        ob = bpy.data.objects.new("path-curve", cu)
        context.collection.objects.link(ob)
        ob.location = context.scene.cursor.location
        context.view_layer.update()
        g.curve = ob
        root, info, warn = build(context, g, ob)
        return _finish(self, context, root, info, warn, ob)


class PATHGEN_OT_generate(Operator):
    bl_idname = "path_gen.generate"
    bl_label = "Generate Path"
    bl_description = ("Lay a path along the selected curve (or the one in Curve, if it has none yet); a selected path "
                      "is laid again with these settings")
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return target_curve(context) is not None

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        curve = target_curve(context)
        if curve is None or not curve.data.splines:
            self.report({"WARNING"}, "Select a curve first")
            return {"CANCELLED"}
        g.curve = curve
        root, info, warn = build(context, g, curve, root_for_curve(curve))
        return _finish(self, context, root, info, warn, curve)


class PATHGEN_OT_edit(Operator):
    bl_idname = "path_gen.edit"
    bl_label = "Edit This Path"
    bl_description = "Load the selected path's settings into the panel; with Live Update on, sliders then change it"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_path(context) is not None

    def execute(self, context):
        root = selected_path(context)
        if curve_of(root) is None:
            self.report({"WARNING"}, f"The curve of {root.name} is gone")
            return {"CANCELLED"}
        _edit(context, root)
        return {"FINISHED"}


class PATHGEN_PT_panel(Panel):
    bl_label = "Garden Path"
    bl_options = {"DEFAULT_CLOSED"}
    bl_idname = "PATHGEN_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = cs_ui.CATEGORY
    bl_parent_id = "CSENV_PT_props"

    def draw(self, context):
        g = _settings(context)
        layout = self.layout
        sel, editing = selected_path(context), edited_path(context)
        if sel is None:
            layout.label(text="Settings for the next path", icon="ADD")
        elif editing is None:
            layout.operator("path_gen.edit", icon="GREASEPENCIL", text=f"Edit {sel.name}")
        if editing is not None:
            row = layout.box().row()
            row.label(text=f"Editing {editing.name}", icon="CURVE_PATH")
            row.prop(g, "live", toggle=True)
        row = layout.row(align=True)
        row.operator("path_gen.new_curve", icon="CURVE_BEZCURVE")
        row.prop(g, "length", text="")
        layout.prop(g, "curve")
        layout.row(align=True).prop(g, "style", expand=True)
        c = layout.column(align=True)
        c.prop(g, "width")
        for k in (("stone", "joint", "small") if g.style == "STONES" else ("slab", "gap")):
            c.prop(g, k)
        c.prop(g, "irregular")
        c = layout.column(align=True)
        c.prop(g, "rise")
        c.prop(g, "embed")
        layout.prop(g, "stone_mat" if g.style == "STONES" else "slab_mat")
        row = layout.row(align=True)
        row.label(text="Ground")
        row.prop(g, "ground", expand=True)
        layout.prop(g, "seed")
        big = layout.row()
        big.scale_y = 1.5
        big.operator("path_gen.generate", icon="MOD_ARRAY",
                     text=f"Rebuild {sel.name}" if sel is not None else "Generate Path")
        if editing is not None and editing.get("path_info"):
            layout.label(text=editing["path_info"], icon="INFO")
        gen.draw_lods(layout, context, sel or editing)


classes = (PATHGEN_Settings, PATHGEN_OT_new, PATHGEN_OT_generate, PATHGEN_OT_edit, PATHGEN_PT_panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_garden_path = PointerProperty(type=PATHGEN_Settings)
    if _on_depsgraph not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph)


def unregister():
    if _on_depsgraph in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_on_depsgraph)
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    _due.clear()
    _lod_due.clear()
    del bpy.types.Scene.cs_garden_path
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
