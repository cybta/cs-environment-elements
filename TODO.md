# CS Environment Elements — TODO

One Blender add-on for the carpentry-simulator world. It replaces **House Generator**
(`room-generator/room_generator`) and **TreeGen** (`cs-tree-generator/treegen`); the old
folders stay untouched as a backup until this one is proven.

Sidebar tab **CS Env** → section switch at the top: Nature · Buildings · Props · Interior.
(The World section, an experimental whole-map builder, was removed on 2026-11-22.)

```
cs_environment_elements/
  core/       materials, bundled textures (assets/), scene helpers, tab + section switch
  nature/     trees, bushes, rocks                  (was TreeGen)
  buildings/  house, villa, cottage, shops, fences, Surroundings, LODs  (was House Generator)
  props/      outdoor props; ships the playground models for now
  interior/   furniture, Old / New
tools/        texture/mountain bake scripts (not part of the add-on zip)
```

## Phase 1 — merge (in progress)

- [x] New folder, package layout, one `bl_info` (v1.0.0, Blender 4.2+)
- [x] Shared helpers moved from `room_generator/__init__.py` to `core/materials.py`, `core/scene_utils.py`
- [x] Shared textures + `neighborhood_materials` moved to `core/`
- [x] World uses the nature section directly (no more `addon_utils.enable("treegen")`)
- [x] Playground models + textures bundled in `props/assets` (were read from the Desktop)
- [x] One tab "CS Env" with the section switch; every panel moved in
- [x] Refuses to enable while the old House Generator / TreeGen add-ons are on
- [x] Settings, operators and object/scene properties keep their old names, so saved .blend files still work
- [x] Headless test: register / unregister twice, section gating, every building type (with LODs),
      fence, tree, rock, bundled playground models + textures — all pass (2026-11-22)
- [x] ~~World build test~~ — World section removed (2026-11-22)
- [ ] Check in the real UI (panel order, sections, nothing missing)
- [x] Build `cs_environment_elements.zip` (`tools/build_zip.py`), install it in Blender 4.4,
      disable the two old add-ons (left installed, just off) — 2026-11-22; reinstalled 2026-11-24 (330 MB:
      organic peeling, white trim paint, gravel relief, Selected Paint)
- [ ] Zip is 246 MB: mostly textures (core/assets ~136 MB) — see "Cut zip size" below
- [ ] Put the project under git (local only)

## Naming (done 2026-11-22)

- [x] Everything made is named `<thing>-<style>-<n>` (`core/naming.py`): house-1, villa-modern-1,
      cottage-timber-1, cottage-painted-1, shop-row-1, fence-old-1, tree-pine-1, bush-flowering-1,
      rock-boulder-1, sofa-old-3seat-1, playground-old-swing-1 …; parts are `<name>_<part>`
- [x] Buildings: Generate = new one; Rebuild Selected keeps name and place (other type → next name)
- [x] Fences rebuild per outline and keep their name; trees/rocks rename when species/type changes
- [ ] Surroundings and World keep their own names (SR_Plot_01_House, Rock_0001…) — switch too?
- [ ] Villa plans can have two rooms with the same name (…_Study_Floor.001)

## Ground and sidewalk (done 2026-11-22)

- [x] Floor Above Ground: cottages 0.75 m (piles 3 cm into the gravel, plinth 13 cm), house / villa
      0.2 m (one slab), shops 0.15 m (their street sidewalk lands on the ground, 15 cm step at
      each door); set on type change, editable; root stays on the ground
- [x] House: 0.7 m sidewalk ring, top level with the floor (no step at the door)
- [x] Cottage: one gravel block (C_world_gravel) under house + veranda, 0.7 m round, past the steps
- [x] Shops: ring behind and beside, level with their street sidewalk; the street sidewalk + kerb
      reach past the sides by the same width, so front and sides are one continuous surface;
      villas: none (own paving)
- [x] Only from the panel buttons (`_build(site=True)`); Surroundings / World unchanged
- [ ] Shops' sidewalk top is exactly at ground level: hidden by a flat ground plane at the same
      height — user to decide (keep 0.15, or 0.19 so it stands 4 cm proud)

## Fences

- [x] Old fence: default gap 0.06 m (about half a 13 cm board); World's old fences 0.05–0.07 m
- [x] Old fence paint (`buildings/fence_paint.py`): colour picker, Peeling slider, Random Paint;
      one material C_fence_old_paint (+ _card) for every fence; colour + peel in the "Paint"
      colour attribute (glTF COLOR_0) on all meshes and LODs; shared peel mask
      `core/assets/old-fence/fence_paint_mask.png` (tools/make_fence_paint_mask.py);
      Godot shaders + setup in `core/assets/old-fence/godot/`; World's old fences get random paint
- [ ] Try the Godot shaders in the real project (not compiled in Godot yet)
- [x] Same system for the cottages (`core/paint.py`, `buildings/cottage_paint.py`): painted siding
      (lap + upright planks) and every cottage's corrugated roof; colour = named / Random (seed) /
      Custom picker, Peeling sliders, Random Paint; per-face paint (roof vs walls) in the same
      attribute; 3 materials (C_cottage_lap_paint, C_cottage_planks_paint_v, C_cottage_roof_paint)
      replace 11 per-colour textures; Godot: `core/assets/godot/peel_paint.gdshader`
- [x] Organic peeling (`tools/organic_noise.py`): domain-warped clumps + chips at every angle,
      per-board age; cottage materials detile (per-building shift from its position + a second,
      turned read of the wear map); rust on roofs smaller and scattered; nail rust per nail
- [x] Wear zones (`core/assets/neighborhood/wear_zones.png`, 256 px, over ~16 m, shifted per
      building): damage and roof rust gather in one or two areas instead of repeating per tile;
      roof rust moved out of the tiled _diff into the _paint alpha
- [x] Organic peeling v4 (user, 2026-11-23: "still repetitive, not organic"): where the paint lasts is now
      `core/paint_nodes.lasting`, shared by cottages and fences: big weather patches (wear_zones.png read at
      2.7 m and, turned 63 deg, at 6.3 m: never repeat) 0.72 + cracked flakes (`paint_flakes.png`, 2048 px over
      3 m, `tools/make_paint_flakes.py`: warped Voronoi cells, long along the grain / round on metal, G = cracks)
      0.21 + the surface's own board map 0.07 (fences 0.025: each plank's age flipped whole boards); cracks
      darken the paint just before it flakes. Where it peeled the wood is the timber cottages' old brown wood
      (user, 2026-11-23: not the pale, almost white patches): siding `under_tint` (lap 1.69/1.56/1.43, planks
      ~1), fences `fence_paint.PEELED_TINT` (0.40/0.36/0.28 on fence.png; every bare board, never-painted
      fences too); tints = cottage_wood_diff.jpg's mean colour (linear). The white trim (`C_cottage_trim`:
      window frames + casings, corner boards, bargeboards, veranda posts / rails / balusters) is peeling paint
      too (user, 2026-11-23: "the white elements"): white over cottage_wood_diff, upright grain, peel = the
      walls' + `cottage_paint.TRIM_EXTRA_PEEL` (timber cottages: the Peeling slider shows as "Trim Peeling");
      bare roof metal darker (`UNDER_TINT_ROOF`), "Grey Corrugated" paint 0.52 -> 0.34 sRGB (read near-white in
      sun). Wood grain along each piece (`buildings/grain.py`, user 2026-11-24): trim / veranda timber face UVs
      turned so the grain follows the face's longest side. Old neighbourhood palette (user, 2026-11-24,
      `drawn_lots.SCHEMES`): 40 % blue (6389a6 / 153752), 40 % teal (7ba3a1 / 225855), 20 % red (a66363 / 3a1414),
      light = walls + the lot's fence, dark = roof; walls 3-5 %, trim 3-6 %, roofs 3-8 %, fences 10-20 % peeled,
      every fence painted
      (user: "less sad", max 10-20 %).
      Fences: second UV layer "WearUV" (fence_geom, kept by lod.py + lod_cards; glTF TEXCOORD_1 / Godot UV2) =
      metres, U along the grain, continuous across boards. Godot: `core/assets/godot/paint_lasting.gdshaderinc`
      (compiles in 4.7.2, Vulkan); the old per-tile second read (DETILE) is gone
- [x] Game check (2026-11-23, glTF export -> Godot 4.7.2 default import): TEXCOORD_1 + COLOR_0 arrive;
      Godot's 16-bit mesh compression made world-metre WearUV (+-318) 9.7 mm steps -> WearUV now measured from
      each fence's first part (+-27 m -> 0.8 mm); paint_flakes.png needs High Quality (BC7: 1 % texels across
      the threshold vs 6 % with BC1); Godot edges widen by fwidth (the game's main view has no AA)
- [ ] UE5 / other engines: no materials yet (Godot only). UE: "Use Full Precision UVs" (half-float UVs are
      2-16 mm steps at 3-27 m), lightmap UVs to channel 2 (not 1 = WearUV), normal maps green flip, data
      textures as Masks + BC7
- [x] "Selected Paint" panel (`buildings/paint_edit.py`, user 2026-11-24: edit one house / fence without
      rebuilding): select any part of a generated cottage or old fence -> its own colours + peeled % (walls of a
      painted cottage, trim, roof; a fence's paint), read and written straight through the root's stored paint
      (`Object.cs_paint`: get/set properties, no storage of their own, so old files work too); a change repaints
      that object and its LODs at once. "Peeling / Colours to Selected" copy the active one's values to every
      selected cottage or fence (walls only between painted cottages). Tested headless on the neighbourhood
- [ ] Old doors and window frames with the same paint?
- [x] Shared Sides (e.g. "4" or "2, 4", or pick the selected edge): left out for neighbouring plots /
      walls; the fence ends square there; no doubled corner posts unless "Posts at Shared Ends"
- [ ] LOD2/3 fence cards draw the planks from fence.png with its own narrow gaps, stretched to
      board + gap, so far away the fence still reads as close-boarded

## Phase 2 — Core

- [ ] Move LOD (`buildings/lod*.py`) to `core/` so props, furniture and rocks share it
- [ ] Section on/off toggles in the add-on preferences
- [ ] One preset system: save / load a whole setup
- [ ] Pivot / origin and real-world-scale conventions for every asset
- [ ] One materials library (old vs new looks, worn variants)
- [ ] Cut zip size: drop unused files (`core/assets/*.zip`, `Procedural Concrete.blend`?), check texture resolutions

## Phase 3 — Interior (furniture, Old / New)

Every type has a **Style: Old / New** switch with the same inputs.
Old pieces exist in `Desktop\old furniture` (`.blend` + build scripts in `scripts/`).
New pieces: the user will provide them after the merge.

- [x] Framework (`core/library.py`, `core/asset_ui.py`): Type → Style Old/New → Piece → Add at
      Cursor (+ rotation), Add All in a row; copies share meshes; textures relinked by file name;
      floor pieces land bottom-centre on the cursor, wall/ceiling/counter pieces on their own origin
- [x] Old (`interior/assets/old`, from Desktop\old furniture): wingback armchair, sofa 2/3 seater,
      bentwood chair / bar stool / table, 50s fridge, 80s gas stove, 80s pendant lamp
- [x] New (`interior/assets/new`, from carpentry simulator\ref\3D Models\furniture, not desk-ufa):
      couch, chair, dining + coffee table, bed, mattress single/double/queen/king, pillow,
      kitchen sink, wash basin, toilet, shower head, radiator
- [x] Workshop (no style): workbench, workshop desk
- [x] Tested headless: all 32 pieces + 6 playground props placed, sizes right, no missing textures
- [ ] Gaps to fill: Old bathroom / heating; New lighting; New kitchen appliances
- [x] Old room pieces built in code (2026-12-08, cottage-timber-4), now catalog items: `tools/furniture/old/`
      room_kit.py (mesh kit + shared materials), room_textures.py (quilt, linen, rag rug, painting), room_pieces.py
      (bed + bedding, wardrobe, chest of drawers, nightstand, trunk, suitcases, boxes, bookshelf, desk, rugs, picture),
      kitchen_pieces.py (worn-wood base units with worktop, Belfast sink unit, wall cupboard, larder), appliance_dirt.py
      (baked dirt on the fridge / stove). make_room_set.py saves them all into `interior/assets/old/*_old.blend` (+ the
      dirty fridge / stove and the short-cord pendant lamp); catalog kinds STORAGE and DECOR added (at the end of
      KINDS). Tested headless: 28 pieces / variants placed, sizes right, no missing textures. library.py now also
      shares OldWornWood / DarkSteel / GalvSteel / BrassOld / OldCeramic / GarageCardboard by name on append
      Kitchen sink unit = cabinet + `_basin` child; a dirty variant baked by sink_dirt.py (metallic map too)
- [ ] Furniture LODs (pieces are 1k-34k tris; pillow 34k is heavy)
- [ ] More new pieces when the user sends them
- [ ] More: bed, wardrobe, shelves, desk, TV unit; kitchen counters + sink; bathroom
      (toilet, sink, bath); lamps, rugs, curtains, plants
- [ ] "Furnish room": scatter a themed set (living room, kitchen, bedroom) into a generated house

## Old neighbourhood scene (2026-11-23, waiting for the user's approval, then Godot)
- [x] Porch flicker in Godot (2026-11-25): posts flush with the veranda deck edge + rim joists = shared planes
      (z-fighting). `cottage.JOIST_SET_BACK` = 1 cm; export_old_neighborhood.py applies it to the existing .blend in
      memory (only where the faces still meet) and rebuilds those cottages' LODs.
      Repair in place: `buildings/cottage_fix.py` (`set_back_veranda`, operator `csenv.fix_porch` = "Fix Porch
      Posts" / All in the Selected Paint panel for cottages; the export calls the same function). Applied to
      out/old_neighborhood.blend 2026-11-25 (20/20; backup old_neighborhood_before_porch_fix_2026-11-25.blend).
- [x] Export leaves the trees out (`LEAVE_OUT`, user 2026-11-25: they will scatter their own), and the bushes and
      rocks (user 2026-11-26: they will place them later).
- [x] Far LODs baked to one material (`buildings/lod_bake.py`, `bake_far(root, out_dir)`, 2026-11-26): own UV map
      (smart project), Cycles EMIT bake of every material's base colour (paint included), 1024 px LOD2 / 512 px LOD3
      JPEG, then one plain material. Destructive: the export runs it in memory (old neighbourhood: 40 bakes, 46 s;
      cottage draw calls from the air 200 -> 34). No operator yet; lod.build puts the many-material LODs back.
- [x] Export skips Bump nodes (glTF writes the bump's colour picture as the normal map: the yard props' planks came
      out yellow in Godot) and merges each cottage's LOD0 into _Exterior / _Inside / _Glass + _GF_Doors (2026-11-25).
- [x] Fence LOD1 `slim` (2026-11-25, lod.py LEVELS): a fence part under 4 cm thick keeps only its broad faces +
      its top at LOD1 (fences only: roots with cards); old neighbourhood fence LOD1 98k -> 62k tris.

Built from the USER'S DRAWN PLAN (all in `tools/scenes/`, outputs in `out/`, game world coordinates):
1. `extract_poor_quarter.py` (in HeightmapTerrain.blend, read-only) -> `poor_quarter_layout.json`: the bake's
   road / driveway centre lines; `old_neighborhood/layout.Network(scale=0.6)` = the quarter shrunk to 60 %
2. `plan_old_neighborhood.py` + `draw_old_neighborhood_plan.py`: my proposed plans (frontage.py); superseded
3. `draw_old_neighborhood_roads.py` -> `old_neighborhood_roads.png` (roads only, 8 px/m) + `.json` (px -> m)
4. The user drew on it -> `old_neighborhood_Edit.png`: fences red, houses grey, organic dirt roads + driveways
   beige-brown, labels: 20 lots, "park" (SW), "Empty space" (in the loop)
5. `read_old_neighborhood_drawing.py` -> `old_neighborhood_drawn.json` + `.png` (lots, houses, gates, shared
   sides, door sides; lot numbers are the user's, their label positions are in the script)
6. `make_old_neighborhood.py` (drawn.py, drawn_lots.py, drawn_street.py + lots.py / street.py / terrain.py):
   the dirt as road mesh, 20 cottages on the drawn footprints, street-facing fences pushed toward the road
   so a street is 6 - 7 m fence to fence (user, 2026-11-23; `drawn.Plan.push_fences`, the dirt may run into
   the lots; built lines in `out/old_neighborhood_fences.json`), shared sides once (by the lower-numbered lot), gates + wicket doors + paths, yards, 14 poles + wires + service cables
   (poles stand outside a street fence, surface 20 cm from it, user 2026-11-23, `DrawnStreet._fence_spot`;
   clear of corners, gates and wicket doors; one side of the street per run; road edge only where no fence;
   hand nudges in make_old_neighborhood.py: the bridge feeder's last pole 2 m west, user 2026-11-23),
   no gravel bed under the cottages (user, 2026-11-23: "doesn't make sense", ground cover can come in Godot;
   `s.sidewalk = False`), each cottage on the lowest ground under it minus 3 cm so no pile hangs on a slope,
   Jagged rocks, Gravel & Rubble on the road edges, trees. ~30 s build + ~3 min renders.
   The existing Cottage_70m2 was only a size reference (user, 2026-11-23): removed, lot 3 is a new cottage.

- [ ] User review in Blender
- [ ] Park + empty space: not designed yet (grass)
- [ ] Move to Godot: export per collection (context not for export); the terrain bake must follow the drawn
      roads (60 % layout, and the dirt mask instead of the old SE dead end); remove Cottage_70m2 from valley.tscn

## Phase 4 — Props (outdoor)

- [x] Prop panel for the old playground set (swing, slide, seesaw, merry-go-round, bench, bin)
- [x] Gravel & Rubble relief (user, 2026-11-23 "add a bump map"): `tools/props/build_gravel_rubble.py` makes the
      normal maps from a real height: every pebble of the photo a dome (local contrast), deep gaps, humps,
      grain; stones: lumps + fracture ridges + pits; strength from the map (`slope_scale`: steepest tenth
      ~54 deg gravel, ~45 deg stones; stone Normal Map 0.6 -> 1.0). Normal maps, not Bump nodes, so glTF
      carries them. Blender's Solid view never shows normal maps: judge in Material Preview / Rendered
- [x] New-style playground (2026-12-01; its sand area still to come)
- [ ] Street lamps, benches, bins, bus stop
  - [x] **Street lamps (2026-11-29):** the modern bridge's lamp as props (Props > Street Lamps > New: single arm, double
        arm). One geometry for both: `buildings/bridge_modern.street_lamp`; `tools/props/build_street_lamps.py` ->
        `props/assets/lamps/street_lamps.blend`. Same materials as the bridge (C_bridge_steel / C_villa_trim / C_lamp_glow)
  - [x] **East side streets lit (2026-12-07):** `tools/scenes/east_street_lamps.py`, 16 single-arm lamps along the east roads
        (EAST_SIDE_NOTES); the game lights every street lamp head at night (StreetLights).
- [~] Electricity poles with sagging wires (wires only in the old neighbourhood scene so far, street.py)
- [ ] Mailboxes, signs, fire hydrants, manholes
- [ ] Parked cars (simple, old and new)
- [ ] Fountain, well, market stall, clothesline
- [ ] **Modern outdoor props** (asked 2026-11-29): garden chairs, dining and side tables, chaise longues / sun
      loungers, an Intex-style above-ground pool (round and rectangular frame pools, with its ladder), parasols,
      outdoor sofa set, planters, BBQ grill... Placeable props in the Props section (with LODs), NOT generated into
      the villas: the user places props by hand (see the villa notes)
  - [x] Garden sofa + new armchair (2026-11-29, user's pictures: "replace our bench with these, the back as a single box
        with just a material and the border 4 sections thicker than the stripes"): Yard Furniture > New: Garden Sofa,
        3 Seats (replaces Garden Bench with Back) and Armchair (new design; also the fire pit lounge's). Chunky steel side
        loops, oak armrest pads, steel front rail, oak aprons; the back = one thin box with the slat picture (C_oak_slats,
        `tools/make_slat_textures.py`: oak boards from villa_cladding, dark gaps, normal map) in a 4-piece oak border
        (4.5 cm thick vs the panel's 2 cm); the seat a slat panel too; level slats + a steel strap on the sofa, upright on
        the armchair; grey cushions per seat. `props/furniture_geom.seating / sofa / armchair / slat_panel`. Armchair
        844 -> 616 tris, sofa 1404 (mostly cushions)
        The chaise longue the same way (user, same day): its bed and backrest each a slat panel in the thick oak border
        (`furniture_geom.bordered_panel`), 984 -> 828 tris. The fire pit lounge's built-in benches too (user, same day):
        backrest = one bordered slat panel from the seat up to the cap (no stone showing above or below), seat the same
  - [x] Soft stone corners (user, 2026-11-29: "chamfer the vertical corners of the rock type things"): stone / concrete
        blocks are `bridge_geom.rounded_block` (4 cm radius, 2 steps, smooth, U wrapping round so no texture seam at the
        corner): the fire pit lounge's walls, pillars, seat bases and pit ring (one block + an inner hole), the modern
        bridge's abutments and pier caps (6 cm). The lounge's caps (user, same day): fine limestone (C_limestone_fine, from
        tools/sources/limestone_fine.jpg), in pieces (~1 m along the walls, one per pillar, four on the pit, 4 mm joints;
        one whole slab was tried and undone), each `bridge_geom.eased_solid` (top edges chamfered 1 cm).
  - [x] UI (user, 2026-11-29): every collapsible panel starts closed (DEFAULT_CLOSED; the podium's expander off) except
        the CS Environment section switch. Blender keeps the open / closed state already saved in a file or layout. Not yet: the modern fence's block pillars / caps (block_uv + fence_merge + cards),
        the villas' stone zones. Option still open for steel / oak: an edge shader (no topology change)
  - [x] Outdoor kitchen (2026-11-29, user's picture): Yard Furniture > New > Outdoor Kitchen, 3.27 x 0.65 m, worktop 0.9 m:
        sink module (concrete basin, black gooseneck tap, towel rail + hooks), gas grill module (rounded hood, handle,
        thermometer, 5 knobs, 2 drawers), storage module (slatted door, open shelves with firewood, side-burner lid);
        steel frames on a plinth, oak slat doors in the thick border, smooth grey concrete worktops (C_kitchen_concrete).
        `props/kitchen_geom.py`, 3390 tris
  - [x] Garden table, built to size (2026-11-29; replaced the fixed coffee table): Props > New > Yard Furniture >
        "Table (Coffee / Dining)" draws its own panel (`library.Item(panel=...)`, `props/table.py`). Coffee: 40 cm,
        length / width 0.70-1.30 m. Dining: 75 cm, Rectangular / Square / Round, sizes from the user's chart (4 / 6 /
        8 / 10-12 people buttons = the middle of each range; the panel shows how many it seats). Rectangular / square:
        the chairs' steel loops, top = slat panel in the oak border; round: oak rim + slat disc on a steel pedestal
        with a crossed foot. Root table-garden-coffee / -dining-<n>, LODs. No dining chair: the armchair goes with it (user, 2026-11-30)
  - [x] Planters & pots, built to size (2026-11-30, user: "nothing movable for terraces or entrances... multiple
        material for it"): Props > Planters & Pots (`props/planter.py`, `planter_build.py`, `planter_plants.py`,
        `planter_mats.py`). 7 shapes (square, trough, tapered, cylinder, classic pot, rounded, bowl) with S-XL sizes;
        17 materials: concrete (grey / light / dark), terrazzo, terracotta, corten (own textures,
        `tools/make_planter_textures.py`), glazed ceramic and painted metal in any colour, black steel, oak and dark oak
        (boards in steel corners / staves in hoops), render, travertine, limestone, slate, stacked stone, ashlar. Ground
        / plinth / legs (steel or oak); soil / mulch / gravel; plant: none, fern, grass, flowering bush, clipped ball /
        cone / ball on a stem / hedge (no wind); the clipped ones' cores and LOD2-3 wear the hedge's leaves
        (user, 2026-11-30). "Material to Selected" repaints every selected planter. LODs: new lod.py
        flags lod_cutout (leaf cards never culled), lod_smooth and lod_nocull (the soil); other things' LODs unchanged. No dining chair: the
        armchair is used at the dining table (user, 2026-11-30)
  - [x] Garden path on a curve (2026-11-30, user: "can we generate paths on a bezier"): Props > Garden Path
        (`props/garden_path.py` panel + Live Update, `props/path_build.py` geometry; shown under Old and New). Stones =
        flagstones fitted like a puzzle (C_path_rock, `tools/make_path_textures.py`), or Slabs; 3 stone and 6 slab
        materials. Any Bezier / NURBS / poly curve, forks, Alt+S = width, lies on the scene or at the curve's height.
        Root path-stones-<n> / path-slabs-<n>; LOD2-3 are only the tops. 10 m default: 2110 / 2097 / 89 / 89 tris.
        Fixed same day: closed curves meet with an even joint (they overlapped); the sliders change a path only while it
        is selected, Generate never touches an unselected one
    - [ ] Wide slabs (about 2 m) with Irregular near 0.8 can touch at a corner (a few cm2): their random turn isn't
          limited by the gap
  - [x] Kids house (2026-11-30, user: "I want to add it to the plugin to be a part of the plugin same as
        everything else"): Props > New > Garden & Yard > Kids House. Modelled in the game project
        (`ref/3D Models/garden`), its scripts copied to `tools/props/kids_house/`, built by
        `tools/props/build_kids_house.py` -> `props/assets/garden/kids_house.blend`. Root kids-house-new-<n> (door leaves
        on their hinges: negative local Z opens them) 2131 / 1505 / 947 / 625 tris.
        Garden light: a prop of its own (user, same day: "not a part of the Kids house"): Props > New > Yard Furniture >
        Garden Light, `tools/props/build_garden_light.py` -> `garden_light.blend`, lamp-new-garden-<n> 132 / 124 / 24 / 24.
        Catalog pieces can have LODs now: `library.Item(lods=True)` (`library.with_lods`). `Catalog.items` = ANY pieces +
        the style's own (a kind with ANY ignored its NEW ones)
  - [x] Fire pit lounge (2026-11-29, user's picture: "create this section, use the current materials"): Props > "Fire
        Pit Lounge" panel (`props/firepit.py`, `props/firepit_build.py`): raised paved patio (Stone Tiles / Travertine /
        Pavers), built-in benches L / U / Straight / None (stone back wall, oak slat backrest, oak seat on a steel frame
        over a recessed stone base, pillars at the free ends with step lights, grey cap slabs = C_fence_block one tile
        each), Stone = Stacked / Ashlar / Dark Slate / Limestone Blocks, square stone fire pit (size, height) with lava
        rocks and orange / yellow flame cards (new C_fire, C_fire_core, C_lava_rock), 0-4 armchairs facing the pit (kept
        clear of the side benches). LODs: Details / Flames kept whole, rocks LOD0-1. The armchair is also a catalog piece
        (Yard Furniture > New > Armchair; `props/furniture_geom.armchair`, C_cushion_grey)
  - [x] Modern bench + chaise longue (2026-11-29, user: "a modern bench for the backyard and a modern chaise
        longue"): Props > Yard Furniture > New: Garden Bench (1.8 m backless), Garden Bench with Back, Chaise Longue
        (2.0 x 0.7 m, backrest 40 deg to +Y, cushions + head pillow); anthracite steel + oak slats like the pergolas
        (`props/pergola_build.oak_slat`), C_cushion. `tools/props/build_modern_furniture.py` ->
        `props/assets/garden/modern_furniture.blend`. No LODs (catalog props have none yet, see Phase 3)
  - [x] Intex-style frame pool (2026-11-29, user: "8 sides, specify the diameter, blue fabric"): a generator, not a
        catalog piece: Props > "Swimming Pool" panel (`props/pool.py`, `props/pool_build.py`). Sides (default 8),
        Diameter across the corners (the panel shows the width across the sides; size buttons 10'-20'), Wall Height,
        Fabric colour (default Intex blue; one material per colour, the liner a lighter tint, a canvas weave normal
        map), Bulge between the legs, Water + Fill, Ladder (A-frame on the -Y side), Filter Pump + hoses, Ground
        Cloth. Root pool-intex-<n> in Props / <name> (tagged roomgen_prop); LODs: wall / water / cloth every level,
        frame, ladder and pump kept whole up to LOD2, gone at LOD3 (4.88 m pool 3.1k / 2.0k / 2.0k / 0.7k tris)
  - [x] Old-neighbourhood clutter (2026-12-05, user refs Desktop/ref/old props: sack, barrel, trash can; the barrel
        folder was empty, so a 200 L oil drum): Props > Old > "Sacks & Barrels": Sack Standing / Lying / Pile,
        Sandbag, Sandbag Stack, Oil Drum Blue / Red / Green / Rusty, Burn Barrel; Props > Old > Bins: Trash Can
        Galvanised / Rusty / Rusty Open (lid = child; the open one has a bag inside, lid leaning on it). Light from the
        start (sack 672, drum 1,008, can 1,320 + lid 684 tris), procedural 1k JPEG maps (`tools/props/old_props_tex.py`).
        `tools/props/build_old_props.py` -> `props/assets/street/old_street_props.blend`
  - [x] Pallets and buried tyres (2026-12-05, user: "wooden pallets and old burried tires"; no refs, standard sizes):
        Props > Old > "Pallets & Tyres": Pallet (Euro-style, 240 tris), Pallet Broken, Pallet Stack (7), Pallets
        Leaning (2, back to +Y), Tyre, Tyre Stack (4), Buried Tyre and Buried Tyre Row (5, 3.2 m) with a Paint choice
        (Black / White / Red / Yellow / Blue / Green; the row: Black / White / Colours). The buried ones sit in a soil
        mound of the scene's C_world_dirt (shared by name), faces under the ground dropped. Maps:
        `tools/props/old_yard_tex.py`; `tools/props/build_pallets_tyres.py` -> `props/assets/street/old_yard_props.blend`
  - [x] Outdoor toilet (2026-12-06, user's photo of a red-stained garden privy): Props > Old > Garden & Yard >
        "Outdoor Toilet", Wood: Red Stain (the photo; `outhouse_stain.png` / `outhouse_trim.png`, the fence plank sheet
        re-toned so plank() UVs fit) or Weathered (C_fence_old_wood). 1.06 x 1.1 m, 2.3 m: skids, butted boards, dark
        corner / door trim, lean-to deck under a galvanised corrugated sheet (real ribs; the cottages' roof picture),
        window over the door, seat with its hole, paper roll, concrete step. The door is its own child, origin on the
        hinge (left), opens outward about local Z (minus). Body 3,946 + door 496 tris.
        `tools/props/build_outhouse.py` -> `props/assets/garden/outhouse.blend`
  - [x] Old dog house (2026-12-06, "simple, old wooden planks"): Props > Old > Garden & Yard > "Dog House": all fence
        planks, gable roof of boards with ragged ends, ridge cap, barge boards, one side board gone. 2,640 tris.
        `tools/props/build_dog_house_old.py` -> `props/assets/garden/dog_house_old.blend` (shared bits for both:
        `tools/props/outbuild_lib.py`)
  - [x] Old mailbox with the lot number (2026-12-06, user's 3 photos): Props > Old > Mailboxes > "Mailbox with Lot
        Number" (props/mailbox.py panel): Style Rusty Pipe Post / Black Timber Post (finial, arm, brace) / Silver Iron
        Stake (on a plank), Lot (text: 0-9, A-Z, - #; the lots are C1..C20), Number on Sides / Door, Rotation; Add
        Mailbox, Set Number on the selected one.
        US T1 box (0.48 x 0.165 m), door hinged at the bottom (opens about local X), flag on the back half (rises about
        local X, minus). The number is sticker quads (mailbox_geom.py; atlas mailbox_digits.png rendered from Blender's
        font, 8 x 5 grid) under the box and the door. ~600 tris without the number. `tools/props/build_mailbox.py` (+ mailbox_tex.py)
        -> `props/assets/street/mailbox_old.blend`
  - [x] West Side lot C1 furnished (2026-12-06, user: "start with one cottage lot"; lots C1..C20 = lot-01..20 outlines):
        cottage-timber-1. `tools/scenes/west/probe_lot.py -- <n>` (road file -> out/west_lot_<nn>.json: lot, gates, ground
        heights in the cottage's space, top view), `west/cottage_lot_kit.py` (helpers over villa2_lot_kit), `west/lot_c01.py`
        (the layout, into houses/cottage-timber-1.blend "cottage-timber-1 Yard"; backup in West Side/backups),
        `west/render_lot.py -- <n> [name:x,y,z:x,y,z:lens ...]` (views in the road scene, extra close-ups).
        Garden added the same day (`west/lot_c01_garden.py`): cottage flower beds (veranda, steps, front fence), the old
        kitchen garden (6 raised beds of old planks, slab path, rain drum), the campfire corner (campfire, log bench,
        3 stumps), oak, maple, 2 small fruit trees, 2 bushes ("Trees (placed in Godot)"). 64 meshes, 69k tris
  - [x] Campfire (2026-12-06, "a small modest fireplace more like a campaign style fireplace"): Props > Old > Garden &
        Yard > "Campfire", Style Stone Ring (1,344 tris) / Cooking Tripod (iron tripod, chain, sooty pot: 2,226 tris):
        eleven field stones sooted on the fire side, ash bed, four half-burnt logs (bark outside, charred inside), stubs,
        three spare logs to +X. Also "Stump Seat" (43 tris) and "Log Bench" (110 tris). Atlas campfire_atlas_1k.png
        (stone, soot, ash, char, scorch: `tools/props/campfire_tex.py`) + the woodshed's firewood atlas.
        `tools/props/build_campfire.py` -> `props/assets/garden/campfire.blend`
  - [x] Raised beds: Wood Oak / Old Planks (2026-12-06): Props > Plantation > Raised Beds; Old Planks = the old fences'
        C_fence_old_wood, each board one plank strip (plantation_frame.Kit.old_wood)
  - [x] Fixes before the next lots (2026-12-06, user's review of C1):
        oil drums: the user's reshaped DrumRust for all drums and the burn barrel (sharper hoops +-12 mm, one ring
        by each chime; build_old_props.drum_profile); digging fork: the shoulder bar under the socket, ends turned
        into the outer tines, every tine starting in it (was floating under an arch), then forged ("more organic"):
        outer tines and shoulder one tapering U, inner tines filleted out of its underside, a neck into the socket
        (2,300 tris); shovel: the dish shallows to
        nothing at the point (full depth there left a spike behind the tip); campfire logs: bark photo toasting
        through a ragged burn line into cracked char (each block its own shade), ash and a crumbly crust toward a
        broken, ragged tip. West Side outhouses: Weathered (cottage_lot_kit.DEFAULT_VARIANTS). library.source now
        re-appends an asset rebuilt since a file cached it (cs_mtime; old caches refresh once)
  - [x] West Side lots C2 and C3 furnished (2026-12-06, after the user took the path out of C1's beds): west/lot_c02.py
        (cottage-painted-1: the road and its gate on the right fence; mailbox on a timber post, dog house by the gate,
        table and benches, outhouse back left, woodshed on the back fence, clothesline in front, six Old Planks beds,
        a cooking-tripod campfire, maples) and west/lot_c03.py (cottage-painted-2: double gate in front; stake mailbox,
        a front table under a maple, outhouse back right, clothesline back left, four beds, a flower bed round the road
        file's rock, a stone-ring campfire, an oak); about 65k triangles each, trees included. The kit now flattens the
        old yard's bumps out of the probe's ground grid and reports pieces that go through the fence
  - [x] Old wooden garage (2026-12-06, user: "an old wooden garage ... where people put their tools and the things
        they don't need ... small garage"): tools/props/build_garage_old.py -> props/assets/garden/garage_old.blend,
        Props > Old > Garden & Yard > Old Garage, Wood: Weathered / Red Stain / Green & Cream. 3 x 4 m board-and-batten
        on a slab, gable front, corrugated roof, two plank doors (own objects on their hinges), side window; inside a
        workbench + vise + tool board, shelf of boxes and tins, tyres, ladder, rake, broom, crate. 7.1k triangles.
        On the West Side: lot_auto places one per lot (yard_groups.garage: on a fence, facing the drive);
        C1..C3 by hand where the drive ends (west/lot_garages.py added them to the saved files; lot_c0N.py too)
  - [x] Closed / open garage (2026-12-06, user: "a closed one that never opens that we can minimise ... (we can use
        this in the game for now) and another one that opens with all the props in it"): Old Garage is now the closed
        one (one mesh, doors shut and built in, nothing inside, no inner framing or door braces: 4.5k tris);
        Old Garage (Opens) keeps the doors on their hinges and the junk (7.1k). Same three woods.
  - [x] West Side: no flowering bushes (2026-12-06, user: "replace all the bush-flowering with something else"): each
        became a Nature > Shrub (ck.shrub: mostly round, every third a cypress, kept inside the fence) in
        "<cottage> Yard" / Shrubs. west/lot_refresh.py did both changes in place in all 20 cottage files (garage
        swapped for the closed one where it stood; user edits such as C12's kept; backups *_before_refresh_*)
  - [x] Fence guide in every West Side cottage file (2026-12-06, user: "paint a path on the houses .blend files where
        the fences goes so I can arrange the props"): west/fence_guide.py -- <n> -> collection "<cottage> Fence Guide"
        (outside the Yard): orange fence line, green gates, pale leaf swings, on the ground, in front, unselectable,
        not rendered
  - [x] The game's workshop as a West Side house file (2026-12-07, user: "I can't find the atelier or workshop that we
        are using in the game the blender file"): the game loads data/models/village/workshop.gltf (house 6 of the old
        village; atelier.glb is the older room, unused); its .blend (ref/the Big Scene/the Neighborhood.blend /
        neighborhood-v2.blend) is gone from disk. west/import_workshop.py imports the glTF + its sign + Lot_06_Details
        into houses/workshop.blend (collection/root "workshop", door to -Y, middle at the origin, textures packed)
        and west/place_workshop.py linked it into the road file (instance "workshop" in "ON Cottages") on the free
        grass beside lot 13, door toward the road's end; no fence (user: "I can rotate it later")
  - [x] The workshop's outside redone as an old brick workshop (2026-12-07, user: "keep the same dimensions windows
        placement ... fit the spirit of the old village keep it with bricks"): west/workshop_exterior.py (reruns from
        backups/workshop_before_exterior_2026-12-07.blend). White plaster -> red_brick_03 (box-mapped, 0.8 m a
        repeat), darker brick plinth course; the hip roof -> a 25 deg gable roof over the door (same clay tiles, ridge
        roll, tiled verges); brick gables with a round vent, stepped cornice, corner piers, soldier heads, concrete
        sills, a brick chimney; wooden window frames -> painted steel; new gutters + downpipes; the path lights and the
        hip roof's fascia/gutter ring gone. Inside, door, glass, sign and openings untouched. The game still loads
        village/workshop.gltf: re-export from houses/workshop.blend if the game should get the new look
  - [x] West Side in the game's valley (2026-12-07): `python export_valley.py west` (all 20 yards, the road file, the
        workshop as data/models/valley/west/houses/workshop.gltf). export_house.py skips "<name> Fence Guide";
        TREES_WITH has the 20 cottages. The workshop instance raised 0.30 m in the road file (the live terrain is higher
        than terrain-preview; backup *_before_workshop_height_*). The old village's own workshop (village/workshop.gltf)
        is untouched
  - [x] One more electric pole on the West Side road (2026-12-06, user: "between cottage-painted-9 and
        cottage-timber-4"): west/add_pole.py put pole-old-electric-2arm-8 by lots 12/13's front corner, a span from
        2arm-1 (the line's old end) and service drops to both cottages (lot 12's long one replaced); road file backup
        *_before_pole_2026-12-06. Then (user: "one more at the end of the cottage-timber-4 lot so it can give it
        electricity"): add_pole.py -- 13-end put pole-old-electric-2arm-9 (with a lamp) at the far end of lot 13's
        front fence, wired from 2arm-8, lot 13's cable now 3.8 m from it (backup *_before_pole_13-end_*).
        (Re-probe lots 12/13 before planning them again: their json lacks the poles.)
  - [x] West Side touch-ups after the user's own arranging (2026-12-06): west/lot_touchup.py -- <n> [tools] [beds],
        in place. Shovels and forks put to rest ("standing there in the air"; redone after "colliding with the firewood
        storage and each others"): west/tool_rest.py tips each tool's real mesh toward the wall until its top touches
        (BVH overlap against the meshes round it and the other tool), the fork flat on the ground on odd lots or
        where it can't lean cleanly;
        teardrop planting beds (new Planting Bed outline "Teardrop", stone edging) in the biggest free spaces, kept off
        the gate's drive and parking, the walk, sheds' doors and trunks ("huge empty spaces"). lot_auto / yard_groups
        still put the tools upright: run lot_touchup ... tools after any rerun
  - [x] West Side lots C4..C20 (2026-12-06, user: "let's do all the others"): planned per lot by west/lot_auto.py
        (yard_plan.py: the lot's fences, gates and their swing, the drive and the walk, the cottage's own footprint, the
        road file's trees and rocks on a 10 cm grid; yard_groups.py: outhouse, woodshed + barrels/tools, Old Planks
        beds, washing, campfire, sitting, dog house, bins, pallets, rain barrel, hose, tyres, wheelbarrow, crates;
        yard_green.py: veranda / wall / fence flower beds, big tree, front tree, fruit trees, bushes). Each lot varies
        (settings(n): mailbox style, campfire style, bed layout, big tree, extras); the old wingback armchair (interior
        catalog, ~10k triangles) on C4, C10, C16 at the table and C7, C13, C19 alone by the cottage wall (user:
        "sometimes"). west/draw_plan.py draws out/west_lot_NN_plan.png to check a lot without rendering; probe_lot.py
        takes `norender`. Per-lot fixes after the user's review go in lot_auto.LOTS

## Phase 5 — Nature additions

- [x] Hedge, built to size (2026-11-30, user's hedge.png: "a chamfered box inside of a chamfered box on all edges and
      add some posters sticking out on some of the places"): Nature > Bushes > Hedge (`nature/hedge.py`). Outer box cut
      out, an inward-facing darker lining (no see-through), leaf sprig cards in patches over the
      faces and along the edges; length / width / height / chamfer / leaf size / cards / stick out. Same day, user: inner box
      removed, more cards on the top (Cards on Top, x3, every 7th left out); flat cards (2 tris), 10 top cards
      per metre kept at LOD2. Textures:
      `tools/make_hedge_textures.py` (seamless tile + sprigs made of 14 leaves traced from the picture). LODs: cards
      halved at LOD1, one 42-tri box from LOD2; new lod.py flag lod_normals. No wind yet; straight boxes only
- [ ] Bushes and hedges (hedges double as fences)
- [ ] Flowers and grass tufts
- [ ] Fallen logs, stumps; seasonal tree variants (autumn, bare)
- [ ] Pond / stream with reeds
- [ ] Garden beds, vegetable patch

## Phase 6 — Buildings additions

- [ ] Garage / carport, shed, greenhouse, gazebo
- [ ] **Car sheds** (asked 2026-11-29): a shed / garage for cars with the doors closed or open (an Open / Closed
      switch: up-and-over or sectional doors raised, swing doors turned out), one or two bays; plus an open
      carport-style pergola for cars (posts and beams, slats or a light roof)
- [~] **Pergola** (asked 2026-11-29): a free-standing garden pergola (timber or black steel, slatted or open top,
      sizes), like the villa terrace's one but on its own. **Started 2026-11-29** as props (Props > Pergolas > New):
      Square 3.6 m, Pentagon and Hexagon (rafters to a hub, slats in rings), black steel + oak slats, 2.5 m clear;
      `tools/props/build_pergolas.py` -> `props/assets/garden/pergolas.blend` (each slat UV-mapped onto one board of the
      oak cladding sheet). **Roofed (user, same day: "a gable roof same as the houses... different materials"):** the
      5- and 6-sided ones now have a 30 deg roof like the houses' hip roofs (a face per side up to a peak + finial,
      35 cm eaves, oak boards under steel hip rafters, hip caps), in every house roof (red / dark / teal tiles, brick /
      black shingles + their edge strips, standing-seam metal): one object each, picked by the panel's **Roof** list
      (`library.Item(variants=...)`, `asset_ui` "variant").
      **Any size (user, 2026-11-29: "an input for diameter"):** Props > **Pergola** panel (`props/pergola.py`,
      geometry in `props/pergola_build.py`, which build_pergolas.py now uses too: the catalog's 13 objects come out
      identical). Sides 4-12, Diameter across the corners (panel shows side length, width across the sides, posts),
      Clear Height, Top = Roof (any house roof, pitch 10-45 deg) or Slats (clipped to any polygon); posts between the
      corners on sides over 4 m. **Wooden platform** (user, same day: "60 cm with 4 stairs; with 5 or 6 sides the
      stairs along the sides"): oak deck 25 cm past the frame, height 0.6, Steps 3 (treads below the deck; the user
      counted the deck as the 4th stair: 4 rises of 15 cm, 28 cm deep), Stairs Auto (square: one flight across the front -Y side; 5+ sides: a ring of steps along
      every side, mitred) / Front / All Sides. Root pergola-new-<shape>-<n> in Props (roomgen_prop), LODs with every
      part kept (lod_keep: LOD3 would drop the posts). Shared root / rebuild / settings code: `props/generated.py`
      (the pool uses it too). Still open: an all-timber version, if wanted
- [ ] Gates, driveways
- [ ] Porch, balcony, awning, chimney options
- [ ] Swappable window / door library, old and new

## Houses and villas — for tomorrow (asked 2026-11-26, all houses / villas)

- [ ] **Mediterranean villa: more than one roof, and not a square block.** Today it is one box under one hip roof.
      Break the footprint up (wings / an L or T plan, a lower wing or a tower), each part with its own roof
      (hips and gables at different heights, joined by valleys), like the refs in `Desktop/ref/villas`.
- [ ] **Rooms about 1 m wide and 4 m deep (all houses and villas).** Some plans make long thin slivers. Find where
      the layout allows them (`_distribute` / `MIN_WIDTH`, row depth, bathrooms and stores in deep rows) and set a
      minimum width / maximum depth-to-width ratio per room kind; re-flow or merge instead of squeezing.
      Check the "rooms squeezed below comfortable width" warnings across areas and seeds.
- [ ] **More windows, so the facades are never empty.** Some walls are bare. Add windows by wall length / storey
      (a window rhythm along every outside wall, aligned between floors where it can), keep the
      Mediterranean villa's few round ones, and check all villa styles, houses and shops.

## Bridges (done 2026-11-29)

Section "Bridges" in the generator panel (`buildings/bridge.py`, `bridge_path.py`, `bridge_geom.py`,
`bridge_modern.py`, `bridge_wood.py`). The bridge follows a curve's first spline: "New Bridge Curve" adds a Bezier of
the set Length at the cursor (bend it in Edit Mode, raise points to ramp or hump the deck), "Set Length" stretches
the curve to the length; the road's centre line / the boards' middle runs exactly on the curve. Generate again on
the same curve = rebuilt in place; "Load Settings" brings a bridge's settings back; root = bridge-modern-<n> /
bridge-old-<n> at the curve's start, in collection Bridges / <name> (tagged roomgen_bridge).
- [x] Modern: Two-Way (2 lanes, dashed / solid / double centre line) or One-Way (1 lane, arrows toward the curve's
      end); sidewalks both / left / right / none (none = New Jersey safety barriers with a steel rail); kerbs, edge
      beams, steel railings, street lamps alternating sides; box girder; hammerhead piers spread evenly so no span
      is over Max Span; abutments where the ends are above the ground
- [x] Old Wooden: weathered timber trestle (fence planks like the quay): boards across on stringers that run straight
      bent to bent, pile bents every Bent Spacing (2 piles, 3 when wider than 3.6 m), X braces in tiers, wheel guards,
      posts + cap rail + mid rail + knee braces; wear = sag, lean, missing boards, broken / hanging mid rails
- [x] Ground: "Scene" casts down onto the terrain / river bed (passes through objects named water / river / lake...,
      and through bridges), "Fixed Height" = a flat ground the height below the deck's lowest point (also the
      fallback)
- [x] LODs like everything (lod.py), with new per-mesh flags: `lod_to` (mesh used up to that level), `lod_from` (a
      stand-in only from that level, hidden at LOD0, lod = -1), `lod_keep` (no part dropped). Modern: deck
      resampled coarser (7 deg) from LOD2, railing up to LOD2 (no floating rails), lamps kept whole. Wooden: boards
      up to LOD1, then one slab with a picture of the boards (`C_bridge_deck_lod`, `tools/make_bridge_textures.py`),
      railing up to LOD2. Sweeps put a 1.1 cm UV seam at each bend so the LOD merge can't make one smeared n-gon of a
      curved road. Test (2026-11-29): 85 m S-curve two-way 6.4k / 5.9k / 5.0k / 2.3k tris; 73 m old trestle
      12.8k / 10.9k / 7.0k / 3.8k
- [ ] User review in Blender; then the east side's river bridge (EAST_SIDE_NOTES: "a bridge over the river")
- [ ] Approaches: the road / bank meeting the deck ends (wing walls, a ramp), an option for an arch or truss look
- [ ] Live update when the curve is edited (today: Generate / Rebuild Selected again)

## Phase 7 — World (dropped)

The World section was experimental and was removed on 2026-11-22, with it these plans:
scattering props along roads and parks, interior fill for hero buildings, an Old / New / Mixed
era switch for a whole town.

## Valley east side: mid-range houses, villas, shops (started 2026-11-26)

User (2026-11-26): build them with the add-on generators (house / villa / shop, LODs, far bake, one export, like the
old neighbourhood); the user draws the lots.
- [x] `tools/scenes/extract_east.py` (Blender, terrain .blend read-only): the east roads + 27 driveways from the bake's
      own centre-line code -> `east_layout.json` (56 road + 27 driveway segments; all 83 sit on the painted road mask).
- [x] `tools/scenes/draw_east_roads.py` (system Python + Pillow) -> `out/east_roads.png` (6 px = 1 m, 4046 x 2210,
      flat land tinted, water blue, 10 m grid) + `out/east_roads.json` (px -> world).
- [x] 2026-11-26: a move 32 m away from the river was tried and undone (user kept the first spot; terrain
      restored from backup). Sheet with the building sizes: `out/east_roads_sizes.png` (`draw_east_roads.py
      east_roads_sizes`; sizes from `measure_building_sizes.py` -> `east_type_sizes.json`).
      **Handoff for the next session: `tools/scenes/EAST_SIDE_NOTES.md`.**
- [x] The user drew it (2026-11-25, `out/east_roads_sizes-with-houses.png`: pasted pictures, not the colour code):
      `read_east_drawing.py` -> `east_drawn.json/png`; shrunk x0.428 to the user's size (House 10's lot 650 m2, 7 m
      roads + 1.8 m sidewalks, shops 7 x 8 m, a back road to the shops 1-3 parking) by `plan_east.py` ->
      `east_plan.json/png`; built by `make_east.py` (+ `east/`) -> `out/east.blend` + 4 renders. House 1 is "Sam's
      Caffee" + a second shop (GROCER, the generator's pick). All in `tools/scenes/EAST_SIDE_NOTES.md`.

### East side fixes — the user's list for the next session (2026-11-25)

- [x] **1. Shops 1-3 (the row by the river) face the bridge road** (user, 2026-11-25: "the shopping center near the
      river is facing the parking, it should face the road"). `plan_east.py FACE_STREET`: turned round, its own
      sidewalk meets the street's at the pad edge (2.7 m further into the pad); the back road still runs along the
      parking's far side (`away` = the drawn front). Shops 4-6 still face their parking.
- [x] **2. Houses 100-140 m2 of floor in all**, 1 or 2 floors (`set_house`, seeded per lot): 7.8 x 6.4 to 15.1 x 9.0 m.
      A two-floor house this small can get too steep stairs ("stairwell is shallow"): `build_lot` tries other layout
      seeds (same size and roof), then one floor. `east_plan.png` shows the real footprints (see below).
- [x] **3. Modern + Gable villas**, alternated (no lots named): `make_east.py VILLA_STYLES` (1, 3, 5 Modern; 2, 4, 6
      Gable). Change the dict to swap any lot.
- [x] **4. Two shopping rows; Sam's Caffee is a shop in one** (user, 2026-11-25: "the Sam's Caffe should be in one of
      the other stores center and remove it from being stand alone"). The café row on House 1 is gone (House 1 is a
      house again, normal fence + gate); `make_east.py SHOP_SIGNS`: Shops 1-3 shop 1 (nearest the bridge) = Sam's
      Caffee, the rest generator names (no CAFE / TEA ROOM).
- [x] **5. Facades 3-5 m behind the gate**: `east/buildings.py GATE_GAP = 4.0` (3.9-4.0 m as built). Villas get a
      4 m own driveway / front path (`villa.FRONT_YARD` patched per build) ending on the fence; a path a slanted fence
      cuts is trimmed back inside. Sideways they stay on the plan's line unless the driveway would then miss the
      street (Villa 1: slid 3.3 m so its driveway meets the north loop's end). Lots unchanged.
- [x] **6. Fences** (the user's screenshots, 2026-11-25): "remove these bends, fences should be completely straight;
      the gate should lead to a parking lot while the door is aligned with the house door, same for the villas;
      replace this house (House 10) with a 2 floor":
      - straight lots: `east_lots.py` (from plan_east.py) rebuilds every lot from its real corners (142 -> 82), so
        each side is one straight fence; neighbours share their corners exactly (shared sides were fenced twice,
        their traced outlines lay 0.3-1 m apart); a side cutting into a sidewalk is moved back (verge strips where the
        street curves); the cul-de-sac lots get a few straight pieces round the turning circle. Left as drawn: the
        gaps between Villa 4 / 5 / 6 and on House 1's sides toward the shops (two fences there);
      - houses: a 3 x 6 m parking space beside the house (away from its front door if there's room) running out
        through the gate; only layouts with the front door on the street side are kept; a 1.2 m walk from the front
        door through the fence's door (in line) to the sidewalk, the mailbox on the door's far side from the gate;
      - villas: the gate on their driveway to the carport, the door where the front path meets the fence (Villa 3's
        entrance is beside its carport: its door sits next to the gate);
      - House 10: two floors.
- [x] **Round 2 (user's screenshots, 2026-11-25): "flatten the fences on House 5 and Villa 1; the land should be
      flattened and the fences straight on the Z axis; all houses 2 floors"**:
      - `east_lots.py`: a short side with no neighbour beside a street front joins the front (no corner), so House 5,
        Villa 1 and House 4's cul-de-sac side each have one straight front, set back off the road's end; small traced
        jogs (< 0.4 m) ironed out first, corners turning < 6° taken out at the end: every lot is 4 sides (Villa 1: 8);
      - `east/ground.py FlatGround`: the scene's ground levelled at the median height under the lots (42.99 m) over
        lots, pads and streets (+1 m), blended back over 12 m (bridge road's bank kept): cut up to 4.1 m (House 5's
        back), fill 1.6 m; every fence is level. **The game's heightmap isn't levelled yet**: the terrain step must do
        the same (east_built.json "ground");
      - every house two floors (`set_house`; sizes and roofs kept); a house whose parking strip would miss the street
        (House 5, at the road's end) slides sideways until it runs onto it (`_slide_to_street`).
- [x] **Round 3 (user's screenshot of Houses 4-6, 2026-11-25): "the fences should be aligned with the sidewalk; remove
      the curved end of the road and cut it straight and have the fountain in front of it"** (a round shape drawn: "a
      small fountain later"):
      - `plan_east.py CUL_DE_SACS` / `cut_ends`: that road is one straight line (through the junction), stops square
        where its curled end reached; a fountain spot (r 3.8 m, where the user drew it) 2.5 m beyond, on a paved plaza;
        the no-build lane runs on 30 m so Houses 4 and 5 keep straight fences past the end;
      - `east_lots.py _align_streets`: any street side along a straight stretch goes exactly onto the sidewalk's edge
        (Houses 4 / 5 / 6 at 5.4 m from the centreline, one line for 5 and 6);
      - Blender: square road ends, the plaza paved with kerbs, a placeholder basin ("ES Fountain (placeholder)") for
        the user's fountain; renders `east_culdesac_top.png`, `east_fountain.png`.
- [x] **Villa fences round the user's own villas (user, 2026-11-26)**: Villas 2-6 share their sides (4 / 5, 5 / 6
      wedges closed), gates moved onto each user villa's driveway / doors in line with its front door, Villa 1 = the
      president's house on a 4,715 m2 lot (more room on the pool side). `tools/scenes/east_villa_fences.py` edits
      east.blend in place (the villas are hand-placed: never run make_east.py over it). EAST_SIDE_NOTES.md.
- [ ] The fountain itself (the user: "later"): replace the placeholder basin.
- [x] Terrain step, export, Godot node (2026-11-26): `tools/scenes/export_east.py` -> the game's
      data/models/valley/east_side.glb (`EastSide`); the game's terrain levelled + road masks by its
      blender_src/terrain/valley_east_side_terrain.py. Open (seen in the game): a bridge over the river, fence gates
      missing from the fence LODs (they vanish past ~25 m), lamps / trees / yard things, then the hills closer.

