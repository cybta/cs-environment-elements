"""Dirty old appliances (user, 2026-12-08: "make the fridge and the oven dirty!").

The interior catalog's 50s fridge and 80s gas stove are flat-colour materials (clean enamel). For one placed copy this
gives the object its own mesh + material copies (the library source and other copies stay clean), a fresh smart-UV
unwrap (the flat materials never used UVs) and bakes procedural grime into two pictures in Cycles:
  colour: yellowed enamel, dark grime in the crevices (ambient occlusion) and along the floor, run streaks down the
          front, dust on top (fridge) / cooked-on grease on the cooktop and the oven front (stove), rust and chipped
          enamel low down and in the seams;
  roughness: grime and dust matt, grease glossy.
Then each material is a plain Principled BSDF reading the two pictures (metallic kept): what glTF carries to the game.
Pictures: interior/assets/old/textures/<tex_name>_dirt_{col,rough}.jpg (tex_name: the object's name by default).
Rerunnable (starts again from the clean materials stored on the object). The catalog's "Dirty" fridge and stove
(make_room_set.py) are cottage-timber-4's baked copies.

    exec in Blender:  import appliance_dirt; appliance_dirt.make_dirty("fridge-old-50s-1", "fridge")
"""
import math
import os

import bpy

import room_kit as kit

GRIME = (0.085, 0.062, 0.042)
GREASE = (0.22, 0.13, 0.04)
BURNT = (0.04, 0.025, 0.012)
DUST = (0.43, 0.40, 0.355)
RUST = (0.30, 0.13, 0.05)
CHIP = (0.035, 0.035, 0.04)

# per kind, per material role: strengths of yellowing, grime, dust, grease, rust, chips
KINDS = {
    "fridge": {"enamel": (0.9, 1.0, 1.0, 0.15, 1.0, 1.0), "dark": (0.0, 0.7, 0.6, 0.1, 0.4, 0.3),
               "metal": (0.3, 0.8, 0.4, 0.3, 0.8, 0.0), "glass": (0.2, 0.8, 0.3, 0.6, 0.0, 0.0)},
    "stove": {"enamel": (0.8, 1.0, 0.1, 1.0, 0.8, 0.9), "dark": (0.0, 0.9, 0.1, 0.9, 0.5, 0.2),
              "metal": (0.3, 1.0, 0.1, 0.9, 0.6, 0.0), "glass": (0.3, 1.0, 0.1, 1.0, 0.0, 0.0),
              "iron": (0.0, 1.0, 0.0, 0.6, 1.0, 0.0)},
}


def _role(mat_name):
    n = mat_name.lower()
    if "glass" in n:
        return "glass"
    if "castiron" in n or "iron" in n:
        return "iron"
    if "black" in n:
        return "dark"
    if "enamel" in n:
        return "enamel"
    return "metal"


class G:
    """Tiny node-graph helper: inputs are sockets or numbers."""

    def __init__(self, nt):
        self.nt = nt

    def node(self, t, **kw):
        n = self.nt.nodes.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def _in(self, sock, v):
        if isinstance(v, (int, float, tuple)):
            sock.default_value = v if not isinstance(v, tuple) else (*v, 1.0)[:len(sock.default_value)]
        else:
            self.nt.links.new(v, sock)

    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._in(n.inputs[0], a)
        self._in(n.inputs[1], b)
        if c is not None:
            self._in(n.inputs[2], c)
        return n.outputs[0]

    def mr(self, v, a, b, c=0.0, d=1.0):
        n = self.node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        self._in(n.inputs["Value"], v)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
        n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = c, d
        return n.outputs["Result"]

    def mix(self, f, a, b):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type="MIX", clamp_factor=True)
        self._in(n.inputs["Factor"], f)
        self._in(n.inputs[6], a)
        self._in(n.inputs[7], b)
        return n.outputs[2]

    def lerp(self, f, a, b):                       # float a + (b - a) f
        return self.math("ADD", a, self.math("MULTIPLY", f, self.math("SUBTRACT", b, a)))

    def noise(self, vec, scale, detail=4.0, rough=0.55):
        n = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        self._in(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs["Fac"]


LAST = {}          # the last graph's factors (debug bakes)


def _dirt_net(nt, base, rough, s, height):
    """(colour, roughness) sockets of the dirty surface. s = strengths (yellow, grime, dust, grease, rust, chip)."""
    yel, sg, sd, sgr, sr, sc = s
    g = G(nt)
    tc = g.node("ShaderNodeTexCoord").outputs["Object"]
    geo = g.node("ShaderNodeNewGeometry")
    pos = g.node("ShaderNodeSeparateXYZ")
    g._in(pos.inputs[0], tc)
    nrm = g.node("ShaderNodeSeparateXYZ")
    g._in(nrm.inputs[0], geo.outputs["Normal"])
    z, nz, ny = pos.outputs["Z"], nrm.outputs["Z"], nrm.outputs["Y"]
    big = g.noise(tc, 2.2, 6.0, 0.6)
    mid = g.noise(tc, 9.0, 4.0)
    fine = g.noise(tc, 55.0, 2.0)
    smap = g.node("ShaderNodeMapping")
    g._in(smap.inputs["Vector"], tc)
    smap.inputs["Scale"].default_value = (26.0, 26.0, 1.3)
    streak = g.mr(g.noise(smap.outputs["Vector"], 1.0, 3.0), 0.5, 0.72)
    ao_n = g.node("ShaderNodeAmbientOcclusion", samples=16, only_local=True)
    ao_n.inputs["Distance"].default_value = 0.07
    crev = g.mr(ao_n.outputs["AO"], 0.35, 0.95, 1.0, 0.0)
    low = g.mr(z, 0.02, 0.38 * height / 1.5 + 0.1, 1.0, 0.0)
    up = g.mr(nz, 0.5, 0.9)
    front = g.mr(g.math("ABSOLUTE", ny), 0.5, 0.9)       # the front and back faces (the run streaks)
    blot = g.mr(big, 0.42, 0.68)

    grime = g.math("ADD", g.math("MULTIPLY", crev, 0.8),
                   g.math("MULTIPLY", low, g.math("MULTIPLY_ADD", blot, 0.5, 0.35)))
    grime = g.math("ADD", grime, g.math("MULTIPLY", streak, g.math("MULTIPLY_ADD", blot, 0.45, 0.3)))
    film = g.math("MULTIPLY_ADD", g.mr(mid, 0.25, 0.75), 0.18, 0.1)       # a grey film everywhere, patchy
    grime = g.math("ADD", grime, g.math("MULTIPLY_ADD", blot, 0.3, film))
    grime = g.math("MULTIPLY", g.math("ADD", grime, 0.0, clamp=True), sg)
    dust = g.math("MULTIPLY", g.math("MULTIPLY", up, g.mr(mid, 0.3, 0.7, 0.3, 0.9)), sd)
    grease = g.math("ADD", g.math("MULTIPLY", up, 0.8),
                    g.math("MULTIPLY", g.math("MULTIPLY", streak, front), 0.55))
    grease = g.math("MULTIPLY", g.math("MULTIPLY", grease, g.mr(big, 0.3, 0.6, 0.62, 1.0)), sgr)
    spatter = g.math("MULTIPLY", g.math("MULTIPLY", g.mr(fine, 0.6, 0.68), g.math("MAXIMUM", up, front)),
                     g.math("MULTIPLY", sgr, 0.85))      # burnt-on drops (the stove)
    rust = g.math("ADD", g.math("MULTIPLY", g.math("MULTIPLY", low, low), g.mr(mid, 0.5, 0.62)),
                  g.math("MULTIPLY", crev, g.math("MULTIPLY", g.mr(fine, 0.6, 0.68), 0.6)), clamp=True)
    rust = g.math("MULTIPLY", rust, sr)
    chip = g.math("MULTIPLY", g.mr(fine, 0.69, 0.735),
                  g.math("ADD", g.math("ADD", g.math("MULTIPLY", low, 0.8), g.math("MULTIPLY", crev, 0.6)), 0.12,
                         clamp=True))
    chip = g.math("MULTIPLY", chip, sc)

    yellowed = tuple(c * t for c, t in zip(base, (0.95, 0.8, 0.52)))
    col = g.mix(g.math("MULTIPLY", g.math("MULTIPLY_ADD", blot, 0.5, 0.5), yel), base, yellowed)
    col = g.mix(g.math("MULTIPLY", grime, 0.88), col, GRIME)
    col = g.mix(g.math("MULTIPLY", grease, 0.92), col, GREASE)
    col = g.mix(spatter, col, BURNT)
    col = g.mix(g.math("MULTIPLY", dust, 0.7), col, DUST)
    col = g.mix(rust, col, RUST)
    col = g.mix(chip, col, CHIP)
    r = g.lerp(g.math("MULTIPLY", grime, 0.7), rough, 0.86)
    r = g.lerp(g.math("MULTIPLY", grease, 0.6), r, 0.28)
    r = g.lerp(spatter, r, 0.6)
    r = g.lerp(g.math("MULTIPLY", dust, 0.7), r, 0.95)
    r = g.lerp(rust, r, 0.9)
    r = g.lerp(chip, r, 0.7)
    LAST.clear()
    LAST.update(up=up, grease=grease, front=front, blot=blot, grime=grime, dust=dust)
    return col, r


def _flat_values(mat):
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    return (tuple(b.inputs["Base Color"].default_value[:3]), b.inputs["Roughness"].default_value,
            b.inputs["Metallic"].default_value)


def _only(ob):
    vl = bpy.context.view_layer
    for o in vl.objects:
        if o.select_get():
            o.select_set(False)
    ob.hide_set(False)
    ob.select_set(True)
    vl.objects.active = ob


def make_dirty(name, kind, size=1024, samples=24, out_dir=kit.OLD_TEX, tex_name=None, net=None):
    """tex_name: the pictures' stem (default: the object's name). net: a recipe of its own instead of _dirt_net,
    net(nt, base, rough, metal, mat_name, height) -> (colour, roughness[, metallic]) sockets (sink_dirt.py); with a
    metallic socket a third picture, <tex_name>_dirt_metal.jpg, is baked too."""
    ob = bpy.data.objects[name]
    tex_name = tex_name or name
    scene = bpy.context.scene
    # start from the clean materials (a rerun) on a mesh of its own
    if "dirt_clean_mats" in ob:
        for i, mn in enumerate(ob["dirt_clean_mats"]):
            ob.data.materials[i] = bpy.data.materials[mn]
    else:
        ob["dirt_clean_mats"] = [m.name for m in ob.data.materials]
    if not ob.data.name.endswith("_dirty"):
        ob.data = ob.data.copy()
        ob.data.name = name + "_dirty"
    me = ob.data
    for u in list(me.uv_layers):
        me.uv_layers.remove(u)
    me.uv_layers.new(name="UVMap")
    _only(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.012, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    height = ob.dimensions.z
    imgs = {}
    keys = ("col", "rough", "metal") if net is not None and getattr(net, "metal", False) else ("col", "rough")
    for key in keys:
        n = "%s_dirt_%s" % (tex_name, key)
        if n in bpy.data.images:
            bpy.data.images.remove(bpy.data.images[n])
        imgs[key] = bpy.data.images.new(n, size, size, alpha=False, is_data=(key != "col"))
    # one dirty copy per clean material, its bake graph wired to an emission
    work = []
    for i, clean in enumerate(list(me.materials)):
        base, rough, metal = _flat_values(clean)
        m = bpy.data.materials.get(clean.name + "_Dirty") or bpy.data.materials.new(clean.name + "_Dirty")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        if net is not None:
            col, r, *mm = net(nt, base, rough, metal, clean.name, height)
            ms = mm[0] if mm else metal
        else:
            col, r = _dirt_net(nt, base, rough, KINDS[kind][_role(clean.name)] if _role(clean.name) in KINDS[kind]
                               else KINDS[kind]["metal"], height)
            ms = metal
        if not hasattr(ms, "links"):                                # a number: a value node, for the metal bake
            v = nt.nodes.new("ShaderNodeValue")
            v.outputs[0].default_value = ms
            ms = v.outputs[0]
        emit = nt.nodes.new("ShaderNodeEmission")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(emit.outputs[0], out.inputs["Surface"])
        tgt = nt.nodes.new("ShaderNodeTexImage")
        nt.nodes.active = tgt
        me.materials[i] = m
        work.append((m, nt, emit, tgt, col, r, metal, ms))

    saved = (scene.render.engine, scene.cycles.samples, scene.render.bake.margin, scene.render.bake.use_clear,
             scene.render.bake.target)
    try:
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.render.bake.margin = 8
        scene.render.bake.use_clear = True
        scene.render.bake.target = "IMAGE_TEXTURES"
        for key in keys:
            for m, nt, emit, tgt, col, r, _metal, ms in work:
                nt.links.new({"col": col, "rough": r, "metal": ms}[key], emit.inputs["Color"])
                tgt.image = imgs[key]
                nt.nodes.active = tgt
            _only(ob)
            bpy.ops.object.bake(type="EMIT")
    finally:
        (scene.render.engine, scene.cycles.samples, scene.render.bake.margin, scene.render.bake.use_clear,
         scene.render.bake.target) = saved

    os.makedirs(out_dir, exist_ok=True)
    files = {}
    for key, img in imgs.items():
        path = os.path.join(out_dir, "%s_dirt_%s.jpg" % (tex_name, key))
        img.filepath_raw = path
        img.file_format = "JPEG"
        q = scene.render.image_settings.quality
        scene.render.image_settings.quality = 92
        img.save()
        scene.render.image_settings.quality = q
        img.source = "FILE"
        img.filepath = path
        img.reload()
        if key != "col":
            img.colorspace_settings.name = "Non-Color"
        files[key] = path
    # the game version: Principled reading the two pictures
    for m, nt, _emit, _tgt, _col, _r, metal, _ms in work:
        nt.nodes.clear()
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (300, 0)
        nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
        tc = nt.nodes.new("ShaderNodeTexImage")
        tc.image, tc.location = imgs["col"], (-500, 200)
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image, tr.location = imgs["rough"], (-500, -150)
        nt.links.new(tc.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(tr.outputs["Color"], b.inputs["Roughness"])
        b.inputs["Metallic"].default_value = metal
        if "metal" in imgs:
            tm = nt.nodes.new("ShaderNodeTexImage")
            tm.image, tm.location = imgs["metal"], (-500, -500)
            nt.links.new(tm.outputs["Color"], b.inputs["Metallic"])
        m.diffuse_color = (*bpy.data.materials[ob["dirt_clean_mats"][0]].diffuse_color[:3], 1.0)
    ob["cs_dirty"] = kind or "custom"
    print("DIRTY %s (%s): %d materials, %s" % (name, kind, len(work), ", ".join(os.path.basename(f)
                                                                              for f in files.values())))
    return files
