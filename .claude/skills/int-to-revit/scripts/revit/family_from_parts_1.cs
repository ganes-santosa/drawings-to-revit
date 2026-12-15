// family_from_parts_1.cs - part 1 of 3: the builder. Send this FIRST, once per Revit session; it only stores
// the builder in memory and changes nothing. Then send family_from_parts_2.cs (the runner), then family_from_parts_run.cs.
// Why two parts: on 2026-12-15 the bridge stopped answering when one call was larger than about 8 KB
// (the code never started), so the script is split and each part stays well below that.
// The builder turns one parts table into solids inside an open family document (LOD 400: one solid per row).
// Row kinds (scripts/parts_table.py explains and checks them): box, POLY (plan outline, holes, rounded corners),
// PROF (side-section outline along x), ELEV (front outline along the depth), sub = VOID (cutter, optional
// ";cut=text" to cut only parts whose name contains text), ";mat=Name".
// [VERIFIED 2026-12-15] Revit 2026: see DEVLOG for the test families.
double F = 304.8;
var inv = System.Globalization.CultureInfo.InvariantCulture;
Func<Document, string[], List<string>, string> build = (fd, jb, rows) => {
  double jW = double.Parse(jb[4], inv), jD = double.Parse(jb[5], inv), jH = double.Parse(jb[6], inv);
  var shown = new Dictionary<ElementId, ElementId>();   // cut part -> the combination that carries its shape
  string at = "start";   // where the builder is, for the error message
  try {
  FamilyManager fm = fd.FamilyManager;
  fm.NewType(jb[3]);
  double xl = -jW / 2, yb = jD / 2;   // furniture template: centred. Casework template: read the planes
  if (fm.get_Parameter("Width") != null && fm.get_Parameter("Depth") != null && fm.get_Parameter("Height") != null) {
    fm.Set(fm.get_Parameter("Width"), jW / F); fm.Set(fm.get_Parameter("Depth"), jD / F); fm.Set(fm.get_Parameter("Height"), jH / F);
    fd.Regenerate();
    foreach (ReferencePlane rp in new FilteredElementCollector(fd).OfClass(typeof(ReferencePlane))) { if (rp.Name == "Left") xl = rp.GetPlane().Origin.X * F; if (rp.Name == "Back") yb = rp.GetPlane().Origin.Y * F; }
  }
  Category fc = fd.OwnerFamily.FamilyCategory;
  var subs = new Dictionary<string, Category>(); var mats = new Dictionary<string, ElementId>();
  var solids = new List<Extrusion>(); var voids = new List<Extrusion>(); var only = new Dictionary<ElementId, string>();
  var names = new Dictionary<ElementId, string>(); var bbs = new Dictionary<ElementId, double[]>();   // own records: a void has no bounding box of its own
  // outline points (a, b, r) to a closed curve loop; map turns (a, b) into a model point in feet
  Func<string, Func<double, double, XYZ>, CurveArray> loop = (txt, map) => {
    var pts = new List<double[]>();
    foreach (string tok in txt.Split(new char[] { ' ' }, StringSplitOptions.RemoveEmptyEntries)) {
      string[] c = tok.Split(',');
      pts.Add(new double[] { double.Parse(c[0], inv), double.Parse(c[1], inv), c.Length > 2 ? double.Parse(c[2], inv) : 0 });
    }
    int n = pts.Count; var p = new XYZ[n]; var tin = new XYZ[n]; var tout = new XYZ[n]; var mid = new XYZ[n];
    for (int i = 0; i < n; i++) p[i] = map(pts[i][0], pts[i][1]);
    for (int i = 0; i < n; i++) {
      double r = pts[i][2] / F; tin[i] = p[i]; tout[i] = p[i]; mid[i] = null;
      if (r <= 0) continue;
      XYZ u = (p[(i + n - 1) % n] - p[i]).Normalize(), v = (p[(i + 1) % n] - p[i]).Normalize();
      double ang = u.AngleTo(v), tl = r / Math.Tan(ang / 2);
      tin[i] = p[i] + u * tl; tout[i] = p[i] + v * tl; mid[i] = p[i] + (u + v).Normalize() * (r / Math.Sin(ang / 2) - r);
    }
    var ca = new CurveArray();
    for (int i = 0; i < n; i++) {
      if (mid[i] != null) ca.Append(Arc.Create(tin[i], tout[i], mid[i]));
      int j = (i + 1) % n;
      if (tout[i].DistanceTo(tin[j]) > 0.003) ca.Append(Line.CreateBound(tout[i], tin[j]));
    }
    return ca;
  };
  foreach (string row in rows) {
    var a = new List<string>(row.Split(';'));
    string mat = null, cut = null;
    while (a[a.Count - 1].StartsWith("mat=") || a[a.Count - 1].StartsWith("cut=")) {
      if (a[a.Count - 1].StartsWith("mat=")) mat = a[a.Count - 1].Substring(4); else cut = a[a.Count - 1].Substring(4);
      a.RemoveAt(a.Count - 1);
    }
    bool isBox = !(a[0] == "POLY" || a[0] == "PROF" || a[0] == "ELEV");
    string kind = isBox ? "POLY" : a[0], name = isBox ? a[0] : a[1], sub = isBox ? a[1] : a[2];
    string loops = isBox ? a[2] + "," + a[4] + " " + a[3] + "," + a[4] + " " + a[3] + "," + a[5] + " " + a[2] + "," + a[5] : a[5];
    at = "row " + name;
    double lo = double.Parse(isBox ? a[6] : a[3], inv), hi = double.Parse(isBox ? a[7] : a[4], inv);
    Func<double, double, XYZ> map; XYZ normal, origin;
    if (kind == "POLY") { map = (x, d) => new XYZ((xl + x) / F, (yb - d) / F, lo / F); normal = XYZ.BasisZ; origin = new XYZ(0, 0, lo / F); }
    else if (kind == "PROF") { map = (d, z) => new XYZ((xl + lo) / F, (yb - d) / F, z / F); normal = XYZ.BasisX; origin = new XYZ((xl + lo) / F, 0, 0); }
    else { map = (x, z) => new XYZ((xl + x) / F, (yb - lo) / F, z / F); normal = -XYZ.BasisY; origin = new XYZ(0, (yb - lo) / F, 0); }
    var caa = new CurveArrArray();
    foreach (string lp in loops.Split('|')) caa.Append(loop(lp, map));
    SketchPlane sp = SketchPlane.Create(fd, Plane.CreateByNormalAndOrigin(normal, origin));
    Extrusion ex = fd.FamilyCreate.NewExtrusion(sub != "VOID", caa, sp, (hi - lo) / F);
    var bb = new double[] { 1e9, 1e9, 1e9, -1e9, -1e9, -1e9 };
    foreach (CurveArray cl in caa) foreach (Curve cv in cl) foreach (XYZ q0 in new XYZ[] { cv.GetEndPoint(0), cv.GetEndPoint(0) + normal * (hi - lo) / F }) {
      bb[0] = Math.Min(bb[0], q0.X); bb[1] = Math.Min(bb[1], q0.Y); bb[2] = Math.Min(bb[2], q0.Z); bb[3] = Math.Max(bb[3], q0.X); bb[4] = Math.Max(bb[4], q0.Y); bb[5] = Math.Max(bb[5], q0.Z);
    }
    bbs[ex.Id] = bb; names[ex.Id] = name;
    if (sub == "VOID") { voids.Add(ex); if (cut != null) only[ex.Id] = cut; continue; }
    if (!subs.ContainsKey(sub)) subs[sub] = fd.Settings.Categories.NewSubcategory(fc, sub);
    ex.Subcategory = subs[sub];
    if (mat != null) {
      if (!mats.ContainsKey(mat)) mats[mat] = Material.Create(fd, mat);
      ex.get_Parameter(BuiltInParameter.MATERIAL_ID_PARAM).Set(mats[mat]);
    }
    var cm = ex.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS); if (cm != null) cm.Set(name);
    solids.Add(ex);
  }
  // cutters: a void made through the API does not cut by itself, and SolidSolidCutUtils refuses family
  // documents; CombineElements(solid, void) does cut. One void can serve several solids, and a solid cut
  // twice becomes one combination. The cut shape then lives in the combination, not in the extrusion.
  at = "cuts";
  int cuts = 0;
  if (voids.Count > 0) {
    fd.Regenerate();
    Func<Element, double> volOf = (el) => { double q = 0; foreach (GeometryObject g in el.get_Geometry(new Options())) { Solid so = g as Solid; if (so != null) q += so.Volume; } return q; };
    foreach (Extrusion s in solids) {
      double[] b = bbs[s.Id]; CombinableElement cur = s; double before = volOf(s);
      foreach (Extrusion v in voids) {
        if (only.ContainsKey(v.Id) && !names[s.Id].Contains(only[v.Id])) continue;
        double[] vb = bbs[v.Id]; double e = 0.001;
        if (b[3] <= vb[0] + e || b[0] >= vb[3] - e || b[4] <= vb[1] + e || b[1] >= vb[4] - e || b[5] <= vb[2] + e || b[2] >= vb[5] - e) continue;
        // the boxes overlap, but the cutter may still miss the part: keep the cut only when it removes something
        using (SubTransaction st = new SubTransaction(fd)) {
          st.Start();
          var arr = new CombinableElementArray(); arr.Append(cur); arr.Append(v);
          GeomCombination gc = fd.CombineElements(arr); fd.Regenerate();
          double after = volOf(gc);
          if (after < before - 1e-9) { st.Commit(); cur = gc; before = after; cuts++; } else st.RollBack();
        }
      }
      if (cur.Id != s.Id) shown[s.Id] = cur.Id;
    }
  }
  AppDomain.CurrentDomain.SetData("ffp.shown", shown); AppDomain.CurrentDomain.SetData("ffp.names", names);
  AppDomain.CurrentDomain.SetData("ffp.origin", new double[] { xl, yb });
  return "solids " + solids.Count + " voids " + voids.Count + " cuts " + cuts + " subcategories " + subs.Count + " materials " + mats.Count;
  } catch (Exception e0) { throw new Exception(at + ": " + e0.Message); }
};
AppDomain.CurrentDomain.SetData("ffp.build", build);
return "FAMILY-BUILDER stored (part 1 of 2). Nothing was changed. Now send family_from_parts_2.cs.";
