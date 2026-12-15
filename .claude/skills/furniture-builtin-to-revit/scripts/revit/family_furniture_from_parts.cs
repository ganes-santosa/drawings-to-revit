// family_furniture_from_parts.cs - build one loose Furniture family from a parts table (LOD 400: one solid per part).
// [VERIFIED 2026-12-15] Revit 2026, BI Modern Office T-1 high table (12 parts): built, saved, loaded, placed, read back exact.
// Seed for the planned furniture-loose-to-revit skill; kept here until that skill exists.
// Differences from family_casework_from_parts.cs: template "Metric Furniture.rft" has no Width / Depth / Height
// parameters and no Left / Back planes (only the two centre planes), so parts are centred on the origin:
// x from the left end maps to -W/2 + x, d from the back edge maps to +D/2 - d.
// Run through send_code_to_revit. Load and place in LATER, separate calls.
// ---- parameters: edit these ----
string FAMILY = "PROJECT-FURNITURE-CODE";
string TYPE = "CODE WxDxH";
double W = 3000, D = 600;                         // overall plan size mm (centres the parts)
string DIR = @"C:\path\to\families\Furniture";
string[] SUBS = new string[] { "Top", "Legs", "Panels", "Skirting" };
// name; subcategory; x0; x1 (mm from the left end); d0; d1 (mm from the back edge); z0; z1 (mm from the floor)
string[] PARTS = new string[] {
  "Top;Top;0;3000;0;600;960;1000",
};
// ---- end of parameters ----
var sb = new System.Text.StringBuilder();
sb.AppendLine("FURNITURE-BUILD " + FAMILY + " parts=" + PARTS.Length + " active=" + document.Title);
var app = document.Application;
string tpl = System.IO.Path.Combine(app.FamilyTemplatePath, "English", "Metric Furniture.rft");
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
  double xl = -W / 2, yb = D / 2;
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
