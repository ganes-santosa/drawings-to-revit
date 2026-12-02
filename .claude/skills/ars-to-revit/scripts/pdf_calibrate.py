#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/pdf_calibrate.py in the repo, then run tools/sync_shared.py
"""Piecewise grid calibration for vector PDF drawings (pdfplumber or PyMuPDF, via pdfio.py).

Maps PDF points -> real-world mm, grid-to-grid, independently per axis, per sheet.  Never one
global scale.  Preferred source of the knots: the centres of the grid BUBBLES (circles of one
fixed size in a row and a column), named from the dimension chain written on the sheet.
Long grid LINES are the fallback: they can be dashed, doubled by section lines, or belong to
something else, and a sheet calibrated on them can be self-consistent and still wrong.

Usage:
  pdf_calibrate.py bubbles FILE.pdf PAGE [--size 9] [--tol 0.5] [--xmin .. --xmax .. --ymin .. --ymax ..]
                   [--xmm "0,8400,16800"] [--ymm "83900,75500,..."] [--save cal.json]
      Find the grid bubbles, print the row and the column with the most bubbles (pt centres).
      With --xmm/--ymm (mm of each bubble, in the printed order, taken from the DIMENSION CHAIN,
      not from an assumed module) it prints knot strings for `map` and can save them.
  pdf_calibrate.py check FILE.pdf PAGE --cal cal.json [--known XPT YPT XMM YMM ...]
      Residuals at EVERY bubble not used as a knot (other rows / columns; pass = within 1 pt),
      per-bay scale, and optional known on-grid elements (pass = within 20 mm).
  pdf_calibrate.py lines FILE.pdf PAGE [--min-len 200]
      Fallback: list long near-vertical / near-horizontal lines (grid candidates).
  pdf_calibrate.py map  (--xknots "308.9:0,602.1:6000,..." --yknots "..." | --cal cal.json --page N) --pt X Y
      Convert a PDF point to mm and print per-bay scale deviations (flags >0.5%).

Other scripts load a saved calibration instead of deriving their own:
  from pdf_calibrate import calib;  c = calib("cal.json", page);  x_mm, y_mm = c.to_mm(x_pt, y_pt)

Knots are pt:mm pairs.  Piecewise-linear; extrapolates from the end bays.  mm may decrease with
pt (plan y up, page y down).  `--selftest` builds a synthetic sheet and checks all of this.
"""
import argparse, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def parse_knots(s):
    k = sorted((float(a), float(b)) for a, b in (p.split(":") for p in s.split(",")))
    if len(k) < 2:
        raise SystemExit("need >=2 knots")
    return k


def interp(knots, v):
    """Piecewise-linear pt -> mm with end-bay extrapolation."""
    if v <= knots[0][0]:
        i = 0
    elif v >= knots[-1][0]:
        i = len(knots) - 2
    else:
        i = max(j for j in range(len(knots) - 1) if knots[j][0] <= v)
    (p0, m0), (p1, m1) = knots[i], knots[i + 1]
    return m0 + (v - p0) * (m1 - m0) / (p1 - p0)


def residual_report(knots):
    """Per-bay scale (mm/pt); flags bays deviating >0.5% from the median scale."""
    sc = [(knots[i + 1][1] - knots[i][1]) / (knots[i + 1][0] - knots[i][0]) for i in range(len(knots) - 1)]
    med = sorted(sc)[len(sc) // 2]
    out = []
    for i, s in enumerate(sc):
        dev = (s / med - 1) * 100
        out.append(f"  bay {i}: {knots[i][0]:.2f}->{knots[i+1][0]:.2f} pt  {s:.4f} mm/pt  dev {dev:+.2f}%" + ("  <-- CHECK" if abs(dev) > 0.5 else ""))
    return "\n".join(out)


class Calibration:
    """pt <-> mm for one page.  Use calib(path, page) to load one."""

    def __init__(self, xknots, yknots, meta=None):
        self.xk = sorted((float(a), float(b)) for a, b in xknots)
        self.yk = sorted((float(a), float(b)) for a, b in yknots)
        self.meta = meta or {}

    def to_mm(self, x_pt, y_pt):
        return interp(self.xk, x_pt), interp(self.yk, y_pt)

    def to_pt(self, x_mm, y_mm):
        inv = lambda k: sorted((m, p) for p, m in k)
        return interp(inv(self.xk), x_mm), interp(inv(self.yk), y_mm)

    def mm_per_pt(self):
        f = lambda k: abs((k[-1][1] - k[0][1]) / (k[-1][0] - k[0][0]))
        return f(self.xk), f(self.yk)


def calib(path, page):
    """Load the saved calibration of one page (the file written by `bubbles --save`)."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    p = data.get("pages", {}).get(str(page))
    if p is None:
        raise SystemExit(f"{path}: no calibration for page {page} (have: {', '.join(sorted(data.get('pages', {}))) or 'none'}). "
                         "Calibrate every sheet on its own; never reuse another page's or another revision's knots.")
    return Calibration(p["xknots"], p["yknots"], p)


def save_cal(path, pdf, page, xk, yk, meta):
    data = {"pages": {}}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    entry = dict(meta)
    entry.update({"pdf": os.path.basename(str(pdf)), "page": int(page), "xknots": [list(k) for k in xk], "yknots": [list(k) for k in yk]})
    data.setdefault("pages", {})[str(page)] = entry
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)


# ----------------------------------------------------------------------------- bubbles
def cluster(vals, tol):
    """Group sorted values whose neighbours are within tol; return [(mean, count)]."""
    out, cur = [], []
    for v in sorted(vals):
        if cur and v - cur[-1] > tol:
            out.append((sum(cur) / len(cur), len(cur))); cur = []
        cur.append(v)
    if cur:
        out.append((sum(cur) / len(cur), len(cur)))
    return out


def find_bubbles(pg, size=None, tol=0.5, box=None):
    """Circle-like curves of one fixed size.  Returns (size, [(cx, cy)])."""
    cand = []
    for x0, t, x1, b, _w in pg.curves():
        w, h = x1 - x0, b - t
        if abs(w - h) > max(tol, 0.5) or w < 4 or w > 60:
            continue
        cx, cy = (x0 + x1) / 2, (t + b) / 2
        if box and not (box[0] <= cx <= box[2] and box[1] <= cy <= box[3]):
            continue
        cand.append((w, cx, cy))
    if not cand:
        return size, []
    if size is None:  # most common size, to 0.5 pt
        hist = {}
        for w, _, _ in cand:
            hist[round(w * 2) / 2] = hist.get(round(w * 2) / 2, 0) + 1
        size = max(hist, key=hist.get)
    pts = [(cx, cy) for w, cx, cy in cand if abs(w - size) <= tol]
    # the same circle is often drawn twice (fill + stroke): merge centres within 1 pt
    uniq = []
    for p in sorted(pts):
        if not any(abs(p[0] - q[0]) < 1 and abs(p[1] - q[1]) < 1 for q in uniq):
            uniq.append(p)
    return size, uniq


def rows_and_columns(pts, tol=1.5):
    """Row = y cluster with the most bubbles (ties: the upper one); column = x cluster likewise (ties: left)."""
    ys = cluster([p[1] for p in pts], tol)
    xs = cluster([p[0] for p in pts], tol)
    row_y = max(ys, key=lambda c: (c[1], -c[0]))[0] if ys else None
    col_x = max(xs, key=lambda c: (c[1], -c[0]))[0] if xs else None
    row = sorted(p[0] for p in pts if row_y is not None and abs(p[1] - row_y) <= tol)
    col = sorted(p[1] for p in pts if col_x is not None and abs(p[0] - col_x) <= tol)
    return row_y, [c[0] for c in cluster(row, tol)], col_x, [c[0] for c in cluster(col, tol)]


def cmd_bubbles(n):
    import pdfio
    pg = pdfio.Page(n.pdf, n.page)
    box = (n.xmin if n.xmin is not None else -1e9, n.ymin if n.ymin is not None else -1e9,
           n.xmax if n.xmax is not None else 1e9, n.ymax if n.ymax is not None else 1e9)
    size, pts = find_bubbles(pg, n.size, n.tol, box)
    print(f"page {n.page}: {pg.width:.1f} x {pg.height:.1f} pt · backend {pg.kind} · bubble size {size} pt · {len(pts)} bubbles")
    if len(pts) < 4:
        print("Too few bubbles. Try --size (measure one bubble), widen --tol, or fall back to `lines`.")
        return 1
    row_y, xs, col_x, ys = rows_and_columns(pts)
    print(f"ROW at y={row_y:.2f} pt: {len(xs)} bubbles, x centres (left to right):\n  " + ", ".join(f"{v:.2f}" for v in xs))
    print(f"COLUMN at x={col_x:.2f} pt: {len(ys)} bubbles, y centres (top to bottom):\n  " + ", ".join(f"{v:.2f}" for v in ys))
    print("Name each bubble from the dimension chain on the sheet (a grid may have no bubble on this sheet), then re-run with --xmm / --ymm.")
    if not (n.xmm and n.ymm):
        return 0
    xm = [float(v) for v in n.xmm.split(",")]
    ym = [float(v) for v in n.ymm.split(",")]
    if len(xm) != len(xs) or len(ym) != len(ys):
        print(f"FAIL: {len(xs)} row bubbles vs {len(xm)} --xmm values; {len(ys)} column bubbles vs {len(ym)} --ymm values.")
        return 1
    xk, yk = list(zip(xs, xm)), list(zip(ys, ym))
    print("xknots: " + ",".join(f"{p:.2f}:{m:g}" for p, m in xk))
    print("yknots: " + ",".join(f"{p:.2f}:{m:g}" for p, m in yk))
    print("X bays:\n" + residual_report(sorted(xk)))
    print("Y bays:\n" + residual_report(sorted(yk)))
    if n.save:
        save_cal(n.save, n.pdf, n.page, xk, yk, {"method": "bubbles", "bubble_size": size, "row_y": row_y, "col_x": col_x})
        print(f"saved page {n.page} to {n.save}. Now run `check`.")
    return 0


def cmd_check(n):
    import pdfio
    c = calib(n.cal, n.page)
    pg = pdfio.Page(n.pdf, n.page)
    size, pts = find_bubbles(pg, c.meta.get("bubble_size"), 0.5)
    xk, yk = [p for p, _ in c.xk], [p for p, _ in c.yk]
    sx, sy = c.mm_per_pt()
    row_y, col_x = c.meta.get("row_y"), c.meta.get("col_x")
    ycl = {round(v, 1): cnt for v, cnt in cluster([p[1] for p in pts], 1.5)}
    xcl = {round(v, 1): cnt for v, cnt in cluster([p[0] for p in pts], 1.5)}
    in_row = lambda p: any(abs(p[1] - v) <= 1.5 and cnt >= 3 for v, cnt in ycl.items())
    in_col = lambda p: any(abs(p[0] - v) <= 1.5 and cnt >= 3 for v, cnt in xcl.items())
    worst, bad, tested = 0.0, 0, 0
    print(f"page {n.page}: {len(pts)} bubbles of {size} pt; knots: {len(xk)} in x, {len(yk)} in y; about {sx:.1f} x {sy:.1f} mm/pt")
    for p in sorted(pts):
        tests = []
        if in_row(p):   # knot-row bubbles are tested too: they catch knots reused from another sheet or revision
            tests.append(("x", p[0], xk, sx, row_y is not None and abs(p[1] - row_y) <= 1.5))
        if in_col(p):
            tests.append(("y", p[1], yk, sy, col_x is not None and abs(p[0] - col_x) <= 1.5))
        for axis, v, knots, s, is_knot in tests:
            d = min(knots, key=lambda k: abs(k - v)) - v
            tested += 0 if is_knot else 1
            worst = max(worst, abs(d))
            if abs(d) > 1.0:
                bad += 1
                print(f"  CHECK bubble at ({p[0]:.1f},{p[1]:.1f}) pt: {axis} is {d:+.2f} pt ({d*s:+.0f} mm) from the nearest knot")
    print(f"bubbles outside the knot row/column tested: {tested}; bubbles off by more than 1 pt: {bad}, worst {worst:.2f} pt ({worst*max(sx, sy):.0f} mm)")
    if tested == 0:
        print("  WARNING: no second row or column of bubbles on this sheet: the calibration is NOT independently checked. Give --known elements.")
    print("X bays:\n" + residual_report(c.xk)); print("Y bays:\n" + residual_report(c.yk))
    kb = 0
    for i in range(0, len(n.known or []), 4):
        xp, yp, xm, ym = n.known[i:i + 4]
        gx, gy = c.to_mm(xp, yp)
        dx, dy = gx - xm, gy - ym
        flag = "" if max(abs(dx), abs(dy)) <= 20 else "  <-- CHECK (> 20 mm)"
        kb += bool(flag)
        print(f"known element at ({xp},{yp}) pt: got ({gx:.0f},{gy:.0f}) mm, expected ({xm:g},{ym:g}); off {dx:+.0f}, {dy:+.0f} mm{flag}")
    ok = bad == 0 and kb == 0
    print("RESULT: " + ("OK" if ok else "FAIL: do not measure on this sheet yet"))
    return 0 if ok else 1


def list_lines(path, page, min_len):
    import pdfio
    pg = pdfio.Page(path, page)
    print(f"page {page}: {pg.width:.1f} x {pg.height:.1f} pt · backend {pg.kind}")
    print("NOTE: grid lines are the fallback. Prefer `bubbles`; always run `check` or test a known element.")
    vs, hs = [], []
    for x0, y0, x1, y1, w, _dash in pg.segments():
        t, b = min(y0, y1), max(y0, y1)
        l, r = min(x0, x1), max(x0, x1)
        if r - l < 0.5 and (b - t) >= min_len:
            vs.append((round((x0 + x1) / 2, 2), round(t, 1), round(b, 1), w))
        elif b - t < 0.5 and (r - l) >= min_len:
            hs.append((round((y0 + y1) / 2, 2), round(l, 1), round(r, 1), w))
    print("VERTICAL lines (x_pt, top, bottom, width):"); [print("  ", v) for v in sorted(set(vs))]
    print("HORIZONTAL lines (y_pt(top-origin), x0, x1, width):"); [print("  ", h) for h in sorted(set(hs))]


# ----------------------------------------------------------------------------- self-test
def make_test_sheet(path, shift=(0.0, 0.0), bays_x=None):
    """Synthetic plan: bubbles top/bottom/left/right, NON-uniform bays, misleading long lines."""
    from reportlab.pdfgen import canvas  # type: ignore
    xs = bays_x or [100.0, 156.0, 212.0, 268.0, 323.8, 385.8]     # last bays are not the 56 pt module
    ys = [120.0, 200.0, 256.0, 312.0]                            # top-origin
    H = 500
    c = canvas.Canvas(path, pagesize=(600, H))
    dx, dy = shift
    for x in xs:
        c.circle(x + dx, H - (60 + dy), 4.5); c.circle(x + dx, H - (380 + dy), 4.5)
    for y in ys:
        c.circle(40 + dx, H - (y + dy), 4.5); c.circle(450 + dx, H - (y + dy), 4.5)
    c.setDash(6, 3)
    for x in xs[:-1]:
        c.line(x + dx, H - (80 + dy), x + dx, H - (360 + dy))
    c.setDash()
    c.line(xs[-1] + 2.0 + dx, H - (80 + dy), xs[-1] + 2.0 + dx, H - (360 + dy))  # a section line beside the last grid
    c.circle(520, H - 450, 9)       # a bigger circle in the title block: must be ignored
    c.save()
    return xs, ys


def selftest():
    import pdfio
    d = tempfile.mkdtemp()
    path, cal = os.path.join(d, "t.pdf"), os.path.join(d, "cal.json")
    xs, ys = make_test_sheet(path)
    xmm = [0, 8400, 16800, 25200, 33575, 42875]
    ymm = [36400, 24400, 16000, 7600]                            # plan y up: mm falls as pt grows
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be
        pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        pg = pdfio.Page(path, 1)
        size, pts = find_bubbles(pg)
        assert size == 9.0 and len(pts) == 20, (be, size, len(pts))
        row_y, fx, col_x, fy = rows_and_columns(pts)
        assert max(abs(a - b) for a, b in zip(fx, xs)) < 0.05 and max(abs(a - b) for a, b in zip(fy, ys)) < 0.05, (be, fx, fy)
        save_cal(cal, path, 1, list(zip(fx, xmm)), list(zip(fy, ymm)), {"method": "bubbles", "bubble_size": size, "row_y": row_y, "col_x": col_x})
        c = calib(cal, 1)
        x, y = c.to_mm(354.8, 228.0)                              # mid of the 9300 bay; mid of B-C
        assert abs(x - 38225) < 1 and abs(y - 20200) < 1, (x, y)
        bx, by = c.to_pt(x, y)
        assert abs(bx - 354.8) < 1e-6 and abs(by - 228.0) < 1e-6
        ns = argparse.Namespace(pdf=path, page=1, cal=cal, known=[212.0, 256.0, 16800, 16000])
        assert cmd_check(ns) == 0
        # the failure this guards against: the east bay taken as the regular module (8400, not 9300)
        save_cal(cal, path, 1, list(zip(fx, [0, 8400, 16800, 25200, 33600, 42000])), list(zip(fy, ymm)), {"method": "bubbles", "bubble_size": size, "row_y": row_y, "col_x": col_x})
        wrong = calib(cal, 1).to_mm(385.8, 228.0)[0]
        # a sheet from another revision sits lower on the page: the old knots must fail the check
        path2 = os.path.join(d, "t2.pdf")
        make_test_sheet(path2, shift=(0.0, 2.4))
        save_cal(cal, path, 1, list(zip(fx, xmm)), list(zip(fy, ymm)), {"method": "bubbles", "bubble_size": size, "row_y": row_y, "col_x": col_x})
        assert cmd_check(argparse.Namespace(pdf=path2, page=1, cal=cal, known=None)) == 1
        print(f"selftest OK [{be}]: 20 bubbles, knots exact, irregular bay 9300 kept (assumed module would put grid 6 at {wrong:.0f}, truth 42875), shifted reissue caught")
    os.environ.pop("PDFIO_BACKEND", None)
    pdfio.BACKEND = None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("bubbles"); b.add_argument("pdf"); b.add_argument("page", type=int)
    b.add_argument("--size", type=float); b.add_argument("--tol", type=float, default=0.5)
    for k in ("xmin", "xmax", "ymin", "ymax"):
        b.add_argument("--" + k, type=float)
    b.add_argument("--xmm"); b.add_argument("--ymm"); b.add_argument("--save")
    c = sub.add_parser("check"); c.add_argument("pdf"); c.add_argument("page", type=int); c.add_argument("--cal", required=True)
    c.add_argument("--known", nargs="+", type=float, help="XPT YPT XMM YMM, repeated")
    a = sub.add_parser("lines"); a.add_argument("pdf"); a.add_argument("page", type=int); a.add_argument("--min-len", type=float, default=200)
    m = sub.add_parser("map"); m.add_argument("--xknots"); m.add_argument("--yknots"); m.add_argument("--cal"); m.add_argument("--page", type=int)
    m.add_argument("--pt", nargs=2, type=float, required=True)
    ap.add_argument("--selftest", action="store_true")
    n = ap.parse_args()
    if n.selftest:
        selftest()
    elif n.cmd == "bubbles":
        sys.exit(cmd_bubbles(n))
    elif n.cmd == "check":
        sys.exit(cmd_check(n))
    elif n.cmd == "lines":
        list_lines(n.pdf, n.page, n.min_len)
    elif n.cmd == "map":
        out = []
        if n.cal:
            cc = calib(n.cal, n.page)
            xk, yk = cc.xk, cc.yk
        else:
            xk = parse_knots(n.xknots) if n.xknots else None
            yk = parse_knots(n.yknots) if n.yknots else None
        if xk:
            print("X scale check:\n" + residual_report(xk)); out.append(f"x={interp(xk, n.pt[0]):.1f} mm")
        if yk:
            print("Y scale check:\n" + residual_report(yk)); out.append(f"y={interp(yk, n.pt[1]):.1f} mm")
        print(" ".join(out))
    else:
        ap.print_help()
