# Development log

Newest first. Record structure changes, verified workflows, unresolved issues. Tested results themselves go to `references/` (+ `lessons-learned.md`).

## 2026-12-16 — walls from scans: first tests (unreleased)
- User concern: walls barely work on good PDFs, so scans need heavy emphasis. New `scripts/raster_walls.py` (`find` wall bands by thickness and faces, `anchor` them to written dimension chains, `score`, `--selftest`) and `references/walls-from-scans.md` (loaded by route `raster`).
- Run on the Soetta scans `[VERIFIED Soetta 2026-12-16]`, judged on overlays, no Revit: toilet ceiling plan 1:100 (17 mm/px) 31 candidates, clean; same toilet floor plan 53 candidates with about 20 false; partial plan 1:400 (68 mm/px, angled wing) not usable. Anchoring: 17 of 19 walls across x tied to a chain tick; a misread digit caught because two chains did not add up.
- Walls read by eye from a gridded tile of the 1:400 plan (user question: AI instead of script): 41 walls incl. the angled ones, drift 2–5 px (150–350 mm), short partitions skipped → `walls-from-scans.md` §2b `[EXPERIMENTAL Soetta]`.
- Open: angled / curved walls, 1:400 plans, doors, wall types, a hand-made truth list, anything in Revit.

## 2026-12-16 — raster input: scanned drawing sets (unreleased)
- Source: the Soekarno-Hatta terminal tender set (Soetta), every page a picture of a signed A3 print. Cloud session, no Revit.
- New shared `scripts/sheet_triage.py` (page class, resolution, grade, duplicates, page count) and `scripts/raster_grid.py` (grid bubbles found in the picture, `fit` writes the usual `cal.json`); `pdfio.py` gained `images()` and falls back to the other PDF library when one cannot open a file (the merged scans open in PyMuPDF only). All pass `--selftest` on both libraries.
- New shared `references/raster-input.md` and route `raster` (`scan`, `scanned`, `triage`); triage is step 1b of the analysis workflow; project log template gained "Input quality".
- Run on the real scans, structure sheet only `[VERIFIED Soetta 2026-12-16]`: triage of 11 files / 474 pages; sheet SH-01-1105 calibrated from 14 bubbles (bays within 2.1 px, one pixel = 16 mm), a planted misread refused, 51 beam spans read from tiles and drawn over the scan (34 on grids, 17 LOW CONFIDENCE).
- Architecture scans (150 dpi, 68 mm per pixel at 1:400; part 2 at 48 dpi unusable) were graded, not read: walls from scans are untested.
- Open: angled / radial grids, reading letters automatically, double reading, nothing placed in Revit.

## 2026-12-02 — RSUD improvement brief 2: floors by coverage, envelope, signage (unreleased)
- Source: brief from the RSUD Cakung ARS agent, kept in `assets/field-reports/2026-12-02-rsud-cakung-ars-floors-envelope.md`. `[VERIFIED RSUD-ARS 2026-12-02]` = run by that agent on RSUD Lt1 (one level of one project).
- **`floors.md` Stage B rewritten "coverage first"** (F0–F8): the STR slab top faces are the coverage target, the remainder is cut by solid Boolean, open regions are split by blades, the finish comes from tags with a recorded basis, floors are built from exact outlines, and a **coverage gate per level** closes the work. Zones are un-parked as part of the floors route; Revit Room elements and room schedules stay parked.
- **New `scripts/floor_zones.py`** (pure Python + numpy + Pillow, either PDF library): `tags`, `regions`, `blades`, `hatch`, `fix`, `label`, `leak`, `coverage`. Per-level config file, no project numbers in the script. Checked against the real RSUD Lt1 files: same 138 floors, 4,010 m², 1,900 curves as the session's build file; `fix` is idempotent on the session's final blades. Changes against the session scripts: leak tracing by erosion (no scipy; a shortest path hugs walls), blade extension never enters the room behind a thin wall, wall-face snap only for blades that run alongside the wall, glyph-height cut automatic (the two PDF libraries report different heights).
- **Revit scripts:** `floor_remainder.cs` (appendix A with a parameter block; `SKIP = ""` is the coverage audit, so there is no separate audit script to drift), `floor_build_from_file.cs` (appendix B; comment split fixed, missing types stop the call), `floor_walls_export.cs` (new). The parts changed after RSUD are `[THEORY]` until run.
- **New routes:** `envelope` (`envelope.md`), `signage` (`signage.md`), `coverage` (model-wide completeness: floor on every slab area + cover above every room).
- `building-logic.md` rule 10 and the wall completeness step; `model-validation.md` #20–22; workflow B7 completeness gate; SKILL.md §3 rule 13 "coverage and identity are separate", latest revision first, hatch rule; `drawing-interpretation.md` finish-plan rules; shared `revit-bridge.md` (Boolean facts, late results, stale files, Cancel on dialogs, delete-and-create trap).
- Open: audit mode and the generalised parameter blocks not run in Revit; hatch blades tuned on one hatch pair; off-axis sketch snapping untested; floors from rooms vs remainder is a per-project choice; RSUD Lt2–Lt6 not yet checked with the gate (the modelling agent's task, not this repo's).

## 2026-12-02 — RSUD improvement brief 1: facade glass, glazed roofs, cover check, shared bridge (unreleased)
- Source: brief from the RSUD Cakung structure chat (sessions 11-26..30), kept in `assets/field-reports/2026-12-02-rsud-cakung-facade-skylight.md`. `[VERIFIED RSUD <date>]` = run by that agent, not here; thresholds `[EXPERIMENTAL RSUD]`.
- **New route `facade`** (`curtainwall`, `glazing`, `fasad`) + `references/facade.md`: three situations, ten rules (one plane, clear columns / beams / slab edges, opening behind the glass, host moves do not move glass, corners), procedure, audit and fix. Curtain walls leave the parked list (the user asked for this through the brief); cladding and niches stay parked.
- Scripts: `scripts/revit/audit_facade.cs` (RSUD `cw_audit.cs` plus framing, floor edges, opening and end-gap tests: those additions `[THEORY]`), `host_to_glass_plane.cs` `[VERIFIED RSUD 2026-11-30]`, `audit_coverage.cs` `[THEORY]`.
- `roofs.md` §C glazed roofs and skylights (framing ownership, flat-panel trap, gables), §D RFI cover convention; `walls.md` audit lines; `building-logic.md` §5 clearance numbers; `model-validation.md` checks 15–19 and the "name the categories tested" rule; `drawing-interpretation.md` calibration from bubbles (reconciles KPwBI and RSUD evidence), elevation conflicts, evidence picture.
- **New route `revise`** with the shared `workflows/revision-workflow.md`, `scripts/sheet_diff.py`, addendum review template.
- **Bridge:** `references/revit-bridge.md` (shared, merged from both skills); this skill's `revit-api-and-automation.md` keeps the environment record and architecture notes. Shared scripts: `pdfio.py` (pdfplumber or PyMuPDF: `pdf_calibrate.py` now runs on the dev PC), `plan_crop.py`, `beam_checks.py`, `glyph_labels.py`, `export_view.cs`, `view_pick_rays.cs`, `ray_first_hit.cs`, `export_elements.cs`.
- SKILL.md: project process hook, timeout rule, "clean" definition, reporting rules, RSUD status tag. Project log template: facade decisions, improvised door/window types, undrawn elements added on instruction, framing ownership.
- Not run in Revit in this session. Open: the facade audit's framing and floor parts, the all-rooms cover loop, curtain wall split at columns.

## 2026-11-25 — core door/window families KPW_Window + KPW_Door (user decision: fewer, reliable)
- `openings-families.md` A5d: the two supported families, mapping rules, the run-time "improvise and flag" rule for edge cases, and the rules learnt (valid hidden parts, park hidden parts, set order, commit-based tests, short bridge calls, separate type/place calls). Scripts `family_window_core.cs`, `family_door_core.cs` (with guard formulas).
- Verified in a Revit 2026 scratch project: KPW_Window (40 locks, flex 8/8) and KPW_Door (47 locks, flex 8/8, committed sweep 101/120); 7 KPwBI types (AW04, AW18, AW21, D46, D47, D52, D55) placed in a 22 m test wall: sizes, sills, cuts (wall volume exact), bounding boxes, visible parts all right, 0 warnings.
- Problems met and fixed on the way: D55 froze Revit (hidden vision plane negative) → caps; window bounding box too wide (hidden mullions outside) → parked; windows uncut when typed and placed in one call → separate calls; long sweeps timed out → short calls. Revit was restarted once by the user (scratch project lost and rebuilt).
- `openings-placement.md` B5 and `revit-api-and-automation.md` §4 updated (failure handler, timeouts).

## 2026-11-25 — door/window edge cases from the other sample sets
- Read the door/window schedules of DRC Kalimantan (AR-709..728), Tower 4 ITS (p98–110), Bandara (utility-building schedules) and checked Hunver/RSUD (no schedules). Added `openings-families.md` A5c: 14 edge cases with a proposed way to support each (`[THEORY]` until piloted) and reading notes (scanned sets, layouts, false friends, no-schedule sets).

## 2026-11-25 — parametric door/window families (user decision) + pilot
- `openings-families.md` A5: default is now one parametric family per shape, one type per code (66 KPwBI codes ≈ 10–12 families); stock duplicate and static family kept as fallbacks. Template path corrected (D: drive).
- Pilot in Revit 2026 scratch model "Project1" (user-opened): fixed 2-pane window, 16/16 locks, flex 5/5, 4 KPwBI types placed and cut exactly, 0 warnings (A5b). New `scripts/revit/family_window_fixed_2pane.cs`. Placement trap (sill 0) in `openings-placement.md` B4; family-document API confirmed in `revit-api-and-automation.md` §4.

## 2026-11-25 — first real task: KPwBI type catalogs (no Revit)
- Read the KPwBI architecture set (Part1–4): wall-type legends A-4201..4207, wall-finish legends A-4101..4107, standard details A-7009/A-7010, partial plans A-5004/A-5201, all 26 door/window schedules A-8101..8126 and the 12 keyplans. Outputs in `samples/DED KPWBI DIY/_log/` (git-ignored): `project-log.md` (common + architecture), `kpwbi-wall-types.csv`, `kpwbi-door-window-types.csv` (24 doors, 42 window-sheet codes), `rfi-log.md` (19 items).
- `walls.md` A1–A3 and `openings-families.md` A1–A3 rewritten from what the sheets really show (where values sit, table layout, traps); `drawing-interpretation.md` §2–3: finish legends are text, keyplan tag pairing rule, rotated pages. Tags `[VERIFIED 2026-11-25, samples]`.
- Not changed: `find_schedules.py` (it found every sheet needed; the standard details and partial plans that hold wall thicknesses are not "schedules" and are found through `--sheets`).

## 2026-11-25 — moved into the drawings-to-revit repo (then named str-to-revit) (unreleased)
- This skill now lives in `D:\Outpost\Coding\drawings-to-revit` next to `str-drawing-to-revit` (copied from the `ars-to-revit` repo, commit 6dc17fe). Shared scripts and templates are edited in `shared/` and copied in by `tools/sync_shared.py` (files carry a "SHARED COPY" header).
- Shared: `find_schedules.py` (one engine for both disciplines; ars ranking unchanged, regression-tested on KPwBI Part2/Part4), `check_skill.py`, `pdf_calibrate.py`, `scripts/revit/find_duplicates.cs` (new here: elements placed twice, duplicate/blank marks), `rfi-log-template.md`, one project log template shared with the structural skill (`project-setup.md` §2 step 1).

## 2026-11-24 — v0.1.0 base skill (uncommitted)
- Repo cloned (was empty). Architecture copied from `str-drawing-to-revit`: SKILL.md orchestrator + routing, references/, workflows/, scripts/, assets/ (examples, field-reports, legacy).
- **Focus (user decision):** setup, walls, floors, ceilings, roofs, door/window families, door/window placement. Doors and windows are **one module split by stage** (user idea): `openings-families.md` (Stage A, schedule → families/types) and `openings-placement.md` (Stage B, hosting/placement), with routes `openings` (both), `openings-create`, `openings-place`. Rooms/finishes parked.
- Legacy skill `architectural-drawings-to-revit` (KPwBI) archived byte-identical in `assets/legacy/` with an item-by-item map; content distributed and tagged `[IMPORTED KPwBI-ARS]`. Three deliberate changes (user brief): `say_hello` banned as a connection test (confirmed today); ARS vs STR differences are asked, not resolved by following STR; "exterior first" is a per-project choice.
- New `building-logic.md` (architectural "nothing floats": hosted inside wall length, inserts cut, walls whole, joins/enclosure, floors/ceilings inside walls, height chain, ARS vs STR consistency) and `types-and-materials.md` (system types, compound layers, materials, names/marks).
- `scripts/check_skill.py` adapted (also checks argument-hint routes and the 500-line limit); negative test: all four planted faults caught. `scripts/find_schedules.py` rewritten for architecture (`--element openings|walls|finishes|ceilings|floors|roofs`, `--sheets` sheet map from the title block) and tuned on KPwBI Part1–4, RSUD, Hunver (results in drawing-interpretation.md §3). `scripts/pdf_calibrate.py` copied from STR, not yet run (pdfplumber missing).
- `samples/` = junction to `str-to-revit/samples` (no 6 GB copy).
- Revit: read-only probe ran once on the open model before the user said it belongs to other agents; `say_hello` timed out (modal). No further Revit calls; everything Revit-side is `[IMPORTED]`/`[THEORY]`.
- Open: read the KPwBI wall-type legend and door/window schedules visually and build real catalogs (first real task); find `Metric Window.rft`/`Metric Door.rft` on this machine; a scratch Revit model for pilots; tune find_schedules on Tower 4 ITS, Bandara 02 ARC, DRC.
