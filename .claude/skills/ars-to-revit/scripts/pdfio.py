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
  pg.paths()     -> [{"pts": [(x, y)...], "items": [("l", a, b) | ("c", a, c1, c2, b)], "width": lw,
                      "fill": (r, g, b) or None, "stroke": (r, g, b) or None, "curved": bool, "closed": bool}]
                    every drawn path with its vertices (Bezier control points included in pts) and colours
                    0..1: white door masks, door-swing arcs, tag circles
  pg.words()     -> [(x0, top, x1, bottom, text, upright)]
  pg.chars()     -> [(x0, top, x1, bottom, char, upright, size)]
  pg.render(dpi, clip=None) -> PIL.Image (RGB); clip = (x0, top, x1, bottom) in pt renders only that
                    part, so a 3 mm/px detail tile does not render the whole sheet
  pdfio.page_count(path)

Pages stored with /Rotate: vectors are returned in the DISPLAYED orientation on both libraries
(PyMuPDF's stored-orientation vectors are turned with page.rotation_matrix; checked 2026-12-15 on a
/Rotate 270 sheet, BRIN A-016: same bounds and segment counts as pdfplumber).  Text on such a page
is not checked: render and compare before trusting text coordinates.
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


def _near(a, b, tol=0.05):
    return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol


def _rgb(c):
    """Any PDF colour (grey, RGB, CMYK; number or tuple) as an (r, g, b) tuple 0..1, or None."""
    if c is None:
        return None
    if isinstance(c, (int, float)):
        c = (c,)
    try:
        c = tuple(float(v) for v in c)
    except (TypeError, ValueError):
        return None
    if len(c) == 1:
        return (c[0],) * 3
    if len(c) == 3:
        return c
    if len(c) == 4:
        return tuple((1 - v) * (1 - c[3]) for v in c[:3])
    return None


def backend():
    global BACKEND
    if BACKEND is None:
        BACKEND = _backend()
    return BACKEND


def page_count(path):
    if backend() == "pdfplumber":
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return len(pdf.pages)
    with _fitz().open(path) as doc:
        return doc.page_count


class Page:
    def __init__(self, path, page_no):
        self.path, self.no = str(path), int(page_no)
        self.kind = backend()
        if self.kind == "pdfplumber":
            import pdfplumber
            self._pdf = pdfplumber.open(self.path)
            self._pg = self._pdf.pages[self.no - 1]
            self.width, self.height = float(self._pg.width), float(self._pg.height)
        else:
            self._pdf = _fitz().open(self.path)
            self._pg = self._pdf[self.no - 1]
            self.width, self.height = float(self._pg.rect.width), float(self._pg.rect.height)
        self._draw = None

    def close(self):
        self._pdf.close()

    # ------------------------------------------------------------------ vectors
    def _drawings(self):
        if self._draw is None:
            self._draw = self._pg.get_drawings()
            if self._pg.rotation:                          # PyMuPDF returns vectors of a /Rotate page in the STORED orientation:
                m = self._pg.rotation_matrix               # bring them into the displayed one, as pdfplumber and render() give
                out = []
                for d in self._draw:
                    items = []
                    for it in d["items"]:
                        if it[0] == "l":
                            items.append(("l", it[1] * m, it[2] * m))
                        elif it[0] == "c":
                            items.append(("c", it[1] * m, it[2] * m, it[3] * m, it[4] * m))
                        elif it[0] == "re":
                            items.append(("qu", it[1].quad * m) + tuple(it[2:]))
                        elif it[0] == "qu":
                            items.append(("qu", it[1] * m) + tuple(it[2:]))
                        else:
                            items.append(it)
                    d = dict(d); d["items"] = items
                    if d.get("rect") is not None:
                        d["rect"] = (d["rect"].quad * m).rect
                    out.append(d)
                self._draw = out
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

    def paths(self):
        out = []

        def add(items, width, fill, stroke, closed):
            pts = []
            for it in items:
                for q in it[1:]:
                    if not pts or not _near(pts[-1], q, 1e-6):
                        pts.append(q)
            if not pts:
                return
            out.append({"pts": pts, "items": items, "width": width or 0.0, "fill": fill, "stroke": stroke,
                        "curved": any(it[0] == "c" for it in items),
                        "closed": closed or (len(pts) > 2 and _near(pts[0], pts[-1]))})

        if self.kind == "pdfplumber":
            P = lambda q: (float(q[0]), float(q[1]))
            for kind, objs in (("line", self._pg.lines), ("rect", self._pg.rects), ("curve", self._pg.curves)):
                for o in objs:
                    items, closed, path = [], kind == "rect", o.get("path") or []
                    if kind == "curve" and any(seg[0] == "c" for seg in path):
                        cur = start = None
                        for seg in path:
                            if seg[0] == "m":
                                cur = start = P(seg[1])
                            elif seg[0] == "l" and cur:
                                items.append(("l", cur, P(seg[1]))); cur = P(seg[1])
                            elif seg[0] == "c" and cur:
                                items.append(("c", cur, P(seg[1]), P(seg[2]), P(seg[3]))); cur = P(seg[3])
                            elif seg[0] == "h" and cur and start:
                                closed = True
                                if not _near(cur, start):
                                    items.append(("l", cur, start))
                                cur = start
                    else:
                        pts = [P(q) for q in (o.get("pts") or [])]
                        if kind == "rect" or not pts:
                            x0, y0, x1, y1 = o["x0"], o["top"], o["x1"], o["bottom"]
                            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)] if kind != "line" else [(x0, y0), (x1, y1)]
                        closed = closed or any(seg[0] == "h" for seg in path)
                        if closed and not _near(pts[0], pts[-1]):
                            pts.append(pts[0])
                        items = [("l", a, b) for a, b in zip(pts, pts[1:])]
                    add(items, o.get("linewidth"), _rgb(o.get("non_stroking_color")) if o.get("fill") else None,
                        _rgb(o.get("stroking_color")) if o.get("stroke") else None, closed)
            return out
        for d in self._drawings():
            items = []
            P = lambda q: (q.x, q.y)
            for it in d["items"]:
                if it[0] == "l":
                    items.append(("l", P(it[1]), P(it[2])))
                elif it[0] == "c":
                    items.append(("c", P(it[1]), P(it[2]), P(it[3]), P(it[4])))
                elif it[0] in ("re", "qu"):
                    r = it[1]
                    q = [r.tl, r.tr, r.br, r.bl, r.tl] if it[0] == "re" else [r.ul, r.ur, r.lr, r.ll, r.ul]
                    items += [("l", P(a), P(b)) for a, b in zip(q, q[1:])]
            t = d.get("type") or ""
            add(items, d.get("width"), _rgb(d.get("fill")) if "f" in t else None,
                _rgb(d.get("color")) if "s" in t else None, bool(d.get("closePath")))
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

    # ------------------------------------------------------------------ raster
    def render(self, dpi=100, clip=None):
        from PIL import Image
        if clip:
            clip = (max(0.0, clip[0]), max(0.0, clip[1]), min(self.width, clip[2]), min(self.height, clip[3]))
        if self.kind == "pdfplumber":
            pg = self._pg.crop(clip) if clip else self._pg
            return pg.to_image(resolution=dpi).original.convert("RGB")
        fz = _fitz()       # a matrix, not dpi=: tiles ask for fractional dpi, which get_pixmap(dpi=) rejects
        pix = self._pg.get_pixmap(matrix=fz.Matrix(dpi / 72.0, dpi / 72.0), alpha=False, clip=fz.Rect(*clip) if clip else None)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
