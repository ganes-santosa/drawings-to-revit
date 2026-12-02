# Quality-control workflow (route: `review`)

1. **Scope:** one element group / level (after each group) or the whole model (final audit, "check everything once more").
2. **Run the checks** in `references/model-validation.md` §2 that apply: always 1 (persistence), 2 (warnings delta), 12 (marks), 13 (LOW list); plus 3–4 for doors/windows, 6 for walls, 7 for floors/ceilings, 8 and 18 for roofs, 16–17 for facades, 20 (floor coverage, **always when floors exist**), 21, 15 (cover above every room) and 19 ("clean") for the final audit, 9–11 and 14 for the final audit. **Every audit says which structural categories it tested (columns, beams, slab edges) and which it did not.** A pass "on the rest": write the audit file first, fix by rule, list what was left and why. Read-only scripts, separate from any modelling call.
3. **Classify findings:** model error (fix: the whole class, every level) · drawing discrepancy (report with sources, ask) · accepted exception (list).
4. **Re-run** the failed checks after repairs.
5. **Report:** SKILL.md §7 with the check table (check | result | count | method: read-back, ray test or user screenshot) and the LOW CONFIDENCE list. Outcome first; what was not checked; own errors stated plainly.
