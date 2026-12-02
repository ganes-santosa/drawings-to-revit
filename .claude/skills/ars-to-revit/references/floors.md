# Floors — architectural / finish floors inside wall boundaries (OST_Floors)

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 · Stage B rewritten "coverage first" from the RSUD Cakung ARS field report (`assets/field-reports/2026-12-02-rsud-cakung-ars-floors-envelope.md`): `[VERIFIED RSUD-ARS 2026-12-02]` = run on RSUD Lt1 by the modelling agent, one level of one project, not re-run here. `floor_zones.py` reproduces the RSUD Lt1 result from its files (138 floors, 4,010 m²) and passes `--selftest`.
> Order of work: `workflows/element-modeling-workflow.md`. Boundaries and heights: `building-logic.md`. Types: `types-and-materials.md`.

## 1. Scope
Architectural floors: finish build-ups (SFL → FFL) per room/zone, **zones** (how open areas are split into finishes: F4; rooms as Revit Room elements and room schedules stay parked), and slabs when the project has no STR model and the user asks for them. Structural slabs normally come from the STR skill/link; the STR slab lessons (outline cleaning, edge = edge-beam face) live there.

**Decide once per project (ask, record):** (a) finish floors only on top of the STR slabs, (b) one combined floor per level, or (c) floors from STR copied in. `[OPEN]`

---

## A. Types
### A1. Where
**Finish floor plans** (`FINISHING LANTAI`, KPwBI A-4001..4007, `find_schedules.py --element finishes` `[VERIFIED 2026-11-24]`), finish schedule/legend codes (GR01, HT…), details for build-up (screed + tile thickness), sections for SFL/FFL.
### A2. Extract
finish code · material · finish thickness · screed thickness · total (= FFL − SFL) · rooms/zones · source.
### A3. Catalog
One type per finish build-up; name `<code> - <material> <total>mm`. Total thickness must equal FFL − SFL for that zone, else conflict.
### A4–A5. Make the types
Duplicate a FloorType, set compound layers (`types-and-materials.md` §3) `[THEORY]`.
### A6. Gate
Thickness and material read back; every finish code on the plans resolves to a type.

---

## B. Placement — coverage first
**Design rule `[VERIFIED RSUD-ARS 2026-12-02]`: the structural slab decides *coverage*; rooms, tags and hatches only decide *which finish* goes where. Coverage is a gate; finish identity is a confidence level.**
Why: on RSUD floors were found missing four times. Floors derived from rooms miss every unenclosed area (open halls, corridors, the exterior apron); "no legend number → no floor" is right for finish identity and wrong for coverage; rooms with several numbers were skipped; nothing measured "% of slab covered" (Lt1 had 2,154 of about 6,200 m² and no check reported it); walls were incomplete so rooms merged; the addendum's tags were not read; a "delete and rebuild better" pass removed coverage nobody compared. Run on one level of one project: numbers below are `[EXPERIMENTAL RSUD-ARS]` defaults.

```
F0 decide once → F1 sources → F2 coverage target → F3 remainder → F4 zoning (blades, leak tracing) → F5 labels → F6 build → F7 coverage gate → F8 re-cut
```

### F0. Decide once per project (ask, record in the project log)
- **Coverage target:** STR slab top faces (default when an STR model exists) or wall-bounded rooms only. Either way the remainder method (F3, F7) is the safety net. Whether floors are later regenerated from Revit rooms once the walls are complete (cleaner ownership, schedules by room) is the project's choice `[OPEN]`.
- **Floor vs wall:** the floor stops at wall faces (default) or runs under walls (`building-logic.md` rule 6).
- **Columns:** do they cut floors? (RSUD user rule: no; ask again per project.)
- **Untagged-zone policy:** build with the documented default and tag `LOW CONFIDENCE` (RSUD user's final position), or leave out and list.
- **Exterior slab** (apron, terrace, loading dock): in scope or not.
- **Minimum piece:** 0.3 m² used on RSUD; smaller pieces are listed, not built.

### F1. Sources
- **Read the latest revision of the floor pattern plan first** and diff its tags against the previous one (`floor_zones.py tags … --old-tags`). RSUD: the addendum sheet had 124 tags against 107 and a new legend item (andesit, for the apron): the old sheet had no exterior tags at all, which is why the apron looked "not drawn".
- **Tags are real text on these sheets:** 1–2 digit words with small glyphs inside the plan frame; grid bubbles and the legend table are about twice as high. `python ${CLAUDE_SKILL_DIR}/scripts/floor_zones.py tags FILE PAGE --cal cal.json --hist --out tags.txt` (plan mm). The two PDF libraries report different glyph heights for the same text: use the automatic cut and check it with `--hist`.
- **Calibrate the sheet** (`drawing-interpretation.md` §4): bubbles + self-check. RSUD used grid lines on AR.2201 (141.18 mm/pt) and the far row closed within 74 mm: enough to put a tag in a zone, not to place a wall. A scale note can be wrong (a sheet labelled 1:100 was drawn 1:400).
- **A legend item with no spec clause** still gets a type: build-up `ASSUMED`, `LOW CONFIDENCE`, question logged.
- Thickness = FFL − slab top, so one type per finish **per thickness** (`… - Tebal 50`, `… - Tebal 100`).

### F2. Coverage target
Every STR floor whose top is at this level's slab level (RSUD: level − 50 for main slabs, − 100 for sunk wet-room slabs): its top-face loops (`HostObjectUtils.GetTopFaces` + `GetEdgesAsCurveLoops`). Works across open documents (`Application.Documents`): the STR file only has to be open, no link needed. STR slab joints stay joints: floors stop on both sides (RSUD: 100 mm joint between grids 9 and 10).

### F3. Remainder by solid Boolean in Revit (no model change)
`remainder = slab top face − existing floors − wall footprints`, with thin prisms. Script: `scripts/revit/floor_remainder.cs` (parameters: level name, slab-top window, STR title, conversion, Mark prefix to skip, blades file, output file).
- Slab prism: top-face loops at `top − 20 mm`, extruded 20 mm up. Cutters span the whole slab-top window so they pass through every prism.
- Cutters: existing floors of the level (their own top-face loops); straight walls as **synthetic rectangles** = location line × width (curtain walls 50 mm); arc walls as their own solid moved down.
- **Synthetic rectangles on purpose:** real wall solids carry the door cuts and floors leak through every doorway as slivers.
- **Corner notch:** extend a wall end by half the width only when that end is within 200 mm of another wall's location line (fills the corner without growing free ends).
- `ExecuteBooleanOperation(R, c, Difference)` per cutter with try/catch; cutters whose bounding box misses the slab are skipped; `SolidUtils.SplitVolumes`; every planar face with normal Z > 0.99 is one uncovered region, written with exact loops (lines and arcs, feet).
- Speed on RSUD Lt1: 36 slabs × 398 cutters = 2.5 s. 4 cutters threw: their positions are logged (`#FAIL x y`); the floor then runs under those walls: **report it**.
- Floors this method built are left out of the cutters by Mark prefix, so the level can be re-cut (F8).
- Result on RSUD Lt1: 150 regions, 4,015 m²; two regions of 2,222 and 849 m² held several legend numbers.

### F4. Zoning: split regions that carry more than one finish (the rooms-and-zones part)
Splits are thin **blade** cutters (10 mm wide) added to the same Boolean, so outlines stay exact and neighbours never overlap. `floor_zones.py regions` lists every region with the tags inside it.

Blade sources, in order of trust:
1. **Wall-end extensions** (`floor_zones.py blades`, needs `scripts/revit/floor_walls_export.cs`): from each free wall end, a ray along the wall axis to the next wall or region edge within 4.2 m (47 on Lt1).
2. **Hatch-class edges** on the pattern plan (`floor_zones.py hatch`; 46 on Lt1). **The hatch decides only where a boundary runs; the finish comes from the tag** (user rule). All 45° segments are drawn into a 50 mm raster, blurred, thresholded (print the density near each code's tags and pick the threshold: vinyl read 0.20–0.22, tile 0.00 on RSUD), closed and opened with a 1 m element; boundary runs ≥ 0.6 m become blades, snapped to the most common hatch-line end point. Tuned on one hatch pair (diagonal vs none): other pairs (speckle, planks) were cut by hand.
3. **By hand** from a high-resolution crop (`scripts/plan_crop.py`, ruler labels centred on the ticks; 13 on Lt1): walls drawn but not modelled. Manual blades go in a file of `x0 y0 x1 y1`.

Rules that `floor_zones.py fix` applies to every blade (each one is a failure met on RSUD):
| Failure | Rule |
|---|---|
| **Blur spill:** the hatch mask spreads about 300 mm across thin walls and makes blades that hug walls | keep a hatch blade only where points 500 mm either side are in the *same* region and differ in hatch class |
| **Slot beside a wall face:** a blade 37 mm off a wall face left a 32 mm channel that joined two zones | a blade within 150 mm of a parallel wall face goes onto that face |
| **Short ends:** a blade that stopped 30 mm before a wall leaked | both ends run on until they leave the region, plus 60 mm (never into the room behind a thin wall) |
| **Tag on a wall line:** point-in-region fails | fall back to the nearest region within 300 mm |
| **A 50 mm raster cannot see a 10 mm blade** | check leaks on the true polygons at 20 mm cells or finer |
| Kill / replace lists matched too loosely (120 mm deleted the replacement blade) | match within 30 mm |
| Overrides keyed by region index broke on every run | key overrides by a **point** in plan mm |

**Leak tracing** (`floor_zones.py leak`): a region that still holds two different numbers is rasterised and eroded cell by cell until the minority tag is cut off from the others; the cells that closed last are the slot. On RSUD the session's tracer named the exact gap every time (40–100 mm slots at blade or wall ends); seven Boolean runs were needed to reach zero conflicts, with the rules above it should be two. An opening wider than 1.2 m is reported as a missing boundary, not a leak.

Loop: `floor_remainder.cs` with the blades file → `regions` → `leak` on conflicts → add or fix blades → again, until no region holds two numbers.

### F5. Labelling hierarchy (the basis goes into Comments)
| Basis | Rule | Confidence |
|---|---|---|
| tag | exactly one legend number inside the zone | as drawn |
| sunk slab | no tag, slab top lower than the level slab → wet-room finish | LOW |
| neighbour | no tag → the zone across a blade with the same hatch class | LOW |
| hatch | no tag, hatch drawn → the hatched finish | LOW |
| default | no tag, enclosed → the spec default for rooms (per project, in the config) | LOW |
| position | no tag, assigned by a point override (e.g. outside the envelope → exterior finish) | LOW |

`floor_zones.py label --config <level>.json` applies this (finish names, type names, default, hatched finish and sunk rule are **per project in the config**, never in the script) and prints **m² per basis: always report it, it is the honest size of the guess** (RSUD Lt1: 3,292 m² by tag, 718 m² without: default 292, position 223, neighbour 137, hatch 37, sunk 28). **Coverage and identity are separate** (SKILL.md §3): an area with unknown finish is modelled with the documented default and tagged LOW, not left out, when the project chose that policy in F0.
Log, never resolve silently: a tag that disagrees with the hatch (Lt1: a corridor tagged 1, drawn with the lobby's marble grid); a code missing from the config (a new legend item).

### F6. Build from the exact outlines
- `label --build` writes one build file per level: `F|mark|type name|comment` (comment last, it contains `|`), then `LOOP` and curve lines. Segments under 1.2 mm are dropped and each curve is re-chained to the next start.
- `scripts/revit/floor_build_from_file.cs`: `Floor.Create(doc, IList<CurveLoop>, typeId, levelId)` at level elevation, `FLOOR_HEIGHTABOVELEVEL_PARAM = 0`, Mark, Comments, non-structural. True arcs survive (`Arc.Create(p, q, mid)`).
- **Pilot one, check it in a later call, then ≤ 30 per call.** 70 per call exceeded the bridge timeout but completed, and the reply to the *next* call was that call's result. Existing Marks are skipped; count afterwards in a separate call and **read one Comments value back** (RSUD: the split on `|` kept only the first part of each comment and the basis was lost; fixed in the script).
- RSUD Lt1: 138 of 138 created, no overlap warnings; 20 "line in sketch slightly off axis" warnings on 15 floors, from STR slab edges a fraction of a degree off axis. Accept and report, or snap edges within 0.2° of an axis before building `[THEORY]`.
- Check `document.Title` at the start of every task, even inside one chat (`revit-bridge.md` §3): on RSUD a comment repair ran against the wrong active document and changed nothing.

### F7. Gate: coverage per level (mandatory, every time floors are touched)
Run `floor_remainder.cs` in **audit mode** (`SKIP = ""`, no blades: every floor cuts), then `python scripts/floor_zones.py coverage <regions> --off … [--accepted accepted.txt]`:

| Level | STR slab m² | Floor m² | Walls m² | Uncovered m² | Uncovered regions ≥ 1 m² | Covered % |

**Pass = no uncovered region ≥ 1 m², or each one is on the accepted list** (voids, shafts, "drawn empty": a point and a reason per line). The same table goes into the report and onto the project's status board: "in progress" without a coverage number is not a status. The audit uses the same Boolean as the method, so it cannot drift from it; the audit mode itself is `[THEORY]` until run (RSUD ran the method on Lt1, not yet the audit on Lt2–Lt6).

### F8. Dependencies and re-cut
- **Walls first, and complete:** check the walls against the finish plan before floors (`building-logic.md` §6). A new or moved wall invalidates the open-zone floors it crosses.
- Keep the blades file, tags file, config and build file in `<log>\exports\` so the level can be re-cut.
- **Before any "delete and rebuild by a better method": record m² per level, rebuild, compare.** A drop needs the user's agreement (`model-validation.md` #22). RSUD: 899 floors / 26,300 m² were deleted and the stricter method restored 12,270 m².

### Other placement notes (kept)
- Outline = drawn polygon from vector lines, never raster tracing; no slivers or notches; every loop closed `[IMPORTED STR]`.
- To change an outline: delete and recreate (no hosted elements) `[IMPORTED KPwBI-ARS]`. **Never create temporary overlaps:** the modal "floors overlap" freezes the API `[IMPORTED KPwBI-ARS]`.
- Structural slab tops at SFL (FFL − 50) on KPwBI `[IMPORTED KPwBI-ARS]`.
- Sloped floor / ramp: KPwBI made a 15.3 % ramp and a bridge ramp +7800 → +6900 `[IMPORTED KPwBI-ARS]` (method not recorded: `SlabShapeEditor` or slope arrow `[THEORY]`).
- At facades the floor edge stops at the wall face; a slab edge beyond it showed as a grey band in niches `[IMPORTED KPwBI-ARS]`.
- One level per call `[IMPORTED STR]`. Area reads 0 until `doc.Regenerate()` `[IMPORTED STR]`.

### B6. Verification
The F7 gate; m² per labelling basis; m² before / after any rebuild; top z = FFL; no overlaps between floors of a level; no floor outside the slab or past an exterior wall face; one Comments value read back.

### Test plan on a scratch model (never the live project) `[OPEN]`
1. Synthetic level (one slab, six walls, one open hall with two tags): remainder area = slab − floors − walls within 0.1 m²; after F4–F6, 100 % coverage and two zones.
2. Corner notch: two walls meeting at centre lines leave no notch region.
3. Blade 30 mm short → `leak` reports the gap; after `fix` → two regions. (The Python half of 1 and 3 runs in `floor_zones.py --selftest`.)
4. Build 30 per call; the same call again builds 0.
5. Audit mode on a level that was just built: 0 uncovered regions ≥ 1 m².

## Field notes and failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| API "hangs" while rebuilding floors | Modal "floors overlap" | Order operations to avoid overlap | [IMPORTED KPwBI-ARS] |
| Grey band visible in facade niches | Slab edge beyond wall face | Recreate floor to the wall face | [IMPORTED KPwBI-ARS] |
| Copied STR slabs duplicated in ARS model | Copied, not linked | Audit duplicates; ask before deleting | [IMPORTED KPwBI-ARS] |
| Whole halls / corridors / apron without floor | Floors derived from rooms; areas not enclosed | Remainder method F2–F7 | [VERIFIED RSUD-ARS 2026-12-02] |
| Floor count looks fine, level mostly empty | No coverage metric | F7 gate | [VERIFIED RSUD-ARS 2026-12-02] |
| Two finishes in one floor | Zone not split | F4 blades, leak tracing | [VERIFIED RSUD-ARS 2026-12-02] |
| Thin strips of floor along walls | Hatch blur spill blades | Both-sides test | [VERIFIED RSUD-ARS 2026-12-02] |
| Zones still joined after a blade | 30–40 mm slot at a blade end or beside a wall face | Extend ends, snap to the wall face (`fix`) | [VERIFIED RSUD-ARS 2026-12-02] |
| Slivers in every doorway | Cutters used real wall solids with door cuts | Synthetic wall rectangles | [VERIFIED RSUD-ARS 2026-12-02] |
| Batch "timed out", next reply is wrong | Long call still running; late result | ≤ 30 floors per call, count in a later call | [VERIFIED RSUD-ARS 2026-12-02] |
| New finish code with no spec | Addendum added it | Type with assumed build-up, LOW, question | [VERIFIED RSUD-ARS 2026-12-02] |
| Comments lost their basis and LOW CONFIDENCE note | Build script split the line on every `|` | `Split(new[]{'|'}, 4)`; read one Comments back | [VERIFIED RSUD-ARS 2026-12-02] (bug), fix [THEORY] |
| Area dropped after a "better" rebuild | Delete-all restart, no before/after comparison | Record m² per level before; a drop needs agreement | [VERIFIED RSUD-ARS 2026-11-26] |
| Position misread by 1 m on a crop | Ruler label printed beside the tick | `plan_crop.py` (labels centred) | [VERIFIED RSUD-ARS 2026-12-02] |

## Related
`walls.md`, `envelope.md`, `ceilings.md`, `building-logic.md` rule 10, `model-validation.md` #20–22, `project-setup.md` §4 (FFL/SFL), `revit-bridge.md`.
