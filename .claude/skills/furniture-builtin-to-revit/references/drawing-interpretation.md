# Reading built-in furniture drawings

> Legend: `[VERIFIED src]` `[IMPORTED ARS]` `[EXPERIMENTAL]` `[THEORY]` `[LIMIT]` `[OPEN]` (SKILL.md §7).
> Last reviewed: 2026-12-15 · First set read: **BI Modern Office 2B-2C, Gedung C** (Bank Indonesia interior fit-out, tender issue 2026-07-03, designer's package `F.01`–`F.06`, 44 A3 sheets; all 31 codes read from their first sheet, extra section sheets not yet). `[VERIFIED BI-MO 2026-12-15]` = seen on those sheets, no Revit. Other lines stay `[THEORY]` until a set shows them.

## 1. What counts as built-in
Fixed to the building and made to measure: it has its own detail drawing and usually runs wall to wall or wraps a column. Loose furniture is bought as a product and appears only as a plan symbol or in a furniture list. When a sheet mixes both, the title and the legend decide; when they are silent, ask. `[THEORY]`

## 2. Where the items are `[THEORY]`
- **Sheet titles to search** (English and Indonesian): `DETAIL INTERIOR`, `DETAIL FURNITURE`, `FURNITURE BUILT-IN` / `BUILT IN`, `FIXED FURNITURE`, `DETAIL MEJA COUNTER`, `MEJA RESEPSIONIS`, `NURSE STATION`, `MEJA KASIR`, `LEMARI` / `LEMARI TANAM`, `KABINET`, `KITCHEN SET` / `PANTRY`, `MEJA WASTAFEL` / `VANITY`, `CREDENZA`, `BACKDROP`, `RAK`.
- **Find them:** `python ${CLAUDE_SKILL_DIR}/scripts/find_schedules.py <folder|pdf> --sheets --discipline ars` prints the sheet map; search it for the words above. The schedule finder has no furniture ranking yet `[OPEN]`: add one to `shared/scripts/find_schedules.py` after the first two real sets.
- **One item, several views:** plan (width and depth chains), front elevation (height chain, door and drawer divisions), section (depth, top thickness, plinth, shelf levels), sometimes an axonometric and material notes. Views of one item may sit on different sheets.
- **Where it stands:** interior layout plans, enlarged room plans (`DENAH INTERIOR`, `DENAH FURNITURE`, `DENAH PERLETAKAN`), interior elevations of the room.
- **Sets with no interior details** (tender sets often stop at the architectural plan): the item is only an outline on the plan. Then it is `MEASURED`, `LOW CONFIDENCE`, envelope detail level only, and the missing detail is an RFI.

## 2b. What the BI Modern Office set shows `[VERIFIED BI-MO 2026-12-15]`
- **The set itself splits the furniture:** folders and drawing lists `Built-in Furniture` (sheets `F.xx`), `Loose Custom Furniture` (`FC.xx`: sofa, meja, credenza) and a separate loose buy-out package. Follow the set's own split before applying §1.
- **Package layout:** one PDF per group (`F.01` counter, `F.02` kabinet, `F.03` kabinet loker, `F.04` pantry, `F.05` counter lavatory, `F.06` kabinet waterpoint), 1–3 sheets per code. Sheet title = item name + code in brackets, as real text. **One drawing list per level** says which codes that level uses (that is the count source by level); the positions are on the level's `denah built-in furniture` / layout plan.
- **Views per code:** `TAMPAK ATAS` (plan, with the wall behind hatched), `TAMPAK A/B/C` (elevations, 1:20 or 1:25), `POTONGAN-n` (sections at the numbered section marks above the elevation), `DETAIL-a/b` at 1:5.
- **Dimensions are outlined, not text** (only the title block is searchable): read them visually. The font's `5` and `3` look alike at 110 dpi: CB-4's base doors read as 600/500/**300**/500/600 until the chain (must equal 2820) and a 300 dpi crop showed 500. **Add the chain before trusting a digit.**
- **Typical build-up of a tall unit (2700 high):** plinth (`skirting`) 100 · doors · 20 finger groove · doors · 30 `adjuster` under the ceiling; wall-to-wall units add a 270 fixed panel on top and **60 or 20 fillers at each end**. These are this project's values: read them per code.
- **`(VOS)` / `(VERIFY ON SITE)` after an overall width** = the unit runs wall to wall and the real width follows the room (24 of 31 codes carry it on a width or depth). The fillers and adjuster are what absorbs the difference.
- **Small chain mismatches are normal:** parts 3472 vs written 3470 (PTR.C-1), 2502 vs 2500 (PTR.C-2), 3076 / 3077 vs 3075 (CB.C-6). Record both; RFI; do not pick.
- **Names and codes drift between the list and the sheets:** list `kabinet filing 1000x600mm`, sheet title and all views 1000 × **500** (CB-1); list `kabinet sekretaris`, sheet title `KABINET APAR` (CB.C-6); code `CB-3` in three level lists has no sheet of that name (sheets are `CB.C-3` and `CB.C3-3`); variants carry suffixes `A`, `'`, and a level infix (`CB.C3-4` = level 3 version).
- **Things drawn inside that are not the furniture:** fire extinguisher (APAR), TV, fridge / mini bar, microwave, water dispenser, gallon rack ("refer ke matref loose"), sink, tap, basin, soap dispenser, hand dryer, LED strips, sockets. Record them as cut-outs or notes; they belong to other packages.
- **Not everything stands on the floor or is a full box:** the lavatory counter hangs 230 above the floor with a 240-deep mirror cabinet above it; the water dispenser cabinet has no base and an upper cabinet 400 deep in a 500 recess; the secretary counter is a shell around a loose desk (WS-1).
- **A suffix does not tell you what changed.** `'` was a mirror every time (CB.C3-4', CB.C-4A', CB.C-6', PTR.C-3'); `A` / `B` / `C` were different things each time: shallower (CB-2A 325 deep), another plan shape (PTR.C-2 straight, PTR.C-2A an **L** with two wall runs), other bay widths (PTR.C-1A), another width (LVT.C-2A 1925, LVT.C-2B 2025), free-standing with a finished back (CB.C-4B). "Kiri / kanan" in the name was not a mirror either. Read every variant as its own item.
- **Columns and wall steps shape the unit:** fixed panels 750–1380 wide clad an existing column inside the run (CB.C3-4, CB.C-4A, CB.C-4C); one unit has two depths, 600 and 450 (CB.C-5A); one sits 225 off the wall (CB.C-4A). The plan view shows it; the elevation alone does not.
- **Part of the written width can be empty floor** for a loose appliance (PTR.C-3: 700 of 2170 is the fridge space).
- **Position source:** each level has one multi-page layout PDF (A2); its page `DENAH BUILT IN FURNITUR` (1:250) shows the grid with bay dimensions, a **hexagon tag with the code at every item**, and a legend table of the codes used on that level. Tags are outlined, not text. The same PDF holds `DENAH LOOSE FURNITUR CUSTOM`, finishes, partitions and ceilings. Seen on one level only; the file named `Lantai 4` carries the sheet title `GED. C - LANTAI 3` `[OPEN: check which is right before using it]`.
- Material codes in ovals (`LM-2`, `MTL-1`, `ST-12`, `HT-11`, `GL-3`, `WP-3`) refer to the material reference book (`referensi material IFO`): record the code, do not guess the material.

## 3. Reading rules
- Render the sheet at ~125 dpi for layout, crop each view at 200–300 dpi for digits `[IMPORTED ARS]`. Outlined (non-text) dimensions are common: read visually.
- **Add every chain** and compare with the written total; compare the same dimension across plan, elevation and section. Record both values on a mismatch; never pick silently `[IMPORTED ARS]` (door/window schedules disagreed on 7 of 66 codes on KPwBI).
- Note the **size basis**: overall including the top overhang, or carcass only.
- Heights are from the finished floor unless the drawing says otherwise; note which. `[THEORY]`
- Scanned sets: no text layer, stamps over dimensions; read at ≥ 200 dpi and flag hidden digits LOW `[IMPORTED ARS]`.
- Calibrate a layout plan from its grid bubbles before measuring (`scripts/pdf_calibrate.py`); never one global scale `[IMPORTED ARS]`.
- **False friends** `[OPEN]`: list here the terms that looked like furniture and were not (wall panelling, backdrop cladding, sanitary counters cast in concrete).

## 4. RFI and log
Every conflict, missing dimension and uncounted item goes to the RFI log (`assets/examples/rfi-log-template.md`) with sheet and page. The catalog and the detail-level decision go to the shared project log.
