# Project setup — active document, units, coordinates, levels (FFL/SFL), grids, structure link

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 · Revit tested: none yet in this skill's own sessions.

## 1. Scope
Everything element routes assume exists: the right Revit document, units, one coordinate conversion, levels, grids, and how the structure is present (link or in-file). Calibration of sheets: `drawing-interpretation.md` §4.

## 2. Orient before anything `[IMPORTED KPwBI-ARS]`
0. **Project process first** `[VERIFIED RSUD 2026-11-30]`. If the project has its own rules (instructions file, status board, timelog row per request, package documents, a fixed closing line), read and follow them: they override this skill's logging and reporting defaults. Record where they live in the project log. **Several agents on one model set:** each package has an owner; another agent works in it only on the user's direct instruction, writes its own dated section in that package's document, and never rewrites the owner's sections.
1. Read the project log (and area log if any). Never start from memory of an earlier chat. **One log per project, shared with the structural skill:** `<drawing set folder>\_log\project-log.md` (for the sample sets `samples\<project>\_log\`), from `assets/examples/project-log-template.md`. If the structural skill already set up units, levels and grids, reuse them and add only the architecture sections; differences between the disciplines are asked, never ranked.
2. **Check the active document:** the MCP writes to the *active* one. Read `document.Title`; list `document.Application.Documents` (open and linked). If the title is not the project the user named, stop and ask them to switch windows. KPwBI once edited the wrong building this way; on RSUD the active document changed between sessions without notice `[VERIFIED RSUD 2026-11-30]`: check again before the first write of every session (`revit-bridge.md` §3).
3. List what exists (levels, grids, walls, floors, roofs, links, loaded door/window families) before proposing work. Read-only probe: `revit-bridge.md` §2.
4. **Do not touch a model other agents or people are working on.** Ask for a scratch or project copy for tests (user rule, 2026-11-24).

## 3. Units and coordinates
- API lengths are feet: mm ÷ 304.8; `ElementId.Value` (long) in Revit 2026 `[IMPORTED KPwBI-ARS]`.
- Write one plan coordinate system in the log (e.g. x mm east of grid A, y mm south of row 1) and the conversion to Revit (`X = x − 217837`, `Y = 172339 − y`: the KPwBI Utama example, note the y flip) `[IMPORTED KPwBI-ARS]`.
- Several buildings on one site can have different origins and rotations (KPwBI Penunjang linked at an offset and −3.48°): never link origin to origin without checking `[IMPORTED KPwBI-ARS]`.

## 4. Levels `[IMPORTED KPwBI-ARS]`
- Record **FFL and SFL per level** (SFL usually FFL − 50; −100 at mezzanine/roof on KPwBI). Architectural levels = FFL; structural slabs sit at SFL; the finish build-up (SFL → FFL) is the floor finish (`floors.md`).
- Sources: sections first, then elevations, then plan level marks (`±0.00`, `+3.700`, peil). Conflicts happen (KPwBI elevations −3400 vs plans/sections −3300): log, follow precedence (SKILL.md §5), say which was used.
- A building can have its own datum (KPwBI Penunjang ground −1000 vs Utama −3300).
- Level names follow the project (`LANTAI 1`, `LANTAI 2`, `DAK ATAP`, `TOP ATAP`).

## 5. Grids
- Grid names and positions from the plans (dimension chains between bubbles). Check them on every architectural sheet against the STR grid; off-grid walls keep their drawn offsets.
- `[THEORY]` `Grid.Create(doc, Line)` then `grid.Name = "A"`; MCP `create_grid` exists (not yet tried).

## 6. Structure (STR) present? `[IMPORTED KPwBI-ARS]`
- Linked: `RevitLinkInstance.GetLinkDocument()`; collect columns/framing/floors with `BoundingBoxIntersectsFilter` (Outline in feet); check the link transform (identity on KPwBI).
- Use real STR positions for anything structural-adjacent (column covers on grids missed the real columns by 1000 mm on KPwBI).
- **Architecture and structure are not ranked against each other:** where they differ (column size, slab level, beam soffit vs ceiling), log it and ask (SKILL.md §5). KPwBI followed STR as a project decision.
- No link and no structure in the file: ask whether to model architectural floors only, or wait for the STR model.
- **The link is read-only from here.** A structural fix found while the architecture model is active is queued for the structure, or the user is asked to switch documents `[VERIFIED RSUD 2026-11-30]`.
- **Ask once who owns secondary framing** (glazed-roof arches and purlins, canopy steel): if STR models it, ARS models glass and covering only (`roofs.md` §C) `[VERIFIED RSUD 2026-11-30]`.
- **Ask once about full-height glass with a wall behind it** when the set has it (`facade.md` §2).

## 7. Gate
Project log has: document title, units, conversion, level table (FFL/SFL, source), grid table, STR status. Levels and grids in Revit read back equal to the table.

## Related
`drawing-interpretation.md`, `building-logic.md` §4–5, `revit-bridge.md`, `revit-api-and-automation.md`.
