# Lessons learned (tested results only)

One dated line per lesson, newest first, with a topic tag (`#families`, `#placement`, `#reading`, `#bridge`) and the project it came from. Details live in the matching reference.

- 2026-12-15 `#families` CB-1 built at LOD 400 from a parts table (17 solids), loaded, placed, read back exact (BI Modern Office). Hidden construction the sheet does not dimension stays LOW. `casework-families.md` A5, `scripts/revit/family_casework_from_parts.cs`.
- 2026-12-15 `#families` User rule: ask the target LOD first (200 / 300 / 350 / 400). SKILL.md §4.
- 2026-12-15 `#families` `#bridge` Casework template read through the bridge (Revit 2026): Width / Depth / Height / Default Elevation and their planes already exist; origin at the back face; not centred on x = 0. `casework-families.md` A5.
- 2026-12-15 `#placement` First look at an existing AI-made model (BI Modern Office Ged. C typical floor, read-only): built-ins sit in the Furniture category as whole-run families with no Mark or code, sizes differ from the details (cabinet 6215 long vs 5230 / 5750 drawn), lockers are pre-joined runs, and 7 drawn item groups are absent. An existing model needs an inventory and a match-to-catalog step before any placement.
- 2026-12-15 `#reading` BI Modern Office 2B-2C Ged. C: built-ins are bay-and-tier runs, wall to wall with `VOS` widths, fillers and adjusters; dimensions outlined; a 5 read as 3 was caught by adding the chain; list vs sheet names and sizes drift. `drawing-interpretation.md` §2b.
- 2026-12-15 `#families` Same set: two simple core families do not fit; proposal is one generator script fed by a bay-and-tier table. Not run in Revit. `casework-families.md` A5.
