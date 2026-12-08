"""Nature section (formerly the TreeGen add-on): procedural trees and rocks.

Python grows a branch skeleton per species; one shared Geometry Nodes group
turns it into bark tubes and instanced foliage cards at one of three game
LODs, keeping LOD 0 inside a triangle budget. Export writes LOD 0-2 as FBX, plus a
LOD 3 impostor (two crossed planes with a texture rendered from the tree).
The Rock Generator panel makes boulders, jagged shards and layered slabs with LOD 0-2.
The Bushes panel: Flowers (flowers.py: tulips, hibiscus, petunias, with LODs); Hedge
(hedge.py: built to size, with LODs); Wind (wind.py): the game's tree wind, previewed in the viewport; Grass, a 10-triangle tuft that sways in the wind (shape keys + a looping action).
Meadow (meadow.py): Poly Haven's scanned grass tufts, meadow shrubs and moss, one or a patch.
"""

from . import bushes_ui, flower_bed, flowers, hedge, rock_ui, shrubs, ui, wind


def register():
    wind.register()
    ui.register()
    rock_ui.register()
    hedge.register()
    shrubs.register()
    flowers.register()
    flower_bed.register()
    bushes_ui.register()


def unregister():
    bushes_ui.unregister()
    flower_bed.unregister()
    flowers.unregister()
    shrubs.unregister()
    hedge.unregister()
    rock_ui.unregister()
    ui.unregister()
    wind.unregister()
