#!/usr/bin/env python3
"""parts_table.py - the parts table format (version 2), a checker, and helpers for shapes that are not boxes.

A parts table is a list of text rows, one solid per row. scripts/revit/family_from_parts_run.cs builds it.
All numbers are mm. x runs from the left end, d from the back face (or back edge), z from the floor.

  name;sub;x0;x1;d0;d1;z0;z1                    box (version 1 row, still valid)
  POLY;name;sub;z0;z1;LOOP[|LOOP...]            plan outline pushed up from z0 to z1
  PROF;name;sub;x0;x1;LOOP                      side-section outline (d,z) pushed along x from x0 to x1
  ELEV;name;sub;d0;d1;LOOP                      front-elevation outline (x,z) pushed along d from d0 to d1

  LOOP = points "a,b" or "a,b,r" separated by spaces, in order around the outline (either direction).
         r rounds that corner with radius r. In POLY, loops after the first are holes (a sink cut-out).
  A jobs file holds many families: each starts with "FAMILY;template;family;type;W;D;H;folder", then its rows.
  sub  = subcategory name. The word VOID makes the row a cutter: it is cut out of every solid it touches.
         A VOID row may end with ";cut=text": then it cuts only the parts whose name contains that text.
  Any solid row may end with ";mat=Material name".

  python parts_table.py check <table.txt>      syntax, sizes, overall box; exit 1 on an error
  python parts_table.py --selftest

[VERIFIED 2026-12-15] selftest only (format and geometry helpers). The Revit side is tagged in family_from_parts_1.cs.
"""
import math
import sys

KINDS = ("POLY", "PROF", "ELEV")


def split_mat(row):
    a = row.split(";")
    mat = None
    while a[-1].startswith("mat=") or a[-1].startswith("cut="):
        if a[-1].startswith("mat="):
            mat = a[-1][4:]
        a = a[:-1]
    return a, mat


def parse_loop(text):
    pts = []
    for tok in text.split():
        v = [float(s) for s in tok.split(",")]
        if len(v) not in (2, 3):
            raise ValueError("point '%s' needs a,b or a,b,r" % tok)
        pts.append((v[0], v[1], v[2] if len(v) == 3 else 0.0))
    if len(pts) < 3:
        raise ValueError("a loop needs at least 3 points")
    return pts


def loop_area(pts):
    s = 0.0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        s += a[0] * b[1] - b[0] * a[1]
    return s / 2.0


def fillet_check(pts):
    """Each rounded corner needs room: the tangent length must fit on both edges next to it."""
    n = len(pts)
    need = [0.0] * n
    for i in range(n):
        p, c, q = pts[i - 1], pts[i], pts[(i + 1) % n]
        if c[2] <= 0:
            continue
        u = (p[0] - c[0], p[1] - c[1]); v = (q[0] - c[0], q[1] - c[1])
        lu, lv = math.hypot(*u), math.hypot(*v)
        cosang = max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (lu * lv)))
        ang = math.acos(cosang)
        if ang < 1e-6 or abs(ang - math.pi) < 1e-6:
            raise ValueError("rounded corner on a straight line at %g,%g" % (c[0], c[1]))
        need[i] = c[2] / math.tan(ang / 2.0)
    for i in range(n):
        j = (i + 1) % n
        edge = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
        if need[i] + need[j] > edge + 0.01:
            raise ValueError("corner radii do not fit on the edge from %g,%g to %g,%g" % (pts[i][0], pts[i][1], pts[j][0], pts[j][1]))


def parse_row(row):
    """Return dict(kind, name, sub, mat, box=(x0,x1,d0,d1,z0,z1), loops)."""
    a, mat = split_mat(row.strip())
    if a[0] in KINDS:
        if len(a) != 6:
            raise ValueError("%s row needs 6 fields: %s" % (a[0], row))
        kind, name, sub = a[0], a[1], a[2]
        lo, hi = float(a[3]), float(a[4])
        if hi <= lo:
            raise ValueError("zero or negative thickness: " + row)
        loops = [parse_loop(t) for t in a[5].split("|")]
        if kind != "POLY" and len(loops) > 1:
            raise ValueError("holes are only allowed in POLY rows: " + row)
        for lp in loops:
            if abs(loop_area(lp)) < 1.0:
                raise ValueError("outline has no area: " + row)
            fillet_check(lp)
        us = [p[0] for p in loops[0]]; vs = [p[1] for p in loops[0]]
        if kind == "POLY":
            box = (min(us), max(us), min(vs), max(vs), lo, hi)
        elif kind == "PROF":
            box = (lo, hi, min(us), max(us), min(vs), max(vs))
        else:
            box = (min(us), max(us), lo, hi, min(vs), max(vs))
        return dict(kind=kind, name=name, sub=sub, mat=mat, box=box, loops=loops)
    if len(a) != 8:
        raise ValueError("box row needs 8 fields: " + row)
    v = [float(s) for s in a[2:]]
    if v[1] <= v[0] or v[3] <= v[2] or v[5] <= v[4]:
        raise ValueError("zero or negative size: " + row)
    return dict(kind="BOX", name=a[0], sub=a[1], mat=mat, box=tuple(v), loops=None)


def check(rows):
    """Parse every row. Return (parts, overall box of the solids, subcategories, materials)."""
    parts = [parse_row(r) for r in rows if r.strip() and not r.strip().startswith("#")]
    solids = [p for p in parts if p["sub"] != "VOID"]
    if not solids:
        raise ValueError("no solid parts")
    names = [p["name"] for p in parts]
    dup = sorted(set(n for n in names if names.count(n) > 1))
    if dup:
        raise ValueError("part names used twice: " + ", ".join(dup))
    bb = [min(p["box"][i] for p in solids) if i % 2 == 0 else max(p["box"][i] for p in solids) for i in range(6)]
    subs = sorted(set(p["sub"] for p in solids))
    mats = sorted(set(p["mat"] for p in parts if p["mat"]))
    return parts, bb, subs, mats


def fmt(v):
    return "%g" % round(v, 3)


def box(name, sub, x0, x1, d0, d1, z0, z1, mat=None):
    r = ";".join([name, sub] + [fmt(v) for v in (x0, x1, d0, d1, z0, z1)])
    return r + (";mat=" + mat if mat else "")


def loop_text(pts):
    return " ".join(",".join(fmt(v) for v in (p if len(p) == 3 and p[2] else p[:2])) for p in pts)


def poly(name, sub, z0, z1, pts, holes=(), mat=None):
    r = ";".join(["POLY", name, sub, fmt(z0), fmt(z1), "|".join(loop_text(l) for l in [pts] + list(holes))])
    return r + (";mat=" + mat if mat else "")


def prof(name, sub, x0, x1, pts, mat=None):
    r = ";".join(["PROF", name, sub, fmt(x0), fmt(x1), loop_text(pts)])
    return r + (";mat=" + mat if mat else "")


def elev(name, sub, d0, d1, pts, mat=None):
    r = ";".join(["ELEV", name, sub, fmt(d0), fmt(d1), loop_text(pts)])
    return r + (";mat=" + mat if mat else "")


def rect_pts(x0, x1, d0, d1, r=0):
    return [(x0, d0, r), (x1, d0, r), (x1, d1, r), (x0, d1, r)]


def place_rows(rows, ox, od, quarter_turns=0, oz=0.0):
    """Move a block of BOX rows: turn it by 0-3 quarter turns about its own (0,0), then shift by ox, od, oz.
    Used for the second leg of an L-shape. Rows of other kinds are refused (write them in place)."""
    out = []
    for r in rows:
        p = parse_row(r)
        if p["kind"] != "BOX":
            raise ValueError("place_rows moves boxes only: " + r)
        x0, x1, d0, d1, z0, z1 = p["box"]
        for _ in range(quarter_turns % 4):
            x0, x1, d0, d1 = -d1, -d0, x0, x1
        out.append(box(p["name"], p["sub"], x0 + ox, x1 + ox, d0 + od, d1 + od, z0 + oz, z1 + oz, p["mat"]))
    return out


def turned_rect(cx, cd, length, width, angle_deg):
    """Corner points of a rectangle centred on cx, cd and turned by angle_deg (for parts set at 45 degrees)."""
    a = math.radians(angle_deg); c, s = math.cos(a), math.sin(a)
    pts = []
    for u, v in ((-length / 2, -width / 2), (length / 2, -width / 2), (length / 2, width / 2), (-length / 2, width / 2)):
        pts.append((cx + u * c - v * s, cd + u * s + v * c, 0))
    return pts


def job(template, family, type_name, W, D, H, folder, rows):
    """One family for a jobs file (family_from_parts_run.cs). Checks the rows first."""
    check(rows)
    for v in (template, family, type_name, folder):
        if ";" in v:
            raise ValueError("no ';' allowed in names: " + v)
    return "\n".join([";".join(["FAMILY", template, family, type_name, fmt(W), fmt(D), fmt(H), folder])] + list(rows)) + "\n"


def selftest():
    rows = [
        box("Carcass", "Carcass", 0, 600, 0, 580, 100, 850),
        poly("Top", "Top", 850, 870, rect_pts(0, 600, 0, 600, 30), holes=[rect_pts(100, 500, 100, 500, 20)], mat="Solid surface"),
        prof("Backrest", "Upholstery", 0, 600, [(0, 400), (100, 400), (160, 800), (60, 800)]),
        elev("Leg", "Legs", 0, 50, [(0, 0, 0), (100, 0, 0), (100, 700, 50), (0, 700, 50)]),
        poly("Trapezoid", "Top", 700, 740, [(0, 0), (2100, 0), (1500, 600), (600, 600)]),
        poly("Cutter", "VOID", 0, 900, rect_pts(200, 400, 200, 400)),
    ]
    parts, bb, subs, mats = check(rows)
    assert len(parts) == 6 and bb == [0, 2100, 0, 600, 0, 870], bb
    assert "VOID" not in subs and mats == ["Solid surface"]
    assert parse_row(rows[1])["loops"][1][0] == (100.0, 100.0, 20.0)
    for bad in ("A;B;0;0;0;1;0;1", "POLY;A;B;0;10;0,0 10,0", "POLY;A;B;0;10;0,0,8 10,0,8 10,10 0,10",
                "PROF;A;B;0;10;0,0 5,0 5,5|1,1 2,1 2,2", "A;B;0;1;0;1;0"):
        try:
            parse_row(bad); raise AssertionError("bad row accepted: " + bad)
        except ValueError:
            pass
    try:
        check([rows[0], rows[0]]); raise AssertionError("duplicate name accepted")
    except ValueError:
        pass
    moved = place_rows([box("P", "S", 0, 1000, 0, 600, 0, 850)], 3000, 0, 1)
    assert parse_row(moved[0])["box"] == (2400.0, 3000.0, 0.0, 1000.0, 0.0, 850.0), moved
    t = turned_rect(0, 0, 1000, 1000, 45)
    assert abs(t[0][0]) < 1e-6 and abs(t[0][1] + 707.107) < 0.01
    j = job("Metric Casework.rft", "F", "T", 600, 600, 870, "C:/x", rows)
    assert j.startswith("FAMILY;Metric Casework.rft;F;T;600;600;870;C:/x\n") and j.count("\n") == 7
    print("selftest OK: 6 row kinds parsed, overall box, holes, rounded corners, 5 bad rows and a duplicate name caught, quarter turn, 45 degree rectangle")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        selftest()
    elif len(sys.argv) > 2 and sys.argv[1] == "check":
        try:
            parts, bb, subs, mats = check(open(sys.argv[2], encoding="utf-8").read().splitlines())
        except ValueError as e:
            print("ERROR " + str(e)); sys.exit(1)
        print("OK %d parts | x %g..%g  d %g..%g  z %g..%g | subcategories: %s | materials: %s" % (
            len(parts), bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], ", ".join(subs), ", ".join(mats) or "none"))
    else:
        print(__doc__)
