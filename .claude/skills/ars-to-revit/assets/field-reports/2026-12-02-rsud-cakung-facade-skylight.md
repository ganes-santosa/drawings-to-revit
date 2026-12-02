# Field report — RSUD Cakung: facade, glazed roofs, coverage, elevation conflicts (sessions 2026-11-26 to 11-30)

> Source: improvement brief written 2026-12-02 by the structure chat of Tender RSUD Cakung (another agent), handed over by the user. Kept as evidence, text unchanged apart from this header; the structural and shared sections (calibration, tags, addenda, bridge) are in the `str-to-revit` field report of the same date.
> Evidence level as stated by the author: `[VERIFIED RSUD]` = ran in Revit 2026 through `mcp-server-for-revit` on the live RSUD models and was checked by read-back, ray test or the user's screenshot. Not re-run in this repo.
> **Integrated 2026-12-02:** §4 → `facade.md`, `scripts/revit/audit_facade.cs`, `host_to_glass_plane.cs`, `walls.md`; §8.1 → `model-validation.md`, `roofs.md`, `scripts/revit/audit_coverage.cs`; §8.2 → `roofs.md`; §8.3 → `drawing-interpretation.md`; bridge and "when the user points" → `revit-bridge.md`; §12–13 → `facade.md` open items.

## 0. Priorities

| # | Change | Skill | Why it matters | Size |
|---|---|---|---|---|
| P0-1 | Calibrate from grid-bubble centres, per sheet, per bay | shared | The grid-line method was ±100 mm per sheet on RSUD and went unnoticed for days. 562 beams and 147 slabs had to be moved. | M |
| P0-2 | Place and check beams **by tag**, not by inferred width | STR | The user asked twice whether beams were placed by tags. Tag check found wrong types, merged spans, missed spans and beams on the wrong level. | M |
| P0-3 | "When the user points": export view, pixel → ray → element | shared | Screenshots were misread more than once. Ray casting located the elements exactly, including inside the linked model. | S |
| P0-4 | New ARS reference `facade.md` (curtain walls, host walls, structure clearance, corners) and audit | ARS | `walls.md` says curtain walls are "not here". Most user corrections on 11-30 were facade defects. | L |
| P0-5 | Audits must test **every structural category** (columns, beams, slab edges) | both | The facade audit tested columns only and missed two strips that cut 267 mm into edge beams. | S |
| P1-1 | Addendum / revision route (`revise`) with a sheet-diff tool | shared | Two addenda arrived mid-project, neither 1:1 with the old set. | M |
| P1-2 | Column tops: attach to the slab above; columns audit against plan and table | STR | Column heads showed through every roof slab. | S |
| P1-3 | Bridge behaviour updates (timeouts, partial commits, Revit 2026 API changes, active document) | shared | Several wrong conclusions came from misreading the bridge. | S |
| P1-4 | Coverage check: every enclosed room has a slab or roof above; RFI-roof convention | ARS | Two open corridors/rooms were found by the user, not by the skill. | S |
| P1-5 | Glazed roofs and skylights; who owns the framing | ARS | Aluminium mullions doubled the structural frame; removing the grid flattened the vault. | S |
| P2-1 | Batch geometry correction workflow (export → compute → file → apply → ripple) | STR | Needed whenever calibration or a drawing revision moves many elements. | M |
| P2-2 | Evidence picture for user decisions; conflict rules for elevations vs plans | ARS | Decisions went faster with one picture than with text. | S |
| P2-3 | Project protocol hooks (timelog, status board, multi-agent doc rules) | both | The skill ignores project-level process; the project had firm rules. | S |
| P2-4 | Merge the two `revit-api-and-automation.md` into one shared bridge reference | shared | Already a candidate in HANDOFF; this brief adds a third body of content to merge. | M |

---

## 4. ARS facade reference and audit (P0-4, P0-5) `[VERIFIED RSUD]`

### 4.1 New file `ars-to-revit/references/facade.md` + route `facade` (aliases `curtainwall`, `glazing`)
Scope: curtain walls used as window strips, storefronts and skins; their host walls; clearance from the linked structure; corners; parapets above.

**Three situations, decide which one each glass element is before placing:**

| Situation | Model as | Host wall |
|---|---|---|
| Window strip in a masonry wall | curtain wall in the wall plane | wall in the **same plane**, with an opening the size of the strip |
| Storefront bay between columns | one curtain wall per bay, stopping at the column faces | none; piers at columns if drawn |
| Skin in front of slabs and columns | curtain wall outside every structural face | none behind it, or ask (see open question) |

**Rules:**
1. **One plane.** The glass line and the host wall centre line coincide. A strip standing 60–240 mm in front of its wall shows as a dark gap around the frame; the user rejected every instance.
2. **Clear the structure.** The plane is outside every structural face it passes: glass line ≥ face + half the mullion depth (60 for a 50×120 mullion); wall centre ≥ face + half the wall thickness + 3 mm. Faces to test: **columns, beams (edge beams!) and slab edges**, per storey. If flushness with the floors above and below conflicts with clearance, clearance wins and the step is reported.
3. **The wall has an opening behind the glass.** A curtain wall moved or created by the API is not embedded. Cut a rectangular opening: `document.Create.NewOpening(wall, cornerLow, cornerHigh)`. Check with `wall.FindInserts(true,false,true,true)`.
4. **Moving a host does not move its glass**, even when the glass is listed as an insert of the wall (RSUD: wall moved 90 mm, embedded curtain wall stayed). Move both, read both back. `[OPEN]` why.
5. **Corners meet.** After any move, walls and curtain walls at a corner end on each other's line. Walls that were joined follow by themselves; walls that were not stay behind. Rule used: a cross wall whose end is 5–300 mm from the new line is taken to it (300 kept a wall that ended 431 mm short for another reason).
6. **What follows a wall move:** cross walls and partitions, the parapet above (same offset to the wall as before), the wall on the next storey if the facade is meant to be flush, floor finishes at the inner face (not done on RSUD; listed as open).
7. **Storey by storey.** Column faces differ per storey (RSUD row J: 79 679 on Lantai 2, 79 666 on Lantai 4, 79 625 on Lantai 5). Compute the plane per storey, then choose one plane for a flush facade if the differences are small.

**Audit (`scripts/revit/audit_facade.cs`, from `cw_audit.cs`):** for every axis-parallel curtain wall: line, extent, z-range; host candidates (parallel basic wall within 700 mm, overlapping ≥ 30 % in length and in height) with offset `d`, thickness and whether an opening covers the strip; linked structure crossing within 800 mm of the line (**columns, framing, floor edges**), with min/max face; end gaps to the nearest perpendicular exterior wall or curtain wall. Output one line per curtain wall to a file. Done = every strip has `d = 0`, an opening, clearance ≥ rule, both ends closed; or it is on the accepted list with a reason.

**Fix (`host_to_glass_plane.cs`):** config rows `host | new line | glass marks`; moves, cuts the opening if missing, extends cross walls, appends the reason to Comments, reports warnings before/after.

**Open question to ask at setup (it came up three times):** full-height glass with a masonry wall behind it (storefront in front of a wall, skin in front of a wall 165–485 mm back). Options: keep both, remove the wall, or cut openings. Do not decide silently.

**Glass on a column line** (bays drawn between columns but modelled as one long curtain wall through them) is a clash by geometry. Split per bay at the column faces. `[THEORY]` for the split script; RSUD left these and listed them.

### 4.2 `walls.md`
Replace "Not here: curtain walls" with a pointer to `facade.md`. Add to B5b (audit): exterior walls checked against linked structure faces per storey; wall plane vs the plane of the walls above and below.

### 4.3 Lesson for every audit (P0-5)
Add to both `model-validation.md` files and to SKILL.md §4 "Fix the class, not the instance":
> An audit that tests "the structure" must name the categories it tested. Columns, beams and slab edges are three tests. Report the categories not tested.

RSUD: the first facade pass reported "windows clear the structure" after testing columns only. The user then selected two strips that ran through edge beams.

---

## 8. ARS: roofs, coverage, skylights, conflicts

### 8.1 Coverage check (P1-4) `[VERIFIED RSUD]`
Add to `model-validation.md` and a script `audit_coverage.cs`: for every room (or enclosed zone), cast a ray up from the room point; the first hit must be a floor or roof of ARS or the linked STR. Rooms with nothing above are listed. Legitimate cases: stairs, shafts, atria.

For a room that needs a cover and has none on the drawings: the rule says "not drawn → do not model", and the user twice said to close it. Convention used (keep it):
- element with Mark `AR-RF-RFI-nn`, a type named `… - RFI (atap tidak tergambar)`, top at the slab level of that storey;
- Comments state: which sheets show nothing, that STR has no slab, who instructed it and when, `LOW CONFIDENCE`;
- an RFI-ROOF list in the package doc.

### 8.2 Glazed roofs and skylights (P1-5) `[VERIFIED RSUD]`
- **Ownership of framing.** If STR models the steel frame of a glazed roof (arches, purlins), ARS models glass only. Aluminium mullions on the same lines double the frame. User: _"no need to make the glass framing, it's doubling up with the structural model's framing"_. Ask at setup which model owns secondary framing.
- **Removing mullions:** set the roof type's "Interior Type" (both grids) to none; collect leftovers with `OfCategory(OST_CurtainWallMullions)` (`OfClass(typeof(Mullion))` throws).
- **"Clean glass" (no panel lines):** a sloped-glazing roof on a curved extrusion with no grid becomes **one flat panel on the chord**; the vault is lost (RSUD: 537 m² curved became 476 m² flat at eave height). For a clean curved glass surface use a **basic roof type with one glass layer** on the same extrusion. Consequence: it is no longer sloped glazing, so the energy export will not treat it as a skylight by itself. State this to the user and in the package doc; keep the sloped-glazing type for the export if needed.
- **Walls under a vault** (sides and arched gables): curtain wall type with layout None (one panel per wall); gables as profile walls `Wall.Create(doc, IList<Curve> profile, typeId, levelId, false)` with an arc top 30 mm under the roof glass. This works for curtain wall types.
- Deleting curtain grid lines: unlock (`CurtainGridLine.Lock = false`) then delete; set the type layout to None first or they come back.
- Put the wall plane on the structural posts' outer face and say it is an estimate when the drawings only hatch the faces as glass.

### 8.3 Conflicts between elevations, plans and sections (P2-2)
Add to `ars-to-revit/references/drawing-interpretation.md`:
- An elevation element with **nothing behind it on any plan, section or structural sheet** is not modelled; it is a question with an evidence picture. (RSUD: glass from +19 to +26 over a roof, drawn on two elevations only.)
- Elevations can carry a datum offset (RSUD: level ticks 0.9 m below the true base) and a plan shift (2.2–2.4 m, per the architecture chat's notes). Check one known level and one known edge on every elevation before reading heights.
- A title scale can be wrong (sheet says 1:100, drawn 1:400).
- A band on an elevation in front of an open terrace is a free-standing screen or parapet on the terrace edge. Look for structural columns that "carry nothing" on that line: on RSUD the hidden STR group of such columns matched the screen line exactly. Cross-reference `KOLOM TERGAMBAR TANPA BEBAN`-type groups from STR when ARS finds unexplained facade bands.
- **Evidence picture:** one image with the plan crop (line highlighted), the elevation crop and the conflicting sheet, each captioned with sheet number and what it shows. Then 2–3 options, recommended first. Decisions came back in one message.

---

## 12. Tests to add (planted faults)

HANDOFF step 2 asks for a test model with planted faults. Faults that occurred for real on RSUD:

| Fault | Check that must catch it |
|---|---|
| Sheet calibrated 100 mm off in one axis | calibration `check` residuals; edge test offsets all one-sided |
| Beam with the neighbouring tag's type | tag check |
| One beam spanning two tags | tag check (two tags on one beam) |
| Drawn span with no beam | reverse check |
| Beam on the wrong reference level | level vs z audit |
| Column rotated 90° | columns vs drawing |
| Top column 50 mm proud of the slab | column-top audit |
| Column attached to the wrong slab | warnings + point-in-sketch |
| Window strip 150 mm in front of its wall | facade audit `d ≠ 0` |
| Wall with no opening behind a strip | facade audit |
| Strip through an edge beam | facade audit with framing |
| Corner with a 180 mm gap | facade audit end gaps; diagonal ray |
| Enclosed room with no roof | coverage check |
| Sloped glazing with no grid on a vault | panel count 1 and flat bbox |

---

## 13. What is still not known

- Why an embedded curtain wall did not follow its host, and why `Flip()` / `Orientation` behaved inconsistently (§4.1-4, §9.2).
- Whether the 60 mm / 300 mm / 700 mm thresholds hold on another project.
- Splitting long curtain walls at columns by script; floor finishes following moved walls.
- Facade audit against beams and slab edges on every face was proposed on RSUD but not yet run.
- Energy export of a basic glass roof as a skylight.
- None of the repo's own scripts (`check_connectivity.cs`, `audit_columns.cs`, `audit_roof.cs`, `find_duplicates.cs`) were run in these sessions; the RSUD work used its own scripts, now in the handover folder.
