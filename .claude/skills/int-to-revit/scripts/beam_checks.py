#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/beam_checks.py in the repo, then run tools/sync_shared.py
"""Drawing-side checks for linear members: do the model's beams match the TAGS and the drawn lines?

The type of a beam comes from the tag printed beside it; the drawn width is only a check.
Three checks, run per level after placing and again after any batch move:

  beam_checks.py tags      FILE.pdf PAGE --cal cal.json [--marks B1,B2,S1 | --pattern REGEX] [--out tags.txt]
      Extract tags from the text layer in plan mm.  Upright words directly; rotated tags come
      out of a PDF as single characters, so they are regrouped by column.
  beam_checks.py tag-check --tags tags.txt --beams beams.txt [--lat 1000] [--along 150]
      Each tag -> nearest beam running in the tag's direction.  Reports MISMATCH (tag != beam mark),
      TWO_TAGS (one beam carrying two different tags: a merged span, split at the tag change),
      NO_BEAM (tag with no beam: review, do not auto-create; OV labels past a beam tip are typical).
  beam_checks.py edge-test FILE.pdf PAGE --cal cal.json --beams beams.txt [--tol 35] [--min-lw 0.3]
      Each model beam -> how much of its two face lines is drawn at the expected place.  Weak beams
      get a sideways search (+-450 mm): SHIFT = the pair is drawn N mm away, NO_PAIR = "nothing
      drawn here".  Offsets that are all one-sided on a sheet mean the CALIBRATION is off, not the beams.
  beam_checks.py reverse   FILE.pdf PAGE --cal cal.json --beams beams.txt [--wmin 110 --wmax 470] [--min-len 1500] [--any-line]
      Drawn face-line pairs (one face dashed, by default) that no model beam explains: missed spans.
      A review list: walls and outlines also draw pairs.
  beam_checks.py tag-diff  --old tags_old.txt --new tags_new.txt
      Tags of a reissued sheet against the old sheet: changed / added / gone (for the `revise` route).

Inputs: the calibration saved by `pdf_calibrate.py bubbles --save`, and the beam export in the
fixed format (one beam per line, plan mm, written by scripts/revit/export_elements.cs):
  id|mark|family|type|x0|y0|x1|y1|zmin|zmax|refLevel|b|h|L/A|group|comments
The drawing mark of a beam is the first field of its Comments ("B1 | S-401 p15 | EXPLICIT"),
or with --mark-from type the first word of the type name.

Thresholds (35 mm, 150 mm, 1000 mm, 1.5 m, dashed beam faces) come from one project (RSUD Cakung, 1:400 sheets):
treat them as starting values.  `--selftest` plants the faults on a synthetic sheet.
"""
import argparse, os, re, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ----------------------------------------------------------------------------- inputs
def read_beams(path, mark_from="comments"):
    out = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            ln = ln.rstrip("\n")
            if not ln or ln.startswith("#"):
                continue
            t = ln.split("|", 15)          # Comments is last and may itself contain "|"
            if len(t) < 13:
                continue
            try:
                x0, y0, x1, y1 = (float(v) for v in t[4:8])
                b = float(t[11] or 0)
            except ValueError:
                continue
            comments = t[15] if len(t) > 15 else ""
            src = comments if mark_from == "comments" else t[3]
            m = re.match(r"\s*([A-Za-z]+[\w.\-']*)", src)
            out.append({"id": t[0], "mark": t[1], "type": t[3], "x0": x0, "y0": y0, "x1": x1, "y1": y1, "b": b,
                        "tag": m.group(1).upper() if m else "", "dir": direction(x0, y0, x1, y1)})
    return out


def direction(x0, y0, x1, y1, tol=0.02):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    if dy <= tol * max(dx, 1):
        return "H"
    if dx <= tol * max(dy, 1):
        return "V"
    return "S"   # skew: not tested by the axis-parallel checks, listed as skipped


def read_tags(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            t = ln.rstrip("\n").split("|")
            if len(t) >= 4 and not ln.startswith("#"):
                out.append({"text": t[0], "x": float(t[1]), "y": float(t[2]), "dir": t[3]})
    return out


# ----------------------------------------------------------------------------- tags
def extract_tags(pg, cal, marks=None, pattern=None):
    rx = re.compile(pattern) if pattern else None
    want = (lambda s: s.upper() in marks) if marks else (lambda s: bool(rx.match(s))) if rx else (lambda s: bool(re.match(r"^[A-Z]{1,4}\d{0,2}[A-Z']?$", s)))
    tags = []
    for x0, t, x1, b, text, up in pg.words():
        if not up:
            continue
        if want(text):
            x, y = cal.to_mm((x0 + x1) / 2, (t + b) / 2)
            tags.append({"text": text.upper(), "x": x, "y": y, "dir": "H"})
            continue
        # a tag inside a longer word ("B1(300x600)", "S3/S4"): place it by its share of the word's width
        for m in re.finditer(r"[A-Za-z]+\d*[A-Za-z']?", text):
            if want(m.group(0)) and (marks or rx):
                fr = (m.start() + m.end()) / 2 / max(1, len(text))
                x, y = cal.to_mm(x0 + (x1 - x0) * fr, (t + b) / 2)
                tags.append({"text": m.group(0).upper(), "x": x, "y": y, "dir": "H"})
    # rotated text: single characters stacked in a column (x within 1.5 pt, consecutive gap <= 3.5 pt)
    chars = sorted((c for c in pg.chars() if not c[5] and not c[4].isspace()), key=lambda c: ((c[0] + c[2]) / 2, c[1]))
    cols = []
    for c in chars:
        cx = (c[0] + c[2]) / 2
        for col in cols:
            if abs(col["x"] - cx) <= 1.5 and c[1] - col["bottom"] <= 3.5 and c[1] >= col["top"] - 0.5:
                col["chars"].append(c); col["bottom"] = max(col["bottom"], c[3]); break
        else:
            cols.append({"x": cx, "top": c[1], "bottom": c[3], "chars": [c]})
    for col in cols:
        down = "".join(c[4] for c in sorted(col["chars"], key=lambda c: c[1]))
        for s in (down[::-1], down):          # text rotated 90 deg reads bottom-to-top; try that first
            if want(s):
                x, y = cal.to_mm(col["x"], (col["top"] + col["bottom"]) / 2)
                tags.append({"text": s.upper(), "x": x, "y": y, "dir": "V"})
                break
    return tags


# ----------------------------------------------------------------------------- tag check
def norm(t):
    return t.upper().replace("'", "")


def tag_check(tags, beams, lat=1000.0, along=150.0):
    """Each tag goes to the nearest beam running its way.  A beam is wrong when its own mark is
    not among the tags beside it; it is a merged span when it carries more than one tag."""
    got, findings = {}, []
    for tg in tags:
        best = near = None
        for bm in beams:
            if bm["dir"] != tg["dir"]:
                continue
            if bm["dir"] == "H":
                lo, hi, c, p, q = min(bm["x0"], bm["x1"]), max(bm["x0"], bm["x1"]), (bm["y0"] + bm["y1"]) / 2, tg["x"], tg["y"]
            else:
                lo, hi, c, p, q = min(bm["y0"], bm["y1"]), max(bm["y0"], bm["y1"]), (bm["x0"] + bm["x1"]) / 2, tg["y"], tg["x"]
            gap = max(0.0, lo - p, p - hi)
            if near is None or abs(q - c) + gap < near[0]:
                near = (abs(q - c) + gap, bm, q - c, gap)
            if lo - along <= p <= hi + along and abs(q - c) <= lat and (best is None or abs(q - c) < best[0]):
                best = (abs(q - c), bm)
        if best is None:
            hint = f"; nearest is {near[1]['id']} {near[1]['mark']} ({near[1]['tag']}), {near[2]:+.0f} mm sideways, {near[3]:.0f} mm past its end" if near else ""
            findings.append(("NO_BEAM", f"tag {tg['text']} ({tg['dir']}) at {tg['x']:.0f},{tg['y']:.0f}: no beam in that direction within {lat:g} mm{hint}"))
            continue
        got.setdefault(best[1]["id"], []).append(tg)
    by_id = {b["id"]: b for b in beams}
    for bid, tl in got.items():
        bm = by_id[bid]
        names = sorted({norm(t["text"]) for t in tl})
        key = (lambda t: t["x"]) if bm["dir"] == "H" else (lambda t: t["y"])
        seq = " -> ".join(f"{t['text']}@{key(t):.0f}" for t in sorted(tl, key=key))
        if norm(bm["tag"]) not in names:
            findings.append(("MISMATCH", f"beam {bid} {bm['mark']} is {bm['tag'] or '?'} ({bm['type']}); the tags beside it say {', '.join(names)} ({seq})"))
        elif len(names) > 1:
            findings.append(("TWO_TAGS", f"beam {bid} {bm['mark']} ({bm['tag']}) carries {', '.join(names)}: merged span, split at the tag change ({seq})"))
    untagged = [b for b in beams if b["dir"] in "HV" and b["id"] not in got]
    return findings, untagged


def tag_diff(old, new, dist=900.0):
    """Old revision tags vs new revision tags (both in plan mm): changed / added / gone."""
    used, changed, added = [False] * len(old), [], []
    for t in new:
        best = None
        for j, v in enumerate(old):
            if used[j] or v["dir"] != t["dir"]:
                continue
            d = abs(v["x"] - t["x"]) + abs(v["y"] - t["y"])
            if d < dist and (best is None or (v["text"] == t["text"], -d) > (best[2]["text"] == t["text"], -best[0])):
                best = (d, j, v)
        if best:
            used[best[1]] = True
            if best[2]["text"] != t["text"]:
                changed.append((best[2], t))
        else:
            added.append(t)
    return changed, added, [v for j, v in enumerate(old) if not used[j]]


# ----------------------------------------------------------------------------- drawn lines
def drawn_segments(pg, cal, min_lw=0.0, min_len=30.0, skew=12.0):
    """Axis-parallel drawn segments in plan mm, dashes kept as pieces: {'H': [(y, x0, x1, dashed)], 'V': [(x, y0, y1, dashed)]}."""
    out = {"H": [], "V": []}
    for x0, y0, x1, y1, lw, dsh in pg.segments():
        if lw < min_lw:
            continue
        ax, ay = cal.to_mm(x0, y0)
        bx, by = cal.to_mm(x1, y1)
        if abs(ay - by) < skew and abs(ax - bx) > min_len:
            out["H"].append(((ay + by) / 2, min(ax, bx), max(ax, bx), dsh))
        elif abs(ax - bx) < skew and abs(ay - by) > min_len:
            out["V"].append(((ax + bx) / 2, min(ay, by), max(ay, by), dsh))
    out["H"].sort(); out["V"].sort()
    return out


def span(bm):
    if bm["dir"] == "H":
        return (bm["y0"] + bm["y1"]) / 2, min(bm["x0"], bm["x1"]), max(bm["x0"], bm["x1"])
    return (bm["x0"] + bm["x1"]) / 2, min(bm["y0"], bm["y1"]), max(bm["y0"], bm["y1"])


def cover(L, pos, lo, hi, tol):
    """Share of lo..hi covered by drawn pieces lying within tol of pos."""
    import bisect
    i = bisect.bisect_left(L, (pos - tol,))
    cov = []
    while i < len(L) and L[i][0] <= pos + tol:
        a, b = max(lo, L[i][1]), min(hi, L[i][2])
        if b > a:
            cov.append((a, b))
        i += 1
    cov.sort()
    tot, cur = 0.0, lo
    for a, b in cov:
        if b > cur:
            tot += b - max(a, cur); cur = b
    return tot / (hi - lo) if hi > lo else 0.0


def edge_test(lines, beams, tol=35.0, weak=0.75, reach=450.0):
    """Per beam: how much of each face line is drawn (c1, c2, 0..1).  Weak beams get a sideways search.
    Returns [(beam, status, offset, c1, c2)]; status OK / SHIFT (drawn pair found `offset` mm away) / NO_PAIR / SKIP."""
    res = []
    for bm in beams:
        if bm["dir"] == "S" or bm["b"] <= 0:
            res.append((bm, "SKIP", None, 0, 0)); continue
        pos, lo, hi = span(bm)
        L = lines[bm["dir"]]
        lo, hi = lo + 300, hi - 300                    # ends sit inside columns and joints
        if hi - lo < 300:
            lo, hi = lo - 250, hi + 250
        h = bm["b"] / 2
        c1, c2 = cover(L, pos - h, lo, hi, tol), cover(L, pos + h, lo, hi, tol)
        score = lambda sft, t: cover(L, pos - h + sft, lo, hi, t) + cover(L, pos + h + sft, lo, hi, t)
        if c1 + c2 >= weak:
            fine = max(range(-60, 61, 5), key=lambda sft: (round(score(sft, 8.0), 3), -abs(sft)))
            res.append((bm, "OK", float(fine), c1, c2)); continue
        best = (c1 + c2, 0)
        for sft in range(-int(reach), int(reach) + 1, 10):
            sc = score(sft, 15.0)
            if sc > best[0] + 0.25:
                best = (sc, sft)
        res.append((bm, "SHIFT" if best[1] else "NO_PAIR", float(best[1]) if best[1] else None, c1, c2))
    return res


def merge_iv(iv, gap):
    iv = sorted(iv)
    out = [list(iv[0])]
    for a, b in iv[1:]:
        if a - out[-1][1] <= gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def reverse_check(lines, beams, wmin=110.0, wmax=470.0, min_len=1500.0, dashed_only=True):
    """Drawn face-line pairs that no model beam explains.  Returns [(dir, centre, lo, hi, width)]."""
    found = []
    for d in "HV":
        cl = []
        for p, a, b, dsh in lines[d]:
            if b - a < 120:
                continue
            if cl and p - cl[-1]["p"] < 12:
                cl[-1]["iv"].append((a, b)); cl[-1]["dash"] |= dsh
            else:
                cl.append({"p": p, "iv": [(a, b)], "dash": dsh})
        for c in cl:
            c["m"] = [m for m in merge_iv(c["iv"], 900) if m[1] - m[0] >= 1000]
        cl = [c for c in cl if c["m"]]
        faces = []
        for bm in beams:
            if bm["dir"] == d and bm["b"] > 0:
                pos, lo, hi = span(bm)
                faces += [(pos - bm["b"] / 2, lo, hi), (pos + bm["b"] / 2, lo, hi)]

        def explained(p, lo, hi):
            cov = sum(max(0.0, min(hi, b + 300) - max(lo, a - 300)) for fp, a, b in faces if abs(fp - p) <= 45)
            return cov >= 0.6 * (hi - lo)

        def dashed(c, lo, hi):
            if c["dash"]:                      # drawn with a PDF dash pattern
                return True
            pcs = [(a, b) for a, b in c["iv"] if b > lo and a < hi]   # or each dash is its own segment (CAD export)
            return len(pcs) >= 3 and sum(b - a for a, b in pcs) / len(pcs) < 1600

        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                w = cl[j]["p"] - cl[i]["p"]
                if w > wmax:
                    break
                if w < wmin:
                    continue
                for a in cl[i]["m"]:
                    for b in cl[j]["m"]:
                        lo, hi = max(a[0], b[0]), min(a[1], b[1])
                        if hi - lo < min_len:
                            continue
                        if dashed_only and not (dashed(cl[i], lo, hi) or dashed(cl[j], lo, hi)):
                            continue
                        if not explained(cl[i]["p"], lo, hi) and not explained(cl[j]["p"], lo, hi):
                            found.append((d, (cl[i]["p"] + cl[j]["p"]) / 2, lo, hi, w))
    return found


# ----------------------------------------------------------------------------- commands
def load(n):
    import pdfio
    from pdf_calibrate import calib
    return pdfio.Page(n.pdf, n.page), calib(n.cal, n.page)


def cmd_tags(n):
    pg, cal = load(n)
    marks = {m.strip().upper() for m in n.marks.split(",")} if n.marks else None
    tags = extract_tags(pg, cal, marks, n.pattern)
    lines = [f"{t['text']}|{t['x']:.0f}|{t['y']:.0f}|{t['dir']}" for t in tags]
    if n.out:
        with open(n.out, "w", encoding="utf-8") as f:
            f.write("# text|x_mm|y_mm|dir   from " + os.path.basename(n.pdf) + f" page {n.page}\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"# {len(tags)} tags ({sum(t['dir'] == 'V' for t in tags)} rotated). 0 tags on a sheet that shows tags = outlined glyphs: read them visually and say so.")


def cmd_tag_check(n):
    beams, tags = read_beams(n.beams, n.mark_from), read_tags(n.tags)
    findings, untagged = tag_check(tags, beams, n.lat, n.along)
    for kind in ("MISMATCH", "TWO_TAGS", "NO_BEAM"):
        for k, msg in findings:
            if k == kind:
                print(f"{k}|{msg}")
    cnt = {k: sum(1 for f in findings if f[0] == k) for k in ("MISMATCH", "TWO_TAGS", "NO_BEAM")}
    print(f"# tags {len(tags)}, beams {len(beams)}: MISMATCH {cnt['MISMATCH']}, TWO_TAGS {cnt['TWO_TAGS']}, NO_BEAM {cnt['NO_BEAM']}; beams with no tag {len(untagged)} (type not confirmed by a tag), skew beams not tested {sum(b['dir'] == 'S' for b in beams)}")
    return 1 if findings else 0


def cmd_tag_diff(n):
    changed, added, gone = tag_diff(read_tags(n.old), read_tags(n.new), n.dist)
    for o, t in changed:
        print(f"CHANGED|{o['text']} -> {t['text']} ({t['dir']}) at {t['x']:.0f},{t['y']:.0f}")
    for t in added:
        print(f"ADDED|{t['text']} ({t['dir']}) at {t['x']:.0f},{t['y']:.0f}")
    for t in gone:
        print(f"GONE|{t['text']} ({t['dir']}) at {t['x']:.0f},{t['y']:.0f}")
    print(f"# changed {len(changed)}, added {len(added)}, gone {len(gone)}. Each sheet needs its own calibration: a reissued sheet can sit elsewhere on the page.")


def cmd_edge(n):
    pg, cal = load(n)
    beams = read_beams(n.beams, n.mark_from)
    res = edge_test(drawn_segments(pg, cal, n.min_lw), beams, n.tol)
    offs = {"H": [], "V": []}
    for bm, st, off, c1, c2 in res:
        if st == "NO_PAIR":
            print(f"NO_PAIR|beam {bm['id']} {bm['mark']} {bm['tag']} b={bm['b']:g}: faces drawn {c1:.0%} / {c2:.0%}, no pair found within 450 mm (nothing drawn here?)")
        elif st == "SHIFT":
            offs[bm["dir"]].append(off)
            print(f"SHIFT|beam {bm['id']} {bm['mark']} {bm['tag']}: the drawn pair is {off:+.0f} mm from the model centreline")
        elif st == "OK":
            offs[bm["dir"]].append(off)
    for d in "HV":
        if offs[d]:
            s_ = sorted(offs[d]); med = s_[len(s_) // 2]
            side = max(sum(o > 5 for o in s_), sum(o < -5 for o in s_)) / len(s_)
            flag = "  <-- one-sided: suspect the sheet CALIBRATION before moving any beam" if abs(med) >= 15 and side > 0.8 else ""
            print(f"# {d} beams: {len(s_)} matched, median offset {med:+.0f} mm, {side:.0%} on one side{flag}")
    cnt = lambda k: sum(1 for r in res if r[1] == k)
    print(f"# beams {len(res)}: OK {cnt('OK')}, SHIFT {cnt('SHIFT')}, NO_PAIR {cnt('NO_PAIR')}, skipped (skew or no width) {cnt('SKIP')}")
    return 1 if cnt("NO_PAIR") or cnt("SHIFT") else 0


def cmd_reverse(n):
    pg, cal = load(n)
    beams = read_beams(n.beams, n.mark_from)
    found = reverse_check(drawn_segments(pg, cal, n.min_lw), beams, n.wmin, n.wmax, n.min_len, not n.any_line)
    for d, c, lo, hi, w in found:
        where = f"y={c:.0f} x {lo:.0f}..{hi:.0f}" if d == "H" else f"x={c:.0f} y {lo:.0f}..{hi:.0f}"
        print(f"MISSED?|{d} pair {w:.0f} wide, {hi - lo:.0f} long at {where}: no model beam")
    print(f"# {len(found)} drawn pairs without a beam (widths {n.wmin:g}..{n.wmax:g}, {'dashed lines only' if not n.any_line else 'any line'}). Review each against the sheet: walls and outlines also draw pairs.")
    return 1 if found else 0


# ----------------------------------------------------------------------------- self-test
def selftest():
    import pdfio
    from reportlab.pdfgen import canvas  # type: ignore
    from pdf_calibrate import Calibration
    d = tempfile.mkdtemp()
    path = os.path.join(d, "beams.pdf")
    H = 500
    c = canvas.Canvas(path, pagesize=(500, H))
    c.setFont("Helvetica", 5)

    def pair(x0, y0, x1, y1, w=2.0):       # dashed face pair, 2 pt = 300 mm at 150 mm/pt
        c.setDash(5, 2)
        if y0 == y1:
            c.line(x0, H - (y0 - w / 2), x1, H - (y0 - w / 2)); c.line(x0, H - (y0 + w / 2), x1, H - (y0 + w / 2))
        else:
            c.line(x0 - w / 2, H - y0, x0 - w / 2, H - y1); c.line(x0 + w / 2, H - y0, x0 + w / 2, H - y1)
        c.setDash()

    pair(100, 200, 380, 200); c.drawCentredString(170, H - 196, "B1"); c.drawCentredString(310, H - 196, "B2")
    pair(240, 100, 240, 380)
    c.saveState(); c.translate(236, H - 150); c.rotate(90); c.drawCentredString(0, 0, "B3"); c.restoreState()
    pair(100, 300, 240, 300); c.drawCentredString(170, H - 296, "B1")
    pair(240, 340, 380, 340); c.drawCentredString(310, H - 336, "B4")
    c.save()
    cal = Calibration([(100, 0), (380, 42000)], [(100, 0), (380, 42000)])
    mm = lambda v: (v - 100) * 150
    rows = [
        f"1|ST-BM-001|F|T|{mm(100)}|{mm(200)}|{mm(380)}|{mm(200)}|0|0|L1|300|600|L|-|B1 | S-10 p3 | EXPLICIT",   # merged across B1/B2
        f"2|ST-BM-002|F|T|{mm(240) + 40}|{mm(100)}|{mm(240) + 40}|{mm(380)}|0|0|L1|300|600|L|-|B3 | S-10 p3",    # 40 mm off
        f"3|ST-BM-003|F|T|{mm(100)}|{mm(300)}|{mm(240)}|{mm(300)}|0|0|L1|300|600|L|-|B2 | S-10 p3",              # wrong type
        f"4|ST-BM-004|F|T|{mm(100)}|{mm(260)}|{mm(240)}|{mm(260)}|0|0|L1|300|600|L|-|B1 | S-10 p3",              # nothing drawn
    ]
    bpath = os.path.join(d, "beams.txt")
    open(bpath, "w").write("\n".join(rows) + "\n")
    beams = read_beams(bpath)
    assert beams[0]["tag"] == "B1" and beams[0]["dir"] == "H"
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be
        pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        pg = pdfio.Page(path, 1)
        tags = extract_tags(pg, cal, {"B1", "B2", "B3", "B4"})
        assert sorted((t["text"], t["dir"]) for t in tags) == [("B1", "H"), ("B1", "H"), ("B2", "H"), ("B3", "V"), ("B4", "H")], (be, tags)
        findings, _ = tag_check(tags, beams)
        kinds = sorted((k, m.split()[1]) for k, m in findings)
        # beam 1 (B1) carries B1 and B2: merged span; beam 3 is B2 beside a B1 tag: wrong type; B4: no beam
        assert kinds == [("MISMATCH", "3"), ("NO_BEAM", "B4"), ("TWO_TAGS", "1")], (be, findings)
        lines = drawn_segments(pg, cal)
        res = {r[0]["id"]: r for r in edge_test(lines, beams)}
        assert res["4"][1] == "NO_PAIR" and res["1"][1] == "OK" and abs(res["1"][2]) <= 5, (be, [(k, v[1:]) for k, v in res.items()])
        assert res["2"][1] == "SHIFT" and abs(res["2"][2] + 40) <= 10, (be, res["2"][1:])
        rev = reverse_check(lines, beams)
        assert len(rev) == 1 and rev[0][0] == "H" and abs(rev[0][1] - mm(340)) < 20, (be, rev)
        moved = [dict(t, text="B9") if t["text"] == "B4" else t for t in tags if t["text"] != "B3"]
        ch, ad, go = tag_diff(tags, moved)
        assert len(ch) == 1 and not ad and len(go) == 1
        print(f"selftest OK [{be}]: 5 tags (1 rotated); wrong type, merged span, tag without beam, beam with nothing drawn, 40 mm shift, a missed span and a revised tag all caught")
    os.environ.pop("PDFIO_BACKEND", None)
    pdfio.BACKEND = None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")

    def page_args(p, beams=True):
        p.add_argument("pdf"); p.add_argument("page", type=int); p.add_argument("--cal", required=True)
        if beams:
            p.add_argument("--beams", required=True); p.add_argument("--mark-from", choices=["comments", "type"], default="comments")
            p.add_argument("--tol", type=float, default=35.0, help="a drawn line within this of the expected face counts (mm)")

    t = sub.add_parser("tags"); page_args(t, False); t.add_argument("--marks"); t.add_argument("--pattern"); t.add_argument("--out")
    k = sub.add_parser("tag-check"); k.add_argument("--tags", required=True); k.add_argument("--beams", required=True)
    k.add_argument("--mark-from", choices=["comments", "type"], default="comments")
    k.add_argument("--lat", type=float, default=1000.0); k.add_argument("--along", type=float, default=150.0)
    e = sub.add_parser("edge-test"); page_args(e); e.add_argument("--min-lw", type=float, default=0.0, help="ignore lines thinner than this (pt)")
    r = sub.add_parser("reverse"); page_args(r); r.add_argument("--min-lw", type=float, default=0.0)
    r.add_argument("--wmin", type=float, default=110.0); r.add_argument("--wmax", type=float, default=470.0)
    r.add_argument("--min-len", type=float, default=1500.0); r.add_argument("--any-line", action="store_true", help="also pair solid lines (default: one face must be dashed)")
    f = sub.add_parser("tag-diff"); f.add_argument("--old", required=True); f.add_argument("--new", required=True); f.add_argument("--dist", type=float, default=900.0)
    n = ap.parse_args()
    if n.selftest:
        selftest()
    elif n.cmd:
        sys.exit({"tags": cmd_tags, "tag-check": cmd_tag_check, "edge-test": cmd_edge, "reverse": cmd_reverse, "tag-diff": cmd_tag_diff}[n.cmd](n) or 0)
    else:
        ap.print_help()
