// SHARED COPY - do not edit here. Edit shared/scripts/revit/ray_first_hit.cs in the repo, then run tools/sync_shared.py
// ray_first_hit.cs : read-only verification by ray. Cast rays and report the FIRST thing each one hits (also in links).
// [VERIFIED RSUD 2026-11-30] (Revit 2026, mcp-server-for-revit); the test points are examples, replace them.
// Facade: from outside, a ray must hit GLASS at every window strip (also where a column or beam stands behind it) and the
// WALL FACE beside the strip; a diagonal ray at a corner must not pass through. A structural element as first hit = clash / see-through.
// Cover: from a room point straight up, the first hit must be a floor or roof (ars audit_coverage.cs does this for every room).
// Coordinates below are internal mm (feet * 304.8): apply the project's conversion from the project log before typing plan mm.
double s = 304.8; var sb = new System.Text.StringBuilder();
string VIEW = "{3D}";                                    // a 3D view that shows the categories being tested (hidden elements are not hit)
var v = new FilteredElementCollector(document).OfClass(typeof(View3D)).Cast<View3D>().First(x => !x.IsTemplate && x.Name == VIEW);
var ri = new ReferenceIntersector(v); ri.FindReferencesInRevitLinks = true; ri.TargetType = FindReferenceTarget.Face;
Func<double, double, double, XYZ> P = (x, y, z) => new XYZ(x / s, y / s, z / s);
Action<string, XYZ, XYZ> cast = (n, o, d) => {
    var h = ri.Find(o, d).OrderBy(q => q.Proximity).FirstOrDefault(); if (h == null) { sb.Append(n + ": none\n"); return; }
    var rf = h.GetReference(); var e = document.GetElement(rf.ElementId);
    string nm = e is RevitLinkInstance ? "LINK:" + ((RevitLinkInstance)e).GetLinkDocument().GetElement(rf.LinkedElementId).Name
        : e.Category.Name + ":" + (e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)?.AsString() ?? "");
    sb.Append(n + ": " + nm + " @ " + Math.Round(rf.GlobalPoint.X * s) + "," + Math.Round(rf.GlobalPoint.Y * s) + "," + Math.Round(rf.GlobalPoint.Z * s) + "\n"); };
sb.Append("ray_first_hit | " + document.Title + " | view " + VIEW + "\n");
cast("strip mid-height", P(40000, 83000, 16500), new XYZ(0, -1, 0));
cast("just above strip", P(40000, 83000, 17800), new XYZ(0, -1, 0));
cast("corner diagonal", P(22000, 80400, 20500), new XYZ(0.7071, -0.7071, 0));
return sb.ToString();
