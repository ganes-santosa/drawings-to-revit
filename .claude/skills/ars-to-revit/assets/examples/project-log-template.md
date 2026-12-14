<!-- SHARED COPY - do not edit here. Edit shared/assets/examples/project-log-template.md in the repo, then run tools/sync_shared.py -->
# Project log — <project>

One log per project, shared by the structural (str) and architectural (ars) skills. Saved as `<drawing set folder>\_log\project-log.md` (each skill's `project-setup.md`). Setup is done once; the second skill reads it and adds only its own sections.

## Common (whichever skill sets up first)
- Drawing sets: discipline, parts, sheets, revisions, dates · Revit version · active Revit document title · Date
- Project process (read first, it overrides the skill's logging and reporting defaults): instructions file · status board · timelog · package documents and their owners · exports folder (`_log\exports\`)
- Superseded sheets: sheet | superseded by (addendum, sheet, date) · sheets not reissued stay in force
- Units & scale · Plan coordinate system: x = …, y = … · Revit conversion: X = …, Y = … (axis flip?), ft = mm/304.8
- Slab joints (position, width; floors stop on both sides) · Levels: name | FFL | SFL by zone (each zone's plan extent: polygon or grid range, so scripts can look up the expected offset at any point) | source sheet · conflicts between plan, section and elevation levels · Height chain (slab top → beam top → column base → cap top)
- Grids: name | position (from the dimension chain) | source · Model grid vs dimension chain differences (do not snap to model grids)
- Calibration per sheet: file | page | method (bubbles / lines) | bubble size | knots file (`cal.json`) | self-check: worst bubble residual (pt), known on-grid element (mm)
- STR / ARS relationship: structure built in this file or linked · transform · differences between the disciplines (asked, never ranked)
- Discipline precedence when ARS and STR differ (asked once; RSUD: STR governs, undrawn elements are not invented and get an RFI tag) · date and who decided
- Model ownership: which model owns secondary framing (glazed roof frames, canopy steel) · who owns each package when several agents work on the set
- Conventions: Mark patterns · type names · material names (spec codes) · Comments format
- Family folder · log folder (if not next to the drawings)

## Structure (str-to-revit)
- **Modelling decisions (asked once at setup):** beam segmentation A continuous / B split at supports / C continuous within zones (+ zone lines) · slab segmentation · column stacks · roof structure method (Revit Structural Trusses / Structural Framing members) · roof scope (purlins / rods / light-gauge) · date and who decided
- Type catalogs: columns, beams, slabs, foundations, roof (`type-catalog-template.csv`), final versions
- Coordinates of non-obvious elements (off-grid, eccentric, joint strips)
- Roof geometry record per truss/frame (`roof-framing.md` B2): plan line + gridlines of every copy, supports and support top z, heel / ridge / eave z, slope, chord centreline z, panel points, web pattern, profile per segment; arches: span, rise, radius, height reference

## Architecture (ars-to-revit)
- Decisions: finishes as wall layers or separate walls · finish floors vs combined floors · width/height basis in schedules · exterior first (per project) · date and who decided
- Floor decisions (`floors.md` F0, asked once): coverage target (STR slab top faces / rooms only) · floor stops at wall faces or runs under walls · columns cut floors? · untagged zones: default + LOW, or left out · exterior slabs in scope? · minimum piece (m²) · floors later regenerated from rooms?
- **Floor coverage per level** (after every floor change): level | STR slab m² | floor m² | uncovered m² | uncovered regions ≥ 1 m² | accepted list (point, reason) · m² by labelling basis (tag / inferred)
- **Walls and doors per level** (`wall-door-verification.md` gates): level | sheets and calibration file | before: walls by kind, doors, door tags on the sheet | forward diff: candidates, accepted | reverse diff: hits, explained | doors placed + listed as not placed = tags | review tiles read (count, mm/px, date) | open list (item, reason)
- Door family conventions (one pilot per family): family | swing on the facing side? | hinge on the hand side? · walls modelled on one face of a thick drawn wall: Mark | which face · schedule width against drawn opening: code | schedule | drawn | decision, who, date
- Type catalogs: walls, floors, ceilings, roofs, doors/windows (`type-catalog-template.csv`), final versions
- Coordinates of non-obvious elements (off-grid, drawn offsets)
- Improvised door/window types (`IMPROVISED`, LOW CONFIDENCE): code | what was improvised | why
- Facade decisions: full-height glass with a wall behind it (keep both / remove the wall / cut openings) · flush facade plane per face · accepted facade audit items with reasons
- Elements added on instruction that are not on the drawings (e.g. `AR-RF-RFI-nn` covers): Mark | where | sheets that show nothing | instructed by, date

## Both
- Element counts: discipline | category | modelled | expected (schedule / plan) | notes
- Conflicts (ID | discipline | topic | A | B | impact | resolution)
- Assumptions (LOW CONFIDENCE list with id/mark/method)
- NOT modelled + why · deferred by the user
- Open questions
- Change history (date | discipline | what changed | dependents re-checked)
