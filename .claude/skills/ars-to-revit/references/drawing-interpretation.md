# Drawing interpretation — reading architectural sets, finding sheets, calibrating, measuring

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 (calibration from bubbles, elevation conflicts, evidence picture: RSUD field report) · Real sets looked at: KPwBI DIY (Part1–4), RSUD Cakung ARSITEKTUR, Hunver OIKN 390B.

## 1. Scope
How to read an architectural DED set: which sheet answers which question, how to find sheets and schedules, how to calibrate and measure. Element-specific reading rules live in each element file §A1/§B1.

## 2. Sheet types and what each is for `[IMPORTED KPwBI-ARS]`
| Sheet (Indonesian) | Use it for |
|---|---|
| Denah (plan, 1:100–1:400) | wall lines (pairs of parallel vector lines; centre and thickness from the pair), openings, grids, level marks, door/window tags |
| Tipe dinding (wall-type plan) | which wall type sits where (KPwBI A-42xx) |
| Finishing lantai / dinding / plafond plans | floor finish, wall finish and ceiling type + height per room (KPwBI A-40xx, A-41xx, A-43xx) `[VERIFIED 2026-11-24 titles found by script]`; KPwBI wall-finish legends (W1… codes) are real text and pair with their codes by position `[VERIFIED 2026-11-25, samples]` |
| Tampak (elevation) | window/door x positions (overlay check), sill/head heights, bands, top levels, finish legend codes |
| Potongan (section) | floor-to-floor, roof pitch per direction (can differ by direction: 34.9° vs 29.4° on one KPwBI building), eave/fascia heights, ceiling heights |
| Parsial / detail 1:50, 1:20 | exact depths, steps, wall build-ups, frame sections (read at 300 dpi) |
| Keyplan pintu / jendela | where each door/window code sits (KPwBI A-80xx, 1:400 with leaders; some leaders end ambiguously: check against the elevation) |
| Schedule pintu / jendela | code, W × H, sill, frame, leaf/panel, hardware, glazing (KPwBI A-81xx) |
| Bongkaran / Eksisting | renovation: what stays and what goes. Read before modelling a renovation element |
| Gambar 3D / render | design intent only (recessed vs projecting, which faces are stone vs paint). **No authority for counts or sizes:** renders may be machine-made; bay and column counts did not match the plans on RSUD `[VERIFIED RSUD 2026-11-28]`. Never measure them |
| STR sheets / STR link | alignment reference for columns and anything structural-adjacent |

## 3. Finding sheets and schedules
- **Script:** `python ${CLAUDE_SKILL_DIR}/scripts/find_schedules.py <pdf|folder> --sheets` prints one line per page: sheet type, sheet number and title read from the title block. `--element openings|walls|finishes|ceilings|floors|roofs` ranks schedule/legend candidates.
- Results on real sets `[VERIFIED 2026-11-24]`:
  - **KPwBI Part4:** all 26 door/window schedule pages (A-8101..8126, p3–28) ranked above everything else; keyplans p1–2 excluded. Titles are mixed language: `SCHEDULE PINTU 01`, `SCHEDULE JENDELA 08`. Table headers are text (`LOCATION FRAME LEAF / PANEL HARDWARE REMARKS FIGURE TYPE`) but **sizes and codes inside the tables are outlined**: read them visually.
  - **KPwBI Part1–4 `--sheets`:** titles read correctly from the title block (`TIPE DINDING, BANGUNAN UTAMA - DENAH LANTAI 1`, `Denah Bongkaran Plafon Lt. Dasar`). One title is misspelt on the drawing (`Bongkraran`); the demolition pattern now catches it. Wall types p11–17, finishes p55–60 and ceiling plans p18–20 of Part2 found by `--element`.
  - **RSUD Cakung ARSITEKTUR** (79 single-page PDFs): titles are outlined; only dimension numbers and some sheet numbers (`AR.1301`) are text; 39 pages have no text at all. Use the file names (`AR 3100.pdf`) and look visually.
  - **Hunver OIKN 390B** architectural album (34 p): no text on any page. Visual only.
- The script is a shortlist, never the answer. Open the top pages (render 200–300 dpi) and confirm. If nothing is found, read the drawing index (`DAFTAR GAMBAR`) visually or **ask the user to point to the sheet**.
- **Rotated pages** (KPwBI Part3 standard details carry `/Rotate 270`): a PyMuPDF `clip` rectangle taken from the displayed page lands in the wrong place. Render the whole page once and crop the image `[VERIFIED 2026-11-25, samples]`.
- Text *inside* drawings is often split into glyphs: `pdftotext -bbox` (or PyMuPDF `get_text("words")`) and pair a code word ("AW", "D", "P") with the nearest number to locate tags `[IMPORTED KPwBI-ARS]`. On the KPwBI keyplans each tag is a letter line with a number line just below it (bboxes overlap by ~1.5 pt): pairing letter → number with |dx| < 4 pt and −3 < dy < 5 pt, deduplicated by position, gave per-code counts for 11 of 12 keyplan sheets `[VERIFIED 2026-11-25, samples]`.
- Build a page map per PDF once and keep it in the project log.

## 4. Calibration and measuring
- **Per sheet, from the grid bubble circles, named from the dimension chain, then self-checked** `[VERIFIED RSUD 2026-11-27]` (`[IMPORTED STR]` for architectural sheets): `python ${CLAUDE_SKILL_DIR}/scripts/pdf_calibrate.py bubbles FILE PAGE --xmm … --ymm … --save cal.json`, then `check` (all bubbles in the other rows and columns within 1 pt; a known element within 20 mm). Piecewise per bay, per axis; never one global scale (a 0.04 % scale error plus a 1 pt origin error shifted a roof by 112 mm `[IMPORTED KPwBI-ARS]`). The scripts run on pdfplumber **or** PyMuPDF (`scripts/pdfio.py`).
- **What the three projects say together:** grid *lines* were ±100 mm off per sheet on RSUD structural plans (dashed, doubled by section lines) and the error went unnoticed because every check used the same calibration; bubble *text* positions were off x +11 / y −118 mm on one KPwBI building; bubble **circle centres** with the self-check were right on RSUD. So: circle centres first, grid lines only as a fallback (`pdf_calibrate.py lines`, say so in the log), and **no calibration is trusted until an independent reference confirms it**. One RSUD architectural floor sheet calibrated from grid lines closed within 74 mm on its far row: usable for zoning, not for wall positions.
- **Reissued sheets move on the page** (RSUD addendum: 6.6 mm): calibrate every revision separately. **Model grids are not the reference** (RSUD: 15–25 mm off the dimension chain): log the difference, do not snap to them.
- **Check the calibration on a known element** (a column or a dimensioned wall). Bubble-derived calibration was off x +11 / y −118 mm on one KPwBI building, found by checking columns `[IMPORTED KPwBI-ARS]`.
- **Resolution rule for walls and doors** `[VERIFIED RSUD-ARS 2026-12-14]`: nothing is accepted or rejected from an image coarser than 15 mm/px; coordinates come from the vector data, never from a ruler read by eye; pen weight does not identify an element (`wall-door-verification.md` §2, §5 for what one line / two lines / a white mask mean).
- Cross-check scale with section level lines (e.g. 5500 floor to floor) and printed dimensions.
- Sheets of the same set can be shifted against each other: calibrate every sheet on its own grid `[IMPORTED STR]`.
- Raster measuring: mm/px = 25.4 / dpi × scale (1:50 at 300 dpi = 4.23 mm/px; 1:100 at 250 dpi = 10.16; 1:400 at 600 dpi = 16.9) `[IMPORTED KPwBI-ARS]`.
- Some keyplan pages use nested transforms where vector coordinates were unreliable: render crops with mm rulers drawn on them and read positions visually `[IMPORTED KPwBI-ARS]`.
- Vector fill paths (not raster tracing) give exact zone outlines; merge tiled fills by cancelling shared edges `[IMPORTED KPwBI-ARS]`.

## 5. Interpretation rules
- **Identity from shape or hatch alone is an interpretation**: say so, ask when it changes the build. A long hipped rectangle with blue hatch was modelled as a skylight; it was not `[IMPORTED KPwBI-ARS]`.
- **Study an element's nature before modelling:** plan + elevation + section + 1:50 detail + render. A facade read as projecting surrounds was really recessed niches `[IMPORTED KPwBI-ARS]`.
- **Apply user corrections exactly** and record them (a band height corrected by the user to +5.90..+7.22) `[IMPORTED KPwBI-ARS]`.
- **Elevation overlay check** for opening positions: render the elevation at known dpi, derive px ↔ mm from two grid lines, draw ticks at the placed positions, compare `[IMPORTED KPwBI-ARS]`.
- Codes in the drawing but not in the schedule are still modelled, flagged LOW `[IMPORTED KPwBI-ARS]`.
- When the user points at something: re-read that exact area at high dpi before answering `[IMPORTED STR]`; screenshot with nothing selected: `revit-bridge.md` §8.

### Elevations against plans and sections `[VERIFIED RSUD 2026-11-30]`
- **An elevation element with nothing behind it on any plan, section or structural sheet is not modelled:** it is a question with an evidence picture (RSUD: glass from +19 to +26 over a roof, drawn on two elevations only).
- **Check one known level and one known edge on every elevation before reading heights.** Elevations can carry a datum offset (RSUD: level ticks 0.9 m below the true base) and a plan shift (2.2–2.4 m).
- **A title scale can be wrong** (sheet says 1:100, drawn 1:400): derive the scale from a printed dimension or two grids.
- **A band on an elevation in front of an open terrace** is a free-standing screen or parapet on the terrace edge. Look for structural columns that carry nothing on that line: on RSUD the STR group of such columns (`KOLOM TERGAMBAR TANPA BEBAN`) matched the screen line exactly. Cross-check such STR groups when ARS finds an unexplained facade band.
- **Evidence picture for a user decision:** one image with the plan crop (line highlighted; `scripts/plan_crop.py` crops by plan mm with ruler labels), the elevation crop and the conflicting sheet, each captioned with sheet number and what it shows; then 2–3 options, recommended first. Decisions came back in one message.
- After an addendum: `workflows/revision-workflow.md` (list first, change nothing).

### Finish plans: tags, legends, hatches `[VERIFIED RSUD-ARS 2026-12-02]`
- **Read the latest revision of each sheet first** and diff legend and tags against the previous one (`scripts/floor_zones.py tags … --old-tags`). An addendum pattern plan added 17 tags and a new legend item; the old sheet made an area look "not drawn".
- **Tags by glyph height:** legend numbers on the plan are small 1–2 digit words; grid bubbles and the legend table are about twice as high. The two PDF libraries report different heights for the same text: use the tool's automatic cut.
- **Hatching may place a boundary; it may not name a finish** (user rule on RSUD, 2026-11-30, refined 12-02). The finish comes from the tag; a tag that disagrees with the hatch is a conflict to log.
- **Two hatch layers can share one area** (line end points cluster at two coordinates 90 mm apart): take the boundary from the most common end point.
- **Always calibrate, never trust the scale note** (a sheet labelled 1:100 was drawn 1:400).

## Failure cases
See `troubleshooting.md` (rows tagged drawings).

## Related
`project-setup.md` (levels, grids), element files §A1/§B1, `workflows/drawing-analysis-workflow.md`, `workflows/revision-workflow.md`, `facade.md`.
