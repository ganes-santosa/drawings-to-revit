// floor_walls_export.cs : read-only. Walls standing on a level, for floor_zones.py (wall-end blades, wall-face snap).
// [THEORY]: generic version, not run (the RSUD session used an equivalent single-use export).
// One line per straight wall:  id|x0|y0|x1|y1|width mm|curtain 0/1|mark     (plan mm; curtain walls count as 50 mm wide)
// Arc walls are written as  C|id|mark  and ignored by the Python side (their zones are cut by the wall solid in Revit).
string LEVEL = "<level name>", OUT = @"<log folder>\exports\<level>_walls.txt"; double OFFX = 0, OFFY = 0;
double f = 304.8; var sb = new System.Text.StringBuilder(); int n = 0;
double LZ = new FilteredElementCollector(document).OfClass(typeof(Level)).Cast<Level>().First(l => l.Name == LEVEL).Elevation * f;
foreach (Wall w in new FilteredElementCollector(document).OfClass(typeof(Wall)).Cast<Wall>()) {
    var b = w.get_BoundingBox(null); var lc = w.Location as LocationCurve;
    if (b == null || lc == null || b.Min.Z * f > LZ + 300 || b.Max.Z * f < LZ + 100) continue;
    string mk = w.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString() ?? "";
    if (!(lc.Curve is Line)) { sb.AppendLine("C|" + w.Id + "|" + mk); continue; }
    var p = lc.Curve.GetEndPoint(0); var q = lc.Curve.GetEndPoint(1); bool cw = w.WallType.Kind == WallKind.Curtain;
    sb.AppendLine(w.Id + "|" + Math.Round(p.X * f + OFFX) + "|" + Math.Round(p.Y * f + OFFY) + "|" + Math.Round(q.X * f + OFFX) + "|" + Math.Round(q.Y * f + OFFY) + "|" + Math.Round(cw ? 50 : w.Width * f) + "|" + (cw ? 1 : 0) + "|" + mk);
    n++; }
System.IO.File.WriteAllText(OUT, sb.ToString());
return "floor_walls_export | " + document.Title + " | " + LEVEL + " | straight walls " + n + " -> " + OUT;
