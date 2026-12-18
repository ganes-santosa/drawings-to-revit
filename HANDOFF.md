# HANDOFF — where we left off

Last updated: 2026-12-18 (BRIN full wall run, types from the legend hatch) · Repo state: this repo, now named **drawings-to-revit**, holds **two skills** (STR and ARS) plus `shared/` and `tools/`. The move-in of `ars-to-revit` and the shared folder are committed and pushed. Tag `v1.1.0` (STR, points one commit before its version fix, left as is on purpose).
- Git remote `origin` = `https://github.com/ganes-santosa/drawings-to-revit.git` (GitHub repo renamed from `str-to-revit` on 2026-11-25; the old address redirects).
- Local folder: rename `D:\Outpost\Coding\str-to-revit` → `D:\Outpost\Coding\drawings-to-revit` is pending; it was blocked while a session had it open. The old `ars-to-revit` folder's `samples` junction points at the old path.

## Repo setup (2026-11-25)
- `ars-to-revit` copied in byte-identical from `D:\Outpost\Coding\ars-to-revit` (commit 6dc17fe; its GitHub repo `ganes-santosa/ars-to-revit` and the local folder were left untouched). Whether to archive that repo is the user's call.
- `shared/` holds the one original of: `find_schedules.py` (one engine, `--discipline str|ars`; both rankings regression-tested unchanged on DRC and KPwBI), `check_skill.py`, `pdf_calibrate.py`, `scripts/revit/find_duplicates.cs`, the RFI template and **one project log template for both disciplines**. `tools/sync_shared.py` copies them into both skills; `--check` verifies and runs both checkers.
- Done 2026-12-02: the Revit bridge behaviour of both skills is merged into `shared/references/revit-bridge.md`. Candidates to share next (need a careful content merge, not a copy): units/coordinates/levels in both `project-setup.md`, modal-dialog rows in both `troubleshooting.md`.

## Raster input for scanned sets (2026-12-16, cloud session, branch `claude/project-thread-6b99t7`)
The user's worst input so far: the Soekarno-Hatta terminal tender DED (on the PC: `E:\TENDER 2026\LANJUTAN REVITALISASI BANDARA SOEKARNO HATTA\DED`, 35 drawing PDFs, not in the samples). Every page is a picture of a signed A3 print. Structure 300 dpi (good), architecture 150 dpi through Canva (limited) and one file at 48 dpi (unusable; it holds the door/window sheets).
- New shared: `scripts/sheet_triage.py`, `scripts/raster_grid.py`, `references/raster-input.md`, route `raster` in both skills, triage as step 1b of the analysis workflows, "Input quality" in the project log template. `pdfio.py`: `images()` and fallback to the other library.
- Tested on the real scans, no Revit: triage of 11 files; arrival corridor beam plan SH-01-1105 calibrated, 51 beam spans read and drawn over the scan (outputs in the project files folder `soetta-ded-review-2026-12-16/`).
- **Walls from scans (same day, user's main concern):** ARS `scripts/raster_walls.py` + `references/walls-from-scans.md`. Works on a clean 1:100 view (toilet ceiling plan: 31 candidates, 17 of 19 walls across x tied to written dimensions); noisy on the furnished floor plan; fails on 1:400 partial plans and on angled wings. Judged on overlays only. Next for walls: a rotated view per wing, a hand-made truth list for one toilet to score against, y-chain anchoring, then one placed in Revit.
- **Walls frame first (2026-12-17, user rule: model grids are the reference):** ARS `scripts/wall_frame.py` + `references/walls-frame-first.md`. Grid lines give frames (square, or a radial fan when three or more lines meet in one centre); walls are turned to their frame, share lines, close ends, and are recorded as a relation to named grids; off-frame walls are kept and listed. Tested on the eye-read 1:350 tile (fan found by the tool, 40 of 41 walls on it), a square toilet view (unchanged), and **BRIN A-016 in the user's model `AK_00_ARS_LAB BRIN BENCHMARK`**: 333 test walls placed (Comments start `WALL_FRAME TEST 2026-12-17 #id`, still in the model unless the user removed them), 0 new warnings. **Walls run through door openings** (user rule after the first placement left gaps: `--openings`, all 156 door symbols hosted). All walls use the placeholder type Bata Ringan 125: 47 thick bands are marked `TYPE TO CONFIRM`, 9 walls `FROM DOOR ONLY`; 50 mm panel walls are not read; doors not placed yet. It fixes directions, not positions. Next: run one regular vector level (KPwBI or BRIN) through it, ring grids / arc walls, tie positions to dimensions, then place from model grids in Revit (`[THEORY]`). The idea is not in STR yet (candidate for `shared/` once a second use exists).
- **BRIN full wall run (2026-12-18, user deleted the test walls and asked for a spin):** types from the A-016 legend hatch (one colour, three types: bata diagonals, sandwich star, insulation chevrons), layered walls are compound types (user rule the same day: never loose walls per layer). 333 walls now in the model (252 Sandwich Panel 50, 11 Bata Ringan 125, 70 of 6 compound types `DINDING <layers> <total>`; Comments start `WALL_FRAME RUN 2026-12-18 #id/layer`, `/C` = compound), all 156 openings on a wall, 0 new warnings. Overlay: project files `soetta-ded-review-2026-12-16/brin-A016-wall-types-2026-12-18.png`. The hatch/layer scripts are session scripts (not in the repo). Next: heights from sections, corner joins, 50 mm walls, doors; make the hatch classifier a tool after a second set.
- **Wall check (2026-12-18, user: gaps and crossed corners):** ARS `scripts/wall_check.py` + `walls.md` B5b. The drawing decides every wall end (extend while drawn, end on the other wall's centre line, free end only when nothing is drawn; never a fixed distance: user rule), coverage lists drawn wall with no model wall, corner audit. BRIN model repaired: wrong ends 378 → 17, 4 unclear, 53 gaps (31 m) still to model, 160 walls drawn thicker/thinner than their type (open: ask the user). Lists in project files `soetta-ded-review-2026-12-16/brin-A016-wall-*-2026-12-18.*`. Next: vector reader for wall outlines (user agreed), make the ink picture a tool, model the 53 gaps, settle thickness vs type, room-closure check.
- **Not done:** angled / radial grids (the main terminal), architecture walls from the 150 dpi scans, automatic reading of letters, a second independent read, anything in Revit. The other arrival corridor sheets (SH-01-1101 to 1104, 1106) are not read.
- **Next:** (1) the user asks the tender owner for originals of architecture part 2 and the missing sheets; (2) read columns and foundations of the arrival corridor (SH-01-1101..1104), compare with the beam table, then place on a scratch model; (3) try one 150 dpi architecture partial plan at room level; (4) rotated calibration for angled wings.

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
