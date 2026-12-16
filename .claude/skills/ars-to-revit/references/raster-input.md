<!-- SHARED COPY - do not edit here. Edit shared/references/raster-input.md in the repo, then run tools/sync_shared.py -->
# Raster input — scanned or picture-only drawing sets (both skills)

> Legend: `[VERIFIED Soetta 2026-12-16]` script run on the real scans of that set, result looked at (no Revit) · `[EXPERIMENTAL Soetta]` one project's thresholds · `[THEORY]` not tested · `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-16 · One original in `shared/references/`. Built on the tender set "Lanjutan Revitalisasi Terminal Bandara Soekarno-Hatta" (Soetta): 35 drawing PDFs, every page a picture of a signed A3 print.

## 1. Scope and the one principle
A scanned page has no text and no lines in the file. `find_schedules.py`, `pdf_calibrate.py`, `beam_checks.py`, `glyph_labels.py`, `floor_zones.py` and the text/vector modes of `sheet_diff.py` return nothing on it, without saying why. This file is the path for such pages.

**Written numbers build the model; pixels only say which grid, which side, which type.** A position is "grid 8 plus the written offset" whenever the sheet allows it. A value taken from pixels is `MEASURED` + `LOW CONFIDENCE` with its ± stated (SKILL.md §3 rule 3). Nothing here loosens the integrity rules: an unreadable value is an RFI, never a guess.

The core procedure does not change (types first, clean table, pilot, place, audit). Only the reading step does.

## 2. Triage first (before any reading)
`python ${CLAUDE_SKILL_DIR}/scripts/sheet_triage.py scan <folder> --csv <log folder>/triage-pages.csv [--expect N]` `[VERIFIED Soetta 2026-12-16: 11 files, 474 pages in 100 s]`
- Per page: class (`vector`, `outlined`, `scan`, `scan+text`, `hybrid`, `other`), picture resolution, grade. Also duplicate files, and the page count against the drawing list (`--expect`).
- Grades `[EXPERIMENTAL Soetta]`: **usable** = 200 dpi and up; **limited** = 100–199 dpi (tags and titles read, small dimensions doubtful) or a scale too small to measure; **unusable** = under 100 dpi.
- Measuring limit: one pixel covers `scale × 25.4 / dpi` mm of building. ≤ 20 mm: measure (flagged). 20–75 mm: locate only (which bay, which side of a grid). Over 75 mm: layout only. Soetta: structure 300 dpi at 1:180 = 16 mm; architecture 150 dpi at 1:400 = 68 mm; architecture part 2 at 48 dpi = unusable.
- **dpi is per inch of the page, not of the original sheet.** An A1 drawing printed on A3 and scanned at 300 dpi carries half the detail the number suggests. Judge by mm per pixel.
- Put the summary in the project log (section "Input quality"). **Unusable pages are the first RFI:** ask for the original PDF/DWG or a 300 dpi rescan, naming file and pages. A producer line such as Canva or a PDF merger in the file means a better original exists somewhere `[VERIFIED Soetta: architecture exported from Canva at 150 and 48 dpi]`.
- `scan+text` (a scan with an OCR layer): the words help to find sheets; they are never a source for a tag or a number `[THEORY]`.
- Enlarging or sharpening a scan adds no information. Read it at its own resolution.

## 3. Sheet index by eye
No text means no automatic sheet map. Render the drawing list (`DAFTAR GAMBAR`) at the scan's resolution and read it; then read each title block (sheet number, title, scale). Record `file,page,sheet,title,scale` as a CSV in the log folder: `sheet_triage.py --scales` takes it and turns the grades into mm per pixel. Count sheets against the list; missing ones go on the RFI list `[VERIFIED Soetta: list of 163 architecture sheets against 145 pages]`.

## 4. Calibrate on the grid bubbles
1. `python ${CLAUDE_SKILL_DIR}/scripts/raster_grid.py bubbles <pdf> <page> --out <log folder>/cal` finds circles of bubble size in the picture and writes a numbered picture and enlarged crops `[VERIFIED Soetta 2026-12-16: sheet SH-01-1105, all 14 grid bubbles found, 4 s]`. Slab tags, section marks and keyplan shapes are circles too: pick the grid bubbles by reading them.
2. Read the **dimension chain** between the bubbles from a full-resolution crop. Read every number twice.
3. `raster_grid.py fit <pdf> <page> --bubbles …json --x "ID:MM,…" --y "ID:MM,…" --save cal.json [--scale N]`. It compares every bay with the others and refuses to save when a bay is more than 3 pixels off `[VERIFIED Soetta: a 4600 typed as 4800 was refused; correct chain passed with bays within 2.1 px]`.
   - A misread smaller than 3 pixels (about 50 mm at 1:180, 300 dpi) passes unseen `[LIMIT]`.
   - **The printed scale is not the real scale.** Soetta's "1:180" sheet measured 4.0 % off, because the print was fitted to the paper. The dimension chain governs `[VERIFIED Soetta]`.
4. The saved `cal.json` is the one `pdf_calibrate.py` writes: `plan_crop.py` and the other tools use it as usual.
- `[LIMIT]` Grids must run along the page axes. A wing drawn at an angle or on a curved grid (Soetta main terminal) needs a rotated or radial calibration: not built. Until then: calibrate each straight part on its own sheet or bay, and ask.
- `[LIMIT]` Vector calibration checks itself against bubbles in other rows. On a scan the check is the bay comparison only; always look at one `plan_crop.py` tile with the ruler on the grids before using the calibration.

## 5. Read in tiles, then check what was read
- Cut tiles with `plan_crop.py <pdf> <page> --cal cal.json --box … --dpi <scan dpi>`, one to four bays each, so a tag is at least 12 pixels high.
- **Type** comes from the tag, as always (STR rule 13). On a scan a tag is read by eye, so it is checked: every tag must exist in the type table on the sheet or in the schedule; a tag that does not is a misread until shown otherwise. Count tags per type and compare with the schedule and with the BoQ when the set has one.
- **Lookalikes** to re-read at higher zoom: 3/8, 5/6, 0/8, 1/7, B/8, comma/point in levels (`SSL.+9,020` and `+9.020` on one sheet at Soetta).
- **Position:** on a grid or a dimensioned line = `EXPLICIT`/`DERIVED`. Not dimensioned = `MEASURED` from the tile ruler, `LOW CONFIDENCE`, ± two pixels in mm written in the Comments. Round a measured value only to what the drawing logic supports (midspan, face of column), and say which rule.
- **Larger scale governs.** A 1:100 detail overrules a 1:400 partial plan, which overrules a 1:1500 overall plan, for the area the detail covers.
- **Thickness never comes from pixels** (walls, slabs, beam widths): a 150 mm wall is two pixels at 68 mm per pixel. Use the type; without a readable type, RFI.

## 6. The instance table carries the confidence
Add to the planning table (workflow Stage B): `type_source`, `position_source`, `confidence` (`OK` or `LOW CONFIDENCE`), `sheet`, `note`. The same text goes into the element's Comments at placement, so a view filter on "LOW CONFIDENCE" shows what to review `[THEORY: filter not run]`. Report the share of low-confidence elements per sheet; a sheet where most elements are low confidence is a "locate only" sheet and should not be modelled in detail without asking.

## 7. Review loop
- Before placing: draw the table over the scan (`plan_crop.py --beams`, or `crop()` with the table rows) and look at it; then show it to the user for the zone `[VERIFIED Soetta: 51 beams of SH-01-1105 over the scan]`.
- The user accepts or corrects; corrections go into the table, not straight into the model.
- After placing: the usual audits, plus the same overlay from the model export.
- Open questions go to the RFI log with the crop that shows them.

## 8. Evidence: Soetta arrival corridor, 2026-12-16 (no Revit)
Sheet SH-01-1105 "Denah balok lantai atap arrival corridor", `14. GAMBAR STRUKTUR PART 2.pdf` page 20, 300 dpi scan.
- Bubbles: 54 circles found, 14 of them grid bubbles (O' to K'' and 0 to 3), all found.
- Chain read by eye: 6300 ×4, 10677, 4600, 6300, 6300, 2000; 3000, 4000, 7050. Bays agree within 2.1 px (33 mm). One pixel = 16 mm.
- Tiles at 300 dpi: every beam tag readable. Table of 51 beam spans, types B1–B8, all in the sheet's type table (all 350 × 500). 34 spans on grids; 17 `LOW CONFIDENCE` (secondary beams with no dimension, and the stepped east end, which is an RFI).
- Read once by one reader; not yet double-read, not placed in Revit, not compared with the column and foundation sheets.

## 9. Open
- `[OPEN]` Angled and radial grids (§4). `[OPEN]` Automatic reading of bubble letters and tags (no OCR is installed on the PC; reading is by eye). `[OPEN]` Line-weight separation of walls from hatch and furniture on architecture scans: not tried. `[OPEN]` The 150 dpi architecture sheets: workable at room level in theory, not tested.
