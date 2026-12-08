"""Wind preview for the trees (2026-12-08): the trees sway in the viewport while the timeline plays.

The same wind as the game's tree shader (Carpentry Simulator, data/models/nature/trees/tree_wind.gdshaderinc), with the
same numbers, so what moves here moves the same way there. Keep the two in step. It is a smooth function of each
vertex's place in the tree (metres from the tree's origin, world axes), so bark, twigs and leaf cards that touch move
together and the mesh needs no wind data:
  1. trunk: leans with the gust and rocks a little, more the higher up (h^2 / (1 + h / 8)),
  2. branches: a slow wave through the crown, more the farther from the trunk (up to 6 m out),
  3. leaves: a fast flutter along the card's normal.
The formula is written in the game's axes (Y up, Z = -Blender Y) so a direction means the same in both.

Scene > Tree Generator > Wind: "Preview Wind" adds a "Wind" Geometry Nodes modifier (group TreeGen_Wind) at the end of
every tree in the file and takes it off again. It realises the foliage instances (to flutter them), so it is paused
whenever the add-on measures or exports a tree (core.solve_budget, core.lod_meshes): the export never carries it.
"""

import math
from contextlib import contextmanager

import bpy
from bpy.props import BoolProperty, FloatProperty

from .nodes import _Builder, _layout

GROUP_NAME = "TreeGen_Wind"
VERSION = 1
MODIFIER = "Wind"
TAU = 2.0 * math.pi

# (property / socket name, label, default, min, max, description): the game shader's uniforms and defaults.
KNOBS = (
    ("strength", "Strength", 1.0, 0.0, 3.0, "0 = still. Multiplies everything below (game: wind_strength)"),
    ("direction", "Direction", 0.0, -math.pi, math.pi,
     "Where the wind blows to: 0 = +X, 90 deg = -Y (game: wind_direction, its angle in the X / Z plane)"),
    ("gust_period", "Gust Period", 7.0, 1.0, 30.0, "Seconds between two gusts"),
    ("gust_length", "Gust Length", 40.0, 1.0, 200.0, "Metres between two gusts on the ground"),
    ("trunk_bend", "Trunk Bend", 0.006, 0.0, 0.05,
     "Trunk lean: a 9 m tree's top moves ~0.13 m in a full gust, a 23 m one ~0.45 m"),
    ("branch_sway", "Branch Sway", 0.08, 0.0, 0.5, "Metres a branch tip 6 m or more from the trunk sways"),
    ("branch_speed", "Branch Speed", 0.45, 0.0, 3.0, "Branch waves a second"),
    ("leaf_flutter", "Leaf Flutter", 0.02, 0.0, 0.2, "Metres a leaf card flutters"),
    ("flutter_speed", "Flutter Speed", 2.2, 0.0, 8.0, "Leaf flutters a second"),
)


# ----------------------------------------------------------------------------
# Node group
# ----------------------------------------------------------------------------
class _Wind(_Builder):
    def vec(self, op, a, b=None, label=None):
        node = self.node("ShaderNodeVectorMath", label, operation=op)
        for socket, value in zip(node.inputs, (a, b)):
            if value is not None:
                self.put(socket, value)
        return node.outputs[1] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else node.outputs[0]

    def scale(self, v, s):
        node = self.node("ShaderNodeVectorMath", operation="SCALE")
        self.put(node.inputs[0], v)
        self.put(node.inputs["Scale"], s)
        return node.outputs[0]

    def xyz(self, x, y, z):
        node = self.node("ShaderNodeCombineXYZ")
        for socket, value in zip(node.inputs, (x, y, z)):
            self.put(socket, value)
        return node.outputs[0]

    def split(self, v):
        node = self.node("ShaderNodeSeparateXYZ")
        self.put(node.inputs[0], v)
        return node.outputs

    def to_game(self, v):
        """Blender (x, y, z up) -> game (x, y up, z = -y)."""
        x, y, z = self.split(v)
        return self.xyz(x, z, self.math("MULTIPLY", y, -1.0))

    def to_blender(self, v):
        x, y, z = self.split(v)
        return self.xyz(x, self.math("MULTIPLY", z, -1.0), y)

    def m(self, *ops):
        """Chain: m(a, ("MULTIPLY", b), ("ADD", c)) = (a * b) + c."""
        value = ops[0]
        for op in ops[1:]:
            value = self.math(op[0], value, *op[1:])
        return value

    def sin(self, value):
        return self.math("SINE", value)


def _interface(group):
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for _key, label, default, low, high, desc in KNOBS:
        socket = group.interface.new_socket(name=label, in_out="INPUT", socket_type="NodeSocketFloat")
        socket.default_value, socket.min_value, socket.max_value = default, low, high
        socket.description = desc


def _build(group):
    b = _Wind(group)
    _interface(group)
    gin = b.node("NodeGroupInput").outputs
    gout = b.node("NodeGroupOutput")

    own = b.node("GeometryNodeObjectInfo", "Own Transform", transform_space="ORIGINAL")
    b.links.new(b.node("GeometryNodeSelfObject").outputs[0], own.inputs["Object"])
    matrix = own.outputs["Transform"]
    inverse = b.node("FunctionNodeInvertMatrix")
    b.links.new(matrix, inverse.inputs[0])

    def world_dir(v, m):
        node = b.node("FunctionNodeTransformDirection")
        b.links.new(v, node.inputs["Direction"])
        b.links.new(m, node.inputs["Transform"])
        return node.outputs[0]

    time = b.node("GeometryNodeInputSceneTime").outputs["Seconds"]
    rel = b.to_game(world_dir(b.node("GeometryNodeInputPosition").outputs[0], matrix))
    at = b.to_game(own.outputs["Location"])
    rx, ry, rz = b.split(rel)
    ax, _ay, az = b.split(at)
    h = b.math("MAXIMUM", ry, 0.0)
    r = b.math("SQRT", b.math("ADD", b.math("MULTIPLY", rx, rx), b.math("MULTIPLY", rz, rz)))
    seed = b.m(b.math("ADD", b.math("MULTIPLY", b.math("FLOOR", b.math("MULTIPLY", ax, 7.0)), 12.9898),
                      b.math("MULTIPLY", b.math("FLOOR", b.math("MULTIPLY", az, 7.0)), 78.233)),
               ("SINE",), ("MULTIPLY", 43758.5453), ("FRACT",))
    angle = gin["Direction"]
    ca, sa = b.math("COSINE", angle), b.math("SINE", angle)
    wind_dir = b.xyz(ca, 0.0, sa)
    side = b.xyz(b.math("MULTIPLY", sa, -1.0), 0.0, ca)

    # gust 0..1, rolling over the land
    roll = b.math("SUBTRACT", b.math("DIVIDE", time, gin["Gust Period"]),
                  b.math("DIVIDE", b.vec("DOT_PRODUCT", at, wind_dir), gin["Gust Length"]))
    wave = b.math("ADD", b.math("MULTIPLY", roll, TAU),
                  b.math("MULTIPLY", b.sin(b.math("MULTIPLY", b.vec("DOT_PRODUCT", at, side), 0.23)), 0.8))
    g = b.math("MAXIMUM", b.math("SUBTRACT", 0.5, b.math("MULTIPLY", b.math("COSINE", wave), 0.5)), 0.0)
    g = b.math("MULTIPLY", g, b.math("SQRT", g), label="Gust")

    # 1. trunk
    bend = b.math("DIVIDE", b.m(h, ("MULTIPLY", h), ("MULTIPLY", gin["Trunk Bend"])),
                  b.math("ADD", 1.0, b.math("DIVIDE", h, 8.0)))
    rock = b.m(time, ("MULTIPLY", 0.21), ("ADD", seed), ("MULTIPLY", TAU))
    lean = b.math("ADD", b.math("MULTIPLY", g, 0.45), b.math("MULTIPLY", b.sin(rock), 0.12))
    sway = b.math("MULTIPLY", b.sin(b.m(rock, ("MULTIPLY", 0.77), ("ADD", 1.3))), 0.1)
    push = b.scale(b.vec("ADD", b.scale(wind_dir, lean), b.scale(side, sway)), bend)

    # 2. branches
    t = b.clamp(b.math("DIVIDE", b.math("SUBTRACT", h, 0.3), 2.2), 0.0, 1.0)
    smooth = b.math("MULTIPLY", b.math("MULTIPLY", t, t), b.math("SUBTRACT", 3.0, b.math("MULTIPLY", t, 2.0)))
    flex = b.math("MULTIPLY", b.math("DIVIDE", b.math("MINIMUM", r, 6.0), 6.0), smooth, label="Flex")
    ph = b.m(b.math("ADD", b.math("MULTIPLY", time, gin["Branch Speed"]),
                    b.math("MULTIPLY", b.vec("DOT_PRODUCT", rel, (1.0, 0.6, 0.8)), 0.15)),
             ("ADD", seed), ("MULTIPLY", TAU))
    shape = b.vec("ADD", b.vec("ADD",
                               b.scale(wind_dir, b.math("MULTIPLY", b.sin(ph), 0.7)),
                               b.scale(side, b.math("MULTIPLY", b.sin(b.m(ph, ("MULTIPLY", 1.37), ("ADD", 0.5))), 0.5))),
                  b.xyz(0.0, b.math("MULTIPLY", b.sin(b.m(ph, ("MULTIPLY", 0.83), ("ADD", 2.0))), 0.4), 0.0))
    amount = b.m(gin["Branch Sway"], ("MULTIPLY", flex),
                 ("MULTIPLY", b.math("ADD", 0.35, b.math("MULTIPLY", g, 0.65))))
    push = b.vec("ADD", push, b.scale(shape, amount), label="Bark Push")

    # 3. leaves
    fph = b.m(b.math("ADD", b.math("MULTIPLY", time, gin["Flutter Speed"]),
                     b.math("MULTIPLY", b.vec("DOT_PRODUCT", rel, (1.1, 0.7, 0.9)), 1.3)),
              ("ADD", seed), ("MULTIPLY", TAU))
    normal = b.vec("NORMALIZE", b.to_game(world_dir(b.node("GeometryNodeInputNormal").outputs[0], matrix)))
    flutter = b.m(gin["Leaf Flutter"], ("MULTIPLY", b.math("ADD", 0.3, b.math("MULTIPLY", g, 0.7))),
                  ("MULTIPLY", b.math("ADD", 0.3, b.math("MULTIPLY", flex, 0.7))), ("MULTIPLY", b.sin(fph)))
    leaf_push = b.vec("ADD", push, b.scale(normal, flutter), label="Leaf Push")

    def finish(p):
        """Strength, bend without stretching, back to the object's own axes (Blender)."""
        p = b.scale(p, gin["Strength"])
        px, py, pz = b.split(p)
        drop = b.math("DIVIDE", b.math("ADD", b.math("MULTIPLY", px, px), b.math("MULTIPLY", pz, pz)),
                      b.math("MULTIPLY", b.math("MAXIMUM", h, 1.0), 2.0))
        p = b.xyz(px, b.math("SUBTRACT", py, drop), pz)
        return world_dir(b.to_blender(p), inverse.outputs[0])

    parts = b.node("GeometryNodeSeparateComponents")
    b.links.new(gin["Geometry"], parts.inputs[0])
    bark = b.node("GeometryNodeSetPosition", "Bark Wind")
    b.links.new(parts.outputs["Mesh"], bark.inputs["Geometry"])
    b.links.new(finish(push), bark.inputs["Offset"])
    real = b.node("GeometryNodeRealizeInstances", "Leaf Cards")
    b.links.new(parts.outputs["Instances"], real.inputs["Geometry"])
    leaves = b.node("GeometryNodeSetPosition", "Leaf Wind")
    b.links.new(real.outputs["Geometry"], leaves.inputs["Geometry"])
    b.links.new(finish(leaf_push), leaves.inputs["Offset"])
    join = b.node("GeometryNodeJoinGeometry")
    b.links.new(leaves.outputs[0], join.inputs[0])
    b.links.new(bark.outputs[0], join.inputs[0])
    b.links.new(join.outputs[0], gout.inputs["Geometry"])

    _layout(group)


def ensure_group():
    group = bpy.data.node_groups.get(GROUP_NAME)
    if group is not None and group.get("wind_version") == VERSION:
        return group
    if group is None:
        group = bpy.data.node_groups.new(GROUP_NAME, "GeometryNodeTree")
    else:
        group.nodes.clear()
        group.interface.clear()
    _build(group)
    group["wind_version"] = VERSION
    return group


# ----------------------------------------------------------------------------
# Modifiers
# ----------------------------------------------------------------------------
def _trees():
    return [o for o in bpy.data.objects
            if o.library is None and o.type == "MESH" and getattr(o, "treegen", None) and o.treegen.is_tree]


def attach(obj, scene=None):
    """Give the tree the Wind modifier (last in the stack) with the scene's knobs, if the scene previews wind."""
    scene = scene or bpy.context.scene
    settings = getattr(scene, "treegen_wind", None)
    if settings is None or not settings.preview:
        return
    group = ensure_group()
    mod = obj.modifiers.get(MODIFIER)
    if mod is None:
        mod = obj.modifiers.new(MODIFIER, "NODES")
        mod.show_render = False
    if mod.node_group != group:
        mod.node_group = group
    last = len(obj.modifiers) - 1
    index = list(obj.modifiers).index(mod)
    if index != last:
        obj.modifiers.move(index, last)
    ids = {i.name: i.identifier for i in group.interface.items_tree
           if i.item_type == "SOCKET" and i.in_out == "INPUT"}
    for key, label, *_rest in KNOBS:
        mod[ids[label]] = getattr(settings, key)
    obj.update_tag()


def detach(obj):
    mod = obj.modifiers.get(MODIFIER)
    if mod is not None:
        obj.modifiers.remove(mod)


def refresh(scene):
    """Every tree in the file: Wind modifier on and up to date, or off."""
    on = scene.treegen_wind.preview
    for obj in _trees():
        attach(obj, scene) if on else detach(obj)


@contextmanager
def paused(obj):
    """Measuring and exporting see the tree without the wind (it would also realise the foliage)."""
    mod = obj.modifiers.get(MODIFIER)
    shown = mod is not None and mod.show_viewport
    if shown:
        mod.show_viewport = False
    try:
        yield
    finally:
        if shown:
            mod.show_viewport = True


# ----------------------------------------------------------------------------
# Settings, operator, panel part
# ----------------------------------------------------------------------------
def _on_change(self, context):
    refresh(context.scene)


def _knob(key, label, default, low, high, desc):
    if key == "direction":
        return FloatProperty(name=label, description=desc, default=default, min=low, max=high,
                             subtype="ANGLE", update=_on_change)
    return FloatProperty(name=label, description=desc, default=default, min=low, soft_max=high,
                         precision=3, update=_on_change)


TreeGenWind = type("TreeGenWind", (bpy.types.PropertyGroup,), {"__annotations__": dict(
    preview=BoolProperty(
        name="Preview Wind",
        description="Trees sway in the viewport while the timeline plays (the game's wind). Never exported",
        default=False, update=_on_change),
    **{k[0]: _knob(*k) for k in KNOBS})})


class TREEGEN_OT_wind_play(bpy.types.Operator):
    bl_idname = "treegen.wind_play"
    bl_label = "Play / Stop"
    bl_description = "Play the timeline so the wind moves (Space in the viewport does the same)"

    def execute(self, context):
        bpy.ops.screen.animation_play()
        return {"FINISHED"}


class TREEGEN_OT_wind_defaults(bpy.types.Operator):
    bl_idname = "treegen.wind_defaults"
    bl_label = "Game Defaults"
    bl_description = "Put the wind knobs back to the game shader's defaults"

    def execute(self, context):
        settings = context.scene.treegen_wind
        for key, *_rest in KNOBS:
            settings.property_unset(key)
        refresh(context.scene)
        return {"FINISHED"}


def draw(layout, context):
    settings = context.scene.treegen_wind
    box = layout.box()
    row = box.row()
    row.prop(settings, "preview")
    sub = row.row()
    sub.enabled = settings.preview
    playing = context.screen is not None and context.screen.is_animation_playing
    sub.operator("treegen.wind_play", text="", icon="PAUSE" if playing else "PLAY")
    if not settings.preview:
        return
    col = box.column(align=True)
    for key, *_rest in KNOBS:
        col.prop(settings, key)
    box.operator("treegen.wind_defaults", icon="LOOP_BACK")
    hint = box.column(align=True)
    hint.scale_y = 0.8
    hint.label(text="Same wind as the game's trees.", icon="INFO")
    hint.label(text="Paused while measuring and exporting.", icon="BLANK1")


CLASSES = (TreeGenWind, TREEGEN_OT_wind_play, TREEGEN_OT_wind_defaults)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.treegen_wind = bpy.props.PointerProperty(type=TreeGenWind)


def unregister():
    del bpy.types.Scene.treegen_wind
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
