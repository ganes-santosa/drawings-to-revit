#!/usr/bin/env python3
"""casework_run_parts.py - parts table for a built-in item made of runs and bays, from a catalog spec (JSON).
Output feeds scripts/revit/family_from_parts_run.cs. Replaces tall_cabinet_parts.py (its CB-1 table is reproduced).

  python casework_run_parts.py spec.json          print the parts table
  python casework_run_parts.py --selftest

Spec (all mm; x from the left end, d from the back face, z from the floor):
  W, D, H        overall size of the item. The result is checked against it: a wrong chain stops the script.
  runs           list of runs. One straight item = one run. Base + wall cabinets = two runs (different z0 and D).
                 An L-shape = two runs, the second with "turn": 1 and "at": [x, d].
  tops           worktops: x0, x1, d0, d1, z0, t, optional r (corner radius), cutouts [[x0, x1, d0, d1, r], ...]
                 (sink, hob, cable hole), upstand {t, h}, mat.
  frames         steel frames: x0, x1, d0, d1, z0, z1, s (section size), optional legs_x (extra leg lines),
                 rails_z (extra rail levels), mat. Makes posts and rails as square bars.
  panels         single boards, screens, cladding, tile: [name, sub, x0, x1, d0, d1, z0, z1] (+ optional material).
  raw            rows written by hand in the parts-table format (POLY / PROF / ELEV / VOID), passed through.

Run keys: name, bays (left to right), D, H (top of the run above its own z0, adjuster included),
  z0 (0; > 0 = wall-hung or on a kerb), d0 (0; offset from the item's back face), x0 (0),
  plinth (100; 0 = none), adjuster (0; ceiling filler strip height), t (20 panel), td (20 front), ts (shelf, = t),
  back (true), finished_back (false; true adds a finish panel behind, for free-standing units),
  grooves (false; true puts a groove rail and a fixed shelf between door tiers, as on the tall cabinets),
  turn (0-3 quarter turns) and at [x, d] for a turned leg.
Bay keys: w, kind, and optional d (own depth: stepped depth), h (own height: stepped height),
  doors (number of leaves side by side, default 1), tiers [[z0, z1], ...] (door or front tiers, heights above the run's z0),
  fronts [h1, h2, ...] (drawer front heights bottom to top), shelves [z, ...], rail (z of a hanger rail), gap (2 between drawer fronts),
  fascia (true: a fixed panel closes the front from the last tier up to the top of the bay).
Bay kinds: doors, open, drawers, pullout (one tall front on a pull-out box), flap (one front, no box),
  empty (nothing is built: fridge, dispenser, passage; the bay still counts in the width chain).

What the sheets do not dimension (back panel, shelf set-back, drawer box, hidden joints) follows the CB-1 pilot
assumptions and stays LOW CONFIDENCE. [VERIFIED 2026-12-15] selftest only; see DEVLOG for what was built in Revit.
"""
import json
import sys

from parts_table import box, poly, rect_pts, place_rows, check


def run_rows(run, prefix=""):
    t = run.get("t", 20); td = run.get("td", 20); ts = run.get("ts", t)
    D, H = run["D"], run["H"]
    pl = run.get("plinth", 100); adj = run.get("adjuster", 0)
    bays = run["bays"]
    out = []
    names = set()

    def add(name, sub, x0, x1, d0, d1, z0, z1, mat=None):
        name = prefix + name
        if name in names:
            raise ValueError("part name used twice: " + name)
        names.add(name)
        out.append(box(name, sub, x0, x1, d0, d1, z0, z1, mat))

    xs = [0]
    for b in bays:
        xs.append(xs[-1] + b["w"])
    geo = []
    for b in bays:
        geo.append(None if b.get("kind", "doors") == "empty" else (b.get("d", D), b.get("h", H)))
    for i, b in enumerate(bays):
        kind = b.get("kind", "doors")
        if kind == "empty":
            continue
        tag = "B%d " % (i + 1)
        xa, xb = xs[i], xs[i + 1]
        bd, bh = geo[i]
        Dc = bd - td                      # carcass depth; fronts sit in front of it
        top = bh - adj
        tiers = b.get("tiers")
        if kind == "drawers":
            gap = b.get("gap", 2); z = pl; tiers = []
            for fh in b["fronts"]:
                tiers.append([z, z + fh]); z += fh + gap
            if abs(tiers[-1][1] - top) > 0.01:
                raise ValueError("%sbay %d: plinth + drawer fronts + gaps reach %g, the bay top is %g" % (prefix, i + 1, tiers[-1][1], top))
        elif tiers is None:
            tiers = [[pl, top]]
        fascia = b.get("fascia", False)   # a fixed panel closes the front from the last tier up to the top
        if kind != "open" and not fascia and abs(tiers[-1][1] - top) > 0.01:
            raise ValueError("%sbay %d: last tier ends at %g, the bay top is %g" % (prefix, i + 1, tiers[-1][1], top))
        # sides: one shared divider between two neighbours of the same depth and height, otherwise an own side
        share_l = i > 0 and geo[i - 1] == geo[i]
        share_r = i < len(bays) - 1 and geo[i + 1] == geo[i]
        if share_l:
            xi0 = xa + t / 2.0
        else:
            add(tag + "Side L", "Carcass", xa, xa + t, 0, Dc, 0, top); xi0 = xa + t
        if share_r:
            add(tag + "Divider R", "Carcass", xb - t / 2.0, xb + t / 2.0, 0, Dc, 0, top); xi1 = xb - t / 2.0
        else:
            add(tag + "Side R", "Carcass", xb - t, xb, 0, Dc, 0, top); xi1 = xb - t
        if run.get("back", True):
            add(tag + "Back", "Carcass", xi0, xi1, 0, t, 0, top)
        if run.get("finished_back", False):
            add(tag + "Back finish", "Finish", xa, xb, -td, 0, 0, top)
        add(tag + "Bottom", "Carcass", xi0, xi1, t, Dc, pl, pl + t)
        add(tag + "Top", "Carcass", xi0, xi1, t, Dc, top - t, top)
        if run.get("grooves", False):
            for k in range(len(tiers) - 1):
                g0, g1 = tiers[k][1], tiers[k + 1][0]
                add(tag + "Groove rail %d" % (k + 1), "Carcass", xi0, xi1, Dc - t, Dc, g0, g1)
                add(tag + "Fixed shelf %d" % (k + 1), "Carcass", xi0, xi1, t, Dc, g1, g1 + t)
        for k, z in enumerate(b.get("shelves", [])):
            add(tag + "Shelf %d" % (k + 1), "Shelves", xi0, xi1, t, Dc - t, z, z + ts)
        if "rail" in b:
            add(tag + "Hanger rail", "Hardware", xi0, xi1, Dc / 2.0 - 12.5, Dc / 2.0 + 12.5, b["rail"], b["rail"] + 25)
        if pl > 0:
            add(tag + "Plinth", "Plinth", xa, xb, Dc - t, Dc, 0, pl)
        if adj > 0:
            add(tag + "Adjuster", "Adjuster", xa, xb, Dc - 15, Dc, top, bh)
        if kind == "open":
            continue
        if fascia:
            add(tag + "Fixed panel", "Fronts", xa, xb, Dc, bd, tiers[-1][1], top)
        n = b.get("doors", 1)
        for ti, (z0, z1) in enumerate(tiers):
            if kind == "drawers" or kind == "pullout":
                label = "Drawer %d" % (ti + 1) if kind == "drawers" else "Pull-out %d" % (ti + 1)
                add(tag + label + " front", "Fronts", xa, xb, Dc, bd, z0, z1)
                bt = 15; bx0, bx1 = xi0 + 13, xi1 - 13; bz0, bz1 = z0 + 30, z1 - 30; bdp0 = t + 30
                if bz1 - bz0 > 2 * bt and bx1 - bx0 > 4 * bt:
                    add(tag + label + " box L", "Drawer boxes", bx0, bx0 + bt, bdp0, Dc, bz0, bz1)
                    add(tag + label + " box R", "Drawer boxes", bx1 - bt, bx1, bdp0, Dc, bz0, bz1)
                    add(tag + label + " box back", "Drawer boxes", bx0 + bt, bx1 - bt, bdp0, bdp0 + bt, bz0, bz1)
                    add(tag + label + " box bottom", "Drawer boxes", bx0 + bt, bx1 - bt, bdp0 + bt, Dc, bz0, bz0 + bt)
            elif kind == "flap":
                add(tag + "Flap %d" % (ti + 1), "Fronts", xa, xb, Dc, bd, z0, z1)
            elif kind == "doors":
                for di in range(n):
                    add(tag + "Door T%d L%d" % (ti + 1, di + 1), "Doors", xa + (xb - xa) * di / float(n), xa + (xb - xa) * (di + 1) / float(n), Dc, bd, z0, z1)
            else:
                raise ValueError("unknown bay kind: " + kind)
    rows = place_rows(out, run.get("x0", 0), run.get("d0", 0), 0, run.get("z0", 0))
    if run.get("turn", 0) or "at" in run:
        at = run.get("at", [0, 0])
        rows = place_rows(rows, at[0], at[1], run.get("turn", 0))
    return rows


def top_rows(i, tp):
    name = tp.get("name", "Worktop %d" % (i + 1))
    r = tp.get("r", 0)
    holes = [rect_pts(c[0], c[1], c[2], c[3], c[4] if len(c) > 4 else 0) for c in tp.get("cutouts", [])]
    for c in tp.get("cutouts", []):
        if not (tp["x0"] < c[0] < c[1] < tp["x1"] and tp["d0"] < c[2] < c[3] < tp["d1"]):
            raise ValueError("cut-out %s is not inside the worktop" % c)
    rows = [poly(name, "Worktop", tp["z0"], tp["z0"] + tp["t"], rect_pts(tp["x0"], tp["x1"], tp["d0"], tp["d1"], r), holes, tp.get("mat"))]
    up = tp.get("upstand")
    if up:
        rows.append(box(name + " upstand", "Worktop", tp["x0"], tp["x1"], tp["d0"], tp["d0"] + up["t"], tp["z0"] + tp["t"], tp["z0"] + tp["t"] + up["h"], tp.get("mat")))
    return rows


def frame_rows(i, fr):
    name = fr.get("name", "Frame %d" % (i + 1)); s = fr.get("s", 40); mat = fr.get("mat", "Steel")
    x0, x1, d0, d1, z0, z1 = fr["x0"], fr["x1"], fr["d0"], fr["d1"], fr["z0"], fr["z1"]
    rows = []
    legs = sorted(set([x0, x1 - s] + [lx for lx in fr.get("legs_x", [])]))
    for k, lx in enumerate(legs):
        for side, dd in (("back", d0), ("front", d1 - s)):
            rows.append(box("%s post %d %s" % (name, k + 1, side), "Frame", lx, lx + s, dd, dd + s, z0, z1, mat))
    levels = sorted(set([z1 - s] + list(fr.get("rails_z", []))))
    for k, rz in enumerate(levels):
        for side, dd in (("back", d0), ("front", d1 - s)):
            for m in range(len(legs) - 1):
                rows.append(box("%s rail %d.%d %s" % (name, k + 1, m + 1, side), "Frame", legs[m] + s, legs[m + 1], dd, dd + s, rz, rz + s, mat))
        if d1 - d0 > 2 * s:
            for m, lx in enumerate(legs):
                rows.append(box("%s cross rail %d.%d" % (name, k + 1, m + 1), "Frame", lx, lx + s, d0 + s, d1 - s, rz, rz + s, mat))
    return rows


def parts(spec):
    rows = []
    for i, run in enumerate(spec.get("runs", [])):
        prefix = (run.get("name", "R%d" % (i + 1)) + " ") if len(spec.get("runs", [])) > 1 else ""
        rows += run_rows(run, prefix)
    for i, tp in enumerate(spec.get("tops", [])):
        rows += top_rows(i, tp)
    for i, fr in enumerate(spec.get("frames", [])):
        rows += frame_rows(i, fr)
    for p in spec.get("panels", []):
        rows.append(box(p[0], p[1], *p[2:8], mat=(p[8] if len(p) > 8 else None)))
    rows += list(spec.get("raw", []))
    _, bb, _, _ = check(rows)
    want = [0, spec["W"], 0, spec["D"], spec.get("z0", 0), spec["H"]]
    if any(abs(a - b) > 0.01 for a, b in zip(bb, want)):
        raise ValueError("the parts span x %g..%g d %g..%g z %g..%g, the item is W %g D %g H %g (from z %g)" % (
            bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], spec["W"], spec["D"], spec["H"], spec.get("z0", 0)))
    return rows


def selftest():
    # 1. CB-1 (BI Modern Office), the table that was built and read back in Revit on 2026-12-15
    got = parts({"W": 1000, "D": 500, "H": 2700, "runs": [{"D": 500, "H": 2700, "adjuster": 30, "grooves": True, "bays": [
        {"w": 1000, "doors": 2, "tiers": [[100, 880], [900, 2670]], "shelves": [500, 1338, 1776, 2214]}]}]})
    geo = sorted(p.split(";", 2)[2] for p in got)
    want = sorted([
        "0;20;0;480;0;2670", "980;1000;0;480;0;2670", "20;980;0;20;0;2670", "20;980;20;480;100;120",
        "20;980;20;480;900;920", "20;980;20;480;2650;2670", "20;980;460;480;880;900",
        "20;980;20;460;500;520", "20;980;20;460;1338;1358", "20;980;20;460;1776;1796", "20;980;20;460;2214;2234",
        "0;1000;460;480;0;100", "0;1000;465;480;2670;2700",
        "0;500;480;500;100;880", "500;1000;480;500;100;880", "0;500;480;500;900;2670", "500;1000;480;500;900;2670"])
    assert geo == want, "CB-1 table differs"
    # 2. a made-up pantry: base run with drawers, an empty fridge bay and a stepped bay, wall cabinets, top with a sink
    spec = {"W": 2400, "D": 600, "H": 2200, "runs": [
        {"name": "Base", "D": 600, "H": 850, "bays": [
            {"w": 600, "kind": "drawers", "fronts": [200, 200, 346]},
            {"w": 600, "kind": "doors", "doors": 2, "shelves": [450]},
            {"w": 600, "kind": "empty"},
            {"w": 600, "kind": "pullout", "d": 500}]},
        {"name": "Wall", "D": 400, "H": 700, "z0": 1500, "plinth": 0, "bays": [
            {"w": 1200, "kind": "doors", "doors": 2, "shelves": [340]}, {"w": 1200, "kind": "open"}]}],
        "tops": [{"x0": 0, "x1": 2400, "d0": 0, "d1": 600, "z0": 850, "t": 20, "cutouts": [[700, 1100, 100, 500, 50]],
                  "upstand": {"t": 20, "h": 100}, "mat": "Solid surface"}]}
    rows = parts(spec)
    names = [r.split(";")[0] if not r.startswith("POLY") else r.split(";")[1] for r in rows]
    assert "Base B1 Drawer 3 box bottom" in names and "Wall B1 Door T1 L2" in names and "Worktop 1 upstand" in names
    assert not any(n.startswith("Base B3") for n in names), "the empty bay must stay empty"
    assert "Base B1 Divider R" in names and "Base B2 Side R" in names and "Base B4 Side L" in names
    assert any(r.startswith("POLY;Worktop 1;Worktop;850;870;") and "|700,100,50" in r for r in rows)
    # 3. L-shape: the second leg is turned a quarter turn and starts at the end of the first
    ell = parts({"W": 2000, "D": 1600, "H": 850, "runs": [
        {"name": "A", "D": 600, "H": 850, "bays": [{"w": 2000, "kind": "open"}]},
        {"name": "B", "D": 600, "H": 850, "turn": 1, "at": [2000, 600], "bays": [{"w": 1000, "kind": "open"}]}]})
    assert check(ell)[1] == [0, 2000, 0, 1600, 0, 850]
    # 4. steel frame with cladding panels, and the chain checks
    fr = parts({"W": 1200, "D": 600, "H": 850, "frames": [{"x0": 0, "x1": 1200, "d0": 0, "d1": 600, "z0": 0, "z1": 830, "legs_x": [580]}],
                "panels": [["Counter top tile", "Finish", 0, 1200, 0, 600, 830, 850, "Tile"]]})
    assert len(fr) == 6 + 4 + 3 + 1, len(fr)
    for bad in ({"W": 900, "D": 500, "H": 850, "runs": [{"D": 500, "H": 850, "bays": [{"w": 1000}]}]},
                {"W": 600, "D": 600, "H": 850, "runs": [{"D": 600, "H": 850, "bays": [{"w": 600, "kind": "drawers", "fronts": [200, 200]}]}]},
                {"W": 600, "D": 600, "H": 850, "runs": [{"D": 600, "H": 850, "bays": [{"w": 600, "tiers": [[100, 800]]}]}]}):
        try:
            parts(bad); raise AssertionError("chain error not caught")
        except ValueError:
            pass
    print("selftest OK: CB-1 reproduced (17 parts); pantry with drawers, empty bay, stepped depth, wall run and sink cut-out (%d parts); L-shape; steel frame; 3 chain errors caught" % len(rows))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    elif len(sys.argv) > 1:
        print("\n".join(parts(json.load(open(sys.argv[1], encoding="utf-8")))))
    else:
        print(__doc__)
