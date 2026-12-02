// attach_top_columns.cs : attach the top of every column that has NO column above to the slab over its centre (columns.md B5c).
// [VERIFIED RSUD 2026-11-28] (Revit 2026, mcp-server-for-revit, 113 columns); the SKIP_FAMILY setting was made generic here.
// Why: columns placed level to level stand proud of slabs that sit below the level (SFL = level - 50): the heads show through.
// Target slab = the slab whose SKETCH contains the column centre (even-odd over all loops), top within [column top - 300, + 60] mm.
// A bounding-box test picked the wrong slab for 12 of 113 columns ("can't maintain attachment" warnings).
// Re-runnable (skips attached columns); LIMIT keeps one call short: run until "attached now 0". Run AFTER the slabs exist and
// again after any slab is rebuilt (a new element id drops the attachment). Run in the STRUCTURE document.
// Detach: ColumnAttachment.RemoveColumnAttachment(col, 1).   Read: ColumnAttachment.GetColumnAttachment(col, 1).
int LIMIT = 40; string SKIP_FAMILY = "STEEL";   // family-name prefix of columns to leave alone (steel posts); "" = none
double s = 304.8; int done = 0, already = 0, err = 0, cand = 0, noslab = 0; var sb = new System.Text.StringBuilder();
var cols = new FilteredElementCollector(document).OfCategory(BuiltInCategory.OST_StructuralColumns).WhereElementIsNotElementType().Cast<FamilyInstance>()
    .Where(c => SKIP_FAMILY == "" || !c.Symbol.FamilyName.StartsWith(SKIP_FAMILY)).ToList();
Func<List<XYZ>, double, double, bool> inP = (poly, qx, qy) => { bool c = false; for (int i = 0, j = poly.Count - 1; i < poly.Count; j = i++) {
    if (((poly[i].Y > qy) != (poly[j].Y > qy)) && (qx < (poly[j].X - poly[i].X) * (qy - poly[i].Y) / (poly[j].Y - poly[i].Y) + poly[i].X)) c = !c; } return c; };
var floors = new FilteredElementCollector(document).OfClass(typeof(Floor)).WhereElementIsNotElementType().Cast<Floor>().Select(f => {
    var loops = new List<List<XYZ>>(); foreach (CurveArray ca in ((Sketch)document.GetElement(f.SketchId)).Profile) { var l = new List<XYZ>(); foreach (Curve c in ca) l.AddRange(c.Tessellate()); loops.Add(l); }
    return new { f, b = f.get_BoundingBox(null), loops }; }).ToList();
var info = cols.Select(c => { var b = c.get_BoundingBox(null); return new { c, b, x = (b.Min.X + b.Max.X) / 2, y = (b.Min.Y + b.Max.Y) / 2 }; }).ToList();
foreach (var a in info) {
    if (ColumnAttachment.GetColumnAttachment(a.c, 1) != null) { already++; continue; }
    if (info.Any(o => o.c.Id != a.c.Id && Math.Abs(o.x - a.x) < 1.0 && Math.Abs(o.y - a.y) < 1.0 && Math.Abs(o.b.Min.Z - a.b.Max.Z) < 0.5)) continue;   // column above: top is inside the joint
    var f = floors.Where(fl => fl.b.Max.Z > a.b.Max.Z - 1.0 && fl.b.Max.Z < a.b.Max.Z + 0.2 && fl.b.Min.X < a.x && fl.b.Max.X > a.x && fl.b.Min.Y < a.y && fl.b.Max.Y > a.y
        && fl.loops.Count(l => inP(l, a.x, a.y)) % 2 == 1).OrderByDescending(fl => fl.b.Max.Z).FirstOrDefault();
    if (f == null) { noslab++; sb.Append(a.c.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString() + " NO SLAB OVER CENTRE; "); continue; }
    cand++; if (done >= LIMIT) continue;
    try { ColumnAttachment.AddColumnAttachment(document, a.c, f.f, 1, ColumnAttachmentCutStyle.None, ColumnAttachmentJustification.Minimum, 0);
        var cp = a.c.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS); cp.Set((cp.AsString() ?? "") + " / top attached to slab " + f.f.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString()); done++; }
    catch (Exception ex) { err++; sb.Append(a.c.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString() + " ERR " + (ex.InnerException ?? ex).Message + "; "); }
}
document.Regenerate();
return "attach_top_columns | " + document.Title + " | candidates " + cand + " attached now " + done + " already " + already + " no slab over centre " + noslab + " err " + err + " | "
    + string.Join(" ; ", document.GetWarnings().GroupBy(x => x.GetDescriptionText()).Select(x => x.Count() + " " + x.Key.Substring(0, Math.Min(45, x.Key.Length)))) + " | " + sb.ToString();
