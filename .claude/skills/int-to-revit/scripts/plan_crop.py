#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/plan_crop.py in the repo, then run tools/sync_shared.py
"""Crop a drawing sheet by PLAN coordinates (mm), with a mm ruler, optional model overlay.

  plan_crop.py FILE.pdf PAGE --cal cal.json --box X0 Y0 X1 Y1 [--dpi 300] [--tick 1000]
               [--beams beams.txt] [--marks x,y,label ...] [--out crop.png]

Use it to re-read the exact area the user points at, to check a model element against the sheet
(--beams draws each exported beam as a red outline of its real width), and for evidence pictures.
The ruler labels are CENTRED on their tick: a helper that printed the label beside the tick made
an agent misread positions by 1 m twice (RSUD).  Calibration: pdf_calibrate.py bubbles --save.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def crop(pdf, page, cal, box, dpi=300, tick=1000.0, beams=None, marks=None, margin=28):
    import pdfio
    from PIL import ImageDraw
    x0, y0, x1, y1 = box
    k = dpi / 72.0
    corners = [cal.to_pt(x, y) for x in (x0, x1) for y in (y0, y1)]
    px0, px1 = min(c[0] for c in corners) * k, max(c[0] for c in corners) * k
    py0, py1 = min(c[1] for c in corners) * k, max(c[1] for c in corners) * k
    im = pdfio.Page(pdf, page).render(dpi)
    im = im.crop((int(px0) - margin, int(py0) - margin, int(px1) + margin, int(py1) + margin))
    ox, oy = int(px0) - margin, int(py0) - margin
    P = lambda x, y: (cal.to_pt(x, y)[0] * k - ox, cal.to_pt(x, y)[1] * k - oy)
    d = ImageDraw.Draw(im)
    W, H = im.size
    import math
    v = math.ceil(min(x0, x1) / tick) * tick
    while v <= max(x0, x1):                                   # x ruler along the top
        px = P(v, y0)[0]
        d.line([(px, 0), (px, 9)], fill=(255, 0, 0), width=1)
        lab = f"{v:g}"
        d.text((px - d.textlength(lab) / 2, 10), lab, fill=(255, 0, 0))   # centred on the tick
        v += tick
    v = math.ceil(min(y0, y1) / tick) * tick
    while v <= max(y0, y1):                                   # y ruler along the left
        py = P(x0, v)[1]
        d.line([(0, py), (9, py)], fill=(255, 0, 0), width=1)
        d.text((11, py - 5), f"{v:g}", fill=(255, 0, 0))                  # vertically centred on the tick
        v += tick
    for b in beams or []:
        L = math.hypot(b["x1"] - b["x0"], b["y1"] - b["y0"])
        if L < 1:
            continue
        ux, uy = (b["x1"] - b["x0"]) / L, (b["y1"] - b["y0"]) / L
        nx, ny = -uy * b["b"] / 2, ux * b["b"] / 2
        pts = [P(b["x0"] + nx, b["y0"] + ny), P(b["x1"] + nx, b["y1"] + ny), P(b["x1"] - nx, b["y1"] - ny), P(b["x0"] - nx, b["y0"] - ny)]
        if all(not (0 <= p[0] <= W and 0 <= p[1] <= H) for p in pts):
            continue
        d.polygon(pts, outline=(255, 0, 0))
        mx, my = (pts[0][0] + pts[2][0]) / 2, (pts[0][1] + pts[2][1]) / 2
        d.text((mx + 3, my + 3), (b["tag"] + " " + b["mark"][-7:]).strip(), fill=(0, 0, 255))
    for x, y, label in marks or []:
        px, py = P(x, y)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], outline=(0, 160, 0), width=2)
        d.text((px + 8, py - 5), label, fill=(0, 120, 0))
    return im


def selftest():
    import tempfile
    from pdf_calibrate import Calibration, make_test_sheet
    path = os.path.join(tempfile.mkdtemp(), "t.pdf")
    make_test_sheet(path)
    cal = Calibration([(100, 0), (385.8, 42875)], [(120, 36400), (312, 7600)])
    im = crop(path, 1, cal, (0, 7600, 16800, 36400), dpi=150, tick=8400, marks=[(8400, 24400, "B/2")])
    w = (212 - 100) * 150 / 72 + 56
    assert abs(im.size[0] - w) <= 2, im.size
    red = sum(1 for p in list(im.crop((0, 0, im.size[0], 10)).convert("RGB").tobytes()[i:i + 3] for i in range(0, im.size[0] * 10 * 3, 3)) if p[0] > 200 and p[1] < 80)
    assert red >= 20, red          # three x ticks drawn
    print(f"selftest OK: crop {im.size}, ruler ticks drawn, labels centred")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", nargs="?"); ap.add_argument("page", nargs="?", type=int)
    ap.add_argument("--cal"); ap.add_argument("--box", nargs=4, type=float, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--dpi", type=int, default=300); ap.add_argument("--tick", type=float, default=1000.0)
    ap.add_argument("--beams"); ap.add_argument("--marks", nargs="*", default=[], help="x,y,label in plan mm")
    ap.add_argument("--out", default="crop.png"); ap.add_argument("--selftest", action="store_true")
    n = ap.parse_args()
    if n.selftest:
        selftest()
    elif n.pdf and n.cal and n.box:
        from pdf_calibrate import calib
        beams = None
        if n.beams:
            from beam_checks import read_beams
            beams = read_beams(n.beams)
        marks = [(float(a), float(b), c) for a, b, c in (m.split(",", 2) for m in n.marks)]
        im = crop(n.pdf, n.page, calib(n.cal, n.page), n.box, n.dpi, n.tick, beams, marks)
        im.save(n.out)
        print(f"{n.out} {im.size[0]}x{im.size[1]} px at {n.dpi} dpi")
    else:
        ap.print_help()
