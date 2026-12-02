# Field report — RSUD Cakung: calibration, tags, columns, addenda, bridge (sessions 2026-11-26 to 11-30)

> Source: improvement brief written 2026-12-02 by the structure chat of Tender RSUD Cakung (another agent), handed over by the user. Kept as evidence, text unchanged apart from this header; the architectural sections (facade, roofs and coverage) are in the `ars-to-revit` field report of the same date.
> Evidence level as stated by the author: `[VERIFIED RSUD]` = ran in Revit 2026 through `mcp-server-for-revit` on the live RSUD models and was checked by read-back, ray test or the user's screenshot. Not re-run in this repo.
> **Integrated 2026-12-02:** §1 → `grids-and-levels.md` §5, `scripts/pdf_calibrate.py`; §2 → `beams.md` B2a.0 and B6, `scripts/beam_checks.py`, `glyph_labels.py`; §3 and §9 → `revit-bridge.md`; §5 → `workflows/revision-workflow.md`, `scripts/sheet_diff.py`; §6 → `columns.md` B5c/B5d, `foundations.md` §4; §7 → `workflows/element-modeling-workflow.md` B5c; §10 → `SKILL.md`, `project-setup.md`; §12 → `assets/examples/live-test-plan.md`.
> The author's RSUD scripts (15 Python, 6 C#) are not archived here: they are hard-coded to the project; their logic is in the generic scripts named above.

## 0. Priorities

| # | Change | Skill | Why it matters | Size |
|---|---|---|---|---|
| P0-1 | Calibrate from grid-bubble centres, per sheet, per bay | shared | The grid-line method was ±100 mm per sheet on RSUD and went unnoticed for days. 562 beams and 147 slabs had to be moved. | M |
| P0-2 | Place and check beams **by tag**, not by inferred width | STR | The user asked twice whether beams were placed by tags. Tag check found wrong types, merged spans, missed spans and beams on the wrong level. | M |
| P0-3 | "When the user points": export view, pixel → ray → element | shared | Screenshots were misread more than once. Ray casting located the elements exactly, including inside the linked model. | S |
| P0-4 | New ARS reference `facade.md` (curtain walls, host walls, structure clearance, corners) and audit | ARS | `walls.md` says curtain walls are "not here". Most user corrections on 11-30 were facade defects. | L |
| P0-5 | Audits must test **every structural category** (columns, beams, slab edges) | both | The facade audit tested columns only and missed two strips that cut 267 mm into edge beams. | S |
| P1-1 | Addendum / revision route (`revise`) with a sheet-diff tool | shared | Two addenda arrived mid-project, neither 1:1 with the old set. | M |
| P1-2 | Column tops: attach to the slab above; columns audit against plan and table | STR | Column heads showed through every roof slab. | S |
| P1-3 | Bridge behaviour updates (timeouts, partial commits, Revit 2026 API changes, active document) | shared | Several wrong conclusions came from misreading the bridge. | S |
| P1-4 | Coverage check: every enclosed room has a slab or roof above; RFI-roof convention | ARS | Two open corridors/rooms were found by the user, not by the skill. | S |
| P1-5 | Glazed roofs and skylights; who owns the framing | ARS | Aluminium mullions doubled the structural frame; removing the grid flattened the vault. | S |
| P2-1 | Batch geometry correction workflow (export → compute → file → apply → ripple) | STR | Needed whenever calibration or a drawing revision moves many elements. | M |
| P2-2 | Evidence picture for user decisions; conflict rules for elevations vs plans | ARS | Decisions went faster with one picture than with text. | S |
| P2-3 | Project protocol hooks (timelog, status board, multi-agent doc rules) | both | The skill ignores project-level process; the project had firm rules. | S |
| P2-4 | Merge the two `revit-api-and-automation.md` into one shared bridge reference | shared | Already a candidate in HANDOFF; this brief adds a third body of content to merge. | M |

---

## 1. Calibration (P0-1) `[VERIFIED RSUD]`

### What went wrong
`pdf_calibrate.py lines` lists long vertical/horizontal lines as grid candidates and the agent picks knots. On RSUD the grid lines are dashed, some are doubled by section lines, and the east bays are not a regular module. Each sheet ended up ±100 mm off, with a different error per sheet. Checks that compare a beam with "its" grid passed anyway, because both came from the same wrong calibration.

### What worked
Grid **bubbles** are unambiguous: circles of one fixed size (9 × 9 pt on RSUD) in one row at the top and one column at the side.

1. Collect curves whose bounding box is the bubble size (± 0.5 pt), inside the drawing area (exclude the title block by x).
2. Take the row and the column with the most bubbles; cluster centres (1.5 pt).
3. Assign grid names from the **dimension chain** written on the sheet, not from an assumed module. RSUD: grids 1–8 at 8400, then 67 175, 68 075, 76 475, 84 875, 93 275, 102 275; rows A = 0, B = 12 000, then 8400 steps, K = 83 900.
4. Piecewise-linear map per bay, per axis. About 150 mm/pt at 1:400 on A1.
5. Self-check: predicted positions of **all** bubbles in the other rows/columns (bottom row, right column) within 1 pt; a known on-grid element (a column centred on a grid) within 20 mm.

### Changes
- `shared/scripts/pdf_calibrate.py`: add `bubbles FILE PAGE [--size 9] [--xmax 1000]` that prints knot strings ready for `map`, and `check` that reports residuals at every bubble. Keep `lines` as fallback. Add `--save cal.json` and let every other script load it (`calib(page)`), so no script re-derives its own calibration.
- Remove the hard dependency on pdfplumber or document the fallback: HANDOFF says pdfplumber is missing on the dev machine. The cloud workspace had pdfplumber 0.11 but no network installs. Support both pdfplumber and PyMuPDF behind one small loader.
- `grids-and-levels.md` §5 and `drawing-interpretation.md` §4: bubbles first; state the failure signature ("every sheet is self-consistent and still wrong").
- **Model grids are not the reference either.** RSUD Revit grid lines 9–14 sit 15–25 mm off the dimension chain. Record the difference in the project log; do not snap to model grids.
- **Reissued sheets move on the page.** The addendum plans sit 6.6 mm lower on the sheet than the old ones. Never reuse page coordinates across revisions.
- Calibration is anisotropic and sheets differ: always per sheet (already stated; keep).

### Test
Add RSUD sheet p31 (old set) to the sample tests: 13 bubbles across (grid 10 has no bubble on these sheets) and 11 down, residuals < 1 pt, and the bays east of grid 8 come out at 8375 (8→9) and 9300 (9→11), not 8400.

---

## 2. Tags decide the type (P0-2) `[VERIFIED RSUD]`

### Rule to add (beams.md B2a, top of the list)
> A beam's type comes from the **tag printed beside it**. The drawn width is a check, never the source. If a tag and the drawn width disagree, log a conflict; if no tag can be assigned, say so. Do not write "measured width → type".

The user's words: _"you didn't infer the widths by the drawings right? you placed down the beams by their tags"_ and _"can't you just follow the tags?"_

### Three checks that found the errors
Run all three per level after placing, and again after any batch move.

1. **Tag check.** Extract tags from the text layer in plan mm. Upright words come from `extract_words`; rotated tags come out as single characters, so group non-upright characters by column (x within 1.5 pt, consecutive in y within 3.5 pt). For each tag find the nearest beam **running in the tag's direction** whose span contains the tag (±150 mm) within 900–1000 mm laterally. Report: tag ≠ type; beams with two different tags (a merged span: split at the tag change); tags with no beam.
2. **Edge test.** For each model beam, look for a pair of drawn face lines of its width (±15 mm) parallel to it and overlapping its span. Report beams with no pair ("nothing drawn here") and the lateral offset of the best pair.
3. **Reverse check.** Drawn face-line pairs (typical widths) longer than ~1.5 m with no model beam: missed spans.

Findings on RSUD from these three: 7 Lantai 5 beams created on the Lantai 1 level, beams merged across a tag change, dozens of missed spans and stubs (96 beams were added over Lantai 1 to rooftop, part of them from the addendum), one lift-core corner mis-measured, a row of OV1 stubs doubling the real beams.

### Other reading rules
- **Glyph tags.** Some sheets print sizes as vector outlines, not text (RSUD roof slab plan). Cluster the glyph strokes (same line width, gaps < 1.6 pt), render each cluster to a contact sheet, read them visually, and record which sheets needed it.
- **A later sheet with real tags beats printed sizes** on an earlier sheet (user rule on RSUD: "new tags S-46 win").
- **Tables vs plans for sizes:** adopt a table size only where the drawn width agrees; otherwise list it as a conflict (user rule for Lantai 2).
- Tags beyond a beam tip (OV labels) are the main source of "tag without beam"; review, do not auto-create.

### Changes
- New `shared/scripts/tags.py` (extract), `tag_check.py` (`--reverse`), `edge_test.py`; inputs: calibration JSON + a beam export file in a fixed format (see §9.4).
- `beams.md` B6: the audit is not done until tag check and reverse check are zero or a short accepted list.
- `model-validation.md`: add the three checks to the catalogue with the RSUD thresholds.

---

## 3. When the user points (P0-3) `[VERIFIED RSUD]`

SKILL.md already says: call `get_selected_elements`, then re-read the drawing. Add the procedure below for screenshots with nothing selected. It replaced guessing from the picture.

1. `export_view.cs`: `document.ExportImage` with `ExportRange.VisibleRegionOfCurrentView`, PNG, fixed pixel width. Stage it and compare with the screenshot. **The user may have moved the view since**; if the export does not match, say so and ask for a selection.
2. Read pixel coordinates of the arrow tips in the export.
3. `view_pick_rays.cs`: `UIView.GetZoomCorners()` gives the two corners of the visible rectangle in model space; with `View3D.GetOrientation()` build `right = forward × up`; pixel → point on the view plane; cast `ReferenceIntersector(view3D)` along `ForwardDirection` with `FindReferencesInRevitLinks = true`. Report the first three hits with element, Mark and global point. For link hits: `RevitLinkInstance.GetLinkDocument().GetElement(reference.LinkedElementId)`.
4. Only then query the neighbourhood (walls, floors, structure within a box) and decide.

Notes:
- Works for orthographic 3D views. Perspective views need the eye point as ray origin (`[THEORY]`).
- A "black hole" in a shaded view is a ray that reaches nothing or a far floor: the first hit tells which roof or wall is missing.
- Selections can contain **openings**, not the wall or the glass (the user selected two "Rectangular Straight Wall Opening" elements to point at two window strips). Resolve the host.
- The user's words can name the wrong side or level; both items in one screenshot ("left side corridor", "right side windows") were on Lantai 3, not on the floors the picture suggested.

Also add `ray_first_hit.cs` as a **verification** tool: after a facade fix, rays from outside must hit glass at every strip (including where a column or beam stands behind) and the wall face beside it; diagonal rays at corners must not pass through.

---

## 5. Addendum and revision sets (P1-1) `[VERIFIED RSUD]`

Two addenda arrived (STR 96 pages, ARS 12 files / 215 pages). Both "revise and add to" the old set: some sheets reissued, some renumbered, some new, some absent.

### New route `revise` (aliases `addendum`, `revision`, `diff`) in both skills, one shared workflow
1. **List first, change nothing.** The user wanted the differences for review before any adoption ("this revision is kinda wack, still need review first").
2. **Sheet map.** Index both sets from the title blocks (sheet number, title, page). Classify each new sheet: reissued / renumbered / new / duplicate; and each old sheet: reissued / **not reissued (stays in force)**. Watch for duplicate numbers and the same sheet twice in a file.
3. **Per reissued sheet, three diffs:**
   - text: word multiset with counts (legend entries, tags, room names), title-block words filtered out;
   - vector: segments keyed by rounded end points after a page shift, lists segments only in old / only in new (STR plans);
   - raster: both pages rendered at 100 dpi, binarised, aligned by FFT cross-correlation within ±45 px, ink compared after a 5 px dilation; composite picture grey = same, blue = new only, red = old only. Without alignment every sheet shows 30–40 % "changed".
4. **Per element class, reuse the model checks** against the new sheets (tag check, edge test, reverse check with the new calibration) to get model-vs-addendum, not only old-vs-new.
5. **Sanity tests on new sheets.** Do the levels and grid names exist in the building? RSUD lift-pit sheets used levels +4.37/+8.62 and grids "E/1", "D/8", "E/5" that do not exist; an OK-room section labelled Lantai 4 at +15.00 in a building with +14.00. Map such sheets to real elements by size and arrangement, show the mapping and the fit (good / fair / weak / none), model only what is usable, tag `LOW CONFIDENCE`.
6. **Review document** (template below), then adoption **point by point**: quote sheet and page, show model state, ask where there is a conflict, fix, audit, log, next point.
7. Record in the project log which sheets are superseded. Later revision wins per sheet, not per set.

### Review document template (add to `shared/assets/examples/addendum-review-template.md`)
Sections: method and what was not compared · sheet map table · changes per sheet group · new content relevant to scored/critical items · things that look wrong in the addendum · suggested order of adoption · open decisions with options.

### Tool
`shared/scripts/sheet_diff.py index|text|vector|raster OLD.pdf NEW.pdf [--map pairs.csv]` built from `sheet_index.py`, `addendum_text_diff.py`, `addendum_vector_diff.py`, `addendum_raster_overlay.py`.

### Small traps
- Portrait pages with rotated content: try the four rotations and keep the best alignment.
- Renders in a drawing set may be machine-made (bay and column counts did not match the plans). Use for intent only; never measure them. Put this in `drawing-interpretation.md` §2 (authority table: renders = none).
- File names with `~` could not be staged through the device bridge; a copy without it was made on the device (see §9.5).

---

## 6. Columns (P1-2) `[VERIFIED RSUD]`

### 6.1 Tops
Columns were placed level to level; slabs sit 50 mm below the level (top of structure −50). On the top storey of every stack the column head stood 50 mm proud of the slab and showed through it. User: _"the columns seem to protrude and pierce the slabs which isn't clean"_.

Add to `columns.md` B4–B5 and B5b:
- A column with **no column above** ends at the underside of the slab over it. Do it with `ColumnAttachment.AddColumnAttachment(doc, column, floor, 1, ColumnAttachmentCutStyle.None, ColumnAttachmentJustification.Minimum, 0)` after the slabs exist.
- Choose the slab by **point-in-sketch** of the column centre (even-odd over all sketch loops), top within [column top − 300 mm, + 60 mm]. Choosing by bounding box attached 12 of 113 columns to the wrong slab and produced "can't maintain attachment" warnings.
- Skip columns with a column above (their top is inside the joint), and columns with no slab over the centre (list them).
- Re-run after a slab is rebuilt (new element id drops the attachment). Add this to `building-logic.md` §7 "changes ripple".
- API: `GetColumnAttachment(col, 1)`, `RemoveColumnAttachment(col, 1)`.
- Script: `scripts/revit/attach_top_columns.cs` (re-runnable, `limit` per call).

### 6.2 Cross-check against plans and the table
`columns.md` B5b/B6 are `[THEORY]`. What ran on RSUD:
- Drawing side: column outlines from the plan vectors per storey (rects and closed polylines of the column line width inside the grid area), centroid, width, height.
- Model side: export of id, mark, type, bbox, base/top.
- Match nearest within 700 mm per storey; report missing in model, extra in model, size different, **rotated** (b and h swapped), position off > 30 mm.
- User rule: the **table size governs** over the drawn outline; the plan governs position and rotation.
- Found: one type rotated on six columns, one grid position with the wrong type on five storeys, one type with the wrong section.
- Extend `audit_columns.cs` with the model export in the fixed format; add `scripts/columns_vs_drawing.py`.

### 6.3 Lift pits and separators
Add to `foundations.md` / a short `lifts.md` note: lift sheets give (a) pit level, (b) a separator ring beam at mid-storey on the shaft walls, (c) a steel divider beam between two cars at each floor and mid-storey, (d) floor ring beam sizes that may conflict with the floor plans (plans kept on RSUD, conflict logged). Place rings on the shaft wall line taken from the model's shaft openings, not from the sheet's grid names.

---

## 7. Batch geometry correction (P2-1) `[VERIFIED RSUD]`

When calibration or a revision moves many elements (RSUD: 562 beams, then 147 slabs):
1. Export the element set to a file (fixed format, §9.4).
2. Compute moves outside Revit; write a moves file (id, end index, new coordinates, reason).
3. Show the user the size of the change and ask (RSUD answers: "Move all ~540", "Re-snap slab edges now").
4. Apply in chunks reading the file with `File.ReadAllLines`; never inline large data in a script.
5. After `LocationCurve.Curve = …` on a beam, **restore the end offsets** (`STRUCTURAL_BEAM_END0/1_ELEVATION`): setting the curve resets them.
6. Ripple: slabs resting on moved beams. Floors cannot be sketch-edited through the API in this setup: build a new floor with `Floor.Create(doc, loops, typeId, levelId)`, copy offset / structural flag / Mark / Comments, delete the old one. Beam joins come back by themselves. Element ids change: update anything that refers to them (column attachments, logs).
7. Overlapping slabs after a rebuild: cut with `BooleanOperationsUtils` (difference with a cutter extruded from the other slab's top face) or leave a 20 mm notch where the overlap has zero volume.
8. Re-run every audit; keep the before file (`beams_before_realign.txt`) so the change can be reviewed or reversed.

Also for adding single beams: `ElementTransformUtils.CopyElement(doc, templateId, XYZ.Zero)` from a beam on the same level, then set curve, type, reference level (`INSTANCE_REFERENCE_LEVEL_PARAM`), offsets, Mark, Comments. Creating framing from scratch through the bridge was less reliable.

---

## 9. Bridge and environment (P1-3, P2-4) `[VERIFIED RSUD]` unless tagged

Merge both `revit-api-and-automation.md` files into `shared/references/revit-bridge.md` and add:

### 9.1 Timeouts
- A reported timeout was **usually slowness**, not a dialog: the script had completed. Rule: after a timeout, wait, **re-query the state**, and only then decide. Never re-run a write blindly.
- The next call can return the **previous** script's result. Start reports with something that identifies the script (a label, the counts it should produce).
- Long loops with `document.Regenerate()` inside (wall moves, joins) are the slow ones. Batches of 4 host-wall moves ran normally; one script with 5 moves, 5 end edits and a new wall reported a timeout and had completed.

### 9.2 Transactions and partial commits
- The bridge wraps the script in one transaction. If the script **catches** an exception and returns a string, everything done before the exception **is committed**. Example: type parameters were changed, then a collector threw; the parameter change stayed. Either let the exception escape (rollback) or order the script so reads and checks come before writes, and always read back.
- Values read inside the same script after a change can be stale (`Wall.Orientation` after `Flip()`, `Flipped`). Read back in a **separate call**.
- `[OPEN]` `Wall.Flip()` on curtain walls toggled `Flipped` while `Orientation` did not change, and the states looked inconsistent between calls. Do not rely on `Orientation` to decide the exterior side of a curtain wall; verify in a plan view.

### 9.3 Revit 2026 API facts met
- `ElementId.IntegerValue` does not exist: use `.Value`, or compare `Category.Id` through `OfCategory(BuiltInCategory…)`.
- `FilteredElementCollector.OfClass(typeof(Mullion))` throws; use `OfCategory(OST_CurtainWallMullions)`.
- `Mullion.Lock` getter throws when `Lockable` is false.
- `Substring(0, n)` on short strings throws: always `Math.Min`. This aborted a floor rebuild batch.
- A collected list that contains an element deleted earlier in the script throws "referenced object is not valid": re-query.
- `document.Create.NewFootPrintRoof(curves, level, type, out modelCurves)` then `set_DefinesSlope(curve,false)`, `ROOF_LEVEL_OFFSET_PARAM`; `NewOpening(wall, p1, p2)`; `Wall.Create` with a profile; `ColumnAttachment.*`; `ImageExportOptions`; `ReferenceIntersector` with links: all work through the bridge.

### 9.4 Which document, which model
- Two models were open (STR and ARS, STR also linked into ARS). **The active document changed between sessions** without notice. Every script that writes should print `document.Title` and the skill should check it against the package being worked on before the first write.
- From ARS, read STR through `RevitLinkInstance.GetLinkDocument()`; it cannot be modified from there. Structural fixes requested while ARS is active must be queued or the user asked to switch.
- **Fixed export formats** (pipe-separated, one element per line, written to `<log>\exports\`): beams `id|mark|family|type|x0|y0|x1|y1|zmin|zmax|refLevel|b|h|L/A|group|comments`; columns and floors likewise. All Python checks read these; define them once in the shared reference.
- State one coordinate conversion per project (plan mm ↔ internal feet) in the project log and pass it to scripts as two constants; the handed-over C# scripts take `OFFX/OFFY`.

### 9.5 Cloud session with a device bridge (new environment)
The RSUD work ran from a cloud workspace linked to the user's PC. Add an environment section:
- PDFs are **staged** to the workspace; results are **committed** back. A commit can silently write a stale copy: wait a few seconds after writing, then verify sizes with a directory listing. One doc write was lost this way.
- Staged copies are snapshots: re-stage a doc before editing it if another agent may have written.
- File names with `~` are refused by staging. Workaround used: `File.Copy` through a Revit script into the project's exports folder under a clean name; tell the user.
- No package installs in the workspace: scripts must run on poppler + pdfplumber + Pillow + numpy as installed.
- Large script inputs/outputs go through files on the device (`File.ReadAllLines`, `File.WriteAllText`), then stage.

---

## 10. Process and reporting (P2-3)

### 10.1 Project protocol hooks
The project had firm rules the skill knows nothing about: a timelog row after every request with the real time, a status board, package docs with append-only sections per agent, a fixed closing line. Add to both SKILL.md files (§1 Step 0):
> If the project defines its own process (instructions file, status board, timelog), read it first and follow it; it overrides the skill's defaults for logging and reporting. Record where the project log lives.

And to `project-setup.md`: when several agents work on one model set, each package has an owner; another agent may work in it only on the user's direct instruction, writes its own dated section in that package's doc, and never rewrites the owner's sections.

### 10.2 Reporting rules that the user reinforced
- Lead with the outcome; then what changed; then what was not checked; one next step.
- State own errors plainly with their effect (wrong slab chosen by bounding box; audit tested columns only).
- "Verified" needs a method: say ray test, read-back or user screenshot. If the view could not be checked (user moved it), say so.
- For not-drawn elements added on instruction: say it is not on the drawings in the same breath.

### 10.3 SKILL.md "User working preferences": additions
- "Clean" means: no element shows through another (column heads through slabs, structure through glass), no dark gaps between a window and its wall, corners closed. These are checkable; add them to the review route.
- The user corrects by screenshot. Expect one class of defect per screenshot and scan the whole model for it (already a rule; the facade pass confirms it: 8 host walls and 9 glass walls were fixed from one screenshot).
- When the user asks for a pass "on the rest", produce the audit file first, fix by rule, and list what was left with the reason.

---

## 11. Suggested file-level work list

**shared/**
- `scripts/pdf_calibrate.py`: `bubbles`, `check`, `--save`; PyMuPDF fallback.
- `scripts/tags.py`, `tag_check.py`, `edge_test.py`, `glyph_labels.py`, `sheet_diff.py`, `overlay.py` (model beams drawn on a sheet crop).
- `scripts/revit/export_view.cs`, `view_pick_rays.cs`, `ray_first_hit.cs`, `export_elements.cs` (fixed formats).
- `references/revit-bridge.md` (merged, with §9), `assets/examples/addendum-review-template.md`.
- `tools/sync_shared.py`: include the new files; `check_skill.py`: fail on a route without file and on a reference without status tags.

**str-to-revit**
- `SKILL.md`: route `revise`; rule "tags decide the type"; §"when the user points" → shared procedure; protocol hook.
- `references/beams.md`: B2a tag rule; B6 three checks; field notes (wrong level, merged spans, restore end offsets).
- `references/columns.md`: tops/attachment; cross-check procedure promoted from `[THEORY]`.
- `references/grids-and-levels.md`, `drawing-interpretation.md`: bubbles; glyph tags; renders; reissued sheets shift.
- `references/building-logic.md` §7: attachments and ids after rebuilds.
- `references/foundations.md` or new `lifts.md`: lift pits and separators.
- `references/model-validation.md`: new checks with thresholds.
- `scripts/revit/attach_top_columns.cs`; `audit_columns.cs` export side; `scripts/columns_vs_drawing.py`.
- `workflows/`: new `revision-workflow.md`; batch correction steps in `element-modeling-workflow.md`.
- `assets/field-reports/2026-12-02-rsud-cakung-calibration-tags-addendum.md`: this brief, trimmed.

**ars-to-revit**
- `SKILL.md`: routes `facade`, `revise`; protocol hook; framing ownership question at setup.
- `references/facade.md` (new, §4); `walls.md` pointer and audit lines; `roofs.md`: skylights (§8.2), RFI-roof convention; `model-validation.md`: coverage check, category rule; `drawing-interpretation.md`: §8.3; `building-logic.md` §5: clearance numbers.
- `scripts/revit/audit_facade.cs`, `host_to_glass_plane.cs`, `audit_coverage.cs`.
- `assets/field-reports/2026-12-02-rsud-cakung-facade-skylight.md`.

**Status tags.** Use `[VERIFIED RSUD 2026-11-27]` / `[VERIFIED RSUD 2026-11-30]` so the date of evidence is visible; keep `[EXPERIMENTAL RSUD]` for thresholds (60 mm, 300 mm, 700 mm, 900–1000 mm, 30 % overlap).

---

## 12. Tests to add (planted faults)

HANDOFF step 2 asks for a test model with planted faults. Faults that occurred for real on RSUD:

| Fault | Check that must catch it |
|---|---|
| Sheet calibrated 100 mm off in one axis | calibration `check` residuals; edge test offsets all one-sided |
| Beam with the neighbouring tag's type | tag check |
| One beam spanning two tags | tag check (two tags on one beam) |
| Drawn span with no beam | reverse check |
| Beam on the wrong reference level | level vs z audit |
| Column rotated 90° | columns vs drawing |
| Top column 50 mm proud of the slab | column-top audit |
| Column attached to the wrong slab | warnings + point-in-sketch |
| Window strip 150 mm in front of its wall | facade audit `d ≠ 0` |
| Wall with no opening behind a strip | facade audit |
| Strip through an edge beam | facade audit with framing |
| Corner with a 180 mm gap | facade audit end gaps; diagonal ray |
| Enclosed room with no roof | coverage check |
| Sloped glazing with no grid on a vault | panel count 1 and flat bbox |

---

## 13. What is still not known

- Why an embedded curtain wall did not follow its host, and why `Flip()` / `Orientation` behaved inconsistently (§4.1-4, §9.2).
- Whether the 60 mm / 300 mm / 700 mm thresholds hold on another project.
- Splitting long curtain walls at columns by script; floor finishes following moved walls.
- Facade audit against beams and slab edges on every face was proposed on RSUD but not yet run.
- Energy export of a basic glass roof as a skylight.
- None of the repo's own scripts (`check_connectivity.cs`, `audit_columns.cs`, `audit_roof.cs`, `find_duplicates.cs`) were run in these sessions; the RSUD work used its own scripts, now in the handover folder.
