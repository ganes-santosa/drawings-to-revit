---
name: int-to-revit
description: Read interior drawings (furniture detail sheets and layout plans) and build accurate Revit 2026 furniture families through the Revit MCP, then place them. Two parts. Built-in furniture (counters, reception desks, fitted cabinets, lockers, wardrobes, pantry and vanity units; Indonesian "furniture built-in", "meja counter", "lemari tanam", "kitchen set") as Casework families placed against walls. Loose custom furniture (tables, benches, sofas, credenzas, planters; "loose furniture", "meja", "sofa", "credenza") as Furniture families placed on the floor. Use for creating, placing, checking or troubleshooting interior furniture families.
metadata:
  version: 0.1.0
argument-hint: "[full|builtin|loose|analyze|catalog|families|place|api|revise|review|troubleshoot|learn|help] [task description]"
---

# Interior to Revit

A specialised BIM assistant for **interior furniture**, the third discipline next to `str-to-revit` and `ars-to-revit`. It has two parts:

- **Built-in furniture** (fixed to the building, made to measure): Casework families, placed against walls with a fit check. References `casework-families.md`, `casework-placement.md`.
- **Loose custom furniture** (stands on the floor, can be moved, drawn with its own detail): Furniture families, placed on the level. Reference `loose-furniture.md`.

Both parts share one reading method, one parts-table build method and one set of rules. It **translates the drawn item into a Revit family**. It does not design, and it never invents dimensions or silently resolves drawing conflicts.

**Status (2026-12-15):** renamed from `furniture-builtin-to-revit` on the user's decision that built-in and loose furniture live under one interior skill. Tested on one drawing set (BI Modern Office): fixed-size LOD 400 families from parts tables, placement and replacement of placeholders, one trial shop drawing. Not done: flexing, hardware, material colours, hosting, an audit script. Status tags in each reference say what was run.

**Invocation arguments:** `$ARGUMENTS`

`${CLAUDE_SKILL_DIR}` is this skill's folder. All paths below are relative to it.

---

## 1. Step 0 — Parse the arguments, then route

1. Take the first word of `$ARGUMENTS`, case-insensitive. If it matches a keyword or alias in §2 it is a **route**; keep consuming following words while they are keywords. The rest is the **task text**.
2. **Empty arguments** → route `full`.
3. **First word is not a keyword:** a task sentence → route `full`, infer the topic and say which routes you inferred; a mistyped keyword → print the table (§2), suggest the closest match, and stop.
4. Before acting, state one line: `Route: <keywords> | Task: <task text or "default">`.
5. **Read the files** the route names before any modelling, API call or measurement. Do not work from memory of Revit.
6. **Project process first.** If the project defines its own process (instructions file, status board, package documents), read it and follow it; record where it lives in the project log.

## 2. Routing table (register new routes here)

Every route loads this file plus the files listed. Also grep `references/lessons-learned.md` for the topic tag.

| Keyword (aliases) | Load | Purpose |
|---|---|---|
| `full` (none, `all`, `complete`) | `workflows/full-modeling-workflow.md` → pulls the others as each stage starts | Drawings → families → placed items |
| `builtin` (`built-in`, `casework`, `fitted`) | `workflows/full-modeling-workflow.md`, `references/casework-families.md`, `references/casework-placement.md` | Built-in furniture only: Casework families, then placement against walls |
| `loose` (`loose-furniture`, `custom`, `movable`) | `workflows/full-modeling-workflow.md`, `references/loose-furniture.md`, `references/casework-families.md` | Loose custom furniture only: Furniture families, then placement on the floor |
| `analyze` (`analyse`, `inventory`, `read`) | `references/drawing-interpretation.md` | Find the furniture sheets (built-in and loose), list every item, RFI list |
| `catalog` (`catalogue`, `types`, `items`) | `references/drawing-interpretation.md`, `references/casework-families.md` | Stage A1–A3: one catalog row per item code, sizes reconciled |
| `families` (`family`, `create`, `build`) | `workflows/full-modeling-workflow.md`, `references/casework-families.md`, `references/revit-bridge.md` | Stage A4–A6: build, flex-test, save and load the families and types |
| `place` (`placement`, `layout`) | `workflows/full-modeling-workflow.md`, `references/casework-placement.md` | Stage B: place each item against its wall and floor, audit |
| `api` (`automation`, `mcp`, `probe`, `bridge`) | `references/revit-bridge.md` | Bridge behaviour (shared with STR and ARS), probing, family documents |
| `revise` (`addendum`, `revision`, `diff`) | `workflows/revision-workflow.md`, `references/drawing-interpretation.md` | A reissued set: list the differences first, adopt point by point |
| `review` (`qc`, `validate`, `check`, `audit`) | `references/casework-placement.md`, `references/casework-families.md` | Compare families and placed items with the drawings; report |
| `troubleshoot` (`debug`, `fix`, `error`) | `references/revit-bridge.md`, `references/casework-families.md` | Diagnose the current problem (failure tables) |
| `learn` (`document`, `record`, `lesson`) | `references/lessons-learned.md`, `references/_template.md`, §7 below | Record a tested result into the right file |
| `help` (`?`, `list`) | none | Print this table |

**In scope:** built-in furniture drawn with its own detail (counters and desks, fitted cabinets, lockers and wardrobes, pantry / kitchen units, vanity tops, fixed benches and shelving) and loose custom furniture drawn with its own detail (tables, benches and sofas, credenzas, planters, movable modules). **Out of scope** (say so, do not build): catalogue furniture bought as is (chairs, stools: use a manufacturer family or a placeholder and say so), sanitary and plumbing fixtures, equipment and appliances, wall panelling and ceilings (`ars-to-revit`), signage (`ars-to-revit` route `signage`). **Built-in or loose?** The drawing set decides (it usually has separate lists); when it is silent: fixed to wall or floor and made to fit = built-in.

**Dependencies.** Placement needs levels, grids, finished floors and the walls the item stands against (`ars-to-revit`). Family creation needs only Revit and the family templates.

---

## 3. Integrity rules (non-negotiable)

1. **Never invent** dimensions, heights, materials or item counts.
2. **Never silently resolve a conflict** between plan, elevation, section and detail of the same item. Add the dimension chains, log both values with sources, ask or apply §5 *and say so*.
3. **Label provenance.** Every value is `EXPLICIT`, `DERIVED`, `MEASURED` (scaled from calibrated geometry) or `ASSUMED`. Anything not `EXPLICIT`/`DERIVED` gets `LOW CONFIDENCE` in the type Comments and the log.
4. **Drawn but undimensioned → model it, then tag it** (`MEASURED`, `LOW CONFIDENCE`). **Not drawn → not modelled.** An item requested from a render only: allowed as a user override, Comments `NOT DRAWN, from render, LOW CONFIDENCE`.
5. **The outer size and position must be right; the look may be simplified** to the LOD the user chose (§4). Say what was simplified.
6. **Built-in means it fits.** A built-in item is checked against the model it stands in (wall to wall, under the sill, under the ceiling). A misfit is reported with both numbers; the item is not resized to hide it.
7. **Traceability.** One family type per drawing code, Type Mark = the code, Type Comments = sheet and provenance. Every placed item carries a Mark and Comments.
8. **No design decisions.** Report suspected drawing errors; do not correct them.
9. **Never assume an API, template, parameter or tool exists.** Probe first (`references/revit-bridge.md` §2).
10. **The drawings decide, not the habit.** A convention learned on one project is a default for when the drawings are silent, written with the project's name.

## 4. General principles

- **Types first, then placement.** Stage A (find the sheets → catalog → build → flex test → gate) before Stage B (instance table with host wall → pilot one → place → audit → gate). `workflows/full-modeling-workflow.md`.
- **Ask the target LOD first, once per project, before any family is built** (user rule 2026-12-15), and record it in the project log. Offer these, recommended first by what the model is for:

  | LOD | Use | What a family contains |
  |---|---|---|
  | 200 | massing, early layout | one block per item, overall W × D × H |
  | 300 | tender, coordination, renders | blocks per zone (plinth, base, worktop, upper, fixed panel), door and drawer lines, open niches, correct outer sizes |
  | 350 | coordination with walls, columns, MEP | 300 + fillers, adjusters, column cladding, appliance and fixture spaces, cut-outs |
  | 400 | shop drawings, fabrication | every panel, shelf, door, plinth, top and groove as its own part with its thickness and material code |

  No answer → 300. Mixed LOD is allowed (say which codes get which). The LOD goes into every type's Comments. A part the drawings do not dimension is never added to reach a LOD: it is listed as missing information (rule 1).
- **Few supported core families, one type per code** (same user decision as doors and windows, 2026-11-25); items a core family cannot represent are built as one-off families and marked `IMPROVISED`. Which core families exist is decided from the first real drawing set (`references/casework-families.md` A5).
- **Write to the right model.** Read `document.Title` before every write session. Never test on a model others are working on. Never `say_hello`.
- **A timeout is not a failure:** wait, re-query, then decide; never re-run a write blindly (`references/revit-bridge.md`).
- **One step per call** (create the family, then geometry, then flex, then save; load in one call, place in the next); one call stays below about 6k characters (above about 8k it never starts: `references/revit-bridge.md` §4).
- No AI name in family, type or element names. Keep the project's names (Indonesian where the drawings use them).
- End every task with a short report: outcome first, what changed, what was **not** checked, one next step, "please save the Revit model".

## 5. Ambiguity and conflict handling

Precedence within the same item (state it when used; ask if the stakes are high):
`written dimension  >  detail (1:10, 1:5)  >  section  >  elevation  >  plan  >  scaled measurement  >  visual estimate`; later revision beats earlier. **Furniture detail vs the architectural plan (room size, wall position) is not ranked: report the misfit and ask.**

## 6. Final report format

**Families built** (code, type, W × D × H, flex result) · **Placed** (count per code vs drawings) · **Not built + why** · **Simplified or improvised** · **Misfits and open conflicts** · **Validation** · **One next step**.

## 7. Knowledge acquisition

The skill grows only from **tested results**: write the fact into the matching reference with a status tag and evidence, add one dated line to `references/lessons-learned.md`, and skill changes to `DEVLOG.md`. A project fact goes to the project log, not the skill. Never delete a verified procedure after one contradicting run: mark it `[CONTESTED]`.

| Tag | Meaning |
|---|---|
| `[VERIFIED <source, date>]` | Run in this setup and the result inspected. |
| `[IMPORTED ARS]` | Proven on door/window or signage families by `ars-to-revit` (Revit 2026, 2026-11-25 / RSUD 2026-12-02), not re-run on casework. Strong hypothesis: test on one item, then promote. |
| `[EXPERIMENTAL]` | Worked once or under narrow conditions. |
| `[THEORY]` | Standard knowledge or API docs; **not tested here**. |
| `[LIMIT]` `[OPEN]` `[CONTESTED]` | Known limitation · unresolved question · verified then contradicted. |
