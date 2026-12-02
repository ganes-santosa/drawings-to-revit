// host_to_glass_plane.cs : WRITES. Puts a host wall and its window strip(s) in one plane, cuts the opening if it is
// missing, takes cross walls to the new line. [VERIFIED RSUD 2026-11-30] (8 host walls, 4 openings); only the config
// header and the report label were generalised here. Rules: facade.md. Run audit_facade.cs before and after.
// CFG rows separated by ';' :  hostMark|newLine (plan mm)|glassMark[,glassMark]
// OFFX/OFFY: the project's ONE conversion from the project log (plan mm = internal ft * 304.8 + OFF).
// Keep batches to about 4 hosts per call (each move regenerates; 5 moves + edits reported a timeout on RSUD and had completed).
// Errors are NOT caught: an exception rolls the whole call back (a caught error would commit the half-done moves).
string CFG = "<hostMark>|<newLine>|<glassMark>,<glassMark>"; double OFFX = 0, OFFY = 0;
double s = 304.8; var sb = new System.Text.StringBuilder(); int w0 = document.GetWarnings().Count;
var ws = new FilteredElementCollector(document).OfClass(typeof(Wall)).Cast<Wall>().Where(w => w.Location is LocationCurve && ((LocationCurve)w.Location).Curve is Line).ToList();
Func<string, Wall> F = m => ws.First(x => (x.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)?.AsString() ?? "") == m);
Func<Wall, XYZ[]> E = w => { var c = ((LocationCurve)w.Location).Curve; return new[] { c.GetEndPoint(0), c.GetEndPoint(1) }; };
Action<Element, string> C = (e, t) => { var p = e.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS); p.Set((p.AsString() ?? "") + t); };
foreach (var job in CFG.Split(';')) {
    var q = job.Split('|'); var h = F(q[0]); double nl = double.Parse(q[1]); var e = E(h); bool xr = Math.Abs(e[0].Y - e[1].Y) * s < 5;
    double off = xr ? OFFY : OFFX; double ol = (xr ? e[0].Y : e[0].X) * s + off; double d = nl - ol; double nli = (nl - off) / s;
    if (Math.Abs(d) > 0.5) { ElementTransformUtils.MoveElement(document, h.Id, xr ? new XYZ(0, d / s, 0) : new XYZ(d / s, 0, 0)); C(h, " / moved " + Math.Round(d) + " mm to the window plane"); }
    document.Regenerate(); var hb = h.get_BoundingBox(null);
    foreach (var cm in q[2].Split(',')) {
        var c = F(cm); var ce = E(c); double cl = (xr ? ce[0].Y : ce[0].X) * s + off;   // the glass does NOT follow its host: move it too
        if (Math.Abs(nl - cl) > 0.5) { ElementTransformUtils.MoveElement(document, c.Id, xr ? new XYZ(0, (nl - cl) / s, 0) : new XYZ((nl - cl) / s, 0, 0)); C(c, " / moved " + Math.Round(nl - cl) + " mm"); }
        document.Regenerate(); var cb = c.get_BoundingBox(null);
        double a0 = xr ? Math.Max(Math.Min(ce[0].X, ce[1].X), hb.Min.X) : Math.Max(Math.Min(ce[0].Y, ce[1].Y), hb.Min.Y), a1 = xr ? Math.Min(Math.Max(ce[0].X, ce[1].X), hb.Max.X) : Math.Min(Math.Max(ce[0].Y, ce[1].Y), hb.Max.Y);
        bool has = h.FindInserts(true, false, true, true).Select(i => document.GetElement(i)).OfType<Opening>().Any(o => { var ob = o.get_BoundingBox(null); return ob != null && (xr ? (ob.Min.X < a0 + 1 && ob.Max.X > a1 - 1) : (ob.Min.Y < a0 + 1 && ob.Max.Y > a1 - 1)); });
        if (!has) { double z0 = Math.Max(cb.Min.Z, hb.Min.Z + 0.05), z1 = Math.Min(cb.Max.Z, hb.Max.Z - 0.05);
            document.Create.NewOpening(h, xr ? new XYZ(a0, nli, z0) : new XYZ(nli, a0, z0), xr ? new XYZ(a1, nli, z1) : new XYZ(nli, a1, z1)); sb.Append(" opening made in " + q[0] + " for " + cm + ";"); }
    }
    // cross walls whose end is 5..300 mm from the new line are taken to it (walls that were not joined do not follow by themselves)
    int ext = 0;
    foreach (var w in ws) {
        if (w.Id == h.Id || w.WallType.Kind == WallKind.Curtain) continue; var we = E(w); bool wx = Math.Abs(we[0].Y - we[1].Y) * s < 5, wy = Math.Abs(we[0].X - we[1].X) * s < 5; if (xr ? !wy : !wx) continue;
        var wb = w.get_BoundingBox(null); if (Math.Min(wb.Max.Z, hb.Max.Z) - Math.Max(wb.Min.Z, hb.Min.Z) < 3) continue;
        double pos = xr ? we[0].X : we[0].Y; if (pos < (xr ? hb.Min.X : hb.Min.Y) - 1 || pos > (xr ? hb.Max.X : hb.Max.Y) + 1) continue;
        for (int k = 0; k < 2; k++) { double v = (xr ? we[k].Y : we[k].X); double dd = Math.Abs(v - nli) * s;
            if (dd > 5 && dd < 300) { var np = xr ? new XYZ(we[k].X, nli, we[k].Z) : new XYZ(nli, we[k].Y, we[k].Z); ((LocationCurve)w.Location).Curve = k == 0 ? Line.CreateBound(np, we[1]) : Line.CreateBound(we[0], np); C(w, " / end taken to the moved wall " + q[0]); ext++; break; } }
    }
    document.Regenerate(); sb.Append(q[0] + " " + Math.Round(ol) + "->" + nl + " cross walls extended " + ext + "\n");
}
return "host_to_glass_plane | " + document.Title + "\n" + sb.ToString() + "warnings " + w0 + " -> " + document.GetWarnings().Count;
