# Field report — RSUD Cakung ARS: interior walls and doors, Lantai 1 (sessions 2026-12-10 and 12-14)

> Source: improvement brief written 2026-12-14 by the architecture agent on Tender RSUD Cakung (another agent), handed over by the user. Kept as evidence, text unchanged below this header.
> Evidence level: `[VERIFIED RSUD-ARS 2026-12-14]` = run in Revit 2026 + `mcp-server-for-revit` on the RSUD Cakung ARS model by that agent, **one floor of one project**. Not re-run in Revit in this repo.
> **Integrated 2026-12-14:** §1–4 → `references/wall-door-verification.md` (route `wallcheck`), `walls.md` B, `openings-placement.md` B; §5 → the failure tables there, `troubleshooting.md`, shared `revit-bridge.md` §4, §9; §6.1 → gates W1–W4; §6.2 → `scripts/wall_door_check.py` (one tool with subcommands instead of eleven scripts; calibration stays in the shared `pdf_calibrate.py`), `scripts/revit/export_level.cs`, `door_convention.cs`; §6.3 → `SKILL.md` rule 14, §4, §6, §7, `model-validation.md` #23–27, workflows; §6.4 → `wall-door-verification.md` §5; §7 → kept as an open acceptance test (§7 there).
> Differences from the brief: the tool finds 176 openings where the session counted 199 masks (triangle halves and repeats merged) and 555 forward candidates where the session had 297 (more short pairs); swing and hinge come from the leaf tip, not from the arc's bbox corner; the working scripts (`l1_pass_scripts/`, 12 files) stay on the user's PC.

# Skill improvement brief: interior walls and doors (ars-to-revit)

From: the RSUD Cakung ARS chat, Lantai 1 interior pass, 2026-12-10 and 2026-12-14.
For: the development agent maintaining `ganes-santosa/drawings-to-revit` (skill `ars-to-revit`).
Working scripts from this pass: `context/exports/ars/l1_pass_scripts/` (12 Python files, 439 lines). They are one-off quality with hard-coded RSUD paths and calibration; treat them as reference implementations, not as shippable code.

## 1. The finding in one paragraph

The first wall pass on this model was built from overview-scale reading and never checked back against the sheet. The user superimposed the plan and found it "very far from as drawn". A second pass that (a) measured the drawing as vector data, (b) exported the model to the same coordinates, (c) diffed the two **in both directions**, and (d) **read zoomed overlay tiles before and after every change** found and fixed far more than the first pass had modelled wrong, in under an hour of logged agent time (47 min across six task blocks). The zoom is not a cosmetic step. It is what turns "looks about right" into a yes/no decision per wall end and per door. The skill should make that loop mandatory and ship the tools for it.

## 2. What the second pass found (Lantai 1, one floor, 102 x 76 m)

State before: 334 walls, 13 doors (exterior only), 0 interior doors.

| Class of error | Count | How it was found |
|---|---|---|
| Interior doors missing entirely | 159 placed so far (tags on sheet: 201) | Model query: door count per level vs tag count |
| Drawn walls not modelled | 72 added (toilet enclosures, short dividers, returns beside doors) | Forward diff: drawn wall pairs minus model walls |
| Wall stops at a door jamb (literal gap) | 13 wall ends + 4 later | Opening span not covered by one wall |
| Model wall with no drawn wall ("hallucination") | 3 deleted or cut back fully | Reverse diff: model wall minus drawn lines |
| Model wall too long past its drawn end | 3 cut back (1.4 to 1.7 m each) | Reverse diff |
| Model wall runs through an open passage (no door drawn) | 4 split | Reverse diff |
| Duplicate parallel walls beside the real one | 2 deleted | Parallel-pair scan (< 260 mm apart) |
| Rooms / floors that inherited a wrong wall | 1 room, 1 floor, 5 floor strips | Follow-up probe at every corrected wall |

Two things to note for the skill:

- **The reverse diff found errors nobody had asked about until the user spotted one by eye.** A forward-only check ("is everything drawn in the model?") can pass while the model still contains invented walls.
- **Wrong walls propagate.** A room, a filler floor and a floor-zone boundary had all been generated from an undrawn wall box. Any wall correction needs a dependent sweep (rooms, floors, hosted doors).

## 3. Why zooming in works (and the numbers to encode)

At overview scale the evidence is physically not in the image.

| View | mm per pixel | What a 126 mm wall is | What a 900 mm door gap is |
|---|---|---|---|
| Whole floor, 1800 px wide | ~57 | 2 px | 16 px, hidden under line weight |
| Review tile, 26 x 26 m at 1800 px | ~14 | 9 px | 64 px |
| Decision tile, 5 x 5 m at 470 px | ~11 | 12 px | 85 px |
| Detail tile, 2.5 x 4 m at 900 px | ~3 to 4 | 35 px | 250 px |

Rules that follow:

1. **Never accept or reject a wall from an image coarser than about 15 mm/px.** Use 10 to 15 mm/px for the systematic review, 3 to 5 mm/px where line weight hides the geometry.
2. **Line weight lies at overview scale.** On this sheet the wall pen is 0.72 pt, which is about 100 mm on paper scale. A single 12 mm glass cubicle line, a counter edge and a 126 mm wall all render as the same thick black band. Only the vector data (pair of lines 95 to 165 mm apart vs a single line) separates them. One detail tile showed what looked like a 400 mm triple wall; it was one 126 mm wall plus two invented duplicates.
3. **Every tile needs its own mm ruler and the model overlaid translucently.** Colour by wall kind, draw doors as a bar plus a hinge-and-swing tick. Without the overlay the reader compares from memory, which is how the first pass went wrong.
4. **Do not read coordinates off the ruler by eye.** I misread x by about 1 m on several walls from 13 px labels. Use the tile only to decide yes/no on a numbered candidate; take every coordinate from the data.
5. **Do not montage tiles with different extents into one image** unless each keeps its ruler; mixed scales caused one wasted render.

## 4. The loop that worked (proposed as the mandatory wall workflow)

### Step 0. Baseline numbers before touching anything
- Per level: wall count by type, door count, window count, warnings by text.
- Tag count on the door plan. Here 201 tags vs 13 doors made the gap obvious in one query.

### Step 1. Calibrate each sheet from its own grid, then reuse
Linear fit from two grid lines per axis; confirm on the far grid (closed within 4 mm here). Check whether sibling sheets (plan and door plan) share the calibration before assuming it.

### Step 2. Export the model to a flat text file in project mm
One line per wall: id, both ends, width, kind, mark, insert count. One line per door: id, point, type, mark, host, facing, hand, width.
- Guard every element: curtain-wall doors have a null `Location`, and five of them crashed the first export.
- Read `document.Title` first on every call.

### Step 3. Forward diff: drawn but not modelled
- Collect axis-aligned line segments; pair parallel lines 95 to 165 mm apart with overlap > 250 mm; merge collinear runs.
- Subtract model wall coverage (lateral tolerance: wall half-width + 40 mm; 330 mm for exterior and RC walls, which are often modelled on one face).
- Result here: 297 candidates, of which only 82 were walls. The rest were beds, counters, escalator treads, stair strings, equipment and column casings. **Pen weight does not separate them** (tested: same 0.72 pt for both). So:
- **Number every candidate on review tiles and accept by eye.** Record accepted candidates by coordinates, never by a label read off the image.

### Step 4. Openings and doors
This was the largest single gain, and it rests on one discovery worth generalising:

- **Door openings are drawn as white filled masks** over the wall (fill = white, short side 80 to 320 mm, long side = jamb to jamb). 199 masks vs 201 tags. This gives exact opening spans without interpreting arcs.
- **Tag circles** are small closed curves of fixed size. OCR (tesseract) failed on 127 of 201 because the tag text is vector glyphs with heavy pen weight. What worked: redraw each tag's glyph vectors thin into a contact sheet and read the sheet.
- **Match tags to openings**, then check the match: opening width vs schedule width. Greedy nearest-distance matching mis-assigned at least two (a P21 single fire door landed on a 1.6 m double opening). Add a width-plausibility term and flag matches with distance > 1.5 m.
- **Swing side and hinge** from the arcs: the arc point farthest from the wall line gives the swing side; its projection onto the wall gives the hinge jamb. Thin arcs are Bezier curves, heavy arcs are 17-point polylines; handle both.
- **Learn the family's convention from one pilot.** Place one door, read its plan symbolic geometry with `Options{View = planView}`, and record which way the leaf sits relative to `FacingOrientation` and `HandOrientation`. For the stock flush family: swing is on the facing side, hinge on the hand side. Then batch with `flipFacing` / `flipHand`.
- **Walls run through openings.** For every opening not covered by one wall: bridge collinear neighbours by extending one wall end to the other; only create a new piece when nothing collinear exists, and tag it.
- Sliding and vendor doors often have **no mask and no arc**. They need their own detection (leaf rectangle beside a wall gap) or an explicit "not placed, here is why" list. I placed a few from wall gaps exposed by the reverse diff.

### Step 5. Reverse diff: modelled but not drawn (new, must be mandatory)
Three cheap checks over the export:

1. **Unsupported stretch.** For each interior wall, intervals of its length with no drawn line within half-width + 75 mm and no opening mask. Report stretches >= 350 mm. Each hit is one of: undrawn wall, wall too long, wall through an open passage, or a door not yet placed. All four are worth knowing.
2. **Face coverage.** Share of each face with a drawn line within 50 mm. Both faces under 50 % means the wall is off its line or invented. Here only 2 of 278 failed, which is also useful evidence that the rest sit on drawn lines.
3. **Parallel duplicates.** Same-direction walls closer than 260 mm with more than 250 mm overlap.

Then read a decision tile for every hit and measure the true drawn wall end from the vectors before cutting.

### Step 6. Apply in small, verified batches
- Pilot one element, verify in a **separate** call, then batches of about 30.
- After each batch: count by mark, `FindInserts` contains every door, warnings by text.
- **Re-export, re-run both diffs, re-read the same tiles.** The pass is done when the tiles match, not when the script returns.

### Step 7. Dependent sweep
For every wall deleted, shortened or split: rooms at both sides, floor coverage under the old footprint (test on floor top faces, not bounding boxes), hosted inserts (a door on the cut-off part must be removed and re-hosted), room separation across new openings.

## 5. Bugs and traps from this pass (add to lessons-learned / troubleshooting)

| Trap | Effect | Fix |
|---|---|---|
| Arc hinge taken as the bbox corner at distance r from both arc ends | Two corners satisfy that; half the hinges were wrong | Also require >= 0.9 r from the intermediate control points |
| Collinear merge tested `next.start - prev.end < 200` without a lower bound | A segment 28 m away on the same line swallowed two walls (negative gap) | Require overlap or `0 <= gap < tol`, sort within one line only |
| Candidate ids read from 13 px labels | Wrong candidates selected | Select by coordinate window; print the match and the unmatched specs |
| Schedule width wider than the drawn opening (P18 2000 vs 1630, P13 950 vs 800 to 1100) | 19 "insert conflicts with joined wall" warnings | Detect before placing; make it one user question with counts, not 19 silent tags |
| New wall created 120 to 210 mm beside an existing wall modelled on the other face | 4 duplicates created by the forward diff, then removed | Run the parallel-duplicate scan on the plan of actions **before** creating |
| Door wider than its short host wall | Door silently absent after commit | Check host length >= door width + 2 x 100 mm before placing |
| Single-line partitions (isolation room front, glass cubicles) | Invisible to the pair detector | Separate detector for single heavy lines that close a room; ask for or look up the type |
| Filler floor about to be retyped "to match the corridor" | Nearly overwrote a finish that came from the legend | Read the element's Comments provenance before changing any property |
| Revit call times out, later calls also time out | A modal dialog is open; the timed-out transaction usually committed | Never resend. Wait, verify by mark in a new call, ask the user to read the dialog |
| First reply after a timeout returns the **previous** call's result | Easy to misread as the new result | Compare the result text with what the call was supposed to return |
| Bridge re-sends the first content for a staged path it has seen | Doc write silently stale | New staged filename for every commit |

## 6. Concrete changes requested in the skill

### 6.1 New reference: `references/wall-door-verification.md`
The loop in section 4, with the resolution table from section 3 and these gates:

- **Gate W1 (before modelling a level):** baseline counts + tag count recorded.
- **Gate W2 (after modelling):** forward diff shows zero accepted candidates left; reverse diff shows zero unexplained hits; every remaining hit is listed with its reason.
- **Gate W3 (doors):** placed + listed-as-not-placed = tags on the sheet. Every door in `FindInserts`.
- **Gate W4 (visual):** full set of review tiles at <= 15 mm/px read after the last change, plus a decision tile for every corrected element.
- A level may not be reported as done with W2 to W4 open. Report it as "partly done" with the list.

### 6.2 Scripts to ship (generalised from `l1_pass_scripts/`)
| Script | Source here | Must be parameterised |
|---|---|---|
| `export_level.cs` | export snippets in the chat | level id, origin offset, output path; null-safe |
| `calibrate.py` | manual | grid lines -> affine per sheet, residual report |
| `tile.py` | `tile.py`, `zm.py`, `chk.py` | sheet, page, calibration, extent, mm/px target, overlay layers, candidate numbering |
| `wall_pairs.py` | `wd.py` | thickness window, min length |
| `forward_diff.py` | `wd.py`, `sel.py` | tolerances per wall kind |
| `openings.py` | `open.py` | mask fill colour, size window |
| `tags.py` | inline code | tag circle size, glyph redraw contact sheet |
| `match_tags.py` | `match.py` | distance + width plausibility |
| `door_plan.py` | `dplan.py` | schedule table in, rows out with swing / hinge / host / LOW reasons |
| `reverse_diff.py` | `hall.py` | the three checks of step 5 |
| `wall_actions.py` | `act.py` | extend / bridge / create plan, with the duplicate pre-check |

### 6.3 Changes to existing text
- **Critical principles:** add "A wall or door is verified only when the model overlay has been read against the sheet at <= 15 mm/px after the last change. Overview images are for orientation only."
- **B.2 Walls:** add the reverse diff and the parallel-duplicate scan; add "when a wall is modelled on one face of a thick drawn wall, record it so later diffs do not create the other face as a new wall".
- **B.5 Doors:** replace keyplan-point snapping with the opening-mask method; add the pilot-for-convention step; add the host-length check.
- **Quality control:** door count vs tag count and the reverse diff become minimum checks per level.
- **Quota rule:** "small scripts, short reports" stays, but state that review tiles are **not** optional narration. This pass read about 35 images for one floor and that was the productive part.
- **Reporting:** require the "not as drawn / not modelled" list in every report, with a reason per item. The user twice had to discover gaps that a list would have declared.

### 6.4 Classification table to add (single line vs pair, by evidence)
| Drawn as | Likely element | Action |
|---|---|---|
| Two heavy lines 95 to 165 mm apart | Masonry / panel wall | Model; type from wall-type plan or spec |
| One heavy line closing a room, with tagged doors in it | Thin partition or frame set (here PJ1 = door + window in a wall) | Read the schedule sheet for the tag before modelling |
| One heavy line, short, in a toilet, with heavy small arcs | Cubicle (here glass 12 mm, found in spec table, RKS and BoQ) | Own thin wall type, not room bounding |
| Heavy outline with fixtures, no door, free-standing or one end attached | Counter, bed, trough | Do not model as wall |
| Wall-coloured gap with a rectangle beside it, no arc | Sliding door | Place from the gap; leaf side from the rectangle |
| Crossed box inside a wall | Pass box / service window | Not a door; list for the windows package |
| White mask over a wall | Door opening, jamb to jamb | Exact span for the door |

## 7. Suggested acceptance test for the improved skill

Run the skill on RSUD Cakung Lantai 1 from the 2026-11-30 model state and check it reaches, without the user pointing:

- interior doors placed >= 150, with a not-placed list that makes the total 201;
- the 10 reverse-diff corrections of section 2 found (3 undrawn, 3 over-long, 4 through passages) and the 2 duplicates;
- zero new parallel duplicates created;
- the report contains the open list and the plan-vs-schedule width question.

## 8. Open on this model (so the next agent does not assume it is finished)

Lantai 1: cubicles of the east toilet block (not in the vectors), about 40 doors not placed (sliding / hermetic without masks, P15 and PK4 to PK6 in glazed fronts, untagged openings), Dekontaminasi partitions, MRI lining walls, floors not re-cut around the 76 walls added on 12-10, west stair walls 200 to 250 mm off the drawn line. Lantai 2 to 6: this pass has not been run at all.
