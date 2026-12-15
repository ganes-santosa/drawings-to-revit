# Field report: BRIN Laboratorium (tender benchmark), ground floor and mezzanine walls, 2026-12-15

Source: the skill's own session (cloud thread, Revit 2026 over the bridge, model `AK_00_ARS_LAB BRIN BENCHMARK`, sheet A-016 "Denah Pasangan Dinding Lt.1", 1:250, page stored with /Rotate 270). First run of the `walls` route on a real project. Run and inspected here: `[VERIFIED 2026-12-15]`; one project, so every threshold is `[EXPERIMENTAL]`.

## What happened
1. Walls were detected with scripts written in the session (hatch pen colour, line-pair bands, gap bridging at door symbols), not with `wall_door_check.py`. 935 walls were placed in batches of 148-320.
2. The user asked for a recheck "against the skill". The skill's reverse diff flagged 14 stretches and 535 parallel pairs. The hits were read on 5-8 mm/px tiles and explained as "thin drawn line pairs" and "panels each side of a grid line". The report said pass.
3. The user zoomed in: short wall pieces around every steel column, long walls beside the real ones, "a lot of duplicates".
4. Read at 2-3 mm/px against the raw sheet:
   - **357 rows (128 m) were columns**: the casing box and flange lines of steel H columns and concrete columns, detected as line pairs.
   - **8 rows had no drawn wall**: casing edges of two columns joined across a door opening, and pieces added from the forward diff.
   - **39 rows (76 m) had the wrong type**: the sheet draws brick + insulation (dense hatch) + panel (star hatch) side by side; the insulation band was typed as a second panel, 65 mm from the real one.
   - **3 rows ran through equipment** (two interlock locker banks, a pass-through autoclave).
   - 117 walls ran up into the mezzanine beams and slab (top set to the level).
5. Clean-up in Revit: 365 deleted, 39 retyped, 3 trimmed (+1 stub), 99 tops lowered to the beam or slab underside. 927 -> 563 ground-floor walls. Warnings unchanged (15).

## Why the skill did not stop it
- Nothing forced a project-made table through a check before placing. The skill's checks ran after 935 walls existed.
- The column list of the structure link (105 boxes) did not hold the steel columns drawn on the architectural sheet (232 symbols); nothing masked them.
- Gate W4 allowed 15 mm/px. The wall pen prints 60 mm wide and the panels are 50 mm: layers and casings merge into one band until about 3 mm/px.
- A hit could be "explained" in words without anything on the tile supporting it.
- Batch size (about 30) was in the text but not held.

## What changed in the skill
- `wall_door_check.py tablecheck` (gate W0) and `extract --column-rgb`; planted faults in `--selftest`; `tile --grid` writes the list of tiles to fill in.
- `walls.md` B1 (type from the hatch under the row; a column is not a wall), B2b 6b (bridge only across a drawn opening), B2c (gate W0, batches of 30), failure table.
- `wall-door-verification.md` step 2b, gates W0 and W4 (5 mm/px on layered sheets), "what is drawn" rows, failure rows, section 8.
- SKILL.md rule 14; `model-validation.md` #28.
- Shared `pdfio.py`: PyMuPDF vectors of a /Rotate page are turned into the displayed orientation (the extract held a third of the lines before).

## Numbers for regression
`tablecheck` on the export before the clean-up: 359 COLUMN, 5 UNDRAWN, 43 SAMEKIND, 8 GAP of 927 rows (catches 363 of the 365 deleted walls and 39 of 39 retyped). On the cleaned export: 3 COLUMN, 2 UNDRAWN, 0 SAMEKIND, 8 GAP: not yet read.

## Still open on the model
The whole-floor read at 5 mm/px; 3 COLUMN + 2 UNDRAWN + 8 GAP rows above; walls still run through columns as single rows; 42 walls notched by a deeper crossing beam; panel thickness 50 (legend) vs 75 (drawn, spec); mezzanine and other buildings not rechecked. Files: `E:\TENDER 2026\BENCHMARK AI LABORATORIUM BRIN\01 DOKUMEN TENDER\_log\` (project log, `exports\cleanup_01.txt`, `l1_model_1215a/c.txt`).
