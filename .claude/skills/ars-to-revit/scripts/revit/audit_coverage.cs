// audit_coverage.cs : read-only. Does every room have a floor or roof above it?  Run in the ARCHITECTURE document.
// Method [VERIFIED RSUD 2026-11-30] by single rays (ray_first_hit.cs); this all-rooms loop is [THEORY], not yet run.
// From each placed room's point, 300 mm above its level, one ray straight up: the first hit must be a Floor or Roof
// of this model or of a linked model within MAXH. Listed: rooms with nothing above, or with something else first.
// Legitimate open rooms: stairs, shafts, atria, courtyards: accept them by name with a reason, do not close them.
// No rooms placed (rooms are parked in this skill)? Give test points per enclosed zone in ray_first_hit.cs instead.
// One ray per room: an L-shaped room can be half uncovered and pass. The floor coverage route covers that (floors.md).
string VIEW = "{3D}"; double MAXH = 12000; double s = 304.8; var sb = new System.Text.StringBuilder();
var v = new FilteredElementCollector(document).OfClass(typeof(View3D)).Cast<View3D>().First(x => !x.IsTemplate && x.Name == VIEW);
var ri = new ReferenceIntersector(v); ri.FindReferencesInRevitLinks = true; ri.TargetType = FindReferenceTarget.Face;
int n = 0, bad = 0;
foreach (SpatialElement r in new FilteredElementCollector(document).OfCategory(BuiltInCategory.OST_Rooms).WhereElementIsNotElementType().Cast<SpatialElement>()) {
    var lp = r.Location as LocationPoint; if (lp == null || r.Area <= 0) continue; n++;
    var o = lp.Point + new XYZ(0, 0, 300 / s);
    var h = ri.Find(o, XYZ.BasisZ).OrderBy(q => q.Proximity).FirstOrDefault();
    string what = "NOTHING ABOVE"; bool ok = false;
    if (h != null) {
        var rf = h.GetReference(); var e = document.GetElement(rf.ElementId); bool link = e is RevitLinkInstance;
        if (link) e = ((RevitLinkInstance)e).GetLinkDocument().GetElement(rf.LinkedElementId);
        ok = (e is Floor || e is RoofBase) && h.Proximity * s <= MAXH;
        what = (link ? "LINK " : "") + e.Category.Name + " " + (e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)?.AsString() ?? "") + " at +" + Math.Round(h.Proximity * s) + " mm";
    }
    if (!ok) { bad++; sb.Append(r.Level.Name + " | " + r.Number + " " + r.get_Parameter(BuiltInParameter.ROOM_NAME).AsString() + " | " + r.Id + " | " + what + "\n"); }
}
return "audit_coverage | " + document.Title + " | view " + VIEW + " | rooms tested " + n + " | not covered " + bad + "\n" + sb.ToString();
