# HANDOFF — where we left off

Last updated: 2026-12-15 (BRIN walls run and gate W0; see the first section below; 2026-12-14: RSUD walls and doors field note; earlier: both RSUD improvement briefs, 2026-12-02) · Repo state: this repo, now named **drawings-to-revit**, holds **two skills** (STR and ARS) plus `shared/` and `tools/`. The move-in of `ars-to-revit` and the shared folder are committed and pushed. Tag `v1.1.0` (STR, points one commit before its version fix, left as is on purpose).
- Git remote `origin` = `https://github.com/ganes-santosa/drawings-to-revit.git` (GitHub repo renamed from `str-to-revit` on 2026-11-25; the old address redirects).
- Local folder: rename `D:\Outpost\Coding\str-to-revit` → `D:\Outpost\Coding\drawings-to-revit` is pending; it was blocked while a session had it open. The old `ars-to-revit` folder's `samples` junction points at the old path.

## Repo setup (2026-11-25)
- `ars-to-revit` copied in byte-identical from `D:\Outpost\Coding\ars-to-revit` (commit 6dc17fe; its GitHub repo `ganes-santosa/ars-to-revit` and the local folder were left untouched). Whether to archive that repo is the user's call.
- `shared/` holds the one original of: `find_schedules.py` (one engine, `--discipline str|ars`; both rankings regression-tested unchanged on DRC and KPwBI), `check_skill.py`, `pdf_calibrate.py`, `scripts/revit/find_duplicates.cs`, the RFI template and **one project log template for both disciplines**. `tools/sync_shared.py` copies them into both skills; `--check` verifies and runs both checkers.
- Done 2026-12-02: the Revit bridge behaviour of both skills is merged into `shared/references/revit-bridge.md`. Candidates to share next (need a careful content merge, not a copy): units/coordinates/levels in both `project-setup.md`, modal-dialog rows in both `troubleshooting.md`.

## BRIN Laboratorium: first real walls run and gate W0 (2026-12-15, cloud session, branch `claude/project-thread-iy2fkg`, on top of `claude/project-thread-pyq200`)
First run of the ARS `walls` route on a real model (`AK_00_ARS_LAB BRIN BENCHMARK`, sheet A-016). The user found the result messy: column casings modelled as walls, undrawn walls, mistyped layers. Report: ARS `assets/field-reports/2026-12-15-brin-lab-ars-walls.md`.
- Model (user's PC, `E:\TENDER 2026\BENCHMARK AI LABORATORIUM BRIN\`): ground floor 927 → 563 walls (365 deleted, 39 retyped panel → insulation, 3 trimmed), 99 wall tops lowered under beams/slab, 8 mezzanine walls, two check views with the PDF underlaid. Project log and exports in `01 DOKUMEN TENDER\_log\`.
- Skill: `wall_door_check.py tablecheck` (**gate W0**: a wall table is checked against the sheet and the column boxes before anything is placed), `extract --column-rgb`, tile list file; `walls.md` B1 / B2b 6b / B2c; `wall-door-verification.md` step 2b and gates; SKILL.md rule 14; `model-validation.md` #28. Shared `pdfio.py` fixed for /Rotate pages on PyMuPDF.
- **Open on the BRIN model:** whole floor not yet read at 5 mm/px; `tablecheck` on the cleaned export still lists 3 COLUMN, 2 UNDRAWN, 8 GAP rows; walls run through columns as one row; 42 walls notched by crossing beams; panel thickness 50 vs 75 is the user's call; mezzanine not rechecked; doors not started.
- **Open in the skill:** thresholds from one project; hatch type is read by eye; angled walls untested.

## RSUD field note: interior walls and doors (2026-12-14, cloud session, branch `claude/project-thread-pyq200`)
The RSUD Cakung ARS agent handed over a brief from its Lantai 1 interior pass: the first wall pass was read at overview scale and was "very far from as drawn"; a second pass with vector measurement, a two-way diff and zoomed overlay tiles fixed the floor.
- **New ARS reference `wall-door-verification.md`**, route `wallcheck` (also loaded by `walls`, `openings`, `openings-place`): the mandatory loop (baseline → calibrate/extract → export → forward diff → openings and doors → reverse diff → small batches → dependent sweep), the 15 mm/px rule, gates W1–W4, the "what is drawn" table.
- **New ARS tool `scripts/wall_door_check.py`** (11 subcommands, self-test on both PDF libraries). Checked on the real RSUD door plan and the session's exports, **without Revit**: 201 tags, 176 openings, door plan balances at 201, reverse diff reproduces the session's duplicates. Numbers in the reference §8.
- **New Revit scripts, not run:** `scripts/revit/export_level.cs`, `door_convention.cs`.
- Shared: `pdfio.py` (`paths()`, clipped `render`), `revit-bridge.md` §4 and §9, project log template.
- Rules: SKILL.md rule 14, report always lists "not as drawn / not modelled", `model-validation.md` #23–27, `building-logic.md` rule 11.
- Evidence: `assets/field-reports/2026-12-14-rsud-cakung-ars-walls-doors.md`. The session's 12 scripts are on the PC in `E:\TENDER 2026\RSUD CAKUNG\context\exports\ars\l1_pass_scripts\` (not in the repo).
- **Not done:** the brief's acceptance test (RSUD Lt1 from the 2026-11-30 model state); nothing run in Revit; no second project (thresholds, mask colour, tag size are RSUD's); angled and arc walls are not diffed.
- **First things to run in Revit on a scratch model:** `export_level.cs` on a level with walls and doors (then `wall_door_check.py baseline / forward / reverse / tile` on it), `door_convention.cs` on one pilot door.
- Open on the RSUD model itself (the modelling agent's task): Lt1 east toilet cubicles, about 40 doors (sliding, hermetic, glazed fronts), Dekontaminasi partitions, MRI lining walls, floors not re-cut around the walls added 12-10, west stair walls 200–250 mm off; Lt2–Lt6 not run.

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
- v0.1.0 + unreleased work: `SKILL.md` (rules, 21 routes, preferences), 14 references + template, 4 workflows, scripts (shared ones), assets (project log / RFI / type catalog templates, empty `field-reports/`, `legacy/`). Details: its `DEVLOG.md`.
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
- **Run by the RSUD agent 2026-12-10 / 12-14, not here:** the wall and door loop on Lantai 1 (72 walls added, 159 doors placed, 12 walls corrected).
- **Never run here:** walls, floors, ceilings, roofs in Revit; `export_level.cs`, `door_convention.cs`; `pdf_calibrate.py` on a real sheet (self-test only). Facade rules and `host_to_glass_plane.cs` were run on RSUD by the modelling agent.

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

## Decisions the user made (keep)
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
