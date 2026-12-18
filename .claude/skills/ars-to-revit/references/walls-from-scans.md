# Walls from scanned plans

> Legend: `[VERIFIED Soetta 2026-12-16]` script run on the real scans, overlay looked at (no Revit) · `[EXPERIMENTAL Soetta]` one project's numbers · `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-16 · Read `raster-input.md` first (triage, calibration, confidence). This file is the wall part. Everything here was run on three views of one tender set; treat the numbers as one project's.

## 1. What decides whether walls can be read
The picture resolution in **building mm per pixel** (`sheet_triage.py`), then how clean the view is. On a scan the only thing that tells a wall from a tile joint or a dimension line is that a wall is a **band** (two faces, hatch or fill between) and the rest are hair lines. A band needs at least 3 pixels.

| View (Soetta) | mm per pixel | Result of `raster_walls.py find` `[VERIFIED Soetta 2026-12-16]` |
|---|---|---|
| Toilet detail, **ceiling plan** (`denah plafond`), 1:100, 150 dpi | 17 | 31 candidates, about all walls of the view, no text or tile picked up. The best wall source in the set. |
| Same toilet, **floor plan** (tiles, fixtures, tags), 1:100, 150 dpi | 17 | 53 candidates: the same walls plus about 20 false ones (fixtures, counters, tag clusters). Usable only with the overlay review. |
| Partial plan 1:400, 150 dpi, radial wing | 68 | 103 candidates, not usable: walls are 2 pixels, the wing is drawn at an angle, grid lines and conveyors come through. The tool says "too coarse". |

Defaults that follow (for when the set gives no better source; the drawings decide):
- **Pick the cleanest view that shows the walls.** A ceiling plan, a wall-type plan or a key plan of the same room at a larger scale beats the furnished floor plan. Look for one before reading a cluttered sheet.
- **Under about 25 mm per pixel:** walls can be found and tied to dimensions. **25–75:** room layout only, wall by wall with the user. **Over 75, or "unusable" in the triage:** do not model walls from it; RFI for a better copy.
- **Thickness is never taken from pixels.** The band thickness (± 2 px) only narrows the type class (100 / 150 / 200). The type comes from the wall-type sheet or the notes; unknown type → RFI, model with a named placeholder type only if the user agrees.

## 2. Procedure (replaces the reading step of Stage B; the rest of the wall workflow stays)
1. `python ${CLAUDE_SKILL_DIR}/scripts/raster_walls.py find <pdf> <page> --box L T R B --mm-per-px <scale × 25.4 / dpi> --out <log folder>/walls` on ONE plan view. Look at `walls-pN.png`: red = candidate centre lines, blue = bands.
2. **Read the dimension chains** along each side from an enlarged crop. Small digits are doubtful at 150 dpi (5/6/8/9/0). Read the outer chain and the inner chain of the same side: **both must add up to the same total**. A difference points at the misread number `[VERIFIED Soetta: 1460 read as 1480 gave totals 14720 and 14700]`.
3. `raster_walls.py anchor walls-pN.csv --x-chain "…" --x-chain "…" --y-chain "…"`: finds the real scale (the print was 1.4 % off the stated 1:100) and labels every wall `EXPLICIT` (which chain tick, face or centre) or `MEASURED` (± 2 px). **Pixels choose the tick; the tick gives the number** `[VERIFIED Soetta: 17 of 19 walls across x tied to a tick, misfit ≤ 29 mm]`.
   - `[LIMIT]` A wall has three lines (two faces, centre) and a chain has many ticks, so about one wall in five could hit a tick by chance at 2 px. Check that the faces used are consistent (a chain usually runs face to face or centre to centre) and confirm on the overlay.
   - Detail sheets carry **section marks in the bubble positions, not grids** (Soetta TO-02: D, E, C, F, B, A are sections). The detail's own chain places walls relative to each other; where the room sits in the building comes from the key plan and the partial plan, with the user.
4. Walls that stay `MEASURED`, doors (gaps in a band are not read), angled and curved walls: add by eye from the tile, each `LOW CONFIDENCE`, or ask.
5. Table → overlay shown to the user → corrections into the table → pilot one wall → place → audit (`walls.md`, workflow Stage B).

## 2b. Reading walls by eye (the AI looks at the picture) `[EXPERIMENTAL Soetta 2026-12-16, one tile, one read]`
User question 2026-12-16: can the AI identify walls directly instead of a script. Tried on the 1:400 partial plan where `find` failed (radial wing, 68 mm per pixel): a tile enlarged 3× with a labelled pixel grid every 50 px, walls listed by eye as end points, then drawn over the tile.
- **What it gave:** 41 walls, including every long angled wall the script cannot see; doors, furniture, grid lines and conveyors were not mistaken for walls.
- **What it did not:** position drifts 2–5 scan pixels (150–350 mm here), more towards the far end of long walls; short partitions (toilet cubicles, wudhu walls) were skipped; nothing tells you a wall was skipped.
- **Division of work (default):** the eye decides WHICH walls exist, what each one connects to (column, grid, other wall) and where doors are; grids, written dimensions and, on clean large-scale views, `find` + `anchor` give the numbers. Never place a wall from eye-read pixel coordinates alone without `LOW CONFIDENCE` and the ± written.
- Always read from a **gridded tile** (labelled pixel or mm grid) and always draw the result back over the tile and look again: the second look is where skipped and drifting walls show.

## 2c. Frame first
After either reading (script or eye) run `wall_frame.py regularise` with the sheet's grid lines: `walls-frame-first.md`. It removes the wonky directions (tested on the eye-read tile, radial grid) and leaves positions to the dimension chains.

## 3. Not solved
- `[OPEN]` Walls at an angle or on a curve (most of the Soetta main terminal): the finder reads only walls along the page axes. A rotated view per wing is the next thing to build.
- `[OPEN]` 1:400 partial plans at 150 dpi: no method here works. They locate rooms; they do not give walls.
- `[OPEN]` Doors and windows in walls from a scan; wall types from a scan; y-direction anchoring on the test view (its chain was not read).
- `[OPEN]` Nothing here has been placed in Revit. No count of missed walls against a hand-made list was done: the results above were judged on the overlay.
