// export_level.cs : read-only. One level's walls and doors as flat text in PLAN mm, for scripts/wall_door_check.py
// (forward diff, reverse diff, door plan, overlay tiles).  references/wall-door-verification.md step 2.
// Walls and column boxes [VERIFIED 2026-12-15] (BRIN Laboratorium: 927 walls, 105 column boxes, 0 skipped); doors [THEORY] (none in that model).
// Column boxes are the STRUCTURAL columns of the model and its links: columns drawn only on the architectural sheet (BRIN steel columns) are missing; wall_door_check.py extract --column-rgb adds them.
// History: this generic version was first written unrun. The format and the guards are those of the RSUD Cakung Lantai 1 exports
// (2026-12-10 / 12-14), where curtain-wall doors with a null Location crashed the first export: every element is guarded.
// Set LEVEL, OUT, the project's ONE coordinate conversion (plan mm = internal ft * 304.8 + OFF, from the project log), and KINDS.
// A NEW OUT filename for every export (l1_model_<mmdd><letter>.txt): the bridge can serve a stale copy of a name it has seen.
//   W|id|x0|y0|x1|y1|width mm|kind|L or A|mark|inserts|height mm|base offset mm|type name
//   D|id|x|y|type|mark|host id|fx,fy|hx,hy|width mm|comments        (facing and hand as plan unit vectors)
//   C|xmin|ymin|xmax|ymax                                            (structural column boxes of this model and its links)
// kind = CW curtain wall, CV curved, else the first KINDS entry whose text is in the type name, else EX (exterior function) or IN.
string LEVEL = "<level name>", OUT = @"<log folder>\exports\<level>_model_<mmdd>a.txt"; double OFFX = 0, OFFY = 0;
string[] KINDS = { "beton=RC", "partisi=SP", "cubicle=CB" };   // <text in the wall type name>=<kind>, project labels
double f = 304.8; var sb = new System.Text.StringBuilder(); int nw = 0, nd = 0, nc = 0, skipped = 0;
var inv = System.Globalization.CultureInfo.InvariantCulture;
Func<double, string> R = v => Math.Round(v).ToString(inv);
Func<XYZ, string> V2 = v => Math.Round(v.X, 3).ToString(inv) + "," + Math.Round(v.Y, 3).ToString(inv);
Func<Element, BuiltInParameter, string> PS = (e, bp) => { var p = e.get_Parameter(bp); return p == null ? "" : (p.AsString() ?? "").Replace("\r", " ").Replace("\n", " ").Replace("|", "/"); };
Level lv = new FilteredElementCollector(document).OfClass(typeof(Level)).Cast<Level>().FirstOrDefault(l => l.Name == LEVEL);
if (lv == null) return "export_level | " + document.Title + " | level not found: " + LEVEL;
double LZ = lv.Elevation * f;
sb.AppendLine("# " + document.Title + " | " + LEVEL + " | plan mm = ft*304.8 + (" + OFFX + "," + OFFY + ")");
foreach (Wall w in new FilteredElementCollector(document).OfClass(typeof(Wall)).Cast<Wall>()) {
    try {
        var b = w.get_BoundingBox(null); var lc = w.Location as LocationCurve;
        if (b == null || lc == null) { skipped++; continue; }
        if (b.Min.Z * f > LZ + 300 || b.Max.Z * f < LZ + 100) continue;
        var p = lc.Curve.GetEndPoint(0); var q = lc.Curve.GetEndPoint(1);
        bool cw = w.WallType.Kind == WallKind.Curtain, line = lc.Curve is Line; string tn = w.WallType.Name.ToLowerInvariant();
        string kind = cw ? "CW" : !line ? "CV" : null;
        if (kind == null) foreach (var k in KINDS) { var kv = k.Split('='); if (tn.Contains(kv[0].ToLowerInvariant())) { kind = kv[1]; break; } }
        if (kind == null) kind = w.WallType.Function == WallFunction.Exterior ? "EX" : "IN";
        var hp = w.get_Parameter(BuiltInParameter.WALL_USER_HEIGHT_PARAM); var bo = w.get_Parameter(BuiltInParameter.WALL_BASE_OFFSET);
        sb.AppendLine("W|" + w.Id + "|" + R(p.X * f + OFFX) + "|" + R(p.Y * f + OFFY) + "|" + R(q.X * f + OFFX) + "|" + R(q.Y * f + OFFY) + "|" + R(cw ? 50 : w.Width * f)
            + "|" + kind + "|" + (line ? "L" : "A") + "|" + PS(w, BuiltInParameter.ALL_MODEL_MARK) + "|" + w.FindInserts(true, false, false, false).Count
            + "|" + R(hp == null ? 0 : hp.AsDouble() * f) + "|" + R(bo == null ? 0 : bo.AsDouble() * f) + "|" + w.WallType.Name.Replace("|", "/"));
        nw++;
    } catch (Exception) { skipped++; }
}
foreach (FamilyInstance d in new FilteredElementCollector(document).OfCategory(BuiltInCategory.OST_Doors).OfClass(typeof(FamilyInstance)).Cast<FamilyInstance>()) {
    try {
        var b = d.get_BoundingBox(null); if (b == null) { skipped++; continue; }
        if (d.LevelId != lv.Id && (b.Min.Z * f > LZ + 300 || b.Max.Z * f < LZ + 100)) continue;
        var lp = d.Location as LocationPoint;                                   // null for doors in curtain walls
        XYZ pt = lp != null ? lp.Point : (b.Min + b.Max) / 2;
        var wp = d.Symbol.get_Parameter(BuiltInParameter.DOOR_WIDTH) ?? d.get_Parameter(BuiltInParameter.DOOR_WIDTH) ?? d.Symbol.get_Parameter(BuiltInParameter.FAMILY_WIDTH_PARAM);
        XYZ fo = d.FacingOrientation ?? XYZ.BasisY, ho = d.HandOrientation ?? XYZ.BasisX;
        sb.AppendLine("D|" + d.Id + "|" + R(pt.X * f + OFFX) + "|" + R(pt.Y * f + OFFY) + "|" + d.Name.Replace("|", "/") + "|" + PS(d, BuiltInParameter.ALL_MODEL_MARK)
            + "|" + (d.Host != null ? d.Host.Id.ToString() : "") + "|" + V2(fo) + "|" + V2(ho) + "|" + R(wp == null ? 0 : wp.AsDouble() * f) + "|" + PS(d, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS));
        nd++;
    } catch (Exception) { skipped++; }
}
Action<Document, Transform> cols = (doc, tr) => {
    foreach (Element c in new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_StructuralColumns).WhereElementIsNotElementType()) {
        var b = c.get_BoundingBox(null); if (b == null) continue;
        XYZ a = tr.OfPoint(b.Min), z = tr.OfPoint(b.Max);
        if (Math.Min(a.Z, z.Z) * f > LZ + 300 || Math.Max(a.Z, z.Z) * f < LZ + 100) continue;
        sb.AppendLine("C|" + R(Math.Min(a.X, z.X) * f + OFFX) + "|" + R(Math.Min(a.Y, z.Y) * f + OFFY) + "|" + R(Math.Max(a.X, z.X) * f + OFFX) + "|" + R(Math.Max(a.Y, z.Y) * f + OFFY));
        nc++;
    } };
cols(document, Transform.Identity);
foreach (RevitLinkInstance li in new FilteredElementCollector(document).OfClass(typeof(RevitLinkInstance)).Cast<RevitLinkInstance>()) {
    var ld = li.GetLinkDocument(); if (ld != null) cols(ld, li.GetTotalTransform()); }
System.IO.File.WriteAllText(OUT, sb.ToString());
return "export_level | " + document.Title + " | " + LEVEL + " | walls " + nw + ", doors " + nd + ", column boxes " + nc + ", skipped (no location or error) " + skipped + " -> " + OUT;
