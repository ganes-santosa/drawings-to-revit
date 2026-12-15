<!-- SHARED COPY - do not edit here. Edit shared/references/revit-bridge.md in the repo, then run tools/sync_shared.py -->
# Revit bridge — how the MCP connection behaves, for both skills

> Legend: `[VERIFIED src date]` run and inspected · `[VERIFIED RSUD date]` run on the RSUD Cakung models by the modelling agent · `[IMPORTED KPwBI]` earlier project, not re-run · `[EXPERIMENTAL RSUD]` one project's numbers · `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 · One original in `shared/references/`; merged from both skills' `revit-api-and-automation.md` (which now hold only the environment record and skill-specific notes).

## 1. Scope
Everything about talking to Revit through `mcp-server-for-revit` that is the same for structure and architecture: probing, script limits, timeouts, transactions, dialogs, Revit 2026 API facts, export files, which document is active, finding what the user points at, and working from a cloud session.

## 2. Probe (first call in a session, on a model the user said is free for this work)
- Tools are `mcp__mcp-server-for-revit__<tool>` locally and `mcp__remote-devices__mcp-server-for-revit__<tool>` from a cloud session; load schemas with ToolSearch `select:<full name>`. Calls fail with `connect to revit client failed` until Revit is open with the add-in running `[VERIFIED 2026-11-20]`.
- **Never `say_hello`:** its modal dialog blocks the API and the call times out `[VERIFIED 2026-11-24]`. `get_current_view_info` answers at once.
```csharp
var sb = new System.Text.StringBuilder();
sb.AppendLine("Title: " + document.Title + " | " + document.PathName);
sb.AppendLine("Revit: " + document.Application.VersionNumber);
foreach (Document d in document.Application.Documents) sb.AppendLine("Open: " + d.Title + (d.IsLinked ? " (linked)" : ""));
foreach (Level l in new FilteredElementCollector(document).OfClass(typeof(Level))) sb.AppendLine(l.Name + " " + Math.Round(l.Elevation * 304.8));
return sb.ToString();
```
`[VERIFIED 2026-11-24]`. Record the result in the project log. Tools: `send_code_to_revit` (C# body of `Execute`, `document` in scope, **a transaction already open**, return a string); `get_selected_elements`, `ai_element_filter`, `get_available_family_types` read-only; the `create_*` tools exist but are unpiloted `[THEORY]`: prefer scripts. `operate_element` Delete is permanent: ask first.

## 3. Which document, which model `[VERIFIED RSUD 2026-11-30]`
- **The active document can change between sessions without notice** (two models open, STR and ARS). Every script starts its report with its own name and `document.Title`; before the first write of a session, compare the title with the package being worked on. All repo scripts do this.
- From the architecture model, read the structure through `RevitLinkInstance.GetLinkDocument()`; it cannot be changed from there. A structural fix requested while ARS is active is queued, or the user is asked to switch documents.
- **One coordinate conversion per project**, written in the project log: `plan mm = internal feet × 304.8 + (OFFX, OFFY)`. Scripts take it as the two constants `OFFX`, `OFFY`; never retype a different one per script.

## 4. Calls, timeouts and out-of-step replies
- **Keep scripts around 4–5k characters**, typed C# (`dynamic` timed out), `Func<>` lambdas instead of local functions. A 9k script timed out three times with nothing committed; split in three it ran in under a second `[IMPORTED KPwBI]`.
- **A call above about 8,000 characters never starts** `[VERIFIED 2026-12-15, BI Modern Office]`: 8.4k and 10k scripts timed out three times with no line executed (checked with a step log written to a text file); 5.8k and 6.3k ran. Two ways round it, both run: (1) **load long code once and keep it in memory**: a first call stores a `Func<>` with `AppDomain.CurrentDomain.SetData("name", func)`, later calls fetch it with `GetData` and call it, so each later call is only its data (furniture `family_from_parts_1.cs` / `_2.cs` / `_run.cs`); (2) **send long data in pieces** to a text file with `File.AppendAllLines`, then run from the file. A stored function is gone when Revit closes: the run script says so and asks for the loaders again.
- **A step log finds where a silent call stopped**: `File.AppendAllText(log, time + step)` after each step, read the file in the next call. **A failure dialog blocks the bridge**: subscribe a lambda to `Application.FailuresProcessing` for the length of the script (delete warnings, `ProceedWithRollBack` on errors, report the texts) and unsubscribe in `finally` `[VERIFIED 2026-12-15]` (handler installed and run; no failure was raised in those runs).
- **A timeout is usually slowness, not a failure: the script often completed** `[VERIFIED RSUD 2026-11-30]`. After a timeout: wait, **re-query the state**, then decide. Never re-run a write blindly. (RSUD: 32 of 32 rods existed after one "timeout"; a script with 5 wall moves, 5 end edits and a new wall reported a timeout and had completed.)
- **The next call can return the previous script's result** `[VERIFIED RSUD]`. Start every report with a label that identifies the script and the counts it should produce; distrust a reply that does not match.
- Seen again on floors `[VERIFIED RSUD-ARS 2026-12-02]`: 70 `Floor.Create` per call exceeded the timeout but completed, and the reply to the next call was that call's result. Keep batches small (≤ 30 floors), skip existing Marks, count in a separate call.
- What is slow: loops with `document.Regenerate()` inside (wall moves, joins), dozens of commits, nested loops of API calls. Batches of about 4 host-wall moves ran normally `[EXPERIMENTAL RSUD]`. Copy element data into arrays, compute, write only what changed (700 × 700 beams in under a second) `[VERIFIED RSUD]`. Log progress to a text file inside long loops `[VERIFIED 2026-11-25]`.
- **One level per call** for heavy rebuilds (several levels raised "insufficient memory" and rolled everything back) `[VERIFIED RSUD 2026-11-24]`.
- Errors arrive in Chinese: `执行失败: Exception has been thrown by the target of an invocation` = runtime exception; `代码编译错误` = compile error with a line number; `代码执行超时` = timeout `[IMPORTED KPwBI]`.

## 5. Transactions and partial commits
- The bridge wraps the script in one transaction. **An exception that escapes rolls everything back. An exception the script catches (returning a string) commits everything done before it** `[VERIFIED RSUD 2026-11-30]` (type parameters were changed, then a collector threw; the change stayed). So: reads and checks first, writes last; either let errors escape or read back what committed.
- An exception in the **reporting** part rolled back the modelling too: keep reporting in a separate read-only call `[VERIFIED RSUD 2026-11-24]`.
- **Read back in a separate call.** Values read in the same script after a change can be stale (`Wall.Orientation` after `Flip()`, `Flipped`; `HOST_AREA_COMPUTED` reads 0 until `document.Regenerate()`) `[VERIFIED RSUD]`. Revit may also delete elements at commit ("Can't make type") although the script returned OK `[IMPORTED KPwBI]`.
- **Delete and create in one call is a trap** `[VERIFIED RSUD-ARS 2026-12-02]`: reusing the `Curve` of a wall deleted in the same call made `Wall.Create` throw, and the delete alone was committed. Record geometry as numbers before deleting; build new curves from the numbers.
- **Unexpected dialog: ask the user to press Cancel, not OK,** then count what committed (both a commit and a rollback were seen) `[VERIFIED RSUD-ARS 2026-12-02]`.
- A script that opens its own Transaction on a document that is not the active one threw and changed nothing `[VERIFIED RSUD-ARS 2026-12-02]`: write only to the active document; check `document.Title` at the start of every task, even inside one chat.
- `[OPEN]` `Wall.Flip()` on curtain walls toggled `Flipped` while `Orientation` did not change. Do not use `Orientation` to decide a curtain wall's exterior side; check in a plan view.
- **Modal dialogs freeze the API and look like timeouts:** floors or walls overlapping, "Can't keep elements joined", "identical instances in the same place", moving or changing a model group, "circular chain of references" (hosted floor openings), "Can't make cut-out". The next call times out too. The user dismisses it (**Unjoin / OK, never Delete**); then count what committed `[VERIFIED RSUD]`. Avoid overlap warnings by construction (delete the old element first in the same call).
- **Silent failure handling** `[VERIFIED 2026-11-25]`: subscribe `app.FailuresProcessing += h` (delete warnings; on errors `e.SetProcessingResult(FailureProcessingResult.ProceedWithRollBack)`), unsubscribe in `finally`: the commit returns `RolledBack` instead of a dialog. It does not catch failures raised inside `FamilyManager.Set` in a family document.
- `document.IsModifiable` is always true, so `SketchEditScope` cannot start: **floor sketches cannot be edited**; rebuild the floor (`Floor.Create`) and delete the old one `[VERIFIED RSUD]`. `EditFamily` fails for the same reason; family documents work through `Application.OpenDocumentFile` / `NewFamilyDocument` with an own Transaction, SaveAs, Close, `LoadFamily(path, out fam)` `[VERIFIED 2026-11-25]`.
- Persist between calls with `AppDomain.CurrentDomain.SetData/GetData` (while Revit stays open) `[IMPORTED KPwBI]`. One concern per script: create types → set parameters → place, in separate calls.

## 6. Revit 2026 API facts met
| Fact | Tag |
|---|---|
| `ElementId.IntegerValue` does not exist: `.Value` (long), `new ElementId(long)`; or filter with `OfCategory(BuiltInCategory…)` | `[VERIFIED RSUD]` |
| `int[]` literals may fail: `double[]` / `long[]`. `out` is a keyword. `Element` has no `SketchId` (cast to `Floor`). `Document.HasOpenTransaction` does not exist. No `WallType.CrossSection` | `[VERIFIED RSUD]` `[IMPORTED KPwBI]` |
| `Substring(0, n)` on a short string throws: always `Math.Min(n, s.Length)`. This aborted a floor rebuild batch | `[VERIFIED RSUD 2026-11-30]` |
| A list that still holds an element deleted earlier in the script throws "referenced object is not valid": collect, delete last, or re-query by Mark in a new call | `[VERIFIED RSUD]` |
| `OfClass(typeof(Mullion))` throws: `OfCategory(OST_CurtainWallMullions)`. `Mullion.Lock` getter throws when `Lockable` is false | `[VERIFIED RSUD 2026-11-30]` |
| Some BuiltInParameters are absent (e.g. `ROOF_CURVE_OVERHANG`): guard, or use object methods | `[IMPORTED KPwBI]` |
| `ElementIntersectsElementFilter`-style clash scripts threw; bounding-box overlap checks were reliable | `[IMPORTED KPwBI]` |
| `StructuralType.Brace` lets Revit re-attach member ends (moved up to 15 m): place steel as Beam | `[VERIFIED RSUD 2026-11-25]` |
| Setting `LocationCurve.Curve` on a beam resets `STRUCTURAL_BEAM_END0/1_ELEVATION` to 0: read the offsets first, write them back | `[VERIFIED RSUD]` |
| **Solid Booleans without changing the model** work and are fast: `GeometryCreationUtilities.CreateExtrusionGeometry`, `BooleanOperationsUtils.ExecuteBooleanOperation(a, b, Difference)` in try/catch per cutter (a few throw: log their position), `SolidUtils.SplitVolumes`, `PlanarFace.GetEdgesAsCurveLoops`; `HostObjectUtils.GetTopFaces` + `GetGeometryObjectFromReference`; other open documents through `Application.Documents` (no link needed). 36 slabs × 398 cutters ran in 2.5 s | `[VERIFIED RSUD-ARS 2026-12-02]` |
| `ModelTextType`: `get_Parameter(BuiltInParameter.TEXT_SIZE / TEXT_FONT)` returns null, use `LookupParameter("Text Size")`; `app.FamilyTemplatePath` is the root, templates are under `English\` | `[VERIFIED RSUD-ARS 2026-12-02]` |
| Work through the bridge: `NewFootPrintRoof(curves, level, type, out mc)` + `set_DefinesSlope`, `ROOF_LEVEL_OFFSET_PARAM`; `Create.NewOpening(wall, p1, p2)`; shaft `NewOpening(baseLevel, topLevel, CurveArray)`; `Wall.Create` with a profile; `ColumnAttachment.*`; `ImageExportOptions`; `ReferenceIntersector` with links; `ElementTransformUtils.MoveElement` / `CopyElement`; `BooleanOperationsUtils`; `File.ReadAllLines` / `WriteAllText` | `[VERIFIED RSUD]` |

## 7. Patterns
- One concern per script; return structured text (`id | mark | result`); read back after every write; report counts.
- **Re-runnable batches** `[THEORY]`: read the Marks already in the model and skip those rows, so a retry after a timeout places only what is missing. Needs a unique Mark per row; run `scripts/revit/find_duplicates.cs` after any retry.
  ```csharp
  var have = new HashSet<string>(new FilteredElementCollector(document).OfCategory(BuiltInCategory.OST_StructuralFraming)
      .WhereElementIsNotElementType().Select(e => e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)?.AsString() ?? ""));
  // per row: if (have.Contains(mark)) { sb.AppendLine(mark + "|skip, exists"); continue; }
  ```
- **File hand-off** `[VERIFIED RSUD]`: large inputs and outputs go through text files (`File.ReadAllLines`, `File.WriteAllText`), never inline data. Folder: `<project log folder>\exports\`.
- **Fixed export formats** (`scripts/revit/export_elements.cs` `[THEORY]` generic version; the formats are the ones RSUD used). Pipe-separated, one element per line, **plan mm**, Comments last because it may contain `|`. Every Python check reads these; do not invent another layout.
  - beams: `id|mark|family|type|x0|y0|x1|y1|zmin|zmax|refLevel|b|h|L or A|group|comments`
  - columns: `id|mark|family|type|xmin|ymin|xmax|ymax|zmin|zmax|baseLevel|b|h|C|group|comments`
  - floors: `F|id|mark|level|type|topZ|area m2|comments`, then per sketch loop `P|L:x,y:x,y;A:x0,y0:xm,ym:x1,y1;…`
  - Keep the file written before any batch change (`beams_before_<change>.txt`) so the change can be reviewed or reversed.
- **Visual check** `[IMPORTED KPwBI]`: duplicate a 3D view (`CHK <AREA> 3D`), crop box not section box, hide levels and grids, `ImageExportOptions` to a folder, compare with the elevation.

## 8. When the user points (screenshot, nothing selected) `[VERIFIED RSUD 2026-11-30]`
First choice stays `get_selected_elements`. A selection can hold an **opening**, not the wall or the glass: resolve its host. With a screenshot only, do not guess from the picture:
1. `scripts/revit/export_view.cs`: exports the visible region of the active view to a PNG of fixed width. Compare it with the screenshot. **The user may have moved the view since**: if they do not match, say so and ask for a selection.
2. Read the pixel coordinates of the arrow tips in the export.
3. `scripts/revit/view_pick_rays.cs`: pixel → point on the view plane (`UIView.GetZoomCorners()`, `View3D.GetOrientation()`, `right = forward × up`) → ray along the view direction with `ReferenceIntersector`, links included. Reports the first three hits per pixel with element, Mark and point; link hits resolve through `GetLinkDocument().GetElement(reference.LinkedElementId)`.
4. Only then query the neighbourhood (walls, floors, structure in a box) and decide.
- Orthographic 3D views only; a perspective view needs the eye point as ray origin `[THEORY]`.
- A "black hole" in a shaded view is a ray that reaches nothing or a far floor: the first hit tells which roof or wall is missing.
- The user's words can name the wrong side or level (RSUD: both items in one screenshot were on another storey than the picture suggested). The ray decides.
- **`scripts/revit/ray_first_hit.cs` verifies a fix:** rays from outside must hit glass at every window strip and the wall face beside it; a diagonal ray at a corner must not pass through; a ray up from a room must hit a floor or roof. "Verified" in a report names the method: ray test, read-back or user screenshot.

## 9. Cloud session linked to the user's PC `[VERIFIED RSUD 2026-11-30]`
- Drawings are **staged** into the workspace and results **committed** back. A commit can write a stale copy: wait a few seconds after writing, then check sizes with a directory listing (one document write was lost this way). Staged copies are snapshots: re-stage a document before editing it if another agent may have written.
- **A file committed to the PC may not be visible to Revit for some seconds** `[VERIFIED RSUD-ARS 2026-12-02]`: a script read a 101-line version after a 103-line commit. Wait, or check the line count, before running a script that reads it.
- File names with `~` are refused by staging. Used on RSUD: `File.Copy` through a Revit script into the exports folder under a clean name; tell the user.
- The workspace may allow no installs. The Python scripts run on **either pdfplumber or PyMuPDF** through `scripts/pdfio.py`, plus Pillow and numpy; nothing else.
- Large script inputs and outputs go through files on the PC, then stage.
- Revit journals give independent timing of agent calls and human UI events (`%LOCALAPPDATA%\Autodesk\Revit\Autodesk Revit 2026\Journals`) `[VERIFIED RSUD-ARS 2026-12-02]` (seen; no tool in this repo yet).

## Related
`troubleshooting.md`, `model-validation.md`, `revit-api-and-automation.md` (this skill's environment record), `workflows/revision-workflow.md`.
