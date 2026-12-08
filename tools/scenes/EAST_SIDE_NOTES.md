> **2026-11-28: east.blend is RETIRED.** The east side is now one .blend per building + "East Side Road and env.blend"
> in `C:/cybta/carpentry simulator/ref/3D Models/houses/valey/East Side/` (split_valley.py), exported with
> export_valley.py (export_house.py + export_env.py). east.blend and its backups are in
> out/archive_before_split_2026-11-28/; everything below that edits or exports out/east.blend is history.

# Valley east side: houses, villas, shops — handoff notes

Status 2026-11-25: **the drawing is in and read; waiting on the user's answers** (below). Nothing is built yet. Read
this first in a new session, then the old neighbourhood's scripts in this folder (the same pipeline, done once already).

## The drawing as received (2026-11-25)

`out/east_roads_sizes-with-houses.png` (+ the layered `out/east_roads_sizes.psd`): the sheet pasted on a bigger canvas
(4605 x 3219) at the SAME scale, offset (175, 562) px (found from the corner marks). It does NOT use the colour code:
- villas and houses are pasted top-down PICTURES (one villa, one house, copied and rotated), not filled footprints.
  They are drawn big: villa roofs ~62 x 39 m, house roofs ~47 x 25 m (their cars are ~2.3x real size);
- shop rows = grey 128 blocks with black dividers (2 rows of 3, each block ~103 x 37 m) on parking pads
  (183, 184, 178), ~9,500 m2 each; lot outlines red as asked; text labels for the names; "Park" east of Villa 6.
- Roads redrawn: kept the bridge road, the main street through the houses, the west connector and the east curve;
  removed the second north-south road + its cross link, the old south road (now the shops 4-6 parking) and the east
  stub; NEW: the north loop past the villas, villa driveway stubs, parking accesses. Old 3 m driveways that don't match
  the pictures are leftovers.
- Lots: 6 villas ~8,500-10,600 m2, 11 houses ~4,000-7,300 m2 (about 10x the island lots). Villa 1's lot reaches into
  the river (17 % water); villas 2-5 run 7-26 % past the flat land to the north (the sheet's top edge hid that).

`read_east_drawing.py` (numpy + Pillow: run it with Inkscape's Python, `C:/Program Files/Inkscape/bin/python.exe`;
~3 min) -> `out/east_drawn.json` (lots, drawn buildings with front direction, shop rows, parking, all in Blender
metres) + `out/east_drawn.png` (the redraw: pale = as drawn, solid = the generator at real size, red arrow = front;
drawing code in `east_drawn_render.py`). Lot names/seeds and label positions are hand-listed in the two scripts.

**Decided 2026-11-25 (user): shrink it.** "Make this part ~7 times smaller, House 10's land 650 m2, squeeze
everything down, keep the streets and the shapes; I like this neighbourhood." -> `plan_east.py ["House 10" 650]`
(Inkscape's Python) scales east_drawn.json by one factor about a point on the bridge road (bridge end fixed, roads
stay 7 m, lots trimmed back from the road, the factor solved so House 10 = 650 m2 after the trim; the centre as near
the bridge as the flat land allows), drops the drawn driveway stubs (each house / villa gets a 3 m drive from its
front to the road) and writes `out/east_plan.json` + `out/east_plan.png` (`east_plan_render.py`). Shared helpers:
`east_raster.py` (morphology, labelling, outlines, rectangles, road centrelines by thinning). THIS plan is what
make_east.py builds from; the terrain's east roads get replaced by its roads.
Result 2026-11-25: factor 0.417 (areas x0.174), centre (-63.1, -15.7) on the bridge road (~98 m east of the bridge
end (-161.2, -21.2)); House 10 652 m2; villa lots 1,440-1,790 m2, house lots 650-1,200 m2; buildings (the pictures
squeezed, their cars now life size) villas ~24-29 x 15-18 m, houses ~19-20 x 10 m, shop rows 43 x 15.5 m (3 shops of
14 m) on ~1,500-1,650 m2 parking; 640 m of 7 m road.
Then (user, 2026-11-25): **every shop 7 x 8 m** (both rows: 21 x 8 m, each row keeps its back line; `SHOP_W/SHOP_D`)
and **a back road for Shops 1-3**: from the bridge road up the parking's west side (1 m clear) and east into the back
of the lot (`BACK_ROADS`, built from the pad's outline so it follows the plan; saved under `added_roads`). Parking
tarmac now 1,353 / 1,469 m2; ~694 m of road. Waiting on: OK of the placement (as near the river as the flat land
allows), building villas/houses at the squeezed sizes (bigger than the presets), shop fronts toward the parking,
then a go for the terrain roads + make_east.py.

Open questions put to the user before the shrink (2026-11-25; sizes and the off-flat lots are settled by it): building size (real generator sizes vs as big as the pictures); Villa 1
in the river and villas 2-5 off the flat land (trim the lots or flatten more terrain); shop fronts (assumed: toward
their parking, so shops 1-3 turn their backs to the bridge road); villa style (assumed gable, the pictures have
pitched roofs) and house preset; which lots are the story's workshop, player's home and Mrs. Harper.

## What the user wants

- Fill the valley's east side (the road network east of the river, past the bridge) with **3 shops, the houses
  (mid-range) and the villas**, built with this add-on's generators: House, Modern Villa, Gable Villa, Shopping Row.
  LODs, far-LOD bake (`buildings/lod_bake.py`) and one export, like the old neighbourhood (user, 2026-11-26).
- The user draws the lots themselves on the sheet (below), like they did for the old neighbourhood.
- **After this:** bring the guard hills / mountains closer to the built areas, so there is no huge empty
  forest to wander (game TODO.md).

## The sheet to draw on

`out/east_roads_sizes.png` (4046 x 2610 px, **6 px = 1 m**, north up; `out/east_roads_sizes.json` = px -> world).
- Map area: rows 0-2099. World (Blender metres): x = -201.167 + px / 6, y = 174.893 - py / 6; Godot x = x, z = -y.
  Same frame as the first sheet `out/east_roads.png` (identical map, no sizes panel).
- Rows 2100+: colour key, the building sizes at the same scale, the island's lot sizes. Not map: a reader must
  only look at rows < 2100.
- Colours to use (same as the key): **lot / fence outline red (194, 26, 26)**, footprints FILLED: **house grey
  (171, 171, 171)**, **villa purple (140, 80, 170)**, **shop blue (40, 90, 200)**, plus a **number per lot**
  (as with the old neighbourhood, note each number's pixel position by eye when reading the drawing).
- Existing roads: grey 128 (7 m), driveways grey 150 (3 m); the 27 driveways are where the user's original
  drawing put houses. Flat land is tinted cream, water light blue.
- Which type each footprint is comes from its colour; the door / front side should face the nearest road or
  driveway (as read_old_neighborhood_drawing.py does: the side whose normal points most toward the lot's gate).

## Building sizes (measured, `measure_building_sizes.py` -> `east_type_sizes.json`)

walls = the building (width along the street x depth); all = with what it brings (sidewalk; villas: driveway +
paving in front; shops: street sidewalk).

| Type (panel preset) | walls (m) | all (m) | floors, height |
|---|---|---|---|
| House 100 m2 | 11.7 x 8.6 | 13.3 x 10.2 | 1, 5.9 m |
| House 130 m2 | 9.3 x 7.0 | 11.0 x 8.6 | 2, 8.3 m |
| House 200 m2 | 11.7 x 8.6 | 13.3 x 10.2 | 2, 8.8 m |
| Modern villa 200 / 240 / 320 m2 | 10.0 x 12.0 / 10.2 x 13.7 / 11.6 x 15.6 | 10.9 x 21.1 / 11.1 x 22.8 / 12.5 x 24.7 | 2, 6.4 m |
| Gable villa 170 / 200 / 260 m2 | 9.1 x 10.7 / 9.7 x 11.7 / 10.9 x 13.2 | 15.4 x 19.8 / 16.0 x 20.8 / 17.2 x 22.3 | 2, 8.7-9.5 m |
| Shopping row, 3 shops | 19.8 x 10.0 | 21.5 x 13.6 | 2, 9.8 m |
| Shopping row, 4 shops | 25.3 x 10.0 | 27.0 x 13.6 | 2, 9.8 m |

The generators fit the walls to the area asked for, so a drawn footprint maps to an area (W x D x floors) and the
nearest preset; Shopping Row has Shops (count), Shop Width (5 m default) and Depth (10 m) settings.

## Island references (what the east side replaces; `carpentry simulator/blender_src/terrain/out/site_plan.json`)

- N1: 22 house lots (10 x "50", 7 x "70", 4 x "140", 1 workshop "WS"), fence areas: 50 ~570 m2, 70 ~640 m2,
  140 ~1580 m2, workshop 516 m2. N2: 9 villas (5 modern ~1100 m2, 4 gable ~950 m2). 3 shop sites 30 x 24 m.
- The story uses island lots: **H01 = the workshop, H14 = the player's home, H18 = Mrs. Harper**, Jennifer's
  office upstairs in the Shopping Centre (knowledge pack §16a). When the valley becomes the game map, those need a
  home on the east side: ask the user which drawn lots they are.
- Old neighbourhood cottage lots: ~490 m2 median (about 20 x 25 m).

## Terrain state

- The east network is at `EAST_SHRINK.center = (175, 5)` (`carpentry simulator/blender_src/terrain/
  valley_road_centerlines.py`). On 2026-11-26 it was tried at (200, 25) (32 m further from the river); the user
  preferred (175, 5) and it was restored from `blender_src/terrain/out/backup_before_east_away_2026-11-26/` (exact
  files) + the Desktop `HeightmapTerrain_before_east_away_2026-11-26.blend`. If the roads move again, re-run
  `extract_east.py` and `draw_east_roads.py` and give the user a NEW sheet (they may be drawing on the old one).

## The Blender scene (2026-11-25, user: "start with the blender file: road with a sidewalk, houses, shops, villas;
## House 1 is a coffee shop, Sam's Caffee")

plan_east.py now also puts **1.8 m sidewalks** on every street (not on the parking accesses or the shops 1-3 back
road), trims the lots and parking to the sidewalk's outer edge and re-solves the factor so House 10 stays 650 m2
(now x0.428), and writes the surface map `out/east_plan_surfaces.png` (class x 50: 1 asphalt, 2 sidewalk,
3 parking, 4 driveway; mapping in east_plan.json "surfaces").

`make_east.py` (`blender -b --factory-startup --python make_east.py`, ~20 s, + renders; RENDER=0 skips them) ->
`out/east.blend` + `out/east_top / aerial / cafe / street.png`. Modules in `east/`:
- `surfaces.py` (built after the buildings): an asphalt base (streets, parking, under the sidewalks) and the raised
  sidewalks (+0.18 m, 0.15 m kerb, kerb faces on every edge) as 0.5 m terrain-following cells whose outline corners
  are snapped onto the exact edges (3.5 m / 5.3 m from the centrelines, the pads, 1.5 m either side of each
  driveway as built), so kerbs run smooth; 3 m driveways (C_path) from each front (a villa: the front end of its own
  driveway) to the asphalt; nothing over the river (the bridge spans it). It does not read
  east_plan_surfaces.png (that map is for the terrain's road masks later);
- `buildings.py`: (first build) House (2 floors, ~16-18.5 x 10.5 m), Gable Villa (300-360 m2, 11.6 m wide = the
  generator's max; own driveway, some with a pool), Shopping Row 3 x (7 x 8 m) (24.8 m long with the stair bay),
  and a two-shop café row on House 1; all changed by the user's fixes (below);
- `fences.py`: Modern fences on the lot outlines (shared sides once), gate + door + mailbox (lot number) where the
  driveway comes in; villas 1.8 m, houses 1.4 m.
Heights: a house / villa at the median ground under it; a shop row with its own sidewalk's top level with the street
sidewalk (terrain + 0.18) at its front edge.

**Fences, gates and doors (2026-11-25, the user's screenshots; add-on TODO "East side fixes" 6):**
- `east_lots.py` (called by plan_east.py after the lots are laid out): straight lot sides between the real corners
  (where a side starts / stops along a street, turns >= 30° elsewhere, and along a street where it bends > 1.5 m off
  straight: the cul-de-sac), corners of neighbours within 1.5 m merged and a corner on a neighbour's side inserted
  there, so a shared side is one fence; sides cutting into a sidewalk / road moved back (corners slide along the
  sides beside them). The gaps between Villas 4 / 5 / 6 and round House 1's shop side are in the drawing: two fences.
- houses: `buildings.py _house_parking`: a PAD_W x PAD_L (3 x 6 m) parking space beside the house, away from the
  front door when there's room (else the roomier side; the house slides over if it must), its strip runs along the
  front through the gate to the asphalt (the driveway); the house layout is retried until its ENTRANCE is on the
  street wall (and the stairs aren't too steep); `door_start` (in front of the door) -> `to_walk` (onto the
  sidewalk): a 1.2 m footpath (`surfaces.walk`), and the fence's door where it crosses (fences.py `_door_side`),
  the mailbox pillar on the side away from the gate;
- villas: gate on their own driveway (carport), door where their FrontPath meets the fence (+ a walk to the
  sidewalk across any verge);
- all houses two floors (user, round 2; `set_house`); a house whose parking strip would miss the street (a road's
  end in front of it: House 5) slides sideways until it runs onto it (`_slide_to_street`).
- round 2 (user): `east_lots.py` joins a short side with no neighbour beside a street front into that front (House
  5, Villa 1, House 4: one straight front set back off the road's end), irons out traced jogs < 0.4 m first and
  takes out corners turning < 6° last (every lot 4 sides, Villa 1 8);
- **level ground** (user, round 2: "the land should be flattened and the fences straight on the Z axis"):
  `east/ground.py FlatGround` wraps the terrain for the whole build: LEVEL = the median ground under the lots and
  pads (42.99 m) over every lot, pad and street (+ sidewalks) 1 m wider, blended back over 12 m; a street whose ground
  is > 1.5 m below the level (the bridge road's bank) keeps the terrain. Cut up to 4.1 m (House 5's back), fill up to
  1.6 m. The game's valley heightmap is NOT changed yet: the terrain step must level it the same way (the numbers are
  in `out/east_built.json` "ground").

**The user's fixes, done 2026-11-25** (add-on TODO "East side fixes" 1-5):
- Shops 1-3 face the bridge road (`plan_east.py FACE_STREET`; the plan's shop row has `faces`: "street" / "parking"),
  set forward in make_east so its 2.6 m sidewalk meets the street's at the pad edge. Shops 4-6 face their parking.
- No café building: House 1 is a house. `make_east.py SHOP_SIGNS = {"Shops 1-3": ["Sam's Caffee", None, None]}`
  (plan numbering: shop 1 nearest the bridge; the generator counts along its own +X, build_shops maps the two).
- Houses 100-140 m2 in all, 1 or 2 floors (seeded); a too-steep-stairs layout is retried with other seeds, then 1 floor.
- Villas: `make_east.py VILLA_STYLES` (Modern 280-340 m2, Gable 300-360 m2).
- Facades `GATE_GAP` = 4 m behind the gate (the villa's own driveway / path = 4 m, `villa.FRONT_YARD` patched for
  the build); sideways on the plan's line, or slid so the driveway is on it if it would miss the street.
- make_east writes `out/east_built.json` (walls, sizes, floors, gate distance, driveways, shop signs and door
  points) and runs `east_plan_render.py` (Inkscape's Python) to redraw `out/east_plan.png` with the buildings as
  built; plan_east.py alone draws the pictures' rectangles ("as drawn"). `east_plan_surfaces.png` still has the
  plan's driveways (from the pictures): the terrain step should take the driveways from east_built.json.
Not yet: street lamps, trees / yard things, parking bays, the export. Terrain: everything is 42-44 m except House 5
(its footprint spans ~2 m of the slope at the flat land's edge, so part of it is in the hill) -> the terrain step
must flatten the new layout.

**The cul-de-sac by Houses 4-6 (2026-11-25, the user's screenshot: red fence lines, a round shape = "a small
fountain later"; "the fences should be aligned with the sidewalk; remove the curved end of the road, cut it straight,
the fountain in front of it"):**
- `plan_east.py CUL_DE_SACS = ["House 5"]`, `cut_ends`: the road whose free end is nearest House 5 is refitted as one
  straight line (its straight run + the street straight on through the junction, PCA), starts on that line at the
  junction and stops SQUARE where the old curled end's asphalt reached (`flat_ends` [[road, 0|-1]]); the fountain
  spot (r FOUNTAIN_R 3.8 m, the user's circle measured from the screenshot: on the centreline ~30 m past the
  junction) FOUNTAIN_GAP 2.5 m beyond the end, on a plaza the street's width (10.6 m) with a round far end; the
  no-build `lane` runs on LANE 30 m so the lots either side are cut straight. All in east_plan.json "cul_de_sacs".
- `east_lots.py _align_streets`: a street side whose street runs straight along it (centreline within 0.6 m of a
  line, < 20° off) goes exactly onto the sidewalk's outer edge (+ CLEAR 0.1 m); its corners slide along the sides
  beside it. Houses 4 / 5 / 6 now 5.4 m off the centreline, House 6's far corner 5.56 m (the street starts to bend).
- Blender: square road ends in `surfaces._segments/_nearest` (and make_east's `to_asphalt`), the plaza paved at
  sidewalk height with kerbs, `surfaces.fountain_spot` a placeholder basin in "ES Fountain (placeholder)", the plaza
  and lane levelled (`ground.py`); renders `east_culdesac_top.png` + `east_fountain.png`.

## The user's own villas + villa fences (2026-11-26)

**east.blend now holds the USER'S villas**, placed by hand (the generated "ES Villas" are gone): Villa 1
villa-mediterranean-1 (with a podium), 2 villa-gable-2, 3 villa-modern-2, 4 villa-modern-1, 5 villa-mediterranean-2,
6 villa-gable-2.001 (east_built.json `user_villa`). **Never run make_east.py over it** (it rebuilds everything);
edit east.blend in place, as `east_villa_fences.py` does (`blender -b --factory-startup out/east.blend --python
east_villa_fences.py`, DRY=1 prints only; backups `out/east_before_villa_fences_<date>.blend` + the two JSONs):
- Villas 2-6 share their sides: the wedges between 4 / 5 and 5 / 6 closed (back corners merged at the middle);
- **Villa 1 = the house of the president of the republic** (user): its lot a rectangle square to the villa round its
  podium, 12 m either side, 25 m behind it (the pool side), the street front kept: 1,704 -> 4,715 m2 (written into
  east_plan.json, `"president": true`, so the terrain step levels it too);
- gates on each villa's own driveway (a Mediterranean villa has none: 6.5 m beside its door, the side with more
  front), doors in line with the villa's front door; villa driveways / walks, the sidewalks' driveway cuts and the
  terrain preview rebuilt (level kept at 42.99 m: `FlatGround(level=)`). Renders `out/east_president_top.png`,
  `out/east_villas_top.png`.

## In the game (2026-11-26)

`export_east.py` (`blender -b --factory-startup out/east.blend --python export_east.py`, ~45 s, nothing saved) ->
`carpentry simulator/data/models/valley/east_side.glb` (~101 MB): East Side + the user's villa collections, fence LODs
built (their LOD collections are linked in for the selection), each building's LOD0 merged into Exterior / Inside /
Glass + its front door (`_GF_Doors`, `_GF_FrontDoor`, `_EntranceDoor`), outside floors (terrace, loggia, courtyard,
gallery, balcony, carport) kept outside, far LODs baked (`out/bake_east`), ".001" names made unique without the dot.
The game's side (EastSide node, terrain levelling, road masks): its knowledge pack, section 16d.

## Next steps once the drawing is in

1. DONE 2026-11-25: `read_east_drawing.py` -> `out/east_drawn.json` + `out/east_drawn.png` (see above). Still to
   do there once the user answers: road centrelines for step 4.
2. `make_east.py`: like `make_old_neighborhood.py`: each footprint -> the generator of its type, sized to it, front
   to the road; fences on the outlines (modern / stone fences for villas, see `buildings/fence_modern.py`); ground
   heights from `valley_height.exr`. Saves `out/east.blend` (the user may hand-tune it after: then never rebuild
   over it without asking).
3. `export_east.py`: like `export_old_neighborhood.py` (LOD0 merge, far-LOD bake, Bump skip, LEAVE_OUT) ->
   `carpentry simulator/data/models/valley/east.glb`; a Godot node like `OldNeighborhood`
   (`scripts/world/old_neighborhood.gd`: LOD ranges, collision, door rule; the paint shaders only matter for cottages).
4. Clear / repaint the east roads in the terrain masks if the drawing changes them (as
   `valley_old_neighborhood_masks.py` did for the old quarter).

Tools in this folder: `extract_east.py` (Blender, terrain .blend read-only -> `east_layout.json`),
`draw_east_roads.py [name]` (system Python + Pillow -> `out/<name>.png/.json`), `measure_building_sizes.py`
(Blender -> `east_type_sizes.json`).

## Fixes 2026-11-28 (user's screenshots)

- **Villa 1 flying**: the user's placement left its podium 0.75 m over the level (42.99 m). `east_villa1_ground.py`
  lowers the villa's root 0.756 m (podium 1 cm into the ground) and lifts only its FrontPath slab back to 2 cm over
  the ground. Backup `out/east_before_villa1_ground_2026-11-28.blend`.
- **Bare ground beside the parking** (the "gravel strip" next to the sidewalk by shops 4-6, and the thin L round
  shops 1-3's parking): the pads are cut separately and never quite met the street / sidewalk / back road.
  `surfaces.Field.classes` now paves a point lying BETWEEN a pad and a street edge when the two distances add up to
  <= PAD_GAP 3 m (nearest pad and street points on opposite sides), any slit <= PAD_SLIT 2 m round a pad, and
  `_fill_holes` paves unpaved pockets <= MAX_HOLE 4 m2 closed in by paving (grass islands stay). `east_resurface.py`
  rebuilds only east-asphalt in east.blend in place (keeps its materials / collections; backup
  `out/east_before_resurface_2026-11-28.blend`). The sidewalk between the street and shops 4-6's parking is still
  there (it follows the street, bulging where the junction widens).
- **Dark wedge on modern-fence pillars**: not geometry. Blender exports the fence materials double-sided; each slat
  panel's frame end lies exactly on the pillar's side face, facing the other way, so the two z-fight. The game's
  EastSide draws the fences' solid LOD0 parts front faces only (`_one_sided`); the LOD cards stay double-sided.
- Re-exported (`export_east.py`) after both .blend edits.

## Shipped 2026-11-29 (export_valley pipeline, the per-building files)

Exported the 19 placed buildings (houses 7-17, both shop rows, the 6 villas) + "East Side Road and env.blend" to
`carpentry simulator/data/models/valley/east/` (driver: run export_valley.run per building, then the env file; the
houses folder also holds old / backup .blend files that are NOT placed, so don't export the whole folder blindly).
Fixes on the way:
- export_house.py: root found by the FILE name first (houses 12-17 were split from copies of 1-6, scenes kept old names);
- export_env.py: skips collections switched off for render (the procedural road-follow set; road-raster is shown) and
  empty leftover roots (old east-*-fence); bakes UVs from math nodes (export_uv_math.py: Road_Asphalt from UVMeters,
  Road_Asphalt_Junction from world position) so the road markings survive glTF;
- lod.cull_hidden samples along long faces: merged fence slats / plinths (and some building walls) were dropped from
  LOD1-3 when their centre + corners sat inside pillars. Every fence and building LOD rebuilt;
- villa + shop LODs were 0.2 m / 0.15 m (Med. villa 1: 1.4 m) low: rebuilt in their files.
Game: EastSide treats "fence-*" as fences and "road-*" / "crosswalks" as always-drawn ground, "road-*" collides.
Open: the terrain's levelling / road masks still follow the OLD street plan (valley_east_side_terrain.py), the road's
west end is up to 0.3 m under the terrain by the river; the sidewalk cuts show the terrain beneath.

## Villa 2 lot furnished (2026-11-30)

User: "furnish the Lot of Villa Nbr. 2, follow the materials used on the Villa, flag if we are missing something".
`east_villa2_lot.py` + `villa2_lot_kit.py` put the yard in Villas/villa-gable-2.blend, collection "villa-gable-2 Yard"
(a zone per sub-collection, villa space), as the cottages' yards; backup East Side/backups/villa-gable-2_before_yard.blend.
Every path is slabs, straight runs meeting square (user, same day: "always use the slab path for this project").
169 meshes, 65k triangles without trees. No LODs on the yard props: the game draws every yard object it finds and
hides them past PROP_END (50 m), so `export_house.py` now leaves out their LODs / far stand-ins, the path curves and
tree- / bush- / rock- (stood in Godot). NOT exported to the game yet. A rerun replaces hand edits in the yard.
Missing pieces found: parasol, outdoor dining chair, side table, pool ladder / shower / real pool basin, paving area
(non-path), planting bed, modern swing / slide / sandbox, modern clothesline, modern garden tools / hose reel, compost
bin, car, garden gate motor / AC / pool pump.
Check: ground is 42.962 in terrain-preview (yard stands on it), the notes say 42.98-42.99 in the game; villa paths' tops
are 42.982, so they may flicker or go under there.
Light props (user, same day): hose, firewood sheds and wheelie bins are now light in the catalog (build_light_props.py),
the originals are its "(High Detail)" pieces; the yard went from 81.5k to 65.3k.

## Villa 2's garden after the user's picture (2026-12-01)

User: design Villa 2's lot like Desktop/ref/villa2.jpeg (made from our own top render: its pool and house land on the real
ones). `villa2_garden.py`, called by `east_villa2_lot.py`: 16 planting beds (mulch + stone edge, each bed's plants one
mesh), rose arch with gate, wisteria arbor, trellises (props/build_garden_arches.py), back hedge and the curved one,
gravel areas, orchard, boulders, more lights; dog house and spring rider. Beds away from the paths use the plants' lighter
LOD1 shape. The winding path is SLABS on a gentle curve. Backup backups/villa-gable-2_before_garden_2026-12-01.blend.
About 114k triangles without trees (65k before), 32k of it flowers. Trees and boulders are stood in Godot. NOT exported.

## Flower LODs (2026-12-01)

User: flowers LOD0 to 20 m, LOD1 to 30, LOD2 "at 35" (30-40), the poster from 40, hidden past 50. nature/flower_*.py have four
shapes (3 = the poster); villa2_garden.planted() makes 31 chunks of up to 7 m (empties flowers-bed-<name>-<n> with _Near, _LOD1-3);
export_house.py keeps the LODs of "flowers-*" only; the game's old_neighborhood.gd FLOWER_LODS switches them (no collision, no
shadow from LOD2 on). All of Villa 2's flowers: 42,315 / 24,563 / 10,570 / 2,896 triangles. villa2_flower_lods.py upgrades the
beds in a saved villa file and touches nothing else. Run on the real file later the same day.

2026-12-01, later: the shrubs' sheet is made from the user's photographs (tools/sources/flowers/new; 2048 px, the same cells, so
placed meshes follow): the rose is now their pink hibiscus, the wisteria their bougainvillea. Kinds keep their keys (ROSE,
WISTERIA, CLIMBING_ROSE) for saved files; only labels changed. New: geranium, marigold, Planting Bed / Gravel (nature/flower_bed.py,
shared with villa2_garden.py) and Hedge Along Curve.

## Yard LODs (2026-12-01)

User: the rest of the yard gets LODs like the flowers (20 / 30 / 40 / 50 m). Step 1: export_house.py yard_lods() builds LOD1-3 at
export, in memory, for every yard prop with lod_from / lod_to parts (90 in Villa 2: 40,303 / 29,279 / 8,926 / 7,192); levels that
save under a tenth are left out. The game: old_neighborhood.gd YARD_LODS, _has_lods, _lodded(yard). This also holds for the west
side's cottage yards at their next export. Step 2, not done: 67 props without far versions, 38,358 triangles. Far planters lose
their pink flowers and far raised beds turn into green slabs (the generators' own stand-ins). Step 2 (same day): yard_auto_lods.py makes LODs at export for
41 of the other 67 (hidden faces off, decimated; simple props under 320 triangles only lose hidden faces; climbers, ferns and the
woodshed have their own rules). Villa 2 EXPORTED 2026-12-01 14:52 (30 new textures, none overwritten); the game's previous files are in
East Side/backups/game_villa-gable-2_before_2026-12-01. Not yet seen in the running game.

## Slit under the gable (2026-12-01)

User's screenshots: modern houses had an open slit all round the top of their walls, under the gable. Cause: <root>_TopCeiling (the
20 cm ceiling slab, z 5.8-6.0) is also the strip of wall between the top floor's walls and the gable; the exporter filed it with the
interior parts, which the game hides unless you stand at the front door. export_house.py now splits its four edge faces into
<root>_CeilingEdge (an exterior part, merged into _Exterior); top and underside stay inside. Affects east-house-1..17, villa-modern-1/2
(the gable and Mediterranean villas, shops and cottages have no such slab). Re-exported all 19 on 2026-12-01 ~15:00 (textures
unchanged, node lists unchanged); old files in East Side/backups/game_east_houses_before_ceiling_edge_2026-12-01. Done while the
user's Godot editor was open (started 14:54): it has to reimport them. Not seen in the running game yet.

## Villa 3 lot furnished (2026-12-02)

User: "furnish Villa 3 same as we did in Villa 2" (Villa 3 = villa-modern-2). `east_villa3_lot.py` + `villa3_garden.py` (same kit as
Villa 2, reuse villa2_lot_kit / villa2_garden's bed + planted) put the yard in Villas/villa-modern-2.blend, collection
"villa-modern-2 Yard"; backup East Side/backups/villa-modern-2_before_yard_2026-12-02.blend. The lot's own pool, terrace deck +
pergola, driveway, front path and shrub bed stay; added: slab paths round both sides, dining set on the deck, outdoor kitchen,
poolside loungers, gazebo, fire pit + woodshed, greenhouse + raised beds, kids' corner, 14 planting beds, hedges, trellises,
rose arch, wisteria arbor, 20+ garden lights, boulders and trees (the last two stood in Godot). NOT exported to the game yet, no
flower/yard LODs checked. The villa's ground is ~0.011 over its root (terrain 42.962), the yard uses 0.02 like Villa 2.

## Dog house, modern sandbox, realistic shrubs (2026-12-02)

User: (1) the dog house of Villa 2 and Villa 3 closer to the fence door; (2) a modern sandbox without logs in the modern playground;
(3) realistic instead of low-poly trees and bushes. `villa_touchups_2026_12_02.py` (run per villa file, backups
`East Side/backups/<villa>_before_touchups_2026-12-02.blend`) did all three on the saved files without rerunning the yard
generators: the dog house stands beside the front path inside the door (Villa 2 (-2.3, -9.2), Villa 3 (3.4, -11.9)); the old log
sandbox is Props > New > Playground > Sandbox (`SandboxNew` in playground_new/games.py, 2.7 m, rounded blue curb, red-capped corner
posts, the old sand maps; blend rebuilt); the front beds' icosphere blobs and cones (villa_dress._front_garden: `<villa>_Shrubs`,
`_ShrubsLight`) are now `shrub-<n>` in "<villa> Yard / <villa> Front Garden" at the same spots (Villa 2, 2.001, Villa 4 (modern-1),
Villa 3; the Mediterranean villas have pots instead). New generator `nature/shrubs.py` (Nature > Bushes > Shrub: Round / Cypress, leaf
cards in the hedge's pictures, Light leaves, LODs like the hedge; 280-1,000 triangles each at LOD0). The trees (treegen) were already
leaf cards and stay. Not done: villa_dress still builds the blobs for a NEWLY generated villa; the old LOD1-3 of the villas still
carry the blobs; the east houses' gardens (house.py) not looked at. Not exported to the game yet.

## Round two (2026-12-02, later)

`villa_touchups_b_2026_12_02.py` (backups `<villa>_before_touchups_b_2026-12-02.blend`): the low-poly shrub shapes are clay pots
(material C_clay_pot: `<villa>_ShrubPots` at LOD0 from the first round's backup, the gable villas' LOD1-3 shrub slot recoloured; the
modern villas' LODs never had shrubs); the entrance step is deeper (Villa 2 to y -8.0, Villa 3 to y -9.0); Villa 2's dog house is
under the maple at the bottom left (-15.8, -6.4); bollards inside a driveway are removed (Villa 3 and Villa 4; villa_dress._bollards
no longer makes them); long beds with pointed ends are rebuilt with blunt ends (villa2_garden.cap_ends adds a vertex to a short end
edge; Villa 2: 8 beds, Villa 3: 7), their flowers with them.

## Villa 4 and Villa 6 lots furnished (2026-12-02)

User: "the same for villa-modern-1 and villa-gable-2-001, furnish the lots". `east_villa4_lot.py` + `villa4_garden.py` (villa-modern-1:
Villa 3's house mirrored, its pool beside it on the right, so the kids' corner, fire pit, gazebo (the left side path runs straight
into its steps) and kitchen garden are in the back yard) and `east_villa6_lot.py` + `villa6_garden.py` (villa-gable-2-001: Villa 2's
house on a narrower lot, so the kids' corner moved to the left lawn by the pool, fire pit and kitchen garden are smaller). Shared
helpers: `villa_lot_garden.py` (Lot: the fences as lines, wavy bed bands along them, trees, rocks, lights, arches). Both use the
modern sandbox, the new shrub pots (ShrubPots), blunt-ended beds, no bollards in the driveway and the deeper entrance step
(-8.1 / -8.0, via villa_touchups_b). Backups `East Side/backups/<villa>_before_yard_2026-12-02.blend`. 233 / 242 meshes, about
94k / 100k triangles without trees. Not exported to the game yet; each lot script replaces the yard when rerun.

## Villa 5 lot furnished, tree-focused (2026-12-02)

User: villa-mediterranean-2 "less exotic, more green trees focused than flowers"; references `Desktop/ref/villas yards` (3 plans: big
trees round the edge, hedge borders, lawns, curving stone paths, clipped shrubs, a cypress row, fruit-tree rows, pool + gazebo, kitchen
garden + kids' corner). `east_villa5_lot.py` + `villa5_garden.py`: 14 big trees (oak, pine, cedar; stood in Godot like the others),
a 3 x 2 maple orchard, 25 clipped shrubs (nature/shrubs.py) in loose groups along the fences and round the trunks, 11 cypresses (back
row, flanking the door and the drive gate), tall hedges on three fences and low ones at the front, limestone slab paths (door -> front
path, left lawn -> pool, right side -> play / kitchen garden / orchard), a gravel parking pad at the gate, loungers on both pool decks,
a gazebo with its stairs toward the pool, greenhouse + raised beds, sandbox / kids' house / spring rider, and only 3 small flower beds
(31 plants; Villa 3 has ~580). Lot: front fence y -22.65, left (-15.2, -22.4) -> (-20, 26.3), right (14.2, -21) -> (22.8, 25.4), back
(-20, 26.3) -> (22.8, 25.4). Backup `East Side/backups/villa-mediterranean-2_before_yard_2026-12-02.blend`. Not exported yet.

## Villa 3 greener (2026-12-02)

User: "the same to villa-modern-2: minimize flowers, add more trees". `villa3_greener_2026_12_02.py` on the saved file (backup
`villa-modern-2_before_greener_2026-12-02.blend`): all flower beds gone except street-right and orchard, the five planters that held
flowers hold clipped balls, the trees made again (9 oaks, 4 pines with 1.5 m bare trunk, orchard maples; no red / autumn maples;
smaller), 23 clipped shrubs in loose groups along the fences and round the trunks, a cypress row at the back. The other lots' yards
(Villas 2, 4, 6) still have their flowers; east_villa3_lot.py / villa3_garden.py still build the flower version when rerun.

## Villas re-exported, Villa 2's trees ship with it (2026-12-02)

User: import the villas into the valley with their trees, "we are missing only the trees in Lot 2" (the other lots' trees were painted by hand
in Godot). `export_valley.py east <the six villas>` re-exported all six (new yards, ShrubPots, steps, sandboxes...); game files before are in
East Side/backups/game_east_villas_before_2026-12-02. `export_house.py` with `CS_TREES=1` (set by export_valley for `TREES_WITH` =
villa-gable-2, env `CS_TREES_FOR` overrides) turns every yard `tree-*` (a geometry-nodes object) into an empty `tree-<species>-<n>` with
`_Crown` (LOD0, nature/core.lod_meshes), `_LOD1`, `_LOD2` and `_LOD3` (the impostor card). Game: `OldNeighborhood.TREE_LODS` (oak
45/100/200/700 m, pine 40/90/170/600, maple 35/80/150/500) via `_tree_ranges`, used for `tree-*` nodes that have LODs; `_foliage` already
makes the leaves alpha-cut. 10 trees in Villa 2 (maples incl. red / autumn, one oak: Villa 2's own, not the greener ones of Villas 3 / 5).
17 new pictures (leaves, bark, impostors) with their .import set to VRAM-compressed + mipmaps (normal_map for *_nor*). Test:
tmp_test/test_villa_trees.gd (10 trees, all on the ground), tmp_test/shot_villa_trees.gd. To ship another villa's trees:
`CS_TREES_FOR=villa-modern-2 python export_valley.py east villa-modern-2` (it would double the hand-painted ones).

Later the same day (user: "import it to all Villas"): `TREES_WITH` is now all six villas (66 trees: Villas 2 / 6 10 each, Villa 3 17, Villa 4 10,
Villa 5 19; Villa 1 has no yard). 19 more pictures (oak / pine leaves, pine bark, the impostors) set to VRAM-compressed + mipmaps.
Found on the way: villas reuse prop names (tree-oak-1, hedge-1, flowers-bed-...), and Godot renames a second node of the same name to
"@Node3D@N", which lost the prefix the game's rules go by (tree / flower ranges, foliage). `OldNeighborhood._place_buildings` now gives a
colliding top node the suffix "__<building>" (tree-oak-1__villa-modern-2); the first keeps its plain name. This also fixes the yard props
(hedges, beds, paths) of the villas once several had yards.

## Realistic shrubs on Villas 4 and 6, and in the add-on (2026-12-02, later)

User's screenshots: villa-modern-1 and villa-gable-2-001 still had low-poly cones / blobs in the front beds (Villa 3 had the leaf-card
shrubs). Cause: round one's realistic shrubs never made it into those two files; round two had only turned the old shapes into clay pots
(`<villa>_ShrubPots`). `villa_touchups_c_2026_12_02.py` grows a `shrub-<n>` out of every pot (villa-modern-1 4, villa-gable-2-001 10; the pots
stay, as in Villa 3; backups `<villa>_before_shrubs_2026-12-02.blend`). The far LODs of these two villas still carry the pot shapes. Not exported.
Add-on: `buildings/villa_dress._front_garden` no longer makes green blobs: it builds the clay pots and records the spots in
`root["shrub_spots"]`; `buildings/villa_shrubs.grow()` (called at the end of `house.build`, after the LODs and the ground lift) makes the shrubs,
parented to the villa root in "<villa> Front Garden". Rebuild Selected replaces them with the villa. Tested headless (modern + gable: 15 shrubs,
no duplicates after a rebuild). The installed add-on needs the zip rebuilt / reinstalled (`tools/build_zip.py`) to get this.

## East house 7 lot furnished (2026-12-02)

User: furnish the houses' front and back yards, east-house-7 first: Intex pool, pergolas, walking paths, flowers, trees, a plantation section,
wood storage, a small fire place. `east_house7_lot.py` + `house7_garden.py` (the villa lots' kit; the kit's `gen` now also builds `pool`) put the
yard in houses/east-house-7.blend, collection "east-house-7 Yard"; backup East Side/backups/east-house-7_before_yard_2026-12-02.blend. House
space (house at the origin, front -Y, ground 0, yard on 0.02), lot = the fence outline read from the road file (drive gate x -2.18..1.47, door
x 1.82..2.84 at y -10.4). Contents: Intex pool (8 sides, 4.88 m) right of the terrace, a slatted 3.6 m square pergola with two loungers, a hexagon
roof gazebo (sofa, armchairs, table) back left, L fire pit lounge + woodshed (`woodshed_new`) by the back hedge, greenhouse + raised beds +
wheelbarrow / can / crate (gravel yard), slab paths (door, driveway, left side, back promenade, round the terrace to the pool / pergola / kitchen
garden), 13 planting beds (286 plants), 16 clipped shrubs / cypresses (nature/shrubs.py), 7 hedges, 7 trees + 3 orchard maples (stood in Godot),
boulders, 21 garden lights, bins, hose, dog house, terrace table and planters. 225 meshes, 77k triangles without trees. The first path slab
after the sidewalk ring is 16 cm below the ring's top (the ring is level with the floor). NOT exported to the game yet; no LODs checked.
A rerun replaces the yard.

## East houses 8 and 9 lots furnished (2026-12-02)

User: "do east-house-8 and east-house-9". `east_house_lot.py <8|9>` + `east_house_cfg.py` (per-house numbers: fence outline read from the road
file, gates, doors, ring, terrace, positions) + `east_house_garden.py` (beds, hedges, clipped shrubs, trees, rocks, lights along the paths), the
kit of east_house7_lot.py. Both lots are ~24 m wide (house 7's is 31), so there is no room beside the terrace: the back yard is a promenade
with a row behind it (house 8: gazebo, fire pit + wood store, slatted pergola, Intex pool, greenhouse + beds at the back; house 9 the same, the
greenhouse turned 90 deg). House 8's driveway gate is at the far left (drive runs beside the house), house 9's ends at the sidewalk ring. Same
yard contents as house 7: 196 / 201 meshes, 66k / 66k triangles without trees, trees stood in Godot. Backups
`backups/east-house-N_before_yard_2026-12-02.blend`. NOT exported; the two yards have only been checked in top-down renders. A rerun replaces the yard.

## East houses 10 and 11 lots furnished (2026-12-02)

User: "east-house-10 and east-house-11". Same `east_house_lot.py <n>` / `east_house_cfg.py` / `east_house_garden.py`, generalised: the cfg now says
which side the terrace, the side path and the door bed are on (`side` sign, `door_side`, `deck`), optional explicit `bins`, `dog`, `balls`, `cyp`,
`wall_bed`, `front_left/right`, `extra_paths`, `right_idx` (which outline points are the right fence), `no_cyp`.
- **House 10** (19.2 x 10.8 m, lot 43 x 28 m) FACES +Y (its door is at y +5.3, the street at +12.9, drive gate far right of the front): built in a
  frame turned 180 deg (cfg outline given turned; `rot180` turns every top-level yard object back about Z at the end), so the cfg numbers are in
  that frame. Pool + pergola by the terrace, gazebo / fire pit + wood store / greenhouse + beds in a row at the back, drive on the far side.
- **House 11** (9.6 x 7.2 m): terrace on the LEFT (-X), drive gate beside the front door, so the drive is a short pad (ends y -7, the spur to the
  right-hand side path crosses beyond it); pool + pergola on the right side, the back row behind the promenade.
- Door-flank cypresses moved off the door planters (they sat on the same spot in 8 / 9; both re-run). Not exported; top-down renders only.

## Car platforms, door landings and walks, houses 7-17 (2026-12-02)

User: a platform for the parking entrance and for the door from the road, 6-7 m deep for the cars, the walk to the house door like the Villas, and the
houses' paths must not collide with the car platform. `east_house_entrance.py` (data `east_entrance_data.py`, read from the road file's fence gates /
doors and the house files; `east_house_entrance_run.py` for houses without a yard script): solid blocks in "east-house-N Yard" / "east-house-N Entrance":
- **Drive**: the gate's width (Gate Left + Right), from the road's edge (1.2 m outside the fence line: the road file's asphalt starts there) 6.5 m
  inward, stopping 0.3 m short of the sidewalk ring when the gate is in front of the house; material C_path (the villas' drive), top 0.04.
- **Landing** 1.8 x 1.6 m at the road's edge at the fence door, **Walk** 1.4 m (straight runs, a jog where the two doors are not in line: houses 8, 17),
  **Steps** two low steps (0.10, 0.15) up to the ring (top 0.20). C_sidewalk.
- Yards 7-11 rebuilt with it (their own drive / front path / gravel apron are gone; `east_house_lot.run` cuts any path at the platform's edge, 0.25 m short
  of it); beds near the walk moved off (beds swell ~0.3 m when smoothed), hedges leave the landing's width free, dog houses / lamps / cypresses off the
  blocks. `ent.check` lists every yard object whose footprint overlaps the entrance's blocks: 0 for all of 7-11 (12-17 have no yard). Backups of the
  yards before this: backups/east-house-N_before_entrance_2026-12-02.blend (7-11), and the plain files for 12-17.
- Houses 8 and 10 have their gate far to one side: their old long drives are now the 6.5 m platform. House 16's fence is skewed (gate y -9.6, door y -11.25):
  each block starts at its own opening's road edge. The road file's sidewalk cuts at the gates / doors are the user's: the blocks reach 1.2 m past the fence line,
  check that edge against the asphalt. Not exported; no collision / game side yet.

### Entrance aligned to the road (2026-12-02, same day)

User's screenshots: the platforms met the road in a weird way (square end 3 cm above the asphalt, bare gaps on skewed lots) and house 10 had nothing.
- The road raster has a **hole (sidewalk cut) as wide as each gate and each fence door (1 m)** with raised sidewalk (z 0.11) either side and asphalt (0.01) beyond.
  `east_entrance_edges.py` (ray casts in the road file with house instances / fences hidden; regenerate when the road changes) holds each cut's sides at the
  fence end and the road end (they are skewed on lots not parallel to the street: houses 8, 12, 16, 17) and the asphalt's edge across it.
- `east_house_entrance.parts` now builds an **Apron** per cut (closed ramp mesh: outer edge on the asphalt's edge at z 0.01, rising to 0.04 at the fence line, sides
  = the cut's sides), the **Drive** (the gate's width / the cut's sides, from the fence line to 6.5 m in from the road's edge), a **Landing** (1.0 m deep, cut wide)
  and the 1.4 m **Walk** + steps. Verified in the road file (ray casts across every apron edge: height step <= 1 mm, no gaps, no seam gaps), houses 7-17.
- House 10: the yard is built in a frame turned 180 deg and turned back at the end; the entrance had been built BEFORE the turn and was turned away with it.
  `east_house_lot.py` now builds it after the turn.
- Also moved: house 7's lamp at the platform's end, house 8's front-left bed (1 m clear of the platform now).

## East houses 12-17 lots furnished (2026-12-02)

User: "furnish the yards for 12-17". Same `east_house_lot.py <n>` / `east_house_garden.py` / entrance as 7-11, but their layout is generated from the lot
geometry (`east_house_auto.py`, the raw fence points of each lot in RAW): lots are ~30 x 31 m with skewed / bowed street fences (12, 16, 17), so the lot's street
side is a polyline (`east_house_garden.PolyLot`: hedges cut at the bends, front beds follow the fence). T = the terrace's side, the side path and the drive are on
the other side. Promenade at y = ring + 3.1; row 1 from the terrace side's fence: Intex pool, slatted pergola, fire pit, gazebo; row 2: raised beds in the middle of a
connecting walk, greenhouse on the terrace side, wood store opposite. 181-199 meshes, 69-73k triangles without trees, trees stood in Godot. Overlap check with
the entrance: none. Top-down renders only. Also: houses 8 / 9 re-run (a shrub sat on their side walk), `villa2_garden.planted` skips a bed with no plants.

## Shop parking lots (2026-12-02)

User: "parking lots near the shops before we import everything". `east_shop_parking.py` (run on "East Side Road and env.blend"; backup
backups/East Side Road and env_before_parking_2026-12-02.blend; a rerun replaces the collection "ES Parking") builds, in each shop row's own frame:
- **Shops 1-3** front the road with 2-3 m to spare, so their lot is WEST of them (shop space x -35..-15, 20 x 22 m), its road side on the road's raised
  sidewalk (edge ray-cast, the lot floor 3 mm above it: z 43.095), two 5 m entrances: wedges that start 3 mm thick on the asphalt 0.6 m out, climb to the
  sidewalk at the curb and run flat to the lot; 12 stalls (6 x 2 rows back to back) and a 4.4 m connecting lane on the shops' side.
- **Shops 4-6** face open grass: the lot is in FRONT of them (27 x 22 m, aisle next to their sidewalk), 16 stalls (8 x 2), a 6.2 m lane at the north
  end and a 6 m access drive (12.3 m) from it to road-main, ending in the same kind of wedge over the curb.
Layout both: aisle 6 / stalls 5 (2.6 wide) / stalls 5 / aisle 6. Objects road-parking-<row>, -ramps, -lines, -kerb (the game's EastSide draws and
collides road-*), materials C_parking_asphalt (the East Side asphalt picture), C_parking_line, C_parking_kerb; two double-arm street lamps per lot
(lamp-new-street-double-*, no light in the game yet). The ground under the lots: the terrain there was not checked (the slab has a 0.4 m skirt). Not exported.

### Shops: sidewalks, parking and road joined; realistic plants (2026-12-02, later)

User's screenshot: the road's sidewalk, the shops' raised sidewalk (15 cm higher, with a bare strip between them) and the parking did not join. Now one
flush surface at 43.095:
- `east_shop_touchups.py` (per shop file; backups `<row>_before_touchups_2026-12-02.blend`): <row>_Sidewalk and _SidewalkRing tops lowered from 0.0 to
  -0.065 in the row's space (world 43.095; the parts carry the 0.15 ground lift, so the script works in the row's space); each door's half step is now two
  steps (0.045, then the floor at 0.15). The leaf blobs of <row>_Props are gone (pots and window boxes kept): a clipped shrub (nature/shrubs.py) grows out
  of every door pot (1-3: 3, 4-6: 4) and every window box holds geraniums / petunias / marigolds (villa2_garden.planted, flower LODs; 1-3: 8, 4-6: 11),
  filed in "<row> Yard / <row> Shop Plants". LOD1-3 rebuilt (lod.build).
- `east_shop_parking.py` (rerun; backup `East Side Road and env_before_forecourt_2026-12-02.blend`): road-parking-shops-1-3-walk paves (C_sidewalk, the
  sidewalks' own pavers) the strip between the road's sidewalk and the shops' sidewalk (its road edge ray-cast, 0.8-1.7 m wide) and a 1.75 m walkway
  between the lot and the shops' west side; the lot's east kerb and the 4-6 lot's front edge are flush kerb lines (4 mm) instead of raised kerbs; the 4-6
  lot now starts at the shops' sidewalk (y -6.75). Not exported.

## Parking kerb corners + east re-export (2026-12-03)
- `east_shop_parking.py`: the raised kerb is one strip (`kerb_strip`, path of inner/outer points, shared corner vertices) instead of
  boxes per side that left a notch at every corner; `KERBS_1_3` / `KERBS_4_6` hold the paths; "ES Parking" is created under "East Side"
  (export_env.py only exports that collection); lot asphalt = plain `textures/asphalt/asphalt_02_diff.jpg`; `main()` runs only as a script.
- `east_parking_kerb_corners.py`: one-off that rebuilt only the two `-kerb` meshes in the road file (backup `..._before_kerb_corners_2026-12-03.blend`).
- `export_house.py`: tree impostor pictures named `<building>_<tree>_LOD3` (tree-maple-1 is a different tree in different villas).
- `export_valley.py`: skips `*_before_*` files; the texture clash check only records files a run actually wrote.

## Shared yard trees (2026-12-03)
- `tree_library.py` (plain Python): VARIANTS (14: 4 maple, 4 oak, 4 pine, 1 red maple, 1 autumn maple; source villa + tree), `pick()`.
- `export_tree_library.py` (Blender, per source villa; `python export_valley.py trees`): each variant's LOD0-2 + impostor at the origin ->
  game `data/models/valley/trees/tree-lib-<variant>.gltf` + `library.json` (kind, height = object dimensions.z read BEFORE lod_meshes, as
  export_house reads it). Bump nodes stripped (else the bark height map ships as a normal map).
- `export_house.py`: CS_TREES now writes `<villa>.trees.json` (name, variant, Godot transform) instead of tree meshes; the game instances
  the variants (OldNeighborhood._place_trees). Change a variant -> `trees`, then re-export the villas.

## Shops 1-3 one paving, GF floors, house 7 declutter (2026-12-03)
- `east_shop_parking.forecourt` builds ONE paving from the asphalt edge (`road.scan`) to the shop fronts (YFAC -4.15) plus the west walkway;
  `cut_road_walk` bisects the road raster's `C_sidewalk` at its ends and deletes what lies under it; UV = `SIDEWALK_UV` (planar, UVMeters fit).
- `east_shops13_one_paving.py -- road | -- shop`: one-off; shop mode deleted the front paving + C_curb strip (the "concrete line") of
  `east-shops-1-3_Sidewalk` (top faces at local z -0.065), door steps kept. Backups `*_before_one_paving_b_2026-12-03.blend`.
- `export_house.py group_of()`: `_GF_*_Floor` -> Exterior (the door rule hid them; dirt showed through door / pane gaps up close).
  All east buildings re-exported with it.
- `east_house7_declutter.py`: dog house moved (DOG), shrub-9/10 + lamp-new-garden-4 removed, hedge-1 rebuilt to end at x -3.95,
  gravel-kitchen-garden squeezed to x 18.3, `clear_plants()` drops flower-bed islands under solid objects (1,279 at LOD0).
  Left as is: the bins still stand on a bed corner (no plants under them); bed terrace-edge is sparse (it lay under the path slabs).
- `east_house17_declutter.py [-- dry]`: house 17, the same in Blender as in the game. `free_spot(o, ...)` = nearest overlap-free place
  (BVH vs every other solid top object, CLEAR 0.08, TRUNK 0.7, LOT box): dog house, crate, wheelbarrow, lamp 7, lamp 9, shrub-5;
  shrub-6 removed; path-slabs-7 cut at the gravel edge; path-slabs-4 onto path 2's line, path-slabs-3 +2 slabs at the corner;
  paths 4-7 0.04 m off path 3; clear_plants() (2,495 islands, almost all hidden inside the front hedges). east_house7_declutter.py
  is importable now (main only as a script).

## River bridge (2026-12-03)
`make_river_bridge.py` built `valey/Bridge/river-bridge.blend` (modern two-way bridge, 109.9 m) from the west road's bank top
to road-curve-main's first point; `export_valley.py bridge` ships it (`export_bridge.py`). Details: the game's knowledge pack,
"River bridge".
Later the same day the bridge was lengthened to 122.8 m, ending on the flat main road at Blender (-92.0, -17.209); the
road-main-raster ramp west of it was cut away (`bridge_road_ends.py -- east`, backup in East Side/backups).

## Houses 12 / 16 wood stores grounded (2026-12-06)
`woodshed-new-1` in east-house-12 (z 1.089) and east-house-16 (z -0.95; its `crate-old-1` 0.026) had been moved by hand after the
`_before_logs` backups: z back to 0.02 (kit.GROUND), x / y kept; backups `backups/east-house-N_before_ground_2026-12-06.blend`; both
re-exported (`export_valley.py east east-house-12 east-house-16`). House 13's yard was right in Blender: the game's terrain under its
back was not level (fixed in the game: `tools/terrain/valley_east_lots_level.gd`).

## Villa 5 entrance paved (2026-12-06)
villa-mediterranean-2 (Villa 5) had `gravel-drive` (C_world_gravel, stone kerb) inside its fence and nothing in the fence door's
cut, so the game showed the terrain's asphalt paint in both 1.2 m sidewalk cuts. `east_villa_med2_entrance.py` replaces it with
`entrance-driveway` (C_path, the gravel's footprint out to the asphalt) and `entrance-walk` (C_sidewalk, door cut to path-slabs-1),
like the other villas' Driveway / FrontPath (backup `backups/villa-mediterranean-2_before_entrance_2026-12-06.blend`; re-exported).
Villa 1 (mediterranean-1) is left for later (user: "another story"): its lot has no paving inside the fence at all, and its
fence door opens onto lawn 1-2 m beside the sidewalk's end (see the game's TODO.md).
The villas' hidden yard gravel and mailbox numbers were game-side (terrain level, fence LOD distances): see the knowledge pack.

## Yards round 2 (2026-12-06)
`east_yard_fixes_2026_12_06.py -- <East Side>/houses <East Side>/Villas` (backups `backups/<name>_before_yard_2026-12-06.blend`):
every `gravel-kitchen-garden`'s gravel slot -> C_bed_soil (farm_soil; user: the kitchen gardens "still have the old texture");
houses 12 / 13: path-slabs-7 15 -> 11 slabs (cut at the gravel's kerb), shrub-6 moved clear of every slab and the gravel,
woodshed-new-1 0.25 m from the back hedge (13 turned to rot 0 first). Re-exported: houses 7-17, villa-gable-2(-001), villa-modern-1/2.
Then (user, picture of villa 2's arbor) every `gravel-arbor` (villas 2, 3, 4, 6) -> C_bed_soil the same way (re-exported), and the
generators build both patches as soil: villa_lot_garden.SOIL = ("kitchen-garden", "arbor"), villa2_garden / villa3_garden.gravel().

## Shared trees in Blender + the houses' trees in the game (2026-12-06)
User: "4 trees of each (maple, oak and pine) getting repeated in all houses and Villas Lots make sure it is like this in Blender and we
import the trees in Godot". `east_trees_shared.py -- <East Side>/houses <East Side>/Villas` (backups `backups/<name>_before_shared_trees_2026-12-06.blend`):
every treegen tree is replaced by a copy of its tree_library variant (pick as the export: same key, scale, turn), tagged `tree_lib`; the
variants' own source trees are kept and tagged. `export_house.py` ships a tagged tree with its own matrix; `export_valley.TREES_WITH`
now also has east-house-7..17. A new tree: give it treegen (species) and leave it untagged (export picks), or rerun east_trees_shared.py.

## Street lamps along the streets (2026-12-07)

User: "no street lamps at all after the shops parking space". `east_street_lamps.py` (run on "East Side Road and env.blend"; backup
`backups/East Side Road and env_before_street_lamps_2026-12-07.blend`; a rerun replaces the collection "ES Street Lamps" under "East Side")
puts the bridge's single-arm lamp (Props > Street Lamps > New) along road-curve-main / -loop / -link: one every 30 m, sides alternating,
0.5 m behind the kerb on the raised sidewalk, arm over the road. Ray-cast on the road-*-raster meshes: the sidewalk must be there under the
pole and 1.2 m either side (no gate / door / driveway cut, no parking slab), no junction asphalt within 9 m along the centre line, no crosswalk
within 4 m, nothing else standing there (one spot skipped for an oak's card), 16 m from every other lamp (the parking's double lamps too); a
spot slides up to 7 m, then the other side. Result: 16 lamps lamp-new-street-east-1..16; every point of the streets is within ~22 m of a lamp
except the loop's two short ends. Exported (export_env.py) the same day. In the game, StreetLights (scripts/world/street_lights.gd) gives every
street lamp head a night light.
