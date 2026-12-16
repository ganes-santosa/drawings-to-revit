# Development log

Newest first. Record structure changes, verified workflows, unresolved issues. Tested results themselves go to `references/` (+ `lessons-learned.md`).

## 2026-12-15 — renamed to `int-to-revit`, loose furniture added as a part
- User decision: built-in and loose furniture family creation live under one interior skill. Folder and name changed from `furniture-builtin-to-revit`; `SKILL.md` v0.1.0 with routes `builtin` and `loose`; new `references/loose-furniture.md` (from the T-1 and SF-8 work). Earlier entries below keep the old name.

## 2026-12-15 — all 11 edge cases: parts table version 2, run generator, three-part build script
- New `scripts/parts_table.py` (format, checker, helpers, jobs), `scripts/casework_run_parts.py` (runs, bays, tops, frames, panels; replaces `tall_cabinet_parts.py`, CB-1 reproduced), `scripts/revit/family_from_parts_1.cs` (builder), `_2.cs` (runner), `_run.cs` (parameters). Removed: `family_casework_from_parts.cs`, `family_furniture_from_parts.cs`, `tall_cabinet_parts.py` (their work is covered; history in git).
- Run in Revit 2026: test families `ZZ-TEST-PARTS-V2-A` (casework template) and `-B` (furniture template): 5 solids, 2 voids, 2 cuts, volumes 229 / 3.991 / 24 / 3.446 / 36 l as calculated. Real items: SF-8 bench, table, planter; PTR.C-1. Loaded and placed as pilots, two check views, pictures looked at.
- Not run: `frames`, L-shape `turn`, `finished_back`, `rail`, per-bay `d` / `h`, `JOBS_FILE` read through the run script itself (the same lines were run by hand), `APPEND` as written in the run script. New material colours not set.
- Shared: `references/revit-bridge.md` §4 gained the 8 KB limit, the in-memory loader pattern, the step log and the failure handler.

## 2026-12-15 — edge-case scan of the drawing set
- All unread built-in and loose sheets looked at; 11 edge cases the current method cannot build recorded in `references/casework-families.md` A5 (Known edge cases). Nothing built.

## 2026-12-15 — high tables replaced
- Five `T 1.0001` placeholders replaced by `T-1` (ids 913052-913056) on the user's choice. Per-page calibration lesson in `references/lessons-learned.md`.

## 2026-12-15 — first loose piece (T-1 high table)
- `scripts/revit/family_furniture_from_parts.cs` (seed for the loose skill): T-1 built in the Furniture category, loaded, one pilot placed and read back. Lesson in `references/lessons-learned.md`.

## 2026-12-15 — locker runs replaced
- On the user's choice (replace all): 6 placeholder locker runs that match the Lantai 5 plan replaced by 39 CBL-1 modules; 4 runs that differ from the plan left. Method in `references/lessons-learned.md`.

## 2026-12-15 — five more families, first placement from the plan
- New `scripts/tall_cabinet_parts.py` (self-test reproduces CB-1). Families CB-2, CB.C-5, CBL-1, CBL-2, WD-1 built and loaded in the BI Modern Office model; six CB-1 and one CB-2 placed at grid 16 / D from the Lantai 5 built-in plan. Details and what is open: `references/lessons-learned.md`.

## 2026-12-15 — trial shop drawing of the CB-1 pilot
- Asked by the user as a try: front elevation, section, plan and 3D of the pilot instance, 10 dimension strings from face references, one A1 sheet `SD-CB-1` at 1:10 in the BI Modern Office model. All values match the parts table. Bridge findings in `references/lessons-learned.md` (`#shopdrawing`). No route or script added yet: one sheet is not a method.

## 2026-12-15 — LOD asked first; first family built and placed (CB-1 pilot)
- User rule: the skill asks the target LOD before building (SKILL.md §4 table: 200 / 300 / 350 / 400; no answer = 300). Replaces the three "detail levels".
- `scripts/revit/family_casework_from_parts.cs`: one fixed-size Casework family from a parts table. Run for CB-1 in the user's BI Modern Office model on their instruction: family saved, loaded, one instance placed off the floor plate (Mark `CB-1/PILOT`), read back exact. Nothing existing was changed or deleted.
- Open: flexing fillers for `VOS` widths, materials per code, hardware, non-rectangular parts, hosting choice, the catalog-row-to-parts step (parts were written by hand for the pilot).

## 2026-12-15 — first Revit contact (read-only)
- Casework template opened through the bridge and closed unsaved: parameters, planes, views recorded in `casework-families.md` A5 (`[VERIFIED 2026-12-15]`).
- Read-only inventory of the user's existing BI Modern Office model: `casework-placement.md` B0 "starting from an existing model" added. Nothing was written to the model.
- User goal recorded: bring that model to LOD 400 and make shop drawings from it, so detail level 3 ("as detailed") is the target for this project.

## 2026-12-15 — first drawing set read: BI Modern Office 2B-2C Gedung C (no Revit)
- 44 sheets `F.01`–`F.06` surveyed, all 31 codes read from their first sheet and catalogued (catalog kept with the project, not in the repo). `drawing-interpretation.md` §2b written from the sheets; `casework-families.md` A5 changed from "two core families" to a **bay-and-tier generator** proposal; catalog template gained `tiers`, `bays`, `chain_check` columns.
- One level layout PDF looked at (built-in furniture plan page with hexagon code tags). Open: second and third sheets of the multi-sheet codes, positions and counts from the eight level plans, the material book, Gedung D, everything in Revit.

## 2026-12-15 — skeleton (v0.0.1, unreleased)
- New skill, asked for by the user: furniture family creation, split into built-in (this skill, first) and loose (`furniture-loose-to-revit`, not written yet).
- `SKILL.md` (11 routes, 10 integrity rules, detail level asked once), `workflows/full-modeling-workflow.md`, `references/drawing-interpretation.md`, `casework-families.md`, `casework-placement.md`, `lessons-learned.md`, `_template.md`, `assets/examples/item-catalog-template.csv`. Registered in `tools/sync_shared.py` (gets the shared scripts, bridge reference, revision workflow and log templates).
- Family method is `[IMPORTED ARS]` from the door/window and signage work; the rest is `[THEORY]`. **No drawing set read, nothing run in Revit.**
- Open: template and hosting (level-based vs wall-based), which core families, fit tolerance, audit script, furniture ranking in `find_schedules.py`, sharing the family-building method with `ars-to-revit` through `shared/` (a content merge, not done).
