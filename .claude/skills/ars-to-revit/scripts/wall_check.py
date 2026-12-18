#!/usr/bin/env python3
"""Check placed (or planned) walls against the drawing: no gaps, no loose ends, clean corners.

A wall table that was read from a sheet is never trusted as read.  Three checks, all against the
wall INK of the sheet (a picture where "wall is drawn here" is white: the wall hatch or fill, made
from the vector lines or from the scan), in model millimetres:

  wall_check.py coverage walls.csv --ink ink.png --geo ink.json [--columns c.csv] [--openings o.csv]
                [--tol 40] [--min-len 200] [--out gaps.csv] [--picture out.png]
      How much of the drawn wall has a model wall on it, and the list of every stretch that has
      none (gaps.csv: where, how long, which way).  Also the reverse: walls with no drawing under
      them.  Gate for a level: covered share and number of gaps, recorded in the project log.

  wall_check.py ends walls.csv --ink ink.png --geo ink.json [--columns c.csv] [--openings o.csv]
                [--out fixed.csv] [--report ends.csv]
      Every wall end is followed along the drawing.  THE DRAWING DECIDES, never a fixed distance:
        - ink continues past the end        -> the wall is extended as far as the ink goes;
        - the end lies in/at another wall   -> it ends on that wall's centre line (at a corner both
                                               walls end in the same point, so Revit joins them);
        - the end runs past the other wall with no ink beyond -> trimmed back to the centre line;
        - a gap smaller than one wall thickness -> closed (reading noise);
        - ink stops and the drawing shows nothing up to the next wall -> FREE END, confirmed;
        - anything in between               -> UNCLEAR: look at it (ends.csv), never guessed.
      fixed.csv is the table to place or to move the model walls to.

  wall_check.py corners walls.csv [--out corners.csv]
      Geometry audit of a table (planned, or exported from the model): ends that stop inside
      another wall without reaching its centre line, ends that run past it, parallel walls that
      overlap, ends that touch nothing.

  wall_check.py --selftest

walls.csv: tag, type, width, x0, y0, x1, y1 [, door_only]   (mm, model coordinates, centre lines)
ink.json : {"x0": left edge mm, "y1": top edge mm, "px": mm per pixel}   (north up)
columns  : x0, y0, x1, y1 (boxes, mm).   openings: id, x0, y0, x1, y1 (jamb to jamb, mm): an
opening counts as drawn wall, because a wall continues through every opening (walls.md B2b 1b).
"""
import argparse, csv, json, math, sys

import numpy as np
from PIL import Image, ImageDraw

STEP = 25.0        # mm, walking step along a wall
REACH = 6000.0     # mm, how far an end is followed along the ink
HOLE = 100.0       # mm, a break in the ink shorter than this does not stop the walk
LOOK = 1500.0      # mm, how far ahead a free end looks for something it might have meant to meet


class Wall:
    def __init__(s, tag, typ, width, x0, y0, x1, y1, door_only=0):
        s.tag, s.type, s.w = tag, typ, float(width)
        s.a = np.array([float(x0), float(y0)]); s.b = np.array([float(x1), float(y1)])
        s.door_only = int(door_only or 0)
        s.note = ["", ""]

    @property
    def L(s): return float(np.linalg.norm(s.b - s.a))
    @property
    def u(s): return (s.b - s.a) / max(s.L, 1e-9)
    @property
    def n(s): u = s.u; return np.array([-u[1], u[0]])
    def end(s, i): return s.b if i else s.a
    def out(s, i): return s.u if i else -s.u
    def along(s, p): return float(np.dot(p - s.a, s.u))
    def across(s, p): return float(np.dot(p - s.a, s.n))
    def inside(s, p, grow_w=0.0, grow_l=0.0):
        return abs(s.across(p)) <= s.w / 2 + grow_w and -grow_l <= s.along(p) <= s.L + grow_l
    def row(s):
        return [s.tag, s.type, round(s.w, 1), round(s.a[0], 1), round(s.a[1], 1), round(s.b[0], 1), round(s.b[1], 1), s.door_only]


def read_walls(path):
    out = []
    for r in csv.DictReader(open(path, newline="")):
        out.append(Wall(r["tag"], r.get("type", ""), r["width"], r["x0"], r["y0"], r["x1"], r["y1"], r.get("door_only") or 0))
    return out


def write_walls(path, walls):
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["tag", "type", "width", "x0", "y0", "x1", "y1", "door_only"])
        w.writerows(x.row() for x in walls)


def read_boxes(path):
    if not path: return []
    return [tuple(float(r[k]) for k in ("x0", "y0", "x1", "y1")) for r in csv.DictReader(open(path, newline=""))]


def read_openings(path):
    if not path: return []
    return [(r["id"],) + tuple(float(r[k]) for k in ("x0", "y0", "x1", "y1")) for r in csv.DictReader(open(path, newline=""))]


class Ink:
    """The wall ink of the sheet as a north-up picture in model millimetres."""
    def __init__(s, arr, geo):
        s.m = np.asarray(arr) > 127; s.x0, s.y1, s.px = float(geo["x0"]), float(geo["y1"]), float(geo["px"])
        s.h, s.wd = s.m.shape

    @classmethod
    def load(cls, png, geo):
        return cls(Image.open(png).convert("L"), json.load(open(geo)))

    def pix(s, x, y): return (x - s.x0) / s.px, (s.y1 - y) / s.px

    def at(s, pts):
        c = np.floor((pts[:, 0] - s.x0) / s.px).astype(int); r = np.floor((s.y1 - pts[:, 1]) / s.px).astype(int)
        ok = (c >= 0) & (c < s.wd) & (r >= 0) & (r < s.h)
        v = np.zeros(len(pts), bool); v[ok] = s.m[r[ok], c[ok]]
        return v

    def add_openings(s, openings, thick=150.0):
        if not openings: return
        im = Image.fromarray(s.m.astype(np.uint8) * 255); d = ImageDraw.Draw(im)
        for o in openings:
            d.line([s.pix(o[1], o[2]), s.pix(o[3], o[4])], fill=255, width=max(1, int(round(thick / s.px))))
        s.m = np.asarray(im) > 127

    def present(s, p, n, width, margin=30.0):
        """Is a wall of this width drawn here?  Ink across the (slightly widened) band >= half the width."""
        half = width / 2 + margin; k = max(3, int(math.ceil(2 * half / (s.px / 2))) + 1)
        t = np.linspace(-half, half, k)
        v = s.at(p[None, :] + t[:, None] * n[None, :])
        return v.sum() * (2 * half / (k - 1)) >= 0.5 * min(width, 150.0)


def angle_between(u, v):
    return math.degrees(math.acos(max(-1.0, min(1.0, abs(float(np.dot(u, v)))))))


def axis_x(w, t):
    """Where the centre line of w meets the centre line of t (None if parallel)."""
    d = w.u[0] * t.u[1] - w.u[1] * t.u[0]
    if abs(d) < 1e-9: return None
    r = t.a - w.a; k = (r[0] * t.u[1] - r[1] * t.u[0]) / d
    return w.a + k * w.u


def in_box(p, b, grow=0.0):
    return b[0] - grow <= p[0] <= b[2] + grow and b[1] - grow <= p[1] <= b[3] + grow


def drawn_half(ink, t, X, side, limit=450.0):
    """How far the ink of wall t reaches from its centre line at X towards one side (mm)."""
    n = t.n * side; d = 0.0; miss = 0
    while d < limit:
        if ink.at((X + n * (d + 6.0))[None, :])[0]: miss = 0
        else:
            miss += 1
            if miss >= 7: return max(0.0, d - 6 * 12.0)
        d += 12.0
    return limit


def drawn_thickness(ink, w, stations=9):
    """Median drawn thickness of a wall along its length, and how far its middle sits off the centre line."""
    if w.L < 300: return None
    th = []; off = []
    for s in np.linspace(150, w.L - 150, stations):
        X = w.a + w.u * s
        if not ink.at(X[None, :])[0]: continue
        a, b = drawn_half(ink, w, X, 1), drawn_half(ink, w, X, -1)
        th.append(a + b); off.append((a - b) / 2)
    if len(th) < 3: return None
    return float(np.median(th)), float(np.median(off))


def follow_end(w, i, walls, ink, columns):
    """Follow one wall end along the drawing.  Returns (new point, kind, note, moved mm)."""
    E = w.end(i).copy(); u = w.out(i); n = w.n
    perp = [t for t in walls if t is not w and angle_between(w.u, t.u) > 30]
    coll = [t for t in walls if t is not w and angle_between(w.u, t.u) < 5 and abs(t.across(E)) < (w.w + t.w) / 2]

    def state(p):
        for t in coll:
            if t.inside(p): return "collinear", t
        for b in columns:
            if in_box(p, b): return "column", b
        for t in perp:
            if t.inside(p): return "perp", t
        return ("ink", None) if ink.present(p, n, w.w) else ("none", None)

    # 1. walk outwards while the drawing (or a crossing wall) continues
    # a column does not stop a wall: walls meet inside it.  Only when nothing is met there does
    # the wall end at the face where it entered the column.
    s = 0.0; stop = "ink ends"; hit = None; col_in = None; started = state(E + u * (STEP / 2))[0] != "none"
    if started:
        while s < REACH:
            k, o = state(E + u * (s + STEP / 2))
            if k == "collinear":
                stop, hit = k, o; break
            if k == "column":
                if col_in is None or col_in[1] is not o: col_in = (s, o)
            if k == "none":
                ahead = [state(E + u * (s + d))[0] for d in np.arange(STEP * 1.5, HOLE + STEP, STEP)]
                if not any(a in ("ink", "perp", "column") for a in ahead): break
            s += STEP
        else:
            stop = "reach"
    elif not w.door_only:
        # 2. nothing drawn at the end: is the end past the drawing?  walk back
        back = 0.0; lim = min(w.L / 2, 600.0)
        while back < lim and state(E - u * (back + STEP / 2))[0] == "none": back += STEP
        if back >= lim:
            return E, "unclear", "no drawing under this end for %d mm or more" % lim, 0.0
        s = -back
    if stop == "collinear" and s > STEP and (w.L, w.tag) < (hit.L, hit.tag):
        # two walls on one line face each other across a drawn stretch: only one of them takes
        # it (the longer), or both would be placed over the same stretch
        s = 0.0; stop = "ink ends"; col_in = None
    P = E + u * s

    def done(Q, kind, note): return Q, kind, note, float(np.dot(Q - E, u))

    if stop == "collinear":
        # refine to the other wall's facing end
        q = min((hit.a, hit.b), key=lambda e: float(np.linalg.norm(e - P)))
        Q = E + u * float(np.dot(q - E, u))
        # a crossing wall right at the meeting point takes both ends on its centre line
        for t in perp:
            X = axis_x(w, t)
            if X is not None and abs(float(np.dot(X - Q, u))) <= t.w / 2 + 30 and t.inside(X, grow_l=w.w / 2 + 150):
                return done(X, "junction", "on centre line of %s (meets %s there)" % (t.tag, hit.tag))
        return done(Q, "meets", "end to end with %s (same line: one wall?)" % hit.tag)
    # ended in or at a crossing wall -> its centre line
    def side_half(t, X, sign):
        # measured beside the junction (at the junction the incoming wall's own ink would be read)
        side = sign if float(np.dot(t.n, u)) > 0 else -sign
        off = w.w / 2 + 120
        vals = [drawn_half(ink, t, X + t.u * k, side) for k in (-off, off) if -50 <= t.along(X + t.u * k) <= t.L + 50]
        return max(t.w / 2, min(vals)) if vals else t.w / 2
    best = None
    for t in perp:
        X = axis_x(w, t)
        if X is None or not t.inside(X, grow_l=w.w / 2 + 150): continue
        d = float(np.dot(X - P, u))            # + : centre line still ahead of the stop point
        near, far = side_half(t, X, -1), side_half(t, X, 1)     # drawn half thickness of t: side the end came from, far side
        in_col = col_in is not None and in_box(X, col_in[1], grow=60) and float(np.dot(X - E, u)) > -(t.w / 2 + 60)
        if (-(far + 60) <= d <= near + 60 or in_col) and (best is None or abs(d) < abs(best[0])): best = (d, t, X)
    if best:
        return done(best[2], "junction", "on centre line of %s" % best[1].tag)
    if col_in is not None and in_box(P - u * (STEP / 2), col_in[1], grow=STEP):
        b = col_in[1]; c = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]); half = np.array([(b[2] - b[0]) / 2, (b[3] - b[1]) / 2])
        face = float(np.dot(c - E, u)) - float(np.dot(np.abs(u), half))          # distance from E to the near face
        return done(E + u * face, "column", "at column face (nothing to meet inside the column)")
    # free so far: what lies ahead?
    gap = None
    for d in np.arange(STEP, LOOK, STEP):
        k, o = state(P + u * d)
        if k in ("perp", "collinear", "column"): gap = (d, k, o); break
    if gap:
        d, k, o = gap; name = o.tag if k != "column" else "a column"
        ow = o.w if k != "column" else w.w
        if d <= max(w.w, ow, 100.0):
            if k == "perp":
                X = axis_x(w, o)
                if X is not None: return done(X, "junction", "gap of %d mm to %s closed (under one wall thickness)" % (d, name))
            return done(P + u * d, "closed", "gap of %d mm to %s closed (under one wall thickness)" % (d, name))
        steps = [state(P + u * e)[0] for e in np.arange(STEP / 2, d, STEP)]
        share = sum(1 for x in steps if x == "ink") / max(1, len(steps))
        if share < 0.2:
            return done(P, "free", "free end, drawing shows %d mm of no wall before %s" % (d, name))
        return done(P, "unclear", "%d mm short of %s, drawing unclear in between (%d %% drawn)" % (d, name, round(share * 100)))
    return done(P, "free", "free end, nothing ahead within %d mm" % LOOK)


def fix_ends(walls, ink, columns, passes=3):
    """New end points for all walls + a report.  Each pass works all ends out together from the
    table of the pass before: a corner where both walls were short needs the second pass."""
    cur = walls; rep = []
    for _ in range(passes):
        new = {}; rep = []
        for w in cur:
            for i in (0, 1):
                Q, kind, note, _m = follow_end(w, i, cur, ink, columns)
                new[(id(w), i)] = Q; rep.append(dict(tag=w.tag, end=i, kind=kind, note=note))
        nxt = []; change = 0.0
        for w in cur:
            a, b = new[(id(w), 0)], new[(id(w), 1)]
            if float(np.dot(b - a, w.u)) < 50:            # would collapse: leave as it was, say so
                for r in rep:
                    if r["tag"] == w.tag: r["kind"], r["note"] = "unclear", "ends would cross: left as read (" + r["note"] + ")"
                a, b = w.a, w.b
            change = max(change, float(np.linalg.norm(a - w.a)), float(np.linalg.norm(b - w.b)))
            nxt.append(Wall(w.tag, w.type, w.w, a[0], a[1], b[0], b[1], w.door_only))
        cur = nxt
        if change < 0.5: break
    k = 0
    for w0, w1 in zip(walls, cur):
        for i in (0, 1):
            r = rep[k]; k += 1
            r["moved"] = round(float(np.dot(w1.end(i) - w0.end(i), w0.out(i)))); r["x"] = round(w1.end(i)[0], 1); r["y"] = round(w1.end(i)[1], 1)
    return cur, rep


def cover_mask(walls, ink, columns, tol, side=0.0):
    im = Image.new("L", (ink.wd, ink.h), 0); d = ImageDraw.Draw(im)
    for w in walls:
        h = w.w / 2 + tol + side; a = w.a - w.u * tol; b = w.b + w.u * tol
        d.polygon([ink.pix(*(a + w.n * h)), ink.pix(*(b + w.n * h)), ink.pix(*(b - w.n * h)), ink.pix(*(a - w.n * h))], fill=255)
    for c in columns:
        x0, y0 = ink.pix(c[0] - tol, c[3] + tol); x1, y1 = ink.pix(c[2] + tol, c[1] - tol)
        d.rectangle([x0, y0, x1, y1], fill=255)
    return np.asarray(im) > 127


def components(mask):
    """Connected patches of a yes/no picture (touching also by corners): (row0, row1, col0, col1, pixels).
    Run based, numpy only."""
    parent = []; box = []
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    prev = []
    for r in range(mask.shape[0]):
        row = mask[r]
        if not row.any():
            prev = []; continue
        d = np.diff(np.concatenate(([0], row.view(np.int8), [0])))
        starts = np.flatnonzero(d == 1); ends = np.flatnonzero(d == -1)
        cur = []; j = 0
        for a, b in zip(starts.tolist(), ends.tolist()):
            k = len(parent); parent.append(k); box.append([r, r + 1, a, b, b - a])
            while j < len(prev) and prev[j][1] < a: j += 1
            m = j
            while m < len(prev) and prev[m][0] <= b:
                ra, rb = find(prev[m][2]), find(k)
                if ra != rb: parent[rb] = ra
                m += 1
            cur.append((a, b, k))
        prev = cur
    out = {}
    for k, b in enumerate(box):
        o = out.setdefault(find(k), [b[0], b[1], b[2], b[3], 0])
        o[0] = min(o[0], b[0]); o[1] = max(o[1], b[1]); o[2] = min(o[2], b[2]); o[3] = max(o[3], b[3]); o[4] += b[4]
    return [tuple(v) for v in out.values()]


def coverage(walls, ink, columns, tol=40.0, min_len=200.0, side=120.0):
    cov = cover_mask(walls, ink, columns, tol)
    # a gap is a LENGTH of drawn wall with no model wall: a wall drawn thicker than modelled is
    # not a gap (it is listed under thickness), so strips beside a model wall do not count
    un = ink.m & ~cover_mask(walls, ink, columns, tol, side)
    gaps = []
    for (r0, r1, c0, c1, npx) in components(un):
        hh = (r1 - r0) * ink.px; ww = (c1 - c0) * ink.px; area = npx * ink.px ** 2
        if max(hh, ww) < min_len or area < 40.0 * min_len: continue
        gaps.append(dict(x=round(ink.x0 + (c0 + c1) / 2 * ink.px), y=round(ink.y1 - (r0 + r1) / 2 * ink.px),
                         length=round(max(hh, ww)), thick=round(min(hh, ww)),
                         dir="H" if ww >= hh else "V", area_m2=round(area / 1e6, 3),
                         x0=round(ink.x0 + c0 * ink.px), x1=round(ink.x0 + c1 * ink.px),
                         y0=round(ink.y1 - r1 * ink.px), y1=round(ink.y1 - r0 * ink.px)))
    gaps.sort(key=lambda g: -g["length"])
    # the reverse: walls with little drawing under them
    bare = []
    for w in walls:
        if w.door_only or w.L < 2 * STEP: continue
        pts = [w.a + w.u * s for s in np.arange(STEP / 2, w.L, STEP)]
        share = sum(1 for p in pts if ink.present(p, w.n, w.w)) / len(pts)
        if share < 0.6: bare.append((w.tag, round(share * 100), round(w.L)))
    thick = []
    for w in walls:
        if w.door_only: continue
        t = drawn_thickness(ink, w)
        if t and (abs(t[0] - w.w) > max(50.0, 0.25 * w.w) or abs(t[1]) > 50): thick.append((w.tag, round(w.w), round(t[0]), round(t[1])))
    tot = int(ink.m.sum())
    return dict(ink_m2=round(tot * ink.px ** 2 / 1e6, 1), covered=round(100.0 * (1 - un.sum() / max(1, tot)), 2),
                area_covered=round(100.0 * (1 - (ink.m & ~cov).sum() / max(1, tot)), 2),
                gaps=gaps, gap_len_m=round(sum(g["length"] for g in gaps) / 1000, 1), bare=bare, thick=thick, un=un, cov=cov)


def corners(walls, tol=5.0):
    """Geometry audit: what every end touches, and what is wrong at it."""
    out = []
    for w in walls:
        for i in (0, 1):
            E = w.end(i); u = w.out(i); kind = "free"; other = ""
            for t in walls:
                if t is w: continue
                ang = angle_between(w.u, t.u)
                if ang > 30:
                    X = axis_x(w, t)
                    if X is None or not t.inside(X, grow_l=w.w / 2 + tol): continue
                    d = float(np.dot(E - X, u))          # + : end is past the centre line
                    if abs(d) <= tol: kind, other = "joined", t.tag; break
                    if t.inside(E, grow_w=tol, grow_l=tol) or 0 < d <= t.w / 2 + w.w:
                        kind, other = ("past centre line by %d" % d if d > 0 else "short of centre line by %d" % -d), t.tag
                    elif -(t.w / 2 + 2 * w.w) <= d < 0 and kind == "free":
                        kind, other = "gap of %d to face" % (-d - t.w / 2), t.tag
                elif ang < 5 and abs(t.across(E)) < (w.w + t.w) / 2:
                    de = min(float(np.linalg.norm(E - t.a)), float(np.linalg.norm(E - t.b)))
                    if de <= tol and kind == "free": kind, other = "joined end to end", t.tag
                    elif t.inside(E + (-u) * 1.0, grow_l=-tol) and t.inside(E, grow_l=-tol) and kind == "free":
                        kind, other = "overlaps parallel wall", t.tag
            out.append(dict(tag=w.tag, end=i, x=round(E[0], 1), y=round(E[1], 1), state=kind, other=other))
    return out


def overlaps(walls, tol=10.0):
    """Pairs of walls on one line that lie over each other for more than tol."""
    out = []
    for i, w in enumerate(walls):
        for t in walls[i + 1:]:
            if angle_between(w.u, t.u) > 5 or abs(w.across(t.a)) >= (w.w + t.w) / 2 - 1: continue
            a, b = sorted((w.along(t.a), w.along(t.b)))
            o = min(b, w.L) - max(a, 0.0)
            if o > tol: out.append((w.tag, t.tag, round(o)))
    return out


def corner_counts(rows):
    c = {"joined": 0, "free": 0, "bad": 0}
    for r in rows:
        if r["state"].startswith("joined"): c["joined"] += 1
        elif r["state"] == "free": c["free"] += 1
        else: c["bad"] += 1
    return c


def picture(path, ink, res, walls, scale=0.5):
    rgb = np.full((ink.h, ink.wd, 3), 255, np.uint8)
    rgb[ink.m] = (170, 225, 195)
    rgb[res["cov"] & ~ink.m] = (225, 225, 240)
    rgb[res["un"]] = (230, 0, 0)
    im = Image.fromarray(rgb); d = ImageDraw.Draw(im)
    for w in walls: d.line([ink.pix(*w.a), ink.pix(*w.b)], fill=(30, 60, 200), width=1)
    for g in res["gaps"]:
        x0, y0 = ink.pix(g["x0"] - 150, g["y1"] + 150); x1, y1 = ink.pix(g["x1"] + 150, g["y0"] - 150)
        d.rectangle([x0, y0, x1, y1], outline=(230, 0, 0), width=3)
    im.resize((int(ink.wd * scale), int(ink.h * scale))).save(path)


def crop_picture(path, ink, before, after, cx, cy, half=2500.0, columns=()):
    """Close-up for looking at one place: drawing grey, table before red, after blue."""
    x0, y0 = ink.pix(cx - half, cy + half); x1, y1 = ink.pix(cx + half, cy - half)
    x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(ink.wd, x1)), int(min(ink.h, y1))
    k = max(1, int(900 / max(1, x1 - x0)))
    rgb = np.full((y1 - y0, x1 - x0, 3), 255, np.uint8); rgb[ink.m[y0:y1, x0:x1]] = (200, 200, 200)
    im = Image.fromarray(rgb).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST); d = ImageDraw.Draw(im)
    def P(p): q = ink.pix(*p); return ((q[0] - x0) * k, (q[1] - y0) * k)
    for b in columns: d.rectangle([P((b[0], b[3])), P((b[2], b[1]))], outline=(0, 160, 0), width=2)
    for ws, col, off in ((before, (230, 0, 0), 0), (after, (0, 60, 230), 0)):
        for w in ws or []:
            if abs(w.a[0] - cx) > 3 * half and abs(w.b[0] - cx) > 3 * half: continue
            h = w.w / 2
            d.line([P(w.a + w.n * h), P(w.b + w.n * h), P(w.b - w.n * h), P(w.a - w.n * h), P(w.a + w.n * h)], fill=col, width=2 if off == 0 else 1)
            if ws is after: d.line([P(w.a), P(w.b)], fill=col, width=1)
    im.save(path)


def write_dicts(path, rows, keys):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)


def load(n):
    walls = read_walls(n.walls); ink = Ink.load(n.ink, n.geo); cols = read_boxes(n.columns)
    ink.add_openings(read_openings(n.openings))
    return walls, ink, cols


def cmd_coverage(n):
    walls, ink, cols = load(n)
    r = coverage(walls, ink, cols, n.tol, n.min_len)
    print("drawn wall %.1f m2, covered by model walls %.2f %%" % (r["ink_m2"], r["covered"]))
    print("gaps (drawn wall, no model wall, %d mm or longer): %d, together %.1f m" % (n.min_len, len(r["gaps"]), r["gap_len_m"]))
    for g in r["gaps"][:15]: print("   %5d mm %s at x %d y %d" % (g["length"], g["dir"], g["x"], g["y"]))
    print("walls drawn thicker/thinner than modelled, or off centre: %d (drawn wall area covered %.2f %%)" % (len(r["thick"]), r["area_covered"]))
    for t in r["thick"][:15]: print("   %s: model %d, drawn about %d, middle off by %d" % t)
    print("walls with little drawing under them: %d" % len(r["bare"]))
    for b in r["bare"][:15]: print("   %s: %d %% drawn, %d mm long" % b)
    if n.out: write_dicts(n.out, r["gaps"], ["x", "y", "length", "thick", "dir", "area_m2", "x0", "y0", "x1", "y1"])
    if n.picture: picture(n.picture, ink, r, walls)


def cmd_ends(n):
    walls, ink, cols = load(n)
    fixed, rep = fix_ends(walls, ink, cols)
    kinds = {}
    for r in rep: kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    moved = [r for r in rep if abs(r["moved"]) >= 1]
    print("%d ends: %s" % (len(rep), ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
    print("moved %d ends (largest %d mm); unclear, to look at: %d" % (len(moved), max([abs(r["moved"]) for r in rep] + [0]), kinds.get("unclear", 0)))
    b, a = corner_counts(corners(walls)), corner_counts(corners(fixed))
    print("corner audit before: %s   after: %s" % (b, a))
    print("walls lying over each other on one line: before %d, after %d" % (len(overlaps(walls)), len(overlaps(fixed))))
    if n.out: write_walls(n.out, fixed)
    if n.report: write_dicts(n.report, rep, ["tag", "end", "kind", "moved", "x", "y", "note"])


def cmd_corners(n):
    rows = corners(read_walls(n.walls)); c = corner_counts(rows)
    print("ends: joined %d, free %d, wrong %d" % (c["joined"], c["free"], c["bad"]))
    ov = overlaps(read_walls(n.walls)); print("walls lying over each other on one line: %d" % len(ov))
    for o in ov[:15]: print("   %s and %s: %d mm" % o)
    for r in [r for r in rows if not r["state"].startswith("joined") and r["state"] != "free"][:25]:
        print("   %s end %d: %s (%s)" % (r["tag"], r["end"], r["state"], r["other"]))
    if n.out: write_dicts(n.out, rows, ["tag", "end", "x", "y", "state", "other"])


def selftest():
    # the "drawing": a 10 x 6 m room of 150 walls, one 100 partition, one stub that really stops short
    true = [Wall("N", "", 150, 0, 6000, 10000, 6000), Wall("S", "", 150, 0, 0, 10000, 0),
            Wall("W", "", 150, 0, 0, 0, 6000), Wall("E", "", 150, 10000, 0, 10000, 6000),
            Wall("P", "", 100, 4000, 0, 4000, 6000), Wall("STUB", "", 100, 7000, 6000, 7000, 3500),
            Wall("MISSING", "", 100, 4000, 2500, 7000, 2500)]
    px = 12.5; geo = dict(x0=-1000.0, y1=7000.0, px=px)
    im = Image.new("L", (960, 640), 0); d = ImageDraw.Draw(im); ink = Ink(im, geo)
    for w in true:
        h = w.w / 2; e = h if len(w.tag) == 1 else 0.0          # room walls fill their corners
        a = w.a - w.u * e; b = w.b + w.u * e
        d.polygon([ink.pix(*(a + w.n * h)), ink.pix(*(b + w.n * h)), ink.pix(*(b - w.n * h)), ink.pix(*(a - w.n * h))], fill=255)
    ink = Ink(im, geo)
    # the "reading": faults planted
    read = [Wall("N", "", 150, 300, 6000, 10075, 6000),      # short of the west corner by 300, past the east one by 75
            Wall("S", "", 150, 0, 0, 10000, 0),
            Wall("W", "", 150, 0, -75, 0, 5925),            # past the south corner, stops at the face of N
            Wall("E", "", 150, 10000, 0, 10000, 6000),
            Wall("P", "", 100, 4000, 75, 4000, 5200),       # stops at the face of S, 725 short of N (drawn through)
            Wall("STUB", "", 100, 7000, 6000, 7000, 3500)]  # really stops 3.4 m above S: must stay
    r0 = coverage(read, ink, [], 40, 200)
    assert any(g["length"] >= 2800 and g["dir"] == "H" for g in r0["gaps"]), r0["gaps"]        # the missing wall is found
    fixed, rep = fix_ends(read, ink, [])
    F = {w.tag: w for w in fixed}
    def at(p, x, y): return abs(p[0] - x) < 1 and abs(p[1] - y) < 1
    assert at(F["N"].a, 0, 6000) and at(F["N"].b, 10000, 6000), F["N"].row()
    assert at(F["W"].a, 0, 0) and at(F["W"].b, 0, 6000), F["W"].row()
    assert at(F["P"].a, 4000, 0) and at(F["P"].b, 4000, 6000), F["P"].row()
    assert at(F["STUB"].b, 7000, 3500), F["STUB"].row()                                        # a real free end is not extended
    stub = [r for r in rep if r["tag"] == "STUB" and r["end"] == 1][0]
    assert stub["kind"] == "free", stub
    assert corner_counts(corners(read))["bad"] >= 4 and corner_counts(corners(fixed))["bad"] == 0, (corners(fixed))
    r1 = coverage(fixed, ink, [], 40, 200)
    assert r1["covered"] > r0["covered"] and len(r1["gaps"]) == 1, (r0["covered"], r1["covered"], r1["gaps"])
    assert not overlaps(fixed), overlaps(fixed)
    # two walls on one line, both read short of each other across a drawn stretch: one takes it
    two = [Wall("S1", "", 150, 0, 0, 4500, 0), Wall("S2", "", 150, 5200, 0, 10000, 0), Wall("W", "", 150, 0, 0, 0, 6000), Wall("E", "", 150, 10000, 0, 10000, 6000)]
    f2, _ = fix_ends(two, ink, [])
    assert not overlaps(f2) and abs(f2[1].a[0] - f2[0].b[0]) < 1, [w.row() for w in f2[:2]]
    # an exact table is left alone
    exact = [w for w in true if w.tag != "MISSING"]
    same, rep2 = fix_ends(exact, ink, [])
    assert max(abs(r["moved"]) for r in rep2) < 1, [r for r in rep2 if abs(r["moved"]) >= 1]
    print("selftest OK: missing wall found, 6 ends repaired by the drawing, real free end kept, exact table unchanged")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("coverage", "ends"):
        p = sub.add_parser(name); p.add_argument("walls"); p.add_argument("--ink", required=True); p.add_argument("--geo", required=True)
        p.add_argument("--columns"); p.add_argument("--openings"); p.add_argument("--out")
        if name == "coverage":
            p.add_argument("--tol", type=float, default=40.0); p.add_argument("--min-len", type=float, default=200.0, dest="min_len"); p.add_argument("--picture")
        else:
            p.add_argument("--report")
    p = sub.add_parser("corners"); p.add_argument("walls"); p.add_argument("--out")
    n = ap.parse_args()
    if n.selftest: return selftest()
    if n.cmd == "coverage": return cmd_coverage(n)
    if n.cmd == "ends": return cmd_ends(n)
    if n.cmd == "corners": return cmd_corners(n)
    ap.print_help()


if __name__ == "__main__":
    sys.exit(main())
