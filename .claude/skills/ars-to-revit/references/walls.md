# Walls — wall types (layers) and walls, joins, closing into rooms (OST_Walls)

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-11-25 (A1–A3 from the KPwBI sheets) · Revit tested: none yet in this skill.
> Order of work: `workflows/element-modeling-workflow.md`. Hosting, joins, enclosure, heights: `building-logic.md`. Layers, materials, names: `types-and-materials.md`.

> **Scanned plans:** the reading step is in `walls-from-scans.md` (`scripts/raster_walls.py`); load it with route `raster`. Thickness never comes from pixels.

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
- **The hatch names the type when the colour does not** `[VERIFIED BRIN 2026-12-18]`. BRIN A-016 draws bata ringan, sandwich panel 50 and insulation 50 in one green; only the legend hatch differs (bata: long 45° diagonals one way; sandwich: a star of short strokes at many angles; insulation: short chevrons at 45° and 135°). Classify the hatch strokes inside each wall band by angle and length, then find where each class sits across the band. Placing everything as one placeholder type was wrong for 365 of 470 walls. Thresholds are one-project defaults (`[EXPERIMENTAL]`, one BRIN sheet): read them again from each legend.
- **A layered wall is one compound wall type, never loose walls side by side** (user rule 2026-12-18; the first BRIN run stacked a separate wall per layer and the user rejected it) `[VERIFIED BRIN 2026-12-18]`. Read the build-up across the band from the hatch (bata core at the centre of its hatch, at most one panel and one insulation layer per side, two panel zones closer than 100 mm are one panel), make one type per distinct build-up named by its layers outside to inside (`DINDING SP50+BR125+INS50+SP50 275`), core = the masonry. Place one wall on the centre of the whole build-up and flip it until `Wall.Orientation` points to the side of the first layer. A build-up and its mirror are one type. BRIN: 6 types for 70 walls. Insulation as the outermost layer fails with `BadShellOrder` when its function is Insulation: give it a Finish function there. Build-ups that differ only in the order of panel and insulation (BRIN: BR+INS+SP and BR+SP+INS) may be a reading difference: list them for the user.

### A4–A5. Make the types
- Duplicate a Basic wall type, then set layers/material in the next call (`types-and-materials.md` §2–3) `[IMPORTED KPwBI-ARS]`.
- KPwBI created one-layer types named by material and thickness (`PJ LM01 200mm`, `KPW - Jembatan Dinding Limestone 250` with its own Type Mark) `[IMPORTED KPwBI-ARS]`.
- Multi-layer build-ups `[THEORY]`: test on one type, read back each layer width and material.

### A6. Gate
Every code in the legend and every wall-type tag on the plans resolves to a type; total and layer widths read back exactly.

---

## B. Placement
### B1. Positions and heights
**Frame first (user rule 2026-12-17):** grids are in the model and checked before any wall is read; each wall is then recorded relative to them (which grid it runs with, offset, what its ends meet) and straightened to its frame with `scripts/wall_frame.py`: `walls-frame-first.md`. Square, turned and radial parts are zones with their own frame.

Plan line pairs (centre and thickness from the pair, calibrated per sheet `[IMPORTED KPwBI-ARS]`); dimension chains; wall-type plan for the type; sections for base and top.

### B2. Instance table
mark · type · start/end (mm, plan system) · location line (centre / finish face ext / core) · base level + offset · top (level / unconnected height / attach to slab/beam) · joins at each end (L/T/X/free) · room(s) it bounds · source · provenance.

### B2b. Clean the table before placing `[THEORY]` (STR lesson: clean first, then audit)
1. De-duplicate (double-traced lines, same wall on two sheets).
1b. **A wall continues through every door and window** (user rule 2026-12-17, repeated complaint: openings left as gaps have no host). A plan draws a wall as pieces between openings; the model wall is one run, and the opening cuts it. Read the openings (jamb to jamb) and join the pieces: `wall_frame.py regularise … --openings openings.csv` `[VERIFIED BRIN 2026-12-17]`. Gate before placing: every opening has a host wall in the table; an opening with no wall read on its line still gets a wall (flagged LOW CONFIDENCE), never a gap.
2. **Merge collinear runs** of the same type/level/height that touch (walls whole) `[IMPORTED KPwBI-ARS]`.
3. **Snap ends**: each end lands on another wall's location line or face (T) or meets it at a corner (L); close gaps < tolerance; no overshoot past the target wall.
4. Check each drawn room is a closed loop.
5. Check every door/window code on the plan has a wall under it with enough length.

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
- `Wall.Create(..., Line, typeId, baseLevelId, h, 0, false, false)` then `WALL_KEY_REF_PARAM` = 0 (centreline) and `WALL_HEIGHT_TYPE` = top level placed 470 walls in batches of up to 90 per bridge call, 0 new warnings `[VERIFIED BRIN 2026-12-18]`; one call of 335 timed out and rolled back (12-17).
- **The pilot wall carries the same tag as its batch row.** On BRIN the pilot was tagged `#0`, the batch `#0/B`; deleting "the pilot" by a comment prefix removed the batch wall too, and one wall went missing until the read-back caught it (469 of 470). Read back every placed tag against the table before reporting `[VERIFIED BRIN 2026-12-18]`.

### B5b. Check against the drawing, then repair `[VERIFIED BRIN 2026-12-18]`
A wall table that was read is never trusted as read (user rule 2026-12-18, after gaps and crossed corners in the BRIN model). `scripts/wall_check.py` (`--selftest`) checks the table, or the walls exported from the model, against the **wall ink** of the sheet: a north-up picture in model millimetres where drawn wall is white (vector set: the wall hatch or fill; scan: the wall bands), with `ink.json` (left edge, top edge, mm per pixel). Run it on the table **before placing** and on the exported walls after.
1. **`ends`: the drawing decides every wall end, never a fixed distance** (user rule: "what if it really stops half a metre short?").
   - Ink continues past the end → the wall is extended as far as the ink goes.
   - The end lies in or at another wall → it ends on that wall's **centre line**. At a corner both walls end in the same point, at a T the joining wall ends on the through wall's centre line: Revit then joins them itself. Ends worked out one by one overlap or cross (BRIN picture 3).
   - The end runs past the other wall and nothing is drawn beyond → trimmed back to the centre line.
   - A gap smaller than one wall thickness → closed (reading noise).
   - Ink stops and nothing is drawn up to the next wall → **free end, confirmed on the drawing**, kept.
   - In between → `unclear`: look at a close-up one by one (`crop_picture`); what stays undecided goes to the user.
   - A column does not stop a wall: walls meet inside it; a wall that meets nothing there ends at the column face. Two walls on one line facing each other across a drawn stretch: the longer takes it (no walls lying over each other).
2. **`coverage`: gate per level.** Share of drawn wall with a model wall on it, and `gaps.csv`: every stretch of 200 mm or more with none (missed walls). Also listed: walls with little drawing under them, and walls **drawn thicker or thinner than their type** (a type or layer reading to confirm, not a gap).
3. **`corners`:** ends joined / free / wrong (short of or past a centre line), walls lying over each other. After placing, also read `LocationCurve.get_ElementsAtJoin` per end in Revit.
4. Repair in the model by setting `LocationCurve.Curve` per tag (same direction as before, so layered walls keep their side); 172 walls in two calls, 0 new warnings.
- BRIN A-016 (333 walls): wrong ends 378 → 17, joined ends 152 → 541, 4 unclear; coverage 98.6 % → 98.9 %, 53 gaps (31 m) left to model; 160 walls drawn thicker/thinner than their type (panel walls are drawn about 75 wide against "T=50" in the legend; many layered walls about 300 against 225): **open, ask**. The 17 wrong ends left all sit on those thicker walls.
- `[LIMIT]` Thresholds (ink half the wall width, 100 mm ink breaks, 60 mm junction slack) are from one vector sheet. The ink picture for BRIN was made by a session script from the hatch strokes; making it is not yet a tool. Not run on a scan.
- Still by rule, not yet tools `[THEORY]`: hosted inserts inside wall length, room loops closed, top constraints from sections.

### B6. Verification
Counts and lengths per type vs plan; thickness per type; base/top z vs section; join and enclosure audit at zero or an accepted list.

## Field notes and failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| API "hangs" while deleting walls | Modal "Can't keep elements joined" | Disallow joins + unjoin first | [IMPORTED KPwBI-ARS] |
| Modal overlap dialog | New wall 1–4 mm into an existing one | Snap to the exact face | [IMPORTED KPwBI-ARS] |
| Inserts disappear | Host wall deleted | Capture insert data, re-place after | [IMPORTED KPwBI-ARS] |

## Related
`building-logic.md`, `types-and-materials.md`, `openings-placement.md`, `floors.md`, `facade.md`, `envelope.md`.
