# HANDOFF — where we left off

Last updated: 2026-12-15 (built-in furniture skill skeleton added; see its section) · before that 2026-12-02 (both RSUD improvement briefs integrated) · Repo state: this repo, now named **drawings-to-revit**, holds **two skills** (STR and ARS) plus `shared/` and `tools/`. The move-in of `ars-to-revit` and the shared folder are committed and pushed. Tag `v1.1.0` (STR, points one commit before its version fix, left as is on purpose).
- Git remote `origin` = `https://github.com/ganes-santosa/drawings-to-revit.git` (GitHub repo renamed from `str-to-revit` on 2026-11-25; the old address redirects).
- Local folder: rename `D:\Outpost\Coding\str-to-revit` → `D:\Outpost\Coding\drawings-to-revit` is pending; it was blocked while a session had it open. The old `ars-to-revit` folder's `samples` junction points at the old path.

## Repo setup (2026-11-25)
- `ars-to-revit` copied in byte-identical from `D:\Outpost\Coding\ars-to-revit` (commit 6dc17fe; its GitHub repo `ganes-santosa/ars-to-revit` and the local folder were left untouched). Whether to archive that repo is the user's call.
- `shared/` holds the one original of: `find_schedules.py` (one engine, `--discipline str|ars`; both rankings regression-tested unchanged on DRC and KPwBI), `check_skill.py`, `pdf_calibrate.py`, `scripts/revit/find_duplicates.cs`, the RFI template and **one project log template for both disciplines**. `tools/sync_shared.py` copies them into both skills; `--check` verifies and runs both checkers.
- Done 2026-12-02: the Revit bridge behaviour of both skills is merged into `shared/references/revit-bridge.md`. Candidates to share next (need a careful content merge, not a copy): units/coordinates/levels in both `project-setup.md`, modal-dialog rows in both `troubleshooting.md`.

## RSUD improvement briefs (2026-12-02, cloud session, branch `claude/project-thread-66wt6o`, one pull request)
The RSUD Cakung modelling agent handed over two briefs. The user asked to integrate them one by one, committed separately in one pull request (the user's go-ahead to commit and push to that branch).

**Brief 1 (structure + shared + facade), integrated:**
- Shared tools, all self-tested on pdfplumber and PyMuPDF (`--selftest`): `pdfio.py`, `pdf_calibrate.py` (bubbles / check / cal.json), `beam_checks.py` (tags, tag check, edge test, reverse check, tag diff), `sheet_diff.py`, `plan_crop.py`, `glyph_labels.py`; STR `columns_vs_drawing.py`.
- Revit scripts adapted from the tested RSUD originals (`[VERIFIED RSUD <date>]`, run by that agent): `export_view.cs`, `view_pick_rays.cs`, `ray_first_hit.cs`, STR `attach_top_columns.cs`, ARS `host_to_glass_plane.cs`. New and **not run**: `export_elements.cs`, ARS `audit_coverage.cs`, the framing / floor / opening / end-gap parts of ARS `audit_facade.cs`.
- New shared `references/revit-bridge.md`, `workflows/revision-workflow.md` (route `revise` in both skills), `assets/examples/addendum-review-template.md`; project log template extended.
- STR: tags decide the type (SKILL rule 13, `beams.md`), bubble calibration (`grids-and-levels.md` §5), column tops and column cross-check (`columns.md` B5c/B5d), batch geometry correction (workflow B5c), lift sheets, validation checks 24–30, planted-fault tests.
- ARS: new route `facade` + `facade.md` (curtain walls un-parked), `roofs.md` §C glazed roofs and §D RFI cover, cover check, elevation conflict rules, evidence picture.
- Evidence: field reports in both skills' `assets/field-reports/2026-12-02-…`. The RSUD scripts themselves are on the user's PC in `D:\Outpost\Coding\exports\skill-scripts-2026-12-02\` (not in the repo: hard-coded to the project).
- **Nothing was run in Revit in this session.** First things to run on a scratch model: `export_elements.cs` (then feed the Python checks), `audit_facade.cs`, `audit_coverage.cs`, and the planted faults in STR `assets/examples/live-test-plan.md`.
- Overlaps between the two briefs, handled once: bridge behaviour (one shared file), calibration (bubble circle centres + self-check; grid lines only as fallback), "coverage" means two checks (cover above rooms here; floor coverage of the slab in brief 2), facade glass (here) vs envelope walls (brief 2), `plan_crop.py` serves both.

**Brief 2 (ARS floors, envelope, signage), integrated:**
- `floors.md` Stage B is now "coverage first" (F0–F8): STR slab top faces are the coverage target; remainder by solid Boolean; zones split by blades; finish from tags with a recorded basis; build from exact outlines; **coverage gate per level**.
- New ARS `scripts/floor_zones.py` (tags, regions, blades, hatch, fix, label, leak, coverage) and `scripts/revit/floor_remainder.cs`, `floor_build_from_file.cs`, `floor_walls_export.cs`. The Python tool reproduces the real RSUD Lt1 result from the session's files (138 floors, 4,010 m²) and passes `--selftest` on both PDF libraries. The Revit scripts are the RSUD ones with a parameter block and one bug fix: the changed parts are **not run**.
- New ARS routes `envelope`, `signage`, `coverage`; rule 13 "coverage and identity are separate"; building-logic rule 10; validation checks 20–22; workflow B7.
- STR: `slabs.md` B5d (slabs are the ARS coverage target; joints stay gaps).
- Evidence: ARS `assets/field-reports/2026-12-02-rsud-cakung-ars-floors-envelope.md`; session scripts and data on the PC in `D:\Outpost\Coding\exports\ars\`.
- Not done: `journal_stats.py` (timing from Revit journals) was mentioned in the brief as optional and not added. The scratch-model regression test (synthetic level: 100 % coverage, two zones) is written as a test plan in `floors.md`, its Python half runs in the self-test, its Revit half waits for a scratch model.
- **First things to run in Revit on a scratch model:** `floor_walls_export.cs` → `floor_remainder.cs` (audit mode on a level with floors, then with `SKIP` and blades) → `floor_build_from_file.cs` with COUNT = 1.

---

## STR skill (`str-to-revit`)
- Renamed from `str-drawing-to-revit` on 2026-11-26 to match `ars-to-revit`. Invoke as `/str-to-revit`.

### What exists
- v1.1.0 + unreleased work: orchestrator `SKILL.md`, 15 reference files, 4 workflows, scripts, templates. Details: its `DEVLOG.md`.
- Routes: `full, analyze, setup, grids, columns, beams, slabs, foundations, roof (alias framing), families, api, revise, review, troubleshoot, learn, help`. Removed to stay focused (2026-11-23): walls, stairs, reinforcement, connections, views; recoverable from tag `v1.1.0`.
- Core element procedure (`workflows/element-modeling-workflow.md`): Stage A types → Stage B placement → Stage C close-out.
- "Nothing floats" rule + `references/building-logic.md` (incl. §7 changes ripple) + read-only Revit scripts `check_connectivity.cs` (height-aware), `find_duplicates.cs` (shared), `audit_columns.cs`, `audit_roof.cs`.
- Review fixes 2026-11-25: re-runnable batches, rule 5 allows only rule-based snaps, offsets per SFL zone, columns clean table (B3b) + audit (B5b), project log folder.
- `columns.md`, `beams.md`, `slabs.md`, `roof-framing.md` in the types/placement layout. `roof-framing.md` (2026-11-25) is built from the roof sheets of five sample sets.
- `assets/field-reports/`: RSUD Cakung beam (2026-11-23), slab (2026-11-24) and roof / roof-support / continuous-void (2026-11-25) reports, all integrated (roof report: all steel as Beam, arch circle method, groups, roof sections govern columns, columns carrying nothing → hidden group, one shaft per vertical void, dak + MISSING SUPPORT rule, lift pits, discipline precedence asked at setup). Clean-up rules run on the planning table before placing, then an audit-and-repair pass (untested pre-placement version: compare with RSUD numbers on one floor).

### What is proven vs not
- **Verified here:** skill syntax, `find_schedules.py` on real sets (columns 4/4 sets, roof sheets 5/5), Revit 2026 + family templates exist.
- **Run in Revit by another agent (RSUD Cakung):** beam placement mechanics, connected ends, extension, merge, joints, flush snap, beam audit; slab outlines, clean-up, edge snapping, arcs, shafts, slab audit; steel roof frames (arch and mono-pitch, families from templates, groups), roof-support checks, continuous shafts.
- **Run in Revit by the RSUD agent, 2026-11-26..30:** column-top attachment, tag / edge / reverse checks against exports, batch moves of 562 beams and 147 slabs, ray picking.
- **Never run in Revit:** foundations, type creation, and the repo's own scripts (`check_connectivity.cs`, `audit_columns.cs`, `audit_roof.cs`, `find_duplicates.cs`, `export_elements.cs`).

### Next steps (in order)
1. **Live tests in Revit** on a scratch model the user prepares: `assets/examples/live-test-plan.md` tests 1–6. Use the read-only probe, not `say_hello`.
2. Run `check_connectivity.cs`, `find_duplicates.cs`, `audit_columns.cs` on a test model with planted faults.
3. Restructure `foundations.md` into the types/placement layout. First roof test: one KPwBI GPNJ truss (p50–51) as a **Revit Structural Truss** (new default, user rule 2026-11-25: method asked at setup, trusses recommended; types first, `roof-framing.md` A4b/B4a, all `[THEORY]`): build the truss family from `Metric Structural Trusses.rft` (API for chord/web lines is `[OPEN]`), place, compare members with the panel points, then `audit_roof.cs`.
4. End-to-end pilot on DRC Kalimantan `3.DRC_STRUKTUR.pdf` (columns p23, beams p33, slabs p17), columns first.
5. Get the RSUD agent's full clean-up and audit scripts; generalise the RSUD slab scripts into `scripts/`.
6. `find_schedules.py` on Tower 4 ITS and Bandara (large, slow; roof text not searchable there).
7. The installed plugin skill `structural-drawings-to-revit` overlaps: ask the user to disable it once this one is trusted.

---

## ARS skill (`ars-to-revit`)

### What exists
- v0.1.0: `SKILL.md` (rules, 15 routes, preferences), 14 references + template, 4 workflows, scripts (shared ones), assets (project log / RFI / type catalog templates, empty `field-reports/`, `legacy/`). Details: its `DEVLOG.md`.
- **Focus:** setup, walls, floors, ceilings, roofs, `openings-create` (door/window families from the schedule), `openings-place` (placement), `openings` = both in order, `facade`, `envelope`, `signage`, `coverage`, `revise` (2026-12-02).
- Legacy KPwBI architectural skill archived byte-identical + item map (`assets/legacy/README.md`); content tagged `[IMPORTED KPwBI-ARS]`.

### KPwBI catalogs (2026-11-25, no Revit)
- Outputs in `samples\DED KPWBI DIY\_log\` (git-ignored): `project-log.md` (common + architecture sections; levels/grids/coordinates not set up), `kpwbi-wall-types.csv` (A, B-130, B-150, C blocked, 2 detail-only partitions, 19 finish codes), `kpwbi-door-window-types.csv` (24 doors D42–D65, 42 window-sheet codes, schedule qty next to keyplan count), `rfi-log.md` (19 items).
- Skill: `walls.md` and `openings-families.md` A1–A3 rewritten from the real sheets; `drawing-interpretation.md` §2–3.

### Door/window families (2026-11-25, Revit 2026 scratch project)
- **Supported set (user decision: fewer, reliable):** `families\Windows\KPW_Window.rfa` (1–6 equal columns, optional top/bottom light) and `families\Doors\KPW_Door.rfa` (1/2 leaves, optional transom, vision panel, louvre). One type per drawing code. Scripts `scripts/revit/family_window_core.cs`, `family_door_core.cs`; rules in `openings-families.md` A5d.
- Verified: window 40 locks / flex 8/8; door 47 locks / flex 8/8 / committed sweep 101 of 120 (rest not run, bridge timeouts); 7 KPwBI types (AW04, AW18, AW21, D46, D47, D52, D55) placed in a test wall: sizes, sills, cuts, bounding boxes exact, 0 warnings.
- **Edge cases are improvised at run time** (right opening/sill/host/cut, marked `IMPROVISED` + LOW, logged); 14 known edge cases from DRC / Tower 4 / Bandara / Hunver in A5c, to be supported later.
- Superseded: pilot `KPW_Window-Fixed-2Pane.rfa` and its script (kept for the record). The scratch project in Revit is unsaved.

### What is proven vs not
- **Verified:** skill syntax; `check_skill.py`; `find_schedules.py` on KPwBI; family creation from templates, type creation and door/window placement with cut checks (above); `say_hello` blocks on its modal dialog.
- **Never run here:** walls, floors, ceilings, roofs in Revit; `pdf_calibrate.py` on a real sheet (self-test only). Facade rules and `host_to_glass_plane.cs` were run on RSUD by the modelling agent.

### Next steps (in order)
1. Decisions waiting on the user: finishes as wall layers vs separate walls; B-150 / C thickness (RFI-W01/W02); lobby glazing (D57/D58/D60), GP partitions, AW29 as curtain walls?; screens K01/J01/J02 parked?
2. Support the next edge cases one at a time (A5c), each with the same build → flex → place → check cycle; run the remaining door sweep cases in short calls.
3. Done 2026-12-02: "Improvised door/window types" line added to the shared project log template.
4. KPwBI: read sills/heights from elevations and sections (RFI-W10, RFI-D05) and the floor/ceiling finish plans; then a second set (Tower 4 ITS or Bandara).
5. **Revit pilots** for walls, floors, ceilings, roofs on a scratch model the user opens for this work.
6. Done 2026-12-02: `pdf_calibrate.py` runs on PyMuPDF or pdfplumber (`pdfio.py`). Try it on a KPwBI plan: `python shared/scripts/pdf_calibrate.py bubbles <pdf> <page>`.
7. Write and test `scripts/revit/check_building_logic.cs` (inserts hosted/cutting/within length, wall gaps, floors outside walls).
8. The installed plugin skill `architectural-drawings-to-revit` overlaps: ask the user to disable it once `ars-to-revit` is trusted.

---

## Interior furniture skill (`int-to-revit`), started 2026-12-15 as `furniture-builtin-to-revit`

- **Renamed 2026-12-15 (user decision):** built-in and loose furniture family creation live under one skill `int-to-revit` (folder `.claude/skills/int-to-revit/`, routes `builtin` and `loose`, new reference `loose-furniture.md`). Older lines below still say `furniture-builtin-to-revit` or `furniture-loose-to-revit`: read them as this skill.

- User request: a family creation skill for furniture, split into **built-in** and **loose**; the user chose built-in first.
- **What exists:** skeleton v0.0.1: `SKILL.md` (11 routes), one workflow, references `drawing-interpretation.md`, `casework-families.md` (Stage A), `casework-placement.md` (Stage B), catalog template. Registered in `tools/sync_shared.py` (three skills now).
- **Proven:** one fixed-size LOD 400 Casework family from a parts table (`scripts/revit/family_casework_from_parts.cs`), built, loaded, placed, read back. Not proven: flexing, materials, hardware, hosting, placement against walls, audit.
- **Drawing set (user, 2026-12-15):** `E:\TENDER 2026\BI MODERN OFFICE GEDUNG C\DARI PROYEK BI MO GED 2B & 2C` (Bank Indonesia interior renovation; built-in sheets under `GAMBAR MO2B2C\IFO MO2B2C\IFO - Signed\01. Gedung C\03. Gambar Detail Furniture\01. Built-in Furniture`; the same folder has `02. Loose Custom Furniture` for the sister skill, level layout plans in `01. Denah`, and two `.rvt` layout models). Read so far: all 31 Gedung C codes from their first sheet, one level layout PDF looked at; catalog `bi-mo2b2c-gedC-builtin-catalog.csv` in the project files folder `furniture-builtin-2026-12-15/` (not in the repo). Finding: items are bay-and-tier runs, so the plan is a generator script fed by the catalog, not two core families.
- **Revit (2026-12-15, read-only):** the user's model `FOR RENDER LT. 5, 7 & 9_BI Modern Office_Interior Gedung C.rvt` (in `E:\TENDER 2026\BI MODERN OFFICE GEDUNG C`) is the target: the user wants it brought to LOD 400 and shop drawings made from it. It has one working level (`Level 2` at 4000), 432 Furniture instances in 45 types, no Casework. Built-ins found as Furniture: `CB 13.3` Cabinet Kepala Departemen 6215 long, `CB 9.1` Kepala Grup 2800, `CBL` locker runs 2000-4400, `PTR-1A` 3825 x 1900, `PTR-3A`, receptionist counters; no filing, APAR, galon, sekretaris, wet pantry, lavatory or dispenser cabinets. **The RSUD Cakung ARS model is open in the same Revit session: check `document.Title` before every call and never write to it.** Casework template read (see `casework-families.md`). **Pilot written on the user's instruction (2026-12-15):** family `AK-2025000063- BI MO-CASEWORK-CB-1` (saved in the repo's `families\Casework\` on that PC), type `CB-1 1000x500x2700`, one instance id 907128 at (-3000, 10000) mm on level `Ceiling Plan`, Mark `CB-1/PILOT`, outside the floor plate. Read back exact (17 solids). The model was not saved by me. The skill now asks the target LOD first; this project is LOD 400.
- **Trial shop drawing (2026-12-15, user asked):** sheet `SD-CB-1` (id 907314) in the same model with views `SD CB-1 Tampak Depan` / `Potongan A` / `Denah` / `3D`, 10 dimension strings, a notes text; all on the pilot instance, model not saved by me. Findings in the skill's `lessons-learned.md` (`#shopdrawing`). Shop drawings are not a route yet.
- **More families and first placement (2026-12-15, user asked):** families CB-2, CB.C-5, CBL-1, CBL-2, WD-1 built (`scripts/tall_cabinet_parts.py` + the parts script) and loaded; placed from the Lantai 5 built-in plan at grid 16 / D: `CB-1/L5-01..06` (ids 912015-912020) and `CB-2/L5-01` (912021), backs on wall 368834, check views `CHECK Built-in L5 grid 16-D` (+ `3D`). Open with the user: CB-1 depth 500 (detail) vs 600 (plan, list); credenza 623827 overlaps the first cabinet; locker runs in the plan (2400, 4000, 2000, 2400 at grid 14 / E-F) coincide with placeholder Furniture runs, replacement asked. Model not saved by me.
- **Lockers replaced (2026-12-15, user chose replace all):** placeholder Furniture runs 535255, 537595, 537354, 539491, 555179, 540754 deleted and replaced on the same footprint by 39 `CBL-1` instances (ids 912067-912105, Marks `CBL-1/L5-A..F-nn`). Left because they differ from the Lantai 5 plan: 670804 and 671009 (2400 long, plan 1200), 540403 (plan run is 2500 mm further south), 543430 (4400 long, plan 2000 and 120 mm off). One extra `CB-1` instance exists that this work did not place (8 in the model: 6 row + pilot + 1). Model not saved by me.
- **First loose piece (2026-12-15, user asked for something not casework):** `FC.02 - Detail Meja` read (T-1 high table window seating, T-2 media station, T.C-6 meja messenger). Family `AK-2025000063- BI MO-FURNITURE-T-1` (Furniture category, `families\Furniture\` on the PC) built with `scripts/revit/family_furniture_from_parts.cs`, pilot instance 913040 `T-1/PILOT` at (-3000, 7000), view `CHECK T-1 pilot 3D`. The model has 5 placeholder high tables `T 1.0001` (3000 x 538 x 1000: ids 584160, 599834, 599918, 600760, 634044); replaced on the user's choice by `T-1/L5-S1..S3, N1, N2` (ids 913052-913056; same x and window-side edge, 600 deep), view `CHECK T-1 L5 south window 3D`. Reported, not fixed: bar stools overlap the deeper tables by about 22 mm; wall 386082 is 72 mm into S1 (as with the placeholder).
- **Edge-case scan (2026-12-15, user asked):** all remaining built-in and loose sheets looked at; 11 edge cases the parts-table method cannot build yet are in `casework-families.md` A5 "Known edge cases" (non-rectangular and 45 degree pieces such as SF-8, section per bay such as CB.C-3, drawers and cut-outs, two depths, empty bays, screens around loose desks). Nothing built. Suggested next: depth per bay and empty bays in the generator, then section per bay.
- **All 11 edge cases given a build method (2026-12-15, user asked):** parts table version 2 (`scripts/parts_table.py`: POLY / PROF / ELEV / VOID / materials), run generator `scripts/casework_run_parts.py`, build script in three parts `scripts/revit/family_from_parts_1.cs`, `_2.cs`, `_run.cs` (one call above about 8 KB never starts; the first two load the code into memory once per Revit session). Built: SF-8 bench / table / planter (Furniture) and PTR.C-1 pantry (Casework, 106 solids), test families in `families\_test`. Pilots in the model, outside the floor plate: `PTR.C-1/PILOT` 917475 at (-9000, 10000); SF-8 diamond 917476-917480 around (-9000, 4000); views `CHECK edge case PTR.C-1 3D` (917483), `CHECK edge case SF-8 3D` (917494). Model not saved by me. Open with the user: SF-8 planter 780 (plans) vs 900 (sections); PTR.C-1 3472 (chain) vs 3470 (sheet). Tool tested only: steel frame, counter screen, L-shape; CB.C-3 not read. Status table: `casework-families.md` A5.
- **Next steps:** (1) extract positions and counts from the eight level layout plans (tags are outlined; calibrate from the grid), read the extra section sheets; (2) read the casework template in Revit, pilot one cabinet level-based and wall-based, fix the default; (3) decide the core families from real items, write `scripts/revit/family_casework_*.cs`, flex test; (4) placement pilot and the audit script; (5) grow the `loose` part (T-2, SF-2 / SF-3, credenzas); (6) later, move the common family-building method into `shared/` (content merge with `openings-families.md`).

---

## Decisions the user made (keep)
- **Furniture lives under one skill `int-to-revit`, with built-in and loose as its two parts** (2026-12-15, replaces "two more skills" from earlier that day).
- Local development; push only when told; commit only when told. STR version tags v1.0.0, v1.1.0 pushed; leave v1.1.0 as is.
- **Two skills, one repo, shared scripts in `shared/`** (2026-11-25).
- **Do not work in Revit on a model other agents use; it is not a reference** (2026-11-24). Never `say_hello`.
- Core procedure is theirs: types first (find table, catalog, create by duplicating if possible, else family from scratch into a family folder, verify), then place.
- STR: focus setup, columns, beams, slabs, foundations, roof ("essentials first, they have to work well"); no beam ever floats; beam segmentation per project at setup (recommend split at supports when unsure).
- ARS: doors and windows = one module split into family creation and placement; ARS vs STR differences asked, not ranked; exterior-first is per project.
- One project log per project for both skills: `<drawing set folder>\_log\` (samples: `samples\<project>\_log\`, git-ignored).
- Keep git identity `bimpc004` (repo-local).

## Gotchas
- Revit tool names here are `mcp__mcp-server-for-revit__*`.
- Writes to SKILL.md can fail when the file is briefly locked: re-run.
- Moving a published git tag is blocked by the auto-mode classifier; do not try.
- The working directory sometimes jumps into a skill folder: use absolute paths.
- Python/bash edits with backslashes can mangle Windows paths (`\a` became a bell character): build backslashes with `chr(92)` or use the Edit tool, then grep.
- `mklink` via Git Bash fails; create junctions with PowerShell `New-Item -ItemType Junction`.
