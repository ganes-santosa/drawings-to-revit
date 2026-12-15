#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/glyph_labels.py in the repo, then run tools/sync_shared.py
"""Labels printed as vector outlines (not text): cluster the strokes and make a contact sheet to read by eye.

  glyph_labels.py hist FILE.pdf PAGE
      Line widths of the small strokes on the page, to find the lettering weight.
  glyph_labels.py find FILE.pdf PAGE --lw 0.71 [--lw-tol 0.02] [--gap 1.6] [--cal cal.json] [--out labels.txt] [--sheet contact.png]
      Clusters small strokes of that weight (gaps under --gap pt) into labels; writes
      idx|x_pt|y_pt|x_mm|y_mm|H or V|strokes and a numbered contact sheet of the clusters.

Read the contact sheet visually, type the readings next to the index numbers, and record in the
project log which sheets needed this.  Cross-check against a count or a table where one exists.
Thresholds (stroke < 5 pt, label < 40 x 6 pt, >= 5 strokes) come from one sheet (RSUD roof slab plan).
"""
import argparse, collections, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def strokes(pg, lw=None, lw_tol=0.02, max_pt=5.0):
    out = []
    for x0, t, x1, b, w in pg.curves():
        if x1 - x0 < max_pt and b - t < max_pt:
            out.append((x0, t, x1, b, round(w, 2)))
    for x0, y0, x1, y1, w, _d in pg.segments():
        if abs(x1 - x0) < max_pt - 1 and abs(y1 - y0) < max_pt - 1 and abs(x1 - x0) + abs(y1 - y0) > 0.8:
            out.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), round(w, 2)))
    return [s for s in out if lw is None or abs(s[4] - lw) <= lw_tol]


def clusters(G, gap=1.6, min_strokes=5, max_long=40.0, max_short=6.0):
    G = sorted(G)
    par = list(range(len(G)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i

    for i, a in enumerate(G):
        for j in range(i + 1, len(G)):
            b = G[j]
            if b[0] - a[2] > gap:
                if b[0] - a[0] > max_long:
                    break
                continue
            if b[1] - a[3] < gap and a[1] - b[3] < gap:
                par[find(i)] = find(j)
    cl = collections.defaultdict(list)
    for i, g in enumerate(G):
        cl[find(i)].append(g)
    out = []
    for gs in cl.values():
        if len(gs) < min_strokes:
            continue
        x0, y0 = min(g[0] for g in gs), min(g[1] for g in gs)
        x1, y1 = max(g[2] for g in gs), max(g[3] for g in gs)
        if max(x1 - x0, y1 - y0) > max_long or min(x1 - x0, y1 - y0) > max_short:
            continue
        out.append((x0, y0, x1, y1, len(gs)))
    return sorted(out, key=lambda c: (round(c[1] / 20), c[0]))


def contact_sheet(pg, labels, path, dpi=400, cols=8):
    from PIL import Image, ImageDraw
    k = dpi / 72.0
    page = pg.render(dpi)
    cw, ch = 220, 90
    rows = (len(labels) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, max(1, rows) * ch), "white")
    d = ImageDraw.Draw(sheet)
    for i, (x0, y0, x1, y1, _n) in enumerate(labels):
        tile = page.crop((int((x0 - 2) * k), int((y0 - 2) * k), int((x1 + 2) * k), int((y1 + 2) * k)))
        if tile.size[1] > tile.size[0]:
            tile = tile.rotate(-90, expand=True)          # vertical labels read bottom-to-top: turn them upright
        tile.thumbnail((cw - 50, ch - 14))
        ox, oy = (i % cols) * cw, (i // cols) * ch
        sheet.paste(tile, (ox + 44, oy + 7))
        d.text((ox + 4, oy + 8), str(i), fill=(255, 0, 0))
    sheet.save(path)


def selftest():
    import pdfio
    from reportlab.pdfgen import canvas  # type: ignore
    d = tempfile.mkdtemp(); path = os.path.join(d, "g.pdf"); H = 300
    c = canvas.Canvas(path, pagesize=(300, H)); c.setLineWidth(0.71)

    def label(x, y, n):                      # n small strokes side by side = one outlined label
        for i in range(n):
            c.line(x + i * 2.4, H - y, x + i * 2.4 + 1.5, H - y - 3); c.line(x + i * 2.4, H - y - 3, x + i * 2.4 + 1.5, H - y - 3)

    label(50, 50, 4); label(150, 50, 5); label(50, 150, 3)
    c.line(20, H - 250, 280, H - 250)        # a long line: not lettering
    c.setLineWidth(0.3); c.line(200, H - 200, 202, H - 203)
    c.save()
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be; pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        pg = pdfio.Page(path, 1)
        cl = clusters(strokes(pg, 0.71))
        assert len(cl) == 3 and [c_[4] for c_ in cl] == [8, 10, 6], (be, cl)
        out = os.path.join(d, f"contact_{be}.png")
        contact_sheet(pg, cl, out)
        assert os.path.getsize(out) > 500
        print(f"selftest OK [{be}]: 3 outlined labels clustered, long line and other weight ignored, contact sheet written")
    os.environ.pop("PDFIO_BACKEND", None); pdfio.BACKEND = None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    h = sub.add_parser("hist"); h.add_argument("pdf"); h.add_argument("page", type=int)
    f = sub.add_parser("find"); f.add_argument("pdf"); f.add_argument("page", type=int); f.add_argument("--lw", type=float, required=True)
    f.add_argument("--lw-tol", type=float, default=0.02); f.add_argument("--gap", type=float, default=1.6); f.add_argument("--cal")
    f.add_argument("--out"); f.add_argument("--sheet", default="contact.png")
    n = ap.parse_args()
    if n.selftest:
        selftest()
    elif n.cmd == "hist":
        import pdfio
        cnt = collections.Counter(s[4] for s in strokes(pdfio.Page(n.pdf, n.page)))
        print("line width (pt) | small strokes"); [print(f"  {w:5.2f} | {k}") for w, k in cnt.most_common(12)]
    elif n.cmd == "find":
        import pdfio
        pg = pdfio.Page(n.pdf, n.page)
        cl = clusters(strokes(pg, n.lw, n.lw_tol), n.gap)
        cal = None
        if n.cal:
            from pdf_calibrate import calib
            cal = calib(n.cal, n.page)
        lines = []
        for i, (x0, y0, x1, y1, k) in enumerate(cl):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            mx, my = cal.to_mm(cx, cy) if cal else (float("nan"), float("nan"))
            lines.append(f"{i}|{cx:.1f}|{cy:.1f}|{mx:.0f}|{my:.0f}|{'H' if x1 - x0 >= y1 - y0 else 'V'}|{k}")
        if n.out:
            open(n.out, "w", encoding="utf-8").write("# idx|x_pt|y_pt|x_mm|y_mm|dir|strokes\n" + "\n".join(lines) + "\n")
        print("\n".join(lines))
        contact_sheet(pg, cl, n.sheet)
        print(f"# {len(cl)} labels; contact sheet: {n.sheet}. Read it by eye; record the sheet in the project log.")
    else:
        ap.print_help()
