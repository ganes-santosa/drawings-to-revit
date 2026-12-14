// door_convention.cs : read-only. After ONE pilot door is placed (in an earlier call), report where its leaf really is
// relative to FacingOrientation and HandOrientation, so the batch knows when to flipFacing / flipHand.
// references/openings-placement.md B4.  [THEORY]: this generic version is not run. Method [VERIFIED RSUD-ARS 2026-12-10]:
// the plan symbolic geometry read with Options{View = planView} showed, for the stock flush door, swing on the facing side
// and hinge on the hand side. Every family may differ: run this once per door FAMILY and record the result in the project log.
long DOOR_ID = 0; string PLAN_VIEW = "<floor plan view name>";
var d = document.GetElement(new ElementId(DOOR_ID)) as FamilyInstance;
if (d == null) return "door_convention | " + document.Title + " | not a family instance: " + DOOR_ID;
var view = new FilteredElementCollector(document).OfClass(typeof(ViewPlan)).Cast<ViewPlan>().FirstOrDefault(v => !v.IsTemplate && v.Name == PLAN_VIEW);
if (view == null) return "door_convention | " + document.Title + " | plan view not found: " + PLAN_VIEW;
var lp = d.Location as LocationPoint; if (lp == null) return "door_convention | door has no location point (curtain wall door?)";
XYZ o = lp.Point, fo = d.FacingOrientation, ho = d.HandOrientation;
double sumF = 0, sumH = 0, maxF = 0, len = 0; int n = 0;
Action<GeometryElement> walk = null;
walk = ge => { foreach (GeometryObject g in ge) {
    var gi = g as GeometryInstance; if (gi != null) { walk(gi.GetInstanceGeometry()); continue; }
    var c = g as Curve; if (c == null || !c.IsBound) continue;
    foreach (XYZ p in c.Tessellate()) {                       // symbolic lines and the swing arc of the plan representation
        XYZ v = p - o; double a = v.DotProduct(fo), h = v.DotProduct(ho);
        if (Math.Abs(a) * 304.8 < 60) continue;               // points in the wall plane say nothing about the swing side
        sumF += a; sumH += h; n++; if (Math.Abs(a) > Math.Abs(maxF)) maxF = a; }
    len += c.Length; } };
var ge0 = d.get_Geometry(new Options { View = view });
if (ge0 != null) walk(ge0);
if (n == 0) return "door_convention | " + d.Symbol.FamilyName + " | no plan curves off the wall plane (sliding door, or the view hides the swing): decide on a tile";
return "door_convention | " + document.Title + " | family " + d.Symbol.FamilyName + " | swing on the " + (sumF > 0 ? "FACING" : "opposite-of-facing") + " side (reach "
    + Math.Round(Math.Abs(maxF) * 304.8) + " mm) | leaf curves lean to the " + (sumH > 0 ? "HAND" : "opposite-of-hand") + " side: check the hinge jamb on a tile | facingFlipped "
    + d.FacingFlipped + ", handFlipped " + d.HandFlipped + " | points " + n;
