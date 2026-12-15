#!/usr/bin/env python3
# SHARED COPY - do not edit here. Edit shared/scripts/sheet_diff.py in the repo, then run tools/sync_shared.py
"""Compare a reissued drawing set (addendum / revision) with the set it revises.  Lists; changes nothing.

  sheet_diff.py index  OLD NEW [--sheet-regex RX] [--out pairs.csv]
      Sheet number and title of every page of both sets (file or folder of PDFs), from the title
      block.  Classifies NEW sheets: reissued / new / duplicate number, and OLD sheets: reissued /
      not reissued (stays in force).  Writes pairs.csv (new_pdf,new_page,old_pdf,old_page,sheet) to
      edit by hand: renumbered sheets and sheets with outlined (unsearchable) titles need a person.
  sheet_diff.py text   --map pairs.csv | NEW.pdf NEWPAGE OLD.pdf OLDPAGE   [--frame 0.885] [--skip REGEX]
      Words with counts that were added or removed (legend entries, tags, room names).
  sheet_diff.py vector --map pairs.csv | NEW.pdf NEWPAGE OLD.pdf OLDPAGE   [--frame 0.885] [--q 1.5]
      Line segments only in old / only in new, after measuring how far the sheet moved on the page.
  sheet_diff.py raster --map pairs.csv | NEW.pdf NEWPAGE OLD.pdf OLDPAGE   [--dpi 100] [--outdir DIR]
      Both pages rendered, aligned, compared; writes a picture: grey = same, blue = new only,
      red = old only.  Without the alignment every sheet looks 30-40 % changed.

--frame is the share of the page width that is drawing (the rest is the title block, ignored).
A reissued sheet can sit elsewhere on the page (RSUD addendum: 6.6 mm lower): never reuse page
coordinates or a calibration across revisions.  `--selftest` checks all four on synthetic sheets.
"""
import argparse, collections, csv, os, re, statistics, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SHEET_RX = r"\b([A-Z]{1,3})\s?[-.]\s?(\d{2,4}[A-Za-z]?)\b"
TITLE_WORDS = r"DENAH|DETAIL|DETIL|POTONGAN|TAMPAK|PERSPEKTIF|SITE|LEGEND|DAFTAR|TABEL|SPESIFIKASI|KUSEN|PINTU|JENDELA|TANGGA|LIFT|TOILET|RENCANA|PLAN|SECTION|ELEVATION|SCHEDULE|PONDASI|KOLOM|BALOK|PELAT|ATAP"


def pdfs(path):
    if os.path.isdir(path):
        return sorted(os.path.join(path, f) for f in os.listdir(path) if f.lower().endswith(".pdf"))
    return [path]


# ----------------------------------------------------------------------------- index
def page_sheet(pg, rx):
    """(own sheet number, title, word count).  Own number = the match nearest the bottom-right corner."""
    words = pg.words()
    best, cnt = None, collections.Counter()
    text_by_line = collections.defaultdict(list)
    for x0, t, x1, b, text, up in words:
        text_by_line[round(t / 3)].append((x0, text))
    joined = []
    for key, v in sorted(text_by_line.items()):
        v.sort()
        s = " ".join(w for _, w in v)
        for m in rx.finditer(s):
            no = f"{m.group(1)}-{m.group(2)}"
            cnt[no] += 1
            # position of the line: use its last word's x and the line's y
            d = (pg.width - v[-1][0]) + (pg.height - key * 3)
            if best is None or d < best[0]:
                best = (d, no)
        joined.append(s)
    title = next((s.strip() for s in joined if re.search(TITLE_WORDS, s, re.I) and len(s.strip()) < 80), "")
    return (best[1] if best else ""), title, len(words)


def cmd_index(n):
    import pdfio
    rx = re.compile(n.sheet_regex)
    sets = {}
    for label, root in (("old", n.old), ("new", n.new)):
        rows = []
        for f in pdfs(root):
            for p in range(1, pdfio.page_count(f) + 1):
                pg = pdfio.Page(f, p)
                no, title, nw = page_sheet(pg, rx)
                pg.close()
                rows.append({"pdf": f, "page": p, "sheet": no, "title": title, "words": nw})
                print(f"{label}|{os.path.basename(f)}|{p}|{no or '?'}|{title[:70]}|{nw} words")
        sets[label] = rows
    old_by = collections.defaultdict(list)
    for r in sets["old"]:
        if r["sheet"]:
            old_by[r["sheet"]].append(r)
    seen, pairs, stats = collections.Counter(), [], collections.Counter()
    print("\n# NEW sheets")
    for r in sets["new"]:
        if not r["sheet"]:
            kind = "UNREAD (no searchable sheet number: look at the page)"
        elif seen[r["sheet"]]:
            kind = "DUPLICATE number within the new set"
        elif r["sheet"] in old_by:
            kind = "REISSUED"
            o = old_by[r["sheet"]][0]
            pairs.append((r["pdf"], r["page"], o["pdf"], o["page"], r["sheet"]))
        else:
            kind = "NEW or RENUMBERED (compare titles by hand)"
        seen[r["sheet"]] += 1
        stats[kind.split()[0]] += 1
        print(f"{r['sheet'] or '?'}|{os.path.basename(r['pdf'])} p{r['page']}|{kind}|{r['title'][:60]}")
    print("\n# OLD sheets not reissued (they stay in force)")
    for r in sets["old"]:
        if r["sheet"] and r["sheet"] not in seen:
            print(f"{r['sheet']}|{os.path.basename(r['pdf'])} p{r['page']}|{r['title'][:60]}")
    unread_old = sum(1 for r in sets["old"] if not r["sheet"])
    print(f"\n# new: {dict(stats)}; old pages without a readable number: {unread_old}. Later revision wins per SHEET, not per set.")
    if n.out:
        with open(n.out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["new_pdf", "new_page", "old_pdf", "old_page", "sheet"])
            w.writerows(pairs)
        print(f"# wrote {len(pairs)} pairs to {n.out}: add renumbered and unread sheets by hand before diffing")


# ----------------------------------------------------------------------------- pairs
def get_pairs(n):
    if n.map:
        out = []
        with open(n.map, newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) >= 4 and row[1].strip().isdigit():
                    out.append((row[0], int(row[1]), row[2], int(row[3]), row[4] if len(row) > 4 else f"p{row[1]}"))
        return out
    if len(n.pages) != 4:
        raise SystemExit("give --map pairs.csv, or NEW.pdf NEWPAGE OLD.pdf OLDPAGE")
    return [(n.pages[0], int(n.pages[1]), n.pages[2], int(n.pages[3]), f"p{n.pages[1]}")]


def load_page(path, page, frame, min_lw=0.2):
    import pdfio
    pg = pdfio.Page(path, page)
    lim = pg.width * frame
    W = [(t, (x0 + x1) / 2, (tp + b) / 2) for x0, tp, x1, b, t, up in pg.words() if x0 < lim]
    S = [(x0, y0, x1, y1) for x0, y0, x1, y1, lw, _d in pg.segments() if min(x0, x1) < lim and lw > min_lw]
    pg.close()
    return W, S


def word_shift(WA, WO):
    """How far the new sheet sits from the old one, from words that occur exactly once on both."""
    ca, co = collections.Counter(w[0] for w in WA), collections.Counter(w[0] for w in WO)
    uniq = [t for t in ca if ca[t] == 1 and co.get(t) == 1]
    if len(uniq) < 3:
        return 0.0, 0.0, len(uniq)
    da, do = {w[0]: w for w in WA}, {w[0]: w for w in WO}
    return (statistics.median(da[t][1] - do[t][1] for t in uniq), statistics.median(da[t][2] - do[t][2] for t in uniq), len(uniq))


# ----------------------------------------------------------------------------- text
def text_diff(WA, WO, skip=None):
    keep = lambda t: len(t) >= 2 and not re.fullmatch(r"[\d.,+\-±:/ ]+", t) and not (skip and skip.search(t))
    a = collections.Counter(w[0] for w in WA if keep(w[0]))
    b = collections.Counter(w[0] for w in WO if keep(w[0]))
    add = sorted(((k, v - b.get(k, 0)) for k, v in a.items() if v > b.get(k, 0)), key=lambda x: -x[1])
    rem = sorted(((k, v - a.get(k, 0)) for k, v in b.items() if v > a.get(k, 0)), key=lambda x: -x[1])
    return add, rem


def cmd_text(n):
    skip = re.compile(n.skip) if n.skip else None
    for nf, np_, of, op, tag in get_pairs(n):
        WA, _ = load_page(nf, np_, n.frame)
        WO, _ = load_page(of, op, n.frame)
        add, rem = text_diff(WA, WO, skip)
        print(f"== {tag}: new {os.path.basename(nf)} p{np_} vs old {os.path.basename(of)} p{op} ({len(WA)} / {len(WO)} words)")
        print("  + " + " | ".join(f"{k}×{v}" for k, v in add[:40]))
        print("  - " + " | ".join(f"{k}×{v}" for k, v in rem[:40]))
        if not WA or not WO:
            print("  NOTE: a page with no text (outlined or scanned): this diff says nothing; use raster.")


# ----------------------------------------------------------------------------- vector
def seg_key(s, dx, dy, q):
    a = (round((s[0] + dx) / q), round((s[1] + dy) / q))
    b = (round((s[2] + dx) / q), round((s[3] + dy) / q))
    return (a, b) if a <= b else (b, a)


def near(k, D):
    (a1, a2), (b1, b2) = k
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for m in (-1, 0, 1):
                for o in (-1, 0, 1):
                    if ((a1 + i, a2 + j), (b1 + m, b2 + o)) in D:
                        return True
    return False


def vector_diff(WA, SA, WO, SO, q=1.5):
    dx, dy, nu = word_shift(WA, WO)
    ka = collections.Counter(seg_key(s, 0, 0, q) for s in SA)
    ko = collections.Counter(seg_key(s, dx, dy, q) for s in SO)
    only_new = [k for k in ka if not near(k, ko)]
    only_old = [k for k in ko if not near(k, ka)]
    return dx, dy, nu, only_new, only_old, len(ka), len(ko)


def cmd_vector(n):
    for nf, np_, of, op, tag in get_pairs(n):
        WA, SA = load_page(nf, np_, n.frame, n.min_lw)
        WO, SO = load_page(of, op, n.frame, n.min_lw)
        dx, dy, nu, sa, so, na, no = vector_diff(WA, SA, WO, SO, n.q)
        warn = "" if nu >= 3 else "  WARNING: too few shared unique words to measure the shift; assumed 0 (use raster)"
        print(f"== {tag}: shift new-old ({dx:+.1f},{dy:+.1f}) pt from {nu} words; segments only in new {len(sa)} of {na}, only in old {len(so)} of {no}{warn}")
        if n.list:
            for kind, ks in (("NEW", sa), ("OLD", so)):
                for (a, b) in ks[:n.list]:
                    print(f"  {kind} ({a[0]*n.q:.0f},{a[1]*n.q:.0f})-({b[0]*n.q:.0f},{b[1]*n.q:.0f}) pt (new-sheet coordinates)")


# ----------------------------------------------------------------------------- raster
def align_and_compare(a, b, frame=0.885, win=45, thr=160):
    """a = new page, b = old page (PIL 'L').  Returns (shift, new_only, old_only, composite RGB array, rotation)."""
    import numpy as np
    from PIL import Image, ImageFilter
    A = np.array(a) < thr
    h, w = A.shape
    wm = int(w * frame)
    FA = np.fft.rfft2(A[:, :wm].astype(float))
    rots = [0, 180] if (b.size[0] < b.size[1]) == (a.size[0] < a.size[1]) else [90, 270]
    best = None
    for rot in rots:                       # portrait pages with rotated content: keep the best alignment
        br = b.rotate(rot, expand=True) if rot else b
        if br.size != a.size:
            br = br.resize(a.size)
        B = np.array(br) < thr
        cc = np.fft.irfft2(FA * np.conj(np.fft.rfft2(B[:, :wm].astype(float))), s=(h, wm))
        cc[win:-win, :] = 0
        cc[:, win:-win] = 0
        peak = cc.max()
        if best is None or peak > best[0]:
            dy, dx = np.unravel_index(cc.argmax(), cc.shape)
            dy = dy - h if dy > h // 2 else dy
            dx = dx - wm if dx > wm // 2 else dx
            best = (peak, rot, int(dx), int(dy), B)
    _, rot, dx, dy, B = best
    B = np.roll(np.roll(B, dy, 0), dx, 1)
    dil = lambda M: np.array(Image.fromarray((M * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5))) > 128
    only_new, only_old = A & ~dil(B), B & ~dil(A)
    m = np.zeros((h, w), bool)
    m[:, :wm] = True
    sn = (only_new & m).sum() / max(1, (A & m).sum())
    so = (only_old & m).sum() / max(1, (B & m).sum())
    img = np.full((h, w, 3), 255, np.uint8)
    img[A & B] = (170, 170, 170)
    img[A & ~B] = (0, 80, 255)
    img[B & ~A] = (255, 40, 0)
    return (dx, dy), float(sn), float(so), img, rot


def cmd_raster(n):
    import pdfio
    from PIL import Image
    os.makedirs(n.outdir, exist_ok=True)
    for nf, np_, of, op, tag in get_pairs(n):
        a = pdfio.Page(nf, np_).render(n.dpi).convert("L")
        b = pdfio.Page(of, op).render(n.dpi).convert("L")
        sh, sn, so, img, rot = align_and_compare(a, b, n.frame)
        out = os.path.join(n.outdir, f"diff_{re.sub(r'[^A-Za-z0-9_.-]', '_', tag)}.png")
        Image.fromarray(img).save(out)
        print(f"== {tag}: shift {sh} px at {n.dpi} dpi, old page rotated {rot}; ink only in new {sn:.0%}, only in old {so:.0%} -> {out}")


# ----------------------------------------------------------------------------- self-test
def selftest():
    import pdfio
    from reportlab.pdfgen import canvas  # type: ignore
    d = tempfile.mkdtemp()

    def sheet(path, number, dy=0.0, extra=False, tag="B2"):
        H = 400
        c = canvas.Canvas(path, pagesize=(600, H))
        c.setFont("Helvetica", 7); c.setLineWidth(0.5)
        for i, x in enumerate((80, 200, 320, 440)):
            c.line(x, H - (60 + dy), x, H - (300 + dy))
        for y in (60, 180, 300):
            c.line(80, H - (y + dy), 440, H - (y + dy))
        c.drawString(100, H - (100 + dy), "LOBBY"); c.drawString(220, H - (100 + dy), "APOTEK"); c.drawString(340, H - (100 + dy), "GUDANG")
        c.drawString(100, H - (200 + dy), "B1"); c.drawString(220, H - (200 + dy), tag); c.drawString(340, H - (200 + dy), "B1")
        if extra:
            c.line(260, H - (180 + dy), 260, H - (300 + dy)); c.drawString(270, H - (240 + dy), "KORIDOR")
        c.drawString(540, H - 360, "DENAH LANTAI 1"); c.drawString(540, H - 380, number)
        c.save()

    os.makedirs(os.path.join(d, "old")); os.makedirs(os.path.join(d, "new"))
    o1, o2 = os.path.join(d, "old", "a.pdf"), os.path.join(d, "old", "b.pdf")
    n1, n2 = os.path.join(d, "new", "a.pdf"), os.path.join(d, "new", "c.pdf")
    sheet(o1, "AR. 1101"); sheet(o2, "AR. 1102")
    sheet(n1, "AR. 1101", dy=18.7, extra=True, tag="B3"); sheet(n2, "AR. 1109")
    for be in ("pdfplumber", "pymupdf"):
        os.environ["PDFIO_BACKEND"] = be
        pdfio.BACKEND = None
        try:
            pdfio.backend()
        except SystemExit:
            print(f"  ({be} not installed: skipped)"); continue
        rx = re.compile(SHEET_RX)
        pg = pdfio.Page(n1, 1)
        assert page_sheet(pg, rx)[0] == "AR-1101", page_sheet(pg, rx)
        WA, SA = load_page(n1, 1, 0.885)
        WO, SO = load_page(o1, 1, 0.885)
        add, rem = text_diff(WA, WO)
        assert dict(add) == {"KORIDOR": 1, "B3": 1} and dict(rem) == {"B2": 1}, (be, add, rem)
        dx, dy, nu, sa, so, na, no = vector_diff(WA, SA, WO, SO)
        assert abs(dy - 18.7) < 0.2 and abs(dx) < 0.2 and len(sa) == 1 and len(so) == 0, (be, dx, dy, len(sa), len(so))
        a = pdfio.Page(n1, 1).render(100).convert("L"); b = pdfio.Page(o1, 1).render(100).convert("L")
        sh, sn, so_, img, rot = align_and_compare(a, b)
        assert abs(sh[1] - 26) <= 1 and sh[0] == 0 and rot == 0 and sn < 0.25 and so_ < 0.05, (be, sh, sn, so_, rot)
        print(f"selftest OK [{be}]: sheet number read; +KORIDOR +B3 -B2; sheet moved 18.7 pt found; 1 new segment; raster aligned ({sh[1]} px), new-only ink {sn:.0%}")
    os.environ.pop("PDFIO_BACKEND", None)
    pdfio.BACKEND = None
    ns = argparse.Namespace(old=os.path.join(d, "old"), new=os.path.join(d, "new"), sheet_regex=SHEET_RX, out=os.path.join(d, "pairs.csv"))
    cmd_index(ns)
    rows = list(csv.reader(open(ns.out)))
    assert len(rows) == 2 and rows[1][4] == "AR-1101", rows
    print("selftest OK: index pairs the reissued sheet, lists AR-1109 as new and AR-1102 as still in force")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    i = sub.add_parser("index"); i.add_argument("old"); i.add_argument("new"); i.add_argument("--sheet-regex", default=SHEET_RX); i.add_argument("--out")
    for name in ("text", "vector", "raster"):
        p = sub.add_parser(name); p.add_argument("pages", nargs="*"); p.add_argument("--map"); p.add_argument("--frame", type=float, default=0.885)
        if name == "text":
            p.add_argument("--skip", help="regex of words to ignore (title-block names, dates)")
        if name == "vector":
            p.add_argument("--q", type=float, default=1.5); p.add_argument("--min-lw", type=float, default=0.2, help="ignore thinner lines (hatches); a PDF that sets no line width reads as 0: pass -1"); p.add_argument("--list", type=int, default=0, help="print up to N segments of each kind")
        if name == "raster":
            p.add_argument("--dpi", type=int, default=100); p.add_argument("--outdir", default=".")
    n = ap.parse_args()
    if n.selftest:
        selftest()
    elif n.cmd:
        {"index": cmd_index, "text": cmd_text, "vector": cmd_vector, "raster": cmd_raster}[n.cmd](n)
    else:
        ap.print_help()
