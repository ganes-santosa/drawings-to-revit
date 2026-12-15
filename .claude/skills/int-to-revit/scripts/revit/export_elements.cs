// SHARED COPY - do not edit here. Edit shared/scripts/revit/export_elements.cs in the repo, then run tools/sync_shared.py
// export_elements.cs : read-only. Writes the fixed export files that the Python checks read
// (beam_checks.py, columns_vs_drawing.py, plan_crop.py). One element per line, pipe-separated, PLAN mm.
// [THEORY]: this generic version is not yet run; the formats are the ones the RSUD exports used (2026-11-27).
// Set KIND, OUT and the project's ONE coordinate conversion from the project log: plan mm = internal ft * 304.8 + OFF.
// beams  : id|mark|family|type|x0|y0|x1|y1|zmin|zmax|refLevel|b|h|L or A|group|comments
// columns: id|mark|family|type|xmin|ymin|xmax|ymax|zmin|zmax|baseLevel|b|h|C|group|comments
// floors : F|id|mark|level|type|topZ|area m2|comments   then one line per sketch loop:  P|L:x,y:x,y;A:x0,y0:xm,ym:x1,y1;...
// Comments is always LAST because it may contain "|". Keep the file from before any batch change (beams_before_<change>.txt).
string KIND = "beams"; string OUT = @"<log folder>\exports\beams_now.txt"; double OFFX = 0, OFFY = 0;
double s = 304.8; var sb = new System.Text.StringBuilder(); int n = 0;
Func<double, string> X = v => Math.Round(v * s + OFFX).ToString(); Func<double, string> Y = v => Math.Round(v * s + OFFY).ToString();
Func<double, string> Z = v => Math.Round(v * s).ToString();
Func<Element, BuiltInParameter, string> PS = (e, bp) => { var p = e.get_Parameter(bp); return p == null ? "" : (p.AsString() ?? p.AsValueString() ?? "").Replace("\r", " ").Replace("\n", " "); };
Func<Element, string> GRP = e => e.GroupId != ElementId.InvalidElementId ? document.GetElement(e.GroupId).Name : "-";
Func<FamilyInstance, string, string> DIM = (fi, nm) => { var p = fi.Symbol.LookupParameter(nm); return p != null && p.HasValue ? Math.Round(p.AsDouble() * s).ToString() : "0"; };
sb.AppendLine("# " + document.Title + " | " + KIND + " | plan mm = ft*304.8 + (" + OFFX + "," + OFFY + ")");
if (KIND == "floors") {
    foreach (Floor f in new FilteredElementCollector(document).OfClass(typeof(Floor)).WhereElementIsNotElementType().Cast<Floor>()) {
        var bb = f.get_BoundingBox(null); if (bb == null) continue;
        sb.AppendLine("F|" + f.Id + "|" + PS(f, BuiltInParameter.ALL_MODEL_MARK) + "|" + document.GetElement(f.LevelId).Name + "|" + f.Name + "|" + Z(bb.Max.Z) + "|"
            + Math.Round(f.get_Parameter(BuiltInParameter.HOST_AREA_COMPUTED).AsDouble() * 0.092903, 2) + "|" + PS(f, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS));
        foreach (CurveArray ca in ((Sketch)document.GetElement(f.SketchId)).Profile) {
            var parts = new List<string>();
            foreach (Curve c in ca) { var a = c.GetEndPoint(0); var b = c.GetEndPoint(1);
                if (c is Line) parts.Add("L:" + X(a.X) + "," + Y(a.Y) + ":" + X(b.X) + "," + Y(b.Y));
                else { var m = c.Evaluate(0.5, true); parts.Add("A:" + X(a.X) + "," + Y(a.Y) + ":" + X(m.X) + "," + Y(m.Y) + ":" + X(b.X) + "," + Y(b.Y)); } }
            sb.AppendLine("P|" + string.Join(";", parts));
        }
        n++;
    }
} else {
    bool beams = KIND == "beams";
    foreach (FamilyInstance e in new FilteredElementCollector(document).OfCategory(beams ? BuiltInCategory.OST_StructuralFraming : BuiltInCategory.OST_StructuralColumns)
             .WhereElementIsNotElementType().OfClass(typeof(FamilyInstance)).Cast<FamilyInstance>()) {
        var bb = e.get_BoundingBox(null); if (bb == null) continue;
        string head = e.Id + "|" + PS(e, BuiltInParameter.ALL_MODEL_MARK) + "|" + e.Symbol.FamilyName + "|" + e.Name + "|";
        string geo, lvl, kind;
        if (beams) {
            var lc = e.Location as LocationCurve; if (lc == null) continue;
            var a = lc.Curve.GetEndPoint(0); var b = lc.Curve.GetEndPoint(1);
            geo = X(a.X) + "|" + Y(a.Y) + "|" + X(b.X) + "|" + Y(b.Y); kind = lc.Curve is Line ? "L" : "A";
            lvl = PS(e, BuiltInParameter.INSTANCE_REFERENCE_LEVEL_PARAM);
        } else {
            geo = X(bb.Min.X) + "|" + Y(bb.Min.Y) + "|" + X(bb.Max.X) + "|" + Y(bb.Max.Y); kind = "C";
            lvl = PS(e, BuiltInParameter.FAMILY_BASE_LEVEL_PARAM);
        }
        sb.AppendLine(head + geo + "|" + Z(bb.Min.Z) + "|" + Z(bb.Max.Z) + "|" + lvl + "|" + DIM(e, "b") + "|" + DIM(e, "h") + "|" + kind + "|" + GRP(e) + "|" + PS(e, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS));
        n++;
    }
}
System.IO.File.WriteAllText(OUT, sb.ToString());
return "export_elements " + KIND + " | " + document.Title + " | " + n + " elements -> " + OUT;
