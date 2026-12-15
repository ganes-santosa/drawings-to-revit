// family_from_parts_2.cs - part 2 of 3: the runner. Send it after family_from_parts_1.cs, once per Revit session;
// it only stores the runner in memory and changes nothing. Then send family_from_parts_run.cs with the parts table.
// The runner creates one NEW family document per "FAMILY;..." row, calls the builder, reads every part back
// (bounding box in the table's x / d / z, volume in litres), saves the .rfa and closes it.
// Works with "Metric Casework.rft" (Width / Depth / Height and the Left / Back planes are used) and with
// "Metric Furniture.rft" (no size parameters: parts are centred on the origin).
Func<Document, List<string>, string> run = (adoc, lines) => {
  var sb = new System.Text.StringBuilder();
  var build = AppDomain.CurrentDomain.GetData("ffp.build") as Func<Document, string[], List<string>, string>;
  if (build == null) return "the builder is not in memory: send family_from_parts_1.cs first";
  var app = adoc.Application;
  var inv = System.Globalization.CultureInfo.InvariantCulture;
  double F = 304.8;
  var jobs = new List<string[]>(); var jobRows = new List<List<string>>();
  foreach (string raw in lines) {
    string ln = raw.Trim(); if (ln == "" || ln.StartsWith("#")) continue;
    if (ln.StartsWith("FAMILY;")) { jobs.Add(ln.Split(';')); jobRows.Add(new List<string>()); }
    else if (jobs.Count > 0) jobRows[jobRows.Count - 1].Add(ln);
  }
  // a failure dialog would block the bridge until someone clicks: drop warnings, roll back on errors, report both
  var fails = new List<string>();
  EventHandler<Autodesk.Revit.DB.Events.FailuresProcessingEventArgs> onFail = (snd, fe) => {
    FailuresAccessor fa = fe.GetFailuresAccessor(); bool err = false;
    foreach (FailureMessageAccessor m in fa.GetFailureMessages()) {
      fails.Add(m.GetSeverity() + ": " + m.GetDescriptionText());
      if (m.GetSeverity() == FailureSeverity.Warning) fa.DeleteWarning(m); else err = true;
    }
    if (err) fe.SetProcessingResult(FailureProcessingResult.ProceedWithRollBack);
  };
  app.FailuresProcessing += onFail;
  try {
    for (int ji = 0; ji < jobs.Count; ji++) {
      string[] jb = jobs[ji];
      sb.AppendLine("== " + jb[2] + " rows=" + jobRows[ji].Count);
      string tpl = System.IO.Path.Combine(app.FamilyTemplatePath, "English", jb[1]);
      if (!System.IO.File.Exists(tpl)) { sb.AppendLine("template not found: " + tpl); continue; }
      System.IO.Directory.CreateDirectory(jb[7]);
      string path = System.IO.Path.Combine(jb[7], jb[2] + ".rfa");
      if (System.IO.File.Exists(path)) { sb.AppendLine("EXISTS, skipped (delete or rename first): " + path); continue; }
      Document fd = app.NewFamilyDocument(tpl);
      try {
        using (Transaction t = new Transaction(fd, "build")) {
          t.Start();
          string rep = build(fd, jb, jobRows[ji]);
          TransactionStatus ts = t.Commit();
          sb.AppendLine(rep + " commit " + ts);
          if (ts != TransactionStatus.Committed) throw new Exception("the build was rolled back");
        }
      } catch (Exception ex) { fd.Close(false); sb.AppendLine("FAILED, nothing saved: " + ex.Message); continue; }
      // read back: bounding box (mm, in the table's x / d / z) and volume (litres) of every part after the cuts
      var shown = AppDomain.CurrentDomain.GetData("ffp.shown") as Dictionary<ElementId, ElementId>;
      var names = AppDomain.CurrentDomain.GetData("ffp.names") as Dictionary<ElementId, string>;
      double[] o = AppDomain.CurrentDomain.GetData("ffp.origin") as double[];
      double total = 0;
      foreach (Extrusion ex in new FilteredElementCollector(fd).OfClass(typeof(Extrusion))) {
        if (!ex.IsSolid) continue;
        Element ge = shown.ContainsKey(ex.Id) ? fd.GetElement(shown[ex.Id]) : ex;
        BoundingBoxXYZ b = ge.get_BoundingBox(null); double vol = 0;
        if (b == null) { sb.AppendLine(names[ex.Id] + " | NO GEOMETRY"); continue; }
        foreach (GeometryObject g in ge.get_Geometry(new Options())) { Solid so = g as Solid; if (so != null) vol += so.Volume; }
        total += vol;
        sb.AppendLine(names[ex.Id] + (ge.Id != ex.Id ? " (cut)" : "") + " | x " + Math.Round(b.Min.X * F - o[0], 1) + ".." + Math.Round(b.Max.X * F - o[0], 1) + " d " + Math.Round(o[1] - b.Max.Y * F, 1) + ".." + Math.Round(o[1] - b.Min.Y * F, 1) + " z " + Math.Round(b.Min.Z * F, 1) + ".." + Math.Round(b.Max.Z * F, 1) + " | " + Math.Round(vol * 28.316846592, 3) + " l");
      }
      sb.AppendLine("total " + Math.Round(total * 28.316846592, 3) + " l");
      fd.SaveAs(path); fd.Close(false);
      sb.AppendLine("saved " + path);
    }
  } finally { app.FailuresProcessing -= onFail; }
  foreach (string f in fails) sb.AppendLine("failure message " + f);
  return sb.ToString();
};
AppDomain.CurrentDomain.SetData("ffp.run", run);
return "FAMILY-RUNNER stored (part 2 of 3). Nothing was changed. Now send family_from_parts_run.cs.";
