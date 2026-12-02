# Revit API and automation — this skill's environment record and structural notes

> Legend: SKILL.md §8 · Last reviewed: 2026-12-02
> **The bridge behaviour moved to `revit-bridge.md`** (one original shared with the architecture skill, merged 2026-12-02). Old pointers: probe "§3" → `revit-bridge.md` §2; bridge behaviour "§4" → §4–6; patterns "§5" → §7.

## 1. Environment record
- **2026-11-20, local Windows 11 machine:** Revit 2026 installed (`C:/Program Files/Autodesk/Revit 2026`) `[VERIFIED]`; calls return `connect to revit client failed` until Revit is open with the add-in running `[VERIFIED]`. MCP tool names: `mcp__mcp-server-for-revit__<tool>`.
- **Python:** PyMuPDF on the dev PC, pdfplumber in the cloud workspace; every PDF script runs on either through `scripts/pdfio.py` `[VERIFIED 2026-12-02]` (self-tests on both). `pdftoppm` not on PATH locally.
- **RSUD Cakung sessions (2026-11-20..30):** cloud workspace linked to the user's PC, tools `mcp__remote-devices__mcp-server-for-revit__<tool>`, two models open (STR, and ARS with STR linked) `[VERIFIED RSUD]`. Run by the modelling agent, not in this repo's sessions.
- Dynamo / pyRevit not probed `[OPEN]`. **None of the repo's own C# scripts have been run in Revit yet** (`check_connectivity.cs`, `audit_columns.cs`, `audit_roof.cs`, `find_duplicates.cs`, `export_elements.cs`); the RSUD work used its own scripts, the tested ones are adapted in `scripts/revit/` with their RSUD date.

## 2. Structural notes (not shared)
- Beam creation, justification, end offsets, joins: `beams.md` B4–B5. Setting a beam's curve resets its end offsets `[VERIFIED RSUD]`.
- `StructuralType.Brace` lets Revit re-attach member ends: place all steel as Beam (`roof-framing.md` B4–B5) `[VERIFIED RSUD 2026-11-25]`.
- Shaft openings (`NewOpening(baseLevel, topLevel, CurveArray)`) raised no modal; hosted floor openings raised "circular chain of references" `[VERIFIED RSUD 2026-11-24]`.
- Column attachment API: `columns.md` B5c `[VERIFIED RSUD 2026-11-29]`.
- Family documents: possible through `OpenDocumentFile` / `NewFamilyDocument` with an own Transaction (`revit-bridge.md` §5); `EditFamily` inside the tool transaction is not.

## 3. Scripts in `scripts/revit/`
| Script | Does | Status |
|---|---|---|
| `check_connectivity.cs`, `audit_columns.cs`, `audit_roof.cs`, `find_duplicates.cs` | read-only audits | `[THEORY]` not run |
| `export_elements.cs` | fixed export files for the Python checks | `[THEORY]` generic version |
| `attach_top_columns.cs` | column tops to the slab over them | `[VERIFIED RSUD 2026-11-29]` |
| `export_view.cs`, `view_pick_rays.cs`, `ray_first_hit.cs` | find what the user points at; verify by ray | `[VERIFIED RSUD 2026-11-30]` |

## 4. Untested capabilities to probe (backlog)
View creation (`ViewPlan.Create`, `View3D.CreateIsometric`); schedule creation; DWG/PDF underlay import. See `assets/examples/live-test-plan.md`.

## Related
`revit-bridge.md`, `troubleshooting.md`, `model-validation.md`, `revit-families.md`.
