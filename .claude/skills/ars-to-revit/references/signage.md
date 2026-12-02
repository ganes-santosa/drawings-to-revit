# Signage and other small Generic Model families built by script

> Legend: `[VERIFIED RSUD-ARS 2026-12-02]` run on the RSUD Cakung architecture model by the modelling agent and read back, not re-run here · `[VERIFIED 2026-11-25]` run in this repo's sessions · `[THEORY]` `[OPEN]` (SKILL.md §8).
> Last reviewed: 2026-12-02 · Source: `assets/field-reports/2026-12-02-rsud-cakung-ars-floors-envelope.md` §7. Family documents through the bridge: `revit-bridge.md` §5, `openings-families.md`.

## 1. Scope
Building name signs, logos and similar small items as Generic Model families: model text, a logo from a vector outline, placement on a face. Door and window families: `openings-families.md`.

**Drawn or not.** Signage drawn on an elevation is modelled from it. Signage **requested by the user from a render** and not on any drawing is allowed as a user override: Comments must say `NOT DRAWN, from render, LOW CONFIDENCE`, it is listed in the project log, and every report says it is not on the drawings (SKILL.md §3.4; renders carry no authority for sizes: `drawing-interpretation.md` §2).

## 2. Procedure `[VERIFIED RSUD-ARS 2026-12-02]`
1. **New family:** `app.NewFamilyDocument(@"…\Family Templates\English\Metric Generic Model.rft")`. `app.FamilyTemplatePath` returns the root; the `.rft` is under `English\`. A wrong path throws before any try/catch: check `File.Exists` first.
2. **Logo from the vector outline:** centre line as lines and 3-point arcs → `CurveLoop.CreateViaThicken` → `NewExtrusion` on an XZ sketch plane.
3. **Text:** `FamilyCreate.NewModelText(text, type, sketchPlane, pos, HorizontalAlign.Center, depth)`. On `ModelTextType`, `get_Parameter(BuiltInParameter.TEXT_SIZE / TEXT_FONT)` returned null: use `LookupParameter("Text Size")`, `LookupParameter("Bold")`.
4. **Fit the text to a drawn width:** set a size, Regenerate, read the bounding box, scale the size by target / actual, re-centre by bounding box. Bold Arial is about 6 % wider than regular.
5. **Save, load, place** (in separate calls: `revit-bridge.md` §5): `NewFamilyInstance(point, symbol, level, StructuralType.NonStructural)`, set `INSTANCE_FREE_HOST_OFFSET_PARAM`, rotate about Z. Mark and Comments as for every element.
6. **Verify:** bounding box width and height against the drawn size; a ray from outside hits the sign before the wall. When its wall moves, the sign moves with it (`envelope.md` step 7).

## 3. Failure cases
| Symptom | Cause | Fix | Status |
|---|---|---|---|
| Script fails before any message | Template path wrong (`.rft` is under `English\`) | Build the full path; `File.Exists` | [VERIFIED RSUD-ARS 2026-12-02] |
| Text size or bold cannot be set | BuiltInParameter lookups return null on `ModelTextType` | `LookupParameter("Text Size")`, `("Bold")` | [VERIFIED RSUD-ARS 2026-12-02] |
| Text wider than drawn | Font metrics; bold is ~6 % wider | Fit by bounding box | [VERIFIED RSUD-ARS 2026-12-02] |

## Related
`openings-families.md`, `envelope.md`, `revit-bridge.md`, `drawing-interpretation.md` §2.
