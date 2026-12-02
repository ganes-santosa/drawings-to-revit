# Facade — curtain walls as window strips, storefronts and skins; host walls; clearance from the structure; corners

> Legend: `[VERIFIED RSUD 2026-11-30]` run on the RSUD Cakung architecture model by the modelling agent (read-back, ray test, user screenshot), not re-run here · `[EXPERIMENTAL RSUD]` one project's thresholds · `[THEORY]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 · Source: `assets/field-reports/2026-12-02-rsud-cakung-facade-skylight.md` §4. Most user corrections on 2026-11-30 were facade defects.
> Order of work: `workflows/element-modeling-workflow.md`. Basic walls: `walls.md`. Solid wall skins around the structure: `envelope.md`. Bridge behaviour and ray tools: `revit-bridge.md`. RSUD numbers are defaults for when the drawings are silent; the drawings decide.

## 1. Scope
Curtain walls used as window strips, storefronts and skins; the walls that host them; clearance from the linked structure; corners; the parapet above. Not here: door/window families (`openings-families.md`), glazed roofs (`roofs.md`), cladding, niches and cornices (parked).

## 2. Decide the situation before placing
| Situation | Model as | Host wall |
|---|---|---|
| Window strip in a masonry wall | curtain wall in the wall plane | wall in the **same plane**, with an opening the size of the strip |
| Storefront bay between columns | one curtain wall per bay, stopping at the column faces | none; piers at the columns if drawn |
| Skin in front of slabs and columns | curtain wall outside every structural face | none behind it, or ask (below) |

**Ask at setup, do not decide silently** (it came up three times on RSUD): full-height glass with a masonry wall behind it (storefront in front of a wall; skin with a wall 165–485 mm back). Options: keep both / remove the wall / cut openings. Record the answer in the project log.

Types: catalogue from the window schedule and elevations as for other types (workflow Stage A): one curtain wall type per drawn system (grid layout, mullion profile, panel). Mullion depth matters for clearance (rule 2).

## 3. Rules `[VERIFIED RSUD 2026-11-30]`
1. **One plane.** The glass line and the host wall's centre line coincide. A strip standing 60–240 mm in front of its wall shows as a dark gap around the frame; the user rejected every instance.
2. **Clear the structure.** The plane lies outside every structural face it passes: glass line ≥ face + half the mullion depth (60 mm for a 50 × 120 mullion); wall centre ≥ face + half the wall thickness + 3 mm `[EXPERIMENTAL RSUD]`. Faces to test, per storey: **columns, beams (edge beams) and slab edges: three tests** (`model-validation.md`). If flushness with the floors above and below conflicts with clearance, clearance wins and the step is reported.
3. **The wall has an opening behind the glass.** A curtain wall moved or created by the API is not embedded. Cut a rectangular opening: `document.Create.NewOpening(wall, cornerLow, cornerHigh)`; check with `wall.FindInserts(true, false, true, true)`.
4. **Moving a host does not move its glass,** even when the glass is listed as an insert of the wall (wall moved 90 mm, embedded curtain wall stayed) `[OPEN]` why. Move both, read both back in a separate call.
5. **Corners meet.** After any move, walls and curtain walls at a corner end on each other's line. Walls that were joined follow by themselves; walls that were not stay behind. Rule used: a cross wall whose end is 5–300 mm from the new line is taken to it `[EXPERIMENTAL RSUD]` (300 kept a wall that ended 431 mm short for another reason).
6. **What follows a wall move** (changes ripple): cross walls and partitions; the parapet above (same offset to the wall as before); the wall on the next storey if the facade is meant to be flush; floor finishes at the inner face `[OPEN]` (not done on RSUD).
7. **Storey by storey.** Column faces differ per storey (RSUD row J: 79 679, 79 666, 79 625 on three storeys). Compute the plane per storey, then choose one plane for a flush facade if the differences are small, and say which.
8. **Glass on a column line** (bays drawn between columns but modelled as one long curtain wall through them) is a clash by geometry: split per bay at the column faces. Split script `[THEORY]`; RSUD left these and listed them.
9. **Exterior side:** do not trust `Wall.Orientation` on curtain walls after `Flip()` `[OPEN]` (`revit-bridge.md` §5); check in a plan view.
10. When the drawings only hatch a face as glass, put the plane on the structural posts' outer face and say it is an estimate (`LOW CONFIDENCE`).

## 4. Procedure
1. **Table:** per glass element: mark · situation (§2) · level · line (plan mm) · extent · sill and head z · type · host wall mark · structure faces on that storey (columns / beams / slab edge) · required plane (rule 2) · source sheet · provenance.
2. **Pilot one strip:** place, cut the opening, read back, ray test (step 5).
3. **Place per storey.** One facade face per call.
4. **Audit:** `scripts/revit/audit_facade.cs` (read-only, writes one line per curtain wall to `<log>\exports\facade_audit.txt`): line, extent, z range; host candidates (parallel basic wall within 700 mm, overlapping ≥ 30 % of the length and in height) with offset `d`, thickness, opening yes/no; linked structure within 800 mm of the line **per category** `C:` columns, `B:` framing, `F:` floors, with min..max face and `CROSSES` when the line runs through a member; gap at each end to the nearest wall or curtain wall. The header line states how many members of each category were tested. Columns part `[VERIFIED RSUD 2026-11-30]`; framing, floors, opening and end-gap parts `[THEORY]` (added after the RSUD audit tested columns only and missed two strips 267 mm into edge beams). Bounding-box based: skewed walls are listed as not tested.
5. **Fix:** `scripts/revit/host_to_glass_plane.cs` `[VERIFIED RSUD 2026-11-30]` (8 hosts, 4 openings): config rows `host mark | new line | glass marks`; moves host and glass, cuts the opening if missing, takes cross walls to the line, appends the reason to Comments, reports warnings before and after. About 4 hosts per call. A bulk move: show the list and ask first.
6. **Verify by ray** (`scripts/revit/ray_first_hit.cs`): from outside, a ray hits **glass** at every strip (also where a column or beam stands behind it) and the **wall face** beside it; a diagonal ray at each corner does not pass through.
7. **Done** = every strip has `d = 0`, an opening, clearance ≥ rule 2 against all three categories, both ends closed; or it is on the accepted list with a reason, in the project log.

## 5. Field notes and failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| Dark gap around a window strip | Glass 60–240 mm in front of its host wall | One plane (rule 1); `host_to_glass_plane.cs` | [VERIFIED RSUD 2026-11-30] |
| Wall visible behind the glass | No opening: API-placed curtain walls are not embedded | `NewOpening` (rule 3) | [VERIFIED RSUD 2026-11-30] |
| Strip runs through an edge beam | Audit tested columns only | Audit all three categories (rule 2) | [VERIFIED RSUD 2026-11-30] (found by the user) |
| Glass left behind after moving the wall | Host move does not move the insert | Move both, read back (rule 4) | [VERIFIED RSUD 2026-11-30] · cause [OPEN] |
| Corner open by ~180 mm after a move | Cross wall was not joined, did not follow | Extend ends 5–300 mm from the new line (rule 5); diagonal ray | [VERIFIED RSUD 2026-11-30] |
| Column shows through a storefront | One long curtain wall through the column line | Split per bay (rule 8) | [THEORY] |
| User selected "Rectangular Straight Wall Opening" elements | The selection was the opening, not the strip | Resolve the host and the glass in front of it | [VERIFIED RSUD 2026-11-30] |

## 6. Open items
Why embedded curtain walls do not follow their host · `Flip()` / `Orientation` on curtain walls · whether 60 / 300 / 700 / 800 mm hold on another project · splitting long curtain walls at columns by script · floor finishes following moved walls · the audit against framing and floor edges has not been run.

## Related
`walls.md`, `building-logic.md` §5, `model-validation.md`, `roofs.md` (glazed roofs), `revit-bridge.md` §8, `drawing-interpretation.md` (elevation conflicts).
