#!/usr/bin/env python3
"""Frame first, walls second: tie a list of read walls to the building's grids, zone by zone.

Walls read one by one (by eye from a tile, or by raster_walls.py) come out wonky: nothing says that
two walls are parallel, or that both follow grid 8'.  A building is drawn the other way round: grids
first, then walls ALONG or ACROSS a grid.  This tool puts that back:

  1. the grid lines give FRAMES.  Grid lines that are parallel or square to each other make a square
     frame (one direction everywhere).  Three or more grid lines that meet in one centre make a fan
     (radial) frame: the direction at a point is the ray from the centre through it.  A building
     with a straight part and a radial part, or with turned wings, simply has several frames;
  2. walls that touch each other form a BLOCK; the block takes the frame that explains its walls
     best (a single wall that clearly follows another frame is moved to it and listed);
  3. every wall becomes a relation to the grids: "parallel to grid C, offset d" on a square frame,
     "radial, between grids 8 and 8', 40 % from 8" or "across the fan" on a radial one.  Walls on
     one line share that line; ends are closed onto the walls they meet.

A square-grid building is the one-zone case of the same thing: nothing is special about radial.

  wall_frame.py grids FILE.pdf PAGE --bubbles bubbles-pN.json --ids 32,15,12 --names "7,7',8" [--out grids.csv]
      For each named grid bubble (raster_grid.py bubbles), find the direction of the grid line that
      leaves it (the ray with the most ink) -> grids.csv: name, x0, y0, x1, y1 (page pixels), angle.
      On a vector page write grids.csv from the linework instead (two points per grid line).
  wall_frame.py regularise walls.csv --grids grids.csv [--source scan|eye|vector] [--tol-deg N]
                [--join N] [--line-tol N] [--unit-mm N] [--out framed.csv] [--overlay FILE.pdf PAGE out.png]
      walls.csv: id, x0, y0, x1, y1 (or x0_px ...), any consistent unit; grids.csv in the same unit.
      --source   how the walls were read.  It sets how far a wall may be turned to its frame:
                 vector 0.2 deg (the file is exact: only rounding is removed), scan 2.5, eye 4.
                 A wall further off than that is NOT turned: it keeps its drawn direction and is
                 listed as off-frame to confirm (SKILL.md rule 6, preserve drawn geometry).
      --join     how close an end must be to another wall to count as touching (default 12 units)
      --line-tol walls of one block and direction closer than this share one line (default 3 units)
      --unit-mm  mm per unit, to print movements in mm
      --openings openings.csv (id, x0, y0, x1, y1: each door / window opening, jamb to jamb, same unit).
                 A WALL CONTINUES THROUGH A DOOR: the door needs a host.  Each opening is joined with the
                 walls on its line that touch it (--open-reach along, --open-off across, default 300 / 150
                 units = mm) and the run becomes one wall.  An opening with no wall on its line gets a
                 wall made from the opening itself, flagged LOW CONFIDENCE.
      Output columns added: block, zone (frame), relation, offset (to the named grid; on a fan: distance
      from the centre), moved, turned_deg, flag.

Limits: straight walls only (a wall drawn as an arc is listed off-frame); a block that runs through
two zones takes one frame (walls that clearly follow the other are moved and listed); when two
frames fit a block nearly as well the report says CONFIRM THE ZONE.  The frame fixes DIRECTIONS and
shared lines; positions still come from the reading until they are tied to written dimensions.
`--selftest` checks a square plan (exact one unchanged), a two-zone plan and a radial fan.
"""
import argparse, csv, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TOL = {"vector": 0.2, "scan": 2.5, "eye": 4.0}


# ----------------------------------------------------------------------------- geometry
def ang90(a):
    """Fold a direction (deg) to the frame range [0, 90): a wall and its perpendicular give one value."""
    return a % 90.0


def diff90(a, b):
    """Smallest signed difference between two frame directions, in (-45, 45]."""
    d = (a - b) % 90.0
    return d - 90.0 if d > 45.0 else d


def direction(w):
    return math.degrees(math.atan2(w["y1"] - w["y0"], w["x1"] - w["x0"])) % 180.0


def length(w):
    return math.hypot(w["x1"] - w["x0"], w["y1"] - w["y0"])


def pt_seg(px, py, w):
    """Distance from a point to a wall segment."""
    dx, dy = w["x1"] - w["x0"], w["y1"] - w["y0"]
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - w["x0"]) * dx + (py - w["y0"]) * dy) / L2))
    return math.hypot(px - (w["x0"] + t * dx), py - (w["y0"] + t * dy))


def pt_line(px, py, g):
    """Signed distance from a point to an infinite line through (x0,y0)-(x1,y1)."""
    dx, dy = g["x1"] - g["x0"], g["y1"] - g["y0"]
    L = math.hypot(dx, dy)
    return ((px - g["x0"]) * dy - (py - g["y0"]) * dx) / L


def mean90(walls):
    """Length-weighted mean frame direction of some walls (angles folded to 90 deg)."""
    s = c = 0.0
    for w in walls:
        a = math.radians(4.0 * direction(w))
        s += length(w) * math.sin(a); c += length(w) * math.cos(a)
    return round(math.degrees(math.atan2(s, c)) / 4.0, 6) % 90.0


# ----------------------------------------------------------------------------- blocks and frames
def blocks_of(walls, join):
    parent = list(range(len(walls)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(walls):
        for j, b in enumerate(walls):
            if j <= i:
                continue
            if min(pt_seg(a["x0"], a["y0"], b), pt_seg(a["x1"], a["y1"], b), pt_seg(b["x0"], b["y0"], a), pt_seg(b["x1"], b["y1"], a)) <= join:
                parent[find(i)] = find(j)
    out = {}
    for i in range(len(walls)):
        out.setdefault(find(i), []).append(i)
    return sorted(out.values(), key=lambda g: -len(g))


def frames_of(grids, par_tol=0.3, fan_tol=0.35):
    """The frames a set of grid lines defines.  A frame answers: which way does the building run at point p?
      square frame: grid lines that are parallel or square to each other -> one direction everywhere;
      fan frame:    three or more grid lines that meet in one centre     -> the direction of the ray from the centre.
    Returns a list of dict(kind, name, grids, angle | centre)."""
    frames, used = [], set()
    order = sorted(range(len(grids)), key=lambda i: grids[i]["angle"] % 90.0)
    sets = []
    for i in order:                                              # group by folded direction
        for st in sets:
            if abs(diff90(grids[i]["angle"], grids[st[0]]["angle"])) <= par_tol:
                st.append(i); break
        else:
            sets.append([i])
    singles = [st[0] for st in sets if len(st) == 1]
    # fan: lines of different directions through one point
    fan = list(singles)
    centre = None
    while len(fan) >= 3:
        n = [((g["y1"] - g["y0"]) / length(g), -(g["x1"] - g["x0"]) / length(g)) for g in (grids[i] for i in fan)]
        b = [nx * grids[i]["x0"] + ny * grids[i]["y0"] for (nx, ny), i in zip(n, fan)]
        sxx = sum(v[0] * v[0] for v in n); sxy = sum(v[0] * v[1] for v in n); syy = sum(v[1] * v[1] for v in n)
        det = sxx * syy - sxy * sxy
        if abs(det) < 1e-9:
            break
        bx = sum(v[0] * t for v, t in zip(n, b)); by = sum(v[1] * t for v, t in zip(n, b))
        cx, cy = (syy * bx - sxy * by) / det, (sxx * by - sxy * bx) / det
        # misfit of each line as an angle seen from its own start point
        err = [abs(math.degrees(math.atan2(abs(v[0] * cx + v[1] * cy - t), math.hypot(cx - grids[i]["x0"], cy - grids[i]["y0"]) + 1e-9)))
               for v, t, i in zip(n, b, fan)]
        if max(err) <= fan_tol:
            centre = (cx, cy); break
        fan.pop(err.index(max(err)))
    if centre and len(fan) >= 3:
        names = [grids[i]["name"] for i in sorted(fan, key=lambda i: math.atan2(grids[i]["y0"] - centre[1], grids[i]["x0"] - centre[0]))]
        frames.append({"kind": "fan", "name": f"fan {names[0]}..{names[-1]}", "grids": [grids[i] for i in fan], "centre": centre,
                       "misfit": max(err)})
        used.update(fan)
    for st in sets:
        if len(st) == 1 and st[0] in used:
            continue
        gs = [grids[i] for i in st]
        s = c = 0.0
        for g in gs:
            a = math.radians(4.0 * g["angle"]); s += math.sin(a); c += math.cos(a)
        frames.append({"kind": "square", "name": "grid " + "/".join(g["name"] for g in gs[:3]) + ("..." if len(gs) > 3 else ""),
                       "grids": gs, "angle": round(math.degrees(math.atan2(s, c)) / 4.0, 6) % 90.0})
    return frames


def field(frame, x, y):
    """Direction of the frame at a point, folded to [0, 90)."""
    if frame["kind"] == "square":
        return frame["angle"]
    return math.degrees(math.atan2(y - frame["centre"][1], x - frame["centre"][0])) % 90.0


def mid(w):
    return (w["x0"] + w["x1"]) / 2.0, (w["y0"] + w["y1"]) / 2.0


def misfit(walls, frame):
    """Length-weighted RMS angle between walls as read and the frame."""
    tot = sum(length(w) for w in walls) or 1.0
    return math.sqrt(sum(length(w) * diff90(direction(w), field(frame, *mid(w))) ** 2 for w in walls) / tot)


def frame_for(block, frames, tol):
    """-> (frame or None, note).  The frame that explains the block's walls best."""
    if not frames:
        return None, "no grids given: the block's own mean direction"
    c = sorted(((misfit(block, f), f) for f in frames), key=lambda t: t[0])
    if c[0][0] > tol:
        return None, f"no grid frame within {tol:g} deg (closest: {c[0][1]['name']}, {c[0][0]:.1f} deg): own direction kept, confirm"
    note = f"fits {c[0][1]['name']} to {c[0][0]:.1f} deg"
    if len(c) > 1 and c[1][0] <= tol and c[1][0] - c[0][0] < 0.5:
        note += f"; {c[1][1]['name']} fits nearly as well ({c[1][0]:.1f} deg): CONFIRM THE ZONE"
    return c[0][1], note


def line_x(p, a, q, b):
    """Intersection of line (point p, direction a deg) with line (point q, direction b deg), or None."""
    ax, ay, bx, by = math.cos(math.radians(a)), math.sin(math.radians(a)), math.cos(math.radians(b)), math.sin(math.radians(b))
    det = ax * by - ay * bx
    if abs(det) < 1e-9:
        return None
    t = ((q[0] - p[0]) * by - (q[1] - p[1]) * bx) / det
    return p[0] + t * ax, p[1] + t * ay


def relation(w, frame):
    """The wall in words, relative to the grids of its frame."""
    mx, my = mid(w)
    gs = frame["grids"]
    if frame["kind"] == "square":
        same = [g for g in gs if min((direction(w) - g["angle"]) % 180.0, (g["angle"] - direction(w)) % 180.0) < 1.0]
        if same:
            ref = min(same, key=lambda g: abs(pt_line(mx, my, g)))
            return f"parallel to grid {ref['name']}", round(pt_line(mx, my, ref), 1)
        ref = min(gs, key=lambda g: abs(pt_line(w["x0"], w["y0"], g)))
        return f"square to grid {ref['name']}", ""
    cx, cy = frame["centre"]
    th = lambda x, y: math.degrees(math.atan2(y - cy, x - cx))
    rays = sorted(((th(g["x0"], g["y0"]), g["name"]) for g in gs))
    t = th(mx, my)
    where = f"outside the fan, beyond grid {rays[0][1] if t < rays[0][0] else rays[-1][1]}"
    for (t0, n0), (t1, n1) in zip(rays, rays[1:]):
        if t0 <= t <= t1:
            f = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
            where = f"on grid {n0}" if f < 0.04 else f"on grid {n1}" if f > 0.96 else f"between grids {n0} and {n1}, {f:.0%} from {n0}"
    radial = abs(diff90(direction(w), t)) < 1.0 and min((direction(w) - t) % 180.0, (t - direction(w)) % 180.0) < 45.0
    return ("radial (points at the fan centre), " if radial else "across the fan (square to the ray through its middle), ") + where, \
        round(math.hypot(mx - cx, my - cy), 1)


def regularise(walls, grids, tol, join=12.0, line_tol=3.0):
    """walls: list of dict(id, x0, y0, x1, y1).  Returns (new list with frame columns, report); input is not changed."""
    out = [dict(w) for w in walls]
    frames = frames_of(grids)
    report = []
    for w in out:
        w["_orig"] = (w["x0"], w["y0"], w["x1"], w["y1"])
        w["flag"] = ""
    for bi, idx in enumerate(blocks_of(out, join)):
        blk = [out[i] for i in idx]
        frame, note = frame_for(blk, frames, tol)
        own = None
        if frame is None:
            own = mean90(blk)
            keep = [w for w in blk if abs(diff90(direction(w), own)) <= tol]
            own = mean90(keep or blk)
        zone = frame["name"] if frame else "own"
        report.append((bi, len(blk), zone, note))
        on = []
        for w in blk:
            w["block"], w["zone"] = bi, zone
            mx, my = mid(w)
            phi = field(frame, mx, my) if frame else own
            d = diff90(direction(w), phi)
            fr = frame
            if abs(d) > tol:
                # the block's frame does not explain this wall: does another frame?
                alt = sorted(((abs(diff90(direction(w), field(f, mx, my))), f) for f in frames if f is not frame), key=lambda t: t[0])
                if alt and alt[0][0] <= tol / 2.0:
                    fr = alt[0][1]; phi = field(fr, mx, my); d = diff90(direction(w), phi)
                    w["zone"], w["flag"] = fr["name"], f"FOLLOWS {fr['name']}, not its block's frame: confirm the zone"
                else:
                    w["relation"], w["turned_deg"] = "off-frame: drawn direction kept", 0.0
                    w["flag"] = f"OFF-FRAME {d:+.1f} deg: confirm (angled or curved wall?)"
                    continue
            w["_a"] = (direction(w) - d) % 180.0                                   # the frame's direction for this wall
            w["_p"] = (mx, my); w["_fr"] = fr
            w["turned_deg"] = round(-d, 2)
            on.append(w)
        # walls on one line share the line
        par = list(range(len(on)))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        for i, a in enumerate(on):
            for j in range(i + 1, len(on)):
                b = on[j]
                da = min((a["_a"] - b["_a"]) % 180.0, (b["_a"] - a["_a"]) % 180.0)
                if da > 0.5:
                    continue
                la = {"x0": a["_p"][0], "y0": a["_p"][1], "x1": a["_p"][0] + math.cos(math.radians(a["_a"])), "y1": a["_p"][1] + math.sin(math.radians(a["_a"]))}
                if abs(pt_line(b["_p"][0], b["_p"][1], la)) <= line_tol:
                    par[find(i)] = find(j)
        groups = {}
        for i in range(len(on)):
            groups.setdefault(find(i), []).append(on[i])
        for gi, grp in enumerate(groups.values()):
            L = sum(length(w) for w in grp)
            s = sum(length(w) * math.sin(math.radians(2 * w["_a"])) for w in grp); c = sum(length(w) * math.cos(math.radians(2 * w["_a"])) for w in grp)
            a = (math.degrees(math.atan2(s, c)) / 2.0) % 180.0
            px = sum(length(w) * w["_p"][0] for w in grp) / L; py = sum(length(w) * w["_p"][1] for w in grp) / L
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            for w in grp:
                w["_a"], w["_q"], w["_g"] = a, (px, py), gi
                w["_s"] = sorted(((x - px) * ca + (y - py) * sa) for x, y in ((w["x0"], w["y0"]), (w["x1"], w["y1"])))
        # close the ends onto the crossing walls of the block
        new_s = {}
        for w in on:
            ca, sa = math.cos(math.radians(w["_a"])), math.sin(math.radians(w["_a"]))
            ends = list(w["_s"])
            for k in (0, 1):
                ex, ey = w["_q"][0] + ends[k] * ca, w["_q"][1] + ends[k] * sa
                best = None
                for c in on:
                    if c["_g"] == w["_g"] or min((c["_a"] - w["_a"]) % 180.0, (w["_a"] - c["_a"]) % 180.0) < 30.0:
                        continue
                    cc, cs = math.cos(math.radians(c["_a"])), math.sin(math.radians(c["_a"]))
                    seg = {"x0": c["_q"][0] + c["_s"][0] * cc, "y0": c["_q"][1] + c["_s"][0] * cs, "x1": c["_q"][0] + c["_s"][1] * cc, "y1": c["_q"][1] + c["_s"][1] * cs}
                    if pt_seg(ex, ey, seg) > join:
                        continue
                    x = line_x(w["_q"], w["_a"], c["_q"], c["_a"])
                    if x is None:
                        continue
                    st = (x[0] - w["_q"][0]) * ca + (x[1] - w["_q"][1]) * sa
                    if abs(st - ends[k]) <= 2.0 * join and (best is None or abs(st - ends[k]) < abs(best - ends[k])):
                        best = st
                if best is not None:
                    ends[k] = best
            new_s[id(w)] = ends
        for w in on:
            ca, sa = math.cos(math.radians(w["_a"])), math.sin(math.radians(w["_a"]))
            s0, s1 = new_s[id(w)]
            w["x0"], w["y0"], w["x1"], w["y1"] = w["_q"][0] + s0 * ca, w["_q"][1] + s0 * sa, w["_q"][0] + s1 * ca, w["_q"][1] + s1 * sa
            if w["_fr"]:
                w["relation"], w["offset"] = relation(w, w["_fr"])
            else:
                w["relation"], w["offset"] = "block's own direction (no grid)", ""
    for w in out:
        o = w.pop("_orig")
        # how far the wall LINE moved (end closing changes the length on purpose and is not counted)
        w["moved"] = round(max(pt_inf(o[0], o[1], w), pt_inf(o[2], o[3], w)), 1)
        for k in ("_a", "_p", "_q", "_s", "_g", "_fr"):
            w.pop(k, None)
        for k in ("relation", "offset", "flag", "turned_deg"):
            w.setdefault(k, "")
        for k in ("x0", "y0", "x1", "y1"):
            w[k] = round(w[k], 2)
    return out, report, frames


def bridge_openings(walls, openings, reach=300.0, off=150.0):
    """A wall continues through a door: the door needs a host.  walls = framed rows; openings = rows
    (id, x0, y0, x1, y1) of door / window openings read from the sheet (jamb to jamb), same unit.
    An opening is treated as a piece of wall: it is joined with the walls that lie on its line and
    touch it, and the whole run becomes ONE wall.  Returns (new wall list, report lines)."""
    def adiff(a, b):
        return min((a - b) % 180.0, (b - a) % 180.0)
    n = len(walls)
    nodes = [dict(w) for w in walls] + [dict(o, _open=True) for o in openings]
    par = list(range(len(nodes)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for oi in range(n, len(nodes)):
        o = nodes[oi]
        if length(o) == 0:
            continue
        od = direction(o); ca, sa = math.cos(math.radians(od)), math.sin(math.radians(od))
        os_ = sorted((o["x0"] * ca + o["y0"] * sa, o["x1"] * ca + o["y1"] * sa))
        for wi in range(len(nodes)):
            w = nodes[wi]
            if wi == oi or length(w) == 0 or str(w.get("flag", "")).startswith("OFF-FRAME"):
                continue
            if adiff(direction(w), od) > 1.0 or abs(pt_line(*mid(w), o)) > off:
                continue
            ws = sorted((w["x0"] * ca + w["y0"] * sa, w["x1"] * ca + w["y1"] * sa))
            if ws[0] - reach <= os_[1] and os_[0] - reach <= ws[1]:                 # touching or overlapping along the line
                par[find(wi)] = find(oi)
    comps = {}
    for i in range(len(nodes)):
        comps.setdefault(find(i), []).append(i)
    out, rep, lone = [], [], 0
    for members in comps.values():
        ws = [nodes[i] for i in members if i < n]
        os2 = [nodes[i] for i in members if i >= n]
        if not os2:
            out.extend(ws); continue
        base = ws or os2
        L = sum(length(w) for w in base)
        a = direction(max(base, key=length))
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        o = sum(length(w) * (-mid(w)[0] * sa + mid(w)[1] * ca) for w in base) / L       # the walls give the line, not the door symbol
        st = [x * ca + y * sa for w in ws + os2 for x, y in ((w["x0"], w["y0"]), (w["x1"], w["y1"]))]
        s0, s1 = min(st), max(st)
        m = dict(max(ws, key=length)) if ws else {"block": "", "zone": "", "relation": "", "offset": "", "turned_deg": "", "moved": ""}
        m["id"] = "+".join(str(w["id"]) for w in ws) if ws else "open-" + str(os2[0]["id"])
        m["x0"], m["y0"], m["x1"], m["y1"] = (round(v, 2) for v in (s0 * ca - o * sa, s0 * sa + o * ca, s1 * ca - o * sa, s1 * sa + o * ca))
        m["openings"] = " ".join(str(x["id"]) for x in os2)
        if not ws:
            lone += 1
            m["flag"] = "HOST WALL NOT READ: wall made from the opening only, LOW CONFIDENCE (thin wall? check the type and how far it runs)"
        elif len(ws) > 1:
            m["flag"] = (str(m.get("flag", "")) + " " if m.get("flag") else "") + f"merged {len(ws)} walls through {len(os2)} opening(s): check they are one type"
        out.append(m)
        rep.append((m["id"], len(ws), len(os2)))
    # close the new ends onto crossing walls
    for m in out:
        if not m.get("openings"):
            continue
        a = direction(m)
        for k in ("0", "1"):
            ex, ey = m["x" + k], m["y" + k]
            best = None
            for c in out:
                if c is m or length(c) == 0 or adiff(direction(c), a) < 30.0 or pt_seg(ex, ey, c) > reach:
                    continue
                x = line_x((ex, ey), a, (c["x0"], c["y0"]), direction(c))
                if x and (best is None or math.hypot(x[0] - ex, x[1] - ey) < math.hypot(best[0] - ex, best[1] - ey)):
                    best = x
            if best and math.hypot(best[0] - ex, best[1] - ey) <= reach:
                m["x" + k], m["y" + k] = round(best[0], 2), round(best[1], 2)
    for w in out:
        w.setdefault("openings", "")
    used = set(x for m in out for x in str(m["openings"]).split())
    return out, {"openings": len(openings), "hosted": len(used), "runs": len(rep), "merged_walls": sum(r[1] for r in rep),
                 "from_opening_only": lone, "walls_before": n, "walls_after": len(out)}


def pt_inf(px, py, w):
    if length(w) == 0:
        return 0.0
    return abs(pt_line(px, py, w))


# ----------------------------------------------------------------------------- files
def read_walls(path):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8-sig")))
    out = []
    for r in rows:
        g = lambda k: float(r[k] if k in r and r[k] != "" else r[k + "_px"])
        w = {"id": r.get("id", len(out)), "x0": g("x0"), "y0": g("y0"), "x1": g("x1"), "y1": g("y1")}
        if "name" in r:
            w["name"] = r["name"]
        out.append(w)
    return out


def read_grids(path):
    out = []
    for r in csv.DictReader(open(path, newline="", encoding="utf-8-sig")):
        g = {"name": r["name"], "x0": float(r["x0"]), "y0": float(r["y0"]), "x1": float(r["x1"]), "y1": float(r["y1"])}
        g["angle"] = math.degrees(math.atan2(g["y1"] - g["y0"], g["x1"] - g["x0"])) % 180.0
        out.append(g)
    return out


def cmd_regularise(n):
    walls = read_walls(n.walls)
    grids = read_grids(n.grids) if n.grids else []
    tol = n.tol_deg if n.tol_deg is not None else TOL[n.source]
    out, report, frames = regularise(walls, grids, tol, n.join, n.line_tol)
    u = n.unit_mm
    fmt = (lambda v: f"{v * u:.0f} mm") if u else (lambda v: f"{v:.1f}")
    print(f"{len(grids)} grid lines give {len(frames)} frame(s):")
    for f in frames:
        if f["kind"] == "fan":
            print(f"  {f['name']}: RADIAL, {len(f['grids'])} grid lines meet in one centre at ({f['centre'][0]:.0f}, {f['centre'][1]:.0f}), "
                  f"worst line {f['misfit']:.2f} deg off; the direction changes from point to point")
        else:
            print(f"  {f['name']}: SQUARE, {len(f['grids'])} grid line(s), direction {f['angle']:.2f} deg everywhere")
    print(f"{len(walls)} walls in {len(report)} block(s); walls read as '{n.source}', turned at most {tol:g} deg")
    for bi, cnt, zone, note in report:
        if (len(frames) > 1 and cnt > 1) or "confirm" in note.lower():
            print(f"  block {bi}: {cnt} walls, zone '{zone}'; {note}")
    singles = sum(1 for r in report if r[1] == 1)
    if singles:
        print(f"  {singles} wall(s) touch no other wall: each is a block of its own (a gap in the reading, or free-standing)")
    moved = sorted(w["moved"] for w in out)
    off = [w for w in out if str(w["flag"]).startswith("OFF-FRAME")]
    other = [w for w in out if str(w["flag"]).startswith("FOLLOWS")]
    if other:
        print(f"walls that follow another frame than their block: {len(other)} (ids " + ", ".join(str(w["id"]) for w in other) + "): confirm the zone")
    print(f"moved: median {fmt(moved[len(moved) // 2])}, max {fmt(moved[-1])}; off-frame walls kept as drawn: {len(off)}"
          + (" (ids " + ", ".join(str(w["id"]) for w in off) + ")" if off else ""))
    extra = []
    if n.openings:
        ops = read_walls(n.openings)
        out, br = bridge_openings(out, ops, n.open_reach, n.open_off)
        extra = ["openings"]
        print(f"openings: {br['openings']} read, every one needs a host wall. {br['runs']} wall runs now pass through them "
              f"({br['merged_walls']} wall pieces joined; {br['walls_before']} walls -> {br['walls_after']}); "
              f"{br['from_opening_only']} opening(s) had no wall read on their line: a wall was made from the opening itself, LOW CONFIDENCE")
        if br["hosted"] != br["openings"]:
            print(f"  WARNING: {br['openings'] - br['hosted']} opening(s) still without a host")
    path = n.out or n.walls.replace(".csv", "-framed.csv")
    keys = ["id"] + (["name"] if any("name" in w for w in out) else []) + ["x0", "y0", "x1", "y1", "block", "zone", "relation", "offset", "moved", "turned_deg", "flag"] + extra
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore", restval="")
        wr.writeheader(); wr.writerows(out)
    print("wrote", path)
    if n.overlay:
        draw(n.overlay[0], int(n.overlay[1]), n.overlay[2], walls, out, grids)
        print("wrote", n.overlay[2], "(grey = as read, green = framed, orange = off-frame, blue = grid lines)")
    return out


def draw(pdf, page, path, before, after, grids, pad=40):
    import pdfio
    from raster_grid import scan_dpi
    from PIL import ImageDraw
    pg = pdfio.Page(pdf, page)
    dpi = min(float(scan_dpi(pg) or 150.0), 300.0)
    im = pg.render(round(dpi))
    xs = [v for w in before for v in (w["x0"], w["x1"])]; ys = [v for w in before for v in (w["y0"], w["y1"])]
    box = (int(max(0, min(xs) - pad)), int(max(0, min(ys) - pad)), int(min(im.width, max(xs) + pad)), int(min(im.height, max(ys) + pad)))
    z = 3
    im = im.crop(box).resize(((box[2] - box[0]) * z, (box[3] - box[1]) * z))
    d = ImageDraw.Draw(im)
    P = lambda x, y: ((x - box[0]) * z, (y - box[1]) * z)
    for g in grids:
        dx, dy = g["x1"] - g["x0"], g["y1"] - g["y0"]
        d.line((*P(g["x0"] - 3 * dx, g["y0"] - 3 * dy), *P(g["x1"] + 3 * dx, g["y1"] + 3 * dy)), fill=(90, 140, 255), width=1)
    for w in before:
        d.line((*P(w["x0"], w["y0"]), *P(w["x1"], w["y1"])), fill=(150, 150, 150), width=2)
    for w in after:
        col = (255, 140, 0) if str(w["flag"]).startswith("OFF-FRAME") else (0, 170, 0)
        d.line((*P(w["x0"], w["y0"]), *P(w["x1"], w["y1"])), fill=col, width=4)
        mx, my = P((w["x0"] + w["x1"]) / 2, (w["y0"] + w["y1"]) / 2)
        d.text((mx + 5, my + 4), str(w["id"]), fill=(0, 100, 0))
    im.save(path)


def cmd_grids(n):
    """Direction of the grid line leaving each named bubble: the ray with the most ink."""
    import json
    import numpy as np
    import pdfio
    from raster_grid import ink_of
    data = json.load(open(n.bubbles, encoding="utf-8"))
    by = {c["id"]: c for c in data["circles"]}
    dpi = float(data["found_at_dpi"])
    k = dpi / 72.0
    pg = pdfio.Page(n.pdf, n.page)
    ink = ink_of(pg.render(round(dpi)), np)
    H, W = ink.shape
    ids = [int(v) for v in n.ids.split(",")]
    names = n.names.split(",") if n.names else [str(i) for i in ids]
    if len(names) != len(ids):
        raise SystemExit("--names must list one name per id")
    rows = []
    L = n.length
    for i, name in zip(ids, names):
        c = by[i]
        cx, cy, r = c["x"] * k, c["y"] * k, c["r"] * k
        t = np.arange(r + 3, r + 3 + L)
        best = (0.0, 0.0)
        for step, span in ((0.5, None), (0.05, 1.0)):
            centre = best[1]
            angs = np.arange(0, 360, step) if span is None else np.arange(centre - span, centre + span, step)
            for a in angs:
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                xs = np.clip((cx + t * ca).round().astype(int), 0, W - 1); ys = np.clip((cy + t * sa).round().astype(int), 0, H - 1)
                inside = ((cx + t * ca) >= 0) & ((cx + t * ca) < W) & ((cy + t * sa) >= 0) & ((cy + t * sa) < H)
                hit = np.maximum(ink[ys, xs], np.maximum(ink[np.clip(ys + 1, 0, H - 1), xs], ink[ys, np.clip(xs + 1, 0, W - 1)]))
                sc = float((hit * inside).sum()) / L
                if sc > best[0]:
                    best = (sc, float(a))
        sc, a = best
        x1, y1 = cx + (r + L) * math.cos(math.radians(a)), cy + (r + L) * math.sin(math.radians(a))
        rows.append({"name": name.strip(), "x0": round(cx, 1), "y0": round(cy, 1), "x1": round(x1, 1), "y1": round(y1, 1),
                     "angle": round(a % 180.0, 2), "ink": round(sc, 2), "bubble": i})
        print(f"  grid {name.strip():<4} from bubble #{i}: direction {a % 180.0:.2f} deg, ink along the ray {sc:.0%}" + ("  <-- WEAK: check on the overlay" if sc < 0.35 else ""))
    path = n.out or os.path.join(os.path.dirname(n.bubbles), f"grids-p{n.page}.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader(); wr.writerows(rows)
    dirs = [r["angle"] % 90.0 for r in rows]
    fan = max(dirs) - min(dirs) if len(dirs) > 1 else 0.0
    kind = "ONE direction: a square grid" if fan < 0.5 else f"directions spread over {fan:.1f} deg: turned wings or a radial fan, so more than one zone"
    print(f"wrote {path} (page pixels at {dpi:.0f} dpi). {kind}")
    return rows


# ----------------------------------------------------------------------------- self-test
def selftest():
    import random
    rnd = random.Random(7)

    def W(i, x0, y0, x1, y1):
        return {"id": i, "x0": float(x0), "y0": float(y0), "x1": float(x1), "y1": float(y1)}

    def rot(w, deg, cx=0.0, cy=0.0):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        f = lambda x, y: ((x - cx) * c - (y - cy) * s + cx, (x - cx) * s + (y - cy) * c + cy)
        (a, b), (e, g) = f(w["x0"], w["y0"]), f(w["x1"], w["y1"])
        return W(w["id"], a, b, e, g)

    def noisy(w, n):
        return W(w["id"], w["x0"] + rnd.uniform(-n, n), w["y0"] + rnd.uniform(-n, n), w["x1"] + rnd.uniform(-n, n), w["y1"] + rnd.uniform(-n, n))

    room = [W(0, 100, 100, 500, 100), W(1, 100, 400, 500, 400), W(2, 100, 100, 100, 400), W(3, 500, 100, 500, 400), W(4, 300, 100, 300, 400), W(5, 100, 250, 300, 250)]
    grid_sq = [{"name": "A", "x0": 100, "y0": 0, "x1": 100, "y1": 600, "angle": 90.0}, {"name": "1", "x0": 0, "y0": 100, "x1": 600, "y1": 100, "angle": 0.0}]
    # 1. an exact (vector) square plan comes back unchanged
    out, rep, fr = regularise(room, grid_sq, TOL["vector"])
    assert len(fr) == 1 and fr[0]["kind"] == "square", fr
    assert max(w["moved"] for w in out) == 0.0 and all(not w["flag"] for w in out), [(w["moved"], w["flag"]) for w in out]
    assert all(abs(w[k] - t[k]) < 1e-6 for w, t in zip(out, room) for k in ("x0", "y0", "x1", "y1"))
    assert out[4]["relation"] == "parallel to grid A" and abs(abs(out[4]["offset"]) - 200.0) < 1e-6, out[4]
    # ... and a wall drawn 3 degrees off is kept, not straightened
    skew = room + [W(6, 300, 250, 500, 260.5)]
    out, rep, fr = regularise(skew, grid_sq, TOL["vector"])
    assert out[6]["flag"].startswith("OFF-FRAME") and out[6]["moved"] == 0.0 and max(w["moved"] for w in out[:6]) == 0.0, out[6]
    # 2. the same plan read by eye (ends +/- 4 units): straight again, ends closed
    out, rep, fr = regularise([noisy(w, 4) for w in room], grid_sq, TOL["eye"])
    assert all(abs(diff90(direction(w), 0.0)) < 0.01 for w in out), [direction(w) for w in out]
    worst = max(min(abs(w[k] - t[k]) for k in ("x0", "x1")) + min(abs(w[k] - t[k]) for k in ("y0", "y1")) for w, t in zip(out, room))
    assert worst < 8.0 and len(rep) == 1, (worst, rep)
    assert min(abs(out[4][k] - out[0]["y0"]) for k in ("y0", "y1")) < 0.02, (out[4], out[0])   # the partition ends ON the top wall
    # 3. two zones: a square block and a block turned 5 degrees with its own grid line
    east = [rot(W(10 + w["id"], w["x0"] + 700, w["y0"], w["x1"] + 700, w["y1"]), 5.0, 1000, 250) for w in room]
    g5 = {"name": "8'", "x0": 800, "y0": 0, "x1": 800 - 600 * math.sin(math.radians(5)), "y1": 600 * math.cos(math.radians(5))}
    g5["angle"] = math.degrees(math.atan2(g5["y1"] - g5["y0"], g5["x1"] - g5["x0"])) % 180.0
    out, rep, fr = regularise([noisy(w, 3) for w in room + east], grid_sq + [g5], TOL["eye"])
    zones = {w["id"]: w["zone"] for w in out}
    assert all(zones[i] == "grid A/1" or zones[i] == "grid 1/A" for i in range(6)) and all(zones[10 + i] == "grid 8'" for i in range(6)), zones
    assert all(abs(diff90(direction(w), 5.0)) < 0.05 for w in out[6:]), [direction(w) for w in out[6:]]
    # 4. a radial fan: 5 grid lines through one centre, rooms with radial side walls and chord cross walls
    C = (0.0, 6000.0)
    ray = lambda deg, r: (C[0] + r * math.sin(math.radians(deg)), C[1] - r * math.cos(math.radians(deg)))
    fan_g = []
    for i, deg in enumerate((-3.0, -1.5, 0.0, 1.5, 3.0)):
        (x0, y0), (x1, y1) = ray(deg, 6100), ray(deg, 5600)
        fan_g.append({"name": str(i + 1), "x0": x0, "y0": y0, "x1": x1, "y1": y1, "angle": math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180.0})
    truth, k = [], 0
    for d0, d1 in ((-3.0, -1.5), (-1.2, 0.4), (0.4, 2.6)):
        for dd in (d0, d1):
            truth.append(W(k, *ray(dd, 5950), *ray(dd, 5700))); k += 1               # radial side walls
        for r in (5950, 5700):
            m = ray((d0 + d1) / 2, r); h = r * math.tan(math.radians((d1 - d0) / 2))
            t = math.radians((d0 + d1) / 2)
            truth.append(W(k, m[0] - h * math.cos(t), m[1] - h * math.sin(t), m[0] + h * math.cos(t), m[1] + h * math.sin(t))); k += 1
    out, rep, fr = regularise([noisy(w, 3) for w in truth], fan_g, TOL["eye"])
    assert fr[0]["kind"] == "fan" and math.hypot(fr[0]["centre"][0] - C[0], fr[0]["centre"][1] - C[1]) < 1.0, fr
    err = max(abs(diff90(direction(w), direction(t))) for w, t in zip(out, truth))
    raw = max(abs(diff90(direction(noisy(t, 3)), direction(t))) for t in truth)
    assert err < 0.15 and all(w["zone"].startswith("fan") for w in out), (err, [w["zone"] for w in out])
    assert "radial" in out[0]["relation"] and "across the fan" in out[2]["relation"], (out[0]["relation"], out[2]["relation"])
    # 5. doors: a wall drawn in two pieces around a door becomes one wall; a door with no wall read still gets a host
    two = [W("a", 0, 0, 2000, 0), W("b", 3000, 0, 6000, 0), W("c", 6000, -3000, 6000, 3000), W("d", 0, 3000, 2500, 3000)]
    ops = [W("D1", 2000, 5, 3000, 5), W("D2", 2500, 3000, 3500, 3000), W("D3", 9000, 9000, 9900, 9000)]
    got, br = bridge_openings(two, ops)
    ids = {w["id"]: w for w in got}
    assert "a+b" in ids and abs(ids["a+b"]["x0"]) < 1e-6 and abs(ids["a+b"]["x1"] - 6000) < 1e-6 and abs(ids["a+b"]["y0"]) < 1e-6, ids.keys()
    assert abs(max(ids["d"]["x0"], ids["d"]["x1"]) - 3500) < 1e-6 and ids["d"]["openings"] == "D2", ids["d"]
    assert "open-D3" in ids and "LOW CONFIDENCE" in ids["open-D3"]["flag"] and br["hosted"] == 3 and len(got) == 4, (br, ids.keys())
    print(f"selftest OK: exact square plan unchanged (0 moved) and a 3 deg wall kept as drawn; the same plan read by eye "
          f"straightened and closed (worst end {worst:.1f} units from the truth); two zones (square + turned 5 deg) each got their own grid; "
          f"radial fan found from 5 grid lines, walls within {err:.2f} deg of the truth (as read: up to about {raw:.1f} deg); "
          f"walls joined through doors, every opening hosted")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    g = sub.add_parser("grids")
    g.add_argument("pdf"); g.add_argument("page", type=int)
    g.add_argument("--bubbles", required=True); g.add_argument("--ids", required=True); g.add_argument("--names")
    g.add_argument("--length", type=int, default=500); g.add_argument("--out")
    r = sub.add_parser("regularise")
    r.add_argument("walls"); r.add_argument("--grids")
    r.add_argument("--source", choices=list(TOL), default="scan"); r.add_argument("--tol-deg", type=float)
    r.add_argument("--join", type=float, default=12.0); r.add_argument("--line-tol", type=float, default=3.0)
    r.add_argument("--openings"); r.add_argument("--open-reach", type=float, default=300.0); r.add_argument("--open-off", type=float, default=150.0)
    r.add_argument("--unit-mm", type=float); r.add_argument("--out"); r.add_argument("--overlay", nargs=3, metavar=("PDF", "PAGE", "PNG"))
    n = ap.parse_args()
    if n.selftest:
        return selftest()
    if n.cmd == "grids":
        cmd_grids(n)
    elif n.cmd == "regularise":
        cmd_regularise(n)
    else:
        ap.error("use: grids | regularise | --selftest")


if __name__ == "__main__":
    main()
