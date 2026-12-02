// audit_facade.cs : read-only. Run in the ARCHITECTURE document with the structure linked. One line per curtain wall.
// Columns part [VERIFIED RSUD 2026-11-30] (cw_audit.cs). Framing, floor edges, opening and end-gap parts are [THEORY]:
// added because the RSUD audit tested columns only and missed two strips cut 267 mm into edge beams.
// Thresholds [EXPERIMENTAL RSUD]: host within 700 mm, overlap 30 %, structure within 800 mm, end gap searched to 1500 mm.
// Line: mark|id|X or Y|L line|e extent|z range|H:host,d offset,t thickness,open yes/no|C:/B:/F: n,min..max face|gap end0,end1
// Done when every strip has d0, open yes, structure faces clear of L by the rule in facade.md, gaps 0; else accepted with a reason.
// Structural faces are bounding boxes: exact for axis-parallel members only. Coordinates are internal mm (ft*304.8).
string OUT = @"<log folder>\exports\facade_audit.txt"; double s = 304.8; var sb = new System.Text.StringBuilder();
var ws = new FilteredElementCollector(document).OfClass(typeof(Wall)).Cast<Wall>().Where(w => w.Location is LocationCurve && ((LocationCurve)w.Location).Curve is Line).ToList();
Func<Element, double[]> BB = e => { var b = e.get_BoundingBox(null); return b == null ? null : new double[] { b.Min.X * s, b.Min.Y * s, b.Max.X * s, b.Max.Y * s, b.Min.Z * s, b.Max.Z * s }; };
Func<Wall, double[]> G = w => { var c = ((LocationCurve)w.Location).Curve; var a = c.GetEndPoint(0); var b = c.GetEndPoint(1); var bb = w.get_BoundingBox(null); return new double[] { a.X * s, a.Y * s, b.X * s, b.Y * s, bb.Min.Z * s, bb.Max.Z * s }; };
var info = ws.Where(w => w.get_BoundingBox(null) != null).Select(w => new { w, g = G(w), cw = w.WallType.Kind == WallKind.Curtain, m = w.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)?.AsString() ?? "" }).ToList();
var cats = new[] { BuiltInCategory.OST_StructuralColumns, BuiltInCategory.OST_StructuralFraming, BuiltInCategory.OST_Floors }; var tag = new[] { "C", "B", "F" };
var str = new List<double[]>[] { new List<double[]>(), new List<double[]>(), new List<double[]>() }; int links = 0;
foreach (RevitLinkInstance li in new FilteredElementCollector(document).OfClass(typeof(RevitLinkInstance))) {
    var ld = li.GetLinkDocument(); if (ld == null) continue; links++;   // assumes the link is not moved or rotated (shared origin)
    for (int k = 0; k < 3; k++) str[k].AddRange(new FilteredElementCollector(ld).OfCategory(cats[k]).WhereElementIsNotElementType().Select(BB).Where(b => b != null)); }
sb.Append("# audit_facade | " + document.Title + " | links " + links + " | tested: columns " + str[0].Count + ", framing " + str[1].Count + ", floors " + str[2].Count + "\n");
foreach (var c in info.Where(i => i.cw)) {
    var g = c.g; bool xr = Math.Abs(g[1] - g[3]) < 5, yr = Math.Abs(g[0] - g[2]) < 5;
    if (!xr && !yr) { sb.Append(c.m + "|" + c.w.Id + "|SKEW not tested\n"); continue; }
    double L = xr ? g[1] : g[0], e0 = xr ? Math.Min(g[0], g[2]) : Math.Min(g[1], g[3]), e1 = xr ? Math.Max(g[0], g[2]) : Math.Max(g[1], g[3]);
    sb.Append(c.m + "|" + c.w.Id + "|" + (xr ? "X" : "Y") + "|L " + Math.Round(L) + "|e " + Math.Round(e0) + ".." + Math.Round(e1) + "|z " + Math.Round(g[4]) + ".." + Math.Round(g[5]));
    double gap0 = 1500, gap1 = 1500;
    foreach (var h in info) {
        if (h.w.Id == c.w.Id) continue; var q = h.g; bool hx = Math.Abs(q[1] - q[3]) < 5, hy = Math.Abs(q[0] - q[2]) < 5;
        if (q[5] < g[4] + 200 || q[4] > g[5] - 200) continue;
        double HL = hx ? q[1] : q[0], h0 = hx ? Math.Min(q[0], q[2]) : Math.Min(q[1], q[3]), h1 = hx ? Math.Max(q[0], q[2]) : Math.Max(q[1], q[3]);
        if (hx == xr && hy == yr) {                       // parallel: host candidate (basic walls) or a continuing wall at an end
            if (Math.Abs(HL - L) < 5) { if (h1 > e0 - 1500 && h0 < e0 + 5) gap0 = Math.Min(gap0, Math.Max(0, e0 - h1)); if (h0 < e1 + 1500 && h1 > e1 - 5) gap1 = Math.Min(gap1, Math.Max(0, h0 - e1)); }
            if (h.cw || Math.Abs(HL - L) > 700 || Math.Min(e1, h1) - Math.Max(e0, h0) < 0.3 * (e1 - e0)) continue;
            bool open = h.w.FindInserts(true, false, true, true).Select(i => BB(document.GetElement(i))).Any(o => o != null && (xr ? o[0] < e0 + 30 && o[2] > e1 - 30 : o[1] < e0 + 30 && o[3] > e1 - 30));
            sb.Append("|H:" + h.m + ",d" + Math.Round(HL - L) + ",t" + Math.Round(h.w.Width * s) + ",open " + (open ? "yes" : "NO"));
        } else if ((hx && yr) || (hy && xr)) {            // perpendicular wall or curtain wall near an end: corner gap
            if (L < h0 - 1500 || L > h1 + 1500) continue; double along = Math.Max(0, Math.Max(h0 - L, L - h1));
            if (Math.Abs(HL - e0) < 1500) gap0 = Math.Min(gap0, Math.Max(Math.Abs(HL - e0), along)); if (Math.Abs(HL - e1) < 1500) gap1 = Math.Min(gap1, Math.Max(Math.Abs(HL - e1), along)); }
    }
    for (int k = 0; k < 3; k++) {
        double mn = 1e9, mx = -1e9; int n = 0;
        foreach (var b in str[k]) {
            if (b[5] < g[4] + 100 || b[4] > g[5] - 100) continue; double p0 = xr ? b[1] : b[0], p1 = xr ? b[3] : b[2], a0 = xr ? b[0] : b[1], a1 = xr ? b[2] : b[3];
            if (a1 < e0 || a0 > e1 || p1 < L - 800 || p0 > L + 800) continue; n++; mn = Math.Min(mn, p0); mx = Math.Max(mx, p1); }
        if (n > 0) sb.Append("|" + tag[k] + ":n" + n + "," + Math.Round(mn) + ".." + Math.Round(mx) + (mn < L && mx > L ? " CROSSES" : ""));
    }
    sb.Append("|gap " + (gap0 >= 1500 ? "none<1500" : Math.Round(gap0).ToString()) + "," + (gap1 >= 1500 ? "none<1500" : Math.Round(gap1).ToString()) + "\n");
}
System.IO.File.WriteAllText(OUT, sb.ToString());
return "audit_facade | " + document.Title + " | curtain walls " + info.Count(i => i.cw) + " | links " + links + " -> " + OUT;
