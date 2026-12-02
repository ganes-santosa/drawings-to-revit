// floor_remainder.cs : read-only. remainder = STR slab top faces - floors - wall rectangles - blades (floors.md F2-F4, F7).
// [VERIFIED RSUD-ARS 2026-12-02] on RSUD Lt1 (36 slabs x 398 cutters, 2.5 s). Parameter block and #SUM line added after: [THEORY].
// LEVEL name; TOPMIN/TOPMAX slab tops counted, mm rel. level; STRDOC part of the STR title (document only has to be open);
// SKIP Mark prefix of floors built by this method (not cutters, so the level can be re-cut), "" = AUDIT of what is uncovered;
// BLADES file `x0 y0 x1 y1` plan mm or ""; OFFX/OFFY project conversion. Output: R|slab|top|m2, LOOP, L/A lines in feet.
// Long script: send it without these comment lines. After a timeout re-query; never re-run blindly.
string LEVEL = "<level name>", STRDOC = "<part of STR title>", SKIP = "", BLADES = "", OUT = @"<log folder>\exports\<level>_regions.txt";
double TOPMIN = -110, TOPMAX = -40, OFFX = 0, OFFY = 0;
double f = 304.8; var o = new System.Text.StringBuilder(); var ci = System.Globalization.CultureInfo.InvariantCulture;
var sd = document.Application.Documents.Cast<Document>().First(d => d.Title.Contains(STRDOC));
double LZ = new FilteredElementCollector(document).OfClass(typeof(Level)).Cast<Level>().First(l => l.Name == LEVEL).Elevation * f;
double c0 = (LZ + TOPMIN - 30) / f, ch = (TOPMAX - TOPMIN + 50) / f;                       // cutters pass through every slab prism
Func<IList<CurveLoop>, double, double, Solid> EX = (loops, z0, h) => { var l2 = loops.Select(l => CurveLoop.CreateViaTransform(l, Transform.CreateTranslation(new XYZ(0, 0, z0 - l.First().GetEndPoint(0).Z)))).ToList(); return GeometryCreationUtilities.CreateExtrusionGeometry(l2, XYZ.BasisZ, h); };
Func<Floor, Face> TF = fl => fl.GetGeometryObjectFromReference(HostObjectUtils.GetTopFaces(fl).First()) as Face;
Func<XYZ, XYZ, double, Solid> BOX = (a, b, hw) => { a = new XYZ(a.X, a.Y, 0); b = new XYZ(b.X, b.Y, 0); var d = (b - a).Normalize(); var n = new XYZ(-d.Y, d.X, 0); var lp = CurveLoop.Create(new List<Curve> { Line.CreateBound(a - n * hw, b - n * hw), Line.CreateBound(b - n * hw, b + n * hw), Line.CreateBound(b + n * hw, a + n * hw), Line.CreateBound(a + n * hw, a - n * hw) }); return EX(new List<CurveLoop> { lp }, c0, ch); };
var cut = new List<Solid>(); int bad = 0, nb = 0, fail = 0, nr = 0; double aFloor = 0, aSlab = 0;
foreach (Floor e in new FilteredElementCollector(document).OfClass(typeof(Floor)).Cast<Floor>()) {
    var b = e.get_BoundingBox(null); if (b == null || b.Max.Z * f < LZ - 300 || b.Max.Z * f > LZ + 500) continue;
    var mk = e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString() ?? ""; if (SKIP != "" && mk.StartsWith(SKIP)) continue;
    try { var tf = TF(e); cut.Add(EX(tf.GetEdgesAsCurveLoops(), c0, ch)); aFloor += tf.Area; } catch { bad++; } }
var walls = new FilteredElementCollector(document).OfClass(typeof(Wall)).Cast<Wall>().Where(w => { var b = w.get_BoundingBox(null); return b != null && w.Location is LocationCurve && b.Min.Z * f < LZ + 300 && b.Max.Z * f > LZ + 100; }).ToList();
var segs = walls.Select(w => (w.Location as LocationCurve).Curve).ToList();
for (int i = 0; i < walls.Count; i++) { var w = walls[i]; var c = segs[i]; try {
    if (c is Line) { double hw = Math.Max(w.Width, 50 / f) / 2; XYZ a = c.GetEndPoint(0), b = c.GetEndPoint(1); var d = (b - a).Normalize();
        Func<XYZ, bool> near = p => { for (int k = 0; k < segs.Count; k++) { if (k == i) continue; if (segs[k].Distance(new XYZ(p.X, p.Y, segs[k].GetEndPoint(0).Z)) < 200 / f) return true; } return false; };
        if (near(a)) a = a - d * hw; if (near(b)) b = b + d * hw; cut.Add(BOX(a, b, hw)); }
    else foreach (var g in w.get_Geometry(new Options())) { var s = g as Solid; if (s != null && s.Volume > 0) cut.Add(SolidUtils.CreateTransformed(s, Transform.CreateTranslation(new XYZ(0, 0, (TOPMIN - 30) / f)))); }
} catch { bad++; } }
if (BLADES != "") foreach (var ln in System.IO.File.ReadAllLines(BLADES)) { var t = ln.Split(' '); if (t.Length < 4) continue; var v = t.Take(4).Select(x => double.Parse(x, ci)).ToArray(); cut.Add(BOX(new XYZ((v[0] - OFFX) / f, (v[1] - OFFY) / f, 0), new XYZ((v[2] - OFFX) / f, (v[3] - OFFY) / f, 0), 5 / f)); nb++; }
foreach (Floor s in new FilteredElementCollector(sd).OfClass(typeof(Floor)).Cast<Floor>()) {
    var b = s.get_BoundingBox(null); if (b == null) continue; double zt = b.Max.Z * f - LZ; if (zt < TOPMIN || zt > TOPMAX) continue;
    var tf = TF(s); aSlab += tf.Area; Solid R = EX(tf.GetEdgesAsCurveLoops(), (LZ + zt - 20) / f, 20 / f); var rb = R.GetBoundingBox(); XYZ mn = rb.Transform.OfPoint(rb.Min), mx = rb.Transform.OfPoint(rb.Max);
    foreach (var c in cut) { var cb = c.GetBoundingBox(); XYZ a = cb.Transform.OfPoint(cb.Min), q = cb.Transform.OfPoint(cb.Max); if (q.X < mn.X || a.X > mx.X || q.Y < mn.Y || a.Y > mx.Y) continue;
        try { R = BooleanOperationsUtils.ExecuteBooleanOperation(R, c, BooleanOperationsType.Difference); }
        catch { fail++; o.AppendLine("#FAIL " + Math.Round(a.X * f + OFFX) + " " + Math.Round(a.Y * f + OFFY) + " slab " + s.Id); }
        if (R == null || R.Volume < 1e-9) break; }
    if (R == null || R.Volume < 1e-9) continue;
    foreach (var part in SolidUtils.SplitVolumes(R)) foreach (Face fc in part.Faces) { var pf = fc as PlanarFace; if (pf == null || pf.FaceNormal.Z < 0.99) continue;
        nr++; o.AppendLine("R|" + s.Id + "|" + Math.Round(zt) + "|" + Math.Round(pf.Area * 0.092903, 2));
        foreach (var lp in pf.GetEdgesAsCurveLoops()) { o.AppendLine("LOOP"); foreach (var c in lp) { var p = c.GetEndPoint(0); var q = c.GetEndPoint(1);
            if (c is Line) o.AppendLine("L " + p.X.ToString("R", ci) + " " + p.Y.ToString("R", ci) + " " + q.X.ToString("R", ci) + " " + q.Y.ToString("R", ci));
            else { var m = c.Evaluate(0.5, true); o.AppendLine("A " + p.X.ToString("R", ci) + " " + p.Y.ToString("R", ci) + " " + m.X.ToString("R", ci) + " " + m.Y.ToString("R", ci) + " " + q.X.ToString("R", ci) + " " + q.Y.ToString("R", ci)); } } } } }
o.AppendLine("#SUM|" + LEVEL + "|" + Math.Round(aSlab * 0.092903, 1) + "|" + Math.Round(aFloor * 0.092903, 1) + "|" + (SKIP == "" ? "audit" : "skip " + SKIP));
System.IO.File.WriteAllText(OUT, o.ToString());
return "floor_remainder | " + document.Title + " | STR " + sd.Title + " | " + LEVEL + " | regions " + nr + " | blades " + nb + " | cutters skipped " + bad + " | boolean fails " + fail + " -> " + OUT;
