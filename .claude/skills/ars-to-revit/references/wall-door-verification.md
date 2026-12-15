# Wall and door verification — measure the sheet, diff both ways, read zoomed tiles (OST_Walls, OST_Doors)

> Legend: `[VERIFIED src]` `[VERIFIED RSUD-ARS <date>]` `[EXPERIMENTAL RSUD]` `[IMPORTED KPwBI-ARS]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-15 (gate W0 and the BRIN lessons added; field report `assets/field-reports/2026-12-15-brin-lab-ars-walls.md`) · Source: RSUD Cakung Lantai 1 interior pass (2026-12-10 / 12-14, field report `assets/field-reports/2026-12-14-rsud-cakung-ars-walls-doors.md`). The loop is `[VERIFIED RSUD-ARS 2026-12-14]` (run by the modelling agent, one floor of one project); every number is `[EXPERIMENTAL RSUD]`: a default to check on the first tile, never a rule that overrides the drawing.
> Tool: `scripts/wall_door_check.py` `[VERIFIED 2026-12-14]` on the real RSUD sheet and exports, no Revit (§8). Revit side: `scripts/revit/export_level.cs`, `door_convention.cs` `[THEORY]`, not run.

## 1. Scope and why
The **mandatory loop for interior walls and doors of a level**, for a new level and for checking an existing one. Types come first (`walls.md` A, `openings-families.md`); placement mechanics stay in `walls.md` B and `openings-placement.md`.

Why it exists: the first RSUD wall pass was read at overview scale and never checked back. The user superimposed the plan and found it "very far from as drawn". The second pass, with this loop, found on one floor (102 × 76 m, 334 walls, 13 doors before): 159 interior doors missing (201 tags on the sheet), 72 drawn walls not modelled, 17 wall ends stopping at a door jamb, 3 walls with nothing drawn, 3 walls 1.4–1.7 m too long, 4 walls through open passages, 2 duplicate walls, and a room, a floor and 5 floor strips built on a wrong wall. 47 minutes of logged agent time.

Two facts to keep:
- **A forward check alone can pass while the model holds invented walls.** The reverse diff found errors nobody had asked about.
- **Wrong walls propagate** into rooms, floors and hosted doors (step 7).

## 2. Resolution: what an image can and cannot show
| View | mm per pixel | a 126 mm wall | a 900 mm door gap |
|---|---|---|---|
| Whole floor, 1800 px wide | ~57 | 2 px | 16 px, hidden under the line weight |
| Review tile, 26 × 26 m | 10–15 | 9 px | 64 px |
| Decision tile, 5 × 5 m | ~11 | 12 px | 85 px |
| Detail tile, 2.5 × 4 m | 3–5 | 35 px | 250 px |

1. **Never accept or reject a wall or door from an image coarser than 15 mm/px.** Review at 10–15 mm/px, detail at 3–5 mm/px where the line weight hides the geometry. `tile` refuses coarser images unless `--overview`, and stamps those "ORIENTATION ONLY".
2. **Line weight lies.** The RSUD wall pen (0.72 pt) prints about 100 mm wide: a 12 mm glass line, a counter edge and a 126 mm wall are the same black band. Only the vectors separate them (a pair of lines a wall thickness apart, or one line). One "400 mm triple wall" was one wall plus two invented duplicates.
3. **Every tile carries its own mm ruler and the model drawn translucently on top**, coloured by wall kind, doors as a bar with a hinge-and-swing tick. Comparing from memory is how the first pass went wrong.
4. **Never read a coordinate off the ruler.** Positions were misread by about 1 m from small labels. The tile answers yes or no on a numbered candidate; every coordinate comes from the data files.
5. **One extent per image.** No montage of tiles with different scales.
6. **Reading tiles is the work, not narration.** About 35 images were read for one floor and that was the productive part; "short reports" (SKILL.md §4) does not cut them.

## 3. The loop
Files live in the project log folder (`_log\exports\`). `MODEL` is the export of step 2, `sheet.json` the extract of step 1. Run `python scripts/wall_door_check.py -h` for every option.

**Step 0 — Baseline (gate W1).** Before touching anything: walls by kind, doors by type, warnings by text, and the **tag count on the door plan** (`baseline MODEL --tags tags.txt`). On RSUD 201 tags against 13 doors showed the gap in one query. Record it in the project log.

**Step 1 — Calibrate and extract each sheet.** `pdf_calibrate.py bubbles … --save cal.json`, then `check` (`drawing-interpretation.md` §4; RSUD closed within 4 mm on the far grid). Sibling sheets (floor plan, door plan) may share a calibration: check it on a tile, do not assume. Then `extract PDF PAGE --cal cal.json --out sheet.json --box <plan area>`: line segments, white masks, arcs, tag circles, pen weights. `--box` keeps the title block and legends out.

**Step 2 — Export the level.** `scripts/revit/export_level.cs` (read-only): one line per wall (id, ends, width, kind, mark, inserts) and per door (point, type, mark, host, facing, hand, width), plan mm. It reads `document.Title` first, guards every element (curtain-wall doors have a null `Location`; five crashed the first RSUD export) and needs a **new file name for every export** (step 6).

**Step 2b — Table check before placing (gate W0)** `[VERIFIED 2026-12-15]` (BRIN). New walls are first a table (`walls.md` B2), in the export row format. `extract … --column-rgb <colour of the column symbols>` (repeatable), then `tablecheck sheet.json TABLE --columns MODEL --out tablecheck.txt`:
1. **COLUMN**: a row shorter than 900 mm with 60 % or more inside a column box + 130 mm. Column boxes come from the structure (the `C` rows of the export) **and** from the symbols drawn on the sheet; the two counts are printed (BRIN: 105 + 232; steel columns drawn on the architectural sheet were not in the structure link's column list).
2. **UNDRAWN**: outside column boxes and opening masks, less than half of the row has a drawn line within half width + 75 mm.
3. **SAMEKIND**: two rows of the same kind, parallel, closer than 120 mm, overlapping more than 150 mm: one wall detected twice, or two layers of a build-up given one type.
4. **GAP**: a stretch ≥ 350 mm with no drawn line and no opening mask. Kept only when a door or window is drawn in it (on sheets that draw doors as symbols without a white mask, as BRIN does, every door shows up here: read each on a tile).

The command fails until COLUMN, UNDRAWN and SAMEKIND are empty. It applies to **any** table, also one made by a project script: on BRIN the walls were detected by scripts written in the session, the skill's checks were run only afterwards, and their hits were explained away from 5–8 mm/px tiles ("thin drawn line pairs", "panels each side of a grid line"). Both readings were wrong.

**Step 3 — Forward diff: drawn but not modelled.** `forward sheet.json MODEL --out cand.txt`: parallel lines 95–165 mm apart overlapping more than 250 mm, collinear runs merged, minus what model walls cover (lateral tolerance half width + 40 mm; 330 mm for exterior and concrete walls, which are often modelled on one face).
- **Most candidates are not walls**: beds, counters, escalator treads, stair strings, equipment, column casings, lettering. RSUD: 297 candidates, 82 walls (this tool lists 555 on the same sheet; same walls, more noise). Pen weight does not separate them (tested).
- **Number every candidate on review tiles** (`tile … --cand cand.txt --grid 26000`) and accept by eye, using §5.
- **Record the accepted ones by coordinates**, never by a number read off the image: a spec file of `H|c|from|to` lines, then `accept cand.txt --spec specs.txt --out acc.txt`, which prints the matches and the specs that matched nothing.

**Step 4 — Openings and doors.** The largest gain on RSUD.
- **Door openings are drawn as white filled masks over the wall**: short side 80–320 mm, long side jamb to jamb. `openings sheet.json --out open.txt` gives exact spans without interpreting arcs. Compare the count with the tag count.
- **Tags**: small circles of one size. OCR failed on 127 of 201 because the lettering is vector outlines in a heavy pen. `tags sheet.json --out tags.txt --sheet tags.png` redraws the strokes inside each circle thin on a numbered contact sheet; read it and type the codes into `tags.txt`.
- **Match and check the match**: `match open.txt tags.txt --schedule sched.csv --out match.txt`. Nearest distance alone put a single fire door on a 1.6 m double opening: the match also weighs opening width against schedule width, and lists matches farther than 1.5 m, tags without an opening and openings without a tag.
- **Walls run through openings.** `actions MODEL --acc acc.txt --open match.txt --out actions.txt`: for every opening not covered by one wall, bridge collinear neighbours by extending one wall end to the next; create a new piece only when nothing collinear exists (tagged LOW). **The parallel-duplicate pre-check runs on this plan before anything is created**: a new wall within 260 mm of an existing one is dropped and listed (4 duplicates were created on RSUD beside walls modelled on the other face).
- **Door plan**: `doors sheet.json MODEL match.txt --schedule sched.csv --tags tags.txt --out doors.txt` after the walls are bridged and re-exported. Per door: host wall, swing side and hinge jamb from the arc (the arc point farthest from the wall line is the leaf tip: its side is the swing side, the nearer jamb is the hinge; thin arcs are Bezier curves, heavy ones polylines, both are read), schedule width, LOW reasons. It **lists everything it will not place, with the reason**, and prints **one question** when the schedule width does not fit the drawn opening (RSUD: P18 2000 against 1630; 19 "insert conflicts with joined wall" warnings came from placing those silently).
- Checks before placing: host length ≥ door width + 2 × 100 mm (a door wider than its short host wall is silently absent after commit); the family's facing/hand convention from one pilot (`openings-placement.md` B4).
- **Sliding and vendor doors often have no mask and no arc.** They stay on the not-placed list until found another way (a wall gap with a leaf rectangle beside it, exposed by the reverse diff).

**Step 5 — Reverse diff: modelled but not drawn (mandatory).** `reverse sheet.json MODEL --open match.txt --out reverse.txt`:
1. **Unsupported stretch**: parts of an interior wall ≥ 350 mm with no drawn line within half width + 75 mm and no opening mask. Each hit is an undrawn wall, a wall too long, a wall through an open passage, or a door not yet placed. All four are worth knowing.
2. **Face coverage**: both faces under 50 % on a drawn line (within 50 mm) = off its line or invented. RSUD: 2 of 278; the rest is evidence that they sit on drawn lines.
3. **Parallel duplicates**: same direction, closer than 260 mm, overlapping more than 250 mm.

Read a **decision tile for every hit** and measure the true drawn wall end from the vectors before cutting. **A hit is explained only by something visible on that tile** (a door leaf, a window, a drawn line pair): "probably a thin partition" is not an explanation. On the tile the drawn wall is the wide band of the sheet; a model wall with no band under it is not drawn, however plausible it looks (BRIN: 3 such hits were waved through and were the walls the user then circled). The output names the wall kinds it did **not** test.

**Step 6 — Apply in small, verified batches.** Pilot one element, verify in a **separate** call, then batches of about 30. After each batch: count by mark, every door in `FindInserts`, warnings by text. Then **re-export under a new file name, re-run both diffs, re-read the same tiles.** The pass is done when the tiles match, not when the script returns.

**Step 7 — Dependent sweep.** For every wall deleted, shortened or split: rooms on both sides, floor coverage under the old footprint (test on floor top faces, not bounding boxes; `floors.md` F7), hosted inserts (a door on the cut-off part is removed and re-hosted), room separation across new openings. Read an element's Comments provenance before changing any property (a filler floor was nearly retyped "to match the corridor" over a finish that came from the legend).

## 4. Gates
| Gate | When | Pass |
|---|---|---|
| **W1** | before modelling or correcting a level | baseline counts and the tag count recorded |
| **W0** | before placing any new wall | `tablecheck` passes on the table: no COLUMN, UNDRAWN or SAMEKIND row; every GAP has a drawn opening |
| **W2** | after modelling | forward diff: no accepted candidate left; reverse diff: no unexplained hit; every remaining hit listed with its reason |
| **W3** | doors | placed + listed as not placed = tags on the sheet (`doors` prints the balance); every door in `FindInserts` |
| **W4** | visual | the full set of review tiles at ≤ 15 mm/px read **after the last change**, plus a decision tile for every corrected element. **At ≤ 5 mm/px for the whole level (`--mmpx 5 --grid 8000`) when the sheet draws layered walls or cased columns**, or when the pen prints wider than the thinnest wall (BRIN: 50 mm panels under a 60 mm pen). `tile --grid` writes `<out>_tiles.txt`: one line per tile, filled in while reading; an empty line = W4 open |

**A level with W0, W2, W3 or W4 open is reported as "partly done", with the list**, and never as "pass" for a part that was only sampled (BRIN: the report said "pass" on duplicates that had not been read on a tile). Every report carries the "not as drawn / not modelled" list with a reason per item (SKILL.md §7): on RSUD the user twice had to discover gaps that a list would have declared.

## 5. What is drawn, and what it probably is
Evidence first; the type always from the wall-type plan, schedule or spec, and **ask** when the reading changes the build (SKILL.md rule 5).

| Drawn as | Likely element | Action |
|---|---|---|
| Two heavy lines 95–165 mm apart | Masonry or panel wall | Model; type from the wall-type plan or spec |
| Two or three hatched bands side by side, each with its own hatch | A build-up: e.g. brick + insulation + panel (BRIN A-016) | One row per band, type from the hatch under that row against the legend, at 3–5 mm/px |
| Square outline around a column symbol (H section or filled square), often with rounded corners | Column casing | Not a wall. Mask it; ask whether casings are modelled |
| Black boxes, a machine outline or lockers standing in the line of a wall | Equipment that takes the place of the wall | The wall ends at the drawn stub on each side |
| One heavy line closing a room, with tagged doors in it | Thin partition or frame set (RSUD PJ1 = door + window in one frame) | Read the schedule sheet for the tag before modelling |
| One heavy line, short, in a toilet, with small heavy arcs | Cubicle (RSUD: 12 mm glass, found in the spec table, RKS and BoQ) | Own thin wall type, not room bounding |
| Heavy outline with fixtures, no door, free-standing or attached at one end | Counter, bed, trough | Not a wall |
| Wall-coloured gap with a rectangle beside it, no arc | Sliding door | Place from the gap; leaf side from the rectangle |
| Crossed box inside a wall | Pass box or service window | Not a door; list for the windows package |
| White mask over a wall | Door opening, jamb to jamb | Exact span of the door |

- **Single-line partitions are invisible to the pair detector** `[LIMIT]`: find them on the tiles (a line that closes a room) and look up the type.
- **A wall modelled on one face of a thick drawn wall**: write that in its Comments and in the project log, so a later forward diff does not create the other face as a new wall (`walls.md` B5b).
- Walls at an angle and arc walls are not diffed `[LIMIT]`: check them on tiles.

## 6. Field notes and failure cases `[VERIFIED RSUD-ARS 2026-12-14]`
| Symptom | Cause | Fix |
|---|---|---|
| Half the door hinges wrong | Hinge taken as the bbox corner at distance r from both arc ends: two corners satisfy that | Use the leaf tip (farthest arc point); or also require ≥ 0.9 r from the intermediate points |
| A segment 28 m away swallowed two walls | Collinear merge tested `next.start − prev.end < 200` with no lower bound, sorted across lines | Overlap or `0 ≤ gap < tol`, sorted within one line (`merge_runs`) |
| Wrong candidates selected | Ids read from 13 px labels | Select by coordinate window; print matches and unmatched specs (`accept`) |
| 19 "insert conflicts with joined wall" | Schedule width wider than the drawn opening | Detect before placing; one question with counts (`doors`) |
| New wall 120–210 mm beside an existing one | Existing wall modelled on the other face | Duplicate pre-check on the plan of actions (`actions`) |
| Door absent after commit, script said OK | Door wider than its short host wall | Host length ≥ width + 2 × 100 mm (`doors`) |
| Partition not found | Drawn as one line | §5; separate look on the tiles |
| 357 short walls around columns, 8 walls with nothing drawn, 39 layers with the wrong type (BRIN, 927 walls) | Project script detected line pairs without masking columns; no check before placing; hits explained from coarse tiles | Gate W0 (`tablecheck`); W4 at ≤ 5 mm/px on such sheets |
| PyMuPDF extract holds a third of the lines of a sheet | Page stored with /Rotate: vectors came in the stored orientation | Fixed in `pdfio.py` 2026-12-15; compare segment counts of both libraries when in doubt |
| Finish from the legend nearly overwritten | Property changed without reading Comments | Read provenance first (step 7) |
| Call times out, later calls too | A modal dialog is open; the timed-out transaction usually committed | Never resend; wait, verify by mark in a new call, ask the user to read the dialog (`revit-bridge.md` §4) |
| Reply after a timeout is the previous call's result | Out-of-step replies | Compare the reply with what the call should return (`revit-bridge.md` §4) |
| Export or document silently stale | The bridge re-sends the first content of a staged path it has seen | New file name for every export and commit (`revit-bridge.md` §9) |

## 7. Acceptance test (not yet run end to end) `[OPEN]`
Run the skill on RSUD Cakung Lantai 1 from the 2026-11-30 model state, without the user pointing: interior doors placed ≥ 150 with a not-placed list that makes 201; the 10 reverse-diff corrections (3 undrawn, 3 over-long, 4 through passages) and the 2 duplicates found; no new parallel duplicate created; the report holds the open list and the plan-against-schedule width question.

## 8. What the tool was checked on `[VERIFIED 2026-12-14]`
- `--selftest`: synthetic sheet and model with planted faults (wall stopping at a jamb, invented wall, over-long wall, duplicate, counter, sliding door without mask), on pdfplumber and PyMuPDF.
- Real RSUD door plan (AR-2401 page 1) and the session's exports: 201 tag circles and 176 openings on both PDF libraries (the session counted 199 masks before merging triangle halves and repeats); all 201 tags readable on the contact sheet; 158 tags matched; door plan 136 to place + 65 listed = 201 (session: 159 placed, about 40 open); P18 2000 against 1630 reported; reverse diff on the 12-10 export: 2 of 282 walls failing face coverage, and 6 parallel pairs = the 2 old duplicates + the 4 the session's forward pass created.
- 2026-12-15, BRIN Laboratorium A-016 (1:250, /Rotate 270, 927 placed walls): `tablecheck` on the export before the clean-up flags 359 COLUMN, 5 UNDRAWN, 43 SAMEKIND = 363 of the 365 walls deleted by hand and 39 of 39 retyped; same result on pdfplumber and PyMuPDF after the rotation fix. On the cleaned export (563 walls): 3 COLUMN, 2 UNDRAWN, 8 GAP left to read. `--selftest` now plants a cased steel column, a same-kind pair and a bridged gap. `export_level.cs` ran for the first time (walls and columns; no doors in that model).
- Not checked: `actions` output applied in Revit; `export_level.cs` and `door_convention.cs`; any second project (thresholds, mask colour and tag size are RSUD's).

## Related
`walls.md`, `openings-placement.md`, `drawing-interpretation.md` §4, `model-validation.md` #23–27, `floors.md` F7, `revit-bridge.md`, `workflows/quality-control-workflow.md`.
