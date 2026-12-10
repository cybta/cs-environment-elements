"""Saves the code-built old room pieces as the interior catalog's assets (cs_environment_elements/interior/assets/old):

  bed_old.blend            BedOld140, BedOld90 (room_pieces.bed), BedOldBroken140 (bare broken frame)
  wardrobe_old.blend       WardrobeOld, WardrobeOldPainted          (painted: C_cottage_trim + the "Paint" layer)
  dresser_old.blend        DresserOld, DresserOldPainted
  nightstand_old.blend     NightstandOld
  desk_old.blend           DeskOld
  bookshelf_old.blend      BookshelfOld (with its books)
  trunk_old.blend          TrunkOld
  suitcases_old.blend      SuitcaseOldBrown, SuitcaseOldRed
  boxes_old.blend          BoxOldClosed, BoxOldSmall, BoxOldOpen
  rugs_old.blend           RugOldOval, RugOldRect, RugOldRolled
  picture_old.blend        PictureOld (origin = the wall point behind it)
  kitchen_units_old.blend  KitchenOldDrawers60, KitchenOldCupboard60, KitchenOldDrawerDoor60, KitchenOldSink60,
                           KitchenOldSink60Dirty, KitchenOldWallCupboard60 (origin = back-bottom-centre),
                           KitchenOldPantry75. The sinks are a cabinet + a "<name>_basin" child (ceramic sink, plug,
                           taps); the dirty one's basin is baked here by sink_dirt.py into
                           textures/kitchen_sink_belfast_old_dirt_{col,rough,metal}.jpg (its own pictures: the
                           house's kitchen_sink_belfast_* stay untouched)
  fridge_50s_dirty.blend / gas_stove_80s_dirty.blend   Fridge50sDirty / GasStove80sDirty: the baked-dirt copies
                           from cottage-timber-4.blend (appliance_dirt.py; their pictures are textures/*_dirt_*.jpg)
  pendant_lamp_80s_short.blend   PendantLamp80sShort: pendant_lamp_80s with a 35 cm shorter cord

Every object sits at the origin untransformed (the catalog places copies from their own transforms), materials are
the shared ones (OldWornWood, DarkSteel, C_cottage_lining / C_cottage_trim, ...; C_* merge into a house's own on
append), picture paths are saved relative.

Headless:  blender -b --factory-startup --python make_room_set.py   (ONLY=kitchen_units_old,bed_old to do some)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
for p in (HERE, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402

import appliance_dirt  # noqa: E402
import kitchen_pieces as kp  # noqa: E402
import room_kit as kit  # noqa: E402
import room_pieces as rp  # noqa: E402
import room_textures as tex  # noqa: E402
import sink_dirt  # noqa: E402

OUT = os.path.join(kit.ADDON, "interior", "assets", "old")
HOUSE = os.path.join(REPO, "..", "..", "carpentry simulator", "ref", "3D Models", "houses", "valey",
                     "West Side (old neighborhood)", "houses", "cottage-timber-4.blend")
PAINT = (0.60, 0.67, 0.66, 0.03)          # the faded sage-grey of cottage-timber-4's wardrobe


def _from_file(path, names):
    """Objects appended from another .blend, renamed {old: new}, put back at the origin."""
    path = os.path.normpath(path)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(names)
    out = []
    for ob, new in zip(dst.objects, names.values()):
        ob.name = new
        ob.parent = None
        ob.matrix_basis.identity()
        if ob.data is not None:
            ob.data.name = new
        out.append(ob)
    return out


def _short_lamp():
    (ob,) = _from_file(os.path.join(OUT, "pendant_lamp_80s.blend"), {"PendantLamp80s": "PendantLamp80sShort"})
    for v in ob.data.vertices:                 # the shade, bulb and the cord's lower end come up 35 cm
        if v.co.z < -0.3:
            v.co.z += 0.35
    ob.data.update()
    return [ob]


def _kitchen_units():
    coll = bpy.context.scene.collection
    made = [kit.obj(me, name, coll) for name, me in (
        ("KitchenOldDrawers60", kp.base_unit(0.6, fronts="drawers")),
        ("KitchenOldCupboard60", kp.base_unit(0.6, fronts="doors", seed=25)),
        ("KitchenOldDrawerDoor60", kp.base_unit(0.6, fronts="drawer_door", seed=24)),
        ("KitchenOldWallCupboard60", kp.wall_cupboard(0.6)),
        ("KitchenOldPantry75", kp.pantry(0.75)))]
    for name in ("KitchenOldSink60", "KitchenOldSink60Dirty"):
        cab, basin = kp.sink_unit(0.6, split=True)
        ob = kit.obj(cab, name, coll)
        bo = kit.obj(basin, name + "_basin", coll, parent=ob)
        made += [ob, bo]
    appliance_dirt.make_dirty("KitchenOldSink60Dirty_basin", None, net=sink_dirt.net(kp.sink_dims(0.6)),
                              tex_name="kitchen_sink_belfast_old")
    return made


SETS = {
    "bed_old": lambda: {"BedOld140": rp.bed(seed=1), "BedOld90": rp.bed(width=0.9, seed=3),
                        "BedOldBroken140": rp.bed_broken(seed=1)},
    "wardrobe_old": lambda: {"WardrobeOld": rp.wardrobe(), "WardrobeOldPainted": rp.wardrobe(paint=PAINT)},
    "dresser_old": lambda: {"DresserOld": rp.dresser(), "DresserOldPainted": rp.dresser(paint=PAINT)},
    "nightstand_old": lambda: {"NightstandOld": rp.nightstand()},
    "desk_old": lambda: {"DeskOld": rp.desk()},
    "bookshelf_old": lambda: {"BookshelfOld": rp.bookshelf()},
    "trunk_old": lambda: {"TrunkOld": rp.trunk()},
    "suitcases_old": lambda: {"SuitcaseOldBrown": rp.suitcase(),
                              "SuitcaseOldRed": rp.suitcase(0.58, 0.18, 0.38, colour=(0.2, 0.045, 0.03), seed=13)},
    "boxes_old": lambda: {"BoxOldClosed": rp.box(0.5, 0.4, 0.35), "BoxOldSmall": rp.box(0.38, 0.3, 0.26, seed=14),
                          "BoxOldOpen": rp.box(0.46, 0.36, 0.32, seed=15, open_flaps=True)},
    "rugs_old": lambda: {"RugOldOval": rp.rug(1.4, 0.85), "RugOldRect": rp.rug(1.3, 0.6, oval=False),
                         "RugOldRolled": rp.rug_rolled()},
    "picture_old": lambda: {"PictureOld": rp.picture()},
    "kitchen_units_old": _kitchen_units,
    "fridge_50s_dirty": lambda: _from_file(HOUSE, {"fridge-old-50s-1": "Fridge50sDirty"}),
    "gas_stove_80s_dirty": lambda: _from_file(HOUSE, {"stove-old-gas-80s-1": "GasStove80sDirty"}),
    "pendant_lamp_80s_short": _short_lamp,
}


def save(stem):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    made = SETS[stem]()
    coll = bpy.context.scene.collection
    if isinstance(made, dict):
        made = [kit.obj(me, name, coll) for name, me in made.items()]
        for ob in made:
            ob.data.name = ob.name
    else:
        for ob in made:
            if ob.name not in coll.objects:
                coll.objects.link(ob)
    for img in bpy.data.images:
        if img.source == "FILE" and img.filepath:
            img.filepath = os.path.normpath(bpy.path.abspath(img.filepath))
    path = os.path.join(OUT, stem + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    missing = [i.name for i in bpy.data.images if i.source == "FILE" and not os.path.exists(bpy.path.abspath(i.filepath))]
    tris = sum(len(p.vertices) - 2 for ob in made if ob.type == "MESH" for p in ob.data.polygons)
    print("SAVED %s: %s, %d tris%s" % (stem, ", ".join(o.name for o in made), tris,
                                      "  MISSING PICTURES " + str(missing) if missing else ""))


tex.make_all(force=False)
only = [s for s in os.environ.get("ONLY", "").split(",") if s]
for stem in only or SETS:
    save(stem)
    backup = os.path.join(OUT, stem + ".blend1")
    if os.path.exists(backup):
        os.remove(backup)
print("ROOM SET DONE")
