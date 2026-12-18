#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/raster_grid.py in the repo, then run tools/sync_shared.py
"""Grid calibration for SCANNED sheets: find the grid bubbles in the picture, name them, save cal.json.

pdf_calibrate.py reads bubble circles from the vector data.  A scan has none, so this tool finds the
circles in the rendered picture.  It cannot read the letters in them: YOU read the numbered picture
it writes and give each bubble its position in mm from the DIMENSION CHAIN written on the sheet.
The saved cal.json is the same file pdf_calibrate.py writes, so plan_crop.py and the other tools use it.

  raster_grid.py bubbles FILE.pdf PAGE [--rmin 2.0 --rmax 6.0] [--out DIR] [--box X0 Y0 X1 Y1]
      Find circles with a radius of rmin..rmax mm ON THE PAPER.  Writes DIR/bubbles-pN.json (centres in
      PDF points), DIR/bubbles-pN.png (the sheet with every circle numbered) and DIR/bubbles-pN-crops.png
      (each circle enlarged, to read its label).  Prints rows and columns of circles of one size.
      Slab tags, section marks and north arrows are circles too: choose the grid bubbles by reading them.
      --box limits the search to a part of the page (fractions 0..1: left top right bottom).
  raster_grid.py fit FILE.pdf PAGE --bubbles DIR/bubbles-pN.json --x "ID:MM,ID:MM,..." --y "ID:MM,..."
                 --save cal.json [--scale 200] [--tol 3]
      ID = circle number from the picture, MM = its grid position from the written dimensions.
      Prints mm per pixel, every bay against the others, and (with --scale) against the printed scale.
      Exit 1 if a bay is off by more than --tol pixels (default 3): a misread dimension or a wrong bubble.
      A real 300 dpi scan showed bays up to 2.1 px off with every dimension right [VERIFIED Soetta 2026-12-16],
      so 3 px is the floor; a misread smaller than 3 px (about 50 mm at 1:180) passes unseen: read each
      dimension twice.

After fitting:  plan_crop.py FILE.pdf PAGE --cal cal.json --box ... --dpi <scan dpi>   (tiles to read tags)

Limits: grids must run along the page axes (rotate nothing: a wing drawn at an angle needs its own
method, not built); accuracy is about one pixel of the scan, so say MEASURED and LOW CONFIDENCE for
anything taken from pixels (references/raster-input.md).  `--selftest` draws a scan-like sheet and checks.
"""
import argparse, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

COARSE_DPI = 100
MIN_RING, MAX_FILL = 0.80, 0.45         # share of the circle line that is ink; share of the inside that is ink


def scan_dpi(pg):
    """Resolution of the picture that covers the page (None when the page is not a scan)."""
    best = None
    for x0, y0, x1, y1, w, h in pg.images():
        if (x1 - x0) * (y1 - y0) >= 0.7 * pg.width * pg.height:
            a, b = w / ((x1 - x0) / 72.0), h / ((x1 - x0) / 72.0)
            best = a if abs(a * (y1 - y0) / 72.0 - h) <= abs(b * (y1 - y0) / 72.0 - w) else b
    return best


def ink_of(im, np):
    g = np.asarray(im.convert("L"), dtype=np.float32)
    paper = float(np.median(g))
    return (g < paper - 45).astype(np.float32)     # scans keep thin grey lines: relative to the paper, not a fixed black


def ring(np, r, shape, width=1.2):
    h, w = shape
    yy, xx = np.ogrid[:h, :w]
    yy = np.minimum(yy, h - yy); xx = np.minimum(xx, w - xx)
    d = np.sqrt(yy * yy + xx * xx)
    return (np.abs(d - r) <= width).astype(np.float32)


def find_circles(pg, rmin_mm=2.0, rmax_mm=6.0, box=None, native_dpi=None):
    """-> [(x_pt, y_pt, r_pt, score)] sorted top-to-bottom, left-to-right."""
    import numpy as np
    im = pg.render(COARSE_DPI)
    ink = ink_of(im, np)
    H, W = ink.shape
    if box:
        m = np.zeros_like(ink)
        m[int(box[1] * H):int(box[3] * H), int(box[0] * W):int(box[2] * W)] = 1
        ink *= m
    # thicken by one pixel so a thin scanned line still meets the ring
    fat = np.maximum.reduce([ink, np.roll(ink, 1, 0), np.roll(ink, -1, 0), np.roll(ink, 1, 1), np.roll(ink, -1, 1)])
    F = np.fft.rfft2(fat)
    k = COARSE_DPI / 25.4
    best = np.zeros((H, W), np.float32); best_r = np.zeros((H, W), np.float32)
    for r in np.arange(max(4.0, rmin_mm * k), rmax_mm * k + 0.5, 1.0):
        ker = ring(np, r, (H, W))
        sc = np.fft.irfft2(F * np.conj(np.fft.rfft2(ker)), s=(H, W)) / ker.sum()
        upd = sc > best
        best[upd] = sc[upd]; best_r[upd] = r
    cand = []
    ys, xs = np.where(best >= MIN_RING - 0.12)
    order = np.argsort(-best[ys, xs])
    taken = np.zeros((H, W), bool)
    for i in order:
        y, x = int(ys[i]), int(xs[i])
        if taken[y, x]:
            continue
        r = float(best_r[y, x])
        y0, y1, x0, x1 = max(0, int(y - r)), int(y + r) + 1, max(0, int(x - r)), int(x + r) + 1
        taken[y0:y1, x0:x1] = True
        cand.append((x, y, r))
    # refine each candidate on the page at its own resolution
    dpi = min(float(native_dpi or 200), 300.0)
    big = ink_of(pg.render(round(dpi)), np)
    kk = dpi / COARSE_DPI
    out = []
    for x, y, r in cand:
        res = refine(np, big, x * kk, y * kk, r * kk)
        if res and res[3] >= MIN_RING and res[4] <= MAX_FILL:
            out.append((res[0] * 72 / dpi, res[1] * 72 / dpi, res[2] * 72 / dpi, round(res[3], 2)))
    out.sort(key=lambda c: (round(c[1] / 12), c[0]))
    return out


def refine(np, ink, cx, cy, r):
    """Local search of centre and radius on the full-resolution ink picture -> (x, y, r, ring share, fill share)."""
    pad = int(r * 1.6) + 6
    x0, y0 = int(cx) - pad, int(cy) - pad
    if x0 < 0 or y0 < 0 or x0 + 2 * pad >= ink.shape[1] or y0 + 2 * pad >= ink.shape[0]:
        return None
    a = ink[y0:y0 + 2 * pad + 1, x0:x0 + 2 * pad + 1]
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    # least-squares circle through the ink near the ring; the band narrows as the fit settles
    fx, fy, rr = float(cx - x0), float(cy - y0), float(r)
    span = max(4.0, r * 0.3)
    for band in (max(4.0, r * 0.22), 3.5, 2.5, 2.0, 2.0):
        d = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2)
        sel = (np.abs(d - rr) <= band) & (a > 0)
        if sel.sum() < 12:
            return None
        px, py = xx[sel].astype(np.float64), yy[sel].astype(np.float64)
        A = np.c_[2 * px, 2 * py, np.ones(len(px))]
        sol = np.linalg.lstsq(A, px * px + py * py, rcond=None)[0]
        r2 = sol[2] + sol[0] ** 2 + sol[1] ** 2
        if r2 <= 0 or abs(sol[0] - (cx - x0)) > span or abs(sol[1] - (cy - y0)) > span or not 0.7 * r <= np.sqrt(r2) <= 1.35 * r:
            return None
        fx, fy, rr = float(sol[0]), float(sol[1]), float(np.sqrt(r2))
    d = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2)
    # share of the circle line that has ink within one pixel
    n = max(48, int(2 * 3.1416 * rr))
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    hit = 0.0
    for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        hit = np.maximum(hit, a[np.clip((fy + rr * np.sin(ang) + oy).round().astype(int), 0, a.shape[0] - 1),
                                np.clip((fx + rr * np.cos(ang) + ox).round().astype(int), 0, a.shape[1] - 1)])
    s = float(np.mean(hit))
    inside = d < rr - 3
    fill = float(a[inside].mean()) if inside.any() else 1.0
    return x0 + fx, y0 + fy, rr, s, fill


def lines_of(circles, tol=3.0):
    """Rows (same y) and columns (same x) of circles of about one radius, biggest first."""
    def group(key):
        gs = []
        for i, c in sorted(enumerate(circles), key=lambda ic: ic[1][key]):
            if gs and abs(c[key] - gs[-1][-1][1][key]) <= tol and abs(c[2] - gs[-1][0][1][2]) <= 0.2 * c[2]:
                gs[-1].append((i, c))
            else:
                gs.append([(i, c)])
        return sorted((g for g in gs if len(g) >= 3), key=len, reverse=True)
    return group(1), group(0)


def pictures(pg, circles, out_dir, page, dpi):
    from PIL import Image, ImageDraw
    k = 110 / 72.0
    im = pg.render(110)
    d = ImageDraw.Draw(im)
    for i, (x, y, r, s) in enumerate(circles):
        d.ellipse((x * k - r * k, y * k - r * k, x * k + r * k, y * k + r * k), outline=(230, 0, 0), width=2)
        d.text((x * k + r * k + 1, y * k - r * k - 9), str(i), fill=(0, 0, 220))
    p1 = os.path.join(out_dir, f"bubbles-p{page}.png")
    im.save(p1)
    kk = dpi / 72.0
    big = pg.render(round(dpi))
    cell, cols = 110, 12
    sheet = Image.new("RGB", (cols * cell, ((len(circles) + cols - 1) // cols) * (cell + 14) or cell), "white")
    ds = ImageDraw.Draw(sheet)
    for i, (x, y, r, s) in enumerate(circles):
        h = r * kk * 1.25
        crop = big.crop((int(x * kk - h), int(y * kk - h), int(x * kk + h), int(y * kk + h))).resize((cell - 4, cell - 4))
        ox, oy = (i % cols) * cell, (i // cols) * (cell + 14)
        sheet.paste(crop, (ox + 2, oy + 14))
        ds.text((ox + 4, oy + 1), f"#{i}", fill=(0, 0, 220))
    p2 = os.path.join(out_dir, f"bubbles-p{page}-crops.png")
    sheet.save(p2)
    return p1, p2


def cmd_bubbles(n):
    import pdfio
    pg = pdfio.Page(n.pdf, n.page)
    dpi = scan_dpi(pg)
    if dpi is None:
        print("NOTE: this page is not a full-page scan. If it has vector linework use pdf_calibrate.py bubbles instead.")
    circles = find_circles(pg, n.rmin, n.rmax, n.box, dpi)
    os.makedirs(n.out, exist_ok=True)
    use_dpi = min(float(dpi or 200), 300.0)
    js = os.path.join(n.out, f"bubbles-p{n.page}.json")
    with open(js, "w", encoding="utf-8") as f:
        json.dump({"pdf": os.path.basename(n.pdf), "page": n.page, "scan_dpi": dpi and round(dpi), "found_at_dpi": round(use_dpi),
                   "circles": [{"id": i, "x": round(c[0], 2), "y": round(c[1], 2), "r": round(c[2], 2), "ring": c[3]} for i, c in enumerate(circles)]}, f, indent=1)
    p1, p2 = pictures(pg, circles, n.out, n.page, use_dpi)
    print(f"{len(circles)} circles (scan {round(dpi) if dpi else '?'} dpi; one pixel = {72 / use_dpi:.3f} pt). Centres in PDF points.")
    rows, cols = lines_of(circles)
    for name, gs, key in (("row", rows, 0), ("column", cols, 1)):
        for g in gs[:4]:
            g = sorted(g, key=lambda ic: ic[1][key])
            at = sum(c[1 - key] for _, c in g) / len(g)
            print(f"  {name} at {'y' if key == 0 else 'x'}={at:.1f}: ids " + ",".join(str(i) for i, _ in g)
                  + "   " + ("x" if key == 0 else "y") + "= " + ", ".join(f"{c[key]:.1f}" for _, c in g))
    print(f"wrote {js}\n      {p1}  (numbered)\n      {p2}  (read the labels here)")
    print('next: fit ... --x "ID:MM,..." --y "ID:MM,..."  with mm from the written dimension chain')
    return circles


def cmd_fit(n):
    import pdfio
    from pdf_calibrate import save_cal
    with open(n.bubbles, encoding="utf-8") as f:
        data = json.load(f)
    by = {c["id"]: c for c in data["circles"]}
    px_pt = 72.0 / data["found_at_dpi"]

    def knots(spec, key):
        out = []
        for part in spec.split(","):
            i, mm = part.split(":")
            if int(i) not in by:
                raise SystemExit(f"no circle #{i} in {n.bubbles}")
            out.append((by[int(i)][key], float(mm)))
        out.sort()
        if len(out) < 2:
            raise SystemExit("need at least 2 bubbles per axis")
        return out

    xk, yk = knots(n.x, "x"), knots(n.y, "y")
    bad = 0
    report = []
    for name, k in (("x", xk), ("y", yk)):
        total = abs((k[-1][1] - k[0][1]) / (k[-1][0] - k[0][0]))                    # mm per pt over the whole chain
        report.append(f"{name}: {len(k)} bubbles, {total * px_pt:.1f} mm per pixel" + (f" (printed 1:{n.scale:g} gives {n.scale * 25.4 / data['found_at_dpi']:.1f})" if n.scale else ""))
        if n.scale and abs(total * px_pt / (n.scale * 25.4 / data["found_at_dpi"]) - 1) > 0.03:
            report.append(f"   NOTE: {abs(total * px_pt / (n.scale * 25.4 / data['found_at_dpi']) - 1) * 100:.1f}% off the printed scale. A print fitted to the paper does this (Soetta: 4%); the dimension chain governs. If the bays below agree, carry on")
        for (p0, m0), (p1, m1) in zip(k, k[1:]):
            want_px = abs(m1 - m0) / total / px_pt
            got_px = abs(p1 - p0) / px_pt
            off = got_px - want_px
            flag = "  <-- CHECK" if abs(off) > n.tol else ""
            bad += bool(flag)
            report.append(f"   bay {m0:g} -> {m1:g} mm: {got_px:.1f} px, expected {want_px:.1f} ({off:+.1f} px = {off * total * px_pt:+.0f} mm){flag}")
    print("\n".join(report))
    if bad:
        print(f"FAIL: {bad} bay(s) off by more than {n.tol:g} pixels. Re-read that dimension and that bubble; nothing saved.")
        return 1
    mmpx = abs((xk[-1][1] - xk[0][1]) / (xk[-1][0] - xk[0][0])) * px_pt
    save_cal(n.save, n.pdf, n.page, xk, yk, {"method": "raster-bubbles", "scan_dpi": data.get("scan_dpi"), "mm_per_px": round(mmpx, 1),
                                               "note": "from a scan: positions taken from pixels are MEASURED, LOW CONFIDENCE"})
    print(f"saved page {n.page} to {n.save}: one pixel = {mmpx:.0f} mm of building. Values read from pixels: MEASURED, LOW CONFIDENCE, +/- {2 * mmpx:.0f} mm.")
    return 0


# ----------------------------------------------------------------------------- self-test
def make_scan(path, dpi=150, noise=True):
    """A scan-like page: grey thin lines, bubbles with letters, slab tags in circles, a filled dot, light noise."""
    import numpy as np
    from PIL import Image, ImageDraw
    from reportlab.pdfgen import canvas  # type: ignore
    from reportlab.lib.utils import ImageReader  # type: ignore
    W, H = 1190, 842
    k = dpi / 72.0
    im = Image.new("L", (round(W * k), round(H * k)), 250)
    d = ImageDraw.Draw(im)
    xs = [200.0, 290.0, 380.0, 470.0, 613.0, 703.0]                 # pt; one irregular bay (143)
    ys = [250.0, 340.0, 466.0]
    r = 10.0
    for x in xs:
        d.line((x * k, 200 * k, x * k, 520 * k), fill=150, width=1)
        d.ellipse(((x - r) * k, (180 - r) * k, (x + r) * k, (180 + r) * k), outline=90, width=2)
        d.text((x * k - 4, 180 * k - 6), "A", fill=60)
    for y in ys:
        d.line((150 * k, y * k, 760 * k, y * k), fill=150, width=1)
        d.ellipse(((130 - r) * k, (y - r) * k, (130 + r) * k, (y + r) * k), outline=90, width=2)
        d.text((130 * k - 4, y * k - 6), "1", fill=60)
    for x in (245.0, 335.0, 425.0):                                   # slab tags: circles too, another size
        d.ellipse(((x - 13) * k, (295 - 13) * k, (x + 13) * k, (295 + 13) * k), outline=90, width=2)
    d.ellipse((900 * k, 600 * k, 920 * k, 620 * k), fill=60)          # a filled dot: not a bubble
    d.rectangle((40 * k, 40 * k, 1150 * k, 800 * k), outline=60, width=3)
    if noise:
        a = np.asarray(im, dtype=np.int16) + np.random.default_rng(1).integers(-6, 7, (im.height, im.width))
        im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    c = canvas.Canvas(path, pagesize=(W, H))
    c.drawImage(ImageReader(im.convert("RGB")), 0, 0, W, H)
    c.save()
    return xs, ys


def selftest():
    import pdfio
    from pdf_calibrate import calib
    d = tempfile.mkdtemp()
    path = os.path.join(d, "scan.pdf")
    xs, ys = make_scan(path)
    xmm = [0, 6300, 12600, 18900, 28910, 35210]                      # 70 mm per pt
    ymm = [15120, 8820, 0]
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be
        pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        n = argparse.Namespace(pdf=path, page=1, rmin=2.0, rmax=6.0, out=d, box=None)
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            circles = cmd_bubbles(n)
        assert len(circles) == 12, (be, len(circles), circles)      # 6 + 3 bubbles + 3 slab tags; the filled dot is out
        top = [i for i, c in enumerate(circles) if abs(c[1] - 180) < 2]
        left = [i for i, c in enumerate(circles) if abs(c[0] - 130) < 2]
        assert len(top) == 6 and len(left) == 3, (be, top, left)
        err = max([abs(circles[i][0] - x) for i, x in zip(sorted(top, key=lambda i: circles[i][0]), xs)]
                  + [abs(circles[i][1] - y) for i, y in zip(sorted(left, key=lambda i: circles[i][1]), ys)])
        assert err < 0.5, (be, err)                                  # within one pixel of a 150 dpi scan (0.48 pt)
        tx = sorted(top, key=lambda i: circles[i][0]); ly = sorted(left, key=lambda i: circles[i][1])
        cal = os.path.join(d, "cal.json")
        f = argparse.Namespace(pdf=path, page=1, bubbles=os.path.join(d, "bubbles-p1.json"), save=cal, scale=None, tol=3.0,
                               x=",".join(f"{i}:{m}" for i, m in zip(tx, xmm)), y=",".join(f"{i}:{m}" for i, m in zip(ly, ymm)))
        with contextlib.redirect_stdout(io.StringIO()):
            assert cmd_fit(f) == 0
        x, y = calib(cal, 1).to_mm(541.5, 403.0)                     # middle of the irregular bay; middle of the lower bay
        assert abs(x - 23905) < 40 and abs(y - 4410) < 40, (x, y)
        # the failure this guards against: the irregular bay typed as the regular 6300
        f.x = ",".join(f"{i}:{m}" for i, m in zip(tx, [0, 6300, 12600, 18900, 25200, 31500]))
        with contextlib.redirect_stdout(io.StringIO()):
            assert cmd_fit(f) == 1
        print(f"selftest OK [{be}]: 9 bubbles + 3 slab-tag circles found on a noisy 150 dpi scan, filled dot ignored, "
              f"centres within {err:.2f} pt, irregular bay kept, a mistyped dimension refused")
    os.environ.pop("PDFIO_BACKEND", None)
    pdfio.BACKEND = None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("bubbles")
    b.add_argument("pdf"); b.add_argument("page", type=int)
    b.add_argument("--rmin", type=float, default=2.0); b.add_argument("--rmax", type=float, default=6.0)
    b.add_argument("--out", default="."); b.add_argument("--box", type=float, nargs=4)
    f = sub.add_parser("fit")
    f.add_argument("pdf"); f.add_argument("page", type=int)
    f.add_argument("--bubbles", required=True); f.add_argument("--x", required=True); f.add_argument("--y", required=True)
    f.add_argument("--save", required=True); f.add_argument("--scale", type=float); f.add_argument("--tol", type=float, default=3.0)
    n = ap.parse_args()
    if n.selftest:
        return selftest()
    if n.cmd == "bubbles":
        cmd_bubbles(n)
    elif n.cmd == "fit":
        sys.exit(cmd_fit(n))
    else:
        ap.error("use: bubbles | fit | --selftest")


if __name__ == "__main__":
    main()
