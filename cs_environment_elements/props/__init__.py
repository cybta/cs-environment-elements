"""Props section: outdoor props, listed in catalog.py: the old playground set (swing set,
slide, seesaw, merry-go-round, bench, bin; World > parks places the same models) and old
wooden electric poles (built by tools/props/build_electric_pole.py), the modern bridge's street lamps and
garden pergolas (tools/props/build_street_lamps.py, build_pergolas.py). Plus one generator: the Intex-style
swimming pool (pool.py), the pergola at any size (pergola.py) and the fire pit lounge (firepit.py), each with its
own panel under Props and LODs; the garden table (table.py), the plantation's greenhouses and raised beds
(plantation.py) and the planters (planter.py) are drawn as catalog pieces. The garden path
(garden_path.py) lays stones or slabs along a curve; the old mailbox (mailbox.py) gets a lot number."""

import os

from ..core.asset_ui import Catalog
from . import catalog, firepit, garden_path, mailbox, pergola, plantation, planter, pool, table

ASSET_DIR = os.path.join(os.path.dirname(__file__), "assets")

CATALOG = Catalog("PROPS", "Props", "cs_props", ASSET_DIR, "Props", catalog.KINDS)


def register():
    CATALOG.register()
    pool.register()             # after the catalog: their panels sit under the Props panel
    pergola.register()
    firepit.register()
    table.register()
    plantation.register()
    planter.register()
    garden_path.register()
    mailbox.register()


def unregister():
    mailbox.unregister()
    garden_path.unregister()
    planter.unregister()
    plantation.unregister()
    table.unregister()
    firepit.unregister()
    pergola.unregister()
    pool.unregister()
    CATALOG.unregister()
