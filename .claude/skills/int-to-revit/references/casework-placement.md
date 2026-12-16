# Built-in furniture placement — against the wall, on the floor, checked for fit (OST_Casework)

> Legend: `[VERIFIED src]` `[IMPORTED ARS]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` `[CONTESTED]` (SKILL.md §7).
> Last reviewed: 2026-12-15 · Revit tested: one level-based instance placed and read back (CB-1 pilot, off the floor plate); positions against walls, the fit check and the audit are not tested.
> This file is **Stage B** of `workflows/full-modeling-workflow.md`. Families (Stage A): `casework-families.md`.

## 1. Scope
Place each catalogued item where the layout shows it and prove it fits the room as modelled. Walls, floors and ceilings themselves: `ars-to-revit`.

## B0. Starting from an existing model (upgrade, not a blank model) `[VERIFIED 2026-12-15, read-only inventory of one model]`
When furniture is already modelled (rushed, placeholder or generic), do this before B1:
1. **Inventory, read-only:** per category (Furniture, Casework, Generic Models, Furniture Systems, Speciality Equipment) list family : type, count, bounding box, host, Mark. Start the report with `document.Title`; other models may be open in the same Revit session and must not be touched.
2. **Match to the catalog:** existing family → drawing code, by name and size. Record `match` / `size differs` (both numbers) / `no code` / `drawn but missing`.
3. **Never delete or replace on your own.** Propose per code: keep, replace by the new family at the same position, or add. Ask before the first replacement; replace one, show it, then the class.
4. The existing position is a hint, not a source: the layout plan still decides (B1).

## B1. Where the positions are
Interior / furniture layout plans and enlarged room plans per level; interior elevations for mounting heights. Latest revision first. BI Modern Office: the `DENAH BUILT IN FURNITUR` page of each level's layout PDF, hexagon code tags at each item, 1:250 with grid dimensions (`drawing-interpretation.md` §2b) `[VERIFIED BI-MO 2026-12-15, one level seen, positions not extracted]`. Calibrate each sheet from its grid bubbles (`scripts/pdf_calibrate.py`) `[IMPORTED ARS]`.

## B2. Instance table
`mark | code | type | level | room | host wall id(s) | back-face line (x1,y1 → x2,y2) | insertion point | rotation | base height above FFL | drawn clear width of the recess | source sheet/page | provenance`.
The **host wall** is the wall the back of the item touches (rule 6 "built-in means it fits"), recorded even when the family is level-based.

## B2b. Clean the table before placing `[THEORY]`
- De-duplicate (the same item drawn on the level plan and the enlarged plan).
- Count per code vs the catalog and any furniture list; mismatches → RFI.
- **Fit check against the model, before placing:** wall-to-wall items: item width vs the modelled clear distance between finished wall faces; under-sill items: height vs sill; tall units: height vs ceiling. Tolerance `[OPEN]` (start at ± 5 mm, name the project when fixed). A misfit is listed with both numbers and asked; the item is not silently resized or moved.
- Position rule: back face on the finished wall face, side on the return wall where drawn so; otherwise by the drawn dimension from a grid or wall. Never snap to a grid for convenience.

## B4–B5. Revit procedure `[THEORY]`
1. Types passed the A6 gate and were created in an **earlier** call `[IMPORTED ARS]`.
- An existing model may keep its furniture on an oddly named level: the BI Modern Office model has all 432 furniture items on a level called `Ceiling Plan` at elevation 0. Read the level of the existing items; do not pick a level by name `[VERIFIED 2026-12-15]`.
2. Pilot one item: `doc.Create.NewFamilyInstance(point, symbol, level, StructuralType.NonStructural)`, rotate about Z, set the offset from the level; read back in a later call: location, rotation, level, offset, bounding box.
3. Place the rest, one level per call, try/catch per item, Mark + Comments (`<code> | <sheet> | <provenance>`) on every item; return `mark | id | result`.
- Wall-hosted alternative (only if chosen at A5): `NewFamilyInstance(point, symbol, wall, level, …)`; the host wall must exist in this model, not in a link `[THEORY]`.

## B5b. Audit and repair `[THEORY]`
Read-only script to write once the first items exist `[OPEN]`: per item, bounding box vs host wall face (gap or overlap), vs the floor top (floating or sunk), vs neighbouring walls, columns and other casework (clash), and vs the instance table (position, rotation). The audit names the categories it tested. Repair only what it lists; fix the class, not the instance.

## B6. Gate
Counts per code and level = instance table · every item touches its host wall and floor within tolerance · no clash with walls, columns, doors' swing area `[OPEN: how to test swings]` or other casework · duplicates 0 (`scripts/revit/find_duplicates.cs`) · warnings delta 0 or explained · every `LOW CONFIDENCE` and `IMPROVISED` item listed.

## Field notes and failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|

## Related
`casework-families.md`, `drawing-interpretation.md`, `revit-bridge.md`.
