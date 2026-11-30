"""Grass: a tuft swaying in the wind (user, 2026-11-30: the raised beds' onion, "one set of the leaves... add it to
nature and give it animation"; "it's a 10 triangle"; then "add it to a section in nature called bushes and call it
grass"). Nature > Bushes > Grass (nature/bushes_ui.py). The same tuft as the beds' onions (props/plantation_plants
.onions): upright blades from one point, each a flat kite of 2 triangles, so 5 blades = 10 triangles, welded (one
base vertex, three per blade: 16 vertices). Textured (user, same day: "can we use this texture for the grass blades"):
each kite shows one blade of the user's grass picture (textures/grass/grass_blades_diff.png, its blades listed in
grass_blades.json by tools/make_grass_textures.py; alpha clip 0.5): the stem at the base point, the blade's widest
part across the kite's middle, its point at the tip. Mostly green blades, a dry one now and then (Dry Blades); a
short blade in the picture makes a short blade in the tuft.

The animation adds no geometry: shape keys (glTF morph targets, Godot blend shapes) and one looping action on them.
  SwayN  blade N's tip swings (mostly downwind, partly out from the middle), its middle a little: a bend, not a turn
  Gust   every blade leans downwind together
Each blade sways 2-4 times per loop with its own phase, the gust swells once, so the loop (Loop seconds) joins up
with no jump. The action is named <object>_Sway-loop (Godot's importer loops an animation ending in "-loop"),
has its frame range set and is marked cyclic; its curves carry a Cycles modifier so it repeats on Blender's timeline.

Wind blows along +X. Origin: the base of the tuft, on the ground.
"""

import json
import math
import os
import random

import bpy
from mathutils import Vector

TAG, KEY = "plant_gen", "grass_settings"
KINDS = ("GRASS", "ONION")    # ONION: made before the rename (2026-11-30)
WIND = Vector((1.0, 0.0, 0.0))
TEX = os.path.join(os.path.dirname(__file__), "textures", "grass")
MAT = "Nature_GrassBlades"
MID = 0.45                    # the blade's widest point, up its length
STEP = 2                      # a key every 2 frames
_ATLAS = None


def atlas():
    """The blades of the grass picture: [{u0, u1, v0, v1 (base v0, tip v1), width, length (px), kind}]."""
    global _ATLAS
    if _ATLAS is None:
        with open(os.path.join(TEX, "grass_blades.json")) as f:
            _ATLAS = json.load(f)["blades"]
    return _ATLAS


def blades(height, count, lean, seed, dry=0.15):
    """The tuft's blades: [(outward unit, tip, left, right, picture blade)]. lean 0..2: how far they fan out
    from upright; dry 0..1: the share of dry blades."""
    rng = random.Random(seed * 7 + 3)
    pics = atlas()
    longest = max(b["length"] for b in pics)
    green = [b for b in pics if b["kind"] == "green"] or pics
    dried = [b for b in pics if b["kind"] == "dry"] or green
    a0 = rng.uniform(0, math.tau)
    out = []
    for i in range(count):
        ang = a0 + i * math.tau / count + rng.uniform(-0.25, 0.25)
        d = Vector((math.cos(ang), math.sin(ang), 0.0))
        s = Vector((-d.y, d.x, 0.0))
        elev = math.radians(90.0 - lean * rng.uniform(8.0, 24.0))        # the beds: 69-83 deg
        pic = rng.choice(dried if rng.random() < dry else green)
        L = height * rng.uniform(0.9, 1.08) * (0.55 + 0.45 * pic["length"] / longest)
        L /= math.sin(math.radians(90.0 - lean * 16.0))
        w = L * pic["width"] / pic["length"]                               # the picture's proportions
        tip = (d * math.cos(elev) + Vector((0, 0, math.sin(elev)))) * L
        mid = tip * MID
        out.append((d, tip, mid + s * w / 2, mid - s * w / 2, pic))
    return out


def mesh(name, bl):
    """One base vertex and three per blade; two triangles per blade, each mapped onto its picture blade."""
    verts = [Vector()]
    faces, uvs = [], []
    for _d, tip, left, right, t in bl:
        b = len(verts)
        verts += [left, tip, right]
        faces += [(0, b, b + 1), (0, b + 1, b + 2)]
        uc, vm = (t["u0"] + t["u1"]) / 2, t["v0"] + MID * (t["v1"] - t["v0"])
        base, lft, top, rgt = (uc, t["v0"]), (t["u0"], vm), (uc, t["v1"]), (t["u1"], vm)
        uvs += [(base, lft, top), (base, top, rgt)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly, tri in zip(me.polygons, uvs):
        for li, u in zip(poly.loop_indices, tri):
            uv.data[li].uv = u
    me.update()
    return me

def cutout_material(name, diff, nor=None, rough=0.6):
    """A picture with alpha, clipped at 0.5 as 1 - (alpha < 0.5) (glTF exports that as MASK), its normal map if
    given, two-sided. Shared by the grass and the fern (nature/fern.py)."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    mat.use_backface_culling = False
    if hasattr(mat, "surface_render_method"):      # 4.2+
        mat.surface_render_method = "DITHERED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
        mat.alpha_threshold = 0.5
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(diff, check_existing=True)
    tex.location = (-700, 250)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    less = nt.nodes.new("ShaderNodeMath")
    less.operation = "LESS_THAN"
    less.inputs[1].default_value = 0.5
    less.location = (-400, 50)
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    inv.location = (-220, 50)
    nt.links.new(tex.outputs["Alpha"], less.inputs[0])
    nt.links.new(less.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], bsdf.inputs["Alpha"])
    if nor:
        nimg = nt.nodes.new("ShaderNodeTexImage")
        nimg.image = bpy.data.images.load(nor, check_existing=True)
        nimg.image.colorspace_settings.name = "Non-Color"
        nimg.location = (-700, -250)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.location = (-300, -250)
        nt.links.new(nimg.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_keys(ob, bl, strength, seed):
    """Basis + one SwayN per blade + Gust. A tip moves `travel`; the blade's middle MID^2 of that (it bends)."""
    rng = random.Random(seed * 13 + 1)
    ob.shape_key_add(name="Basis", from_mix=False)

    def bend(kb, i, push, length):
        for j, w in ((1, MID * MID), (2, 1.0), (3, MID * MID)):         # left, tip, right
            v = kb.data[1 + 3 * i + (j - 1)]
            p = Vector(v.co)
            drop = (push * w).length_squared / (2.0 * max(length, 1e-3))  # keep its length: the tip dips a little
            v.co = p + push * w - Vector((0, 0, drop))

    for i, (d, tip, *_rest) in enumerate(bl):
        L = tip.length
        side = Vector((-WIND.y, WIND.x, 0.0)) * rng.uniform(-0.3, 0.3)
        push = (WIND * 0.65 + d * 0.35 + side).normalized() * (0.25 * L * strength)
        bend(ob.shape_key_add(name=f"Sway{i + 1}", from_mix=False), i, push, L)
    gust = ob.shape_key_add(name="Gust", from_mix=False)
    for i, (_d, tip, *_rest) in enumerate(bl):
        bend(gust, i, WIND * (0.35 * tip.length * strength), tip.length)


def animate(ob, count, seconds, seed):
    """A looping action over the shape keys: each blade 2-4 swings per loop, its own phase; one gust per loop."""
    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base
    F = max(STEP * 4, int(round(seconds * fps / STEP)) * STEP)
    rng = random.Random(seed * 31 + 5)
    keys = ob.data.shape_keys
    old = keys.animation_data.action if keys.animation_data else None
    curves = {}
    for i in range(count):
        c, ph = rng.choice((2, 3, 3, 4)), rng.uniform(0, math.tau)
        curves[f"Sway{i + 1}"] = lambda t, c=c, ph=ph: 0.5 + 0.5 * math.sin(math.tau * c * t + ph)
    curves["Gust"] = lambda t: (0.5 - 0.5 * math.cos(math.tau * t)) ** 1.5
    for name, fn in curves.items():
        kb = keys.key_blocks[name]
        for f in range(0, F + 1, STEP):
            kb.value = fn(f / F)
            kb.keyframe_insert("value", frame=f)
    act = keys.animation_data.action
    act.name = f"{ob.name}_Sway-loop"
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, F
    act.use_cyclic = True
    for fc in _fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        if not any(m.type == "CYCLES" for m in fc.modifiers):
            fc.modifiers.new("CYCLES")
    if old is not None and old is not act and old.users == 0:
        bpy.data.actions.remove(old)
    return F


def _fcurves(act):
    """The action's F-curves (Blender 4.4+ keeps them in layers / strips / channelbags; older ones on the action)."""
    if getattr(act, "layers", None):
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    yield from bag.fcurves
    else:
        yield from act.fcurves


def build(context, g, ob=None, name=None):
    """A new tuft at the 3D cursor (in the active collection), or `ob` rebuilt in place -> (object, summary)."""
    bl = blades(g.height, g.blades, g.lean, g.seed, g.dry)
    me = mesh(name or (ob.name if ob else "grass"), bl)
    me.materials.append(cutout_material(MAT, os.path.join(TEX, "grass_blades_diff.png")))
    if ob is None:
        ob = bpy.data.objects.new(name, me)
        context.collection.objects.link(ob)
        ob.location = context.scene.cursor.location
    else:
        old_action = ob.data.shape_keys.animation_data.action if ob.data.shape_keys and \
            ob.data.shape_keys.animation_data else None
        old_me = ob.data
        ob.data = me
        if old_me.users == 0:
            bpy.data.meshes.remove(old_me)
        if old_action is not None and old_action.users == 0:
            bpy.data.actions.remove(old_action)
        if name and name != ob.name:
            ob.name = me.name = name
    info = f"{len(me.polygons)} triangles, {g.height:.2f} m"
    if g.animate:
        add_keys(ob, bl, g.strength, g.seed)
        F = animate(ob, g.blades, g.loop, g.seed)
        info += f", {g.blades + 1} shape keys, {F}-frame loop"
    ob[TAG] = "GRASS"
    ob[KEY] = json.dumps({k: getattr(g, k) for k in g.bl_rna.properties.keys() if k not in ("rna_type", "name")})
    return ob, info
