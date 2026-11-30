"""Materials of the planters (props/planter.py; user, 2026-11-30: "planters and pots... multiple material for it").

MATERIALS lists the choices the panel offers. The stones, render, steel and oak are the houses' own materials
(core/neighborhood_materials), with the UVs scaled so their stones suit a pot (`uv`); cast concrete, corten steel,
terrazzo and terracotta have their own textures (tools/make_planter_textures.py). Glazed ceramic and painted metal
take any colour: one material per colour, so planters of other colours keep theirs.

Slots hands out material slots as the builders ask for them by name; a planter carries only the ones it uses.
"""

import os

import bpy

from ..core import neighborhood_materials as nm

# key -> (label, description, material name, UV scale, wall: thickness in m)
MATERIALS = (
    ("CONCRETE", "Concrete", "Cast grey concrete", "C_planter_concrete", 1.0, 0.035),
    ("CONCRETE_LIGHT", "Light Concrete", "Cast pale concrete", "C_planter_concrete_light", 1.0, 0.035),
    ("CONCRETE_DARK", "Dark Concrete", "Cast anthracite concrete", "C_planter_concrete_dark", 1.0, 0.035),
    ("TERRAZZO", "Terrazzo", "Polished pale cement with marble chips", "C_planter_terrazzo", 1.0, 0.035),
    ("TERRACOTTA", "Terracotta", "Fired clay with a faint lime bloom", "C_planter_terracotta", 1.0, 0.025),
    ("GLAZED", "Glazed Ceramic", "Glossy glaze in the Colour", None, 1.0, 0.025),
    ("CORTEN", "Corten Steel", "Weathering steel, rust orange", "C_planter_corten", 1.0, 0.008),
    ("STEEL", "Black Steel", "The furniture's anthracite steel", "C_villa_trim", 1.0, 0.008),
    ("PAINTED", "Painted Metal", "Satin powder coat in the Colour", None, 1.0, 0.008),
    ("OAK", "Oak", "The furniture's oak: boards between black steel corners, or staves in steel hoops",
     "C_villa_cladding", 1.0, 0.022),
    ("OAK_DARK", "Dark Oak", "The same in the dark slats' wood", "C_villa_slats_dark", 1.0, 0.022),
    ("RENDER", "White Render", "The villas' smooth white render", "C_villa_render", 1.0, 0.04),
    ("TRAVERTINE", "Travertine", "Warm travertine", "C_villa_travertine", 1.0, 0.04),
    ("LIMESTONE", "Fine Limestone", "Pale textured limestone", "C_limestone_fine", 1.0, 0.04),
    ("SLATE", "Dark Slate", "Dark stacked slate", "C_wall_slate", 1.5, 0.05),
    ("STACKED", "Stacked Stone", "Warm stacked stone", "C_wall_stone", 1.8, 0.05),
    ("ASHLAR", "Limestone Ashlar", "Coursed sandstone blocks", "C_villa_ashlar", 1.8, 0.05),
)
SPEC = {m[0]: m for m in MATERIALS}
WOODS = ("OAK", "OAK_DARK")
COLOURED = ("GLAZED", "PAINTED")
METALS = ("CORTEN", "STEEL", "PAINTED")
# key, label, description, material, UV scale
TOPS = (("SOIL", "Soil", "Dark planting soil", "C_bed_soil", 2.0), ("MULCH", "Mulch", "Bark mulch", "C_mulch", 1.0),
        ("GRAVEL", "Gravel", "A dressing of gravel", "C_world_gravel", 1.7))

STEEL, OAK, BLACK = "C_villa_trim", "C_villa_cladding", "C_tray_black"
LEAVES, LEAVES_DARK = "Nature_BushLeaves", "Nature_BushLeavesDark"
# Clipped greens: inside and from LOD2 the hedge's leaves (nature/hedge.py; user, 2026-11-30: "leaves texture same as
# we did in the hedge on the inner full green element"); the other plants' far stand-ins are plain greens
CORE, CLIPPED_FAR = "Nature_HedgeInner", "Nature_HedgeFar"
FAR, FAR_LIGHT, STEM = "C_planter_green_far", "C_leaf_green", "C_planter_stem"
BUSH_TEX = os.path.join(os.path.dirname(os.path.dirname(__file__)), "nature", "textures", "bush.png")


def _recipe(name, tex, scale, base, rough, **more):
    nm.RECIPES.setdefault(name, dict(tex=tex, scale=scale, base=base, rough=rough, **more))


_recipe("C_planter_concrete", "planter_concrete", 1.0, (0.3, 0.3, 0.29), 0.75)
_recipe("C_planter_concrete_light", "planter_concrete", 1.0, (0.55, 0.54, 0.51), 0.75, tint=(1.85, 1.8, 1.7))
_recipe("C_planter_concrete_dark", "planter_concrete", 1.0, (0.07, 0.07, 0.07), 0.75, tint=(0.25, 0.26, 0.27))
_recipe("C_planter_corten", "planter_corten", 1.0, (0.2, 0.06, 0.02), 0.8)
_recipe("C_planter_terrazzo", "planter_terrazzo", 1 / 0.6, (0.6, 0.58, 0.54), 0.4)
_recipe("C_planter_terracotta", "planter_terracotta", 1 / 0.8, (0.4, 0.13, 0.06), 0.85)
nm._SPECIAL.setdefault(STEM, lambda n: nm._new(n, (0.09, 0.055, 0.03), 0.9)[0])
nm._SPECIAL.setdefault(FAR, lambda n: nm._new(n, (0.06, 0.185, 0.022), 0.9)[0])         # the plants from LOD2
from . import plantation_mats      # noqa: E402,F401  (adds C_bed_soil, C_tray_black, C_leaf_green to the recipes)


def _linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def coloured(kind, color):
    """Glazed ceramic or painted metal in an sRGB colour."""
    tag = "".join(f"{round(max(0.0, min(1.0, v)) * 255):02x}" for v in color)
    name = f"C_planter_{kind.lower()}_{tag}"
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat, _nt, bsdf = nm._new(name, _linear(color), 0.14 if kind == "GLAZED" else 0.42)
        if kind == "PAINTED":
            bsdf.inputs["Metallic"].default_value = 0.1
    return mat


def _leaves(name, tint=None):
    """The flowering bush's leaf and flower picture as a plain cutout (nature/textures/bush.png: leaf left, flower
    right), tinted for clipped greens."""
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    from ..nature import grass
    mat = grass.cutout_material(name, BUSH_TEX)
    if tint:
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.location = (-250, 300)
        nm._sock(mix.inputs, "Factor_Float").default_value = 1.0
        nm._sock(mix.inputs, "B_Color").default_value = (*tint, 1.0)
        nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, nm._sock(mix.inputs, "A_Color"))
        nt.links.new(nm._sock(mix.outputs, "Result_Color"), bsdf.inputs["Base Color"])
    return mat


def resolve(name):
    """Material by name: a recipe, or one of the plants' picture materials."""
    if name == LEAVES:
        return _leaves(name)
    if name == LEAVES_DARK:
        return _leaves(name, (0.5, 0.62, 0.5))
    if name in (CORE, CLIPPED_FAR):
        from ..nature import hedge
        return hedge.inner_material() if name == CORE else hedge.far_material()
    if name == "Nature_FernFrond":
        from ..nature import fern
        return fern.material()
    if name == "Nature_GrassBlades":
        from ..nature import grass
        return grass.cutout_material(grass.MAT, os.path.join(grass.TEX, "grass_blades_diff.png"))
    return nm.ensure(name)


class Slots:
    """Material slots by name, in the order the builders first ask for them."""

    def __init__(self, g):
        self.g = g
        self.names, self.mats = [], []

    def __call__(self, name):
        if name not in self.names:
            self.names.append(name)
            self.mats.append(resolve(name))
        return self.names.index(name)

    def body(self):
        """The planter's own material."""
        key = self.g.material
        if key in COLOURED:
            mat = coloured(key, tuple(self.g.color))
            if mat.name not in self.names:
                self.names.append(mat.name)
                self.mats.append(mat)
            return self.names.index(mat.name)
        return self(SPEC[key][3])


def tile_u(key):
    """Repeats per metre of UV the material makes along U (1.0 for plain ones)."""
    name = SPEC[key][3]
    s = nm.RECIPES.get(name, {}).get("scale", 1.0) if name else 1.0
    return s[0] if isinstance(s, tuple) else s
