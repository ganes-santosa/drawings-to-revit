# Envelope — wall skins around the structure (hide columns, beams and slab edges)

> Legend: `[VERIFIED RSUD-ARS 2026-12-02]` run on the RSUD Cakung architecture model by the modelling agent and read back (twice, on a tower), not re-run here · `[EXPERIMENTAL RSUD-ARS]` one project's numbers · `[THEORY]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 · Source: `assets/field-reports/2026-12-02-rsud-cakung-ars-floors-envelope.md` §6. RSUD preferences are defaults for when the drawings and the user are silent.
> Basic walls: `walls.md`. Glass in or in front of these walls: `facade.md` (same clearance idea, measured for glass). Bridge behaviour: `revit-bridge.md`.

## 1. Scope
Replacing storey-by-storey leftovers on a tower or block with a clean exterior wall skin that hides columns, edge beams and slab edges. The skin follows what the elevations and sections show; where they are silent about the exact plane, the plane comes from the structure (below) and is flagged as derived.

## 2. Procedure `[VERIFIED RSUD-ARS 2026-12-02]`
1. **What is there:** `get_selected_elements`; list type, extents and inserts (`FindInserts`) of every selected wall and of the neighbours that touch the faces. Record the geometry as numbers before anything is deleted.
2. **Structure extents in the tower box, per storey:** column faces, edge-beam faces, slab edges, roof slab and upstand top (**three categories, name the ones tested**: `model-validation.md`). Probe which sides have floor beyond the face (a short vertical `IntersectWithCurve` on the slab solids at each level): that tells which faces are exterior on which storeys.
3. **Wall line = outermost structural face + clearance + half the wall width.** Clearance 5–25 mm was used `[EXPERIMENTAL RSUD-ARS]`. Location line Wall Centerline, joins disallowed at both ends. Provenance `DERIVED` (from STR faces) unless a dimension is drawn.
4. **Delete the old pieces first, then create.** A pilot wall created while the old pieces existed overlapped them by 3 mm and raised a modal dialog. Deleting is destructive: show the list and ask (SKILL.md §3.10).
5. **Trim the neighbours one wall per call. Disallow the join at an end before moving it** (`WallUtils.DisallowWallJoinAtEnd`): auto-join pulled two ends back to the old corner.
6. **One wall per storey per face** by default (user preference on RSUD: continuous multi-storey walls were rejected; ask on another project).
7. **Move hosted or face-mounted items with the face** (signage, lights): they do not follow.
8. **Verify:** read back lines and heights in a separate call; `scripts/revit/ray_first_hit.cs` from outside: a wall is hit first on every storey, never a column, beam or slab edge; corners closed (diagonal ray).

## 3. API lessons `[VERIFIED RSUD-ARS 2026-12-02]`
- **Never reuse the `Curve` of a wall deleted in the same call:** `Wall.Create` threw "managed exception" and the transaction committed the delete only. Rebuild lines from numbers.
- **Unexpected dialog: ask the user to press Cancel, not OK,** then count what committed. Both outcomes occurred (a commit after one, a rollback after another).
- Arc walls (round column covers): `Arc.Create(center, r, a0, a0 + π, X, Y)`; check the exterior face with `HostObjectUtils.GetSideFaces(wall, ShellLayerType.Exterior)` and `Flip()` after Regenerate.
- Curtain grids on these walls: `AddGridLine`, then `CurtainGridLine.AddMullions(segment, type, true)` one segment per call; a grid line on the corner of an arched profile looped dialogs.

## 4. Failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| Modal dialog when placing the new skin | New wall overlapped an old piece by 3 mm | Delete the old pieces first | [VERIFIED RSUD-ARS 2026-12-02] |
| Old wall gone, new wall missing | Reused the deleted wall's Curve; exception after the delete committed | Record numbers first; build lines from numbers | [VERIFIED RSUD-ARS 2026-12-02] |
| Trimmed end jumps back to the old corner | Auto-join | Disallow the join at that end before changing the curve | [VERIFIED RSUD-ARS 2026-12-02] |
| Column or beam shows through on one storey | Plane taken from one storey's faces | Faces per storey; outermost governs | [VERIFIED RSUD-ARS 2026-12-02] |
| Signage left floating after the wall moved | Face-mounted items do not follow | Move them with the face | [VERIFIED RSUD-ARS 2026-12-02] |

## Related
`walls.md`, `facade.md`, `building-logic.md` §5, `signage.md`, `model-validation.md`, `revit-bridge.md` §5, §8.
