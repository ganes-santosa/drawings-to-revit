# Field report — RSUD Cakung ARS: floor coverage, envelope walls, signage (sessions 2026-11-26 to 12-02)

> Source: improvement brief written 2026-12-02 by the architecture agent on Tender RSUD Cakung (another agent), handed over by the user. Kept as evidence, text unchanged below this header (it refers to the repo as it was at v0.1.0).
> Evidence level as stated by the author: `[VERIFIED RSUD-ARS <date>]` = run in Revit 2026 + `mcp-server-for-revit` on the RSUD Cakung ARS model and read back. Floors F2–F7 ran on **one level of one project**. Not re-run in this repo.
> **Integrated 2026-12-02:** §2–3 → `floors.md` F0–F8; §4 → `scripts/floor_zones.py` (tags, blades, hatch, fix, label, leak, coverage; one script instead of five), `scripts/revit/floor_remainder.cs` (also the coverage audit, by `SKIP = ""`), `floor_build_from_file.cs` (comment split fixed), `floor_walls_export.cs`, shared `plan_crop.py`; §5 → `building-logic.md` rule 10, `model-validation.md` #20–22 (the brief's 15–17), workflows, `SKILL.md`, `drawing-interpretation.md`, shared `revit-bridge.md`, STR `slabs.md`; §6 → `envelope.md`; §7 → `signage.md`, `openings-placement.md`; appendix C → `lessons-learned.md`.
> Differences from the brief: calibration uses bubble centres with a self-check first (grid lines as fallback), because the structural brief of the same date found grid lines ±100 mm wrong on RSUD; no scipy is needed; `journal_stats.py` was not added.

# drawings-to-revit: improvement brief from the RSUD Cakung ARS sessions

Written 2026-12-02 by the ARS agent on Tender RSUD Cakung, for the coding agent that maintains `ganes-santosa/drawings-to-revit`.
Focus: **floors**, because they were found missing four times on this project. Sections 6–7 cover the other lessons (envelope walls, signage, doors, bridge behaviour).

Status tags follow the repo convention. New tag used here: `[VERIFIED RSUD-ARS <date>]` = run in Revit 2026 + `mcp-server-for-revit` on the RSUD Cakung ARS model and read back. Anything not tagged is a proposal.

---

## 1. What was reviewed

| Item | How | Note |
|---|---|---|
| `ars-to-revit` v0.1.0 (SKILL.md, all references, workflows, scripts) | installed plugin copy | full read of `floors.md`, `building-logic.md`, `model-validation.md`, workflows, `project-setup.md`; headings of the rest |
| `str-drawing-to-revit` | installed plugin copy | file inventory, SKILL.md; `slabs.md` not re-read |
| GitHub repo root | web | layout only: `.claude/skills/`, `shared/`, `tools/sync_shared.py`, `AGENTS.md`, `CLAUDE.md`, `HANDOFF.md` |
| `HANDOFF.md`, `AGENTS.md` | **not read** (GitHub rate limit) | check this brief against them before acting |

Findings on the repo as it stands:

1. **`references/floors.md` is the thinnest element file** (3.7 kB against 25 kB for STR `slabs.md`). Its header says "Revit tested: none yet in this skill". Every procedure is `[THEORY]` or `[IMPORTED]`.
2. **Rooms and finishes are "parked"** (SKILL.md §2). On a real project the floor finish plan is a rooms-and-zones problem, so the floor route has no method for its main input.
3. **No completeness check exists.** `model-validation.md` check 7 tests "floors inside walls, at the right height". Nothing tests "every slab area has a floor". A model can pass every check with half its floors missing.
4. **B1 assumes "walls already modelled (room loops)"** and B6 checks "area per zone vs drawing". Neither holds when walls are incomplete or when the plan is open.
5. **No route for** envelope walls around structure, signage, or a model-wide coverage review. The session needed all three.
6. `find_schedules.py --element finishes` exists, but there is no tool for legend tags, hatch classes or zone outlines.

---

## 2. Why floors kept going missing (root causes, with the project record)

| Pass | Method | Result | What was still missing |
|---|---|---|---|
| 11-26 | Raster-assisted cell grid, label per cell | 899 floors, 26,300 m², then **all deleted** on user review ("off the walls", stepped edges, invented sub-zones) | everything |
| 11-26 restart | One floor per Revit room with a single legend number | 378 floors, 12,270 m² | 49 open-plan rooms, 11,100 m² |
| 11-30 | Room separation lines + 66 partition walls, floors from rooms | 498 floors, 22,131 m² | 9 open-plan rooms 876 m², **all Lt1 areas with no room** |
| 12-02 | Remainder of the STR slab (this brief) | Lt1 +138 floors, +4,010 m² | Lt2–Lt6 not yet checked this way |

On 12-02 Lt1 had 2,154 m² of floor on about 6,200 m² of structural slab: **65% of the level was uncovered** and no check reported it.

Root causes, each one a skill gap:

- **R1. Floors were derived from rooms.** No enclosure → no room → no floor. Open halls, corridors and every exterior apron are not enclosed.
- **R2. "No legend number → no floor"** was a stated rule. It is right for *finish identity* and wrong for *coverage*.
- **R3. Rooms with several legend numbers were skipped** instead of split.
- **R4. No coverage metric.** Reports gave floor counts and m², never "% of slab covered". The status board said "In progress" for a week.
- **R5. Walls were incomplete** (thin partitions dropped in a rebuild), so rooms merged and failed R3. Floors depend on walls more than the dependency order admits.
- **R6. The addendum was not read for floors.** AR.2201 (addendum) adds 7 corridor tags and a new finish "11 Andesit 60x60" for the apron. The old sheet has no exterior tags at all, which is why the apron looked "not drawn".
- **R7. A destructive restart** (delete all, rebuild by a stricter method) removed coverage that the stricter method could not restore, and nobody compared before/after area.

**Design conclusion:** make the structural slab the coverage target, and make rooms, tags and hatches only decide *which finish* goes where. Coverage is a gate; finish identity is a confidence level.

---

## 3. Proposed floor workflow ("coverage first")

Replace `floors.md` Stage B with the stages below. F2–F7 were run on RSUD Lt1 on 2026-12-02.

### F0. Decide once per project (ask, record in the project log)
- Coverage target: **STR slab top faces** (default when an STR model exists), or wall-bounded rooms only.
- Floor vs wall: floor stops at wall faces (default) or runs under walls.
- Columns do not cut floors (RSUD user rule; ask again per project).
- Untagged-zone policy: build with a default and tag LOW (RSUD user's final position), or leave out.
- Exterior slab (apron, terrace, loading dock): in scope or not.
- Minimum piece: 0.3 m² was used; smaller pieces are listed, not built.

### F1. Sources (Stage A additions)
- Read the **latest revision** of the floor pattern plan first. Diff its tags against the previous one and log added codes. `[VERIFIED RSUD-ARS 12-02]`: addendum had 124 tags against 107, plus a new legend item.
- Tags are real text on these sheets: `pdfplumber.extract_words`, keep 1–2 digit words with glyph height under 5 pt inside the plan frame; separate grid bubbles and the legend by glyph height (10 pt) `[VERIFIED RSUD-ARS 12-02]`.
- Calibrate from the vector grid lines: cluster long vertical/horizontal segments outside the plan frame; RSUD AR.2201 gave 141.18 mm/pt, grid 1 at x 193.55 pt, row B at y 628.45 pt, and the K row closed within 74 mm `[VERIFIED RSUD-ARS 12-02]`.
- A legend item with no spec clause (andesit here) still gets a type; build-up `ASSUMED`, `LOW CONFIDENCE`, question logged.

### F2. Coverage target
For each STR floor whose top is at this level's slab level (RSUD: top −50 for the main slabs, −100 for sunk wet-room slabs): take the top face loops with `HostObjectUtils.GetTopFaces` + `GetEdgesAsCurveLoops`. Works across open documents (`Application.Documents`), no link needed `[VERIFIED RSUD-ARS 12-02]`.

### F3. Remainder by solid Boolean in Revit `[VERIFIED RSUD-ARS 12-02]`
`remainder = slab top face − existing floors − wall footprints`, computed with thin prisms, no model change:
- Slab prism: top-face loops moved to `z = top − 20 mm`, extruded 20 mm up.
- Cutters, all spanning z −130…−20 mm so they pass through the prism:
  - existing floors of the level: their own top-face loops;
  - straight walls: rectangle = location line × width (curtain walls: 50 mm); **extend an end by half the width only when that end is within 200 mm of another wall's location line** (fills the corner notch without growing free ends);
  - arc walls: the wall's own solid translated down 120 mm.
- `BooleanOperationsUtils.ExecuteBooleanOperation(R, c, Difference)` in a loop with try/catch; skip cutters whose bounding box misses the slab.
- `SolidUtils.SplitVolumes(R)`, then every `PlanarFace` with normal Z > 0.99 is one uncovered region; write its loops to a text file (`L x0 y0 x1 y1` / `A x0 y0 xm ym x1 y1`, feet, round-trip format).
- Speed: 36 slabs × 398 cutters = **2.5 s**. 4 cutters threw; log their position (the floor then runs under those walls) and report it.
- Synthetic rectangles ignore door cuts on purpose: real wall solids let floors leak through every door as slivers.
- Result on RSUD Lt1: 150 regions, 4,015 m²; two regions of 2,222 and 849 m² carried several legend numbers.

### F4. Zoning: split regions that carry more than one finish
Splits are thin "blade" cutters (10 mm wide) added to the same Boolean, so the outlines stay exact and neighbours never overlap.

Blade sources, in order of trust:
1. **Wall-end extensions**: from each free wall end, a ray along the wall axis to the next wall or region edge within 4.2 m (47 on Lt1).
2. **Hatch-class edges** on the pattern plan (46 on Lt1). The hatch decides only *where a boundary runs*; the finish comes from the tag. Method: draw all 45° segments of the page into a 50 mm raster, box-blur 6 px, threshold 0.10 (vinyl read 0.20–0.22, tile 0.00 at the tag points); close/open with a 1 m element; boundary runs ≥ 0.6 m become blades; snap the coordinate to the most common hatch-line endpoint (10 mm bins).
3. **By hand** from a high-resolution crop (13 on Lt1): walls drawn but not modelled.

Failure modes met, each needs a rule in the skill:
- **Blur spill:** the mask spreads about 300 mm across thin walls and makes blades that hug walls. Keep a blade only where points 500 mm either side are in the *same* region and differ in hatch class.
- **Slot beside a wall face:** a blade 37 mm off a wall face left a 32 mm channel that joined two zones. Snap any blade within 150 mm of a parallel wall face onto that face.
- **Short ends:** a blade that stopped 30 mm before a wall leaked. Extend both ends until they leave the region, plus 60 mm.
- **Tag on a wall line:** point-in-region fails; fall back to the nearest region within 300 mm.
- **Raster checks lie at this scale:** a 50 mm grid cannot see a 10 mm blade. Leak tracing needs the true polygons at 20 mm cells.

**Leak tracing** `[VERIFIED RSUD-ARS 12-02]`: when a region still holds two different tags, rasterise that region at 20 mm, BFS from the minority tag to the nearest other tag, report the path point with the smallest distance-transform value. It named the exact gap every time (40–100 mm slots at blade or wall ends). Seven Boolean runs were needed to reach zero conflicts; with the three rules above it should be two.

### F5. Labelling hierarchy (record the basis in Comments)
| Basis | Rule | Confidence |
|---|---|---|
| tag | exactly one legend number inside the zone | as drawn |
| sunk slab | no tag, slab top lower than the level slab → wet-room finish (vinyl if under vinyl hatch) | LOW |
| neighbour | no tag → zone across a blade with the same hatch class | LOW |
| hatch | no tag, vinyl hatch drawn → vinyl | LOW |
| default | no tag, enclosed, tiled → spec default for rooms | LOW |
| position | no tag, outside the envelope → exterior finish | LOW |

RSUD Lt1: 3,292 m² by tag, 718 m² without (default 292, position 223, neighbour 137, hatch 37, sunk 28). Always report this split; it is the honest size of the guess.

Conflicts to log, not resolve silently: a tag that disagrees with the hatch (Lt1 corridor tagged 1, drawn with the lobby's 1.0 m marble grid).

### F6. Build from the exact outlines `[VERIFIED RSUD-ARS 12-02]`
- A build file per level: `F|mark|type name|comment`, then `LOOP` and curve lines. Python drops line segments under 1.2 mm and re-chains each curve to the next start.
- `Floor.Create(doc, IList<CurveLoop>, typeId, levelId)` with the loops at level elevation, then `FLOOR_HEIGHTABOVELEVEL_PARAM = 0`, Mark, Comments, non-structural. True arcs survive (`Arc.Create(p, q, mid)`).
- Thickness = FFL − slab top, so one type per finish **per thickness** (Tebal 50 / Tebal 100).
- Pilot one, check it in a later call, then batches. **70 floors per call exceeded the bridge timeout but completed**; the reply to the *next* call was the previous call's result. Use ≤ 30 per call, skip Marks that already exist, and count afterwards in a separate call.
- 138 of 138 created, no overlap warnings. 20 "line in sketch slightly off axis" warnings on 15 floors: they come from STR slab edges that are a fraction of a degree off axis. Either accept and report, or snap near-axis edges within 0.2° before building (untested).
- Exclude the new floors from the cutter set by Mark prefix so the remainder can be re-run.

### F7. Gate: coverage per level (new, mandatory)
Report for every level, every time floors are touched:

| Level | STR slab m² | Floor m² | Wall footprint m² | Uncovered m² | Uncovered regions ≥ 1 m² |

Pass = uncovered regions ≥ 1 m² are zero or each is on an accepted list (voids, shafts, "drawn empty"). Run F3 with *all* floors as cutters to produce it. The same table goes on the status board; "In progress" without a coverage number is not a status.

### F8. Dependencies and re-cut
- A new or moved wall on a level invalidates the open-zone floors it crosses. Store the blade list and build file in the project folder so the level can be re-cut.
- Before any "delete and rebuild by a better method": record area per level, rebuild, compare. A drop needs the user's agreement (R7).

---

## 4. Scripts to add

Put the originals in `shared/` and sync. The session versions are in the project folder at `context\exports\ars\l1_scripts\` (rough, single-use, but working) and the two C# scripts are in the appendix.

| File | Purpose | Tested |
|---|---|---|
| `scripts/revit/floor_remainder.cs` | F3 + blades from a file → regions file | yes |
| `scripts/revit/floor_build_from_file.cs` | F6, START/COUNT, skip existing Marks | yes |
| `scripts/revit/floor_coverage_audit.cs` | F7 table for all levels, read-only | **no**, derive from `floor_remainder.cs` |
| `scripts/floor_tags.py` | F1 tags + calibration from grid lines, diff two revisions | parts (`cal.py`, `tg.py`) |
| `scripts/hatch_mask.py` | diagonal-hatch mask and blade candidates | parts (`hatch.py`, `hb2.py`, `hf2.py`) |
| `scripts/zone_blades.py` | wall-end blades, extension, wall-face snap, merge with manual list | parts (`blades.py`, `ext.py`, `wb.py`) |
| `scripts/zone_label.py` | tags → labels, adjacency, overrides by point, build file, review overlay | parts (`lab.py`, `bf.py`) |
| `scripts/leak_path.py` | F4 leak tracing | yes (`path2.py`) |
| `scripts/plan_crop.py` | crop a sheet in project mm with a mm ruler | yes (`zc.sh`) |

Requirements for the cleaned versions:
- One config per sheet (pdf, page, calibration, extent, cell size); no hard-coded RSUD numbers.
- Pure Python + numpy/scipy/PIL/pdfplumber. `shapely` is not installed and packages cannot be installed in the agent sandbox; do the polygon Booleans in Revit.
- Ruler labels **centred on the tick**. The session helper printed the label to the right of the tick and the agent misread positions by 1 m twice.
- Manual overrides are keyed by a point in project mm, never by region index (indices change on every run).
- Kill/replace lists match blades with a tight tolerance (30 mm); a 120 mm tolerance deleted the replacement blade.

---

## 5. File-by-file changes

**`ars-to-revit/references/floors.md`**: rewrite around F0–F8. Keep the KPwBI notes. Add the failure table below.

| Symptom | Cause | Fix |
|---|---|---|
| Whole halls / corridors / apron without floor | floors derived from rooms; areas not enclosed | F2–F7 remainder method |
| Floor count looks fine, level mostly empty | no coverage metric | F7 gate |
| Two finishes in one floor | zone not split | F4 blades, leak tracing |
| Thin strips of floor along walls | hatch blur spill blades | both-sides test |
| Zones still joined after a blade | 30–40 mm slot at a blade end or beside a wall face | extend ends, snap to wall face |
| Slivers in every doorway | cutters used real wall solids with door cuts | synthetic wall rectangles |
| Batch "timed out", next reply is wrong | long call still running; late result | ≤ 30 floors per call, count in a later call |
| New finish code with no spec | addendum added it | type with assumed build-up, LOW, question |

**`references/building-logic.md`**: add rule 10 "Every structural slab area at a level carries an architectural floor, a recorded void, or an accepted exception." Change the order of work to: walls → **wall completeness check against the finish plan** → floors.

**`references/model-validation.md`**: add checks
- 15 Floor coverage per level (F7). Status `[VERIFIED RSUD-ARS 12-02]` for the method.
- 16 Labelling basis split (tag / inferred m²).
- 17 Area before/after any rebuild.

**`workflows/quality-control-workflow.md`**: "always" list gains check 15 when floors exist.

**`workflows/element-modeling-workflow.md`**: Stage B gains "B7 completeness gate" for area elements (floors, ceilings, roofs): compare covered area with the target area, not only with the instance table.

**`SKILL.md`**
- Un-park **rooms/zones** as part of the `floors` route (new `references/zones.md` or a section of `floors.md`).
- New routes: `coverage` (alias of `review` scoped to F7), `envelope` (section 6), `signage` (section 7).
- §3 new rule: "Coverage and identity are separate. A drawn area with unknown finish is modelled with the documented default and tagged LOW; it is not left out." This is rule 4 applied to areas.
- §4: "Read the latest revision of each sheet first; diff legend and tags against the previous revision."
- User preferences: "Hatching may place a boundary; it may not name a finish" (RSUD user rule 11-30, refined 12-02).

**`references/drawing-interpretation.md`**: tags by glyph height; legend diff between revisions; sheet scale label can be wrong (AR.0009 labelled 1:100, drawn 1:400: always calibrate); two hatch layers can share one area (endpoints clustered at two coordinates 90 mm apart).

**`references/revit-api-and-automation.md`**: add the Boolean facts (F3), the late-result pattern, and: a file written through the device bridge may not be visible to Revit for some seconds; wait or check the line count before running a script that reads it (a 101-line version was read after a 103-line commit).

**`references/troubleshooting.md`**: the rows above plus section 6–7 rows.

**`references/lessons-learned.md`**: ready-to-paste lines are in appendix C.

**`str-drawing-to-revit`**: `slabs.md` should state that slab top faces are the coverage target for the ARS skill, and record slab joints (RSUD has a 100 mm joint between grids 9 and 10; floors stop on both sides).

**Repo level**: a `samples/`-free regression test: a tiny synthetic level (one slab, 6 walls, one open hall with two tags) that runs F3–F7 on a scratch model and asserts 100% coverage and two zones.

---

## 6. Envelope walls around structure (new `envelope` route)

Task met twice on 12-02: replace storey-by-storey leftovers on a tower with a clean wall skin that hides columns, beams and slab edges.

Procedure `[VERIFIED RSUD-ARS 12-02]`:
1. `get_selected_elements`; list type, extents, inserts (`FindInserts`) of every selected wall and of neighbours that touch the faces.
2. Read STR extents in the tower box: column faces, edge-beam faces, slab edges, roof slab + upstand top. Probe which sides have floor beyond the face (short vertical `IntersectWithCurve` on slab solids at each level) to know which faces are exterior on which storeys.
3. New wall line = outermost STR face + clearance (5–25 mm used) + half wall width. Location line centre, joins disallowed at both ends.
4. **Delete old pieces first, then create.** A pilot wall created while the old pieces existed overlapped them by 3 mm and raised a modal dialog.
5. Trim neighbours one wall per call. **Disallow the join at the end before moving it**: auto-join pulled two ends back to the old corner.
6. Per level by default (user preference: one wall per storey per face; continuous walls were rejected).
7. Move hosted or face-mounted items (signage) with the face.

API lessons:
- Never reuse the `Curve` of a wall you just deleted in the same call: `Wall.Create` threw "managed exception" and the transaction committed the delete only. Rebuild lines from numbers. Record geometry before deleting.
- Ask the user to press **Cancel**, not OK, on an unexpected dialog; then count what committed. Both outcomes occurred (commit on one, rollback expected on another).
- Arc walls (round column covers): `Arc.Create(center, r, a0, a0+π, X, Y)`, check the exterior face with `HostObjectUtils.GetSideFaces(…Exterior)` and `Flip()` after Regenerate.
- Curtain grids: `AddGridLine` then `CurtainGridLine.AddMullions(segment, type, true)` one segment per call; a grid line on the corner of an arched profile loops dialogs.

## 7. Signage and other small families

`[VERIFIED RSUD-ARS 12-02]` Generic Model family built by script:
- `app.NewFamilyDocument(@"…\Family Templates\English\Metric Generic Model.rft")`: `app.FamilyTemplatePath` returns the root; the `.rft` is under `English\`. A wrong path throws before any try/catch.
- Logo from the vector outline: centreline as lines + 3-point arcs, `CurveLoop.CreateViaThicken`, `NewExtrusion` on an XZ sketch plane.
- Text: `FamilyCreate.NewModelText(text, type, sketchPlane, pos, HorizontalAlign.Center, depth)`. On `ModelTextType`, `get_Parameter(BuiltInParameter.TEXT_SIZE / TEXT_FONT)` returned null: use `LookupParameter("Text Size")`, `("Bold")`.
- Fit text to a drawn width: set a size, Regenerate, read the bounding box, scale the size by target/actual, re-centre by bounding box. Bold Arial is about 6% wider than regular.
- Place with `NewFamilyInstance(point, symbol, level, NonStructural)`, set `INSTANCE_FREE_HOST_OFFSET_PARAM`, rotate about Z.
- Not drawn but requested by the user from a render: allowed as a user override, Comments must say "NOT DRAWN, from render, LOW CONFIDENCE".

Doors `[VERIFIED RSUD-ARS 11-30]`: place a test door first; flip after Regenerate when `FacingOrientation·wall.Orientation < 0`; verify with `FindInserts`. A curtain wall holding a door family was replaced by a basic wall + steel door on the user's choice.

Bridge and files:
- `device_stage_files` refuses paths containing `~`; copy the file to a plain name with `System.IO.File.Copy` inside a Revit script.
- `say_hello` is not a connection test (already in the skill); a read-only `document.Title` call is.
- Revit journals give independent timing: `journal_stats.py` on `%LOCALAPPDATA%\Autodesk\Revit\Autodesk Revit 2026\Journals` (agent events vs human UI events). Useful as a shared tool in the repo if the company keeps measuring the workflow.

---

## 8. Not tested, open, and a test plan

Open:
- F3–F7 ran on **one level of one project**. Lt2–Lt6 of RSUD still have 9 open-plan rooms (876 m²) without floors and have not had the coverage gate.
- Hatch-class blades were tuned on one hatch pair (diagonal vinyl vs orthogonal tile). Other pairs (speckle hardener, plank decking) had to be cut by hand.
- Off-axis sketch warnings: snapping untested.
- Whether floors should instead be regenerated from Revit rooms once walls are complete (cleaner ownership, schedules by room) is undecided. The remainder method is the safety net either way; state both in `floors.md` and let the project choose in F0.
- `floor_coverage_audit.cs` does not exist yet.

Test plan for the coding agent (scratch model, never the live tender model):
1. Synthetic level: assert remainder area = slab − floors − walls within 0.1 m².
2. Corner notch: two walls meeting at centrelines leave no 63 mm notch region.
3. Blade tests: blade 30 mm short → leak tracer reports the gap; after extension → two regions.
4. Build: 30 floors per call, re-run the same call → 0 new floors (idempotent).
5. Coverage audit on RSUD Lt1 after the 12-02 build: uncovered regions ≥ 1 m² = 0.
6. Run the audit on RSUD Lt2–Lt6 and list the gaps before fixing anything.

---

## Appendix A. `floor_remainder.cs` as run (Execute body, no model change)

```csharp
double f=304.8; var outp=new System.Text.StringBuilder(); string dir=@"E:\TENDER 2026\RSUD CAKUNG\context\exports\ars\";
var sd=document.Application.Documents.Cast<Document>().First(d=>d.Title.Contains("STR-00"));
Func<IList<CurveLoop>,double,double,Solid> EX=(loops,z0,h)=>{ var l2=loops.Select(l=>CurveLoop.CreateViaTransform(l,Transform.CreateTranslation(new XYZ(0,0,z0-l.First().GetEndPoint(0).Z)))).ToList(); return GeometryCreationUtilities.CreateExtrusionGeometry(l2,XYZ.BasisZ,h);};
Func<Floor,IList<CurveLoop>> TOP=fl=>{ var r=HostObjectUtils.GetTopFaces(fl).First(); return (fl.GetGeometryObjectFromReference(r) as Face).GetEdgesAsCurveLoops(); };
Func<XYZ,XYZ,double,Solid> BOX=(a,b,hw)=>{ a=new XYZ(a.X,a.Y,0); b=new XYZ(b.X,b.Y,0); var d=(b-a).Normalize(); var n=new XYZ(-d.Y,d.X,0); var lp=CurveLoop.Create(new List<Curve>{Line.CreateBound(a-n*hw,b-n*hw),Line.CreateBound(b-n*hw,b+n*hw),Line.CreateBound(b+n*hw,a+n*hw),Line.CreateBound(a+n*hw,a-n*hw)}); return EX(new List<CurveLoop>{lp},-130/f,110/f);};
var cut=new List<Solid>(); int bad=0;
// existing floors of the level (skip the ones this method built, by Mark prefix)
foreach(Floor e in new FilteredElementCollector(document).OfClass(typeof(Floor)).Cast<Floor>()){var b=e.get_BoundingBox(null); if(b==null||b.Max.Z*f<-300||b.Max.Z*f>500)continue; var mk=e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString()??""; if(mk.StartsWith("AR-FL-L01-S"))continue; try{cut.Add(EX(TOP(e),-130/f,110/f));}catch{bad++;}}
// walls standing on the level
var walls=new FilteredElementCollector(document).OfClass(typeof(Wall)).Cast<Wall>().Where(w=>{var b=w.get_BoundingBox(null);return b!=null&&b.Min.Z*f<300&&b.Max.Z*f>100;}).ToList();
var segs=walls.Select(w=>(w.Location as LocationCurve).Curve).ToList();
for(int i=0;i<walls.Count;i++){ var w=walls[i]; var c=segs[i]; try{ if(c is Line){ double hw=Math.Max(w.Width,50/f)/2; XYZ a=c.GetEndPoint(0),b=c.GetEndPoint(1); var d=(b-a).Normalize();
   Func<XYZ,bool> near=p=>{ for(int k=0;k<segs.Count;k++){ if(k==i)continue; var pp=new XYZ(p.X,p.Y,segs[k].GetEndPoint(0).Z); if(segs[k].Distance(pp)<200/f) return true;} return false;};
   if(near(a)) a=a-d*hw; if(near(b)) b=b+d*hw; cut.Add(BOX(a,b,hw)); }
  else { foreach(var g in w.get_Geometry(new Options())) if(g is Solid s&&s.Volume>0) cut.Add(SolidUtils.CreateTransformed(s,Transform.CreateTranslation(new XYZ(0,0,-120/f)))); } }catch{bad++;} }
// blades: x0 y0 x1 y1 in project mm, 10 mm wide
int nb=0; foreach(var ln in System.IO.File.ReadAllLines(dir+"l1_blades.txt")){ var t=ln.Split(' '); if(t.Length<4)continue; var v=t.Select(x=>double.Parse(x,System.Globalization.CultureInfo.InvariantCulture)).ToArray(); cut.Add(BOX(new XYZ((v[0]-67217)/f,(v[1]-84484)/f,0),new XYZ((v[2]-67217)/f,(v[3]-84484)/f,0),5/f)); nb++; }
int fail=0;
foreach(Floor s in new FilteredElementCollector(sd).OfClass(typeof(Floor)).Cast<Floor>()){ var b=s.get_BoundingBox(null); if(b==null)continue; double zt=b.Max.Z*f; if(zt<-110||zt>-40)continue;
 Solid R=EX(TOP(s),(zt-20)/f,20/f); var rb=R.GetBoundingBox(); XYZ mn=rb.Transform.OfPoint(rb.Min),mx=rb.Transform.OfPoint(rb.Max);
 foreach(var c in cut){ var cb=c.GetBoundingBox(); XYZ a=cb.Transform.OfPoint(cb.Min),bb2=cb.Transform.OfPoint(cb.Max); if(bb2.X<mn.X||a.X>mx.X||bb2.Y<mn.Y||a.Y>mx.Y)continue;
  try{ R=BooleanOperationsUtils.ExecuteBooleanOperation(R,c,BooleanOperationsType.Difference);}catch{fail++; var cb2=c.GetBoundingBox(); var q=cb2.Transform.OfPoint(cb2.Min); outp.AppendLine("#FAIL "+Math.Round(q.X*f+67217)+" "+Math.Round(q.Y*f+84484)+" slab "+s.Id);} if(R==null||R.Volume<1e-9)break; }
 if(R==null||R.Volume<1e-9)continue;
 foreach(var part in SolidUtils.SplitVolumes(R)) foreach(Face fc in part.Faces){ var pf=fc as PlanarFace; if(pf==null||pf.FaceNormal.Z<0.99)continue;
  outp.AppendLine("R|"+s.Id+"|"+Math.Round(zt)+"|"+Math.Round(pf.Area*0.092903,2));
  foreach(var lp in pf.GetEdgesAsCurveLoops()){ outp.AppendLine("LOOP"); foreach(var c in lp){ var p=c.GetEndPoint(0);var q=c.GetEndPoint(1); if(c is Line) outp.AppendLine("L "+p.X.ToString("R")+" "+p.Y.ToString("R")+" "+q.X.ToString("R")+" "+q.Y.ToString("R")); else {var m=c.Evaluate(0.5,true); outp.AppendLine("A "+p.X.ToString("R")+" "+p.Y.ToString("R")+" "+m.X.ToString("R")+" "+m.Y.ToString("R")+" "+q.X.ToString("R")+" "+q.Y.ToString("R"));} } } } }
System.IO.File.WriteAllText(dir+"l1_sub.txt",outp.ToString());
return "blades "+nb+" bad "+bad+" fails "+fail+" len "+outp.Length;
```

To generalise: pass level elevation, slab-top window, coordinate origin (67217 / 84484 are the RSUD offsets), the STR document title, the Mark prefix and the file paths as parameters. The script is about 4.6k characters, at the bridge limit: split cutter building from the Boolean if anything is added.

## Appendix B. `floor_build_from_file.cs` as run

```csharp
int START=0,COUNT=30; double f=304.8; var sb=new System.Text.StringBuilder(); var ci=System.Globalization.CultureInfo.InvariantCulture;
var lines=System.IO.File.ReadAllLines(@"E:\TENDER 2026\RSUD CAKUNG\context\exports\ars\l1_build.txt");
var lvl=new FilteredElementCollector(document).OfClass(typeof(Level)).Cast<Level>().First(l=>Math.Abs(l.Elevation)<0.01);
var types=new FilteredElementCollector(document).OfClass(typeof(FloorType)).Cast<FloorType>().ToDictionary(t=>t.Name,t=>t.Id);
var have=new HashSet<string>(new FilteredElementCollector(document).OfClass(typeof(Floor)).Select(e=>e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString()??""));
var items=new List<Tuple<string[],List<List<string>>>>();
foreach(var ln in lines){ if(ln.StartsWith("F|")) items.Add(Tuple.Create(ln.Split('|'),new List<List<string>>())); else if(ln=="LOOP") items.Last().Item2.Add(new List<string>()); else if(ln.Length>2) items.Last().Item2.Last().Add(ln); }
int ok=0,skip=0; double z=lvl.Elevation;
for(int i=START;i<Math.Min(items.Count,START+COUNT);i++){ var h=items[i].Item1; if(have.Contains(h[1])){skip++;continue;}
 try{ var loops=new List<CurveLoop>();
  foreach(var L in items[i].Item2){ var cl=new CurveLoop(); foreach(var s in L){ var t=s.Split(' '); var v=t.Skip(1).Select(x=>double.Parse(x,ci)).ToArray();
    if(t[0]=="L") cl.Append(Line.CreateBound(new XYZ(v[0],v[1],z),new XYZ(v[2],v[3],z))); else cl.Append(Arc.Create(new XYZ(v[0],v[1],z),new XYZ(v[4],v[5],z),new XYZ(v[2],v[3],z))); } loops.Add(cl); }
  var fl=Floor.Create(document,loops,types[h[2]],lvl.Id);
  fl.get_Parameter(BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM).Set(0); fl.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).Set(h[1]); fl.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS).Set(h[3]);
  var st=fl.get_Parameter(BuiltInParameter.FLOOR_PARAM_IS_STRUCTURAL); if(st!=null&&!st.IsReadOnly) st.Set(0); ok++; }
 catch(Exception e){ sb.AppendLine(h[1]+" FAIL "+e.Message.Substring(0,Math.Min(90,e.Message.Length))); } }
document.Regenerate();
return "items "+items.Count+" built "+ok+" skipped "+skip+" warnings "+document.GetWarnings().Count+"\n"+sb;
```

The session ran COUNT=70 (timed out, completed). Comments in the build file must not contain `|`... they did, and `Split('|')` kept only the first part of each comment, so the basis and the LOW CONFIDENCE note were dropped: **bug to fix** (use `Split(new[]{'|'},4)`). Found while writing this brief. The Comments of `AR-FL-L01-S001…S138` still need re-writing from `l1_build.txt`: at 15:11 the active Revit document was the SITE file, and a script with its own Transaction on the non-active ARS document threw, so nothing was changed. Two skill lessons: read back one Comments value after every build, and re-check `document.Title` at the start of every task, even inside one chat.

## Appendix C. Lines for `lessons-learned.md`

```
## 2026-12-02 — RSUD Cakung ARS: Lt1 floor coverage, tower envelopes, signage (Revit 2026, mcp-server-for-revit)
- #floors [VERIFIED RSUD-ARS 12-02] Floors derived from rooms miss every unenclosed area: Lt1 had 2,154 of ~6,200 m²; coverage target = STR slab top faces → floors.md F2, F7
- #floors [VERIFIED RSUD-ARS 12-02] Remainder = slab − floors − wall rectangles by solid Boolean with thin prisms: 36 slabs × 398 cutters in 2.5 s, 4 cutters threw → floors.md F3, scripts/revit/floor_remainder.cs
- #floors [VERIFIED RSUD-ARS 12-02] Split open regions with 10 mm blade cutters (wall-end rays, hatch-class edges, manual); finish from the tag, hatch only places the boundary → floors.md F4
- #floors [VERIFIED RSUD-ARS 12-02] Leaks are 30–100 mm slots at blade ends or beside wall faces; BFS on a 20 mm raster of the true polygon names the gap → floors.md F4, scripts/leak_path.py
- #floors [VERIFIED RSUD-ARS 12-02] Floor.Create from Boolean face loops incl. arcs: 138/138, no overlaps; 70 per call exceeds the bridge timeout but completes → floors.md F6
- #floors [VERIFIED RSUD-ARS 12-02] Report m² by labelling basis (tag vs inferred) and coverage % per level → model-validation.md 15–16
- #drawings [VERIFIED RSUD-ARS 12-02] Addendum pattern plan added 17 tags and a new legend item; read the latest revision first → drawing-interpretation.md
- #drawings [VERIFIED RSUD-ARS 12-02] Sheet labelled 1:100 was drawn 1:400: calibrate, never trust the scale note → drawing-interpretation.md §4
- #walls [VERIFIED RSUD-ARS 12-02] Envelope around structure: delete old pieces first, lines from STR faces + clearance, joins off, one wall per storey per face → envelope.md
- #walls [VERIFIED RSUD-ARS 12-02] Reusing the Curve of a just-deleted wall in Wall.Create throws; the delete still commits → envelope.md
- #walls [VERIFIED RSUD-ARS 12-02] Auto-join pulls a moved wall end back: DisallowWallJoinAtEnd before changing the location curve → envelope.md
- #families [VERIFIED RSUD-ARS 12-02] Generic Model signage: NewModelText + CreateViaThicken logo; ModelTextType size/bold via LookupParameter; fit width by bbox → signage.md
- #api [VERIFIED RSUD-ARS 12-02] A file committed through the device bridge can be stale for a few seconds when Revit reads it → revit-api-and-automation.md §4
- #api [VERIFIED RSUD-ARS 12-02] device_stage_files rejects "~" in paths; File.Copy inside a Revit script works → revit-api-and-automation.md §4
```
