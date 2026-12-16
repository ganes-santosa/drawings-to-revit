<!-- SHARED COPY - do not edit here. Edit shared/workflows/revision-workflow.md in the repo, then run tools/sync_shared.py -->
# Revision workflow — an addendum or a reissued set arrives

> Legend: `[VERIFIED RSUD 2026-11-28]` done on the RSUD Cakung addenda (STR 96 pages, ARS 215 pages) · `[EXPERIMENTAL RSUD]` one project's numbers · `[THEORY]` (SKILL.md §8). One original in `shared/workflows/`.
> Route `revise` (aliases `addendum`, `revision`, `diff`). Tool: `scripts/sheet_diff.py` (runs on pdfplumber or PyMuPDF).

**Rule 1: list first, change nothing.** The user reviews the differences before anything is adopted. No model edit happens in steps 1–6.

## Steps
1. **Sheet map.** `python scripts/sheet_diff.py index OLD.pdf NEW.pdf --out pairs.csv` reads sheet number and title from the title blocks. Classify every new sheet: reissued / renumbered / new / duplicate; and every old sheet: reissued / **not reissued (stays in force)**. An addendum "revises and adds to" the old set: it is rarely 1:1. Watch for the same number twice and the same sheet twice in one file. Correct `pairs.csv` by hand where the title block was not read.
2. **Three diffs per reissued sheet** (`--map pairs.csv`, or one pair `NEW.pdf NEWPAGE OLD.pdf OLDPAGE`):
   - `text`: words with counts (legend entries, tags, room names), title-block words left out. Catches changed tags and sizes.
   - `vector`: line segments only in old / only in new after a page shift (structural plans). **Reissued sheets move on the page** (RSUD: 6.6 mm lower): never reuse page coordinates or a calibration across revisions; calibrate the new sheet (`pdf_calibrate.py bubbles`).
   - `raster`: both pages at 100 dpi, aligned, compared after a 5 px dilation; picture grey = same, blue = new only, red = old only. Without alignment every sheet shows 30–40 % "changed". Portrait pages with rotated content: the four rotations are tried.
3. **Model against the new sheets**, not only old against new: run the element checks with the new calibration (STR: `beam_checks.py tag-check`, `edge-test`, `reverse`, `tag-diff`; `columns_vs_drawing.py`. ARS: the element audits of the affected routes).
4. **Sanity-test new sheets.** Do their levels and grid names exist in the building? (RSUD lift-pit sheets used levels and grids that do not exist.) Map such a sheet to real elements by size and arrangement, show the mapping and its fit (good / fair / weak / none), model only what is usable, tag `LOW CONFIDENCE`.
5. **Renders prove nothing.** Renders in a set may be machine-made (bay and column counts did not match the plans on RSUD). Use them for intent only; never measure them.
6. **Review document** from `assets/examples/addendum-review-template.md`. Hand it to the user. Stop.
7. **Adoption, point by point,** in the order the user agrees: quote sheet and page → show the model state → ask where there is a conflict → fix (`building-logic.md` §7, changes ripple) → audit → log → next point. Many elements moving at once: the batch correction steps in the element workflow.
8. **Project log:** which sheets are superseded and by what. **The later revision wins per sheet, not per set**; a sheet that was not reissued stays in force.

## Stop conditions
The user has not reviewed the list · a new sheet contradicts a sheet that stays in force (ask, do not rank) · a new sheet fails the sanity test and no mapping fits.

## Small traps `[VERIFIED RSUD 2026-11-28]`
- A later sheet with real tags beats printed sizes on an earlier sheet (user rule on RSUD; a default, ask on another project).
- File names with `~` cannot be staged from a cloud session (`revit-bridge.md` §9).
- Text diff noise: names in the title block and revision clouds; filter with `--frame`.
