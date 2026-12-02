# Revit API and automation — this skill's environment record and architectural notes

> Legend: `[VERIFIED src]` `[VERIFIED RSUD date]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02
> **The bridge behaviour moved to `revit-bridge.md`** (one original shared with the structural skill, merged 2026-12-02). Old pointers: probe "§3" → `revit-bridge.md` §2; bridge behaviour "§4" → §4–6; visual check "§5" → §7.

## 1. Environment record
- Local Windows 11 machine: Revit 2026 (build 26.5.10.38) with `mcp-server-for-revit`; tools `mcp__mcp-server-for-revit__<tool>` `[VERIFIED 2026-11-24]`. `say_hello` timed out on its own modal dialog `[VERIFIED 2026-11-24]`: never use it.
- **Only probe a model the user has said is free for this work.** On 2026-11-24 the open model belonged to other agents; the user said not to work in it.
- **Python:** PyMuPDF on the dev PC, pdfplumber in the cloud workspace; every PDF script runs on either through `scripts/pdfio.py` `[VERIFIED 2026-12-02]`. pdftoppm not on PATH locally.
- **RSUD Cakung sessions (2026-11-26..30):** cloud workspace linked to the user's PC (`revit-bridge.md` §9), architecture model with the structure linked `[VERIFIED RSUD]`. Run by the modelling agent, not in this repo's sessions.

## 2. Mechanisms specific to architecture
| Mechanism | Notes |
|---|---|
| `create_line_based_element` (walls), `create_point_based_element` (doors/windows, `hostWallId`, `facingFlipped`), `create_surface_based_element` (floors/ceilings/roofs), `create_room`, `create_level`, `create_grid` | Exist `[VERIFIED 2026-11-24 schemas]`; behaviour untested `[THEORY]`. Prefer scripts until each is piloted |
| Family documents | New family from template, reopen, edit, save, load, all from `send_code_to_revit` with an own Transaction `[VERIFIED 2026-11-25]`; delete `.0001.rfa` backups; `LoadFamily(path, out fam)` returns the family and its symbols in the same call. Details: `openings-families.md` |
| Failure handler | `FailuresProcessing` catches commit-time failures, not failures inside `FamilyManager.Set` `[VERIFIED 2026-11-25]` (`revit-bridge.md` §5) |
| Curtain walls and mullions | `OfCategory(OST_CurtainWallMullions)`, not `OfClass(typeof(Mullion))`; `NewOpening(wall, p1, p2)`; `Wall.Create` with a profile `[VERIFIED RSUD 2026-11-30]` (`facade.md`, `roofs.md` §C) |

## 3. Scripts in `scripts/revit/`
| Script | Does | Status |
|---|---|---|
| `family_window_core.cs`, `family_door_core.cs` | the two supported door/window families | `[VERIFIED 2026-11-25]` |
| `audit_facade.cs` | curtain walls vs host walls and linked structure | columns `[VERIFIED RSUD 2026-11-30]`; framing, floors, openings, end gaps `[THEORY]` |
| `host_to_glass_plane.cs` | host wall and glass into one plane, opening, cross walls (writes) | `[VERIFIED RSUD 2026-11-30]` |
| `audit_coverage.cs` | floor or roof above every room | method `[VERIFIED RSUD 2026-11-30]`; this loop `[THEORY]` |
| `export_view.cs`, `view_pick_rays.cs`, `ray_first_hit.cs` | find what the user points at; verify by ray | `[VERIFIED RSUD 2026-11-30]` |
| `export_elements.cs`, `find_duplicates.cs` | fixed export files; duplicates | `[THEORY]` not run |

## 4. KPwBI PC bridge `[IMPORTED KPwBI-ARS]`
The KPwBI sessions ran in a container and staged PC files; so did RSUD. Rules for that set-up: `revit-bridge.md` §9. Legacy notes: `assets/legacy/`.

## Related
`revit-bridge.md`, `troubleshooting.md`, `model-validation.md`, `openings-families.md` (family documents), `facade.md`.
