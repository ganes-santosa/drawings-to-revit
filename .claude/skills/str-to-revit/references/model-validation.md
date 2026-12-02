# Model validation — programmatic checks of model vs drawings

> Legend: SKILL.md §8 · Last reviewed: 2026-12-02 · checklist from KPwBI; RSUD audits; checks 24–30 from the RSUD field report 2026-12-02 (Python tools self-tested, thresholds `[EXPERIMENTAL RSUD]`)

**Rule for every audit `[VERIFIED RSUD 2026-11-30]`:** an audit that tests "the structure" names the categories it tested. Columns, beams and slab edges are three tests. The report lists the categories **not** tested. (A facade pass reported "clear of the structure" after testing columns only; two window strips ran 267 mm into edge beams.)

## 1. Purpose and scope
The check catalogue used by `workflows/quality-control-workflow.md`. Prefer numbers over eyeballs.

## 2. Check catalogue
| # | Check | Method | Tolerance / pass | Status |
|---|---|---|---|---|
| 1 | Warnings | `document.GetWarnings()` grouped by `GetDescriptionText()` | 0 unexplained | [IMPORTED KPwBI] |
| 2 | Marks | none blank, none duplicated per category (`scripts/revit/find_duplicates.cs`) | 0 | [IMPORTED KPwBI]; script [THEORY] |
| 3 | Duplicates | same type, collinear, overlapping; placed twice (same type + bounding box ±10 mm, `find_duplicates.cs`, run after every retried batch) | 0 | [IMPORTED KPwBI]; script [THEORY] |
| 4 | Clashes | **bounding-box** overlap (floors, foundations, framing) | explained only | [IMPORTED KPwBI] |
| 5 | Column continuity | each stack continuous base→top (gap/overlap > 5 mm), stack shift > 20 mm, free tops (`scripts/revit/audit_columns.cs`); lands on cap/support (`check_connectivity.cs`) | no gaps | [IMPORTED KPwBI]; script [THEORY] |
| 6 | Beam top vs slab SFL | beam top = SFL above, or step wall; under metal deck SFL−t | per level | [IMPORTED KPwBI] |
| 7 | Free ends / unsupported edges | list; each is drawn cantilever / joint face / void edge | documented | [IMPORTED KPwBI] |
| 8 | Counts vs tables | piles, caps, members per mark/type | exact | [IMPORTED KPwBI] |
| 9 | Position vs calibrated vectors | compare faces/locations to PDF line pairs | ≤16 mm noise; investigate >30 mm | [IMPORTED KPwBI] (script not preserved) |
| 10 | Expansion joints | nothing crosses | 0 crossings | [IMPORTED KPwBI] |
| 11 | Existing/demolished/new | anything "attached to nothing" confirmed | resolved | [IMPORTED KPwBI] |
| 12 | LOW CONFIDENCE review | filter Comments contains text; list | all listed | [IMPORTED KPwBI] |
| 13 | Y-justification / solid vs location | bbox centre vs LocationCurve | <1 mm lateral | [IMPORTED KPwBI] |
| 14 | Family/type vs schedule | type dims vs schedule | exact | [THEORY] |
| 15 | Level/grid read-back | elevations & endpoints vs tables | ≤0.5 mm | [THEORY] |
| 17 | **Connectivity (nothing floats)** | `scripts/revit/check_connectivity.cs`: connected-end rule (column bbox ±20 mm, or on another beam within half-width + 30 mm and between its ends); column bases on foundation/column/beam/wall; same floor only (height overlap), column must reach the beam soffit; `CANTILEVER` excluded | 0 unexplained | rule [VERIFIED RSUD]; this script [THEORY] |
| 19 | **Slab audit per level** | the 12 checks in `slabs.md` B6 (warnings, overlap, corner steps, U-caps/slivers, empty holes, short edges, beams outside slab, beam faces past slab edge, free ends / OV tips, framed panels without slab, beam end offsets, edge beam vs outline) | 0 / user-accepted list | checks [VERIFIED RSUD]; thresholds [EXPERIMENTAL RSUD]; scripts RSUD-specific |
| 20 | **Beam end offsets** | read back STRUCTURAL_BEAM_END0/1_ELEVATION of every beam; ≠ the expected offset for the beam's SFL zone, except drawn steps/upstands | 0 | [VERIFIED RSUD] (per-zone rule [THEORY]) |
| 18 | **Beam audit per floor** | free ends (cantilever tips vs others, listed), collinear overlaps > 50 mm, duplicate marks, beams through a column interior, long unsupported spans, LOW CONFIDENCE count (`beams.md` B6) | 0 / user-accepted list | audit [VERIFIED RSUD]; thresholds [EXPERIMENTAL RSUD]; script not in repo yet |
| 21 | **Roof framing audit** | `scripts/revit/audit_roof.cs`: member ends on another member's line or a support, in 3D (arcs split into segments), including the members of Revit trusses; short members; plus counts per truss, truss members on the drawn panel points and heel/ridge z vs sections (`roof-framing.md` B6) | 0 / user-accepted list | [THEORY] |
| 22 | **Roof support checks** | post bases on modelled beams/columns (plate + grout), post tops at the rafter centreline, no column through a roof member, every roof edge supported, every column top carries something, rod/brace ends read back (`roof-framing.md` B6) | 0 / user-accepted list | [VERIFIED RSUD] |
| 23 | **Continuous shafts** | one shaft per vertical run; beams not cut (volume before/after); only voided slabs cut (sketch point test); table in the project log (`slabs.md` B5c) | 0 duplicates | [VERIFIED RSUD] |
| 16 | Orphans | elements without Mark or on wrong level | 0 | [THEORY] |
| 24 | **Calibration self-check** | `pdf_calibrate.py check`: every bubble in the other rows/columns, plus a known on-grid element | ≤ 1 pt; ≤ 20 mm | [VERIFIED RSUD 2026-11-27] |
| 25 | **Tag check** | `beam_checks.py tag-check`: type ≠ tag, one beam under two tags, tag with no beam (`beams.md` B6) | 0 / accepted list; tag within 1000 mm sideways, ±150 mm along | [VERIFIED RSUD 2026-11-27] |
| 26 | **Edge test** | `beam_checks.py edge-test`: drawn face lines under each model beam; sideways offset | faces within 35 mm, coverage ≥ 75 %; one-sided offsets = calibration | [VERIFIED RSUD 2026-11-27] |
| 27 | **Reverse check** | `beam_checks.py reverse`: drawn face pairs with no model beam | 0 / accepted list; pairs 110–470 mm wide, ≥ 1.5 m | [VERIFIED RSUD 2026-11-27] |
| 28 | **Beam level vs z** | reference level of each beam vs its z range | 0 on the wrong level | [VERIFIED RSUD 2026-11-28] |
| 29 | **Columns vs plan and table** | `columns_vs_drawing.py check`: missing, extra, size, rotated, position (`columns.md` B5d) | match within 700 mm; size 60 mm; position 30 mm | [VERIFIED RSUD 2026-11-29] |
| 30 | **Column tops** | top-of-stack columns attached to the slab over the centre; none proud of the slab; list of columns with no slab above (`columns.md` B5c, `attach_top_columns.cs`) | 0 proud; 0 attachment warnings | [VERIFIED RSUD 2026-11-29] |

## 3. Reusable checker
Drawing side: `scripts/pdf_calibrate.py`, `beam_checks.py`, `columns_vs_drawing.py`, `plan_crop.py` (each with `--selftest`). Revit side: `scripts/revit/export_elements.cs` writes the fixed export files they read (`revit-bridge.md` §7) `[THEORY]` generic version of the RSUD exports. Planted-fault tests to run on a scratch model: `assets/examples/live-test-plan.md`.

## 4. Failure cases
| Symptom | Cause | Fix |
|---|---|---|
| Edge test flags 30–80 mm on hatched frames | Line-weight/drafting noise | Judge against drawing; not a model error `[IMPORTED KPwBI]` |
| All checks pass, model still ±100 mm off | Checks and placement shared one wrong calibration | Check 24 first; nothing else counts until it passes `[VERIFIED RSUD 2026-11-27]` |
| "Clear of the structure" was wrong | Audit tested one category | Name the categories tested and not tested `[VERIFIED RSUD 2026-11-30]` |

## 5. Related
`workflows/quality-control-workflow.md`, element files §Verification.
