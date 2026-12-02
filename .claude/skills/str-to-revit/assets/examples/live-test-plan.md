# Live test plan — run when Revit + MCP are available

Purpose: promote `[THEORY]` items to `[VERIFIED …]`. Use a **scratch project**, one element each, read back, then delete. Record Revit version/tool; update the referenced file + `lessons-learned.md` + `DEVLOG.md`. Do not promote without an inspected result.

| P | Test | Pass criterion | Updates |
|---|---|---|---|
| 1 | Tool discovery + probe script (`revit-bridge.md` §2) | Version, counts returned | revit-api-and-automation (environment record) |
| 2 | Transaction semantics: create+delete a model line; error → rollback? | Behaviour documented | revit-bridge §5 |
| 3 | Units: place line of 1000 mm, read back length | 1000 mm ±0.01 | project-setup |
| 4 | Levels/grids create + read back | exact | grids-and-levels |
| 5 | List structural families/types; duplicate a beam type + set b,h in separate call | type dims as set | revit-families |
| 6 | Beam: NewFamilyInstance, Z justification Top + offsets, Y_JUSTIFICATION=1; check bbox centre vs location | <1 mm | beams |
| 7 | DisallowJoinAtEnd; join behaviour at column | no notch | beams |
| 8 | Column: base/top level + offsets, rotation | positions as set | columns |
| 9 | Floor.Create with opening; thickness type; top offset | area, top elev | slabs |
| 11 | Foundation: native `Footing` vs DirectShape extrusion | both created | foundations |
| 12 | `document.GetWarnings()` extraction + bbox clash helper | works | model-validation |
| 13 | Selected-elements tool; view creation (plan, 3D with section box) | works | api / troubleshooting |
| 14 | End-to-end pilot on a real drawing sheet (user supplies PDF) | QC passes | all |

## Planted faults (scratch model + one calibrated sheet)
Faults that happened for real on RSUD (field report 2026-12-02). Plant each one, then the named check must list it. The Python side of these checks is covered by each script's `--selftest`; the Revit side and the generic `export_elements.cs` are not yet run.

| P | Planted fault | Check that must catch it |
|---|---|---|
| 20 | Sheet calibrated 100 mm off in one axis | `pdf_calibrate.py check` residuals; edge-test offsets all one-sided |
| 21 | Beam with the neighbouring tag's type | tag check `MISMATCH` |
| 22 | One beam spanning two tags | tag check `TWO_TAGS` |
| 23 | Drawn span with no beam | reverse check |
| 24 | Beam on the wrong reference level | level vs z (model-validation #28) |
| 25 | Column rotated 90° | `columns_vs_drawing.py check` `ROT` |
| 26 | Top column 50 mm proud of the slab | column-top audit (#30), `attach_top_columns.cs` |
| 27 | Column attached to the wrong slab | warnings + point-in-sketch |
| 28 | `export_elements.cs` beams / columns / floors | files parse in `beam_checks.py`, `columns_vs_drawing.py` |
| 29 | `export_view.cs` + `view_pick_rays.cs` on a known element | ray names that element |

