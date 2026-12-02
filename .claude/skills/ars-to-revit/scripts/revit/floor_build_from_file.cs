// floor_build_from_file.cs : WRITES. Builds floors from the build file written by floor_zones.py label --build (floors.md F6).
// [VERIFIED RSUD-ARS 2026-12-02] as run (138 of 138 floors, arcs kept, no overlap warnings). Changed since: the comment
// split (bug found on RSUD: Split('|') kept only the first part of each comment and dropped the basis and LOW CONFIDENCE),
// the level by name, and no per-floor try/catch: [THEORY] until run.
// FILE: F|mark|type name|comment (comment LAST, it contains '|'), then LOOP and L x0 y0 x1 y1 / A x0 y0 xm ym x1 y1 (feet).
// Re-runnable: Marks that already exist are skipped. Use COUNT <= 30: 70 per call exceeded the bridge timeout (it completed,
// and the NEXT call returned this call's result). After each call, in a SEPARATE call: count the Marks, read one Comments back.
// Pilot with COUNT = 1 first. A missing type name stops the call before anything is built (errors are not caught: rollback).
string FILE = @"<log folder>\exports\<level>_build.txt", LEVEL = "<level name>"; int START = 0, COUNT = 30;
double f = 304.8; var ci = System.Globalization.CultureInfo.InvariantCulture;
var lines = System.IO.File.ReadAllLines(FILE);
var lvl = new FilteredElementCollector(document).OfClass(typeof(Level)).Cast<Level>().First(l => l.Name == LEVEL);
var types = new Dictionary<string, ElementId>(); foreach (FloorType t in new FilteredElementCollector(document).OfClass(typeof(FloorType))) types[t.Name] = t.Id;
var have = new HashSet<string>(new FilteredElementCollector(document).OfClass(typeof(Floor)).Select(e => e.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).AsString() ?? ""));
var items = new List<Tuple<string[], List<List<string>>>>();
foreach (var ln in lines) {
    if (ln.StartsWith("F|")) items.Add(Tuple.Create(ln.Split(new[] { '|' }, 4), new List<List<string>>()));
    else if (ln == "LOOP") items.Last().Item2.Add(new List<string>());
    else if (ln.Length > 2 && items.Count > 0) items.Last().Item2.Last().Add(ln); }
var missing = items.Select(i => i.Item1[2]).Distinct().Where(n => !types.ContainsKey(n)).ToList();
if (missing.Count > 0) return "floor_build_from_file | " + document.Title + " | NOTHING BUILT: floor types missing: " + string.Join("; ", missing);
int ok = 0, skip = 0; double z = lvl.Elevation; string last = "";
for (int i = START; i < Math.Min(items.Count, START + COUNT); i++) {
    var h = items[i].Item1; if (have.Contains(h[1])) { skip++; continue; }
    var loops = new List<CurveLoop>();
    foreach (var L in items[i].Item2) { var cl = new CurveLoop();
        foreach (var s in L) { var t = s.Split(' '); var v = t.Skip(1).Select(x => double.Parse(x, ci)).ToArray();
            if (t[0] == "L") cl.Append(Line.CreateBound(new XYZ(v[0], v[1], z), new XYZ(v[2], v[3], z)));
            else cl.Append(Arc.Create(new XYZ(v[0], v[1], z), new XYZ(v[4], v[5], z), new XYZ(v[2], v[3], z))); }
        loops.Add(cl); }
    var fl = Floor.Create(document, loops, types[h[2]], lvl.Id);
    fl.get_Parameter(BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM).Set(0); fl.get_Parameter(BuiltInParameter.ALL_MODEL_MARK).Set(h[1]);
    fl.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS).Set(h[3]);
    var st = fl.get_Parameter(BuiltInParameter.FLOOR_PARAM_IS_STRUCTURAL); if (st != null && !st.IsReadOnly) st.Set(0);
    ok++; last = h[1]; }
return "floor_build_from_file | " + document.Title + " | " + LEVEL + " | items " + items.Count + " | rows " + START + ".." + (START + COUNT - 1) + " | built " + ok + " | skipped (exist) " + skip + " | last " + last + " | warnings and counts: read in a separate call";
