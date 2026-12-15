# Lessons learned — dated index

> Append-only. One line per lesson: `#topic [status] summary → pointer`. Detail lives in the pointed-to file. Grep by tag: `grep "#openings" lessons-learned.md`.

## 2026-11-24 — imported from the legacy skill `architectural-drawings-to-revit` (KPwBI DIY, Revit 2026)
- #openings [IMPORTED KPwBI-ARS] Every window family needs an Opening cut; reopen and count → openings-families.md A5
- #openings [IMPORTED KPwBI-ARS] Wide windows (> ~4 m): extend the template host wall before sizing → openings-families.md A5
- #openings [IMPORTED KPwBI-ARS] Never load and place in one call; flip only after Regenerate → openings-placement.md B5
- #openings [OPEN] Doors vanish at commit on 100 mm Generic walls → openings-placement.md B4
- #openings [IMPORTED KPwBI-ARS] Keyplan leaders can end at window glyphs: overlap check, list doubtful tags → openings-placement.md B2b
- #walls [IMPORTED KPwBI-ARS] Walls whole, inserts cut; merge collinear runs → building-logic.md §2, walls.md B2b
- #walls [IMPORTED KPwBI-ARS] Unjoin before deleting joined walls; snap to exact faces (no 1–4 mm overlaps) → walls.md B4–B5
- #floors [IMPORTED KPwBI-ARS] No temporary overlaps; floor edge at the wall face → floors.md B4–B5
- #roofs [IMPORTED KPwBI-ARS] Slopes by coordinates and rise/run; sketch plane = underside → roofs.md B4–B5
- #calibration [IMPORTED KPwBI-ARS] Piecewise per-sheet grid calibration; verify on a known element → drawing-interpretation.md §4
- #drawings [IMPORTED KPwBI-ARS] Identity from hatch/shape is an inference: say so, ask → SKILL.md §3.5
- #api [IMPORTED KPwBI-ARS] ≲ 4k-char typed scripts; verify persistence in a later call; check document.Title → revit-bridge.md §4–6
- #preferences [IMPORTED KPwBI-ARS] Drawn → model (LOW if undimensioned); native families over DirectShape; no CLAUDE in names; keep deferred things deferred → SKILL.md §3–4

## 2026-11-24 — skill development
- #skill [VERIFIED docs 2026-11-24] `$ARGUMENTS`, `${CLAUDE_SKILL_DIR}`, `argument-hint`, SKILL.md < 500 lines (code.claude.com/docs/en/skills) → SKILL.md §9
- #api [VERIFIED 2026-11-24] `say_hello` timed out while its modal dialog waited: never use it as a connection test → revit-api-and-automation.md §1
- #env [VERIFIED 2026-11-24] Do not probe or test on a model other agents are working on (user rule) → project-setup.md §2
- #tools [VERIFIED 2026-11-24] find_schedules.py: all 26 KPwBI door/window schedule pages ranked first after adding the English title word "schedule" and table header words; sizes/codes inside are outlined → drawing-interpretation.md §3
- #tools [VERIFIED 2026-11-24] `--sheets` reads sheet number + title from the title block (KPwBI); RSUD titles outlined, Hunver no text at all → drawing-interpretation.md §3

## 2026-11-25 — first real catalog task (KPwBI drawings, no Revit)
- #walls [VERIFIED 2026-11-25, samples] Wall-type legend gives code + material name only; thickness comes from standard details (layers) and 1:50 partial plans (dimensions) → walls.md A1, A3
- #walls [VERIFIED 2026-11-25, samples] One legend code can have two thicknesses (B: 130 and 150): split the type; a code with no thickness anywhere (C) is blocked and asked → walls.md A3
- #walls [VERIFIED 2026-11-25, samples] Finish legends are text and differ per building; paint/accessory/plinth codes are not layers → walls.md A3
- #openings [VERIFIED 2026-11-25, samples] Schedule sizes = frame outside = wall opening ("Ukuran Opening"); one code (D51) writes H x W → openings-families.md A3
- #openings [VERIFIED 2026-11-25, samples] Elevation, plan and section chains disagree on 7 window codes and quantities are mostly blank: record both, RFI, count from keyplans → openings-families.md A3
- #openings [VERIFIED 2026-11-25, samples] Keyplan tags are real text: letter + number pairing by position gives per-code counts; schedule qty differed on 9 codes → drawing-interpretation.md §3
- #drawings [VERIFIED 2026-11-25, samples] Some pages are stored rotated (Part3 standard details, /Rotate 270): render the whole page and crop the image, not the PDF clip → drawing-interpretation.md §3

## 2026-11-25 — parametric window family pilot (Revit 2026, scratch model)
- #openings [VERIFIED 2026-11-25] Parametric family from Metric Window.rft: lock frame/mullion/glass faces to reference planes; flex test 5/5, placed and cut exactly → openings-families.md A5, A5b, scripts/revit/family_window_fixed_2pane.cs
- #openings [VERIFIED 2026-11-25] The template's Opening Cut already follows Width/Height: never add a second opening → openings-families.md A5
- #openings [VERIFIED 2026-11-25] NewFamilyInstance at level z gives sill 0: set INSTANCE_SILL_HEIGHT_PARAM after placing → openings-placement.md B4
- #api [VERIFIED 2026-11-25] Family documents can be created, edited, saved and loaded from send_code_to_revit (own Transaction) → revit-bridge.md §4–6
- #env [VERIFIED 2026-11-25] Revit 2026 family templates are on D:\ProgramData\Autodesk\RVT 2026\Family Templates\English → openings-families.md A5

## 2026-11-25 — door/window edge cases from five sample sets (no Revit)
- #openings [VERIFIED 2026-11-25, samples] Edge cases: pane/leaf count by width, unequal panes, optional transoms/side lights/vision panels, swing-only code pairs, louvre infill, ganged units, sliding/folding/rolling doors, raised-sill door, curved corner glazing, storefronts → openings-families.md A5c
- #drawings [VERIFIED 2026-11-25, samples] Tower 4 and Bandara are scanned (no text, stamps over dimensions); Hunver has no schedule; DRC schedules are text; Bandara index number = PDF page → openings-families.md A5c

## 2026-11-25 — core door/window families (Revit 2026 scratch model)
- #openings [VERIFIED 2026-11-25] KPW_Window (1-6 columns, top/bottom lights): 40/40 locks, flex 8/8 incl. DRC W3; pane widths match the drawings → openings-families.md A5d, scripts/revit/family_window_core.cs
- #openings [VERIFIED 2026-11-25] KPW_Door (1/2 leaves, transom, vision, louvre): 47/47 locks, flex 8/8 → openings-families.md A5d, scripts/revit/family_door_core.cs
- #openings [VERIFIED 2026-11-25] Yes/No formulas drive IS_VISIBLE_PARAM; if() and unit literals ("100 mm") work in formulas; keep hidden parts geometrically valid (positive sizes) for every combination → A5d
- #openings [VERIFIED 2026-11-25] Coincident planes (leaf top = transom bar bottom): lock faces by plane NAME per element, not by position → scripts/revit/family_door_core.cs
- #openings-edge [user rule 2026-11-25] Unsupported door/window codes: improvise (right opening, sill, host, cut), mark IMPROVISED + LOW, log it → openings-families.md A5d
- #openings [VERIFIED 2026-11-25] Hidden parts must stay valid (cap with if()) and parked inside the unit (bbox); set flags off → sizes → flags on; test by committing → openings-families.md A5d
- #openings [VERIFIED 2026-11-25] Types created and instances placed in the same call stayed uncut; separate calls cut → openings-families.md A5d, openings-placement.md B5
- #api [VERIFIED 2026-11-25] Long sweeps over the bridge time out while Revit keeps working (looks like a hang); FailuresProcessing handler catches commit-time failures only → revit-bridge.md §4–6
- #facade [VERIFIED RSUD 2026-11-30] Window strips: glass and host wall in one plane, opening cut behind the glass, clear of columns AND beams AND slab edges per storey, corners closed; moving a host does not move its glass; audit + fix scripts → facade.md, scripts/revit/audit_facade.cs, host_to_glass_plane.cs
- #review [VERIFIED RSUD 2026-11-30] An audit names the structural categories it tested; "clean" is checkable (nothing shows through, no dark gaps, corners closed); verify by ray → model-validation.md, revit-bridge.md §8
- #roofs [VERIFIED RSUD 2026-11-30] Glazed roofs: ask who owns the framing (no ARS mullions on STR steel); no-grid sloped glazing on a curve goes flat, use a basic roof with a glass layer; RFI cover convention AR-RF-RFI-nn only on instruction → roofs.md §C, §D
- #review [VERIFIED RSUD 2026-11-30] Cover check: every room has a floor or roof above (ray up); two open rooms were found by the user, not the skill → model-validation.md #15, scripts/revit/audit_coverage.cs
- #drawings [VERIFIED RSUD 2026-11-30] Elevation-only elements are a question with an evidence picture; elevations can carry a datum offset and plan shift; title scales can be wrong; unexplained facade bands vs STR "columns carrying nothing" → drawing-interpretation.md §5
- #calibration [VERIFIED RSUD 2026-11-27] Bubble circle centres + self-check; grid lines and bubble text both failed on real projects; reissued sheets shift; model grids are not the reference → drawing-interpretation.md §4, scripts/pdf_calibrate.py
- #revision [VERIFIED RSUD 2026-11-28] Addenda: list first, change nothing; sheet map; aligned diffs; review document; adopt point by point → workflows/revision-workflow.md, scripts/sheet_diff.py
- #api [VERIFIED RSUD 2026-11-30] Bridge reference shared with STR: timeouts are usually slowness, late replies, caught exceptions commit, active document can change, when the user points → revit-bridge.md
- #floors [VERIFIED RSUD-ARS 2026-12-02] Floors derived from rooms miss every unenclosed area: Lt1 had 2,154 of ~6,200 m²; coverage target = STR slab top faces → floors.md F2, F7
- #floors [VERIFIED RSUD-ARS 2026-12-02] Remainder = slab − floors − wall rectangles by solid Boolean with thin prisms: 36 slabs × 398 cutters in 2.5 s, 4 cutters threw → floors.md F3, scripts/revit/floor_remainder.cs
- #floors [VERIFIED RSUD-ARS 2026-12-02] Split open regions with 10 mm blade cutters (wall-end rays, hatch-class edges, manual); finish from the tag, hatch only places the boundary → floors.md F4, scripts/floor_zones.py
- #floors [VERIFIED RSUD-ARS 2026-12-02] Leaks are 30–100 mm slots at blade ends or beside wall faces; trace them on the true polygon at 20 mm cells → floors.md F4, floor_zones.py leak
- #floors [VERIFIED RSUD-ARS 2026-12-02] Floor.Create from Boolean face loops incl. arcs: 138/138, no overlaps; 70 per call exceeds the bridge timeout but completes; comments must not be split on every '|' → floors.md F6, scripts/revit/floor_build_from_file.cs
- #floors [VERIFIED RSUD-ARS 2026-12-02] Report m² by labelling basis (tag vs inferred) and coverage % per level; area before/after any rebuild → model-validation.md 20–22
- #floors [VERIFIED 2026-12-02] floor_zones.py reproduces the RSUD Lt1 result from its region and blade files (138 floors, 4,010 m², 1,900 curves); `fix` is idempotent on them; leak tracing by erosion replaces the scipy version → DEVLOG.md
- #drawings [VERIFIED RSUD-ARS 2026-12-02] Addendum pattern plan added 17 tags and a new legend item; read the latest revision first; tags by glyph height; hatch places a boundary, never names a finish → drawing-interpretation.md §5
- #drawings [VERIFIED RSUD-ARS 2026-12-02] Sheet labelled 1:100 was drawn 1:400: calibrate, never trust the scale note → drawing-interpretation.md §4–5
- #walls [VERIFIED RSUD-ARS 2026-12-02] Envelope around structure: delete old pieces first, lines from STR faces + clearance, joins off, one wall per storey per face → envelope.md
- #walls [VERIFIED RSUD-ARS 2026-12-02] Reusing the Curve of a just-deleted wall in Wall.Create throws; the delete still commits → envelope.md §3, revit-bridge.md §5
- #walls [VERIFIED RSUD-ARS 2026-12-02] Auto-join pulls a moved wall end back: DisallowWallJoinAtEnd before changing the location curve → envelope.md, walls.md B5b
- #families [VERIFIED RSUD-ARS 2026-12-02] Generic Model signage: NewModelText + CreateViaThicken logo; ModelTextType size/bold via LookupParameter; fit width by bbox → signage.md
- #api [VERIFIED RSUD-ARS 2026-12-02] A file committed through the device bridge can be stale for a few seconds when Revit reads it; Cancel (not OK) on unexpected dialogs → revit-bridge.md §5, §9

## 2026-12-14 — RSUD Cakung Lantai 1 interior walls and doors (field report 2026-12-14)
- #walls [VERIFIED RSUD-ARS 2026-12-14] Walls read at overview scale were "very far from as drawn"; the two-way diff with zoomed tiles fixed one floor in 47 min: 72 walls added, 17 wall ends bridged, 10 walls cut or split, 2 duplicates removed → wall-door-verification.md
- #walls [VERIFIED RSUD-ARS 2026-12-14] Reverse diff (unsupported stretch ≥ 350 mm, face coverage, parallel < 260 mm) finds invented and over-long walls a forward check passes → wall-door-verification.md step 5, model-validation.md #25
- #review [VERIFIED RSUD-ARS 2026-12-14] Nothing accepted or rejected coarser than 15 mm/px; every tile has a ruler and the model overlay; coordinates from data, never from the image; tiles are not narration → wall-door-verification.md §2, SKILL.md rule 14
- #drawings [VERIFIED RSUD-ARS 2026-12-14] Pen weight does not separate walls from counters, beds, treads: 297 pair candidates, 82 walls; number them, accept by eye, record by coordinates → wall-door-verification.md step 3, §5
- #openings [VERIFIED RSUD-ARS 2026-12-14] Door openings are white filled masks jamb to jamb; tags are fixed-size circles, read from a thin-redraw contact sheet when OCR fails; match by distance and width → openings-placement.md B1, wall_door_check.py
- #openings [VERIFIED RSUD-ARS 2026-12-14] Swing side and hinge from the farthest arc point; family convention from one pilot (plan geometry vs Facing/Hand); host length ≥ width + 200; schedule width vs drawn opening is one question → openings-placement.md B2b–B4
- #openings [VERIFIED RSUD-ARS 2026-12-14] Door count vs tag count (201 vs 13) is a one-query gate; placed + listed as not placed = tags → wall-door-verification.md §4, model-validation.md #23
- #walls [VERIFIED RSUD-ARS 2026-12-14] Walls run through openings (bridge collinear pieces); duplicate pre-check before creating; a wall on one face of a thick drawn wall is recorded → walls.md B2b, B5b
- #review [VERIFIED RSUD-ARS 2026-12-14] A corrected wall takes rooms, floors and doors with it: dependent sweep; read Comments provenance before changing a property → wall-door-verification.md step 7
- #api [VERIFIED RSUD-ARS 2026-12-14] Repeated timeouts = modal dialog, the change usually committed; new file name for every staged commit or export → revit-bridge.md §4, §9
- #walls [VERIFIED 2026-12-14] wall_door_check.py on the real RSUD door plan and exports (no Revit): 201 tags, 176 openings on both PDF libraries, door plan balances at 201, reverse diff reproduces the 2 + 4 duplicates and the 2 walls off their lines → wall-door-verification.md §8
- #walls [VERIFIED 2026-12-15] BRIN: a column symbol, its flanges and its casing box are line pairs a wall thickness apart (357 of 927 placed walls); mask column boxes from the structure AND from the sheet; a table passes `tablecheck` (gate W0) before placing → walls.md B1, B2c; wall-door-verification.md step 2b
- #walls [VERIFIED 2026-12-15] BRIN: layered walls (brick + insulation + panel): type from the hatch under each row; two same-type rows closer than 120 mm are an error until a 3-5 mm/px tile says otherwise (39 retyped) → walls.md B1
- #walls [VERIFIED 2026-12-15] BRIN: bridge a gap only across a drawn door or window; lockers, an autoclave or two facing column casings are not an opening (8 undrawn walls, 3 trimmed) → walls.md B2b 6b
- #review [VERIFIED 2026-12-15] BRIN: check hits were explained in words from 5-8 mm/px tiles and reported as pass; a hit is explained only by something visible on its tile; W4 at ≤ 5 mm/px where walls are layered or columns cased; no "pass" for a sampled part → wall-door-verification.md §3 step 5, §4
- #walls [VERIFIED 2026-12-15] BRIN: wall tops set to the level ran into beams and slab (117 walls); top = underside of what the wall runs under, checked against the link before placing → walls.md failure table, building-logic.md rule 5
- #api [VERIFIED 2026-12-15] PyMuPDF returns vectors of a /Rotate page in the stored orientation (a third of the lines landed in the extract box); fixed in shared pdfio.py; `export_level.cs` first run OK (walls, column boxes) → wall-door-verification.md §6, §8
