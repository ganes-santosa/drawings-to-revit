# Walls — wall types (layers) and walls, joins, closing into rooms (OST_Walls)

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-14 (B1, B2b, B5b, B6: two-way diff and tiles from RSUD Lantai 1) · Revit tested: none yet in this skill.
> Order of work: `workflows/element-modeling-workflow.md`. Hosting, joins, enclosure, heights: `building-logic.md`. Layers, materials, names: `types-and-materials.md`.

## 1. Scope
Basic (layered) walls: interior and exterior, partitions, parapets. Curtain walls (window strips, storefronts, skins) and the walls that host them: `facade.md`. Not here: facade cladding/niches (parked, `assets/legacy/`), structural walls (STR skill).

---

## A. Types
### A1. Where the types are
The wall type is spread over **four places**; no single sheet has it all `[VERIFIED 2026-11-25, samples KPwBI]`:
1. **Wall-type plans** (`TIPE DINDING`, KPwBI A-4201..4207, 1:400): a small `WALL TYPE LEGEND` / `LEGEND TIPE DINDING` box with a triangle code and a name only (A = dinding beton, B = dinding bata ringan, C = dinding hebel tahan api). **No thickness, no layers.** Legend and tags are real text (`get_text`), so they can be counted, but single letters collide with grid bubbles A–P.
2. **Standard details** (`STANDAR DETAIL PEKERJAAN DINDING …`, A-7009 / A-7010, 1:20 and 1:5; text outlined, read visually): block size (bata ringan 600×200×100), plaster 15 / 15 ("TEBAL DINDING SINGLE" + 15 each side), gypsum partition 12+76+12 = 100, marble / homogeneous-tile cladding build-ups, frameless glass partition.
3. **Partial plans 1:50** (A-5xxx): the only place wall **thicknesses are dimensioned** (130 and 150 for block walls, 250/280/350 for the concrete lift core).
4. **Finish plans** (`FINISHING DINDING`, A-4101..4107): face finishes by triangle code W1… with a `WALL FINISHING LEGEND` (text); legends differ per building.
- `find_schedules.py --element walls` finds the wall-type plans `[VERIFIED 2026-11-24]`; it does **not** find the standard details or partial plans that carry the numbers: look those up in the sheet map (`--sheets`, titles `STANDAR DETAIL`, `PARSIAL`).
- Specs (RKS) only to name a material, never for a dimension the drawings omit.
- No dimension anywhere: thickness from the plan's line pair (calibrated) → `MEASURED`, LOW.

### A2. Extract per type
code (A, B, C / DN-01 …) · description · total thickness (and where it was dimensioned) · layers in order (material, mm, function) · finish codes per face (from the finish plan) · fire rating · source sheet/page per value · provenance.

### A3. Catalog notes and traps `[VERIFIED 2026-11-25, samples KPwBI]`
- One Revit type per unique build-up (+ finishes if finishes are layers). The drawing code goes in Type Mark and the type name; **split a legend code by thickness** when the plans dimension more than one (KPwBI B → B-130 and B-150).
- **Legend names a material, not a build-up.** Total = detail layers added up (100 + 15 + 15 = 130 → `DERIVED`), confirmed by a plan dimension (`EXPLICIT`). A thickness with no detail (150) keeps its layers `LOW`.
- **Same code, different words per building:** GU legend B = "bata ringan", GP legend B = "hebel" (a brand of the same block). Note it; do not make two types unless the thickness differs.
- **Codes with no thickness anywhere** (KPwBI C, fire-rated hebel): catalog as `blocked` and ask; never borrow a thickness from a nearby wall.
- **Detail-only walls** (gypsum partition, glass partition) have no legend code: where they go is unknown until a plan draws them.
- **Finish codes are not all layers:** paint (W1–W4, W18) has no thickness; corner guard, guide rails (W10, W11A–C) and plinths (F2, F14 = floor codes reused) are accessories. Only tile/stone/panel finishes could become layers, and their thickness is not on the finish legend (only on details).
- **Finish legends differ by building:** codes used on one building's plans can be missing from its own legend (KPwBI GP uses W17; only the GU legend defines it): RFI.
- Plan line pairs that do not match any thickness → conflict row, ask.

### A4–A5. Make the types
- Duplicate a Basic wall type, then set layers/material in the next call (`types-and-materials.md` §2–3) `[IMPORTED KPwBI-ARS]`.
- KPwBI created one-layer types named by material and thickness (`PJ LM01 200mm`, `KPW - Jembatan Dinding Limestone 250` with its own Type Mark) `[IMPORTED KPwBI-ARS]`.
- Multi-layer build-ups `[THEORY]`: test on one type, read back each layer width and material.

### A6. Gate
Every code in the legend and every wall-type tag on the plans resolves to a type; total and layer widths read back exactly.

---

## B. Placement
### B1. Positions and heights
Plan line pairs (centre and thickness from the pair, calibrated per sheet `[IMPORTED KPwBI-ARS]`); dimension chains; wall-type plan for the type; sections for base and top.
- **The type of a wall comes from the hatch under its own line** `[VERIFIED 2026-12-15]` (BRIN): where the sheet draws a build-up side by side (brick + insulation + panel, each with its own hatch), every layer is one row with the type of **its** hatch, read at 3–5 mm/px against the legend. Two rows of the same type closer than 120 mm are a detection error until a detail tile shows otherwise (BRIN: 39 insulation layers were typed as a second panel and read as duplicates).
- **A column is not a wall** `[VERIFIED 2026-12-15]` (BRIN): the symbol of a steel or concrete column, its flange lines and the casing box drawn around it are line pairs a wall thickness apart. Mask every column box (structure link **and** the symbols drawn on the sheet) plus its casing before detecting walls; a wall runs up to or through the box as one row, never as short pieces around it. Whether a casing is modelled at all is a question for the user (it is a finish around a column, not in the wall legend).
- **Measure the sheet as vector data, do not read walls off an overview image** `[VERIFIED RSUD-ARS 2026-12-14]`: `scripts/wall_door_check.py extract` + `forward` list the drawn line pairs; what each one is, is decided on tiles at ≤ 15 mm/px (`wall-door-verification.md` §2, §5). Line weight does not tell a wall from a counter or a glass line.

### B2. Instance table
mark · type · start/end (mm, plan system) · location line (centre / finish face ext / core) · base level + offset · top (level / unconnected height / attach to slab/beam) · joins at each end (L/T/X/free) · room(s) it bounds · source · provenance.

### B2b. Clean the table before placing `[THEORY]` (STR lesson: clean first, then audit)
1. De-duplicate (double-traced lines, same wall on two sheets).
2. **Merge collinear runs** of the same type/level/height that touch (walls whole) `[IMPORTED KPwBI-ARS]`.
3. **Snap ends**: each end lands on another wall's location line or face (T) or meets it at a corner (L); close gaps < tolerance; no overshoot past the target wall.
4. Check each drawn room is a closed loop.
5. Check every door/window code on the plan has a wall under it with enough length.
6. **Walls run through door openings** `[VERIFIED RSUD-ARS 2026-12-14]`: a wall that stops at a jamb leaves a literal gap (17 wall ends on RSUD Lt1). Bridge collinear pieces across each opening mask; a new piece only when nothing collinear exists (`wall_door_check.py actions`).
6b. **Bridge only across a drawn door or window** `[VERIFIED 2026-12-15]` (BRIN): a gap in a drawn wall is bridged only when an opening mask, a door leaf and swing, or a window symbol is drawn **in that gap**. Lockers, a pass-through autoclave, a column box or nothing at all in the gap: the wall ends at the drawn end. Two casing boxes facing each other across a door are not a wall (BRIN: 8 walls invented this way).
7. **Parallel-duplicate scan on the plan of new walls, before creating** `[VERIFIED RSUD-ARS 2026-12-14]`: no new wall within 260 mm of an existing parallel one over more than 250 mm. The drawn wall may already be modelled on its other face.

### B2c. Gate W0: the table is checked by the tool before anything is placed `[VERIFIED 2026-12-15]`
Write the instance table in the export row format (`W|mark|x0|y0|x1|y1|width|kind|L|mark|0`), export the level once for the column boxes (`export_level.cs`, works on a level without walls), extract the sheet with the column colours (`extract … --column-rgb`), then:
`python scripts/wall_door_check.py tablecheck sheet.json table.txt --columns MODEL --out tablecheck.txt`
- `COLUMN` rows (short, inside a column box + casing) and `UNDRAWN` rows (less than half on a drawn line) are deleted from the table; `SAMEKIND` pairs are read at 3–5 mm/px and one row is retyped or deleted; every `GAP` is kept only with a drawn opening in it.
- **A table that has not passed is not placed**, whatever produced it (the skill's `forward` + `accept`, or a script written for the project). The command exits with an error until it passes. On the BRIN table it flags 359 column pieces, 5 undrawn rows and 43 same-type pairs of 927 rows: 363 of the 365 walls later deleted by hand and all 39 retyped ones. Thresholds (130 mm casing, 900 mm piece length, 120 mm pair gap) are `[EXPERIMENTAL]`, one project.
- Then pilot one wall, and place in **batches of about 30** with a count after each (`wall-door-verification.md` step 6). BRIN was placed in batches of 148–320 with no tile read in between; the errors were found by the user.

### B3. Interpretation rules
- Off-grid walls keep their drawn offset. Base level = highest level at or below the wall bottom; base offset + height carry exact z `[IMPORTED KPwBI-ARS]`.
- Location line: read which face is dimensioned; KPwBI user walls mixed Finish Face Exterior and Centerline `[IMPORTED KPwBI-ARS]`.
- **Exterior side:** `Wall.Orientation` points to the exterior side; check `Flipped` `[IMPORTED KPwBI-ARS]`. Raycasting from both sides (`ReferenceIntersector` in a 3D view, hit within 400 mm = blocked) worked except where the plan is open `[IMPORTED KPwBI-ARS]`.
- The user's own walls stay unless they ask; modifying them is allowed when it makes the model cleaner, and say so `[IMPORTED KPwBI-ARS]`.

### B4–B5. Revit procedure
- `[THEORY]` `Wall.Create(doc, Line, wallTypeId, levelId, heightFt, offsetFt, flip, structural:false)`; MCP `create_line_based_element` (category `OST_Walls`) exists, not yet tried.
- Set `WALL_HEIGHT_TYPE` (top constraint) only **after Regenerate** on a new wall `[IMPORTED KPwBI-ARS]`.
- Joins: rings and room walls keep default joins; boxes/claddings disallow joins (`WallUtils.DisallowWallJoinAtEnd`) `[IMPORTED KPwBI-ARS]`.
- **Before deleting joined walls:** disallow joins and `JoinGeometryUtils.UnjoinGeometry`, else the modal "Can't keep elements joined" blocks the API `[IMPORTED KPwBI-ARS]`.
- New walls sit exactly on the face of existing walls; 1–4 mm overlaps raised dialogs `[IMPORTED KPwBI-ARS]`.
- One level per call; Mark + Comments on every wall.

### B5b. Audit and repair `[THEORY]`
Per level: wall end gaps/overlaps, unjoined ends, duplicates (same line, same type), walls not reaching their top, rooms that do not close (`create_room` test points or a room-boundary check), warnings delta.
- **Exterior walls against the linked structure, per storey** `[VERIFIED RSUD 2026-11-30]` (rule; thresholds `[EXPERIMENTAL RSUD]`): the wall centre lies outside every structural face it passes by half the wall thickness + 3 mm. Test **columns, beams and slab edges** and report which were tested (`facade.md` rule 2).
- **Wall plane vs the walls above and below:** list steps between storeys; a flush facade is a decision per face (`facade.md` rule 7).
- **Two-way diff against the sheet, mandatory per level** `[VERIFIED RSUD-ARS 2026-12-14]` (`wall-door-verification.md` steps 3 and 5): forward (drawn pairs the model does not cover) **and reverse** (unsupported stretches ≥ 350 mm, both faces under 50 % on a drawn line, parallel walls closer than 260 mm). The reverse diff found 3 invented walls, 3 over-long walls, 4 walls through open passages and 2 duplicates that a forward check had passed. Thresholds `[EXPERIMENTAL RSUD]`.
- **A wall modelled on one face of a thick drawn wall** (exterior and concrete walls often are): record it in its Comments and the project log, so a later diff does not create the other face as a new wall.
- **After deleting, shortening or splitting a wall: dependent sweep** (`wall-door-verification.md` step 7): rooms on both sides, floor coverage under the old footprint, hosted doors, room separation. A room, a floor and 5 floor strips had been built on one undrawn wall.
- **Wall completeness against the finish plan** before floors `[VERIFIED RSUD-ARS 2026-12-02]`: every wall line drawn on the floor pattern / wall-type plan has a wall (thin partitions too). Missing partitions merged rooms and left floors without boundaries on RSUD.
- **Disallow the join at an end before moving that end** (auto-join pulled two ends back to the old corner); never reuse the curve of a wall deleted in the same call (`envelope.md` §3) `[VERIFIED RSUD-ARS 2026-12-02]`.
- A moved wall takes its cross walls, parapet and glass with it: nothing follows by itself unless it was joined (`facade.md` rules 4–6).

### B6. Verification
Counts and lengths per type vs plan; thickness per type; base/top z vs section; join and enclosure audit at zero or an accepted list. **Gates W0, W2 and W4** (`wall-door-verification.md` §4): both diffs explained, and the full set of review tiles read after the last change. Otherwise the level is "partly done", with the list.

## Field notes and failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| API "hangs" while deleting walls | Modal "Can't keep elements joined" | Disallow joins + unjoin first | [IMPORTED KPwBI-ARS] |
| Modal overlap dialog | New wall 1–4 mm into an existing one | Snap to the exact face | [IMPORTED KPwBI-ARS] |
| Inserts disappear | Host wall deleted | Capture insert data, re-place after | [IMPORTED KPwBI-ARS] |
| Model "very far from as drawn" on a superimposed plan | Walls read at overview scale (57 mm/px), never checked back | Two-way diff + tiles at ≤ 15 mm/px | [VERIFIED RSUD-ARS 2026-12-14] |
| Wall where nothing is drawn; wall past its drawn end; wall through an open passage | No model-to-drawing check | Reverse diff, decision tile per hit, measure the drawn end before cutting | [VERIFIED RSUD-ARS 2026-12-14] |
| "Triple wall" 400 mm thick | One wall + two duplicates beside it | Parallel-duplicate scan | [VERIFIED RSUD-ARS 2026-12-14] |
| Short wall pieces around every column, "steel columns mistaken for walls" | Column symbol, flanges and casing box detected as line pairs | Mask column boxes + casing; `tablecheck` COLUMN | [VERIFIED 2026-12-15] BRIN |
| Two panel walls 65 mm apart along a brick wall | The insulation layer typed as panel | Type from the hatch under each row; `tablecheck` SAMEKIND | [VERIFIED 2026-12-15] BRIN |
| Long wall beside the real one, from column to column across a door | Casing edges of two columns joined over the opening | Bridge only across a drawn opening; `tablecheck` SAMEKIND / UNDRAWN | [VERIFIED 2026-12-15] BRIN |
| Wall through lockers or an autoclave | Gap bridged without a door or window in it | B2b 6b; `tablecheck` GAP | [VERIFIED 2026-12-15] BRIN |
| Walls up into the beams and slab above | Top set to the level, the section and the structure not read | Top = underside of the beam or slab the wall runs under (`building-logic.md` rule 5); check against the link before placing | [VERIFIED 2026-12-15] BRIN |

## Related
`building-logic.md`, `types-and-materials.md`, `wall-door-verification.md`, `openings-placement.md`, `floors.md`, `facade.md`, `envelope.md`.
