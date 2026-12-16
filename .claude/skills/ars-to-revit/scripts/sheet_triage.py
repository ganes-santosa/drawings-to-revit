#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/sheet_triage.py in the repo, then run tools/sync_shared.py
"""Grade every page of a drawing set BEFORE reading it: vector or scan, resolution, what it can carry.

The reading tools (find_schedules, pdf_calibrate, beam_checks, glyph_labels, floor_zones) need text
and vector lines.  A scanned page has neither, and they return nothing without saying why.  Run this
first on a new set; put the summary in the project log; send the unusable sheets out as the first RFI.

  sheet_triage.py scan PATH [PATH ...] [--scale N | --scales index.csv] [--expect N] [--csv pages.csv]
      PATH = a PDF or a folder of PDFs.  Per page: class, picture resolution, limits, verdict.
      --scale 200            every drawing page is 1:200 (one building, one scale)
      --scales index.csv     columns file,page,scale (scale as 200 or 1:200): the sheet index you read
                             from the drawing list / title blocks (references/raster-input.md §3)
      --expect N             number of sheets the drawing list names; reports the difference
      --csv pages.csv        one row per page for the project log

Classes
  vector      text and lines in the file: all tools work
  outlined    lines but (almost) no text: labels are outlines -> glyph_labels.py
  scan        one picture over the page, no text, no lines -> references/raster-input.md
  scan+text   a scan with a text layer (OCR): the words are a hint, never a source
  hybrid      a picture under vector linework: check which one carries the drawing
  other       covers, text pages, blank pages

Limits of a scan  (thresholds are [EXPERIMENTAL Soetta 2026-12-16]: one project, A3 prints)
  dpi  = picture pixels per inch of the PAGE.  Reading text: >= 200 ok, 100-199 large text only
         (tags and titles; small dimensions doubtful), < 100 unreadable.
  mm/px = building mm covered by one pixel = scale x 25.4 / dpi.  Measuring: <= 20 measure (flagged
         MEASURED, LOW CONFIDENCE), 20-75 locate only (which bay, which side of a grid), > 75 layout only.
  Without a scale the report gives the largest scale number each use still allows ("measure to 1:236").

`--selftest` builds a mixed set and checks the classes, the resolution and the duplicate finder.
"""
import argparse, csv, hashlib, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

READ_OK, READ_LARGE = 200, 100          # dpi
MEASURE_MM, LOCATE_MM = 20.0, 75.0      # building mm per pixel
MIN_SEGMENTS, MIN_WORDS, FULL_PAGE = 200, 20, 0.70


def classify(pg):
    """-> dict(cls, words, segments, dpi, px, cover).  dpi/px describe the biggest picture on the page."""
    words = len(pg.words())
    area = pg.width * pg.height
    cover, dpi, px = 0.0, None, None
    for x0, y0, x1, y1, w, h in pg.images():
        ix = max(0.0, min(x1, pg.width) - max(x0, 0.0)) * max(0.0, min(y1, pg.height) - max(y0, 0.0))
        if ix / area > cover and x1 > x0 and y1 > y0:
            # a rotated page can swap the picture's sides: take the pairing that gives square pixels
            a, b = w / ((x1 - x0) / 72.0), h / ((y1 - y0) / 72.0)
            c, d = h / ((x1 - x0) / 72.0), w / ((y1 - y0) / 72.0)
            cover, px = ix / area, (w, h)
            dpi = min(a, b) if abs(a - b) <= abs(c - d) else min(c, d)
    full = cover >= FULL_PAGE
    # a full-page scan has no drawing in vectors: do not walk the (possibly huge) path list for nothing
    segs = len(pg.segments()) if not (full and words < MIN_WORDS) else _few_segments(pg)
    if full and segs < MIN_SEGMENTS:
        cls = "scan+text" if words >= MIN_WORDS else "scan"
    elif full:
        cls = "hybrid"
    elif segs >= MIN_SEGMENTS:
        cls = "vector" if words >= MIN_WORDS else "outlined"
    else:
        cls = "other"
    return {"cls": cls, "words": words, "segments": segs, "dpi": dpi if full else None, "px": px if full else None, "cover": cover}


def _few_segments(pg):
    try:
        return len(pg.segments())
    except Exception:
        return 0


def limits(dpi):
    """Largest scale number that still allows measuring / locating at this resolution."""
    return int(MEASURE_MM * dpi / 25.4), int(LOCATE_MM * dpi / 25.4)


def verdict(cls, dpi, scale):
    if cls in ("vector", "outlined"):
        return "ok", "vector: all tools" if cls == "vector" else "vector, labels outlined: glyph_labels.py"
    if cls == "other":
        return "-", "no drawing found"
    if cls == "hybrid":
        return "check", "picture under linework: look at the page"
    read = "read ok" if dpi >= READ_OK else "large text only" if dpi >= READ_LARGE else "UNREADABLE"
    if scale:
        mm = scale * 25.4 / dpi
        use = "measure" if mm <= MEASURE_MM else "locate only" if mm <= LOCATE_MM else "layout only"
        note = f"{read}; {use} ({mm:.0f} mm/px at 1:{scale:g})"
    else:
        m, l = limits(dpi)
        use = "?"
        note = f"{read}; measure to 1:{m}, locate to 1:{l}"
    if dpi < READ_LARGE:
        grade = "unusable"
    elif dpi < READ_OK or use in ("locate only", "layout only"):
        grade = "limited"
    else:
        grade = "usable"
    return grade, note


def parse_scale(s):
    s = str(s).strip().replace(" ", "")
    if not s or s.upper() == "NTS":
        return None
    return float(s.split(":")[-1])


def load_scales(path):
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            try:
                out[(os.path.basename(r["file"]).lower(), int(r["page"]))] = parse_scale(r["scale"])
            except (KeyError, ValueError):
                raise SystemExit(f"{path}: need columns file,page,scale; bad row {r}")
    return out


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def pdfs_in(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += sorted(os.path.join(p, n) for n in os.listdir(p) if n.lower().endswith(".pdf"))
        else:
            out.append(p)
    return out


def ranges(nums):
    """[1,2,3,7,8] -> '1-3, 7-8'"""
    out, start, prev = [], None, None
    for n in nums:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append((start, prev)); start = prev = n
    if start is not None:
        out.append((start, prev))
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def _grade_file(pdfio, path, scale, scales):
    name, out = os.path.basename(path), []
    for no in range(1, pdfio.page_count(path) + 1):
        pg = pdfio.Page(path, no)
        c = classify(pg)
        pg.close()
        sc = scales.get((name.lower(), no)) if scales else scale
        grade, note = verdict(c["cls"], c["dpi"], sc)
        out.append({"file": name, "page": no, "class": c["cls"], "dpi": round(c["dpi"]) if c["dpi"] else "",
                    "px": "%dx%d" % c["px"] if c["px"] else "", "words": c["words"], "segments": c["segments"],
                    "scale": f"1:{sc:g}" if sc else "", "grade": grade, "note": note})
    return out


def scan(paths, scale=None, scales=None, expect=None, csv_out=None, quiet=False):
    import pdfio
    say = (lambda *a: None) if quiet else print
    files = pdfs_in(paths)
    rows, hashes, drawing_pages = [], {}, 0
    for path in files:
        name = os.path.basename(path)
        hashes.setdefault(sha1(path), []).append(name)
        try:
            frows, err = _grade_file(pdfio, path, scale, scales), None
        except Exception as e:                                   # noqa: BLE001  (a triage must not stop at one bad file)
            frows, err = None, f"{type(e).__name__}: {e}"
        if frows is None:
            say(f"{name}: COULD NOT BE OPENED ({err[:120]})")
            rows.append({"file": name, "page": "", "class": "unreadable", "dpi": "", "px": "", "words": "", "segments": "",
                         "scale": "", "grade": "check", "note": "file could not be opened: " + err[:120]})
            continue
        rows += frows
        drawing_pages += sum(1 for r in frows if r["class"] != "other")
        groups = {}
        for r in frows:
            groups.setdefault((r["class"], r["dpi"], r["grade"], r["note"]), []).append(r["page"])
        say(f"{name}: {len(frows)} pages")
        for (cls, dpi, grade, note), pages in sorted(groups.items(), key=lambda kv: kv[1][0]):
            say(f"  p {ranges(pages):<14} {cls:<9} {str(dpi) + ' dpi' if dpi else '':<8} {grade.upper():<9} {note}")
    dups = [v for v in hashes.values() if len(v) > 1]
    count = lambda g: sum(1 for r in rows if r["grade"] == g)
    say(f"\nSUMMARY: {len(files)} files, {len(rows)} pages, {drawing_pages} drawing pages: "
        f"{count('ok')} vector, {count('usable')} scan usable, {count('limited')} scan limited, "
        f"{count('unusable')} scan UNUSABLE, {count('check')} to check by eye")
    for d in dups:
        say("DUPLICATE FILES (same content): " + " = ".join(d))
    if expect is not None:
        diff = drawing_pages - expect
        say(f"Drawing list names {expect} sheets; found {drawing_pages} drawing pages"
            + (": matches" if diff == 0 else f": {abs(diff)} {'MISSING' if diff < 0 else 'extra (duplicates or revisions?)'}"))
    if count("unusable"):
        say("RFI first: ask for the original PDF/DWG or a 300 dpi rescan of the UNUSABLE pages before modelling from them.")
    if any(r["class"].startswith("scan") for r in rows):
        say("Scanned pages: follow references/raster-input.md (grid anchoring, written dimensions first, confidence on every element).")
    if csv_out:
        with open(csv_out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["file"])
            w.writeheader(); w.writerows(rows)
        say(f"wrote {csv_out}")
    return rows, dups


# ----------------------------------------------------------------------------- self-test
def make_test_set(d):
    from reportlab.pdfgen import canvas  # type: ignore
    from reportlab.lib.utils import ImageReader  # type: ignore
    from PIL import Image, ImageDraw
    W, H = 1190, 842                                             # A3 landscape in points

    def picture(dpi):
        im = Image.new("RGB", (round(W / 72 * dpi), round(H / 72 * dpi)), "white")
        ImageDraw.Draw(im).rectangle((10, 10, im.width - 10, im.height - 10), outline="black")
        return ImageReader(im)

    a = os.path.join(d, "a_mixed.pdf")
    c = canvas.Canvas(a, pagesize=(W, H))
    for i in range(300):                                         # p1 vector with text
        c.line(50 + i * 3, 100, 50 + i * 3, 700)
    for i in range(30):
        c.drawString(60, 720 - i * 12, f"B{i} 350x500 label")
    c.showPage()
    for i in range(300):                                         # p2 outlined: lines, no text
        c.line(50, 100 + i * 2, 1000, 100 + i * 2)
    c.showPage()
    c.drawImage(picture(300), 0, 0, W, H); c.showPage()          # p3 good scan
    c.drawImage(picture(150), 0, 0, W, H); c.showPage()          # p4 medium scan
    c.drawImage(picture(48), 0, 0, W, H); c.showPage()           # p5 bad scan
    c.drawImage(picture(150), 0, 0, W, H)                        # p6 scan with an OCR-like text layer
    for i in range(30):
        c.drawString(60, 720 - i * 12, f"ocr word {i} more words")
    c.showPage()
    c.drawString(300, 400, "COVER"); c.showPage()                # p7 other
    c.save()
    b = os.path.join(d, "b_copy.pdf")
    with open(a, "rb") as f, open(b, "wb") as g:
        g.write(f.read())
    return a, b


def selftest():
    import pdfio
    d = tempfile.mkdtemp()
    a, b = make_test_set(d)
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be
        pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        rows, dups = scan([d], quiet=True)
        r = [x for x in rows if x["file"] == "a_mixed.pdf"]
        assert [x["class"] for x in r] == ["vector", "outlined", "scan", "scan", "scan", "scan+text", "other"], (be, [x["class"] for x in r])
        assert [x["dpi"] for x in r[2:6]] == [300, 150, 48, 150], (be, [x["dpi"] for x in r])
        assert [x["grade"] for x in r] == ["ok", "ok", "usable", "limited", "unusable", "limited", "-"], (be, [x["grade"] for x in r])
        assert len(dups) == 1 and len(dups[0]) == 2
        sc = os.path.join(d, "index.csv")
        with open(sc, "w", encoding="utf-8") as f:
            f.write("file,page,scale\na_mixed.pdf,3,1:200\na_mixed.pdf,4,1:400\n")
        rows, _ = scan([a], scales=load_scales(sc), quiet=True)
        assert "measure (17 mm/px" in rows[2]["note"] and rows[2]["grade"] == "usable", rows[2]
        assert "locate only (68 mm/px" in rows[3]["note"] and rows[3]["grade"] == "limited", rows[3]
        assert limits(300) == (236, 885) and limits(48) == (37, 141)
        print(f"selftest OK [{be}]: 7 pages classed (vector, outlined, scans at 300/150/48 dpi, scan+text, other); "
              "grades usable/limited/unusable; 17 and 68 mm/px from the scale index; duplicate file found")
    os.environ.pop("PDFIO_BACKEND", None)
    pdfio.BACKEND = None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("scan")
    p.add_argument("paths", nargs="+")
    p.add_argument("--scale"); p.add_argument("--scales"); p.add_argument("--expect", type=int); p.add_argument("--csv")
    n = ap.parse_args()
    if n.selftest:
        return selftest()
    if n.cmd != "scan":
        ap.error("use: scan PATH ... or --selftest")
    scan(n.paths, parse_scale(n.scale) if n.scale else None, load_scales(n.scales) if n.scales else None, n.expect, n.csv)


if __name__ == "__main__":
    main()
