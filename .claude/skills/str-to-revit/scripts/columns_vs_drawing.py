#!/usr/bin/env python3
"""Columns: the plan's drawn outlines against the model, per storey.

  columns_vs_drawing.py hist   FILE.pdf PAGE
      Line widths of the small rectangles on the sheet, to find the column line weight.
  columns_vs_drawing.py shapes FILE.pdf PAGE --cal cal.json --lw 0.57 [--lw-tol 0.05] [--max-pt 9] [--out shapes.txt]
      Column outlines (rectangles of the column line weight inside the grid area) in plan mm:
      kind|x|y|w|h   (kind R = rectangle).
  columns_vs_drawing.py check  --shapes shapes.txt --cols cols.txt --z0 6000 --z1 10000
      Match nearest within 700 mm among the model columns standing in that storey (z window, mm).
      Reports MISSING (drawn, not modelled), EXTRA (modelled, not drawn), ROT (b and h swapped),
      SIZE (differs > 60 mm: only a hint, see below) and POS (centre off > 30 mm).

Model export (plan mm, written by scripts/revit/export_elements.cs, kind = columns):
  id|mark|family|type|xmin|ymin|xmax|ymax|zmin|zmax|baseLevel|b|h|kind|group|comments

Authority (RSUD user rule; ask again on a new project): the TABLE size governs over the drawn
outline; the plan governs POSITION and ROTATION.  So SIZE rows are questions, POS and ROT rows
are model errors.  L-shaped and round columns are not handled: list them and check by eye.
Thresholds (700 / 60 / 30 mm) come from one project.  `--selftest` plants the faults.
"""
import argparse, collections, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def small_rects(pg, max_pt):
    """Closed axis-parallel rectangles up to max_pt: (x0, y0, x1, y1, linewidth), from 4 chained segments or a rect."""
    by = collections.defaultdict(list)
    for x0, y0, x1, y1, lw, _d in pg.segments():
        if abs(x1 - x0) <= max_pt and abs(y1 - y0) <= max_pt and (abs(x1 - x0) > 0.8 or abs(y1 - y0) > 0.8):
            by[round(lw, 2)].append((x0, y0, x1, y1))
    out = []
    for lw, segs in by.items():
        hs = [(min(a, c), max(a, c), b) for a, b, c, d in segs if abs(b - d) < 0.05]
        vs = [(min(b, d), max(b, d), a) for a, b, c, d in segs if abs(a - c) < 0.05]
        seen = set()
        for h0, h1, y in hs:
            for g0, g1, y2 in hs:
                if y2 <= y + 0.8 or abs(g0 - h0) > 0.1 or abs(g1 - h1) > 0.1:
                    continue
                left = any(abs(x - h0) < 0.1 and abs(v0 - y) < 0.1 and abs(v1 - y2) < 0.1 for v0, v1, x in vs)
                right = any(abs(x - h1) < 0.1 and abs(v0 - y) < 0.1 and abs(v1 - y2) < 0.1 for v0, v1, x in vs)
                key = (round(h0, 1), round(y, 1), round(h1, 1), round(y2, 1))
                if left and right and key not in seen:
                    seen.add(key); out.append((h0, y, h1, y2, lw))
    return out


def cmd_hist(n):
    import pdfio
    rects = small_rects(pdfio.Page(n.pdf, n.page), n.max_pt)
    c = collections.Counter(r[4] for r in rects)
    print("line width (pt) | small closed rectangles")
    for lw, k in sorted(c.items(), key=lambda x: -x[1]):
        print(f"  {lw:5.2f} | {k}")
    print("Pick the width whose count is close to the number of columns on the sheet; confirm on a crop.")


def get_shapes(pg, cal, lw, lw_tol, max_pt, box=None):
    out = []
    for x0, y0, x1, y1, w in small_rects(pg, max_pt):
        if abs(w - lw) > lw_tol:
            continue
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if box and not (box[0] <= cx <= box[2] and box[1] <= cy <= box[3]):
            continue
        ax, ay = cal.to_mm(x0, y0); bx, by = cal.to_mm(x1, y1)
        s = ("R", (ax + bx) / 2, (ay + by) / 2, abs(bx - ax), abs(by - ay))
        if not any(abs(s[1] - t[1]) < 30 and abs(s[2] - t[2]) < 30 for t in out):
            out.append(s)
    return out


def cmd_shapes(n):
    import pdfio
    from pdf_calibrate import calib
    cal = calib(n.cal, n.page)
    pg = pdfio.Page(n.pdf, n.page)
    xs, ys = [p for p, _ in cal.xk], [p for p, _ in cal.yk]
    box = (min(xs) - 25, min(ys) - 25, max(xs) + 25, max(ys) + 25)        # the grid area, not legends or details
    sh = get_shapes(pg, cal, n.lw, n.lw_tol, n.max_pt, box)
    lines = [f"{k}|{x:.0f}|{y:.0f}|{w:.0f}|{h:.0f}" for k, x, y, w, h in sh]
    if n.out:
        open(n.out, "w", encoding="utf-8").write("# kind|x|y|w|h (plan mm)\n" + "\n".join(lines) + "\n")
    print("\n".join(lines)); print(f"# {len(sh)} column outlines")


def read_cols(path):
    out = []
    for ln in open(path, encoding="utf-8"):
        t = ln.rstrip("\n").split("|", 15)
        if len(t) < 10 or ln.startswith("#"):
            continue
        try:
            x0, y0, x1, y1, z0, z1 = (float(v) for v in t[4:10])
        except ValueError:
            continue
        out.append({"id": t[0], "mark": t[1], "type": t[3], "x": (x0 + x1) / 2, "y": (y0 + y1) / 2, "bw": x1 - x0, "bh": y1 - y0, "z0": z0, "z1": z1})
    return out


def read_shapes(path):
    out = []
    for ln in open(path, encoding="utf-8"):
        t = ln.rstrip("\n").split("|")
        if len(t) >= 5 and not ln.startswith("#"):
            out.append((t[0], float(t[1]), float(t[2]), float(t[3]), float(t[4])))
    return out


def check(shapes, cols, z0, z1, reach=700.0, pos_tol=30.0, size_tol=60.0):
    mm = [m for m in cols if m["z0"] < z1 - 100 and m["z1"] > z0 + 100]
    pairs = sorted((((s[1] - m["x"]) ** 2 + (s[2] - m["y"]) ** 2) ** 0.5, i, j) for i, s in enumerate(shapes) for j, m in enumerate(mm))
    hit_s, hit_m, rows = {}, {}, []
    for dist, i, j in pairs:
        if dist > reach:
            break
        if i in hit_s or j in hit_m:
            continue
        hit_s[i] = j; hit_m[j] = i
    for i, s in enumerate(shapes):
        if i not in hit_s:
            rows.append(("MISSING", f"drawn {s[3]:.0f}x{s[4]:.0f} at {s[1]:.0f},{s[2]:.0f}: no model column within {reach:g} mm")); continue
        m = mm[hit_s[i]]
        dx, dy = m["x"] - s[1], m["y"] - s[2]
        square = abs(s[3] - s[4]) < size_tol
        if not square and (s[3] > s[4]) != (m["bw"] > m["bh"]) and abs(m["bw"] - m["bh"]) > 1:
            rows.append(("ROT", f"{m['mark']} {m['type']}: drawn {s[3]:.0f}x{s[4]:.0f}, model {m['bw']:.0f}x{m['bh']:.0f} (b and h swapped) at {s[1]:.0f},{s[2]:.0f}"))
        elif abs(s[3] - m["bw"]) > size_tol or abs(s[4] - m["bh"]) > size_tol:
            rows.append(("SIZE", f"{m['mark']} {m['type']}: drawn {s[3]:.0f}x{s[4]:.0f}, model {m['bw']:.0f}x{m['bh']:.0f} at {s[1]:.0f},{s[2]:.0f} (table governs: check the table, then ask)"))
        if abs(dx) > pos_tol or abs(dy) > pos_tol:
            rows.append(("POS", f"{m['mark']}: model is {dx:+.0f},{dy:+.0f} mm from the drawn centre {s[1]:.0f},{s[2]:.0f}"))
    for j, m in enumerate(mm):
        if j not in hit_m:
            rows.append(("EXTRA", f"{m['mark']} {m['type']} at {m['x']:.0f},{m['y']:.0f}: nothing drawn within {reach:g} mm"))
    return rows, len(mm)


def cmd_check(n):
    rows, nm = check(read_shapes(n.shapes), read_cols(n.cols), n.z0, n.z1)
    for k, msg in rows:
        print(f"{k}|{msg}")
    c = collections.Counter(k for k, _ in rows)
    print(f"# storey z {n.z0:g}..{n.z1:g}: model columns {nm}; " + ", ".join(f"{k} {c.get(k, 0)}" for k in ("MISSING", "EXTRA", "ROT", "SIZE", "POS")))
    return 1 if rows else 0


def selftest():
    import pdfio
    from reportlab.pdfgen import canvas  # type: ignore
    from pdf_calibrate import Calibration
    d = tempfile.mkdtemp(); path = os.path.join(d, "c.pdf"); H = 400
    c = canvas.Canvas(path, pagesize=(400, H)); c.setLineWidth(0.57)
    for cx, cy, w, h in ((100, 100, 4, 4), (200, 100, 4, 4), (300, 100, 6, 3), (100, 200, 4, 4), (200, 200, 4, 4)):
        c.rect(cx - w / 2, H - cy - h / 2, w, h)
    c.setLineWidth(0.2); c.rect(250, 150, 5, 5)          # a hatch box of another weight: ignored
    c.save()
    cal = Calibration([(100, 0), (300, 30000)], [(100, 0), (200, 15000)])
    col = lambda i, x, y, w, h: f"{i}|K-{i}|F|K1|{x - w / 2}|{y - h / 2}|{x + w / 2}|{y + h / 2}|0|4000|L1|{w}|{h}|C|-|K1"
    rows_in = [col(1, 0, 0, 600, 600), col(2, 15045, 0, 600, 600),      # 45 mm off
               col(3, 30000, 0, 450, 900),                              # rotated
               col(4, 0, 15000, 800, 800),                              # bigger than drawn
               col(6, 9000, 9000, 600, 600)]                            # extra; drawn (15000,15000) is missing
    cp = os.path.join(d, "cols.txt"); open(cp, "w").write("\n".join(rows_in) + "\n")
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be; pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        sh = get_shapes(pdfio.Page(path, 1), cal, 0.57, 0.05, 9)
        assert len(sh) == 5, (be, sh)
        rows, nm = check(sh, read_cols(cp), 0, 4000)
        kinds = sorted(k for k, _ in rows)
        assert kinds == ["EXTRA", "MISSING", "POS", "ROT", "SIZE"], (be, rows)
        print(f"selftest OK [{be}]: 5 outlines; missing, extra, rotated, size and 45 mm position faults caught")
    os.environ.pop("PDFIO_BACKEND", None); pdfio.BACKEND = None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    h = sub.add_parser("hist"); h.add_argument("pdf"); h.add_argument("page", type=int); h.add_argument("--max-pt", type=float, default=9.0)
    s = sub.add_parser("shapes"); s.add_argument("pdf"); s.add_argument("page", type=int); s.add_argument("--cal", required=True)
    s.add_argument("--lw", type=float, required=True); s.add_argument("--lw-tol", type=float, default=0.05); s.add_argument("--max-pt", type=float, default=9.0); s.add_argument("--out")
    k = sub.add_parser("check"); k.add_argument("--shapes", required=True); k.add_argument("--cols", required=True)
    k.add_argument("--z0", type=float, required=True); k.add_argument("--z1", type=float, required=True)
    n = ap.parse_args()
    if n.selftest:
        selftest()
    elif n.cmd:
        sys.exit({"hist": cmd_hist, "shapes": cmd_shapes, "check": cmd_check}[n.cmd](n) or 0)
    else:
        ap.print_help()
