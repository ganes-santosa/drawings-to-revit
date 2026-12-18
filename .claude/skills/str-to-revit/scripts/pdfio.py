#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/pdfio.py in the repo, then run tools/sync_shared.py
"""One small PDF reader for the drawing scripts: works with pdfplumber OR PyMuPDF.

The dev PC has PyMuPDF and no pdfplumber; the cloud workspace had pdfplumber and no installs.
Every script that reads drawing geometry goes through this file, so it runs on either.
Force a backend with the environment variable PDFIO_BACKEND=pdfplumber|pymupdf.

All coordinates are PDF points, origin top-left, y down (the pdfplumber convention).

  pg = pdfio.Page(path, page_no)          page_no is 1-based
  pg.width, pg.height
  pg.segments()  -> [(x0, y0, x1, y1, linewidth, dashed)]   straight segments (lines, rectangle edges);
                    dashed = drawn with a PDF dash pattern (CAD exports may instead draw each dash as its own segment)
  pg.curves()    -> [(x0, top, x1, bottom, linewidth)]   bounding box of each curved path
  pg.words()     -> [(x0, top, x1, bottom, text, upright)]
  pg.chars()     -> [(x0, top, x1, bottom, char, upright, size)]
  pg.render(dpi) -> PIL.Image (RGB)
  pg.images()    -> [(x0, top, x1, bottom, px_w, px_h)]   embedded pictures: place on the page and pixel size
                    (a scanned sheet is one picture over the whole page; dpi = px_w / ((x1 - x0) / 72))
  pdfio.page_count(path)

Known limit: pages stored with /Rotate are read in the stored orientation by PyMuPDF's
vector calls; render such a page and check before trusting coordinates.
"""
import os, re


def _backend():
    want = os.environ.get("PDFIO_BACKEND", "").lower()
    order = [want] if want else ["pdfplumber", "pymupdf"]
    for name in order:
        try:
            if name == "pdfplumber":
                import pdfplumber  # noqa: F401
                return "pdfplumber"
            if name == "pymupdf":
                try:
                    import pymupdf  # noqa: F401
                except ImportError:
                    import fitz  # noqa: F401
                return "pymupdf"
        except ImportError:
            continue
    raise SystemExit("Need pdfplumber or PyMuPDF (pip install pymupdf)")


def _fitz():
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    return fitz


BACKEND = None


def backend():
    global BACKEND
    if BACKEND is None:
        BACKEND = _backend()
    return BACKEND


_FALLBACK = {}   # path -> backend that could open it, when the first choice could not


def _open(path, kind):
    if kind == "pdfplumber":
        import pdfplumber
        return pdfplumber.open(path)
    return _fitz().open(path)


def open_any(path):
    """Open with the chosen backend; if it cannot read this file, try the other one (some merged scans
    open in PyMuPDF only).  -> (kind, document).  A forced PDFIO_BACKEND is not overridden."""
    path = str(path)
    first = _FALLBACK.get(path) or backend()
    try:
        return first, _open(path, first)
    except Exception as e:  # noqa: BLE001
        if os.environ.get("PDFIO_BACKEND"):
            raise
        other = "pymupdf" if first == "pdfplumber" else "pdfplumber"
        try:
            doc = _open(path, other)
        except Exception:  # noqa: BLE001
            raise e
        import sys
        print(f"pdfio: {first} could not open {os.path.basename(path)} ({type(e).__name__}); using {other} for this file", file=sys.stderr)
        _FALLBACK[path] = other
        return other, doc


def page_count(path):
    kind, doc = open_any(path)
    try:
        return len(doc.pages) if kind == "pdfplumber" else doc.page_count
    finally:
        doc.close()


class Page:
    def __init__(self, path, page_no):
        self.path, self.no = str(path), int(page_no)
        self.kind, self._pdf = open_any(self.path)
        self._pg = self._pdf.pages[self.no - 1] if self.kind == "pdfplumber" else self._pdf[self.no - 1]
        if self.kind == "pdfplumber":
            self.width, self.height = float(self._pg.width), float(self._pg.height)
        else:
            self.width, self.height = float(self._pg.rect.width), float(self._pg.rect.height)
        self._draw = None

    def close(self):
        self._pdf.close()

    # ------------------------------------------------------------------ vectors
    def _drawings(self):
        if self._draw is None:
            self._draw = self._pg.get_drawings()
        return self._draw

    def segments(self):
        out = []
        if self.kind == "pdfplumber":
            dsh = lambda o: bool(o.get("dash") and o["dash"][0])
            for ln in self._pg.lines:
                out.append((ln["x0"], ln["top"], ln["x1"], ln["bottom"], ln.get("linewidth") or 0.0, dsh(ln)))
            for r in self._pg.rects:
                x0, y0, x1, y1, w, k = r["x0"], r["top"], r["x1"], r["bottom"], r.get("linewidth") or 0.0, dsh(r)
                out += [(x0, y0, x1, y0, w, k), (x1, y0, x1, y1, w, k), (x0, y1, x1, y1, w, k), (x0, y0, x0, y1, w, k)]
            for c in self._pg.curves:  # polylines arrive as "curves" with straight points
                pts = c.get("pts") or []
                if c.get("path") and any(seg[0] == "c" for seg in c["path"]):
                    continue
                for a, b in zip(pts, pts[1:]):
                    out.append((a[0], a[1], b[0], b[1], c.get("linewidth") or 0.0, dsh(c)))
            return out
        for d in self._drawings():
            w = d.get("width") or 0.0
            k = bool(re.search(r"\d", (d.get("dashes") or "").split("]")[0]))
            for it in d["items"]:
                if it[0] == "l":
                    out.append((it[1].x, it[1].y, it[2].x, it[2].y, w, k))
                elif it[0] == "re":
                    r = it[1]
                    out += [(r.x0, r.y0, r.x1, r.y0, w, k), (r.x1, r.y0, r.x1, r.y1, w, k),
                            (r.x0, r.y1, r.x1, r.y1, w, k), (r.x0, r.y0, r.x0, r.y1, w, k)]
                elif it[0] == "qu":
                    q = it[1]
                    p = [q.ul, q.ur, q.lr, q.ll, q.ul]
                    out += [(a.x, a.y, b.x, b.y, w, k) for a, b in zip(p, p[1:])]
        return out

    def curves(self):
        out = []
        if self.kind == "pdfplumber":
            for c in self._pg.curves:
                if c.get("path") and not any(seg[0] == "c" for seg in c["path"]):
                    continue
                out.append((c["x0"], c["top"], c["x1"], c["bottom"], c.get("linewidth") or 0.0))
            return out
        for d in self._drawings():
            xs, ys = [], []
            for it in d["items"]:
                if it[0] == "c":
                    for p in it[1:5]:
                        xs.append(p.x); ys.append(p.y)
            if xs:
                # control points overshoot a circle slightly; the path rect is tighter when the path is curves only
                if all(it[0] == "c" for it in d["items"]):
                    r = d["rect"]
                    out.append((r.x0, r.y0, r.x1, r.y1, d.get("width") or 0.0))
                else:
                    out.append((min(xs), min(ys), max(xs), max(ys), d.get("width") or 0.0))
        return out

    # ------------------------------------------------------------------ text
    def chars(self):
        out = []
        if self.kind == "pdfplumber":
            for c in self._pg.chars:
                out.append((c["x0"], c["top"], c["x1"], c["bottom"], c["text"], bool(c.get("upright", True)), c.get("size") or 0.0))
            return out
        raw = self._pg.get_text("rawdict")
        for blk in raw.get("blocks", []):
            for line in blk.get("lines", []):
                dx, dy = line.get("dir", (1, 0))
                up = abs(dx) > 0.99 and dx > 0
                for span in line.get("spans", []):
                    for ch in span.get("chars", []):
                        x0, y0, x1, y1 = ch["bbox"]
                        out.append((x0, y0, x1, y1, ch["c"], up, span.get("size") or 0.0))
        return out

    def words(self):
        out = []
        if self.kind == "pdfplumber":
            for w in self._pg.extract_words(extra_attrs=["upright"], keep_blank_chars=False):
                out.append((w["x0"], w["top"], w["x1"], w["bottom"], w["text"], bool(w.get("upright", True))))
            return out
        raw = self._pg.get_text("rawdict")
        for blk in raw.get("blocks", []):
            for line in blk.get("lines", []):
                dx, dy = line.get("dir", (1, 0))
                up = abs(dx) > 0.99 and dx > 0
                cur = []
                def flush():
                    if cur:
                        out.append((min(c[0] for c in cur), min(c[1] for c in cur), max(c[2] for c in cur),
                                    max(c[3] for c in cur), "".join(c[4] for c in cur), up))
                        cur.clear()
                for span in line.get("spans", []):
                    for ch in span.get("chars", []):
                        if ch["c"].isspace():
                            flush()
                        else:
                            cur.append((*ch["bbox"], ch["c"]))
                flush()
        return out

    # ------------------------------------------------------------------ pictures
    def images(self):
        out = []
        if self.kind == "pdfplumber":
            for im in self._pg.images:
                w, h = im.get("srcsize") or (0, 0)
                out.append((float(im["x0"]), float(im["top"]), float(im["x1"]), float(im["bottom"]), int(w), int(h)))
            return out
        for im in self._pg.get_image_info():
            x0, y0, x1, y1 = im["bbox"]
            out.append((float(x0), float(y0), float(x1), float(y1), int(im["width"]), int(im["height"])))
        return out

    # ------------------------------------------------------------------ raster
    def render(self, dpi=100):
        from PIL import Image
        if self.kind == "pdfplumber":
            return self._pg.to_image(resolution=dpi).original.convert("RGB")
        pix = self._pg.get_pixmap(dpi=dpi, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
