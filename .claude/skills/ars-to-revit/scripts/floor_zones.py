#!/usr/bin/env python3
"""Floor zoning for the coverage-first floor workflow (ars-to-revit floors.md F1, F4, F5, F6).

Revit does the polygon work (scripts/revit/floor_remainder.cs writes the uncovered REGIONS of a level);
this script decides where regions are split and which finish each zone gets, and writes the build file.
Pure Python + numpy + Pillow, PDF through pdfio.py (pdfplumber or PyMuPDF).  No scipy, no shapely.

  tags    PDF PAGE --cal cal.json [--max-h PT] [--box X0 Y0 X1 Y1] [--old-tags old.txt] --out tags.txt
            legend numbers on the floor pattern plan (1-2 digit words, small glyphs), in plan mm;
            --hist lists glyph heights (grid bubbles and legend are bigger); --old-tags diffs two revisions
  regions REGIONS --off OFFX OFFY [--tags tags.txt]           list regions, area, tags inside
  blades  --walls walls.txt --regions REGIONS --off X Y --out b0.txt     wall-end blades (ray along the wall axis)
  hatch   PDF PAGE --cal cal.json --regions REGIONS --off X Y [--tags t] --out bh.txt [--mask mask.npz]
            45-degree hatch mask; boundary runs inside ONE region with different hatch class either side
  fix     --blades b0.txt bh.txt [--manual m.txt] [--kill k.txt] --walls walls.txt --regions REGIONS --off X Y --out blades.txt
            extend both ends until they leave the region (+60 mm), snap onto a parallel wall face within 150 mm
  label   --regions REGIONS --off X Y --tags tags.txt --blades blades.txt --config cfg.json
            [--mask mask.npz] [--over over.txt] [--build build.txt]
            one finish per zone with its BASIS (tag / sunk slab / neighbour / hatch / default / position), m2 per basis
  leak    --regions REGIONS --off X Y --tags tags.txt [--cell 20]
            a region that still holds two different numbers: where the slot is (erosion until the tags separate)
  coverage REGIONS --off X Y [--accepted accepted.txt]
            the F7 gate row from an AUDIT run of floor_remainder.cs (SKIP "", no blades); exit 1 while regions >= 1 m2 remain

Files (plan mm unless said):  tags `n x y` · blades / manual / kill `x0 y0 x1 y1` · over `x y finish` (keyed by POINT,
never by region index: indices change on every run) · walls `id|x0|y0|x1|y1|width|curtain 0/1|mark` (floor_walls_export.cs)
· REGIONS = output of floor_remainder.cs: `R|slabId|slabTop mm|area m2`, `LOOP`, `L x0 y0 x1 y1` / `A x0 y0 xm ym x1 y1`
in internal FEET (round-trip exact); --off = the project's conversion (plan mm = ft*304.8 + OFF).
Config (one per level): see CONFIG_EXAMPLE below (`--selftest` runs on a synthetic level).

Rule this implements: the STR slab decides COVERAGE; tags decide the FINISH; hatching may place a boundary, it may
not name a finish (RSUD user rule).  Numbers (4.2 m ray, 150 / 60 / 30 mm, 0.3 m2) are [EXPERIMENTAL RSUD-ARS 2026-12-02].
"""
import argparse, collections, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
F = 304.8
CONFIG_EXAMPLE = {
    "mark_prefix": "AR-FL-L01-S", "sheet": "AR.2201 (addendum)", "ffl": 0, "min_area": 0.3,
    "finishes": {"1": {"name": "HOMOGENOUS TILE 60x60", "type": "LANTAI Homogeneous Tile 60x60 Polished - Tebal {t}"},
                 "5": {"name": "VINYL", "type": "LANTAI Vinyl - Tebal {t}"}},
    "default": 1, "hatch_finish": 5, "sunk": {"below": -90, "hatched": 5, "plain": 1},
}


# ----------------------------------------------------------------------------- geometry
def arc_pts(p, m, q, n=16):
    ax, ay = p; bx, by = m; cx, cy = q
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return [p, q]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0 = math.atan2(ay - uy, ax - ux); am = math.atan2(by - uy, bx - ux); a1 = math.atan2(cy - uy, cx - ux)
    up = lambda a, b: b + 2 * math.pi * math.ceil((a - b) / (2 * math.pi)) if b < a else b
    e1, em = up(a0, a1), up(a0, am)
    if em > e1:                                   # the arc runs the other way round
        e1 = a1
        while e1 > a0:
            e1 -= 2 * math.pi
    return [(ux + r * math.cos(a0 + (e1 - a0) * i / n), uy + r * math.sin(a0 + (e1 - a0) * i / n)) for i in range(n + 1)]


def read_regions(path, off):
    mm = lambda x, y: (x * F + off[0], y * F + off[1])
    regs, cur = [], None
    for l in open(path, encoding="utf-8"):
        t = l.split()
        if l.startswith("R|"):
            p = l.strip().split("|")
            cur = {"slab": p[1], "zt": float(p[2]), "area": float(p[3]), "loops": [], "raw": []}; regs.append(cur)
        elif l.startswith("LOOP") and cur:
            cur["loops"].append([]); cur["raw"].append([])
        elif t and t[0] == "L" and cur:
            v = list(map(float, t[1:])); cur["loops"][-1].append(mm(v[0], v[1])); cur["raw"][-1].append(("L", v))
        elif t and t[0] == "A" and cur:
            v = list(map(float, t[1:]))
            cur["loops"][-1] += arc_pts(mm(v[0], v[1]), mm(v[2], v[3]), mm(v[4], v[5]))[:-1]; cur["raw"][-1].append(("A", v))
    for r in regs:
        xs = [p[0] for lp in r["loops"] for p in lp]; ys = [p[1] for lp in r["loops"] for p in lp]
        r["bb"] = (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)
        r["cen"] = ((r["bb"][0] + r["bb"][2]) / 2, (r["bb"][1] + r["bb"][3]) / 2)
    return regs


def inside(pt, r):
    x, y = pt; bb = r["bb"]
    if x < bb[0] or x > bb[2] or y < bb[1] or y > bb[3]:
        return False
    c = False
    for poly in r["loops"]:
        for i in range(len(poly)):
            x0, y0 = poly[i - 1]; x1, y1 = poly[i]
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                c = not c
    return c


def seg_dist(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; L2 = vx * vx + vy * vy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L2))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def region_dist(pt, r):
    return min(seg_dist(pt, lp[i - 1], lp[i]) for lp in r["loops"] for i in range(len(lp)))


def read_rows(path, n):
    out = []
    if path and os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            t = l.split("#")[0].split()
            if len(t) >= n:
                out.append([float(v) for v in t[:n]])
    return out


def read_tags(path):
    return [(int(n), x, y) for n, x, y in read_rows(path, 3)]


def assign_tags(regs, tags, near=300.0):
    """Tag -> region by point-in-region; a tag printed on a wall line falls back to the nearest region within `near`."""
    for r in regs:
        r["tags"] = []
    loose = []
    for t in tags:
        hit = [r for r in regs if inside(t[1:], r)]
        if hit:
            hit[0]["tags"].append(t); continue
        cand = [(region_dist(t[1:], r), i) for i, r in enumerate(regs)
                if r["bb"][0] - near <= t[1] <= r["bb"][2] + near and r["bb"][1] - near <= t[2] <= r["bb"][3] + near]
        cand = [c for c in cand if c[0] <= near]
        if cand:
            regs[min(cand)[1]]["tags"].append(t)
        else:
            loose.append(t)
    return loose


def read_walls(path):
    W = []
    for l in open(path, encoding="utf-8"):
        t = l.strip().split("|")
        if len(t) < 6 or t[0] in ("C", "#") or l.startswith("#"):
            continue
        a = (float(t[1]), float(t[2])); b = (float(t[3]), float(t[4])); L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1:
            continue
        W.append(dict(id=t[0], a=a, b=b, hw=max(float(t[5]), 50.0) / 2, d=((b[0] - a[0]) / L, (b[1] - a[1]) / L), L=L))
    return W


def write_blades(path, B):
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join("%.1f %.1f %.1f %.1f\n" % (a[0], a[1], b[0], b[1]) for a, b in B))


def read_blades(paths):
    return [((r[0], r[1]), (r[2], r[3])) for p in paths for r in read_rows(p, 4)]


# ----------------------------------------------------------------------------- tags
def page_tags(pdf, page, cal, max_h=None, box=None):
    """1-2 digit words with small glyphs. max_h None = automatic: 1.6 x the most common glyph height of such words
    (legend tags are the many small ones; grid bubbles and the legend table are about twice as high).  The two PDF
    libraries report different heights for the same text (PyMuPDF ~1.4 x pdfplumber), so prefer the automatic cut."""
    import pdfio
    pg = pdfio.Page(pdf, page); words = []; heights = collections.Counter()
    for x0, top, x1, bot, text, upright in pg.words():
        if re.fullmatch(r"\d{1,2}", text):
            h = round(bot - top, 1); heights[h] += 1; words.append((x0, top, x1, bot, text, h))
    pg.close()
    cut = max_h if max_h else (1.6 * heights.most_common(1)[0][0] if heights else 0); out = []
    for x0, top, x1, bot, text, h in words:
        if h >= cut:
            continue
        x, y = cal.to_mm((x0 + x1) / 2, (top + bot) / 2)
        if box and not (box[0] <= x <= box[2] and box[1] <= y <= box[3]):
            continue
        out.append((int(text), x, y))
    return out, heights, cut


def tag_diff(new, old, tol=700.0):
    same = lambda a, b: a[0] == b[0] and abs(a[1] - b[1]) < tol and abs(a[2] - b[2]) < tol
    return [t for t in new if not any(same(t, o) for o in old)], [o for o in old if not any(same(o, t) for t in new)]


def cmd_tags(n):
    import pdf_calibrate
    tags, heights, cut = page_tags(n.pdf, n.page, pdf_calibrate.calib(n.cal, n.page), n.max_h, n.box)
    print(f"glyph-height cut {cut:.1f} pt (smaller = tag)")
    if n.hist:
        print("glyph heights of 1-2 digit words (pt: count):", dict(sorted(heights.items())))
    print(f"{len(tags)} tags, per code:", dict(sorted(collections.Counter(t[0] for t in tags).items())))
    if n.old_tags:
        old = read_tags(n.old_tags); add, gone = tag_diff(tags, old)
        print(f"old revision: {len(old)} tags, codes {sorted(set(t[0] for t in old))}")
        print("codes only in the new revision:", sorted(set(t[0] for t in tags) - set(t[0] for t in old)))
        print("new, not in old:", [(c, round(x), round(y)) for c, x, y in add])
        print("old, not in new:", [(c, round(x), round(y)) for c, x, y in gone])
    if n.out:
        with open(n.out, "w", encoding="utf-8") as f:
            f.write("".join("%d %.0f %.0f\n" % t for t in tags))


def cmd_regions(n):
    regs = read_regions(n.regions, n.off); loose = assign_tags(regs, read_tags(n.tags)) if n.tags else []
    print(len(regs), "regions,", round(sum(r["area"] for r in regs), 1), "m2")
    for i, r in sorted(enumerate(regs), key=lambda x: -x[1]["area"]):
        if r["area"] < n.min:
            continue
        print(i, "slab", r["slab"], "top", r["zt"], "area", r["area"], "bbox", [round(v) for v in r["bb"]],
              "tags", sorted(t[0] for t in r.get("tags", [])))
    small = [r for r in regs if r["area"] < n.min]
    print(f"under {n.min} m2: {len(small)} regions, {round(sum(r['area'] for r in small), 1)} m2 · tags in no region: {len(loose)}")


# ----------------------------------------------------------------------------- blades from wall ends
def ray_seg(o, d, p, q):
    ex, ey = q[0] - p[0], q[1] - p[1]; den = d[0] * ey - d[1] * ex
    if abs(den) < 1e-9:
        return None
    t = ((p[0] - o[0]) * ey - (p[1] - o[1]) * ex) / den; u = ((p[0] - o[0]) * d[1] - (p[1] - o[1]) * d[0]) / den
    return t if (t > 0 and -1e-6 <= u <= 1 + 1e-6) else None


def wall_rect(w, g=0.0):
    d = w["d"]; nn = (-d[1], d[0]); h = w["hw"] + g; a = w["a"]; b = w["b"]
    return [(a[0] - nn[0] * h, a[1] - nn[1] * h), (b[0] - nn[0] * h, b[1] - nn[1] * h),
            (b[0] + nn[0] * h, b[1] + nn[1] * h), (a[0] + nn[0] * h, a[1] + nn[1] * h)]


def wall_end_blades(W, regs, lmax=4200.0, min_area=3.0):
    big = [r for r in regs if r["area"] > min_area]; B = []
    for i, w in enumerate(W):
        for E, d in ((w["a"], (-w["d"][0], -w["d"][1])), (w["b"], w["d"])):
            if any(j != i and seg_dist(E, o["a"], o["b"]) < o["hw"] + w["hw"] + 60 for j, o in enumerate(W)):
                continue                                  # this end already meets another wall
            best = None
            for j, o in enumerate(W):
                if j == i:
                    continue
                R = wall_rect(o, 5)
                for k in range(4):
                    t = ray_seg(E, d, R[k - 1], R[k])
                    if t and (best is None or t < best):
                        best = t
            if best is None or best > lmax:               # no wall ahead: go to the region edge
                best = None
                for r in big:
                    for lp in r["loops"]:
                        for k in range(len(lp)):
                            t = ray_seg(E, d, lp[k - 1], lp[k])
                            if t and t > 150 and (best is None or t < best):
                                best = t
                if best is None or best > lmax:
                    continue
            if best < 120:
                continue
            if not any(inside((E[0] + d[0] * best * s, E[1] + d[1] * best * s), r) for r in big for s in (0.2, 0.5, 0.8)):
                continue                                  # the ray does not cross open floor
            B.append(((E[0] - d[0] * 80, E[1] - d[1] * 80), (E[0] + d[0] * (best + 80), E[1] + d[1] * (best + 80))))
    return dedupe(B, 200.0)


def dedupe(B, tol):
    U = []
    near = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < tol
    for b in B:
        if not any((near(b[0], u[0]) and near(b[1], u[1])) or (near(b[0], u[1]) and near(b[1], u[0])) for u in U):
            U.append(b)
    return U


def cmd_blades(n):
    B = wall_end_blades(read_walls(n.walls), read_regions(n.regions, n.off), n.lmax)
    write_blades(n.out, B); print(len(B), "wall-end blades ->", n.out)


# ----------------------------------------------------------------------------- fix: extend, snap, kill
def extend_blade(a, b, regs, min_area=0.3, step=25.0, over=60.0, limit=2000.0):
    """Both ends run on until they leave every region, plus `over`: a blade that stops short leaks."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1:
        return a, b
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); res = []
    anyin = lambda p: any(r["area"] > min_area and inside(p, r) for r in regs)
    at = lambda P, s, v: (P[0] + s * d[0] * v, P[1] + s * d[1] * v)
    for P, s in ((a, -1), (b, 1)):
        t = 0.0
        while t < limit and anyin(at(P, s, t)):
            t += step
        if t >= limit:
            res.append(P); continue
        need = over
        if t == 0:                                          # end already outside: only top up to `over` past the edge
            u = 0.0
            while u < over and not anyin(at(P, s, -u)):
                u += 5.0
            need = over - u if u < over else 0.0
        while need > 0 and anyin(at(P, s, t + need)):       # never poke into the room behind a thin wall: a re-run would cut it
            need -= 5.0
        res.append(at(P, s, t + max(need, 0.0)))
    return res[0], res[1]


def snap_to_wall_face(a, b, W, tol=150.0):
    """A blade within `tol` of a parallel wall face goes ONTO that face (a slot beside a wall joins two zones)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1:
        return a, b, False
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); best = None
    for w in W:
        if abs(d[0] * w["d"][1] - d[1] * w["d"][0]) > 0.02:          # not parallel
            continue
        nn = (-w["d"][1], w["d"][0])
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ta = (a[0] - w["a"][0]) * w["d"][0] + (a[1] - w["a"][1]) * w["d"][1]
        tb = (b[0] - w["a"][0]) * w["d"][0] + (b[1] - w["a"][1]) * w["d"][1]
        if min(max(ta, tb), w["L"]) - max(min(ta, tb), 0.0) < 0.5 * L:   # must run ALONGSIDE the wall, not continue its axis
            continue
        off = (m[0] - w["a"][0]) * nn[0] + (m[1] - w["a"][1]) * nn[1]
        for face in (w["hw"], -w["hw"]):
            mv = face - off
            if abs(mv) <= 0.5:
                return a, b, False                           # already on a wall face
            if abs(mv) <= tol and (best is None or abs(mv) < abs(best[0])):
                best = (mv, nn)
    if best is None:
        return a, b, False
    mv, nn = best
    return (a[0] + nn[0] * mv, a[1] + nn[1] * mv), (b[0] + nn[0] * mv, b[1] + nn[1] * mv), True


def cmd_fix(n):
    regs = read_regions(n.regions, n.off); W = read_walls(n.walls) if n.walls else []
    B = read_blades(n.blades) + read_blades([n.manual] if n.manual else [])
    kill = read_rows(n.kill, 4) if n.kill else []
    k0 = len(B)                                                        # tight tolerance: 120 mm once deleted the replacement
    B = [b for b in B if not any(all(abs(v - k[i]) < n.kill_tol for i, v in enumerate(b[0] + b[1])) for k in kill)]
    out, snapped = [], 0
    for a, b in B:
        a, b, s = snap_to_wall_face(a, b, W, n.snap); snapped += s
        out.append(extend_blade(a, b, regs))
    out = dedupe(out, 30.0)
    write_blades(n.out, out)
    print(f"{len(out)} blades -> {n.out} (killed {k0 - len(B)}, snapped onto a wall face {snapped}, all ends extended past the region + 60 mm)")


# ----------------------------------------------------------------------------- hatch mask
def raster(box, cell):
    return int((box[2] - box[0]) // cell), int((box[3] - box[1]) // cell)


def region_mask(r, box, cell, size, outline=False):
    """Raster of one region. outline=True also clears the cells under every edge, so a 10 mm blade slit (narrower
    than a cell) still separates the two sides: needed for leak tracing."""
    from PIL import Image, ImageDraw
    import numpy as np
    m = Image.new("L", size, 0); d = ImageDraw.Draw(m)
    P = lambda p: ((p[0] - box[0]) / cell, (box[3] - p[1]) / cell)
    lps = sorted(r["loops"], key=lambda l: -abs(sum(l[k][0] * l[k - 1][1] - l[k - 1][0] * l[k][1] for k in range(len(l)))))
    for k, lp in enumerate(lps):
        if len(lp) >= 3:
            d.polygon([P(p) for p in lp], fill=1 if k == 0 else 0)
    if outline:
        for lp in lps:
            d.line([P(p) for p in lp] + [P(lp[0])], fill=0, width=1)
    return np.asarray(m, dtype=bool)


def hatch_mask(pdf, page, cal, box, cell=50.0, blur=6, thr=0.10, close_mm=1000.0):
    """Density of 45-degree segments -> boolean 'hatched' mask (closed then opened with a ~1 m element) + the segments."""
    import numpy as np, pdfio
    from PIL import Image, ImageDraw, ImageFilter
    W, H = raster(box, cell); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); D = []
    pg = pdfio.Page(pdf, page)
    for x0, y0, x1, y1, lw, dashed in pg.segments():
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
        if L < 0.4 or abs(abs(dx) - abs(dy)) > 0.08 * L:
            continue
        a = cal.to_mm(x0, y0); b = cal.to_mm(x1, y1); D.append((a, b))
        d.line([((a[0] - box[0]) / cell, (box[3] - a[1]) / cell), ((b[0] - box[0]) / cell, (box[3] - b[1]) / cell)], fill=255)
    pg.close()
    den = np.asarray(im.filter(ImageFilter.BoxBlur(blur)), dtype=float) / 255
    k = int(close_mm / cell) | 1
    v = Image.fromarray(((den > thr) * 255).astype("uint8"))
    v = v.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MinFilter(k)).filter(ImageFilter.MaxFilter(k))
    return np.asarray(v) > 0, den, D


def hatch_blades(V, D, regs, box, cell, min_mixed=1.5, min_run_mm=600.0):
    """Boundary runs of the hatch class inside ONE region, refined to the hatch-line end points, kept only where
    points 500 mm either side are in the same region and differ in class (the blur spills ~300 mm across thin walls)."""
    import numpy as np
    from PIL import Image, ImageFilter
    H, W = V.shape; cand = []
    for r in regs:
        if r["area"] < 4:
            continue
        m = region_mask(r, box, cell, (W, H))
        if (m & V).sum() * cell * cell / 1e6 < min_mixed or (m & ~V).sum() * cell * cell / 1e6 < min_mixed:
            continue
        me = np.asarray(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MinFilter(9))) > 0
        for ax in (1, 0):
            Vx = V if ax == 1 else V.T; Mx = me if ax == 1 else me.T
            E = (Vx[:, :-1] != Vx[:, 1:]) & Mx[:, :-1] & Mx[:, 1:]
            ii, jj = np.nonzero(E)
            if len(ii) == 0:
                continue
            js = np.unique(jj); groups = [[js[0]]]
            for j in js[1:]:
                if j - groups[-1][-1] <= 2:
                    groups[-1].append(j)
                else:
                    groups.append([j])
            for g in groups:
                sel = np.isin(jj, g); rows = np.unique(ii[sel]); runs = []; s = p = rows[0]
                for q in rows[1:]:
                    if q - p > 6:
                        runs.append((s, p)); s = q
                    p = q
                runs.append((s, p))
                for s, e in runs:
                    if (e - s) * cell < min_run_mm:
                        continue
                    jm = float(np.median(jj[sel & (ii >= s) & (ii <= e)])) + 1
                    if ax == 1:
                        x = box[0] + jm * cell; cand.append(((x, box[3] - (e + 1) * cell - 450), (x, box[3] - s * cell + 450)))
                    else:
                        y = box[3] - jm * cell; cand.append(((box[0] + s * cell - 450, y), (box[0] + (e + 1) * cell + 450, y)))
    EP = np.array([p for a, b in D for p in (a, b)]) if D else np.zeros((0, 2)); ref = []
    for a, b in cand:                                       # snap the coordinate to the most common hatch end point (10 mm bins)
        vert = abs(a[0] - b[0]) < 1; c = 0 if vert else 1; o = 1 - c
        s = EP[(abs(EP[:, c] - a[c]) < 350) & (EP[:, o] > a[o] + 450) & (EP[:, o] < b[o] - 450)] if len(EP) else EP
        v = a[c]
        if len(s) > 8:
            vals, cnt = np.unique(np.round(s[:, c] / 10) * 10, return_counts=True); v = float(vals[cnt.argmax()])
        ref.append(((v, a[1]), (v, b[1])) if vert else ((a[0], v), (b[0], v)))
    cls = lambda p: bool(V[min(H - 1, max(0, int((box[3] - p[1]) / cell))), min(W - 1, max(0, int((p[0] - box[0]) / cell)))])

    def reg(p):
        for i, r in enumerate(regs):
            if r["area"] > 3 and inside(p, r):
                return i
        return None
    keep = []
    for a, b in ref:
        vert = abs(a[0] - b[0]) < 1; L = math.hypot(b[0] - a[0], b[1] - a[1]); nk = int((L - 900) // 300) + 1; ok = []
        for k in range(max(nk, 0)):
            s = (450 + k * 300) / L; m = (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)
            p = (m[0] - 500, m[1]) if vert else (m[0], m[1] - 500); q = (m[0] + 500, m[1]) if vert else (m[0], m[1] + 500)
            rp, rq = reg(p), reg(q); ok.append(rp is not None and rp == rq and cls(p) != cls(q))
        best = (0, 0); s = None
        for k, o in enumerate(ok + [False]):
            if o and s is None:
                s = k
            if not o and s is not None:
                if k - s > best[1] - best[0]:
                    best = (s, k)
                s = None
        if best[1] - best[0] >= 2:
            s0 = (best[0] * 300) / L; s1 = (900 + (best[1] - 1) * 300) / L
            keep.append(((a[0] + (b[0] - a[0]) * s0, a[1] + (b[1] - a[1]) * s0), (a[0] + (b[0] - a[0]) * s1, a[1] + (b[1] - a[1]) * s1)))
    return keep, len(cand)


def regions_box(regs, pad=1000.0):
    return (min(r["bb"][0] for r in regs) - pad, min(r["bb"][1] for r in regs) - pad,
            max(r["bb"][2] for r in regs) + pad, max(r["bb"][3] for r in regs) + pad)


def cmd_hatch(n):
    import numpy as np, pdf_calibrate
    regs = read_regions(n.regions, n.off); box = regions_box(regs)
    V, den, D = hatch_mask(n.pdf, n.page, pdf_calibrate.calib(n.cal, n.page), box, n.cell, thr=n.thr)
    print(f"{len(D)} diagonal segments; hatched share of the box {V.mean():.2f} (threshold {n.thr})")
    if n.tags:                                              # density around each tag, per code: pick the threshold from this
        by = collections.defaultdict(list); H, W = den.shape
        for c, x, y in read_tags(n.tags):
            i = int((box[3] - y) / n.cell); j = int((x - box[0]) / n.cell)
            ring = [den[i + di, j + dj] for di in (-14, 0, 14) for dj in (-14, 0, 14) if (di, dj) != (0, 0) and 0 <= i + di < H and 0 <= j + dj < W]
            if ring:
                by[c].append(round(float(np.median(ring)), 2))
        for c in sorted(by):
            print("  density near tags of code", c, sorted(by[c]))
    keep, ncand = hatch_blades(V, D, regs, box, n.cell)
    write_blades(n.out, keep); print(f"{len(keep)} hatch-edge blades kept of {ncand} candidates -> {n.out} (run `fix` next)")
    if n.mask:
        np.savez_compressed(n.mask, V=V, box=np.array(box), cell=n.cell)


# ----------------------------------------------------------------------------- label
BASIS_TEXT = {
    "tag": "number {n} inside the zone",
    "sunk slab": "no number in the zone: sunk STR slab = wet room ({n}) - LOW CONFIDENCE",
    "neighbour": "no number in the zone: taken from the adjoining zone ({n}) - LOW CONFIDENCE",
    "hatch": "no number in the zone: hatch drawn ({n}) - LOW CONFIDENCE",
    "default": "no number in the zone: documented default ({n}) - LOW CONFIDENCE",
    "position": "no number in the zone: assigned by position ({n}) - LOW CONFIDENCE",
}


def label(regs, tags, blades, cfg, mask=None, over=None):
    amin = cfg.get("min_area", 0.3); loose = assign_tags(regs, tags)
    for r in regs:
        s = set(t[0] for t in r["tags"]); r["how"] = "tag"; r["fv"] = None
        r["lab"] = s.pop() if len(s) == 1 else (None if not s else -1)
    if mask is not None:
        V, box, cell = mask; H, W = V.shape
        for r in regs:
            m = region_mask(r, box, cell, (W, H)); k = m.sum(); r["fv"] = float((m & V).sum() / k) if k else 0.0
    hatched = lambda r: (r["fv"] or 0) > 0.5
    adj = collections.defaultdict(collections.Counter)
    for a, b in blades:                                     # zones facing each other across a blade
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1:
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); nn = (-d[1], d[0])
        for k in range(1, int(L // 250) + 1):
            p = (a[0] + d[0] * k * 250, a[1] + d[1] * k * 250)
            s1 = [i for i, r in enumerate(regs) if inside((p[0] + nn[0] * 40, p[1] + nn[1] * 40), r)]
            s2 = [i for i, r in enumerate(regs) if inside((p[0] - nn[0] * 40, p[1] - nn[1] * 40), r)]
            if s1 and s2 and s1[0] != s2[0]:
                adj[s1[0]][s2[0]] += 1; adj[s2[0]][s1[0]] += 1
    for x, y, lb in (over or []):                           # overrides keyed by a POINT in plan mm
        for r in regs:
            if inside((x, y), r) and r["lab"] is None:
                r["lab"] = int(lb); r["how"] = "position"
    sunk = cfg.get("sunk")
    for r in regs:
        if sunk and r["lab"] is None and r["zt"] < sunk["below"] and r["area"] >= amin:
            r["lab"] = sunk["hatched"] if hatched(r) else sunk["plain"]; r["how"] = "sunk slab"
    for _ in range(4):
        for i, r in enumerate(regs):
            if r["lab"] is not None or r["area"] < amin:
                continue
            c = [(w, regs[j]["lab"]) for j, w in adj[i].items() if regs[j]["lab"] not in (None, -1) and hatched(regs[j]) == hatched(r)]
            if c:
                r["lab"] = max(c)[1]; r["how"] = "neighbour"
    for r in regs:
        if r["lab"] is None and r["area"] >= amin:
            if hatched(r) and cfg.get("hatch_finish") is not None:
                r["lab"] = cfg["hatch_finish"]; r["how"] = "hatch"
            elif cfg.get("default") is not None:
                r["lab"] = cfg["default"]; r["how"] = "default"
    return loose


def build_file(regs, cfg, path):
    amin = cfg.get("min_area", 0.3); fin = cfg["finishes"]; out = []; k = 0
    order = sorted([r for r in regs if r["area"] >= amin and r["lab"] not in (None, -1)], key=lambda r: (-(r["cen"][1] // 8000), r["cen"][0]))
    for r in order:
        k += 1; lab = str(r["lab"]); t = int(round(cfg.get("ffl", 0) - r["zt"]))
        if lab not in fin:
            raise SystemExit(f"finish code {lab} has no entry in the config 'finishes' (a new legend item? add a type, build-up ASSUMED, LOW CONFIDENCE)")
        cm = "%s legend %s %s | %s | zone = STR slab minus walls and existing floors, split by blades (zone outline LOW CONFIDENCE) | FFL %+d, STR slab top %+d" % (
            cfg.get("sheet", "?"), lab, fin[lab]["name"], BASIS_TEXT[r["how"]].format(n=lab), cfg.get("ffl", 0), r["zt"])
        out.append("F|%s%03d|%s|%s" % (cfg["mark_prefix"], k, fin[lab]["type"].format(t=t), cm))   # comment LAST: it contains '|'
        for raw in r["raw"]:
            cur = [c for c in raw if not (c[0] == "L" and math.hypot(c[1][2] - c[1][0], c[1][3] - c[1][1]) < 0.004)]   # < 1.2 mm
            out.append("LOOP"); m = len(cur)
            for i, (kind, v) in enumerate(cur):
                nx = cur[(i + 1) % m][1]                    # next start = this end: closes the gaps of removed segments
                out.append(("L %r %r %r %r" % (v[0], v[1], nx[0], nx[1])) if kind == "L" else ("A %r %r %r %r %r %r" % (v[0], v[1], v[2], v[3], nx[0], nx[1])))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return k


def report(regs, cfg, loose):
    amin = cfg.get("min_area", 0.3); by = collections.Counter(); fin = collections.Counter(); conflicts = []
    for i, r in enumerate(regs):
        if r["area"] < amin:
            continue
        if r["lab"] == -1:
            conflicts.append((i, r)); continue
        if r["lab"] is None:
            by["no finish"] += r["area"]; continue
        by[r["how"]] += r["area"]; fin[r["lab"]] += r["area"]
    tot = sum(by.values())
    print("m2 by finish:", {k: round(v, 1) for k, v in sorted(fin.items())})
    print("m2 by BASIS (the honest size of the guess):", {k: round(v, 1) for k, v in by.items()},
          f"· by tag {by['tag']:.0f} of {tot:.0f} m2")
    small = [r for r in regs if r["area"] < amin]
    print(f"pieces under {amin} m2 listed, not built: {len(small)} ({sum(r['area'] for r in small):.2f} m2) · tags in no region: {len(loose)}")
    for i, r in conflicts:
        print("CONFLICT region", i, r["area"], "m2 bbox", [round(v) for v in r["bb"]], "tags", sorted(t[0] for t in r["tags"]), "-> run `leak`, add a blade")
    for i, r in enumerate(regs):
        if r["fv"] is not None and r["how"] == "tag" and r["area"] >= 3 and cfg.get("hatch_finish") is not None and r["lab"] != -1:
            if (r["lab"] == cfg["hatch_finish"]) != (r["fv"] > 0.5):
                print("tag vs hatch (log as a drawing conflict, do not resolve):", i, "tag", r["lab"], "hatched share", round(r["fv"], 2), [round(v) for v in r["bb"]])
    return len(conflicts)


def cmd_label(n):
    import numpy as np
    cfg = json.load(open(n.config, encoding="utf-8")); regs = read_regions(n.regions, n.off); mask = None
    if n.mask:
        z = np.load(n.mask); mask = (z["V"], tuple(z["box"]), float(z["cell"]))
    over = read_rows(n.over, 3) if n.over else []
    loose = label(regs, read_tags(n.tags), read_blades([n.blades]) if n.blades else [], cfg, mask, over)
    bad = report(regs, cfg, loose)
    if n.build:
        if bad:
            raise SystemExit(f"{bad} region(s) still hold two finishes: no build file written")
        print(build_file(regs, cfg, n.build), "floors ->", n.build)


# ----------------------------------------------------------------------------- leak tracing
def leak(r, cell=20.0, kmax=30):
    """Where does a region that holds two different numbers leak?  The region is eroded one cell at a time until the
    minority tag is cut off from the other tags; the cells that closed last are the slot.  (The narrowest point of a
    shortest path is not reliable: a path hugs walls.)  Returns [(tag, None | dict(x, y, width, wide))]."""
    import numpy as np
    from PIL import Image, ImageFilter
    box = (r["bb"][0] - 200, r["bb"][1] - 200, r["bb"][2] + 200, r["bb"][3] + 200); W, H = raster(box, cell)
    m = region_mask(r, box, cell, (W, H), outline=True)
    dt = np.zeros(m.shape, dtype=np.int32); im = Image.fromarray((m * 255).astype("uint8"))   # chessboard distance by erosion
    for _ in range(kmax + 2):
        a = np.asarray(im) > 0
        if not a.any():
            break
        dt += a; im = im.filter(ImageFilter.MinFilter(3))
    cellof = lambda p: (min(H - 1, max(0, int((box[3] - p[1]) / cell))), min(W - 1, max(0, int((p[0] - box[0]) / cell))))

    def snap(c, M, rad=25):
        if M[c]:
            return c
        i0, j0 = max(0, c[0] - rad), max(0, c[1] - rad); ii, jj = np.nonzero(M[i0:c[0] + rad + 1, j0:c[1] + rad + 1])
        if len(ii) == 0:
            return None
        k = int(np.argmin((ii + i0 - c[0]) ** 2 + (jj + j0 - c[1]) ** 2)); return (int(ii[k]) + i0, int(jj[k]) + j0)

    def comp(M, starts):
        seen = np.zeros(M.shape, dtype=bool); q = collections.deque()
        for s in starts:
            if s is not None and not seen[s]:
                seen[s] = True; q.append(s)
        while q:
            u = q.popleft()
            for dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                w = (u[0] + dv[0], u[1] + dv[1])
                if 0 <= w[0] < H and 0 <= w[1] < W and M[w] and not seen[w]:
                    seen[w] = True; q.append(w)
        return seen
    cnt = collections.Counter(t[0] for t in r["tags"]); mn = min(cnt, key=cnt.get); res = []
    for src in [t for t in r["tags"] if t[0] == mn]:
        others = [cellof(t[1:]) for t in r["tags"] if t[0] != mn]; prevM = None; out = None
        for k in range(0, kmax + 1):
            M = dt > k; s = snap(cellof(src[1:]), M); ds = [snap(c, M) for c in others]
            A = comp(M, [s]) if s is not None else None
            if A is None or not any(d is not None and A[d] for d in ds):
                if k == 0:
                    break                                   # not connected at all at this cell size
                B = comp(M, ds); g = 2 * (k + 2) + 1
                big = lambda X: np.asarray(Image.fromarray((X * 255).astype("uint8")).filter(ImageFilter.MaxFilter(g))) > 0
                gap = big(A if A is not None else np.zeros_like(M)) & big(B) & prevM
                if not gap.any():
                    gap = big(B) & prevM
                ii, jj = np.nonzero(gap)
                if len(ii):
                    out = dict(x=box[0] + (float(jj.mean()) + 0.5) * cell, y=box[3] - (float(ii.mean()) + 0.5) * cell, width=2 * k * cell, wide=False)
                break
            prevM = M
        else:
            out = dict(x=None, y=None, width=2 * kmax * cell, wide=True)
        res.append((src, out))
    return res


def cmd_leak(n):
    regs = read_regions(n.regions, n.off); assign_tags(regs, read_tags(n.tags)); found = 0
    for i, r in enumerate(regs):
        if len(set(t[0] for t in r["tags"])) < 2:
            continue
        found += 1
        for cell in (n.cell, n.cell / 2):                   # a slot narrower than the cell is invisible: retry finer
            res = leak(r, cell)
            if any(v for _, v in res):
                break
        for src, v in res:
            if v and v["wide"]:
                print(f"region {i}: tag {src[0]} @ {src[1]:.0f},{src[2]:.0f} is joined to another number through an opening wider than {v['width']:.0f} mm: a boundary is missing (add a blade), not a leak")
            elif v:
                print(f"region {i}: tag {src[0]} @ {src[1]:.0f},{src[2]:.0f} leaks at x {v['x']:.0f} y {v['y']:.0f}, slot about {v['width']:.0f} mm wide")
            else:
                print(f"region {i}: tag {src[0]} @ {src[1]:.0f},{src[2]:.0f}: no connection seen at {cell:.0f} mm cells (slot narrower than a cell, or the tag sits on the outline)")
    print(found, "region(s) with more than one finish")


# ----------------------------------------------------------------------------- coverage gate (F7)
def coverage(path, off, accepted=None, min_region=1.0):
    """Gate table row from an AUDIT run of floor_remainder.cs (SKIP = "", no blades): uncovered regions >= min_region m2
    must be zero or each hold an accepted point (void, shaft, drawn empty: `x y reason`)."""
    regs = read_regions(path, off); summ = None
    for l in open(path, encoding="utf-8"):
        if l.startswith("#SUM|"):
            summ = l.strip().split("|")
    unc = sum(r["area"] for r in regs); big = [r for r in regs if r["area"] >= min_region]; acc = accepted or []
    open_ = [r for r in big if not any(inside((a[0], a[1]), r) for a in acc)]
    return dict(level=summ[1] if summ else "?", slab=float(summ[2]) if summ else None, floor=float(summ[3]) if summ else None,
                mode=summ[4] if summ else "?", uncovered=unc, regions=big, open=open_)


def cmd_coverage(n):
    acc = []
    if n.accepted and os.path.exists(n.accepted):
        for l in open(n.accepted, encoding="utf-8"):
            t = l.split("#")[0].split(None, 2)
            if len(t) >= 2:
                acc.append((float(t[0]), float(t[1]), t[2].strip() if len(t) > 2 else ""))
    c = coverage(n.regions, n.off, acc, n.min)
    if c["mode"] != "audit":
        print(f"WARNING: this regions file was made with {c['mode']}: for the gate run floor_remainder.cs with SKIP = \"\" and no blades")
    wall = None if c["slab"] is None else c["slab"] - c["floor"] - c["uncovered"]
    pct = None if not c["slab"] else 100 * (1 - c["uncovered"] / c["slab"])
    print("| Level | STR slab m2 | Floor m2 | Walls m2 (by difference) | Uncovered m2 | Uncovered regions >= %g m2 | Covered |" % n.min)
    print("| %s | %s | %s | %s | %.1f | %d (%d accepted) | %s |" % (c["level"], c["slab"], c["floor"], "?" if wall is None else round(wall, 1),
          c["uncovered"], len(c["regions"]), len(c["regions"]) - len(c["open"]), "?" if pct is None else "%.1f %%" % pct))
    for r in sorted(c["open"], key=lambda r: -r["area"]):
        print("  uncovered %.1f m2 around x %.0f y %.0f, bbox %s, slab %s" % (r["area"], r["cen"][0], r["cen"][1], [round(v) for v in r["bb"]], r["slab"]))
    print("GATE", "PASS" if not c["open"] else "FAIL: %d region(s) to floor, or to accept with a reason" % len(c["open"]))
    sys.exit(0 if not c["open"] else 1)


# ----------------------------------------------------------------------------- selftest
def selftest():
    import tempfile, numpy as np
    tmp = tempfile.mkdtemp(); off = (1000.0, 2000.0); ft = lambda x, y: ((x - off[0]) / F, (y - off[1]) / F)

    def loop(pts):
        s = "LOOP\n"
        for i in range(len(pts)):
            a = ft(*pts[i]); b = ft(*pts[(i + 1) % len(pts)]); s += "L %r %r %r %r\n" % (a[0], a[1], b[0], b[1])
        return s
    # 1. one region = two rooms joined by a 60 mm slot above a blade that stops short of the top wall
    leaky = [(0, 0), (9995, 0), (9995, 9940), (10005, 9940), (10005, 0), (20000, 0), (20000, 10000), (0, 10000)]
    p1 = os.path.join(tmp, "leaky.txt"); open(p1, "w").write("R|1|-50|199.9\n" + loop(leaky))
    tags = [(1, 5000.0, 5000.0), (5, 15000.0, 5000.0)]; ptag = os.path.join(tmp, "tags.txt")
    open(ptag, "w").write("".join("%d %.0f %.0f\n" % t for t in tags))
    regs = read_regions(p1, off); assign_tags(regs, tags)
    assert abs(regs[0]["bb"][2] - 20000) < 0.01 and len(regs[0]["tags"]) == 2
    src, v = leak(regs[0], 20.0)[0]
    assert v and not v["wide"] and abs(v["x"] - 10000) < 80 and 9880 < v["y"] < 10030 and v["width"] <= 100, v
    open_reg = {"area": 200.0, "zt": -50, "loops": [[(0, 0), (20000, 0), (20000, 10000), (0, 10000)]], "bb": (0, 0, 20000, 10000), "tags": tags}
    assert leak(open_reg, 50.0)[0][1]["wide"]
    # 2. fix: the short blade is extended past the region; a blade 37 mm off a wall face snaps onto the face
    pw = os.path.join(tmp, "walls.txt"); open(pw, "w").write("9|0|10050|20000|10050|100|0|W-TOP\n7|0|5000|6000|5000|100|0|W-STUB\n")
    W = read_walls(pw)
    a, b, s = snap_to_wall_face((3000, 9963), (9000, 9963), W)
    assert s and abs(a[1] - 10000) < 0.01, (a, b)
    # 3. wall-end blade: the stub wall ends free at x 6000 and gets a ray to the region edge
    big = [(0, 0), (20000, 0), (20000, 10000), (0, 10000)]; p0 = os.path.join(tmp, "open.txt"); open(p0, "w").write("R|1|-50|200\n" + loop(big))
    uncut = read_regions(p0, off); a, b = extend_blade((10000, 100), (10000, 9940), uncut)   # stopped 60 mm short of the wall
    assert b[1] >= 10050 and a[1] <= -50, (a, b)
    B = wall_end_blades(W, uncut, lmax=15000)
    assert any(abs(bl[0][1] - 5000) < 1 and bl[1][0] > 19000 for bl in B), B
    # 4. two zones after the split: tag / neighbour / sunk slab / position bases, build file keeps '|' in the comment
    two = os.path.join(tmp, "two.txt")
    open(two, "w").write("R|1|-50|99.95\n" + loop([(0, 0), (9995, 0), (9995, 10000), (0, 10000)]) + "R|1|-50|99.95\n" + loop([(10005, 0), (20000, 0), (20000, 10000), (10005, 10000)])
                         + "R|2|-100|9\n" + loop([(21000, 0), (24000, 0), (24000, 3000), (21000, 3000)]) + "R|3|-50|4\n" + loop([(30000, 0), (32000, 0), (32000, 2000), (30000, 2000)])
                         + "R|3|-50|0.1\n" + loop([(40000, 0), (40500, 0), (40500, 200), (40000, 200)]))
    regs = read_regions(two, off); cfg = dict(CONFIG_EXAMPLE)
    loose = label(regs, [(1, 5000.0, 5000.0)], [((10000, -60), (10000, 10060))], cfg, None, [[31000, 1000, 5]])
    assert [r["how"] for r in regs[:4]] == ["tag", "neighbour", "sunk slab", "position"] and [r["lab"] for r in regs[:4]] == [1, 1, 1, 5], [(r["how"], r["lab"]) for r in regs]
    assert regs[4]["lab"] is None and report(regs, cfg, loose) == 0
    pb = os.path.join(tmp, "build.txt"); assert build_file(regs, cfg, pb) == 4
    head = [l for l in open(pb) if l.startswith("F|")]; h = head[1].rstrip("\n").split("|", 3)
    assert h[1].startswith("AR-FL-L01-S") and "Tebal 50" in h[2] and "LOW CONFIDENCE" in h[3] and h[3].count("|") >= 3, h
    assert "Tebal 100" in "".join(head)
    cov = os.path.join(tmp, "cov.txt"); open(cov, "w").write(open(two).read() + "#SUM|LANTAI 1|500.0|280.0|audit\n")
    c = coverage(cov, off); assert len(c["regions"]) == 4 and len(c["open"]) == 4 and abs(c["uncovered"] - 213.0) < 0.2
    assert len(coverage(cov, off, [(5000, 5000, "void"), (15000, 5000, ""), (22000, 1000, ""), (31000, 1000, "")])["open"]) == 0
    # 5. a tag printed on a wall line falls back to the nearest region within 300 mm
    regs = read_regions(two, off); assert not assign_tags(regs, [(1, 10000.0, 5000.0)]) and regs[0]["tags"] or regs[1]["tags"]
    # 6. tags from a sheet: small numbers kept, bubble-size numbers dropped; revision diff; hatch boundary found
    import pdf_calibrate
    from reportlab.pdfgen import canvas  # type: ignore
    for be in ("pdfplumber", "pymupdf"):
        try:
            __import__(be)
        except ImportError:
            continue
        import pdfio
        os.environ["PDFIO_BACKEND"] = be; pdfio.BACKEND = None
        pdf = os.path.join(tmp, "plan.pdf"); c = canvas.Canvas(pdf, pagesize=(400, 300)); c.setLineWidth(0.3)
        c.setFont("Helvetica", 4); c.drawString(100, 150, "3"); c.drawString(250, 150, "11")
        c.setFont("Helvetica", 12); c.drawString(20, 280, "7")
        for k in range(0, 140):                              # 45-degree hatch over the left half of the open region (x < 200 pt)
            x = 2 + k * 1.4
            if x < 199:
                c.line(x, 300 - 100, min(x + 100, 200), 300 - 100 - min(100, 200 - x))
        c.save()
        cal = pdf_calibrate.Calibration([(0, 0), (400, 40000)], [(300, 0), (0, 30000)])      # 100 mm/pt, y up
        t, hh, cut = page_tags(pdf, 1, cal)
        assert sorted(x[0] for x in t) == [3, 11], (be, t, hh)
        add, gone = tag_diff(t, [x for x in t if x[0] == 3])
        assert [x[0] for x in add] == [11] and not gone
        box = (0.0, 0.0, 40000.0, 30000.0)
        V, den, D = hatch_mask(pdf, 1, cal, box, 50.0)
        reg = {"area": 400.0, "zt": -50, "loops": [[(1000, 11000), (39000, 11000), (39000, 19000), (1000, 19000)]], "bb": (1000, 11000, 39000, 19000)}
        keep, nc = hatch_blades(V, D, [reg], box, 50.0)
        assert keep and any(abs(a[0] - b[0]) < 1 and abs(a[0] - 20000) < 400 for a, b in keep), (be, keep, nc)
    print("selftest OK: leak found the 60 mm slot, blade extended and snapped, wall-end blade, bases tag/neighbour/sunk/position, "
          "comment keeps '|', tags by glyph height, revision diff, hatch boundary")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true"); sub = ap.add_subparsers(dest="cmd")
    def reg_args(p, tags=False):
        p.add_argument("--regions", required=True); p.add_argument("--off", nargs=2, type=float, required=True, metavar=("OFFX", "OFFY"))
    p = sub.add_parser("tags"); p.add_argument("pdf"); p.add_argument("page", type=int); p.add_argument("--cal", required=True)
    p.add_argument("--max-h", type=float, default=None); p.add_argument("--box", nargs=4, type=float); p.add_argument("--hist", action="store_true")
    p.add_argument("--old-tags"); p.add_argument("--out"); p.set_defaults(fn=cmd_tags)
    p = sub.add_parser("regions"); p.add_argument("regions"); p.add_argument("--off", nargs=2, type=float, required=True)
    p.add_argument("--tags"); p.add_argument("--min", type=float, default=3.0); p.set_defaults(fn=cmd_regions)
    p = sub.add_parser("blades"); reg_args(p); p.add_argument("--walls", required=True); p.add_argument("--lmax", type=float, default=4200.0)
    p.add_argument("--out", required=True); p.set_defaults(fn=cmd_blades)
    p = sub.add_parser("hatch"); p.add_argument("pdf"); p.add_argument("page", type=int); p.add_argument("--cal", required=True); reg_args(p)
    p.add_argument("--tags"); p.add_argument("--cell", type=float, default=50.0); p.add_argument("--thr", type=float, default=0.10)
    p.add_argument("--out", required=True); p.add_argument("--mask"); p.set_defaults(fn=cmd_hatch)
    p = sub.add_parser("fix"); reg_args(p); p.add_argument("--blades", nargs="+", required=True); p.add_argument("--manual"); p.add_argument("--kill")
    p.add_argument("--kill-tol", type=float, default=30.0); p.add_argument("--snap", type=float, default=150.0); p.add_argument("--walls")
    p.add_argument("--out", required=True); p.set_defaults(fn=cmd_fix)
    p = sub.add_parser("label"); reg_args(p); p.add_argument("--tags", required=True); p.add_argument("--blades"); p.add_argument("--config", required=True)
    p.add_argument("--mask"); p.add_argument("--over"); p.add_argument("--build"); p.set_defaults(fn=cmd_label)
    p = sub.add_parser("coverage"); p.add_argument("regions"); p.add_argument("--off", nargs=2, type=float, required=True)
    p.add_argument("--accepted"); p.add_argument("--min", type=float, default=1.0); p.set_defaults(fn=cmd_coverage)
    p = sub.add_parser("leak"); reg_args(p); p.add_argument("--tags", required=True); p.add_argument("--cell", type=float, default=20.0); p.set_defaults(fn=cmd_leak)
    n = ap.parse_args()
    if n.selftest:
        return selftest()
    if not n.cmd:
        ap.print_help(); return
    n.fn(n)


if __name__ == "__main__":
    main()
