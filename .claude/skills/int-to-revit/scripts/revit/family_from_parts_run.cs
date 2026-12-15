// family_from_parts_run.cs - part 3 of 3: build families from parts tables.
// Send family_from_parts_1.cs and family_from_parts_2.cs first (once per Revit session; they only load the code).
// It creates NEW family documents and saves them: the active project is not changed. Load and place in LATER,
// separate calls (references/casework-families.md A5, revit-bridge.md). Fixed-size families: parts do not flex.
// Run "python scripts/parts_table.py check" on every table first. Keep one call below about 6 KB
// (the bridge stopped answering above about 8 KB): send a long table as a text file (JOBS_FILE) or one family per call.
// ---- parameters: edit these ----
string TEMPLATE = "Metric Casework.rft";          // or "Metric Furniture.rft" for loose pieces
string FAMILY = "PROJECT-CASEWORK-CODE";          // file and family name, project naming style
string TYPE = "CODE WxDxH";                       // one type per drawing code
double W = 1000, D = 500, H = 2700;               // overall mm
string DIR = @"C:\path\to\families\Casework";     // family folder (ask at first use)
string[] PARTS = new string[] {
  "Side L;Carcass;0;20;0;480;0;2670",
};
// Many families in one call: start each family with a row "FAMILY;template;family name;type name;W;D;H;folder"
// (scripts/parts_table.py job() writes it), either inside PARTS or in a text file whose path goes here.
// APPEND = true only adds PARTS to that file and builds nothing: the way to send a long table in pieces.
string JOBS_FILE = "";
bool APPEND = false;
// ---- end of parameters ----
var run = AppDomain.CurrentDomain.GetData("ffp.run") as Func<Document, List<string>, string>;
if (run == null) return "the runner is not in memory: send family_from_parts_1.cs and family_from_parts_2.cs first";
var inv = System.Globalization.CultureInfo.InvariantCulture;
var lines = new List<string>(PARTS);
if (JOBS_FILE != "" && APPEND) { System.IO.File.AppendAllLines(JOBS_FILE, PARTS); return "FAMILY-BUILD appended " + PARTS.Length + " rows to " + JOBS_FILE + ", file now has " + System.IO.File.ReadAllLines(JOBS_FILE).Length; }
if (JOBS_FILE != "") {
  if (!System.IO.File.Exists(JOBS_FILE)) return "jobs file not found: " + JOBS_FILE;
  lines = new List<string>(System.IO.File.ReadAllLines(JOBS_FILE));
} else if (lines.Count > 0 && !lines[0].StartsWith("FAMILY;")) {
  lines.Insert(0, "FAMILY;" + TEMPLATE + ";" + FAMILY + ";" + TYPE + ";" + W.ToString(inv) + ";" + D.ToString(inv) + ";" + H.ToString(inv) + ";" + DIR);
}
return "FAMILY-BUILD active=" + document.Title + "\r\n" + run(document, lines);
