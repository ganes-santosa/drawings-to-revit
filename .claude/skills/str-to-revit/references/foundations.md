# Foundations — isolated, strip, raft, pile caps, piles (OST_StructuralFoundation)

> Legend: SKILL.md §8 · Last reviewed: 2026-11-20 · Revit tested: 2026 (KPwBI, DirectShape convention); native foundation families untested

> Order of work: `workflows/element-modeling-workflow.md` (Stage A types → gate → Stage B placement → gate). Restructuring this file into the A/B layout of `columns.md` is pending `[OPEN]`.
> Support and connectivity rules (nothing floats): `building-logic.md` — read it before placing.

## 1. Purpose and scope
Foundation identification, levels, and modelling. Pile design/capacity is out of scope.

## 2. Drawing conventions
Foundation plan: footing/cap marks, pile symbols (type by glyph/letter), pile tables (type, diameter, Leff/length, count), strip footing widths, raft outlines; sections give depths and top levels; check "Eksisting/Existing" status and whether elements belong to demolished structures.

## 3. Required inputs
Type/mark, plan size and position, top and bottom levels (often missing), pile type, diameter, length (Leff from cap soffit), count per cap, concrete cover/blinding if modelled.

## 4. Interpretation method
- Cross-check pile counts by type against the sheet table (KPwBI matched exactly after glyph identification) `[IMPORTED KPwBI]`.
- Missing cap top: set to column base / beam soffit rule, flag `LOW CONFIDENCE`; confirm (columns.md §4.3).
- Existing vs demolished vs new per element; ask when a cap is "attached to nothing" `[IMPORTED KPwBI]` (4 caps of a demolished canopy).

**Lift pits: follow the drawings.** Often the pile caps under a lift pit sit at the pit underside, with the piles lowered and the columns extended down (RSUD: −1900; there the user applied it as building logic) `[VERIFIED RSUD]`. But **if the drawings do not show it, do not model it that way**: use the drawn cap level and, if the pit seems to clash with it, log a question with sheet and page instead of moving anything (user rule, 2026-11-25).

**Lift sheets: four things to read** `[VERIFIED RSUD 2026-11-28]` (modelled from the addendum lift sheets; RSUD conventions are defaults, the drawings decide): (a) the pit level; (b) a **separator ring beam at mid-storey** on the shaft walls; (c) a **steel divider beam between two cars** at each floor and at mid-storey; (d) floor ring-beam sizes, which may conflict with the floor plans (RSUD: plans kept, conflict logged; ask on another project). Place the rings on the **shaft wall line taken from the model's shaft openings**, not from the sheet's grid names: lift sheets can use grids and levels that do not exist in the building (`workflows/revision-workflow.md` step 4).

## 5. Revit procedure
1. **Company convention: DirectShape in category Structural Foundations** `[IMPORTED KPwBI]`. Native option (Isolated/Wall Foundation, Foundation Slab families, `NewFamilyInstance` with `StructuralType.Footing`) `[THEORY]` — prefer native families where the project provides them; ask.
2. Two groups per foundation: `PONDASI <type> <grid> - PILE CAP` and `... - TIANG BOR`; marks `PC-<type>-<grid>`, `TB-<type>-x/y` `[IMPORTED KPwBI]`.
3. DirectShape: `DirectShape.CreateElement(document, new ElementId(BuiltInCategory.OST_StructuralFoundation))` + `SetShape` with solids from `GeometryCreationUtilities.CreateExtrusionGeometry` `[IMPORTED KPwBI for extrusion approach; exact code not preserved]`.
4. Pile length = Leff from cap soffit.
5. Delete a foundation by deleting its group: `document.Delete(group.Id)` `[IMPORTED KPwBI]`.

## 6. Verification
Counts per type vs table; plan positions vs calibrated drawing; cap top/bottom vs documented levels; no overlapping caps; every column lands on a cap.

## 7. Failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| Orphan caps | Existing plan included demolished frame | Ask; model from the correct (new) sheets | [IMPORTED KPwBI] |
| Pile type miscount | Glyph confusion A/B/C | Cross-check table | [IMPORTED KPwBI] |

## 8. Related
`columns.md`, `revit-families.md`.
