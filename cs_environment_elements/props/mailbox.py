"""The old roadside mailbox with its lot number (user, 2026-12-06): Props > Old > Mailboxes > "Mailbox with Lot Number"
(the catalog piece's panel is draw() here). The three styles are models (tools/props/build_mailbox.py ->
assets/street/mailbox_old.blend); the number is put on as stickers (props/mailbox_geom.py): a "Number" mesh under the
box (both sides) and one under the door (so it swings with it), on the material C_mailbox_digits (mailbox_digits.png).

Add Mailbox places one at the 3D cursor (root mailbox-old-<style>-<n> in "Props"; its door opens about local X, the flag
rises about local X, minus). Set Number puts the panel's number on the selected mailbox. The number is kept on the root
(mailbox_number).
"""

import os

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty
from bpy.types import Operator, PropertyGroup

from . import mailbox_geom as mg

ASSETS = os.path.join(os.path.dirname(__file__), "assets")
MAT = "C_mailbox_digits"


class MAILBOX_Settings(PropertyGroup):
    style: EnumProperty(name="Style", default="PIPE", items=[(k, label, d) for k, label, d, _o, _z in mg.STYLES])
    number: StringProperty(name="Lot", default="C1", maxlen=8,
                           description="The lot's number (digits, letters A-Z, - and #), put on as stickers")
    on_sides: BoolProperty(name="Sides", default=True, description="The number on both sides of the box")
    on_door: BoolProperty(name="Door", default=True, description="The number on the door")
    rotation: FloatProperty(name="Rotation", default=0.0, subtype="ANGLE", unit="ROTATION",
                            description="Turn about Z (the door faces -Y at 0)")


def _settings(context):
    return context.scene.cs_mailbox


def selected_mailbox(context):
    ob = context.active_object
    while ob is not None and ob.parent is not None:
        ob = ob.parent
    return ob if ob is not None and ob.get("mailbox_style") else None


def _material():
    mat = bpy.data.materials.get(MAT)
    if mat is None:
        from ..core import library
        mat = bpy.data.materials.new(MAT)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        tex = nt.nodes.new("ShaderNodeTexImage")
        path = os.path.join(ASSETS, "street", "textures", mg.ATLAS)
        tex.image = bpy.data.images.load(path, check_existing=True)
        library.relink_images([tex.image])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.45
    return mat


def _part(ob, tag):
    return next((c for c in ob.children if c.get("mailbox_part") == tag), None)


def _stickers(parent, name, data, coll):
    verts, faces, uvs = data
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    lay = me.uv_layers.new(name="UVMap")
    for k, loop in enumerate(me.loops):
        lay.data[k].uv = uvs[loop.vertex_index]
    me.materials.append(_material())
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = parent
    ob["mailbox_part"] = "number"
    return ob


def set_number(root, number, sides=True, door=True):
    """(Re)put `number` on a placed mailbox. Returns the stickers made."""
    box = _part(root, "box")
    if box is None:
        raise LookupError(f"{root.name} has no box")
    dr = _part(box, "door")
    for host in (box, dr):
        for c in list(host.children) if host else []:
            if c.get("mailbox_part") == "number":
                me = c.data
                bpy.data.objects.remove(c, do_unlink=True)
                if me.users == 0:
                    bpy.data.meshes.remove(me)
    coll = box.users_collection[0]
    made = []
    if sides:
        made.append(_stickers(box, f"{root.name}_Number", mg.side_stickers(number), coll))
    if door and dr is not None:
        made.append(_stickers(dr, f"{root.name}_NumberDoor", mg.door_stickers(number), coll))
    root["mailbox_number"] = mg.clean(number)
    return made


def place(context, style, number, sides=True, door=True, location=None, rotation=0.0):
    """A mailbox of `style` with `number` at `location` (the 3D cursor); returns its root."""
    from ..core import library
    from ..core.library import KEEP, Item
    key, label, _d, obj, _z = next(s for s in mg.STYLES if s[0] == style)
    item = Item("mailbox_old_" + key.lower(), "Mailbox, " + label, mg.FILE, [obj], mount=KEEP,
                name="mailbox-old-" + key.lower())
    coll = library.target_collection(context, "Props")
    loc = context.scene.cursor.location.copy() if location is None else location
    root = library.place(item, ASSETS, coll, loc, rotation)
    root["mailbox_style"] = key
    set_number(root, number, sides, door)
    return root


class MAILBOX_OT_add(Operator):
    bl_idname = "cs_mailbox.add"
    bl_label = "Add Mailbox"
    bl_description = "Place an old mailbox at the 3D cursor with the lot number on it"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if context.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        g = _settings(context)
        if not mg.clean(g.number).strip():
            self.report({"WARNING"}, "Type a lot number first")
            return {"CANCELLED"}
        try:
            root = place(context, g.style, g.number, g.on_sides, g.on_door, rotation=g.rotation)
        except (OSError, LookupError) as err:
            self.report({"ERROR"}, str(err))
            return {"CANCELLED"}
        for ob in context.selected_objects:
            ob.select_set(False)
        root.select_set(True)
        context.view_layer.objects.active = root
        self.report({"INFO"}, f"{root.name}: lot {g.number}")
        return {"FINISHED"}


class MAILBOX_OT_number(Operator):
    bl_idname = "cs_mailbox.set_number"
    bl_label = "Set Number"
    bl_description = "Put the panel's lot number (and Sides / Door) on the selected mailbox"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return selected_mailbox(context) is not None

    def execute(self, context):
        g = _settings(context)
        root = selected_mailbox(context)
        set_number(root, g.number, g.on_sides, g.on_door)
        self.report({"INFO"}, f"{root.name}: lot {g.number}")
        return {"FINISHED"}


def draw(layout, context):
    """The Mailbox piece's panel (drawn by Props > Mailboxes in place of the Add button)."""
    g = _settings(context)
    layout.prop(g, "style")
    layout.prop(g, "number")
    row = layout.row(align=True)
    row.label(text="Number on:")
    row.prop(g, "on_sides", toggle=True)
    row.prop(g, "on_door", toggle=True)
    layout.prop(g, "rotation")
    big = layout.row()
    big.scale_y = 1.5
    big.operator("cs_mailbox.add", icon="ADD")
    root = selected_mailbox(context)
    if root is not None:
        layout.operator("cs_mailbox.set_number", icon="FILE_REFRESH")
        layout.label(text=f"{root.name}: lot {root.get('mailbox_number', '?')}", icon="INFO")
    layout.label(text="Door opens about local X; flag rises about local X (minus)", icon="INFO")


classes = (MAILBOX_Settings, MAILBOX_OT_add, MAILBOX_OT_number)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cs_mailbox = PointerProperty(type=MAILBOX_Settings)


def unregister():
    del bpy.types.Scene.cs_mailbox
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
