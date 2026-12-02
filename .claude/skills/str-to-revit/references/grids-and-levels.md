# Grids and levels — the project coordinate framework

> Legend: SKILL.md §8 · Last reviewed: 2026-12-02 · KPwBI items imported; calibration §5 from the RSUD field report 2026-12-02; Revit creation steps §6 still `[THEORY]`

## 1. Purpose and scope
Extract grids and levels from drawings, create/verify them in Revit, calibrate PDF coordinates to them. Everything else is positioned relative to this.

## 2. Drawing conventions
Grids: bubbles with letters/numbers; irregular spacings; sub-grids (1A, 1'); dimension strings between bubbles; skewed or curved grids. Levels: FFL (finished floor), SFL/structural slab top (usually FFL − 50 to −150, varies by zone), top of footing, T.O.C./T.O.S., ±0.000 datum definition. Sections and elevations carry level markers; schedules may carry "level" columns.

## 3. Required inputs
Grid names & spacings (explicit dimensions, not scaled), level names & elevations with datum, SFL offsets per zone, any sheet-group datum shift.

## 4. Interpretation method
- Build a grid table: name, direction, position (mm, from dimension string), source sheet. Cross-check cumulative dimensions against overall dimensions.
- Build a level table: name, FFL, SFL per zone with each zone's plan extent (polygon or grid range), source. Audits compare beam and slab offsets to the zone, not to one value per floor. Record datum shifts between sheet groups (verify one known level per group).
- Elements derive elevation from **level + offset**; keep SFL per zone in the log `[IMPORTED KPwBI]`.

## 5. PDF-to-model calibration `[VERIFIED RSUD 2026-11-27]` (bubble method) · script self-tested 2026-12-02 on pdfplumber and PyMuPDF
**Per sheet, from the grid bubbles, named from the dimension chain, self-checked.** The older grid-line method was ±100 mm off per sheet on RSUD, differently on each sheet, and went unnoticed for days: 562 beams and 147 slabs had to be moved.

**Why it goes unnoticed (the failure signature): every sheet is self-consistent and still wrong.** A check that compares a beam with "its" grid passes, because both came through the same wrong calibration. Only an independent reference catches it: bubbles on the other side of the sheet, or a known on-grid element.

1. **Bubbles:** `python ${CLAUDE_SKILL_DIR}/scripts/pdf_calibrate.py bubbles FILE PAGE [--size 9] [--xmax …]` collects the circles of the one bubble size (9 × 9 pt on RSUD; the script proposes the size) inside the drawing area (cut the title block off with `--xmax`), takes the fullest row and column, and prints their centres. Use the **circle centres**, not the text inside (KPwBI: bubble text sat 118 mm off) and not long lines (dashed, doubled by section lines).
2. **Names and positions from the dimension chain written on the sheet,** never an assumed module: `--xmm "0,8400,16800,…" --ymm "…"`. A bubble can be missing (RSUD grid 10) and bays can be irregular (RSUD east of grid 8: 8375 and 9300, not 8400).
3. **Piecewise-linear map per bay, per axis** (about 150 mm/pt at 1:400 on A1). Never one global scale. `--save cal.json` stores the knots per page; **every other script loads that file** (`pdf_calibrate.calib(path, page)`), none derives its own.
4. **Self-check, mandatory:** `pdf_calibrate.py check FILE PAGE --cal cal.json [--known XPT YPT XMM YMM]`. All bubbles in the **other** rows and columns (bottom row, right column) within 1 pt; a known on-grid element (a column centred on a grid) within 20 mm `[EXPERIMENTAL RSUD]`. Record the result in the project log. A failed check stops all measuring on that sheet.
5. **Fallback** when a sheet has no bubbles (insets, details): `pdf_calibrate.py lines`, pick the knots by hand, and say in the log that the weaker method was used; check a known element.

Rules that go with it:
- **Sheets differ and shift against each other** `[VERIFIED RSUD]`: one plan sat 45.3 pt lower than its sisters; an automatic alignment locked onto the wrong grid spacing. Calibration is anisotropic. Always per sheet.
- **Reissued sheets move on the page** `[VERIFIED RSUD 2026-11-28]` (addendum plans 6.6 mm lower): never reuse page coordinates or a `cal.json` entry across revisions.
- **Model grids are not the reference either** `[VERIFIED RSUD 2026-11-27]`: RSUD Revit grids 9–14 sat 15–25 mm off the dimension chain. Record the differences in the project log; do not snap elements to model grids.
- KPwBI failure that first justified piecewise calibration: row 1' assumed at 310.0 pt (true 308.93) and 105.88 mm/pt shifted a roof ~112 mm `[IMPORTED KPwBI]`.
- Edge-test offsets all to one side on a sheet (`beams.md` B6) mean the calibration is wrong, not the beams.

## 6. Revit procedure
1. List existing levels/grids first (`FilteredElementCollector(document).OfClass(typeof(Level))`, `.OfClass(typeof(Grid))`) `[THEORY]`. Verify against the tables; do not duplicate.
2. Create/adjust levels: `Level.Create(document, elevationFt)`; name via `level.Name`; set elevations in feet. `[THEORY]`
3. Create grids: `Grid.Create(document, Line.CreateBound(p0, p1))`; `grid.Name = "A"`. `[THEORY]` Arcs: `Grid.Create(document, Arc)`.
4. Pin grids/levels after verification (`element.Pinned = true`) to prevent accidental moves. `[THEORY]`
5. Reference-level strategy: elements hosted on the **level that corresponds to their FFL/SFL**, with offset to the real top/bottom; do not use arbitrary new levels per element.
6. Set level types/annotation per project standard — ask; no tested standard yet `[OPEN]`.

## 7. Verification
Programmatic: read back every level elevation (mm) and every grid line endpoints → diff against tables (tolerance 0.5 mm). Count levels/grids vs table.

## 8. Failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| All measured positions shifted uniformly | Global scale / wrong datum | Piecewise calibration; check datum shift of sheet group | [IMPORTED KPwBI] |
| Inset positions wrong | Inset scale ≠ title scale | Calibrate on inset ticks | [IMPORTED KPwBI] |
| Level mismatch between sheet groups | Different zero datums | Compare one known level on each group | [IMPORTED KPwBI] |
| Whole sheet ±100 mm off, all checks pass | Calibrated from grid lines; checks used the same calibration | Bubble centres + `check` on the other bubble rows and a known element | [VERIFIED RSUD 2026-11-27] |
| Elements 15–25 mm off after snapping to Revit grids | Model grids differ from the dimension chain | Dimension chain is the reference; log the grid differences | [VERIFIED RSUD 2026-11-27] |
| Positions from the old set wrong on the addendum sheet | Reissued sheet shifted on the page | Calibrate every revision separately | [VERIFIED RSUD 2026-11-28] |

## 9. Related
`project-setup.md`, `drawing-interpretation.md` §4, `model-validation.md`.
