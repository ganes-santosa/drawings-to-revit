#!/usr/bin/env python3
"""Find wall candidates on a SCANNED plan: thick strokes that run along the page axes.

A scan has no line widths and no layers.  What is left to tell a wall from a tile joint, a dimension
line or a door swing is THICKNESS: a wall is drawn as a band (two faces, often hatched between), the
rest as hair lines.  This tool keeps the bands, turns them into centre lines, and draws them over the
scan.  It proposes; a person confirms on the overlay (references/walls-from-scans.md).

  raster_walls.py find FILE.pdf PAGE --box L T R B [--cal cal.json] [--min-thick 60 --max-thick 450]
                  [--min-len 400] [--close 3] [--out DIR] [--mm-per-px N]
      --box        part of the page to read, as fractions 0..1 (left top right bottom): ONE plan view
      --cal        calibration from raster_grid.py fit: output in plan mm.  Without it give --mm-per-px
                   (scale x 25.4 / dpi) and the output stays in page pixels
      --min-thick  thinnest band kept, mm (default 60).  Hair lines are 1-2 px; a band needs >= 3 px,
                   so the tool raises this to 3 px when the scan is too coarse and says so
      --max-thick  thickest band kept, mm (default 450): above it is a column, a slab cut or a fill
      --min-len    shortest wall kept, mm (default 400)
      --close      pixels of gap closed inside a band (hatch between the two faces), default 3
      Writes DIR/walls-pN.csv (id, dir, x0, y0, x1, y1, thick, length; mm when calibrated),
      DIR/walls-pN.png (overlay: red = wall centre lines with ids, blue = band outline).
  raster_walls.py anchor walls.csv [--x-chain "550,2000,155,..."] [--y-chain "..."] [--tol 2] [--out anchored.csv]
      Tie the found walls to a WRITTEN dimension chain (the increments, in order, as read from the sheet;
      repeat the option for a second chain along the same side: both must add up to the same total).
      The tool finds the scale and start that put the most wall faces / centre lines on chain ticks, then
      labels each wall across that axis: EXPLICIT (which tick, and whether the tick is a face or the
      centre) or MEASURED.  Pixels choose the tick; the tick gives the number.
  raster_walls.py score walls.csv truth.csv [--tol 150]
      Compare with a hand-made list (same columns): found / missed / extra, and the offset of the found.

Limits: only walls along the page axes (an angled wing: not built); thickness from pixels is a hint
for the type class, never the type; doors are gaps in the band and are NOT read here; a band can be a
kerb, a counter or a ceiling drop: the overlay is checked by eye.  `--selftest` draws a plan and checks.
"""
import argparse, csv, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def boxsum(np, a, kh, kw):
    """Sum of a over a kh x kw window centred on each pixel (zero outside)."""
    p = np.pad(a.astype(np.int32), ((kh // 2 + 1, kh - kh // 2), (kw // 2 + 1, kw - kw // 2)))
    c = p.cumsum(0).cumsum(1)
    return c[kh:, kw:] - c[:-kh, kw:] - c[kh:, :-kw] + c[:-kh, :-kw]


def erode(np, a, kh, kw):
    return (boxsum(np, a, kh, kw)[:a.shape[0], :a.shape[1]] == kh * kw)


def dilate(np, a, kh, kw):
    return (boxsum(np, a, kh, kw)[:a.shape[0], :a.shape[1]] > 0)


def runs(np, row):
    """Start/end (exclusive) of the True runs of a 1-D bool array."""
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
    return np.where(d == 1)[0], np.where(d == -1)[0]


def bands(np, mask, min_len, min_th, max_th, bridge=0):
    """Horizontal bands of a bool picture -> [(x0, x1, y0, y1)] in pixels (y1, x1 exclusive).
    bridge = longest gap along the band that is ignored when measuring a run (a crossing hair line
    such as a grid line can cut a band whose two faces did not close there)."""
    H, W = mask.shape
    src = mask
    if bridge:
        src = erode(np, dilate(np, mask, 1, bridge + 1), 1, bridge + 1) | mask
    # pixels that sit in a horizontal run of at least min_len
    long_ = dilate(np, erode(np, src, 1, min_len), 1, min_len) & src
    rows = np.where(long_.any(1))[0]
    items, parent = [], []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    prev = []
    last_y = -2
    for y in rows:
        s, e = runs(np, long_[y])
        cur = []
        for a, b in zip(s, e):
            if b - a < min_len:
                continue
            idx = len(items)
            items.append((int(a), int(b), int(y)))
            parent.append(idx)
            cur.append(idx)
            if y == last_y + 1:
                for j in prev:
                    pa, pb, _ = items[j]
                    if min(b, pb) - max(a, pa) > 0:
                        ra, rb = find(idx), find(j)
                        if ra != rb:
                            parent[ra] = rb
        prev, last_y = cur, y
    groups = {}
    for i, (a, b, y) in enumerate(items):
        groups.setdefault(find(i), []).append((a, b, y))
    out = []
    for g in groups.values():
        # a column or a filled area on the wall line joins the group and makes it look thick: keep the
        # rows that run (nearly) the whole length, the others are attachments
        per = {}
        for a, b, y in g:
            per[y] = per.get(y, 0) + (b - a)
        longest = max(per.values())
        core = sorted(y for y, n in per.items() if n >= 0.6 * longest)
        blocks, start = [], core[0]
        for p, q in zip(core, core[1:] + [None]):
            if q is None or q != p + 1:
                blocks.append((start, p)); start = q
        for ya, yb in blocks:
            th = yb - ya + 1
            if not (min_th <= th <= max_th):
                continue
            cover = np.zeros(W, np.int32)
            for a, b, y in g:
                if ya <= y <= yb:
                    cover[a:b] += 1
            s, e = runs(np, cover >= max(1, th // 3))
            for a, b in zip(s, e):
                if b - a >= max(min_len, 2 * th):
                    out.append((int(a), int(b), int(ya), int(yb) + 1))
    return out


def _longest(np, row):
    """Longest unbroken run of ink in one pixel row."""
    s, e = runs(np, row)
    return int((e - s).max()) if len(s) else 0


def faces(np, ink, x0, x1, y0, y1, tmin, tmax, face=0.55, fill=0.12):
    """Tighten a band to its two FACES on the un-closed ink: closing glues a tile joint, a column or a
    text line to a wall.  A wall has ONE solid line on each side and ink (hatch or fill) all the way
    between.  Text has dense rows but broken into letters; a neighbouring hair line is separated by
    empty rows; a column on the wall line covers only part of the length.  -> (y0, y1) or None."""
    m = 3
    a, b = max(0, y0 - m), min(ink.shape[0], y1 + m)
    sub = ink[a:b, x0:x1]
    d = sub.mean(1)
    L = x1 - x0
    # a face row: dense, and one line (a scanned line wobbles between two pixel rows, so look at pairs)
    is_face = []
    for i in range(len(d)):
        pair = sub[i] | sub[min(i + 1, len(d) - 1)]
        is_face.append(max(d[i], pair.mean() * 0.9) >= face and _longest(np, pair) >= 0.5 * L)
    cand = [i for i, f in enumerate(is_face) if f]
    best = None
    for i in cand:
        for j in cand:
            th = j - i + 1
            if th < tmin - 1 or th > tmax or d[i:j + 1].min() < fill:
                continue
            cost = abs(i - (y0 - a)) + abs(j - (y1 - 1 - a))
            if best is None or cost < best[0]:
                best = (cost, a + i, a + j + 1)
    return best and best[1:]


def find_walls(im, mm_per_px, min_thick=60.0, max_thick=450.0, min_len=400.0, close=3):
    """im = PIL picture of ONE plan view.  -> (walls, wallmask, notes); walls in pixels of im:
    dict(dir 'H'|'V', x0, y0, x1, y1 centre line, thick)."""
    import numpy as np
    g = np.asarray(im.convert("L"), dtype=np.int16)
    paper = int(np.median(g))
    ink = g < paper - 45
    notes = []
    tmin = max(3, int(round(min_thick / mm_per_px)))
    if tmin * mm_per_px > min_thick * 1.4:
        notes.append(f"scan too coarse for {min_thick:g} mm bands: thinnest band kept is {tmin} px = {tmin * mm_per_px:.0f} mm")
    tmax = max(tmin + 1, int(round(max_thick / mm_per_px)))
    lmin = max(3 * tmin, int(round(min_len / mm_per_px)))
    # close the hatch between the two faces, then drop everything thinner than a wall
    k = 2 * close + 1
    closed = erode(np, dilate(np, ink, k, k), k, k) if close else ink
    thick = dilate(np, erode(np, closed, tmin, tmin), tmin, tmin) & closed
    walls = []
    gap = 2 * tmin
    for x0, x1, y0, y1 in bands(np, thick, lmin, tmin, tmax, gap):
        r = faces(np, ink, x0, x1, y0, y1, tmin, tmax)
        if r:
            walls.append({"dir": "H", "x0": x0, "y0": (r[0] + r[1]) / 2.0, "x1": x1, "y1": (r[0] + r[1]) / 2.0, "thick": r[1] - r[0]})
    for y0, y1, x0, x1 in bands(np, thick.T, lmin, tmin, tmax, gap):
        r = faces(np, ink.T, y0, y1, x0, x1, tmin, tmax)
        if r:
            walls.append({"dir": "V", "x0": (r[0] + r[1]) / 2.0, "y0": y0, "x1": (r[0] + r[1]) / 2.0, "y1": y1, "thick": r[1] - r[0]})
    walls.sort(key=lambda w: (w["dir"], round(w["y0"] / 20), w["x0"]))
    return walls, thick, notes


def cmd_find(n):
    import pdfio
    from raster_grid import scan_dpi
    pg = pdfio.Page(n.pdf, n.page)
    dpi = scan_dpi(pg)
    if dpi is None:
        print("NOTE: not a full-page scan; on a vector page read the walls from the linework instead.")
        dpi = 200.0
    dpi = min(float(dpi), 300.0)
    k = dpi / 72.0
    im = pg.render(round(dpi))
    L, T, R, B = n.box
    ox, oy = int(L * im.width), int(T * im.height)
    view = im.crop((ox, oy, int(R * im.width), int(B * im.height)))
    cal = None
    if n.cal:
        from pdf_calibrate import calib
        cal = calib(n.cal, n.page)
        mmx, mmy = cal.mm_per_pt()
        mm_per_px = (mmx + mmy) / 2 / k
    elif n.mm_per_px:
        mm_per_px = n.mm_per_px
    else:
        raise SystemExit("give --cal cal.json (raster_grid.py fit) or --mm-per-px (scale x 25.4 / dpi)")
    walls, mask, notes = find_walls(view, mm_per_px, n.min_thick, n.max_thick, n.min_len, n.close)
    os.makedirs(n.out, exist_ok=True)
    rows = []
    for i, w in enumerate(walls):
        if cal:
            x0, y0 = cal.to_mm((w["x0"] + ox) / k, (w["y0"] + oy) / k)
            x1, y1 = cal.to_mm((w["x1"] + ox) / k, (w["y1"] + oy) / k)
            unit = "mm"
        else:
            x0, y0, x1, y1, unit = w["x0"] + ox, w["y0"] + oy, w["x1"] + ox, w["y1"] + oy, "px"
        length = abs(x1 - x0) + abs(y1 - y0)
        c = (w["y0"] + oy) if w["dir"] == "H" else (w["x0"] + ox)                      # page pixels, across the wall
        rows.append({"id": i, "dir": w["dir"], "x0": round(x0), "y0": round(y0), "x1": round(x1), "y1": round(y1),
                     "thick_mm": round(w["thick"] * mm_per_px), "length": round(length), "unit": unit,
                     "face_lo_px": round(c - w["thick"] / 2.0, 1), "face_hi_px": round(c + w["thick"] / 2.0, 1), "mm_per_px": round(mm_per_px, 3),
                     "position_source": f"MEASURED from pixels, +/- {2 * mm_per_px:.0f} mm", "confidence": "LOW CONFIDENCE"})
    p_csv = os.path.join(n.out, f"walls-p{n.page}.csv")
    with open(p_csv, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["id"])
        wr.writeheader(); wr.writerows(rows)
    p_png = os.path.join(n.out, f"walls-p{n.page}.png")
    overlay(view, walls, mask).save(p_png)
    for s in notes:
        print("NOTE:", s)
    th = sorted(r["thick_mm"] for r in rows)
    print(f"{len(rows)} wall candidates ({sum(r['dir'] == 'H' for r in rows)} along x, {sum(r['dir'] == 'V' for r in rows)} along y); "
          f"one pixel = {mm_per_px:.0f} mm; band thickness {th[0] if th else 0}-{th[-1] if th else 0} mm (a hint for the type class, not the type)")
    print(f"wrote {p_csv}\n      {p_png}  (check every red line against the sheet; doors, angled and curved walls are not read)")
    return rows


def overlay(view, walls, mask):
    import numpy as np
    from PIL import Image, ImageDraw
    a = np.asarray(view.convert("RGB")).copy()
    a[mask] = (a[mask] * 0.5 + np.array([120, 160, 255]) * 0.5).astype(np.uint8)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    for i, w in enumerate(walls):
        d.line((w["x0"], w["y0"], w["x1"], w["y1"]), fill=(230, 0, 0), width=2)
        d.text(((w["x0"] + w["x1"]) / 2 + 3, (w["y0"] + w["y1"]) / 2 + 2), str(i), fill=(200, 0, 0))
    return im


def ticks_of(chains):
    """Chains of increments along one side -> sorted tick positions (mm), and the totals."""
    ticks, totals = set(), []
    for ch in chains:
        inc = [float(v) for v in ch.replace(";", ",").split(",") if v.strip()]
        t = 0.0
        ticks.add(0.0)
        for v in inc:
            t += v
            ticks.add(t)
        totals.append(t)
    return sorted(ticks), totals


def fit_chain(walls, ticks, mm_per_px, tol):
    """Scale (within 6% of nominal) and start that put the most wall lines on ticks.
    walls = [(lo, centre, hi)] in px.  -> (scale mm/px, origin px, matches)."""
    import numpy as np
    T = np.array(ticks)
    lines = np.array([v for w in walls for v in w])
    best = None
    for s in np.arange(mm_per_px * 0.94, mm_per_px * 1.06, mm_per_px * 0.001):
        for anchor in lines:                       # some wall line sits on the first tick
            for t0 in T[:3]:
                pos = anchor + (T - t0) / s
                dist = np.abs(lines[:, None] - pos[None, :]).min(1).reshape(-1, 3).min(1)
                hit = int((dist <= tol).sum())
                err = float(np.minimum(dist, tol).sum())
                if best is None or (hit, -err) > (best[0], -best[1]):
                    best = (hit, err, float(s), float(anchor - t0 / s))
    return best[2], best[3], best[0]


def cmd_anchor(n):
    import numpy as np
    rows = list(csv.DictReader(open(n.walls, newline="", encoding="utf-8-sig")))
    if not rows or "face_lo_px" not in rows[0]:
        raise SystemExit("need the csv written by `find` (face_lo_px, face_hi_px, mm_per_px)")
    mmpx = float(rows[0]["mm_per_px"])
    for axis, chains, d in (("x", n.x_chain, "V"), ("y", n.y_chain, "H")):
        if not chains:
            continue
        ticks, totals = ticks_of(chains)
        if max(totals) - min(totals) > 0.5:
            print(f"{axis}: CHAINS DO NOT ADD UP: totals {', '.join(f'{t:g}' for t in totals)}. A number is misread: fix it before anchoring.")
            return 1
        W = [r for r in rows if r["dir"] == d]
        tri = [(float(r["face_lo_px"]), (float(r["face_lo_px"]) + float(r["face_hi_px"])) / 2, float(r["face_hi_px"])) for r in W]
        s, org, _ = fit_chain(tri, ticks, mmpx, n.tol)
        T = np.array(ticks)
        pos = org + T / s
        hits = 0
        for r, (lo, c, hi) in zip(W, tri):
            cands = [(abs(v - pos).min(), int(abs(v - pos).argmin()), name, v) for v, name in ((c, "centre"), (lo, "face"), (hi, "face"))]
            dist, ti, name, v = min(cands, key=lambda t: (t[0] > n.tol, t[0]))
            if dist <= n.tol:
                hits += 1
                half = 0.0 if name == "centre" else (c - v) * s
                r[axis + "_mm"] = round(T[ti] + half)
                r["position_source"] = f"EXPLICIT: {name} on chain tick {T[ti]:g} (pixel misfit {dist * s:.0f} mm)" + ("" if name == "centre" else "; centre = tick + half the TYPE thickness, set at placement")
                r["confidence"] = "OK"
            else:
                r[axis + "_mm"] = round((c - org) * s)
                r["position_source"] = f"MEASURED from pixels, +/- {2 * s:.0f} mm (no chain tick within {n.tol:g} px)"
                r["confidence"] = "LOW CONFIDENCE"
        print(f"{axis}: {len(chains)} chain(s), total {totals[0]:g} mm, {len(ticks)} ticks; scale {s:.2f} mm/px (nominal {mmpx:.2f}, {100 * (s / mmpx - 1):+.1f}%); "
              f"{hits} of {len(W)} walls across {axis} sit on a tick -> EXPLICIT, {len(W) - hits} stay MEASURED")
    out = n.out or n.walls.replace(".csv", "-anchored.csv")
    keys = list(rows[0].keys()) + [k for k in ("x_mm", "y_mm") if any(k in r for r in rows) and k not in rows[0]]
    with open(out, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=keys, restval="")
        wr.writeheader(); wr.writerows(rows)
    print("wrote", out)
    return 0


def score(found, truth, tol):
    """Match each truth wall to a found wall of the same direction whose line is within tol and overlaps it."""
    def norm(r):
        x0, y0, x1, y1 = (float(r[k]) for k in ("x0", "y0", "x1", "y1"))
        return (r["dir"], min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    F, T = [norm(r) for r in found], [norm(r) for r in truth]
    used, hits, offs, missed = set(), 0, [], []
    for ti, t in enumerate(T):
        best = None
        for fi, f in enumerate(F):
            if f[0] != t[0] or fi in used:
                continue
            if t[0] == "H":
                off, ov, ln = abs(f[2] - t[2]), min(f[3], t[3]) - max(f[1], t[1]), t[3] - t[1]
            else:
                off, ov, ln = abs(f[1] - t[1]), min(f[4], t[4]) - max(f[2], t[2]), t[4] - t[2]
            if off <= tol and ov >= 0.5 * ln and (best is None or off < best[0]):
                best = (off, fi)
        if best:
            used.add(best[1]); hits += 1; offs.append(best[0])
        else:
            missed.append(ti)
    return hits, missed, [i for i in range(len(F)) if i not in used], offs


def cmd_score(n):
    rd = lambda p: list(csv.DictReader(open(p, newline="", encoding="utf-8-sig")))
    found, truth = rd(n.walls), rd(n.truth)
    hits, missed, extra, offs = score(found, truth, n.tol)
    print(f"truth {len(truth)}: found {hits} ({100 * hits / max(1, len(truth)):.0f}%), missed {len(missed)}; "
          f"extra candidates {len(extra)} of {len(found)}; offset of the found: median {sorted(offs)[len(offs) // 2] if offs else 0:.0f}, max {max(offs) if offs else 0:.0f}")
    if missed:
        print("  missed truth rows:", ", ".join(str(truth[i].get("id", i)) for i in missed))
    if extra:
        print("  extra found ids:", ", ".join(str(found[i].get("id", i)) for i in extra))


# ----------------------------------------------------------------------------- self-test
def make_plan(dpi=150, mm_per_px=17.0):
    """Scan-like toilet plan: hatched wall bands, a tile grid, dimension lines, text-like blobs, a column."""
    import numpy as np
    from PIL import Image, ImageDraw
    im = Image.new("L", (900, 700), 250)
    d = ImageDraw.Draw(im)
    for x in range(60, 860, 35):                                   # tile joints: hair lines
        d.line((x, 80, x, 640), fill=170, width=1)
    for y in range(80, 640, 35):
        d.line((60, y, 860, y), fill=170, width=1)

    def band(x0, y0, x1, y1):                                      # two faces + hatch
        d.rectangle((x0, y0, x1, y1), outline=70, width=1)
        if x1 - x0 > y1 - y0:
            for x in range(x0, x1, 4):
                d.line((x, y1, x + (y1 - y0), y0), fill=110, width=1)
        else:
            for y in range(y0, y1, 4):
                d.line((x0, y + (x1 - x0), x1, y), fill=110, width=1)
    truth = [("H", 100, 104, 800, 104, 8), ("H", 100, 604, 800, 604, 8), ("V", 104, 100, 104, 608, 8), ("V", 796, 100, 796, 608, 8),
             ("V", 400, 100, 400, 380, 6), ("H", 400, 377, 620, 377, 6), ("H", 104, 300, 260, 300, 6)]
    for dr, x0, y0, x1, y1, t in truth:
        if dr == "H":
            band(x0, int(y0 - t / 2), x1, int(y0 + t / 2))
        else:
            band(int(x0 - t / 2), y0, int(x0 + t / 2), y1)
    d.rectangle((640, 420, 690, 470), fill=120)                    # a column: thick but not long
    d.line((60, 40, 860, 40), fill=90, width=1)                    # a dimension line
    for x in (200, 500, 650):                                      # text-like blobs
        d.text((x, 200), "TOILET PRIA", fill=60)
    d.arc((300, 560, 380, 640), 180, 270, fill=90, width=1)        # a door swing
    a = np.asarray(im, dtype=np.int16) + np.random.default_rng(3).integers(-6, 7, (700, 900))
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8")).convert("RGB"), truth


def selftest():
    im, truth = make_plan()
    walls, mask, notes = find_walls(im, 17.0)
    F = [{"id": i, "dir": w["dir"], "x0": w["x0"], "y0": w["y0"], "x1": w["x1"], "y1": w["y1"]} for i, w in enumerate(walls)]
    T = [{"id": i, "dir": t[0], "x0": t[1], "y0": t[2], "x1": t[3], "y1": t[4]} for i, t in enumerate(truth)]
    hits, missed, extra, offs = score(F, T, 3)
    assert hits == 7 and not missed and not extra, (hits, missed, extra, walls)
    assert max(offs) <= 1.5, offs
    th = sorted(w["thick"] for w in walls)
    assert 5 <= th[0] and th[-1] <= 10, th
    # anchoring: verticals at x = 104, 400, 796 px; chain written as 5032 + 6732 mm (17 mm per px)
    tri = [(w["x0"] - w["thick"] / 2.0, w["x0"], w["x0"] + w["thick"] / 2.0) for w in walls if w["dir"] == "V"]
    ticks, totals = ticks_of(["5032,6732"])
    sc, org, hit = fit_chain(tri, ticks, 17.4, 2.0)                 # nominal scale 2.4% wrong, like a fitted print
    assert hit == 3 and abs(sc - 17.0) < 0.15, (hit, sc)
    assert ticks_of(["5032,6732", "5032,6000,700"])[1] == [11764.0, 11732.0]   # a misread shows as totals that differ
    # the same plan at a third of the resolution: the tool must say it is too coarse, not invent walls
    small = im.resize((300, 233))
    w2, _, notes2 = find_walls(small, 51.0)
    assert any("too coarse" in s for s in notes2), notes2
    print(f"selftest OK: 7 of 7 hatched wall bands found on a noisy plan, centre lines within {max(offs):.1f} px, "
          f"tile grid / dimension line / text / door swing / column ignored; 3 walls tied to a written chain with the scale "
          f"recovered ({sc:.2f} for 17.00 mm per px); at 51 mm per pixel the tool reports "
          f"'too coarse' ({len(w2)} candidates)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    f = sub.add_parser("find")
    f.add_argument("pdf"); f.add_argument("page", type=int)
    f.add_argument("--box", type=float, nargs=4, required=True)
    f.add_argument("--cal"); f.add_argument("--mm-per-px", type=float)
    f.add_argument("--min-thick", type=float, default=60.0); f.add_argument("--max-thick", type=float, default=450.0)
    f.add_argument("--min-len", type=float, default=400.0); f.add_argument("--close", type=int, default=3)
    f.add_argument("--out", default=".")
    a = sub.add_parser("anchor")
    a.add_argument("walls"); a.add_argument("--x-chain", action="append"); a.add_argument("--y-chain", action="append")
    a.add_argument("--tol", type=float, default=2.0); a.add_argument("--out")
    s = sub.add_parser("score")
    s.add_argument("walls"); s.add_argument("truth"); s.add_argument("--tol", type=float, default=150.0)
    n = ap.parse_args()
    if n.selftest:
        return selftest()
    if n.cmd == "find":
        cmd_find(n)
    elif n.cmd == "anchor":
        sys.exit(cmd_anchor(n))
    elif n.cmd == "score":
        cmd_score(n)
    else:
        ap.error("use: find | anchor | score | --selftest")


if __name__ == "__main__":
    main()
