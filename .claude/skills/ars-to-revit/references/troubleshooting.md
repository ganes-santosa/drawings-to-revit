# Troubleshooting — symptom index

> Legend: `[VERIFIED src]` `[IMPORTED KPwBI-ARS]` `[IMPORTED STR]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-11-24. Add a row for every newly understood failure; fix detail goes in the element file. `F#` = row in the legacy KPwBI trial-and-error table (`assets/legacy/`).

## How to troubleshoot
1. Reproduce on **one** element. 2. Read the exact error (try/catch, return the inner message). 3. Change the method, don't retry. 4. Verify the fix in the model. 5. Record it (SKILL.md §8).

| Symptom | Likely cause | Fix | Detail | Status |
|---|---|---|---|---|
| Call "times out", Revit seems frozen | Modal dialog (overlap, unjoin, identical instances, cut-out, say_hello) | User dismisses (never Delete); count what committed | revit-bridge §4–6 | [IMPORTED KPwBI-ARS] F7, [VERIFIED 2026-11-24 say_hello] |
| Script timeout, nothing committed | Script too large / `dynamic` | ≲ 4k chars, typed C# | revit-bridge §4–6 | [IMPORTED KPwBI-ARS] F5, F6 |
| `执行失败 … target of an invocation` | Runtime exception | try/catch, return inner message | revit-bridge §4–6 | [IMPORTED KPwBI-ARS] |
| `代码编译错误` | Compile error (quirks) | See revit-bridge §6 | revit-bridge §4–6 | [IMPORTED KPwBI-ARS] |
| Reply doesn't match the script sent | Previous call's late result | Re-query state | revit-bridge §4–6 | [IMPORTED KPwBI-ARS] F36 |
| Elements gone although script said OK | Deleted at commit ("Can't make type") | Verify in a later call | revit-bridge §4–6 | [IMPORTED KPwBI-ARS] F23 |
| Changes landed in the wrong building | Wrong active document | Check `document.Title` before writing | project-setup §2 | [IMPORTED KPwBI-ARS] F32 |
| Window in wall, uncut | Family without Opening | `NewOpening` in family | openings-families | [IMPORTED KPwBI-ARS] F2 |
| Wide window loses its cut | Template host wall too small | Extend host wall first | openings-families | [IMPORTED KPwBI-ARS] F4 |
| Hosted but uncut | Load+place in one call; flip before Regenerate | Re-place in B5 order | openings-placement | [IMPORTED KPwBI-ARS] F3, F19 |
| Family change not taking | LoadFamily doesn't overwrite | Delete Family, load | openings-families | [IMPORTED KPwBI-ARS] F33 |
| Doors vanish on 100 mm walls | Unknown ("Can't make type") | Test one per wall type | openings-placement | [OPEN] F23 |
| Doors clash with windows | Ambiguous keyplan leaders | Overlap check, list doubtful tags | openings-placement | [IMPORTED KPwBI-ARS] F22 |
| Door facing wrong | Raycast on open sides | Use model facts | openings-placement | [IMPORTED KPwBI-ARS] F18 |
| Tags not found by text search | Glyphs split | bbox + nearest number | drawing-interpretation §3 | [IMPORTED KPwBI-ARS] F25 |
| Keyplan positions wrong | Nested PDF transforms | Raster crops with mm rulers | drawing-interpretation §4 | [IMPORTED KPwBI-ARS] F24 |
| Schedule search finds nothing | Outlined text / scans (RSUD, Hunver) | Visual reading; ask the user to point | drawing-interpretation §3 | [VERIFIED 2026-11-24] |
| Everything shifted vs PDF | Global scale | Piecewise per-sheet calibration | drawing-interpretation §4 | [IMPORTED KPwBI-ARS] F15 |
| Plan offsets off by ~100 mm | Calibration from bubble text | Verify on a known element | drawing-interpretation §4 | [IMPORTED KPwBI-ARS] F16 |
| Element misidentified (skylight, frame) | Identity from hatch/shape | Say it's an inference; ask; study render/section | drawing-interpretation §5 | [IMPORTED KPwBI-ARS] F10, F26 |
| User-corrected value lost | Re-derived from drawing | Apply corrections exactly, record | drawing-interpretation §5 | [IMPORTED KPwBI-ARS] F27 |
| API hangs deleting walls | "Can't keep elements joined" | Disallow joins + unjoin first | walls | [IMPORTED KPwBI-ARS] F7 |
| Overlap dialogs placing walls | 1–4 mm overlaps | Snap to exact faces | walls | [IMPORTED KPwBI-ARS] F31 |
| Grey band in niches / slab edge visible | Floor edge beyond wall face | Recreate floor to the wall face | floors | [IMPORTED KPwBI-ARS] F28 |
| Floors overlap dialog | Temporary overlap during rebuild | Order operations | floors | [IMPORTED KPwBI-ARS] F7 |
| Wrong roof faces sloped | Slope by index; radians | By coordinates; rise/run | roofs | [IMPORTED KPwBI-ARS] F8 |
| Roof too high | Sketch at eave top | Sketch = underside; t/cos offset | roofs | [IMPORTED KPwBI-ARS] F9 |
| Architecture misses real columns | Placed on grids | Read positions from the STR link | project-setup §6 | [IMPORTED KPwBI-ARS] F11, F12 |
| Column exposed below fascia | Element stopped short | Look behind/below; extend to slab underside | model-validation §2 | [IMPORTED KPwBI-ARS] F29 |
| Duplicate Type Mark warnings | Types share marks | Unique Type Mark per new type | types-and-materials §5 | [IMPORTED KPwBI-ARS] |
| User dislikes view names | "CLAUDE" in names | Neutral `CHK …` names | SKILL §4 | [IMPORTED KPwBI-ARS] F35 |
| Skill route not found | Row missing/typo | `python scripts/check_skill.py` | SKILL §2 | [VERIFIED 2026-11-24] |
| Dark gap around a window strip | Glass in front of its host wall | One plane; `host_to_glass_plane.cs` | facade §3 rule 1 | [VERIFIED RSUD 2026-11-30] |
| Wall visible behind a curtain wall | API-placed curtain wall is not embedded | `NewOpening(wall, p1, p2)` | facade §3 rule 3 | [VERIFIED RSUD 2026-11-30] |
| Glass stayed when its wall moved | Host move does not move the insert `[OPEN]` | Move both, read back | facade §3 rule 4 | [VERIFIED RSUD 2026-11-30] |
| "Clear of the structure" was wrong | Audit tested columns only | Test columns, beams and slab edges; name what was tested | model-validation | [VERIFIED RSUD 2026-11-30] |
| Glass vault turned flat | Grid removed from sloped glazing on a curve | Basic roof type with a glass layer | roofs §C | [VERIFIED RSUD 2026-11-30] |
| Room open to the sky | No cover drawn, not checked | Cover check; list and ask | roofs §D, model-validation #15 | [VERIFIED RSUD 2026-11-30] |
| Half a script's changes stayed after an error | Script caught the exception | Let errors escape, or reads first / writes last | revit-bridge §5 | [VERIFIED RSUD 2026-11-30] |
| Guess from a screenshot was wrong | Picture misread, or the view moved since | Export view, pixel → ray → element | revit-bridge §8 | [VERIFIED RSUD 2026-11-30] |
| Heights read from an elevation are off by a constant | Elevation datum offset, or wrong title scale | Check one known level and edge per elevation | drawing-interpretation §5 | [VERIFIED RSUD 2026-11-30] |
| Positions ±100 mm off on one sheet | Calibrated from grid lines or bubble text | Bubble circle centres + self-check | drawing-interpretation §4 | [VERIFIED RSUD 2026-11-27] |
| Halls, corridors or the apron have no floor | Floors derived from rooms; open areas are not rooms | Coverage-first floors: remainder of the STR slab | floors F2–F7 | [VERIFIED RSUD-ARS 2026-12-02] |
| Two finishes inside one floor; zones still joined after a blade | Zone not split; 30–100 mm slot at a blade end or beside a wall | `floor_zones.py leak`, then `fix` | floors F4 | [VERIFIED RSUD-ARS 2026-12-02] |
| Floor batch "timed out", next reply is from the earlier call | 70 floors in one call | ≤ 30 per call; count in a separate call | floors F6 | [VERIFIED RSUD-ARS 2026-12-02] |
| Element Comments cut off at the first `|` | Build script split the line on every `|` | Fixed script; read one Comments back | floors F6 | [VERIFIED RSUD-ARS 2026-12-02] |
| Old wall deleted, new wall missing | Reused the deleted wall's Curve in the same call | Numbers first, new lines from numbers | envelope §3 | [VERIFIED RSUD-ARS 2026-12-02] |
| Wall end jumps back after a trim | Auto-join | Disallow the join at that end first | envelope §2 | [VERIFIED RSUD-ARS 2026-12-02] |
| Script read an old version of a file just written | Device bridge commit not yet visible to Revit | Wait; check the line count | revit-bridge §9 | [VERIFIED RSUD-ARS 2026-12-02] |
| Superimposed plan shows the model "very far from as drawn" | Walls read at overview scale, never checked back against the sheet | Two-way diff + tiles at ≤ 15 mm/px | wall-door-verification §2–3 | [VERIFIED RSUD-ARS 2026-12-14] |
| Wall where nothing is drawn, past its drawn end, or through an open passage | Only "drawn → modelled" was checked | Reverse diff; decision tile per hit | wall-door-verification step 5 | [VERIFIED RSUD-ARS 2026-12-14] |
| Interior doors almost all missing | Never counted against the tags; no opening detection | Tag count; white masks + tag contact sheet + match | wall-door-verification step 4 | [VERIFIED RSUD-ARS 2026-12-14] |
| Door tags unreadable by OCR | Lettering is vector outlines in a heavy pen | Redraw the strokes thin on a contact sheet (`wall_door_check.py tags`) | wall-door-verification step 4 | [VERIFIED RSUD-ARS 2026-12-14] |
| "Insert conflicts with joined wall" on many doors | Schedule width wider than the drawn opening | One question with counts before placing | openings-placement B2b 4b | [VERIFIED RSUD-ARS 2026-12-14] |
| Door missing after commit | Wider than its short host wall | Host length ≥ width + 2 × 100 mm | openings-placement B2b 4c | [VERIFIED RSUD-ARS 2026-12-14] |
| New wall right beside an existing one | Drawn wall already modelled on its other face | Parallel-duplicate pre-check on the plan | wall-door-verification step 4 | [VERIFIED RSUD-ARS 2026-12-14] |
| Position off by about 1 m | Coordinate or candidate number read off an image | Coordinates from the data; select by coordinate window | wall-door-verification §2 | [VERIFIED RSUD-ARS 2026-12-14] |
| Room, floor or floor strip in the wrong place after a wall fix | Built on the wrong wall | Dependent sweep | wall-door-verification step 7 | [VERIFIED RSUD-ARS 2026-12-14] |
| Every call times out | Modal dialog open; the timed-out change usually committed | Do not resend; verify by Mark; user reads the dialog | revit-bridge §4 | [VERIFIED RSUD-ARS 2026-12-14] |
| File written, old content read | Bridge re-sent the first content of a known path | New file name every time | revit-bridge §9 | [VERIFIED RSUD-ARS 2026-12-14] |

Parked topics (facade niches F1, F13, F14, F20, F21; site toposolids F30; doc tool F34) stay in `assets/legacy/` until those routes exist.

## Related
`revit-bridge.md`, `revit-api-and-automation.md`, element files.
