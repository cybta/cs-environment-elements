"""Bridges section of the generator panel: settings, the path curve, Generate / Rebuild, panel.

Workflow: "New Bridge Curve" adds a Bezier of the chosen length at the 3D cursor (edit its points and handles
to bend it, raise or lower them to ramp or hump the deck; "Set Length" stretches it back to the length), then
Generate. The bridge follows the curve: the road's centre line (modern) or the top of the boards along the
middle (wooden) runs exactly on it. Piers / pile bents are spread evenly, as many as the span setting needs,
and reach down to the ground under them (the scene's own ground, or a flat floor a set height below).

A bridge is a root empty (named bridge-modern-<n> / bridge-old-<n>, at the curve's start) in its own collection
(tagged roomgen_bridge = the curve's name) with its meshes under it, and gets LOD1-3 like every building
(lod.py). Generating again on a curve that has a bridge rebuilds that one in place. The settings it was built
with are kept on the root ("Load Settings" brings them back to the panel).
"""

import json
import random

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, PropertyGroup
from mathutils import Vector

from . import bridge_path as bp

COLLECTION = "Bridges"


def _curve_poll(self, ob):
    return ob.type == "CURVE"


class BRIDGEGEN_Settings(PropertyGroup):
    style: EnumProperty(name="Style", default="MODERN", items=[
        ("MODERN", "Modern", "Concrete road bridge: asphalt lanes, sidewalks, steel railings, lamps, piers"),
        ("OLD", "Old Wooden", "Weathered timber trestle: boards on stringers, pile bents, a plain railing"),
    ])
    curve: PointerProperty(name="Path", type=bpy.types.Object, poll=_curve_poll,
                           description="The curve the bridge follows (its first spline): the road's centre line, "
                                       "at road height")
    length: FloatProperty(name="Length (m)", default=30.0, min=4.0, max=500.0, step=100,
                          description="Length of a new bridge curve; 'Set Length' stretches the path to it")
    ground: EnumProperty(name="Ground", default="SCENE", items=[
        ("SCENE", "Scene", "Piers stand on whatever is under them (terrain, river bed); water and bridges are "
                           "passed through"),
        ("DEPTH", "Fixed Height", "Piers stand on a flat ground the height below the deck's lowest point"),
    ])
    drop: FloatProperty(name="Height (m)", default=6.0, min=0.5, max=80.0, step=50,
                        description="Ground this far below the deck's lowest point (Fixed Height, and wherever "
                                    "the scene has nothing under the bridge)")
    seed: IntProperty(name="Seed", default=1, min=0)

    # Modern
    lanes: EnumProperty(name="Traffic", default="TWO_WAY", items=[
        ("TWO_WAY", "Two-Way", "Two lanes, one each way, with a centre line"),
        ("ONE_WAY", "One-Way", "One lane, with arrows painted toward the curve's end"),
    ])
    lane_width: FloatProperty(name="Lane Width (m)", default=3.5, min=2.5, max=5.0, step=10)
    sidewalks: EnumProperty(name="Sidewalks", default="BOTH", items=[
        ("BOTH", "Both", "A sidewalk on each side"), ("LEFT", "Left", "Only on the left (looking along the curve)"),
        ("RIGHT", "Right", "Only on the right"), ("NONE", "None", "No sidewalks: safety barriers at the road edges"),
    ])
    sidewalk_width: FloatProperty(name="Sidewalk Width (m)", default=1.8, min=0.8, max=4.0, step=10)
    centre_line: EnumProperty(name="Centre Line", default="DASHED", items=[
        ("DASHED", "Dashed", "Overtaking allowed"), ("SOLID", "Solid", "One solid line"),
        ("DOUBLE", "Double", "Two solid lines"),
    ])
    arrows: BoolProperty(name="Arrows", default=True, description="Direction arrows on a one-way bridge")
    deck_depth: FloatProperty(name="Deck Depth (m)", default=1.4, min=0.9, max=4.0, step=10,
                              description="From the road surface down to the underside of the box girder")
    span: FloatProperty(name="Max Span (m)", default=25.0, min=8.0, max=60.0, step=100,
                        description="Longest stretch between two supports: piers are added as needed")
    lamps: BoolProperty(name="Street Lamps", default=True)
    lamp_spacing: FloatProperty(name="Lamp Spacing (m)", default=25.0, min=8.0, max=60.0, step=100,
                                description="Most distance between two lamps (they alternate sides)")

    # Old wooden
    width: FloatProperty(name="Deck Width (m)", default=3.0, min=1.2, max=6.0, step=10)
    plank_width: FloatProperty(name="Board Width (m)", default=0.2, min=0.1, max=0.35, step=1)
    gap: FloatProperty(name="Board Gap (m)", default=0.015, min=0.0, max=0.05, step=0.1)
    missing: FloatProperty(name="Missing Boards", default=0.03, min=0.0, max=0.3, subtype="FACTOR")
    wear: FloatProperty(name="Wear", default=0.4, min=0.0, max=1.0, subtype="FACTOR",
                        description="How much the boards sag, the posts and piles lean and the rails have broken")
    bent_spacing: FloatProperty(name="Bent Spacing (m)", default=3.0, min=1.5, max=6.0, step=10,
                                description="Most distance between two pile bents")
    pile_radius: FloatProperty(name="Pile Radius (m)", default=0.12, min=0.06, max=0.3, step=1)
    rail_height: FloatProperty(name="Railing Height (m)", default=1.0, min=0.6, max=1.5, step=5)
    curbs: BoolProperty(name="Wheel Guards", default=True, description="Square timbers along both deck edges")


KEYS = [k for k in BRIDGEGEN_Settings.__annotations__ if k != "curve"]


def _settings(context):
    return context.scene.house_gen.bridge


def _top(ob):
    while ob is not None and ob.parent is not None:
        ob = ob.parent
    return ob


def selected_bridge(context):
    ob = _top(context.active_object)
    return ob if ob is not None and ob.get("bridge_style") else None


def root_for_curve(curve):
    return next((o for o in bpy.data.objects if o.get("bridge_style") and o.get("bridge_curve") == curve.name
                 and o.parent is None), None)


def _path_curve(context):
    g = _settings(context)
    ob = context.active_object
    if ob is not None and ob.type == "CURVE" and not ob.get("roomgen_bridge_part"):
        return ob
    if g.curve is not None:
        return g.curve
    root = selected_bridge(context)
    return bpy.data.objects.get(root.get("bridge_curve", "")) if root is not None else None


def _select_only(context, ob):
    for o in context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    context.view_layer.objects.active = ob


def _clear(root):
    from . import lod
    lod.clear(root)
    for ob in list(root.children_recursive):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)


def build(context, g, curve, name=None, root=None):
    """(Re)build the bridge along `curve` -> (root, summary). With `root` it is rebuilt in place (same name and
    collection)."""
    from . import bridge_geom as bg, bridge_modern, bridge_wood
    from ..core import library

    pts = bp.curve_points(curve, context)
    if len(pts) < 2:
        raise ValueError(f"'{curve.name}' has no spline to follow")
    path = bp.Path(pts)
    if path.length < 2.0:
        raise ValueError(f"'{curve.name}' is only {path.length:.1f} m long")
    if root is not None:
        coll = root.users_collection[0]
        _clear(root)
    else:
        coll = bpy.data.collections.new(name)
        library.target_collection(context, COLLECTION).children.link(coll)
        root = bpy.data.objects.new(name, None)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 2.0
        coll.objects.link(root)
    coll["roomgen_bridge"] = curve.name
    origin = path.pts[0].copy()
    root.parent = None
    root.location, root.rotation_euler, root.scale = origin, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
    context.view_layer.update()

    ground = bp.Ground(context, path, g.ground, g.drop, skip={curve.name})
    rng = random.Random(g.seed)
    name = root.name
    kind = bridge_modern if g.style == "MODERN" else bridge_wood
    b = kind.build(g, path, ground, rng)
    mats = kind.materials()
    for label, parts, props in b.objects:              # meshes by what the LODs do with them (lod.py)
        ob = bg.to_object(parts, f"{name}_{label}", mats, coll, root, parts.smooth, origin)
        for k, v in props.items():
            ob[k] = v
        if props.get("lod_from"):                      # a far stand-in: never shown at LOD0
            ob["lod"] = -1
            ob.hide_render = True
            ob.hide_set(True)
    root["bridge_style"] = g.style
    root["bridge_curve"] = curve.name
    root["bridge_settings"] = json.dumps({k: getattr(g, k) for k in KEYS})
    root["bridge_length"] = round(path.length, 2)
    return root, f"{path.length:.1f} m, " + ", ".join(b.notes)


def _prefix(g):
    return "bridge-modern" if g.style == "MODERN" else "bridge-old"


# --------------------------------------------------------------------------
# Operators
# --------------------------------------------------------------------------

class BRIDGEGEN_OT_new_curve(Operator):
    bl_idname = "bridge_gen.new_curve"
    bl_label = "New Bridge Curve"
    bl_description = ("Add a Bezier path of the set length at the 3D cursor, running along +Y; move its middle point "
                      "or handles to bend it, raise points to ramp the deck")
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        cu = bpy.data.curves.new("Bridge Path", "CURVE")
        cu.dimensions = "3D"
        cu.resolution_u = 24
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(2)
        for i, b in enumerate(sp.bezier_points):
            b.co = (0.0, g.length * i / 2, 0.0)
            b.handle_left_type = b.handle_right_type = "AUTO"
        ob = bpy.data.objects.new("Bridge Path", cu)
        context.collection.objects.link(ob)
        ob.location = context.scene.cursor.location
        ob.show_in_front = True
        g.curve = ob
        _select_only(context, ob)
        return {"FINISHED"}


class BRIDGEGEN_OT_set_length(Operator):
    bl_idname = "bridge_gen.set_length"
    bl_label = "Set Length"
    bl_description = "Stretch or shrink the path (seen from above, round its first point) to the set length"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        g = _settings(context)
        ob = _path_curve(context)
        if ob is None or ob.type != "CURVE":
            self.report({"WARNING"}, "Pick or select a bridge path curve first")
            return {"CANCELLED"}
        if ob.mode == "EDIT":
            bpy.ops.object.mode_set(mode="OBJECT")
        M, Mi = ob.matrix_world, ob.matrix_world.inverted()
        for _ in range(4):                                       # handles change length a little: settle
            now = bp.Path(bp.curve_points(ob, context)).length
            if now < 1e-6 or abs(now - g.length) < 1e-3:
                break
            f = g.length / now
            sp = ob.data.splines[0]
            pts = sp.bezier_points if sp.type == "BEZIER" else sp.points
            first = M @ Vector(pts[0].co[:3])

            def scaled(co):
                w = M @ Vector(co[:3])
                d = w - first
                return Mi @ Vector((first.x + d.x * f, first.y + d.y * f, w.z))

            for p in pts:
                if sp.type == "BEZIER":
                    p.co, p.handle_left, p.handle_right = scaled(p.co), scaled(p.handle_left), scaled(p.handle_right)
                else:
                    p.co = (*scaled(p.co), p.co[3])
        ob.data.update_tag()
        self.report({"INFO"}, f"{ob.name}: {bp.Path(bp.curve_points(ob, context)).length:.2f} m")
        return {"FINISHED"}


def _run(op, context, name=None, root=None):
    from . import lod_ui
    g = _settings(context)
    curve = _path_curve(context)
    if curve is None:
        op.report({"WARNING"}, "Add a bridge curve first (New Bridge Curve), or pick one as the Path")
        return {"CANCELLED"}
    if context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    g.curve = curve
    root = root or root_for_curve(curve)
    if root is not None:
        from ..core import naming
        new = naming.keep_or_next(root.name, _prefix(g))     # style changed: the next name for the new style
        if new != root.name:
            from . import lod
            lod.clear(root)                                  # its "<name> LODs" collection goes by the old name
            root.name = root.users_collection[0].name = new
    else:
        from ..core import naming
        name = name or naming.next_name(_prefix(g))
    try:
        root, info = build(context, g, curve, name=name, root=root)
    except ValueError as e:
        op.report({"WARNING"}, str(e))
        return {"CANCELLED"}
    lod_ui.after_build(context, root)
    _select_only(context, root)
    op.report({"INFO"}, f"{root.name}: {info}")
    return {"FINISHED"}


class BRIDGEGEN_OT_generate(Operator):
    bl_idname = "bridge_gen.generate"
    bl_label = "Generate Bridge"
    bl_description = ("Build a bridge along the path curve, named bridge-<style>-<n>; a curve that already has a "
                      "bridge gets it rebuilt in place")
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        return _run(self, context)


class BRIDGEGEN_OT_rebuild(Operator):
    bl_idname = "bridge_gen.rebuild"
    bl_label = "Rebuild Selected"
    bl_description = "Rebuild the selected bridge along its own curve with the settings shown"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_bridge(context) is not None

    def execute(self, context):
        root = selected_bridge(context)
        curve = bpy.data.objects.get(root.get("bridge_curve", ""))
        if curve is None:
            self.report({"WARNING"}, f"{root.name}: its curve '{root.get('bridge_curve')}' is gone")
            return {"CANCELLED"}
        _settings(context).curve = curve
        _select_only(context, curve)
        return _run(self, context, root=root)


class BRIDGEGEN_OT_load(Operator):
    bl_idname = "bridge_gen.load"
    bl_label = "Load Settings"
    bl_description = "Put the selected bridge's settings (and its curve) back in the panel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_bridge(context) is not None

    def execute(self, context):
        root = selected_bridge(context)
        g = _settings(context)
        for k, v in json.loads(root.get("bridge_settings", "{}")).items():
            if k in KEYS:
                try:
                    setattr(g, k, v)
                except (TypeError, ValueError):
                    pass
        g.curve = bpy.data.objects.get(root.get("bridge_curve", ""))
        return {"FINISHED"}


class BRIDGEGEN_OT_randomize(Operator):
    bl_idname = "bridge_gen.randomize"
    bl_label = "New Seed"
    bl_description = "Pick a new seed and rebuild the selected bridge (or the path's bridge)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        _settings(context).seed = random.randint(0, 99999)
        if selected_bridge(context) is not None:
            return bpy.ops.bridge_gen.rebuild()
        return bpy.ops.bridge_gen.generate()


# --------------------------------------------------------------------------
# Panel section (drawn by the generator panel when Section = Bridges)
# --------------------------------------------------------------------------

def draw(layout, context):
    g = _settings(context)
    layout.row(align=True).prop(g, "style", expand=True)

    box = layout.box()
    box.label(text="Path", icon="CURVE_BEZCURVE")
    box.prop(g, "curve", text="")
    row = box.row(align=True)
    row.prop(g, "length")
    row.operator("bridge_gen.set_length", text="", icon="ARROW_LEFTRIGHT")
    box.operator("bridge_gen.new_curve", icon="CURVE_BEZCURVE")
    curve = _path_curve(context)
    if curve is not None:
        pts = bp.curve_points(curve, context)
        if len(pts) > 1:
            box.label(text=f"{curve.name}: {bp.Path(pts).length:.1f} m", icon="INFO")
    row = box.row(align=True)
    row.prop(g, "ground", expand=True)
    box.prop(g, "drop")

    box = layout.box()
    if g.style == "MODERN":
        box.label(text="Road", icon="AUTO")
        box.row(align=True).prop(g, "lanes", expand=True)
        c = box.column(align=True)
        c.prop(g, "lane_width")
        if g.lanes == "TWO_WAY":
            c.prop(g, "centre_line")
        else:
            c.prop(g, "arrows")
        box.label(text="Sidewalks")
        box.row(align=True).prop(g, "sidewalks", expand=True)
        if g.sidewalks != "NONE":
            box.prop(g, "sidewalk_width")
        box = layout.box()
        box.label(text="Structure")
        c = box.column(align=True)
        c.prop(g, "deck_depth")
        c.prop(g, "span")
        row = box.row(align=True)
        row.prop(g, "lamps")
        sub = row.row(align=True)
        sub.enabled = g.lamps
        sub.prop(g, "lamp_spacing", text="Every")
    else:
        box.label(text="Deck")
        c = box.column(align=True)
        for p in ("width", "plank_width", "gap", "missing", "wear"):
            c.prop(g, p, slider=p in ("missing", "wear"))
        box = layout.box()
        box.label(text="Bents & Railing")
        c = box.column(align=True)
        for p in ("bent_spacing", "pile_radius", "rail_height"):
            c.prop(g, p)
        box.prop(g, "curbs")
        row = layout.row(align=True)
        row.prop(g, "seed")
        row.operator("bridge_gen.randomize", text="", icon="FILE_REFRESH")

    layout.separator()
    big = layout.row()
    big.scale_y = 1.6
    big.operator("bridge_gen.generate", icon="ADD")
    if selected_bridge(context) is not None:
        row = layout.row(align=True)
        row.operator("bridge_gen.rebuild", icon="FILE_REFRESH")
        row.operator("bridge_gen.load", icon="IMPORT")


classes = (BRIDGEGEN_Settings, BRIDGEGEN_OT_new_curve, BRIDGEGEN_OT_set_length, BRIDGEGEN_OT_generate,
           BRIDGEGEN_OT_rebuild, BRIDGEGEN_OT_load, BRIDGEGEN_OT_randomize)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
