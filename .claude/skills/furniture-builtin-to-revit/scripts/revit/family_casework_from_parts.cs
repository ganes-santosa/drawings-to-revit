// family_casework_from_parts.cs - build one Casework family from a parts table (LOD 400: one solid per part).
// [VERIFIED 2026-12-15] Revit 2026, BI Modern Office CB-1 (17 parts): built, saved, loaded, placed, read back exact.
// Run through send_code_to_revit. It creates a NEW family document and saves it: the active project is not changed.
// Load and place in LATER, separate calls (references/casework-families.md A5, revit-bridge.md).
// Fixed-size family: parts do not flex. Use it for codes that are built as drawn.
// ---- parameters: edit these ----
string FAMILY = "PROJECT-CASEWORK-CODE";          // file and family name, project naming style
string TYPE = "CODE WxDxH";                       // one type per drawing code
double W = 1000, D = 500, H = 2700;               // overall mm
string DIR = @"C:\path\to\families\Casework";     // family folder (ask at first use)
string[] SUBS = new string[] { "Carcass", "Shelves", "Doors", "Plinth", "Adjuster" };
// name; subcategory; x0; x1 (mm from the left end); d0; d1 (mm from the back face); z0; z1 (mm from the floor)
string[] PARTS = new string[] {
  "Side L;Carcass;0;20;0;480;0;2670",
};
// ---- end of parameters ----
var sb = new System.Text.StringBuilder();
sb.AppendLine("CASEWORK-BUILD " + FAMILY + " parts=" + PARTS.Length + " active=" + document.Title);
var app = document.Application;
string tpl = System.IO.Path.Combine(app.FamilyTemplatePath, "English", "Metric Casework.rft");
if (!System.IO.File.Exists(tpl)) return sb.ToString() + "template not found: " + tpl;
System.IO.Directory.CreateDirectory(DIR);
string path = System.IO.Path.Combine(DIR, FAMILY + ".rfa");
if (System.IO.File.Exists(path)) return sb.ToString() + "EXISTS, stop (delete or rename first): " + path;
Document fd = app.NewFamilyDocument(tpl);
double F = 304.8;
using (Transaction t = new Transaction(fd, "build")) {
  t.Start();
  FamilyManager fm = fd.FamilyManager;
  fm.NewType(TYPE);
  fm.Set(fm.get_Parameter("Width"), W / F); fm.Set(fm.get_Parameter("Depth"), D / F); fm.Set(fm.get_Parameter("Height"), H / F);
  fd.Regenerate();
  double xl = 0, yb = 0;   // the template is not centred on x = 0: read the planes after sizing
  foreach (ReferencePlane rp in new FilteredElementCollector(fd).OfClass(typeof(ReferencePlane))) { if (rp.Name == "Left") xl = rp.GetPlane().Origin.X * F; if (rp.Name == "Back") yb = rp.GetPlane().Origin.Y * F; }
  Category fc = fd.OwnerFamily.FamilyCategory;
  var subs = new Dictionary<string, Category>();
  foreach (string n in SUBS) subs[n] = fd.Settings.Categories.NewSubcategory(fc, n);
  int made = 0;
  foreach (string s in PARTS) {
    string[] a = s.Split(';');
    double x0 = (xl + double.Parse(a[2])) / F, x1 = (xl + double.Parse(a[3])) / F, y0 = (yb - double.Parse(a[5])) / F, y1 = (yb - double.Parse(a[4])) / F, z0 = double.Parse(a[6]) / F, z1 = double.Parse(a[7]) / F;
    CurveArray ca = new CurveArray(); XYZ p0 = new XYZ(x0, y0, z0), p1 = new XYZ(x1, y0, z0), p2 = new XYZ(x1, y1, z0), p3 = new XYZ(x0, y1, z0);
    ca.Append(Line.CreateBound(p0, p1)); ca.Append(Line.CreateBound(p1, p2)); ca.Append(Line.CreateBound(p2, p3)); ca.Append(Line.CreateBound(p3, p0));
    CurveArrArray caa = new CurveArrArray(); caa.Append(ca);
    SketchPlane sp = SketchPlane.Create(fd, Plane.CreateByNormalAndOrigin(XYZ.BasisZ, new XYZ(0, 0, z0)));
    Extrusion ex = fd.FamilyCreate.NewExtrusion(true, caa, sp, z1 - z0);
    ex.Subcategory = subs[a[1]];
    var cm = ex.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS); if (cm != null) cm.Set(a[0]);
    made++;
  }
  sb.AppendLine("solids " + made + " commit " + t.Commit());
}
fd.SaveAs(path); fd.Close(false);
sb.AppendLine("saved " + path);
return sb.ToString();
