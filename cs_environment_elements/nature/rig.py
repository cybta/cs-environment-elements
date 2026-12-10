"""Shape splines: bend a finished tree by moving spline points (user, 2026-12-10; first for the Lebanese Cedar).

The grower lays shape guides along the trunk and every main limb (Skeleton.guide) and binds each skeleton point and
leaf to a place on one of them. Here they become, as in the reference cedar (ref/tree-gen, in git history):
  * an armature "<tree> Rig", child of the tree and hidden: one bone per guide segment, each limb's chain hanging
    from the trunk bone it leaves at,
  * a poly spline "<tree> Spline <guide>" per guide, shown in front: a Spline IK constraint makes the guide's bone
    chain follow it. Limb splines hang from the trunk bone they start at, so bending the trunk carries them along,
  * a vertex group per bone and an Armature modifier "Shape", first in the tree's stack, so the bark and the foliage
    the node group builds come from the bent skeleton. The node group turns each card with it (nodes._follow_rig).
Regrowing the tree (any structure slider) rebuilds all of this. Spline edits carry over when the new tree has the same
splines with the same points (e.g. a new seed); otherwise the tree comes back unbent.
"""

import json

import bpy
from mathutils import Matrix, Vector

MODIFIER = "Shape"
RIG_TAG = "cs_tree_rig"
GUIDE_TAG = "cs_tree_spline"
WEIGHT_STEPS = 32           # weights are rounded to 1/32 so a bone's vertices go in a few batched calls


def guides(mesh):
    return json.loads(mesh.get("cs_guides", "[]")) if mesh is not None else []


def find_rig(obj):
    return next((child for child in obj.children if child.get(RIG_TAG)), None)


def splines(obj):
    rig = find_rig(obj)
    return [child for child in rig.children if child.get(GUIDE_TAG)] if rig is not None else []


def has_rig(obj):
    return find_rig(obj) is not None


def _bone_names(data):
    """Bone names per guide, one per segment."""
    return [["%s.%02d" % (g["name"], k + 1) for k in range(len(g["points"]) - 1)] for g in data]


def _bone_of(names, binding):
    """The single bone a binding (guide, u) sits on."""
    g, u = binding
    return names[g][min(int(u), len(names[g]) - 1)]


def _edits(obj):
    """Spline edits to carry over a rebuild: per spline name, its points minus its rest points (local space)."""
    edits = {}
    for guide in splines(obj):
        rest = guide.get("rest")
        points = guide.data.splines[0].points if guide.data.splines else []
        if rest is not None and len(points) * 3 == len(rest):
            edits[guide["guide"]] = [tuple(p.co[i] - rest[3 * k + i] for i in range(3)) for k, p in enumerate(points)]
    return edits


def remove(obj):
    """Take the tree's rig, splines and Shape modifier off."""
    mod = obj.modifiers.get(MODIFIER)
    if mod is not None:
        obj.modifiers.remove(mod)
    rig = find_rig(obj)
    if rig is None:
        return
    for guide in [child for child in rig.children if child.get(GUIDE_TAG)]:
        curve = guide.data
        bpy.data.objects.remove(guide)
        if curve.users == 0:
            bpy.data.curves.remove(curve)
    armature = rig.data
    bpy.data.objects.remove(rig)
    if armature.users == 0:
        bpy.data.armatures.remove(armature)


def build(obj, context, keep_edits=True):
    """(Re)build the tree's rig and splines from its mesh's guides. A mesh without guides gets none."""
    edits = _edits(obj) if keep_edits else {}
    shown = not any(guide.hide_get() for guide in splines(obj)) if splines(obj) else True
    remove(obj)
    obj.vertex_groups.clear()
    data = guides(obj.data)
    if not data:
        return None
    names = _bone_names(data)
    rig = _armature(obj, context, data, names)
    _weights(obj, names)
    mod = obj.modifiers.new(MODIFIER, "ARMATURE")
    mod.object = rig
    keep_first(obj)
    for index, guide in enumerate(data):
        _spline(obj, rig, guide, names, index, edits.get(guide["name"]), shown)
    rig.hide_set(True)
    return rig


def keep_first(obj):
    """The Shape modifier bends the skeleton before the node group builds anything from it."""
    mod = obj.modifiers.get(MODIFIER)
    if mod is not None and obj.modifiers[0] != mod:
        obj.modifiers.move(list(obj.modifiers).index(mod), 0)


def _armature(obj, context, data, names):
    armature = bpy.data.armatures.new(obj.name + " Rig")
    armature.display_type = "STICK"
    rig = bpy.data.objects.new(obj.name + " Rig", armature)
    rig[RIG_TAG] = True
    for collection in obj.users_collection:
        collection.objects.link(rig)
    rig.parent = obj
    rig.show_in_front = True
    rig.hide_render = True

    view_layer = context.view_layer
    if context.mode != "OBJECT" and context.active_object is not None:
        bpy.ops.object.mode_set(mode="OBJECT")
    active, selected = view_layer.objects.active, list(context.selected_objects)
    for other in selected:              # edit mode would take other selected armatures along
        other.select_set(False)
    view_layer.objects.active = rig
    try:
        bpy.ops.object.mode_set(mode="EDIT")
        bones = armature.edit_bones
        for guide, chain in zip(data, names):
            points = guide["points"]
            for k, name in enumerate(chain):
                bone = bones.new(name)
                bone.head, bone.tail = points[k], points[k + 1]
                if k:
                    bone.parent = bones[chain[k - 1]]
                    bone.use_connect = True
                elif guide["parent"] is not None:
                    bone.parent = bones[_bone_of(names, guide["parent"])]
        bpy.ops.object.mode_set(mode="OBJECT")
    finally:
        view_layer.objects.active = active
        for other in selected:
            other.select_set(True)
        rig.select_set(False)
    return rig


def _weights(obj, names):
    """A vertex group per bone. A point bound at u on a guide blends the bone it sits on with the
    neighbour it is nearest to (as the reference tree does), so the bark bends smoothly at the joints."""
    mesh = obj.data
    g_attr, u_attr = mesh.attributes.get("bind_g"), mesh.attributes.get("bind_u")
    count = len(mesh.vertices)
    gs, us = [0] * count, [0.0] * count
    g_attr.data.foreach_get("value", gs)
    u_attr.data.foreach_get("value", us)
    batches = {}
    for index, (g, u) in enumerate(zip(gs, us)):
        if g < 0:
            continue
        chain = names[g]
        a = min(int(u), len(chain) - 1)
        f = u - a
        if f < 0.5:
            pairs = ((max(a - 1, 0), 0.5 - f), (a, 0.5 + f))
        else:
            pairs = ((a, 1.5 - f), (min(a + 1, len(chain) - 1), f - 0.5))
        merged = {}
        for bone, weight in pairs:
            merged[bone] = merged.get(bone, 0.0) + weight
        for bone, weight in merged.items():
            weight = round(weight * WEIGHT_STEPS) / WEIGHT_STEPS
            if weight > 0.0:
                batches.setdefault((chain[bone], weight), []).append(index)
    groups = {name: obj.vertex_groups.new(name=name) for chain in names for name in chain}
    for (name, weight), indices in batches.items():
        groups[name].add(indices, weight, "REPLACE")


def _spline(obj, rig, guide, names, index, edit, shown):
    curve = bpy.data.curves.new("%s Spline %s" % (obj.name, guide["name"]), "CURVE")
    curve.dimensions = "3D"
    spline = curve.splines.new("POLY")
    spline.points.add(len(guide["points"]) - 1)
    ob = bpy.data.objects.new(curve.name, curve)
    ob[GUIDE_TAG] = True
    ob["guide"] = guide["name"]
    for collection in obj.users_collection:
        collection.objects.link(ob)
    ob.show_in_front = True
    ob.hide_render = True
    # Limb splines hang from the trunk bone they start at; the trunk's from the rig itself.
    ob.parent = rig
    inverse = Matrix.Identity(4)
    if guide["parent"] is not None:
        parent = _bone_of(names, guide["parent"])
        ob.parent_type = "BONE"
        ob.parent_bone = parent
        bone = rig.data.bones[parent]
        frame = bone.matrix_local.copy()
        frame.translation = bone.tail_local                 # bone parenting starts at the bone's tail
        inverse = frame.inverted()
    ob.matrix_parent_inverse = inverse
    rest = []
    for k, (point, xyz) in enumerate(zip(spline.points, guide["points"])):
        local = Vector(xyz)            # parent inverse maps tree space into the bone's: keep tree space here
        rest += list(local)
        if edit is not None and len(edit) == len(guide["points"]):
            local = local + Vector(edit[k])
        point.co = (*local, 1.0)
    ob["rest"] = rest
    constraint = rig.pose.bones[names[index][-1]].constraints.new("SPLINE_IK")
    constraint.target = ob
    constraint.chain_count = len(names[index])
    constraint.use_curve_radius = False
    constraint.y_scale_mode = "BONE_ORIGINAL"
    constraint.xz_scale_mode = "NONE"
    if not shown:
        ob.hide_set(True)
    return ob


def show(obj, visible):
    for guide in splines(obj):
        guide.hide_set(not visible)
