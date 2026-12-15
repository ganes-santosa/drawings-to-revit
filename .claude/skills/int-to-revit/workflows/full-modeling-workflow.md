# Built-in furniture workflow — drawings → families → placed items

Three stages, in order. **Do not place until Stage A has passed its gate.** Details: `references/drawing-interpretation.md` (reading), `references/casework-families.md` (Stage A), `references/casework-placement.md` (Stage B), `references/revit-bridge.md` (bridge), `workflows/revision-workflow.md` (reissued sets).

```
Stage 0  Scope and prerequisites
Stage A  FAMILIES   find the sheets → extract → reconcile and catalogue → map to Revit → build → flex test → verify (gate)
Stage B  PLACEMENT  find the layout → instance table with host wall → clean → pilot one → place once → audit → verify (gate)
Stage C  CLOSE-OUT  log, learn, report
```

## Stage 0 — Scope and prerequisites
1. Scope from the task text: which items, rooms, levels. **Target LOD asked first and recorded** (SKILL.md §4).
2. Project log: `<drawing set folder>\_log\project-log.md`, shared with the other skills. Reuse its setup (units, levels, grids, coordinates); do not redo it.
3. **Right model:** the user has named the Revit model; `document.Title` matches. Family building alone may use a scratch project.
4. Family folder: ask at first use; default `<repo>/families/Casework/` (git-ignored). Template folder: probe, do not assume (`casework-families.md` A5).

## Stage A — Families
- **A1 Find the sheets** (`drawing-interpretation.md` §2). Nothing found → ask the user to point to the sheet.
- **A2 Extract every item** at 300 dpi; add every dimension chain.
- **A3 Reconcile and catalogue:** plan vs elevation vs section of the same item; codes on the layout vs codes detailed; write `assets/examples/item-catalog-template.csv` rows, saved with the project log.
- **A4 Map:** per code `exists` / `core family` / `one-off family` / `blocked`.
- **A5 Build** one step per call; **flex test inside the family before saving**.
- **A6 Gate:** every type read back against the catalog (W, D, H, parts), category, unique Type Mark, persistence in a later call. **Stop here** until it passes or the user accepts the exceptions.

## Stage B — Placement
- **B1 Layout:** interior / furniture layout plans per level, latest revision first, calibrated from grid bubbles.
- **B2 Instance table:** one row per item with its host wall(s), floor, position, rotation, source.
- **B2b Clean:** de-duplicate, counts vs the catalog, fit check against the model (SKILL.md rule 6).
- **B4 Pilot one**, read back in a later call. **B5 Place once**, one level per call.
- **B5b Audit and repair**, **B6 Gate** (`casework-placement.md`).

## Stage C — Close-out
Log (catalog, counts, assumptions, misfits, improvised items) · Learn (`references/lessons-learned.md`) · Report (SKILL.md §6) + "please save the Revit model".
