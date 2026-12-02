// SHARED COPY - do not edit here. Edit shared/scripts/revit/view_pick_rays.cs in the repo, then run tools/sync_shared.py
// view_pick_rays.cs : read-only. What is the user pointing at in a 3D view screenshot? (orthographic view)
// 1) export_view.cs writes the visible region to a PNG; 2) read the pixel positions of the arrow tips / circles off the PNG;
// 3) this script casts one ray per pixel along the view direction and reports the first 3 hits, also inside linked models.
// [VERIFIED RSUD 2026-11-30] (Revit 2026, mcp-server-for-revit). Edit px[] and the PNG size (IMGW x IMGH).
// Perspective views need the eye point as the ray origin [THEORY]. A ray that hits nothing or only a far floor = the
// "black hole" in a shaded view: the first hit tells which roof or wall is missing. A selection can be an OPENING: resolve its host.
double s = 304.8; var sb = new System.Text.StringBuilder();
double IMGW = 2000, IMGH = 1018;                                         // pixel size of the exported PNG
double[][] px = { new double[] { 790, 385 }, new double[] { 1330, 450 } };   // pixels to test (x right, y down)
try {
    var ui = new Autodesk.Revit.UI.UIDocument(document); var v = (View3D)document.ActiveView; var o = v.GetOrientation();
    var fwd = o.ForwardDirection.Normalize(); var up = o.UpDirection.Normalize(); var right = fwd.CrossProduct(up).Normalize();
    XYZ c0 = null, c1 = null; foreach (var uv in ui.GetOpenUIViews()) { if (uv.ViewId == v.Id) { var c = uv.GetZoomCorners(); c0 = c[0]; c1 = c[1]; } }
    double W = (c1 - c0).DotProduct(right), H = (c1 - c0).DotProduct(up);   // model size of the visible rectangle
    var ri = new ReferenceIntersector(v); ri.FindReferencesInRevitLinks = true; ri.TargetType = FindReferenceTarget.Face;
    sb.Append("view_pick_rays | " + document.Title + " | view " + v.Name + "\n");
    foreach (var p in px) {
        var org = c0 + right * (p[0] / IMGW * W) + up * ((IMGH - p[1]) / IMGH * H) - fwd * 300;
        var hits = ri.Find(org, fwd).OrderBy(h => h.Proximity).Take(3).ToList(); sb.Append("px " + p[0] + "," + p[1] + ": ");
        if (hits.Count == 0) sb.Append("nothing hit");
        foreach (var h in hits) {
            var rf = h.GetReference(); var e = document.GetElement(rf.ElementId); string nm = ""; XYZ gp = rf.GlobalPoint;
            if (e is RevitLinkInstance) { var ld = ((RevitLinkInstance)e).GetLinkDocument(); var le = ld.GetElement(rf.LinkedElementId);
                nm = "LINK:" + le.Category.Name + ":" + (le.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)?.AsString() ?? "") + ":" + le.Name; }
            else nm = e.Category.Name + ":" + (e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)?.AsString() ?? "") + ":" + e.Name + ":" + e.Id;
            sb.Append("[" + nm + " @ " + Math.Round(gp.X * s) + "," + Math.Round(gp.Y * s) + "," + Math.Round(gp.Z * s) + "] ");
        }
        sb.Append("\n");
    }
} catch (Exception ex) { sb.Append("ERR " + (ex.InnerException ?? ex).Message); }
return sb.ToString();
