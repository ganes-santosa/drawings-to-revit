# Walls: frame first (grids are the reference)

> Legend: `[VERIFIED Soetta 2026-12-17]` script run on the real scan, overlay looked at (no Revit) · `[EXPERIMENTAL Soetta]` one project's numbers · `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-17 · Applies to every wall reading (vector, scan, by eye). Tool: `scripts/wall_frame.py` (`--selftest`). User rule 2026-12-17: the grids in the model are the reliable reference; walls are understood through them, not shot one by one.

## 1. The rule
A building is drawn grids first, then walls **along** or **across** a grid. Read it the same way:
1. **Grids before walls.** No wall is read on a level until its grids are in the model and checked against the dimension chains (`project-setup.md`; differences are asked, not hidden). From then on the model grids are the reference every wall hangs from.
2. **A wall is a relation, not four coordinates.** Each wall is recorded as: which frame it follows, which grid it runs with, how far from that grid, and which walls or grids its ends meet. Page coordinates are only the evidence for that relation.
3. **The frame gives direction, never position.** A wall is turned to the direction its grids give and keeps its drawn offset. It is never moved onto a grid line (SKILL.md rule 6 stays: "45 mm off the grid, model it so").
4. **The drawings decide.** A wall that does not follow any frame within the turn limit is kept exactly as read and listed `OFF-FRAME` to confirm (angled or curved walls exist). The frame is a default for when the reading is noisy, not a rule that overrides what is drawn.

## 2. Frames and zones
| Frame | Made by | Direction at a point |
|---|---|---|
| **Square** | grid lines parallel or square to each other | the same everywhere |
| **Fan (radial)** | three or more grid lines that meet in one centre | the ray from the centre through that point: every radial wall has its own direction; a cross wall is square to the ray through its middle |

- A regular building is the one-frame case. Nothing changes for it: an exact plan comes back with 0 movement (self-test).
- A building with a straight part and a radial part, or with turned wings, has **several frames**. Each block of touching walls takes the frame that explains its walls best; a wall that clearly follows another frame is moved to it and listed. When two frames fit nearly as well the tool prints `CONFIRM THE ZONE`: ask, do not pick.
- Record the frames and which area uses which in the project log (`Frames / zones`), once per project. Both disciplines use the same ones.

## 3. Procedure (between reading and the instance table, `walls.md` B2)
1. Grid lines of the sheet, two points each, same unit as the walls → `grids.csv` (`name,x0,y0,x1,y1`). Vector page: from the linework. Scan: `raster_grid.py bubbles`, name the grid bubbles by eye, then `wall_frame.py grids FILE PAGE --bubbles … --ids … --names …` (direction of the line leaving each bubble).
2. Read the walls (linework, `raster_walls.py`, or by eye from a gridded tile) → `walls.csv`.
3. `wall_frame.py regularise walls.csv --grids grids.csv --source vector|scan|eye --unit-mm N --overlay FILE PAGE out.png`. `--source` sets the turn limit: vector 0.2°, scan 2.5°, eye 4° `[EXPERIMENTAL Soetta]`.
4. Read the report: the frames found (a fan prints its centre and how well the lines meet), the zone of each block, walls off-frame, walls in another zone than their block. Look at the overlay. Settle every `CONFIRM` with the user.
5. The framed table (`relation`, `offset`, `zone`, `turned_deg`, `moved`, `flag`) feeds the instance table. Positions then get tied to written dimensions as before (`walls-from-scans.md` §2 on scans).
6. **Place from the model grids `[THEORY]`, not run:** compute each wall's line in Revit from the named model grid (parallel at the offset; on a fan: the ray from the model's fan centre at the recorded share between two grids) and its ends from the walls or grids it meets. This way a wall is right relative to the building even when the page scale is slightly off.

## 3b. Walls run through openings (user rule 2026-12-17)
A door needs a host, so a wall is never left as two pieces with a gap at a door. Give `regularise` the openings (`--openings openings.csv`: id, x0, y0, x1, y1, jamb to jamb, same unit as the walls). Each opening is treated as a piece of wall: it is joined with the walls on its line that touch it, and the run becomes one wall (`openings` column lists what it hosts). An opening with no wall read on its line gets a wall made from the opening itself, flagged LOW CONFIDENCE: confirm its type and how far it runs. The report must say every opening is hosted before anything is placed. Where openings come from: door symbols of the sheet (BRIN: the frame line between two jamb marks), or the door/window placement table.

## 4. Evidence `[VERIFIED Soetta 2026-12-17]`
Soekarno-Hatta arrival area, architecture part 1 page 5, 1:350 partial plan at 150 dpi (59 mm per pixel), 41 walls read by eye the day before (wonky: each wall had its own slightly different direction):
- The six grid lines 7 … 9' were measured from their bubbles. They meet in **one centre** (worst line 0.16° off), are 1.64° apart, and the bubbles sit on one arc: the tool reported a radial fan without being told.
- Check against the ink, independent of the eye reading: the direction of 12 long walls measured from pixels. 9 agree with the fan to 0.3° or better; the other 3 are about 1° off, inside what a thick line allows that measurement. Cross walls measured square to the ray through their middle.
- After `regularise --source eye`: 40 of 41 walls on the fan, 1 kept off-frame (5.7° off: confirm). Walls moved 47 mm median, 142 mm at most. On the overlay the walls follow the printed ones where the eye reading had drifted.
- Square view (toilet TO-02 ceiling plan, 31 walls from `raster_walls.py`): median movement 0, at most 10 mm.
- **Regular vector set, placed in Revit `[VERIFIED BRIN 2026-12-17]`:** BRIN lab, sheet A-016 (wall layout, ground floor), 55 orthogonal model grids. The PDF under the user's view lined up with the model grids to about 10 mm. 404 bands read from the green wall linework, one square frame, nothing turned, at most 27 mm moved: the rule leaves a regular plan alone. 335 walls placed (type DINDING Bata Ringan 125, ground floor to mezzanine) in 60-wall batches, 0 new warnings. Not placed: 69 thick bands (exterior walls with insulation, 210–360 mm: type to decide), 50 mm sandwich and insulation walls (too thin for the band reader), and walls stop at door gaps.
- **Doors `[VERIFIED BRIN 2026-12-17]`:** the first placement stopped walls at door gaps (user: "walls have to be drawn in order for doors to host"). With `--openings` (156 door symbols of A-016): 166 wall pieces joined into 108 runs, 404 walls became 346, all 156 openings hosted, 9 of them on a wall made from the opening only. Re-placed: 333 walls, 0 new warnings. Doors themselves not placed yet.
- Batches of 60 walls per bridge call ran in seconds; 335 in one call timed out and rolled back.
- **Full run, types first `[VERIFIED BRIN 2026-12-18]`:** the user deleted all walls; the skill ran again with types from the legend hatch (`walls.md` A3): 333 walls (252 Sandwich Panel 50, 11 Bata Ringan 125, 70 walls of 6 compound types for the layered walls; first placed as 470 loose layer walls, replaced on the user's correction), all 156 openings on a wall, 0 new warnings, batches of 90. Not done: heights from sections (all to MEZZANINE), joins between layers, 50 mm walls the band reader misses, doors.

## 5. Not solved
- `[LIMIT]` The frame fixes directions, shared lines and closed ends. It does **not** fix where a wall sits: the eye reading is still 150 to 350 mm out at this scale, and short partitions are still missed. Dimension chains or a larger-scale sheet decide positions.
- `[OPEN]` Walls drawn as arcs (concentric with the fan) are listed off-frame; ring grids (the lettered arcs) are not read yet, so distance along a ray still comes from the page scale.
- `[OPEN]` Cross walls: square to the ray through their own middle, or to the middle of the grid bay? Too close to tell at 150 dpi. Default: own middle.
- `[OPEN]` A block that runs through two zones takes one frame; splitting it at the zone line is by hand.
- `[OPEN]` No regular vector set was run through this in the cloud session (the samples are on the PC). The self-test covers the exact-plan case; run one KPwBI or BRIN level before trusting it widely.
- `[THEORY]` Step 6 (placing from model grids). Nothing was run in Revit.
