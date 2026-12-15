#!/usr/bin/env python3
"""Walls and doors: measure the plan as vector data, diff it against the model in BOTH directions,
plan the doors from the opening masks, and make the zoomed overlay tiles that every decision is read on.

Order of use (references/wall-door-verification.md).  All coordinates are plan mm; the model file comes
from scripts/revit/export_level.cs; the calibration from pdf_calibrate.py (bubbles --save, then check).

  extract  PDF PAGE --cal cal.json --out sheet.json [--box X0 Y0 X1 Y1] [--tag-diam LO HI] [--mask-rgb 1,1,1]
           [--column-rgb 1,0,1 --column-rgb 0,0,1]   (fill or pen colour of the column symbols, repeatable)
           Read the sheet once: axis-aligned line segments, white opening masks, door-swing arcs, tag
           circles with the glyph strokes inside them, pen-weight histogram.
  baseline MODEL [--tags tags.txt]
           Gate W1: walls by kind, doors by type, door count against the tag count.
  forward  sheet.json MODEL --out cand.txt [--tmin 95 --tmax 165 --min-len 250 --wide EX,RC]
           Drawn but not modelled: line pairs a wall thickness apart, minus what the model covers.
           Every candidate is numbered; MOST ARE NOT WALLS (beds, counters, treads, casings).
  accept   cand.txt --spec specs.txt --out acc.txt
           Pick candidates by a coordinate window (H|c|from|to or V|c|from|to, mm), never by a number
           read off an image.  Prints the matches and the specs that matched nothing.
  openings sheet.json --out open.txt [--short 80 320 --long 450 4000]
           Door openings = white filled masks over the wall, jamb to jamb.
  tags     sheet.json --out tags.txt --sheet tags.png
           Tag circles + a contact sheet of the glyphs redrawn thin.  Read the sheet, type each code
           into the 4th column of tags.txt (idx|x|y|code).
  match    open.txt tags.txt --out match.txt [--schedule sched.csv] [--far 1500]
           Tag <-> opening by distance AND width plausibility; lists far matches and leftovers.
  doors    sheet.json MODEL match.txt --schedule sched.csv --out doors.txt
           One row per door: host wall, swing side and hinge jamb from the arc, schedule width against
           the drawn opening, host long enough.  Everything not placeable is LISTED with its reason.
  reverse  sheet.json MODEL [--open open.txt] --out reverse.txt [--interior IN,SP]
           Modelled but not drawn: unsupported stretches, face coverage, parallel duplicates.
  tablecheck sheet.json TABLE [--columns MODEL] [--open open.txt] --out tablecheck.txt
           Gate W0, BEFORE placing: the wall table (rows in the export format) against the sheet.  COLUMN
           rows (inside a column box or its casing), UNDRAWN rows, SAMEKIND pairs closer than 120 mm, GAP
           stretches bridged without a drawn opening.  Exits 2 when the table must not be placed.
  actions  MODEL --acc acc.txt [--open match.txt] --out actions.txt
           Wall plan: new walls, extensions and bridges across openings, with the parallel-duplicate
           pre-check run on the plan BEFORE anything is created.
  tile     PDF PAGE --cal cal.json --box X0 Y0 X1 Y1 [--mmpx 12] [--grid 26000] [--model MODEL]
           [--cand cand.txt] [--open match.txt|open.txt] [--tags tags.txt] [--ids] --out tile.png
           Sheet crop with its own mm ruler and the model drawn translucently on top.  Refuses anything
           coarser than 15 mm/px unless --overview (stamped ORIENTATION ONLY).  --grid makes the full
           review set and <out>_tiles.txt, the list to fill in while reading (gate W4).  One extent per image: never montage tiles of different scales.
  --selftest   synthetic sheet + model with planted faults, on every installed PDF library.

Model file (export_level.cs):   W|id|x0|y0|x1|y1|width|kind|L or A|mark|inserts|...
                                D|id|x|y|type|mark|host|fx,fy|hx,hy|width|...      C|xmin|ymin|xmax|ymax
Kinds are project labels set in the export (RSUD: IN interior, SP partition, EX exterior, RC concrete,
CW curtain wall, CV curved, CB cubicle).  Thresholds are the RSUD Cakung Lantai 1 values (2026-12-14):
one project, so treat them as defaults to check on the first tile, not as rules.
Limit: axis-aligned walls only; walls at an angle and arc walls are skipped and must be checked on tiles.
"""
import argparse, collections, csv, json, math, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MAX_MMPX = 15.0
KIND_RGB = {"IN": (255, 0, 0), "EX": (255, 120, 0), "RC": (150, 0, 200), "SP": (0, 160, 0), "CW": (0, 120, 255),
            "CV": (120, 120, 120), "CB": (0, 170, 170)}


# ---------------------------------------------------------------------------------------------- files
def read_model(path):
    W, D, C, title = [], [], [], ""
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            t = line.rstrip("\n").split("|")
            if t[0] == "#":
                title = line.strip()
            if t[0] == "W" and len(t) >= 10:
                a, b = (float(t[2]), float(t[3])), (float(t[4]), float(t[5]))
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                w = dict(id=t[1], a=a, b=b, hw=float(t[6]) / 2, kind=t[7], shape=t[8], mark=t[9], L=L, k=None)
                if t[8] == "L" and L > 1:
                    if abs(a[1] - b[1]) < 30:
                        w.update(k="H", c=(a[1] + b[1]) / 2, s=min(a[0], b[0]), e=max(a[0], b[0]))
                    elif abs(a[0] - b[0]) < 30:
                        w.update(k="V", c=(a[0] + b[0]) / 2, s=min(a[1], b[1]), e=max(a[1], b[1]))
                W.append(w)
            elif t[0] == "D" and len(t) >= 7:
                d = dict(id=t[1], x=float(t[2]), y=float(t[3]), type=t[4], mark=t[5], host=t[6], f=None, h=None, w=0.0)
                if len(t) >= 10:
                    try:
                        d["f"] = tuple(float(v) for v in t[7].split(","))
                        d["h"] = tuple(float(v) for v in t[8].split(","))
                        d["w"] = float(t[9])
                    except ValueError:
                        pass
                D.append(d)
            elif t[0] == "C" and len(t) >= 5:
                C.append(tuple(float(v) for v in t[1:5]))
    return W, D, C, title


def read_rows(path, n):
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            if line.strip() and not line.startswith("#"):
                t = line.rstrip("\n").split("|")
                out.append(t + [""] * (n - len(t)))
    return out


def write_lines(path, head, lines):
    with open(path, "w", encoding="utf-8") as f:
        f.write("# " + head + "\n")
        for ln in lines:
            f.write(ln + "\n")


def read_cands(path):
    return [dict(i=int(t[0]), k=t[1], c=float(t[2]), s=float(t[3]), e=float(t[4]), t=float(t[5]), note=t[6]) for t in read_rows(path, 7)]


def read_openings(path):
    """open.txt (idx|x0|y0|x1|y1) or match.txt (same + |code|tag idx|tag distance)."""
    out = []
    for t in read_rows(path, 8):
        b = tuple(float(v) for v in t[1:5])
        hor = (b[2] - b[0]) > (b[3] - b[1])
        out.append(dict(i=int(t[0]), b=b, hor=hor, w=max(b[2] - b[0], b[3] - b[1]), t=min(b[2] - b[0], b[3] - b[1]),
                        c=((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), code=t[5] or None, tag=t[6], td=float(t[7] or 0)))
    return out


def read_tags(path):
    return [dict(i=int(t[0]), x=float(t[1]), y=float(t[2]), code=t[3].strip()) for t in read_rows(path, 4)]


def read_schedule(path):
    """CSV: code,width,height[,family]   (width blank = not in the schedule: take the drawn opening, LOW)."""
    S = {}
    if not path:
        return S
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f):
            if not r or r[0].strip().lower() in ("code", "") or r[0].startswith("#"):
                continue
            r = [c.strip() for c in r] + ["", "", ""]
            S[r[0]] = (float(r[1]) if r[1] else None, float(r[2]) if r[2] else None, r[3])
    return S


# ---------------------------------------------------------------------------------------------- extract
def flatten(items, n=8):
    pts = []
    for it in items:
        if it[0] == "l":
            q = [it[1], it[2]]
        else:
            a, b, c, d = it[1:5]
            q = [tuple((1 - u) ** 3 * a[i] + 3 * (1 - u) ** 2 * u * b[i] + 3 * (1 - u) * u * u * c[i] + u ** 3 * d[i] for i in (0, 1))
                 for u in (j / n for j in range(n + 1))]
        for p in q:
            if not pts or abs(pts[-1][0] - p[0]) + abs(pts[-1][1] - p[1]) > 1e-6:
                pts.append(p)
    return pts


def extract(pdf, page, cal, box=None, tag_diam=None, mask_rgb=(1.0, 1.0, 1.0), axis_tol=12.0, min_seg=80.0, glyph_max=700.0, col_rgbs=()):
    import pdfio
    pg = pdfio.Page(pdf, page)
    paths = pg.paths()
    pg.close()
    M = lambda p: cal.to_mm(p[0], p[1])
    inbox = lambda x, y: box is None or (box[0] <= x <= box[2] and box[1] <= y <= box[3])
    H, V, masks, arcs, circ, pens = [], [], [], [], [], collections.Counter()
    small = []                                             # (bbox pt, path) of small paths: glyph candidates
    colraw = []                                            # bboxes of paths in a column colour (--column-rgb)
    for p in paths:
        pts = [M(q) for q in p["pts"]]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if not inbox((x0 + x1) / 2, (y0 + y1) / 2):
            continue
        bw, bh = x1 - x0, y1 - y0
        if col_rgbs and any(col is not None and any(all(abs(col[i] - rgb[i]) < 0.02 for i in range(3)) for rgb in col_rgbs) for col in (p["fill"], p["stroke"])):
            if max(bw, bh) < 1500:
                colraw.append([x0, y0, x1, y1])
            continue                                       # a column symbol: its flange lines are not wall lines
        white = p["fill"] is not None and all(abs(p["fill"][i] - mask_rgb[i]) < 0.01 for i in range(3))
        if white and not p["curved"]:                      # a mask is a filled rectangle, usually drawn as two triangles
            chain, chains = [], []
            for it in p["items"]:
                if chain and abs(it[1][0] - chain[-1][0]) + abs(it[1][1] - chain[-1][1]) > 0.01:
                    chains.append(chain); chain = []
                chain += [it[1], it[2]]
            chains.append(chain)
            for ch in chains:
                q = [M(u) for u in ch]
                a0, a1, b0, b1 = min(u[0] for u in q), max(u[0] for u in q), min(u[1] for u in q), max(u[1] for u in q)
                if all(min(abs(u[0] - a0), abs(u[0] - a1)) < 3 and min(abs(u[1] - b0), abs(u[1] - b1)) < 3 for u in q):
                    masks.append((a0, b0, a1, b1))
            continue
        if p["fill"] is not None and p["stroke"] is None:
            continue                                       # other fills (hatch, solid poché) are not lines
        pens[round(p["width"], 2)] += 1
        long_side = max(bw, bh)
        glyph = long_side < glyph_max and len(pts) > 5      # lettering drawn as outlines: its strokes pair up like thin walls
        for it in p["items"]:
            if it[0] != "l" or glyph:
                continue
            a, b = M(it[1]), M(it[2])
            if abs(a[1] - b[1]) < axis_tol and abs(a[0] - b[0]) > min_seg:
                H.append((round((a[1] + b[1]) / 2, 1), round(min(a[0], b[0]), 1), round(max(a[0], b[0]), 1), round(p["width"], 2)))
            elif abs(a[0] - b[0]) < axis_tol and abs(a[1] - b[1]) > min_seg:
                V.append((round((a[0] + b[0]) / 2, 1), round(min(a[1], b[1]), 1), round(max(a[1], b[1]), 1), round(p["width"], 2)))
        if p["curved"] and p["closed"] and abs(bw - bh) < 0.12 * max(bw, 1) and 300 < bw < 1600:
            circ.append(((x0 + x1) / 2, (y0 + y1) / 2, (bw + bh) / 2, p))
        elif p["fill"] is None and len(p["pts"]) >= 4 and 400 < long_side < 1400 and min(bw, bh) > 0.25 * long_side:
            jump = any(abs(b[1][0] - a[-1][0]) + abs(b[1][1] - a[-1][1]) > 0.01 for a, b in zip(p["items"], p["items"][1:]))
            if not jump and not p["closed"]:               # one connected open chain: a door-swing arc (Bezier or polyline)
                arcs.append([(round(q[0]), round(q[1])) for q in (M(r) for r in flatten(p["items"]))])
        if long_side < 700:
            small.append((x0, y0, x1, y1, p))
    # tag circles: one fixed size, the most common one unless a window is given
    if circ and tag_diam is None:
        hist = collections.Counter(round(c[2] / 20) * 20 for c in circ)
        d0 = hist.most_common(1)[0][0]
        tag_diam = (d0 - 30, d0 + 30)
    tags = []
    for cx, cy, d, p in sorted(circ, key=lambda c: (-c[1], c[0])):
        if not (tag_diam[0] <= d <= tag_diam[1]) or any(abs(cx - t["x"]) < d / 4 and abs(cy - t["y"]) < d / 4 for t in tags):
            continue
        r = d / 2
        strokes = [[(round(q[0] - cx, 1), round(q[1] - cy, 1)) for q in (M(u) for u in flatten(s[4]["items"], 6))]
                   for s in small if s[4] is not p and cx - r < s[0] and s[2] < cx + r and cy - r < s[1] and s[3] < cy + r
                   and max(s[2] - s[0], s[3] - s[1]) < 0.9 * d]
        tags.append(dict(x=round(cx), y=round(cy), d=round(d), strokes=strokes))
    uniq = []                                              # the same mask is drawn several times, and as triangle halves:
    for m in sorted(masks):                                # union the boxes that overlap by more than half of the smaller
        m = list(m)
        for u in uniq[-60:]:
            ix, iy = min(m[2], u[2]) - max(m[0], u[0]), min(m[3], u[3]) - max(m[1], u[1])
            if ix > 0 and iy > 0 and ix * iy > 0.5 * min((m[2] - m[0]) * (m[3] - m[1]), (u[2] - u[0]) * (u[3] - u[1])):
                u[0], u[1], u[2], u[3] = min(m[0], u[0]), min(m[1], u[1]), max(m[2], u[2]), max(m[3], u[3])
                break
        else:
            uniq.append(m)
    uniq = [tuple(round(v) for v in u) for u in uniq]
    cols, grew = [], True                                  # column symbols: cluster the coloured paths that touch (within 60 mm)
    for b in sorted(colraw):
        for u in cols:
            if b[0] <= u[2] + 60 and b[2] >= u[0] - 60 and b[1] <= u[3] + 60 and b[3] >= u[1] - 60:
                u[0], u[1], u[2], u[3] = min(b[0], u[0]), min(b[1], u[1]), max(b[2], u[2]), max(b[3], u[3]); break
        else:
            cols.append(list(b))
    while grew:
        grew = False
        for i, u in enumerate(cols):
            for v in cols[i + 1:]:
                if v[0] <= u[2] + 60 and v[2] >= u[0] - 60 and v[1] <= u[3] + 60 and v[3] >= u[1] - 60:
                    u[0], u[1], u[2], u[3] = min(v[0], u[0]), min(v[1], u[1]), max(v[2], u[2]), max(v[3], u[3]); cols.remove(v); grew = True; break
            if grew:
                break
    cols = [tuple(round(v) for v in u) for u in cols if 80 <= u[2] - u[0] <= 1500 and 80 <= u[3] - u[1] <= 1500]
    return dict(pdf=os.path.basename(str(pdf)), page=page, mm_per_pt=cal.mm_per_pt(), box=box, H=sorted(set(H)), V=sorted(set(V)),
                masks=uniq, cols=cols, arcs=arcs, tags=tags, tag_diam=list(tag_diam) if tag_diam else None,
                pens=sorted(pens.items(), key=lambda kv: -kv[1])[:12])


def load_sheet(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cmd_extract(n):
    from pdf_calibrate import calib
    rgb = tuple(float(v) for v in n.mask_rgb.split(","))
    crgb = [tuple(float(v) for v in c.split(",")) for c in (n.column_rgb or [])]
    sh = extract(n.pdf, n.page, calib(n.cal, n.page), n.box, n.tag_diam, rgb, col_rgbs=crgb)
    with open(n.out, "w", encoding="utf-8") as f:
        json.dump(sh, f)
    sx, sy = sh["mm_per_pt"]
    print(f"{n.out}: H {len(sh['H'])}, V {len(sh['V'])} segments | white masks {len(sh['masks'])} | arcs {len(sh['arcs'])} | "
          f"tag circles {len(sh['tags'])} (diameter {sh['tag_diam']} mm) | column symbols {len(sh['cols'])}"
          + ("" if crgb else " (no --column-rgb given: columns drawn on this sheet are NOT masked)"))
    print(f"scale {sx:.2f} x {sy:.2f} mm/pt | pens (pt: paths) {sh['pens'][:6]}")
    print(f"a pen of {sh['pens'][0][0]} pt prints {sh['pens'][0][0] * sx:.0f} mm wide at this scale: line weight cannot separate a wall from a counter")


# ---------------------------------------------------------------------------------------------- geometry
def merge_runs(A, lat=4.0, gap=15.0):
    """Collinear segments (c within `lat`) that overlap or leave a gap 0..gap become one run.
    Sorted within ONE line only, and the gap has a lower bound: a far segment on the same line must
    not swallow what lies between (a 28 m negative 'gap' merged two walls on RSUD)."""
    lines = []
    for c, s, e in sorted((a[0], a[1], a[2]) for a in A):
        if lines and c - lines[-1][0] <= lat:
            lines[-1][1].append((s, e)); lines[-1][0] = (lines[-1][0] * lines[-1][2] + c) / (lines[-1][2] + 1); lines[-1][2] += 1
        else:
            lines.append([c, [(s, e)], 1])
    out = []
    for c, segs, _n in lines:
        cur = None
        for s, e in sorted(segs):
            if cur and s <= cur[1] + gap:
                cur[1] = max(cur[1], e)
            else:
                if cur:
                    out.append((c, cur[0], cur[1]))
                cur = [s, e]
        if cur:
            out.append((c, cur[0], cur[1]))
    return out


def wall_pairs(A, tmin=95.0, tmax=165.0, min_len=250.0):
    A = sorted(merge_runs([a for a in A if a[2] - a[1] > min_len]))
    out = []
    for i, (c, s, e) in enumerate(A):
        j = i + 1
        while j < len(A) and A[j][0] - c <= tmax:
            if A[j][0] - c >= tmin:
                s2, e2 = max(s, A[j][1]), min(e, A[j][2])
                if e2 - s2 > min_len:
                    out.append(((c + A[j][0]) / 2, s2, e2, A[j][0] - c))
            j += 1
    return out


def gaps_in(s, e, iv, join=60.0, min_gap=200.0):
    """Parts of [s, e] not covered by the intervals."""
    out, p = [], s
    for u, v in sorted(iv):
        if v <= p:
            continue
        if u > p + join:
            out.append((p, min(u, e)))
        p = max(p, v)
        if p >= e:
            break
    if p < e - join:
        out.append((p, e))
    return [g for g in out if g[1] - g[0] > min_gap]


def lat_tol(w, wide, base=40.0):
    return 330.0 if w["kind"] in wide else max(100.0, w["hw"] + base)


def forward(sheet, W, C, tmin, tmax, min_len, wide):
    cands = []
    for k, A in (("H", sheet["H"]), ("V", sheet["V"])):
        for c, s, e, t in wall_pairs(A, tmin, tmax, min_len):
            iv = [(w["s"] - w["hw"], w["e"] + w["hw"]) for w in W if w["k"] == k and abs(w["c"] - c) < lat_tol(w, wide)]
            for g in gaps_in(s, e, iv):
                mid = (g[0] + g[1]) / 2
                px, py = (mid, c) if k == "H" else (c, mid)
                note = "inside a column box" if any(b[0] - 50 <= px <= b[2] + 50 and b[1] - 50 <= py <= b[3] + 50 for b in C) else ""
                cands.append((k, round(c), round(g[0]), round(g[1]), round(t), note))
    out = []                                               # three or more parallel lines give the same wall several times
    for c in sorted(set(cands), key=lambda c: (c[0], c[2], c[1])):
        if not any(o[0] == c[0] and abs(o[1] - c[1]) < 80 and min(o[3], c[3]) - max(o[2], c[2]) > 0.8 * min(o[3] - o[2], c[3] - c[2]) for o in out[-30:]):
            out.append(c)
    return sorted(out)


def cmd_forward(n):
    sheet = load_sheet(n.sheet)
    W, _D, C, _t = read_model(n.model)
    cands = forward(sheet, W, C, n.tmin, n.tmax, n.min_len, set(n.wide.split(",")))
    write_lines(n.out, "idx|H or V|c|from|to|drawn thickness|note   (forward diff: drawn wall pairs the model does not cover)",
                [f"{i}|{k}|{c}|{s}|{e}|{t}|{note}" for i, (k, c, s, e, t, note) in enumerate(cands)])
    tot = sum(c[3] - c[2] for c in cands) / 1000
    print(f"{n.out}: {len(cands)} candidates, {tot:.0f} m. These are line pairs {n.tmin:g}-{n.tmax:g} mm apart, NOT yet walls:")
    print("number them on review tiles (tile --cand), accept by eye, record by coordinates (accept --spec).")


def cmd_accept(n):
    C = read_cands(n.cand)
    acc, un = {}, []
    for t in read_rows(n.spec, 4):
        k, c, a, b = t[0].strip().upper(), float(t[1]), float(t[2]), float(t[3])
        m = [x for x in C if x["k"] == k and abs(x["c"] - c) < n.lat and x["s"] >= min(a, b) - 60 and x["e"] <= max(a, b) + 60]
        if not m:
            un.append("|".join(t[:4]))
        for x in m:
            acc[x["i"]] = x
    write_lines(n.out, "idx|H or V|c|from|to|drawn thickness|note   (accepted candidates)",
                [f"{x['i']}|{x['k']}|{x['c']:g}|{x['s']:g}|{x['e']:g}|{x['t']:g}|{x['note']}" for x in sorted(acc.values(), key=lambda x: x["i"])])
    print(f"{n.out}: {len(acc)} accepted, {sum(x['e'] - x['s'] for x in acc.values()) / 1000:.1f} m")
    for x in sorted(acc.values(), key=lambda x: x["i"]):
        print(f"  {x['i']:>4} {x['k']} c={x['c']:g} {x['s']:g}..{x['e']:g} t={x['t']:g} {x['note']}")
    print(f"specs that matched nothing: {len(un)}" + ("".join("\n  " + u for u in un) if un else ""))


# ---------------------------------------------------------------------------------------------- openings, tags
def openings(sheet, short=(80.0, 320.0), long_=(450.0, 4000.0)):
    out = []
    for x0, y0, x1, y1 in sheet["masks"]:
        a, b = min(x1 - x0, y1 - y0), max(x1 - x0, y1 - y0)
        if short[0] < a < short[1] and long_[0] < b < long_[1]:
            out.append((x0, y0, x1, y1))
    return out


def cmd_openings(n):
    sheet = load_sheet(n.sheet)
    O = openings(sheet, n.short, n.long)
    write_lines(n.out, "idx|x0|y0|x1|y1   (door openings: white masks, long side = jamb to jamb)",
                [f"{i}|{o[0]}|{o[1]}|{o[2]}|{o[3]}" for i, o in enumerate(O)])
    wid = collections.Counter(int(round(max(o[2] - o[0], o[3] - o[1]) / 50) * 50) for o in O)
    print(f"{n.out}: {len(O)} openings of {len(sheet['masks'])} white masks | tag circles on the sheet: {len(sheet['tags'])}")
    print("widths (mm: count):", sorted(wid.items()))
    print("Sliding and vendor doors often have no mask: the difference to the tag count must end up on the not-placed list.")


def cmd_tags(n):
    from PIL import Image, ImageDraw
    sheet = load_sheet(n.sheet)
    T = sheet["tags"]
    old = {(t["x"], t["y"]): t["code"] for t in read_tags(n.out)} if os.path.exists(n.out) else {}
    write_lines(n.out, "idx|x|y|code   (type the code read from the contact sheet; leave blank if unreadable: it still counts)",
                [f"{i}|{t['x']}|{t['y']}|{old.get((t['x'], t['y']), '')}" for i, t in enumerate(T)])
    if n.sheet_png and T:
        cell, cols = 110, 12
        rows = (len(T) + cols - 1) // cols
        im = Image.new("RGB", (cols * cell, rows * (cell + 16)), "white")
        d = ImageDraw.Draw(im)
        for i, t in enumerate(T):
            ox, oy = (i % cols) * cell + cell / 2, (i // cols) * (cell + 16) + cell / 2
            k = (cell - 14) / t["d"]
            d.ellipse([ox - t["d"] * k / 2, oy - t["d"] * k / 2, ox + t["d"] * k / 2, oy + t["d"] * k / 2], outline=(200, 200, 200))
            for s in t["strokes"]:                         # thin redraw: the heavy pen made the glyphs unreadable blobs
                if len(s) > 1:
                    d.line([(ox + p[0] * k, oy - p[1] * k) for p in s], fill=(0, 0, 0), width=1)
            d.text((ox - cell / 2 + 3, oy + cell / 2 - 1), str(i), fill=(200, 0, 0))
        im.save(n.sheet_png)
    kept = sum(1 for t in T if old.get((t["x"], t["y"])))
    print(f"{n.out}: {len(T)} tag circles (diameter {sheet['tag_diam']} mm), {kept} codes kept from the previous file"
          + (f" | contact sheet {n.sheet_png}" if n.sheet_png else ""))


def cmd_match(n):
    O, T, S = read_openings(n.open), read_tags(n.tags), read_schedule(n.schedule)
    cand = []
    for t in T:
        sw = S.get(t["code"], (None,))[0]
        for o in O:
            d = math.hypot(t["x"] - o["c"][0], t["y"] - o["c"][1])
            if d <= n.max_dist:
                cand.append((d + (2.0 * max(0.0, abs(o["w"] - sw) - 150.0) if sw else 0.0), d, t["i"], o["i"]))
    ta, oa = {}, {}
    for _cost, d, ti, oi in sorted(cand):                  # nearest alone put a single door on a double opening (RSUD)
        if ti not in ta and oi not in oa:
            ta[ti] = oi; oa[oi] = (ti, d)
    tag = {t["i"]: t for t in T}
    lines = []
    for o in O:
        ti, d = oa.get(o["i"], (None, 0))
        b = o["b"]
        lines.append(f"{o['i']}|{b[0]:g}|{b[1]:g}|{b[2]:g}|{b[3]:g}|{tag[ti]['code'] if ti is not None else ''}|{'' if ti is None else ti}|{d:.0f}")
    write_lines(n.out, "idx|x0|y0|x1|y1|code|tag idx|tag distance   (openings with their matched tag)", lines)
    by = collections.defaultdict(list)
    for o in O:
        if o["i"] in oa:
            by[tag[oa[o["i"]][0]]["code"] or "(unread)"].append(int(round(o["w"] / 10) * 10))
    print(f"{n.out}: tags {len(T)}, openings {len(O)}, matched {len(oa)}")
    for code in sorted(by):
        sw = S.get(code, (None,))[0]
        odd = [w for w in by[code] if sw and (sw - w > 100 or w - sw > 250)]
        print(f"  {code:<8} schedule {sw or '-'} | drawn {sorted(by[code])}" + (f"   <-- {len(odd)} narrower than the door by > 100 or wider by > 250 mm" if odd else ""))
    far = [(tag[ti]["code"], round(d), oi) for oi, (ti, d) in oa.items() if d > n.far]
    print(f"matches with the tag more than {n.far:g} mm from the opening (check each on a tile): {far}")
    print("tags without an opening (sliding / vendor / in a glazed front?):", [(t["i"], t["code"], t["x"], t["y"]) for t in T if t["i"] not in ta])
    print("openings without a tag:", [(o["i"], round(o["c"][0]), round(o["c"][1]), round(o["w"])) for o in O if o["i"] not in oa])


# ---------------------------------------------------------------------------------------------- doors
def swing(o, arcs):
    """Swing side and hinge jamb of an opening from the door arcs.
    The arc point farthest from the wall line gives the side; its position along the wall gives the hinge
    jamb (that point is the open leaf tip, straight off the hinge).  Returns (side, hinge, leaves):
    side +1 = towards +y (H wall) or +x (V wall); hinge -1 = low-coordinate jamb, +1 = high, 0 = both (double)."""
    b, hor = o["b"], o["hor"]
    c = (b[1] + b[3]) / 2 if hor else (b[0] + b[2]) / 2
    s, e = (b[0], b[2]) if hor else (b[1], b[3])
    tips = []
    for A in arcs:
        best = None
        for p in A:
            al, d = (p[0], p[1] - c) if hor else (p[1], p[0] - c)
            if s - 150 <= al <= e + 150 and 350 < abs(d) < (e - s) + 250 and (best is None or abs(d) > abs(best[0])):
                best = (d, al)
        if best:
            tips.append(best)
    if not tips:
        return 0, 0, 0
    tips.sort(key=lambda t: -abs(t[0]))
    side = 1 if tips[0][0] > 0 else -1
    jambs = {(-1 if abs(al - s) < abs(al - e) else 1) for d, al in tips if (d > 0) == (side > 0)}
    return side, (0 if len(jambs) == 2 else next(iter(jambs))), len(jambs)


def host_wall(o, W, wide):
    k = "H" if o["hor"] else "V"
    b = o["b"]
    c = (b[1] + b[3]) / 2 if o["hor"] else (b[0] + b[2]) / 2
    s, e = (b[0], b[2]) if o["hor"] else (b[1], b[3])
    hit = [w for w in W if w["k"] == k and abs(w["c"] - c) < (330 if w["kind"] in wide else 140) and w["s"] <= s + 40 and w["e"] >= e - 40]
    return min(hit, key=lambda w: abs(w["c"] - c)) if hit else None


def cmd_doors(n):
    sheet, S = load_sheet(n.sheet), read_schedule(n.schedule)
    W, D, _C, _t = read_model(n.model)
    O = read_openings(n.match)
    T = read_tags(n.tags) if n.tags else []
    wide, nohost = set(n.wide.split(",")), set(n.no_host.split(","))
    rows, skipped, conflicts, untagged = [], [], collections.defaultdict(list), 0
    for o in O:
        where = f"{o['c'][0]:.0f},{o['c'][1]:.0f}"
        code = o["code"] if o["tag"] != "" else None
        if any(abs(d["x"] - o["c"][0]) < o["w"] / 2 + 200 and abs(d["y"] - o["c"][1]) < o["w"] / 2 + 200 for d in D):
            skipped.append((code, where, "already has a door in the model")); untagged += not code; continue
        if o["tag"] == "":
            skipped.append((code, where, f"opening {o['w']:.0f} mm without a tag" + (" (cubicle?)" if o["w"] < 700 else ""))); untagged += 1; continue
        if code not in S:
            skipped.append((code, where, "tag not read yet" if not code else "code not in the schedule: read its schedule sheet first")); continue
        h = host_wall(o, W, wide)
        if h is None:
            skipped.append((code, where, f"no single wall covers the {o['w']:.0f} mm opening (run `actions`, then re-export)")); continue
        if h["kind"] in nohost:
            skipped.append((code, where, f"host is a {h['kind']} wall: ask")); continue
        sw, sh, fam = S[code]
        width = sw or round(o["w"] / 50) * 50
        low = []
        if sw is None:
            low.append("width from the drawn opening")
        elif sw - o["w"] > n.wider or o["w"] - sw > 250:    # a door wider than its drawn opening runs into the joined walls
            low.append(f"drawn opening {o['w']:.0f} vs schedule {sw:.0f}"); conflicts[code].append(round(o["w"]))
        if h["e"] - h["s"] < width + 2 * n.end_clear:
            skipped.append((code, where, f"host wall {h['id']} is {h['e'] - h['s']:.0f} mm long, door {width:.0f} + 2 x {n.end_clear:g} does not fit")); continue
        side, hinge, leaves = swing(o, sheet["arcs"])
        if side == 0:
            low.append("swing side not read (no arc: sliding?)")
        if o["td"] > n.far:
            low.append(f"tag {o['td']:.0f} mm from the opening")
        s, e = (o["b"][0], o["b"][2]) if o["hor"] else (o["b"][1], o["b"][3])
        mid = (s + e) / 2
        x, y = (mid, h["c"]) if o["hor"] else (h["c"], mid)
        rows.append(f"{code}|{x:.0f}|{y:.0f}|{'H' if o['hor'] else 'V'}|{h['id']}|{side}|{hinge}|{width:.0f}|{sh or 0:.0f}|{fam}|{o['w']:.0f}|{'; '.join(low)}")
    matched = {o["tag"] for o in O if o["tag"] != ""}
    for t in T:
        if str(t["i"]) not in matched:
            skipped.append((t["code"], f"{t['x']},{t['y']}", "tag without an opening mask (sliding / vendor door, or in a glazed front)"))
    write_lines(n.out, "code|x|y|H or V|host wall id|swing side|hinge jamb|width|height|family|drawn opening|LOW reasons\n"
                       "# swing side +1 = towards +y (H) / +x (V); hinge -1 = low-coordinate jamb, +1 = high, 0 = double leaf",
                rows + [f"# NOT PLACED|{c or ''}|{w}|{r}" for c, w, r in skipped])
    print(f"{n.out}: {len(rows)} doors to place, {len(skipped)} not placed (each listed with its reason), LOW {sum(1 for r in rows if r.split('|')[11])}")
    import re
    for r, k in sorted(collections.Counter(re.sub(r"\d+", "N", s[2].split(":")[0].split(" (")[0])[:70] for s in skipped).items(), key=lambda kv: -kv[1]):
        print(f"  not placed {k:>3}  {r}")
    if conflicts:
        print("ONE QUESTION for the user before placing (schedule width against the drawn opening):")
        for code in sorted(conflicts):
            print(f"  {code}: schedule {S[code][0]:.0f}, drawn {sorted(conflicts[code])} ({len(conflicts[code])} doors)")
    if T:
        listed = len(skipped) - untagged
        print(f"Gate W3: tags {len(T)} | to place {len(rows)} + listed as not placed {listed} (incl. already in the model) = {len(rows) + listed} "
              f"-> {'balanced' if len(rows) + listed == len(T) else 'NOT BALANCED: find the missing tags'} | plus {untagged} untagged openings listed")


# ---------------------------------------------------------------------------------------------- reverse
def reverse(sheet, W, O, interior, min_gap=350.0, face_tol=50.0, dup_gap=260.0):
    L = {"H": [tuple(a[:3]) for a in sheet["H"]], "V": [tuple(a[:3]) for a in sheet["V"]]}
    unsup, faces, dups = [], [], []
    for w in W:
        if w["k"] is None or w["kind"] not in interior:
            continue
        k, c, s, e = w["k"], w["c"], w["s"], w["e"]
        A = [a for a in L[k] if a[2] > s and a[1] < e and abs(a[0] - c) <= w["hw"] + 75]
        iv = [(a[1] - 60, a[2] + 60) for a in A]
        for o in O:
            b = o["b"]
            if k == "H" and o["hor"] and abs((b[1] + b[3]) / 2 - c) < 200:
                iv.append((b[0] - 80, b[2] + 80))
            if k == "V" and not o["hor"] and abs((b[0] + b[2]) / 2 - c) < 200:
                iv.append((b[1] - 80, b[3] + 80))
        g = [(round(p), round(q)) for p, q in gaps_in(s, e, iv, join=0.0, min_gap=min_gap - 1)]
        if g:
            unsup.append((w, g))
        if e - s >= 300:
            def cov(f):
                x, t = s, 0.0
                for u, v in sorted((max(s, a[1]), min(e, a[2])) for a in L[k] if a[2] > s and a[1] < e and abs(a[0] - f) <= face_tol):
                    if v > x:
                        t += v - max(u, x); x = v
                return t / (e - s)
            c1, c2 = cov(c - w["hw"]), cov(c + w["hw"])
            if max(c1, c2) < 0.5:
                faces.append((w, round(min(c1, c2), 2), round(max(c1, c2), 2)))
    S = [w for w in W if w["k"]]
    for i, a in enumerate(S):
        for b in S[i + 1:]:
            if a["k"] == b["k"] and abs(a["c"] - b["c"]) < dup_gap and min(a["e"], b["e"]) - max(a["s"], b["s"]) > 250:
                if a["kind"] in interior or b["kind"] in interior:
                    dups.append((a, b, round(abs(a["c"] - b["c"])), round(min(a["e"], b["e"]) - max(a["s"], b["s"]))))
    return unsup, faces, dups


def cmd_reverse(n):
    sheet = load_sheet(n.sheet)
    W, _D, _C, _t = read_model(n.model)
    O = read_openings(n.open) if n.open else [dict(b=tuple(m), hor=(m[2] - m[0]) > (m[3] - m[1])) for m in openings(sheet)]
    interior = set(n.interior.split(","))
    unsup, faces, dups = reverse(sheet, W, O, interior, n.min_gap)
    lines = []
    for w, g in sorted(unsup, key=lambda u: -sum(q - p for p, q in u[1])):
        for p, q in g:
            lines.append(f"UNSUPPORTED|{w['id']}|{w['mark']}|{w['k']}|{w['c']:.0f}|{p}|{q}|{q - p} mm of wall {w['s']:.0f}..{w['e']:.0f} has no drawn line and no opening mask")
    for w, lo, hi in sorted(faces, key=lambda f: f[2]):
        lines.append(f"FACES|{w['id']}|{w['mark']}|{w['k']}|{w['c']:.0f}|{w['s']:.0f}|{w['e']:.0f}|faces on a drawn line {lo:.0%} and {hi:.0%}: off its line, or not drawn")
    for a, b, d, ov in dups:
        lines.append(f"PARALLEL|{a['id']}|{a['mark']}|{a['k']}|{a['c']:.0f}|{max(a['s'], b['s']):.0f}|{min(a['e'], b['e']):.0f}|{d} mm beside wall {b['id']} ({b['kind']}, {b['mark']}) over {ov} mm")
    write_lines(n.out, "check|wall id|mark|H or V|c|from|to|finding   (reverse diff: modelled but not drawn)", lines)
    tested = sum(1 for w in W if w["k"] and w["kind"] in interior)
    skipped = collections.Counter(w["kind"] + ("" if w["k"] else " (not axis-aligned)") for w in W if not (w["k"] and w["kind"] in interior))
    print(f"{n.out}: tested {tested} straight walls of kinds {sorted(interior)}; NOT tested: {dict(skipped)}")
    print(f"  unsupported stretches >= {n.min_gap:g} mm: {sum(len(g) for _w, g in unsup)} on {len(unsup)} walls, {sum(q - p for _w, g in unsup for p, q in g) / 1000:.1f} m")
    print(f"  both faces under 50 % on a drawn line: {len(faces)} of {tested}")
    print(f"  parallel walls closer than 260 mm: {len(dups)}")
    print("Each hit is an undrawn wall, a wall too long, a wall through an open passage, a door not yet placed, or a wall")
    print("modelled on one face of a thick wall. Read a decision tile per hit and measure the drawn wall end before cutting.")


# ---------------------------------------------------------------------------------------------- tablecheck
def tablecheck(sheet, W, C, O, col_pad=130.0, col_len=900.0, col_frac=0.6, min_support=0.5, same_gap=120.0, min_gap=350.0):
    """Gate W0, on the wall TABLE before anything is placed (same row format as the export).
    COLUMN   a short row lying inside a structural column box + its casing: a column drawn, not a wall
    UNDRAWN  less than `min_support` of the row (outside column boxes and opening masks) has a drawn line
    SAMEKIND two rows of the SAME kind, parallel, closer than `same_gap`: one wall detected twice, or two
             layers of a build-up given one type (read the hatch under each row's own line)
    GAP      a stretch with no drawn line and no opening mask: a wall bridged across something that is
             not a drawn door or window (equipment, lockers, an open passage, a column box)
    BRIN Laboratorium 2026-12-15: 357 + 8 of 927 placed rows were COLUMN / UNDRAWN, 39 SAMEKIND."""
    L = {"H": [tuple(a[:3]) for a in sheet["H"]], "V": [tuple(a[:3]) for a in sheet["V"]]}
    out = []
    S = [w for w in W if w["k"]]
    colrows = set()
    for w in S:
        k, c, s, e = w["k"], w["c"], w["s"], w["e"]
        inside = []
        for b in C:
            lo, hi = (b[0], b[2]) if k == "H" else (b[1], b[3])
            plo, phi = (b[1], b[3]) if k == "H" else (b[0], b[2])
            if plo - col_pad <= c <= phi + col_pad and hi + col_pad > s and lo - col_pad < e:
                inside.append((max(s, lo - col_pad), min(e, hi + col_pad)))
        incol = (e - s) - sum(q - p for p, q in gaps_in(s, e, inside, join=0.0, min_gap=0.0)) if inside else 0.0
        if e - s < col_len and incol >= col_frac * (e - s):
            out.append(("COLUMN", w, s, e, f"{incol / (e - s):.0%} of this {e - s:.0f} mm row lies in a column box + {col_pad:g} mm: a column or its casing, not a wall"))
            colrows.add(id(w))
            continue
        iv = [(a[1] - 60, a[2] + 60) for a in L[k] if a[2] > s and a[1] < e and abs(a[0] - c) <= w["hw"] + 75]
        op = []
        for o in O:
            b = o["b"]
            if k == "H" and o["hor"] and abs((b[1] + b[3]) / 2 - c) < 200:
                op.append((b[0] - 80, b[2] + 80))
            if k == "V" and not o["hor"] and abs((b[0] + b[2]) / 2 - c) < 200:
                op.append((b[1] - 80, b[3] + 80))
        free = gaps_in(s, e, inside + op, join=0.0, min_gap=0.0)          # the part that must be drawn
        need = sum(q - p for p, q in free)
        bare = [g for p, q in free for g in gaps_in(p, q, iv, join=0.0, min_gap=0.0)]
        nb = sum(q - p for p, q in bare)
        if need > 200 and nb > (1 - min_support) * need:
            out.append(("UNDRAWN", w, s, e, f"{1 - nb / need:.0%} of the row is on a drawn line (outside column boxes and openings): no wall is drawn here"))
            continue
        for p, q in bare:
            if q - p >= min_gap:
                out.append(("GAP", w, p, q, f"{q - p:.0f} mm with no drawn line and no opening mask: end the wall here unless a door or window is DRAWN in the gap"))
    S = [w for w in S if id(w) not in colrows]
    for i, a in enumerate(S):
        for b in S[i + 1:]:
            ov = min(a["e"], b["e"]) - max(a["s"], b["s"])
            if a["k"] == b["k"] and a["kind"] == b["kind"] and abs(a["c"] - b["c"]) < same_gap and ov > 150:
                out.append(("SAMEKIND", a, max(a["s"], b["s"]), min(a["e"], b["e"]),
                            f"{abs(a['c'] - b['c']):.0f} mm beside row {b['id']} ({b['mark']}), both {a['kind']}: one wall twice, or two layers with one type"))
    return out


def cmd_tablecheck(n):
    sheet = load_sheet(n.sheet)
    W, _D, C, _t = read_model(n.table)
    if n.columns:
        C = read_model(n.columns)[2]
    nstr = len(C)
    C = list(C) + [tuple(c) for c in sheet.get("cols", [])]
    O = read_openings(n.open) if n.open else [dict(b=tuple(m), hor=(m[2] - m[0]) > (m[3] - m[1])) for m in openings(sheet)]
    res = tablecheck(sheet, W, C, O, n.col_pad, n.col_len, 0.6, n.min_support, n.same_gap, n.min_gap)
    order = {"COLUMN": 0, "UNDRAWN": 1, "SAMEKIND": 2, "GAP": 3}
    lines = [f"{t}|{w['id']}|{w['mark']}|{w['k']}|{w['c']:.0f}|{p:.0f}|{q:.0f}|{msg}" for t, w, p, q, msg in sorted(res, key=lambda r: (order[r[0]], r[1]["mark"]))]
    write_lines(n.out, "check|row id|mark|H or V|c|from|to|finding   (table check, gate W0: before placing)", lines)
    cnt = collections.Counter(r[0] for r in res)
    rows = {t: len({r[1]["id"] for r in res if r[0] == t}) for t in order}
    straight = sum(1 for w in W if w["k"])
    print(f"{n.out}: {straight} straight rows tested against {len(C)} column boxes ({nstr} from the model and its links, {len(C) - nstr} drawn on the sheet), {len(O)} opening masks; NOT tested: {len(W) - straight} rows at an angle or curved")
    print(f"  COLUMN   {rows['COLUMN']} rows   (delete from the table: columns and casings are not walls)")
    print(f"  UNDRAWN  {rows['UNDRAWN']} rows   (delete, or show the drawn wall on a detail tile)")
    print(f"  SAMEKIND {cnt['SAMEKIND']} pairs  (read the hatch under each row at 3-5 mm/px: retype one, or delete one)")
    print(f"  GAP      {cnt['GAP']} stretches on {rows['GAP']} rows (keep only where a door or window is drawn in the gap; else cut the row)")
    if not C:
        print("  NO COLUMN BOXES: export the level first (export_level.cs writes C rows from the model and its links), pass --columns,")
        print("  or extract the sheet with --column-rgb (the colour of the drawn column symbols).")
    bad = rows["COLUMN"] + rows["UNDRAWN"] + cnt["SAMEKIND"]
    if bad or not C:
        print("GATE W0 FAILED: do not place this table. Fix the rows, write a new table file, run tablecheck again.")
        if not n.no_fail:
            sys.exit(2)
    else:
        print(f"GATE W0 passed{' with ' + str(cnt['GAP']) + ' gaps to read on tiles' if cnt['GAP'] else ''}. Pilot one wall next.")


# ---------------------------------------------------------------------------------------------- actions
def cmd_actions(n):
    W, D, _C, _t = read_model(n.model)
    wide = set(n.wide.split(","))
    S = [dict(k=w["k"], c=w["c"], s=w["s"], e=w["e"], id=w["id"], hw=w["hw"], kind=w["kind"]) for w in W if w["k"]]
    old = {x["id"]: (x["s"], x["e"]) for x in S}
    N = [dict(k=c["k"], c=c["c"], s=c["s"], e=c["e"], id=None, hw=c["t"] / 2, kind=n.new_kind, low="") for c in (read_cands(n.acc) if n.acc else [])]
    N.sort(key=lambda x: (x["k"], x["c"], x["s"]))
    merged = []
    for x in N:                                            # same line, overlap or a gap of 0..200 only
        m = merged[-1] if merged else None
        if m and m["k"] == x["k"] and abs(m["c"] - x["c"]) < 60 and -1e9 < x["s"] - m["e"] < 200 and x["s"] >= m["s"]:
            m["e"] = max(m["e"], x["e"])
        else:
            merged.append(x)
    N = merged

    def perp(x, end, reach=320.0):
        v, best = x[end], None
        for o in S + N:
            if o is x or o["k"] == x["k"]:
                continue
            if o["s"] - 250 <= x["c"] <= o["e"] + 250 and abs(o["c"] - v) <= reach and (best is None or abs(o["c"] - v) < abs(best["c"] - v)):
                best = o
        return best

    for x in N:
        for end in ("s", "e"):
            col = [o for o in S if o["k"] == x["k"] and abs(o["c"] - x["c"]) < 130 and abs((o["e"] if end == "s" else o["s"]) - x[end]) < 300]
            if col:
                x[end] = col[0]["e"] if end == "s" else col[0]["s"]; x["c"] = col[0]["c"]
                continue
            p = perp(x, end)
            if p:
                x[end] = p["c"]
    ext, status = {}, collections.Counter()
    for o in (read_openings(n.open) if n.open else []):
        b = o["b"]
        k = "H" if o["hor"] else "V"
        c = (b[1] + b[3]) / 2 if o["hor"] else (b[0] + b[2]) / 2
        s, e = (b[0], b[2]) if o["hor"] else (b[1], b[3])
        if any(abs(d["x"] - o["c"][0]) < o["w"] / 2 + 200 and abs(d["y"] - o["c"][1]) < o["w"] / 2 + 200 for d in D):
            status["has a door"] += 1; continue
        if not o["code"] and o["w"] < 700:
            status["small untagged (cubicle?): left"] += 1; continue
        L = [x for x in S + N if x["k"] == k and abs(x["c"] - c) < (330 if x["kind"] in wide else 140)]
        if any(x["s"] <= s + 40 and x["e"] >= e - 40 for x in L):
            status["covered by one wall"] += 1; continue
        if any(x["kind"] == "CW" for x in L if x["s"] < e + 450 and x["e"] > s - 450):
            status["in a curtain wall: left"] += 1; continue
        left = [x for x in L if s - 450 <= x["e"] < e - 40]
        right = [x for x in L if s + 40 < x["s"] <= e + 450]
        left = max(left, key=lambda x: x["e"]) if left else None
        right = min(right, key=lambda x: x["s"]) if right else None
        if left and right:
            left["e"] = right["s"]; status["bridged (one wall end extended to the next wall)"] += 1
            if left["id"]:
                ext[(left["id"], "e")] = right["s"]
        elif left or right:
            x = left or right
            if x["e"] < e - 40:
                x["e"] = e; p = perp(x, "e", 350.0)
                if p:
                    x["e"] = p["c"]
                if x["id"]:
                    ext[(x["id"], "e")] = x["e"]
            if x["s"] > s + 40:
                x["s"] = s; p = perp(x, "s", 350.0)
                if p:
                    x["s"] = p["c"]
                if x["id"]:
                    ext[(x["id"], "s")] = x["s"]
            status["extended across the opening"] += 1
        else:
            x = dict(k=k, c=c, s=s - 60, e=e + 60, id=None, hw=n.new_hw, kind=n.new_kind, low=f"LOW: no collinear wall at the {o['code'] or 'untagged'} opening")
            for end in ("s", "e"):
                p = perp(x, end)
                if p:
                    x[end] = p["c"]
            N.append(x); status["new wall piece (nothing collinear)"] += 1
    lines, dropped, kept = [], 0, []
    for x in N:
        if x["e"] - x["s"] < 250:
            lines.append(f"DROP|{x['k']}|{x['c']:.0f}|{x['s']:.0f}|{x['e']:.0f}|shorter than 250 mm after snapping"); dropped += 1; continue
        dup = [o for o in S + kept if o["k"] == x["k"] and abs(o["c"] - x["c"]) < 260 and min(o["e"], x["e"]) - max(o["s"], x["s"]) > 250]
        if dup:                                            # 4 duplicates were created beside walls modelled on the other face (RSUD)
            o = dup[0]
            lines.append(f"DROP|{x['k']}|{x['c']:.0f}|{x['s']:.0f}|{x['e']:.0f}|{abs(o['c'] - x['c']):.0f} mm beside "
                         + (f"wall {o['id']} ({o['kind']})" if o["id"] else "another new wall") + ": the same drawn wall modelled on its other face? decide on a tile")
            dropped += 1; continue
        kept.append(x)
        lines.append(f"NEW|{x['k']}|{x['c']:.0f}|{x['s']:.0f}|{x['e']:.0f}|{2 * x['hw']:.0f}|{x['low']}")
    for (i, end), v in sorted(ext.items()):
        o = old[i][0] if end == "s" else old[i][1]
        if abs(v - o) > 20:
            lines.append(f"EXT|{i}|{end}|{o:.0f}|{v:.0f}|move the {'low' if end == 's' else 'high'}-coordinate end of the wall")
    write_lines(n.out, "NEW|H or V|c|from|to|thickness|LOW    EXT|wall id|s or e|old|new|note    DROP|H or V|c|from|to|reason", lines)
    print(f"{n.out}: new walls {len(kept)} ({sum(x['e'] - x['s'] for x in kept) / 1000:.1f} m), extensions {sum(1 for l in lines if l.startswith('EXT'))}, "
          f"dropped by the pre-check {dropped}")
    for k, v in status.most_common():
        print(f"  openings: {v:>3} {k}")
    print("Pilot one, verify in a separate call, then batches of about 30. Re-export and re-run both diffs after each batch.")


# ---------------------------------------------------------------------------------------------- baseline
def cmd_baseline(n):
    W, D, C, title = read_model(n.model)
    print(title or n.model)
    print("walls by kind:", dict(collections.Counter(w["kind"] for w in W)), "| total", len(W),
          "| not axis-aligned or curved (not diffed):", sum(1 for w in W if not w["k"]))
    print("doors by type:", dict(collections.Counter(d["type"] for d in D)), "| total", len(D))
    if n.tags:
        T = read_tags(n.tags)
        print(f"door tags on the sheet: {len(T)} (codes read: {sum(1 for t in T if t['code'])}) | doors in the model: {len(D)} | difference: {len(T) - len(D)}")
    print("Record these numbers in the project log before changing anything (gate W1).")


# ---------------------------------------------------------------------------------------------- tiles
def tile(pdf, page, cal, box, mmpx=12.0, W=(), D=(), cands=(), opens=(), tags=(), ids=False, overview=False, hinge_sign=1, swing_sign=1):
    import pdfio
    from PIL import Image, ImageDraw, ImageFont
    if mmpx > MAX_MMPX and not overview:
        raise SystemExit(f"{mmpx:g} mm/px is too coarse to accept or reject a wall (limit {MAX_MMPX:g}; a 126 mm wall would be "
                         f"{126 / mmpx:.0f} px). Use a smaller box or --grid, or --overview for orientation only.")
    x0, y0, x1, y1 = min(box[0], box[2]), min(box[1], box[3]), max(box[0], box[2]), max(box[1], box[3])
    sx, _sy = cal.mm_per_pt()
    dpi = 72.0 * sx / mmpx
    k = dpi / 72.0
    cor = [cal.to_pt(x, y) for x in (x0, x1) for y in (y0, y1)]
    clip = (min(c[0] for c in cor), min(c[1] for c in cor), max(c[0] for c in cor), max(c[1] for c in cor))
    pg = pdfio.Page(pdf, page)
    im = pg.render(dpi, clip=clip).convert("RGB")
    pg.close()
    ox, oy = max(0.0, clip[0]) * k, max(0.0, clip[1]) * k
    P = lambda x, y: (cal.to_pt(x, y)[0] * k - ox, cal.to_pt(x, y)[1] * k - oy)
    try:
        font = ImageFont.load_default(size=max(12, im.size[0] // 95))
    except TypeError:
        font = ImageFont.load_default()
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    near = lambda x, y, pad=600: x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad
    for w in W:
        a, b = w["a"], w["b"]
        if w["L"] < 1 or max(a[0], b[0]) < x0 - 500 or min(a[0], b[0]) > x1 + 500 or max(a[1], b[1]) < y0 - 500 or min(a[1], b[1]) > y1 + 500:
            continue
        ux, uy = (b[0] - a[0]) / w["L"], (b[1] - a[1]) / w["L"]
        nx, ny = -uy * w["hw"], ux * w["hw"]
        c = KIND_RGB.get(w["kind"], (255, 0, 0))
        d.polygon([P(a[0] - nx, a[1] - ny), P(b[0] - nx, b[1] - ny), P(b[0] + nx, b[1] + ny), P(a[0] + nx, a[1] + ny)], fill=c + (70,), outline=c + (255,))
        if ids:
            d.text(P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), w["id"][-4:], fill=(0, 0, 160, 255), font=font, anchor="mm")
    for dr in D:
        if not near(dr["x"], dr["y"]):
            continue
        q = P(dr["x"], dr["y"])
        if dr["h"] and dr["w"]:                            # bar jamb to jamb + a tick from the hinge towards the swing side
            hx, hy, fx, fy, hw = dr["h"][0], dr["h"][1], dr["f"][0], dr["f"][1], dr["w"] / 2
            a = (dr["x"] - hx * hw, dr["y"] - hy * hw); b = (dr["x"] + hx * hw, dr["y"] + hy * hw)
            d.line([P(*a), P(*b)], fill=(0, 170, 0, 255), width=7)
            h = b if hinge_sign > 0 else a
            d.line([P(*h), P(h[0] + swing_sign * fx * 2 * hw, h[1] + swing_sign * fy * 2 * hw)], fill=(0, 120, 255, 255), width=3)
        else:
            r = font.size
            d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], outline=(0, 170, 0, 255), width=4)
        d.text((q[0], q[1] - font.size * 1.4), dr["type"], fill=(0, 110, 0, 255), font=font, anchor="mm", stroke_width=2, stroke_fill=(255, 255, 255, 255))
    for c in cands:
        a, b = ((c["s"], c["c"]), (c["e"], c["c"])) if c["k"] == "H" else ((c["c"], c["s"]), (c["c"], c["e"]))
        if not (near(*a, pad=0) or near(*b, pad=0) or near((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, pad=0)):
            continue
        d.line([P(*a), P(*b)], fill=(0, 0, 255, 255), width=4)
        m = P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d.text((m[0] + 3, m[1] - 3), str(c["i"]), fill=(0, 0, 230, 255), font=font, anchor="lb", stroke_width=3, stroke_fill=(255, 255, 0, 255))
    for o in opens:
        b = o["b"]
        if not near(*o["c"]):
            continue
        col = (0, 150, 0, 255) if o.get("code") else (255, 0, 255, 255)
        p, q = P(b[0], b[3]), P(b[2], b[1])
        d.rectangle([min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])], outline=col, width=3)
        d.text(P(*o["c"]), o.get("code") or f"?{o['i']}", fill=col, font=font, anchor="mm", stroke_width=2, stroke_fill=(255, 255, 255, 255))
    for t in tags:
        if near(t["x"], t["y"], pad=0):
            d.text(P(t["x"], t["y"]), t["code"] or f"#{t['i']}", fill=(220, 0, 220, 255), font=font, anchor="mm", stroke_width=2, stroke_fill=(255, 255, 255, 255))
    im.paste(ov, mask=ov.split()[3])
    d = ImageDraw.Draw(im)
    step = 1000 if (x1 - x0) <= 30000 else 5000
    v = math.ceil(x0 / step) * step
    while v < x1:                                          # labels CENTRED on their tick (anchor mt / lm)
        X = P(v, y0)[0]
        d.line([(X, 0), (X, 10)], fill=(200, 0, 200), width=2); d.text((X, 12), f"{v / 1000:g}", fill=(200, 0, 200), font=font, anchor="mt")
        v += step
    v = math.ceil(y0 / step) * step
    while v < y1:
        Y = P(x0, v)[1]
        d.line([(0, Y), (10, Y)], fill=(200, 0, 200), width=2); d.text((12, Y), f"{v / 1000:g}", fill=(200, 0, 200), font=font, anchor="lm")
        v += step
    label = f"{mmpx:g} mm/px | ruler in m | {x0 / 1000:g},{y0 / 1000:g} .. {x1 / 1000:g},{y1 / 1000:g}"
    if overview and mmpx > MAX_MMPX:
        label = "ORIENTATION ONLY - too coarse to accept or reject a wall | " + label
    d.text((im.size[0] - 6, im.size[1] - 6), label, fill=(200, 0, 200), font=font, anchor="rb", stroke_width=2, stroke_fill=(255, 255, 255))
    return im


def cmd_tile(n):
    from pdf_calibrate import calib
    cal = calib(n.cal, n.page)
    W, D = ([], [])
    if n.model:
        W, D, _C, _t = read_model(n.model)
    kw = dict(W=W, D=D, cands=read_cands(n.cand) if n.cand else [], opens=read_openings(n.open) if n.open else [],
              tags=read_tags(n.tags) if n.tags else [], ids=n.ids, overview=n.overview, hinge_sign=n.hinge_sign, swing_sign=n.swing_sign)
    x0, y0, x1, y1 = n.box
    if not n.grid:
        im = tile(n.pdf, n.page, cal, n.box, n.mmpx, **kw)
        im.save(n.out)
        print(f"{n.out} {im.size[0]}x{im.size[1]} px at {n.mmpx:g} mm/px")
        return
    base, ext = os.path.splitext(n.out)
    nx, ny = max(1, math.ceil((x1 - x0) / n.grid)), max(1, math.ceil((y1 - y0) / n.grid))
    pad = n.grid * 0.04
    man = []
    for r in range(ny):
        for c in range(nx):
            b = (x0 + c * n.grid - pad, y1 - (r + 1) * n.grid - pad, x0 + (c + 1) * n.grid + pad, y1 - r * n.grid + pad)
            name = f"{base}_r{r + 1}c{c + 1}{ext}"
            im = tile(n.pdf, n.page, cal, b, n.mmpx, **kw)
            im.save(name)
            print(f"{name} {im.size[0]}x{im.size[1]} px | box {b[0]:.0f} {b[1]:.0f} {b[2]:.0f} {b[3]:.0f}")
            man.append(f"{os.path.basename(name)}|{b[0]:.0f}|{b[1]:.0f}|{b[2]:.0f}|{b[3]:.0f}|")
    write_lines(base + "_tiles.txt", f"tile|x0|y0|x1|y1|read: what differs, or 'as drawn'   (model {os.path.basename(n.model) if n.model else '-'}, {n.mmpx:g} mm/px; gate W4 is open while a line is empty)", man)
    print(f"{nx * ny} review tiles at {n.mmpx:g} mm/px: read EVERY one after the last change (gate W4) and fill {base}_tiles.txt, one line per tile.")


# ---------------------------------------------------------------------------------------------- selftest
def make_test_sheet(path):
    """Synthetic 1:100 plan.  Scale 100/2.8346 mm per pt; plan origin at pt (100, 700), y up.
    Walls drawn as line pairs 120 mm apart; one door (mask + arc + tag circle), one sliding door
    (tag, no mask), a counter (pair, not a wall), a single-line partition."""
    from reportlab.pdfgen import canvas  # type: ignore
    S = 72 / 25.4 / 100                                    # pt per mm
    c = canvas.Canvas(path, pagesize=(700, 800))
    X = lambda x: 100 + x * S
    Y = lambda y: 100 + y * S                              # reportlab y is up: bottom-left origin
    c.setLineWidth(0.72)

    def pair(k, cc, s, e, t=120):
        for off in (-t / 2, t / 2):
            if k == "H":
                c.line(X(s), Y(cc + off), X(e), Y(cc + off))
            else:
                c.line(X(cc + off), Y(s), X(cc + off), Y(e))

    pair("H", 0, 0, 12000); pair("H", 8000, 0, 12000); pair("V", 0, 0, 8000); pair("V", 12000, 0, 8000)   # room box
    pair("V", 6000, 0, 8000)                               # partition with the door
    pair("H", 4000, 6000, 9000)                            # drawn wall that the model lacks
    pair("H", 2000, 1000, 3000, t=140)                     # a counter: a pair, but not a wall
    c.line(X(9000), Y(4000), X(9000), Y(8000))             # single-line partition
    c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(1, 1, 1)
    for _ in range(2):                                     # mask drawn twice, as CAD exports do
        c.rect(X(5940), Y(2000), 120 * S, 900 * S, stroke=1, fill=1)
    c.setStrokeColorRGB(0, 0, 0)
    c.setFillColorRGB(1, 0, 1); c.rect(X(2000), Y(5800), 400 * S, 400 * S, stroke=0, fill=1)   # a steel column symbol...
    c.line(X(1950), Y(6230), X(2450), Y(6230)); c.line(X(1950), Y(6350), X(2450), Y(6350))      # ...and one side of its casing box
    p = c.beginPath()                                      # door leaf arc: hinge at (6000, 2000), swings to +x
    p.moveTo(X(6000), Y(2900)); kap = 0.5523 * 900
    p.curveTo(X(6000 + kap), Y(2900), X(6900), Y(2000 + kap), X(6900), Y(2000))
    c.drawPath(p, stroke=1, fill=0)
    c.setLineWidth(0.12)
    for tx, ty in ((5200, 2450), (9500, 6000)):            # tag circles (the second has no mask: a sliding door)
        c.circle(X(tx), Y(ty), 450 * S, stroke=1, fill=0)
        c.setLineWidth(0.72); c.line(X(tx - 150), Y(ty - 150), X(tx - 150), Y(ty + 150)); c.setLineWidth(0.12)
    c.save()
    return S


def selftest():
    import pdfio
    from pdf_calibrate import Calibration
    d = tempfile.mkdtemp()
    pdf = os.path.join(d, "t.pdf")
    S = make_test_sheet(pdf)
    cal = Calibration([(100, 0), (100 + 12000 * S, 12000)], [(700, 0), (700 - 8000 * S, 8000)])   # page height 800: top-origin y
    model = os.path.join(d, "model.txt")
    with open(model, "w") as f:
        f.write("# selftest\n"
                "W|1|0|0|12000|0|120|EX|L|S|0\nW|2|0|8000|12000|8000|120|EX|L|N|0\nW|3|0|0|0|8000|120|EX|L|W|0\nW|4|12000|0|12000|8000|120|EX|L|E|0\n"
                "W|5|6000|0|6000|2000|120|IN|L|P-a|0\n"            # stops at the door jamb (literal gap)
                "W|6|6000|2900|6000|8000|120|IN|L|P-b|0\n"
                "W|7|3000|5000|3000|7000|120|IN|L|INVENTED|0\n"     # no drawn wall at all
                "W|8|6200|3000|6200|7000|120|IN|L|DUPLICATE|0\n"    # 200 mm beside wall 6
                "W|9|6000|4000|10500|4000|120|IN|L|TOO-LONG|0\n")   # drawn 6000..9000 only
    table = os.path.join(d, "table.txt")
    with open(table, "w") as f:
        f.write(open(model).read()
                + "W|10|1950|6290|2450|6290|120|IN|L|CASING|0\n"     # the casing of the steel column, detected as a wall
                + "W|11|6100|3000|6100|7000|120|IN|L|LAYER2|0\n")    # 100 mm beside wall 6, same kind: one wall twice
    ok = 0
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be; pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        sh = extract(pdf, 1, cal, col_rgbs=[(1.0, 0.0, 1.0)])
        assert len(sh["cols"]) == 1 and abs(sh["cols"][0][0] - 2000) < 15, sh["cols"]
        assert len(sh["masks"]) == 1 and len(sh["tags"]) == 2 and len(sh["arcs"]) == 1, (be, len(sh["masks"]), len(sh["tags"]), len(sh["arcs"]))
        assert all(len(t["strokes"]) == 1 for t in sh["tags"]), [len(t["strokes"]) for t in sh["tags"]]
        W, D, C, _t = read_model(model)
        O = openings(sh)
        assert len(O) == 1 and abs((O[0][3] - O[0][1]) - 900) < 15, O
        # forward on a model without wall 9: the drawn H wall at y=4000 and the counter are both candidates
        cands = forward(sh, [w for w in W if w["id"] != "9"], C, 95, 165, 250, {"EX", "RC"})
        assert any(c[0] == "H" and abs(c[1] - 4000) < 5 for c in cands) and any(abs(c[1] - 2000) < 5 for c in cands), cands
        assert not any(c[0] == "V" and abs(c[1] - 6000) < 5 and c[3] - c[2] > 1000 for c in cands), cands
        # merge must not let a far collinear run swallow the gap
        assert merge_runs([(0, 0, 1000), (0, 29000, 30000)]) == [(0, 0, 1000), (0, 29000, 30000)]
        Od = [dict(i=0, b=O[0], hor=False, w=900.0, t=120.0, c=((O[0][0] + O[0][2]) / 2, (O[0][1] + O[0][3]) / 2), code="P2", tag="0", td=800.0)]
        unsup, faces, dups = reverse(sh, W, Od, {"IN"})
        got = {w["mark"]: g for w, g in unsup}
        assert "INVENTED" in got and "TOO-LONG" in got and "P-a" not in got and "P-b" not in got, got
        assert abs(got["TOO-LONG"][0][0] - 9000) < 80 and abs(got["TOO-LONG"][0][1] - 10500) < 5, got["TOO-LONG"]
        assert [w["mark"] for w, _lo, _hi in faces] == ["INVENTED"] or {w["mark"] for w, _l, _h in faces} == {"INVENTED", "DUPLICATE"}, faces
        assert any({a["mark"], b["mark"]} == {"P-b", "DUPLICATE"} for a, b, _d, _o in dups), dups
        # table check (gate W0): the planted BRIN faults on top of the same table
        Wt = read_model(table)[0]
        tc = collections.defaultdict(set)
        for t, w, _p, _q, _m in tablecheck(sh, Wt, [tuple(b) for b in sh["cols"]], Od):
            tc[t].add(w["mark"])
        assert tc["COLUMN"] == {"CASING"}, tc
        assert "INVENTED" in tc["UNDRAWN"] and not tc["UNDRAWN"] & {"S", "N", "W", "E", "P-a", "P-b", "LAYER2"}, tc
        assert "P-b" in tc["SAMEKIND"] and tc["GAP"] == {"TOO-LONG"}, tc
        side, hinge, leaves = swing(Od[0], sh["arcs"])
        assert (side, hinge, leaves) == (1, -1, 1), (side, hinge, leaves)   # swings to +x, hinge at the low-y jamb
        assert host_wall(Od[0], W, {"EX", "RC"}) is None                    # no wall runs through the opening yet
        im = tile(pdf, 1, cal, (4000, 1000, 8000, 5000), 10.0, W=W, D=D)
        assert abs(im.size[0] - 400) <= 3, im.size
        try:
            tile(pdf, 1, cal, (0, 0, 12000, 8000), 40.0); raise AssertionError("coarse tile accepted")
        except SystemExit:
            pass
        ok += 1
        print(f"  {be}: masks 1, tags 2, arc 1; forward finds the missing wall and the counter; reverse finds the invented wall, "
              f"the over-long wall ({got['TOO-LONG'][0][1] - got['TOO-LONG'][0][0]} mm) and the duplicate; table check finds the column casing, "
              f"the undrawn row, the same-kind pair and the bridged gap; swing/hinge read; coarse tile refused")
    # the command line end to end on the last backend
    a = lambda *xs: main([str(x) for x in xs])
    cj = os.path.join(d, "cal.json")
    with open(cj, "w") as f:
        json.dump({"pages": {"1": {"xknots": cal.xk, "yknots": cal.yk}}}, f)
    p = lambda nme: os.path.join(d, nme)
    a("extract", pdf, 1, "--cal", cj, "--out", p("sheet.json"))
    a("openings", p("sheet.json"), "--out", p("open.txt"))
    a("tags", p("sheet.json"), "--out", p("tags.txt"), "--sheet", p("tags.png"))
    rows = read_rows(p("tags.txt"), 4)
    write_lines(p("tags.txt"), "idx|x|y|code", [f"{r[0]}|{r[1]}|{r[2]}|{'P2' if abs(float(r[1]) - 5200) < 50 else 'PS1'}" for r in rows])
    with open(p("sched.csv"), "w") as f:
        f.write("code,width,height,family\nP2,900,2100,single\nPS1,1200,2100,sliding\n")
    a("match", p("open.txt"), p("tags.txt"), "--schedule", p("sched.csv"), "--out", p("match.txt"))
    a("forward", p("sheet.json"), model, "--out", p("cand.txt"))
    with open(p("spec.txt"), "w") as f:
        f.write("H|2000|900|3100\nV|9999|0|100\n")          # the counter by its coordinates; a spec that matches nothing
    a("accept", p("cand.txt"), "--spec", p("spec.txt"), "--out", p("acc.txt"))
    assert len(read_cands(p("acc.txt"))) == 1, open(p("acc.txt")).read()
    a("reverse", p("sheet.json"), model, "--open", p("match.txt"), "--out", p("reverse.txt"))
    a("actions", model, "--open", p("match.txt"), "--out", p("actions.txt"))
    a("extract", pdf, 1, "--cal", cj, "--out", p("sheet_c.json"), "--column-rgb", "1,0,1")
    try:
        a("tablecheck", p("sheet_c.json"), table, "--open", p("match.txt"), "--out", p("tablecheck.txt")); raise AssertionError("faulty table passed gate W0")
    except SystemExit as ex:
        assert ex.code == 2, ex.code
    assert "COLUMN|10|CASING" in open(p("tablecheck.txt")).read()
    act = open(p("actions.txt")).read()
    assert "EXT|5|e|2000|2900" in act, act                 # wall 5 bridged through the opening to wall 6
    model2 = p("model2.txt")
    with open(model2, "w") as f:
        f.write(open(model).read().replace("W|5|6000|0|6000|2000|", "W|5|6000|0|6000|8000|").replace("W|6|6000|2900|6000|8000|120|IN|L|P-b|0\n", ""))
    a("doors", p("sheet.json"), model2, p("match.txt"), "--schedule", p("sched.csv"), "--tags", p("tags.txt"), "--out", p("doors.txt"))
    doors = open(p("doors.txt")).read()
    assert "P2|6000|2450|V|5|1|-1|900" in doors and "NOT PLACED|PS1" in doors, doors
    a("baseline", model, "--tags", p("tags.txt"))
    assert ok, "no PDF library"
    print(f"selftest OK on {ok} PDF librar{'y' if ok == 1 else 'ies'}")


# ---------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("extract"); p.add_argument("pdf"); p.add_argument("page", type=int); p.add_argument("--cal", required=True)
    p.add_argument("--out", required=True); p.add_argument("--box", nargs=4, type=float); p.add_argument("--tag-diam", nargs=2, type=float)
    p.add_argument("--mask-rgb", default="1,1,1"); p.add_argument("--column-rgb", action="append"); p.set_defaults(fn=cmd_extract)
    p = sub.add_parser("baseline"); p.add_argument("model"); p.add_argument("--tags"); p.set_defaults(fn=cmd_baseline)
    p = sub.add_parser("forward"); p.add_argument("sheet"); p.add_argument("model"); p.add_argument("--out", required=True)
    p.add_argument("--tmin", type=float, default=95.0); p.add_argument("--tmax", type=float, default=165.0)
    p.add_argument("--min-len", type=float, default=250.0); p.add_argument("--wide", default="EX,RC"); p.set_defaults(fn=cmd_forward)
    p = sub.add_parser("accept"); p.add_argument("cand"); p.add_argument("--spec", required=True); p.add_argument("--out", required=True)
    p.add_argument("--lat", type=float, default=160.0); p.set_defaults(fn=cmd_accept)
    p = sub.add_parser("openings"); p.add_argument("sheet"); p.add_argument("--out", required=True)
    p.add_argument("--short", nargs=2, type=float, default=(80.0, 320.0)); p.add_argument("--long", nargs=2, type=float, default=(450.0, 4000.0))
    p.set_defaults(fn=cmd_openings)
    p = sub.add_parser("tags"); p.add_argument("sheet"); p.add_argument("--out", required=True); p.add_argument("--sheet", dest="sheet_png")
    p.set_defaults(fn=cmd_tags)
    p = sub.add_parser("match"); p.add_argument("open"); p.add_argument("tags"); p.add_argument("--out", required=True); p.add_argument("--schedule")
    p.add_argument("--far", type=float, default=1500.0); p.add_argument("--max-dist", type=float, default=3000.0); p.set_defaults(fn=cmd_match)
    p = sub.add_parser("doors"); p.add_argument("sheet"); p.add_argument("model"); p.add_argument("match"); p.add_argument("--schedule", required=True)
    p.add_argument("--out", required=True); p.add_argument("--tags"); p.add_argument("--wide", default="EX,RC"); p.add_argument("--no-host", default="CW,RC")
    p.add_argument("--end-clear", type=float, default=100.0); p.add_argument("--wider", type=float, default=100.0); p.add_argument("--far", type=float, default=1500.0); p.set_defaults(fn=cmd_doors)
    p = sub.add_parser("reverse"); p.add_argument("sheet"); p.add_argument("model"); p.add_argument("--open"); p.add_argument("--out", required=True)
    p.add_argument("--interior", default="IN,SP"); p.add_argument("--min-gap", type=float, default=350.0); p.set_defaults(fn=cmd_reverse)
    p = sub.add_parser("tablecheck"); p.add_argument("sheet"); p.add_argument("table"); p.add_argument("--columns"); p.add_argument("--open")
    p.add_argument("--out", required=True); p.add_argument("--col-pad", type=float, default=130.0); p.add_argument("--col-len", type=float, default=900.0)
    p.add_argument("--min-support", type=float, default=0.5); p.add_argument("--same-gap", type=float, default=120.0)
    p.add_argument("--min-gap", type=float, default=350.0); p.add_argument("--no-fail", action="store_true"); p.set_defaults(fn=cmd_tablecheck)
    p = sub.add_parser("actions"); p.add_argument("model"); p.add_argument("--acc"); p.add_argument("--open"); p.add_argument("--out", required=True)
    p.add_argument("--wide", default="EX,RC"); p.add_argument("--new-kind", default="IN"); p.add_argument("--new-hw", type=float, default=63.0)
    p.set_defaults(fn=cmd_actions)
    p = sub.add_parser("tile"); p.add_argument("pdf"); p.add_argument("page", type=int); p.add_argument("--cal", required=True)
    p.add_argument("--box", nargs=4, type=float, required=True); p.add_argument("--mmpx", type=float, default=12.0); p.add_argument("--grid", type=float)
    p.add_argument("--model"); p.add_argument("--cand"); p.add_argument("--open"); p.add_argument("--tags"); p.add_argument("--ids", action="store_true")
    p.add_argument("--overview", action="store_true"); p.add_argument("--hinge-sign", type=int, default=1); p.add_argument("--swing-sign", type=int, default=1)
    p.add_argument("--out", default="tile.png"); p.set_defaults(fn=cmd_tile)
    n = ap.parse_args(argv)
    if n.selftest:
        selftest()
    elif n.cmd:
        n.fn(n)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
