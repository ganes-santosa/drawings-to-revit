# Model validation — checks per element group and the final audit

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-14 (checks 23–27: walls and doors against the sheet, RSUD Lantai 1)

**Rule for every audit `[VERIFIED RSUD 2026-11-30]`:** an audit that tests "the structure" names the categories it tested. Columns, beams and slab edges are three tests. The report lists the categories **not** tested. (A facade pass reported "windows clear the structure" after testing columns only; the user then selected two strips that ran through edge beams.)

## 1. Scope
What to check, how, and the pass condition. The order of use: `workflows/quality-control-workflow.md`.

## 2. Checks
| # | Check | How | Pass | Status |
|---|---|---|---|---|
| 1 | Persistence | Re-collect new elements in a **separate, later call** | All still exist | [IMPORTED KPwBI-ARS] |
| 2 | Warnings delta | `document.GetWarnings()` grouped by description, before vs after (separate read-only call) | Not higher, or each new one explained | [IMPORTED KPwBI-ARS] |
| 3 | Inserts hosted and cutting | `host.FindInserts(true,true,true,true)` contains each door/window; host volume dropped | 100 % | [IMPORTED KPwBI-ARS] |
| 4 | Inserts within wall length, no overlaps | Location along wall ± half width vs wall ends; bbox overlap per wall | 0 failures | [IMPORTED KPwBI-ARS] |
| 5 | Counts vs schedule | Instances per code per level vs schedule/keyplan; walls/floors per type vs plan | Equal, or listed | [THEORY] |
| 6 | Wall joins and enclosure | End gaps/overlaps; unjoined ends; rooms close (room placement test) | 0 or accepted list | [THEORY] |
| 7 | Floors/ceilings inside walls, at the right height | Outline vs wall faces; top z vs FFL; ceiling z vs plan and below structure | 0 failures | [THEORY] |
| 8 | Roof heights | Bbox z of eave/ridge vs section; slopes read back | ± 5 mm | [IMPORTED KPwBI-ARS] |
| 9 | Positions vs drawing | Elevation overlay for openings; calibrated plan overlay for walls | Within tolerance | [IMPORTED KPwBI-ARS] |
| 10 | Duplicates | Same type + same location (walls, floors, inserts); copied STR slabs in the ARS model | 0 | [IMPORTED KPwBI-ARS] |
| 11 | STR consistency | ARS vs STR link bbox clashes; column covers on real columns | Listed and asked | [IMPORTED KPwBI-ARS] |
| 12 | Marks and comments | Every element: unique Mark, Comments with source + provenance; unique Type Marks | 100 % | [IMPORTED KPwBI-ARS] |
| 13 | LOW CONFIDENCE list | Collect Comments containing LOW | Listed in the report | [IMPORTED KPwBI-ARS] |
| 14 | 3D image vs elevation | Exported view image (renders prove nothing: `drawing-interpretation.md` §2) | Matches | [IMPORTED KPwBI-ARS] |
| 15 | **Cover above every room** | `scripts/revit/audit_coverage.cs`: ray up from each room point; first hit must be a floor or roof of ARS or the linked STR. Open by design (stairs, shafts, atria) accepted by name | 0 unexplained | method [VERIFIED RSUD 2026-11-30]; all-rooms script [THEORY] |
| 16 | **Facade audit** | `scripts/revit/audit_facade.cs` (`facade.md` §4): glass in the host plane, opening behind it, clear of columns / framing / floor edges, ends closed | `d = 0`, opening, clearance, gaps 0, or accepted list | columns [VERIFIED RSUD 2026-11-30]; rest [THEORY] |
| 17 | **Ray verification** | `scripts/revit/ray_first_hit.cs`: from outside, glass at every strip and wall beside it; corner diagonals blocked | all as expected | [VERIFIED RSUD 2026-11-30] |
| 18 | **Glazed roof kept its shape** | panel count and bbox height after any type or grid change (`roofs.md` §C) | not 1 flat panel on a vault | [VERIFIED RSUD 2026-11-30] |
| 20 | **Floor coverage per level** | `floor_remainder.cs` in audit mode + `floor_zones.py coverage` (`floors.md` F7): STR slab m², floor m², uncovered m², uncovered regions ≥ 1 m² | 0 regions, or each on the accepted list | method [VERIFIED RSUD-ARS 2026-12-02]; audit mode [THEORY] |
| 21 | **Labelling basis split** | m² by tag vs by each inferred basis (`floor_zones.py label`, `floors.md` F5) | Reported every time | [VERIFIED RSUD-ARS 2026-12-02] |
| 22 | **Area before / after any rebuild** | m² per level per category recorded before a delete-and-rebuild, compared after | No drop without the user's agreement | [VERIFIED RSUD-ARS 2026-11-26] (the failure) |
| 23 | **Door count against the tag count** | `wall_door_check.py baseline MODEL --tags tags.txt`; then `doors`: placed + listed as not placed = tags | Balanced, every not-placed door listed with its reason | [VERIFIED RSUD-ARS 2026-12-14] |
| 24 | **Forward diff** (drawn, not modelled) | `wall_door_check.py forward`: drawn line pairs the model does not cover, each accepted or rejected on a tile | No accepted candidate left | [VERIFIED RSUD-ARS 2026-12-14] |
| 25 | **Reverse diff** (modelled, not drawn) | `wall_door_check.py reverse`: unsupported stretches ≥ 350 mm, both faces under 50 % on a drawn line, parallel walls closer than 260 mm | 0 unexplained; the wall kinds not tested are named | [VERIFIED RSUD-ARS 2026-12-14]; thresholds [EXPERIMENTAL RSUD] |
| 26 | **Overlay tiles read** | `wall_door_check.py tile --grid`: sheet + translucent model + ruler at ≤ 15 mm/px, the full set read after the last change; a decision tile per corrected element | All read; differences listed | [VERIFIED RSUD-ARS 2026-12-14] |
| 27 | **Dependents of a corrected wall** | Rooms on both sides, floor top faces under the old footprint, hosted inserts, room separation | 0 left on a wall that no longer exists | [VERIFIED RSUD-ARS 2026-12-14] |
| 28 | **Wall table before placing (gate W0)** | `wall_door_check.py tablecheck`: rows inside column boxes + casing, rows not on a drawn line, same-kind pairs closer than 120 mm, gaps bridged without a drawn opening | 0 COLUMN, UNDRAWN, SAMEKIND; every GAP has a drawn opening | [VERIFIED 2026-12-15] BRIN; thresholds [EXPERIMENTAL] |
| 19 | **"Clean" checks** | no structure showing through glass or walls, no dark gap between a window and its wall, corners closed (#16, #17) | 0 | [VERIFIED RSUD 2026-11-30] (user's definition) |

- Bounding-box overlap checks were reliable; intersect filters threw `[IMPORTED STR]`.
- **A count is not a coverage.** Floor counts and m² looked fine while most of a level had no floor: report "% of slab covered" (#20) `[VERIFIED RSUD-ARS 2026-12-02]`. The same idea applies to ceilings and roofs: compare covered area with the target area (workflow B7).
- **A check in one direction is half a check.** "Everything drawn is in the model" passed while the model held 3 invented walls, 3 over-long walls and 4 walls through open passages; only the reverse diff (#25) found them `[VERIFIED RSUD-ARS 2026-12-14]`.
- **Overview images prove nothing about walls.** At 57 mm/px a 126 mm wall is 2 px and a 900 mm door gap hides under the line weight (`wall-door-verification.md` §2).
- **Look behind what you model:** piers stopped short exposed a column; extend to the slab underside `[IMPORTED KPwBI-ARS]`.

## 3. Common mistakes seen `[IMPORTED KPwBI-ARS]`
Modelling from a hatch/outline without a label; placing on grids instead of real positions; flipping before Regenerate; loading and placing in one call; trusting a returned "OK" without re-checking; editing the wrong open document; naming views with CLAUDE. RSUD 2026-12-14: walls read at overview scale and never checked back; coordinates or candidate numbers read off an image.

## Related
`building-logic.md`, `wall-door-verification.md`, `workflows/quality-control-workflow.md`, `troubleshooting.md`, `facade.md`, `revit-bridge.md` §8.
