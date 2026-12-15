// SHARED COPY - do not edit here. Edit shared/scripts/revit/export_view.cs in the repo, then run tools/sync_shared.py
// export_view.cs : read-only. PNG of the VISIBLE REGION of the active view, for "when the user points" (revit-bridge.md).
// [VERIFIED RSUD 2026-11-30] (Revit 2026, mcp-server-for-revit); only the output path was made a setting here.
// The user may have moved the view between their screenshot and this call: compare the PNG with the screenshot first.
// If they do not match, say so and ask for a selection instead of guessing. Next step: view_pick_rays.cs.
string OUT = @"<log folder>\exports\view_snapshot";   // Revit adds the view name and .png
try {
    var o = new ImageExportOptions(); o.ExportRange = ExportRange.VisibleRegionOfCurrentView; o.FilePath = OUT;
    o.HLRandWFViewsFileType = ImageFileType.PNG; o.ShadowViewsFileType = ImageFileType.PNG;
    o.ZoomType = ZoomFitType.FitToPage; o.PixelSize = 2000; o.FitDirection = FitDirectionType.Horizontal;
    document.ExportImage(o);
    return "export_view ok | " + document.Title + " | view " + document.ActiveView.Name + " | 2000 px wide -> " + OUT + "*.png";
} catch (Exception ex) { return "export_view ERR " + (ex.InnerException ?? ex).Message; }
