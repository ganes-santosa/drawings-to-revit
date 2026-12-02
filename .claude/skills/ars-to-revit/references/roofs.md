# Roofs — roof types, footprint roofs, slopes, flat decks (OST_Roofs)

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 · Revit tested: none in this skill's own sessions; §C from the RSUD field report (`assets/field-reports/2026-12-02-rsud-cakung-facade-skylight.md` §8).
> Order of work: `workflows/element-modeling-workflow.md`. Supports: `building-logic.md` §2.8. Types: `types-and-materials.md`.

## 1. Scope
Pitched (hip/gable) footprint roofs, flat roof decks, roof openings. Glazed roofs and skylights (§C). Covers over rooms the drawings leave open (§D). Not here: roof steel/trusses (STR skill), canopies (parked, `assets/legacy/`).

---

## A. Types
### A1. Where
Roof plan (`RENCANA ATAP`, `DENAH ATAP`, `TOP ATAP`), sections (pitch per face, eave/ridge levels), roof details (covering + battens), elevation finish legend (GK01 tile …).
### A2. Extract
covering code · material · modelled thickness · pitch per face (degrees or rise/run) · eave level · ridge / top level · overhang · source.
### A3. Catalog
One type per covering build-up, named `GK01 - Atap Genteng Keramik 120mm` `[IMPORTED KPwBI-ARS]`.
### A4–A5. Make the types
Duplicate an existing `RoofType`; set layer width/material via `CompoundStructure` `[IMPORTED KPwBI-ARS]`.
### A6. Gate
Thickness/material read back.

---

## B. Placement
### B1. Where
Roof plan outline (eave line), section pitches **per direction** (they can differ: 34.9° vs 29.4° on KPwBI Penunjang), truss geometry from STR (eave tip, ridge, slope per face; purlin top = roof underside) `[IMPORTED KPwBI-ARS]`.
### B2. Instance table
mark · type · footprint loop(s) (outer + openings) · base level + offset · slope per edge (by coordinates) · cutoff level · supports · source · provenance.
### B4–B5. Revit procedure `[IMPORTED KPwBI-ARS]`
- `doc.Create.NewFootPrintRoof(CurveArray, level, roofType, out ModelCurveArray)`; an inner loop = opening.
- Per edge: `roof.set_DefinesSlope(mc, true)` and `roof.set_SlopeAngle(mc, rise/run)` (**rise/run, not radians**).
- **Assign slopes by curve coordinates, not by index** (the profile order differs from the input order).
- **The sketch plane is the roof underside; thickness is added upward** (vertical thickness = t / cos(pitch)). Offset the base so the top matches the section.
- `Regenerate` before reading bounding boxes; probe heights with a downward `ReferenceIntersector`.
- Flat top on a hip (KPwBI Penunjang): Cutoff Level at TOP ATAP minus the thickness/cos correction (356 mm there) leaves an opening exactly at the deck lines; fill with a 200 mm concrete deck at TOP ATAP, a coping ring and finials.
- Swapping to a type of another thickness: adjust the base offset by the difference to keep the top surface.
- The user wants roofs editable: build FootPrintRoofs, not DirectShapes.
- `[LIMIT]` `ROOF_CURVE_OVERHANG` BuiltInParameter absent in 2026: use object methods (`FootPrintRoof.get_Overhang`) `[IMPORTED STR]`.
### B6. Verification
Bounding-box z of eave and ridge vs section; slope per face read back; roof underside vs truss/purlin top (STR); 3D image vs elevation.

---

## C. Glazed roofs and skylights `[VERIFIED RSUD 2026-11-30]`
- **Who owns the framing: ask at setup.** If STR models the steel frame of a glazed roof (arches, purlins), ARS models the glass only. Aluminium mullions on the same lines double the frame (user: "no need to make the glass framing, it's doubling up with the structural model's framing"). Record the owner of secondary framing in the project log.
- **Removing mullions:** set the roof type's Interior Type (both grids) to none; collect leftovers with `OfCategory(OST_CurtainWallMullions)` (`OfClass(typeof(Mullion))` throws).
- **"Clean glass" (no panel lines) on a curve: do not remove the grid of a sloped-glazing roof.** With no grid it becomes **one flat panel on the chord** and the vault is lost (RSUD: 537 m² curved became 476 m² flat at eave height). Use a **basic roof type with one glass layer** on the same extrusion. Consequence to tell the user and write in the package document: it is no longer sloped glazing, so an energy export will not treat it as a skylight by itself `[OPEN]`; keep the sloped-glazing type for the export if needed.
- **Check after any change to a glazed roof:** panel count and bounding-box height. One panel and a flat box on a vault = the vault was lost.
- **Walls under a vault** (sides and arched gables): curtain wall type with layout None (one panel per wall); gables as profile walls `Wall.Create(doc, IList<Curve> profile, typeId, levelId, false)` with an arc top 30 mm under the roof glass `[EXPERIMENTAL RSUD]`. This works for curtain wall types.
- **Deleting curtain grid lines:** set the type layout to None first (or they come back), then unlock (`CurtainGridLine.Lock = false`) and delete.
- When the drawings only hatch the faces as glass, put the wall plane on the structural posts' outer face and say it is an estimate (`LOW CONFIDENCE`).

## D. A room that needs a cover and has none on the drawings `[VERIFIED RSUD 2026-11-30]` (convention; a default, the user decides each time)
Found by the cover check (`model-validation.md` #15, `scripts/revit/audit_coverage.cs`). The rule stays "not drawn → not modelled": **list it and ask.** Stairs, shafts, atria and courtyards are legitimately open. Only when the user instructs to close it (RSUD: twice):
- element Mark `AR-RF-RFI-nn`, type named `… - RFI (atap tidak tergambar)`, top at the slab level of that storey;
- Comments: which sheets show nothing, that STR has no slab there, who instructed it and when, `LOW CONFIDENCE`;
- an RFI-ROOF list in the project log (and the package document, if the project has one);
- in every report, say it is not on the drawings in the same breath.

## Field notes and failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| Wrong faces sloped | Slopes set by curve index; angle in radians | Match curves by coordinates; rise/run | [IMPORTED KPwBI-ARS] |
| Roof too high by its thickness | Sketched at the eave top | Sketch plane = underside; offset by t/cos | [IMPORTED KPwBI-ARS] |
| Roof top read as glazed skylight | Identity from hatch alone | Say it is an inference; ask | [IMPORTED KPwBI-ARS] |
| Glass vault became flat | Grid removed from a sloped-glazing roof on a curved extrusion | Basic roof type with a glass layer (§C) | [VERIFIED RSUD 2026-11-30] |
| Glazed roof frame drawn twice | ARS mullions on the STR steel lines | Ask who owns the framing; glass only (§C) | [VERIFIED RSUD 2026-11-30] |
| Curtain grid lines come back after deleting | Type layout still set | Layout None first, unlock, delete (§C) | [VERIFIED RSUD 2026-11-30] |
| Corridor or room open to the sky | No roof or slab drawn above; nobody checked | Cover check; list and ask; RFI cover only on instruction (§D) | [VERIFIED RSUD 2026-11-30] |

## Related
`building-logic.md`, `project-setup.md` §6 (STR link), `types-and-materials.md`, `facade.md`, `model-validation.md`.
