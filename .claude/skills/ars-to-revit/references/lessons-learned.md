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

## 2026-12-16 — scanned set (Soetta terminal tender), scripts run on the scans, no Revit
- #drawings #raster [VERIFIED Soetta 2026-12-16] every reading tool returns nothing on a scan; grade pages first (`sheet_triage.py`): 300 dpi usable, 150 dpi limited, 48 dpi unusable → raster-input.md §2
- #calibration #raster [VERIFIED Soetta 2026-12-16] bubbles found in the picture, bays within 2.1 px on a 300 dpi scan; printed scale 4 % off (print fitted to paper): the dimension chain governs → raster-input.md §4
- #drawings #raster [VERIFIED Soetta 2026-12-16] some merged scan PDFs open in PyMuPDF but not pdfplumber; `pdfio.py` falls back by itself
- #walls #raster [VERIFIED Soetta 2026-12-16] on a scan a wall is a band: found cleanly on a 1:100 ceiling plan (17 mm/px), with ~20 false on the furnished floor plan, not at all on 1:400 (68 mm/px) → walls-from-scans.md §1
- #walls #raster [VERIFIED Soetta 2026-12-16] two dimension chains of one side must add up: caught 1460 read as 1480; pixels choose the chain tick, the tick gives the number (17 of 19 walls) → walls-from-scans.md §2
- #walls #grids [VERIFIED Soetta 2026-12-17] read walls through the grids: on the radial arrival area six grid lines meet in one centre and the walls follow the rays (9 of 12 measured to 0.3 deg); tying 41 eye-read walls to that fan removed the wonky directions, not the position error → walls-frame-first.md
- #walls #grids [EXPERIMENTAL Soetta] a first version gave each block of walls ONE direction from the nearest grid: wrong on a fan (walls two bays apart differ by 3 deg). The direction is a property of the place in the frame, not of the block → walls-frame-first.md §2
- #walls #openings [VERIFIED BRIN 2026-12-17] a plan draws walls as pieces between doors; placed that way the doors have no host (user complaint, recurring). Treat each opening as a piece of wall and join the run before placing; gate: every opening hosted → walls.md B2b 1b, walls-frame-first.md §3b
- #walls #types [VERIFIED BRIN 2026-12-18] three wall types drawn in one colour; only the legend hatch tells them apart. Classify hatch strokes by angle and length per band; one placeholder type was wrong for 365 of 470 walls. → walls.md A3
- #walls #types [VERIFIED BRIN 2026-12-18] layered walls placed as loose walls per layer were rejected by the user: make a compound type per build-up (6 types for 70 walls), one wall on the build-up centre, flip to the first layer's side; outermost Insulation function gives BadShellOrder → walls.md A3
- #revit #walls [VERIFIED BRIN 2026-12-18] pilot tagged differently from its batch row; deleting the pilot by comment prefix also removed a batch wall. Same tag for pilot and row; read back every tag before reporting → walls.md B4–B5
- #walls #audit [VERIFIED BRIN 2026-12-18] gaps and crossed corners came from placing what was read without checking it. Check the table against the wall ink: the drawing decides each end (extend while drawn, end on the other wall's centre line, free end only when nothing is drawn), coverage lists missed stretches. Wrong ends 378 → 17 on 333 walls → walls.md B5b, `wall_check.py`
- #walls #types [VERIFIED BRIN 2026-12-18] the drawn thickness is a cross-check on the type read from the hatch: 160 of 333 walls are drawn thicker or thinner than their type → walls.md B5b (open)
