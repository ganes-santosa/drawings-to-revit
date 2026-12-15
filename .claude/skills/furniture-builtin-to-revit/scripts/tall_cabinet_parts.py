#!/usr/bin/env python3
"""tall_cabinet_parts.py - parts table for a straight tall cabinet (plinth, door tiers with
grooves, adjuster) from a few catalog numbers. Output feeds scripts/revit/family_casework_from_parts.cs.

[VERIFIED 2026-12-15] reproduces the hand-written CB-1 table (BI Modern Office) part for part (--selftest).
The construction rules are the CB-1 pilot assumptions; what the detail sheet does not dimension
(back panel, shelf depth, door gaps, sides to the floor) stays LOW CONFIDENCE.

  python tall_cabinet_parts.py '{"W":1000,"D":500,"H":2700,"tiers":[[100,880],[900,2670]],"bays":[500,500],"shelves":[500,1338,1776,2214]}'
  python tall_cabinet_parts.py --selftest

Keys: W, D, H overall mm; tiers = door tiers bottom to top as [z0, z1]; bays = door widths left to right;
shelves = underside heights; optional t (panel, 20), td (door, 20), ts (shelf, = t), adjuster (30).
The plinth height is the bottom of the first tier. Parts: name;subcategory;x0;x1;d0;d1;z0;z1
(x from the left end, d from the back face, z from the floor).
"""
import json
import sys


def parts(spec):
    W, D, H = spec["W"], spec["D"], spec["H"]
    t = spec.get("t", 20); td = spec.get("td", 20); ts = spec.get("ts", t); adj = spec.get("adjuster", 30)
    tiers, bays, shelves = spec["tiers"], spec["bays"], spec.get("shelves", [])
    if abs(sum(bays) - W) > 0.01:
        raise ValueError("bays add up to %s, width is %s" % (sum(bays), W))
    if abs(tiers[-1][1] + adj - H) > 0.01:
        raise ValueError("last tier top + adjuster is %s, height is %s" % (tiers[-1][1] + adj, H))
    Dc, top, pl = D - td, H - adj, tiers[0][0]
    out = []
    def add(name, sub, x0, x1, d0, d1, z0, z1):
        out.append("%s;%s;%g;%g;%g;%g;%g;%g" % (name, sub, x0, x1, d0, d1, z0, z1))
    add("Side L", "Carcass", 0, t, 0, Dc, 0, top)
    add("Side R", "Carcass", W - t, W, 0, Dc, 0, top)
    add("Back", "Carcass", t, W - t, 0, t, 0, top)
    add("Bottom", "Carcass", t, W - t, t, Dc, pl, pl + t)
    for i in range(len(tiers) - 1):
        g0, g1 = tiers[i][1], tiers[i + 1][0]
        add("Groove rail %d" % (i + 1), "Carcass", t, W - t, Dc - t, Dc, g0, g1)
        add("Divider %d" % (i + 1), "Carcass", t, W - t, t, Dc, g1, g1 + t)
    add("Top", "Carcass", t, W - t, t, Dc, top - t, top)
    for i, z in enumerate(shelves):
        add("Shelf %d" % (i + 1), "Shelves", t, W - t, t, Dc - t, z, z + ts)
    add("Plinth", "Plinth", 0, W, Dc - t, Dc, 0, pl)
    add("Adjuster", "Adjuster", 0, W, Dc - 15, Dc, top, H)
    for ti, (z0, z1) in enumerate(tiers):
        x = 0
        for bi, b in enumerate(bays):
            add("Door T%d B%d" % (ti + 1, bi + 1), "Doors", x, x + b, Dc, D, z0, z1)
            x += b
    return out


def selftest():
    got = parts({"W": 1000, "D": 500, "H": 2700, "tiers": [[100, 880], [900, 2670]], "bays": [500, 500],
                 "shelves": [500, 1338, 1776, 2214]})
    geo = sorted(p.split(";", 2)[2] for p in got)
    want = sorted([
        "0;20;0;480;0;2670", "980;1000;0;480;0;2670", "20;980;0;20;0;2670", "20;980;20;480;100;120",
        "20;980;20;480;900;920", "20;980;20;480;2650;2670", "20;980;460;480;880;900",
        "20;980;20;460;500;520", "20;980;20;460;1338;1358", "20;980;20;460;1776;1796", "20;980;20;460;2214;2234",
        "0;1000;460;480;0;100", "0;1000;465;480;2670;2700",
        "0;500;480;500;100;880", "500;1000;480;500;100;880", "0;500;480;500;900;2670", "500;1000;480;500;900;2670"])
    assert geo == want, "CB-1 table differs"
    for bad in ({"W": 900, "D": 500, "H": 2700, "tiers": [[100, 2670]], "bays": [500]},
                {"W": 500, "D": 500, "H": 2700, "tiers": [[100, 2600]], "bays": [500]}):
        try:
            parts(bad); raise AssertionError("chain error not caught")
        except ValueError:
            pass
    print("selftest OK: CB-1 table reproduced (17 parts), width and height chain errors caught")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    elif len(sys.argv) > 1:
        print("\n".join(parts(json.loads(sys.argv[1]))))
    else:
        print(__doc__)
