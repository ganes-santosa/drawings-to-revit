# Loose custom furniture — from the detail to a placed Furniture family (OST_Furniture)

> Legend: `[VERIFIED src]` `[IMPORTED ARS]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` `[CONTESTED]` (SKILL.md §7).
> Last reviewed: 2026-12-15 · Revit tested: T-1 and the three SF-8 modules built, placed and read back.
> Route `loose`. Read with `casework-families.md` (the parts table and the build scripts are the same for both parts) and `drawing-interpretation.md`.
> Status: built from two real items of one set (BI Modern Office, 2026-12-15). Everything else is `[THEORY]` until run.

## 1. Scope
Furniture that stands on the floor, can be moved, and is drawn with its own detail: tables, benches, sofas, credenzas, planters, movable modules. Catalogue pieces bought as is (chairs, stools) are not built from drawings: keep the placeholder or a manufacturer family and say so.

## 2. Where the items are `[VERIFIED BI-MO 2026-12-15, drawings only]`
- A separate drawing list and folder next to the built-in one (BI Modern Office: `02. Loose Custom Furniture`, sheets FC.01 sofa, FC.02 meja, FC.03 credenza; codes SF-, T-, CR-, with `.C` for one building).
- Positions come from the loose-furniture page of the level layout plan. **Each page of a layout PDF needs its own calibration** from its own grid labels (the loose page sat 47 points higher than the built-in page: 2.9 m).

## 3. What differs from built-in
| Topic | Built-in | Loose |
|---|---|---|
| Category, template | Casework, `Metric Casework.rft` | Furniture, `Metric Furniture.rft` `[VERIFIED 2026-12-15]` |
| Template | Width / Depth / Height parameters, Left and Back planes | only the two centre planes and `Default Elevation`: parts are centred on the origin (the build script does it) |
| Placement | against its wall, fit check wall to wall | on the level at the plan position; no host; check overlaps with neighbours |
| Size | may be "verify on site" | as drawn |
| A set of movable modules | one item | **one family per module**, placed together (SF-8: bench, table and planter modules; "tiap modul bisa dilepas") |

## 4. Build `[VERIFIED 2026-12-15, Revit 2026]`
Same parts table and scripts as built-in (`casework-families.md` A5 "Parts table, version 2"), with `Metric Furniture.rft` in the `FAMILY` row. Shapes met so far:
- Straight table with legs, skirting blocks, modesty panels (T-1, 12 boxes).
- Trapezoid modules with mitred ends (`POLY`), a sloped upholstered backrest (`PROF`) cut at 45 degrees (`VOID`), rounded corners shared by two modules (half arcs: see the SF-8 note in `casework-families.md`).
- Rounded legs and tops (T-2, SF-2, SF-3): `ELEV` and `POLY` with radii. Not built yet `[THEORY]`.
- Foam and fabric are one solid with a material name; seams, piping and cushions are not modelled.
- Drawn but not furniture (power bars, TV, printer, plants): left out and listed.

## 5. Place `[VERIFIED 2026-12-15, BI Modern Office]`
1. Match existing placeholders to the plan first (position, length, facing). Replace only the ones that match, and only on the user's yes; report the ones that differ.
2. Place, rotate, read the bounding box, move by the difference (the origin is the centre of the nominal W x D box).
3. Check the orientation on the geometry, not only on `FacingOrientation` (T-1: modesty panel distance from the window edge).
4. A real piece deeper than its placeholder collides with what was tucked against it (T-1: bar stools 22 mm in). Report it; do not move other people's elements.
5. Modules of one set: place the centre piece, then each module against it and read the overall box (SF-8: 2100 x 2100 from six instances).

## 6. Open
Flexing, material colours, catalogue furniture policy per project, an audit script, loose items that vary by room (credenza lengths).

## Related
`casework-families.md` (parts table, edge cases) · `casework-placement.md` · `drawing-interpretation.md` · `lessons-learned.md` (`#families`, `#placement`)
