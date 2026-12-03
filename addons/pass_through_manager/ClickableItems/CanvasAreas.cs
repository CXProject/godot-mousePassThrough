using Godot;
using System.Collections.Generic;

// Large canvases use a coarse grid. Oversized shapes and live geometry are checked separately.
internal sealed class CanvasAreas
{
    public readonly List<ClickArea> All = new();
    private Dictionary<Vector2I, List<ClickArea>> cells;
    private readonly List<ClickArea> large = new();
    private const int CellSize = 64;

    public void Add(ClickArea area)
    {
        All.Add(area);
        if (cells != null) Index(area, true);
        else if (All.Count == 256) {
            cells = new();
            foreach (var item in All) Index(item, true);
        }
    }

    public void Remove(ClickArea area)
    {
        if (cells != null) Index(area, false);
        All.Remove(area);
    }

    public void Refresh(ClickArea area)
    {
        var old = area.Bounds;
        area.Refresh();
        if (area.HasLiveGeometry || cells == null || old == area.Bounds) return;
        IndexBounds(area, old, false);
        Index(area, true);
    }

    private static Vector2I Cell(Vector2 point) => (Vector2I)(point / CellSize).Floor();
    private void Index(ClickArea area, bool add) => IndexBounds(area, area.Bounds, add);
    private void IndexBounds(ClickArea area, Rect2 bounds, bool add)
    {
        var first = Cell(bounds.Position);
        var last = Cell(bounds.End);
        if (area.HasLiveGeometry || (long)last.X-first.X > 8 || (long)last.Y-first.Y > 8) {
            if (add) large.Add(area); else large.Remove(area);
            return;
        }
        for (long y = first.Y; y <= last.Y; y++)
            for (long x = first.X; x <= last.X; x++) {
                var key = new Vector2I((int)x, (int)y);
                if (!cells.TryGetValue(key, out var list)) cells[key] = list = new();
                if (add) list.Add(area);
                else { list.Remove(area); if (list.Count == 0) cells.Remove(key); }
            }
    }

    public bool Contains(Vector2 point)
    {
        if (cells == null) return Hit(All, point);
        return (cells.TryGetValue(Cell(point), out var list) && Hit(list, point)) || Hit(large, point);
    }

    private static bool Hit(List<ClickArea> items, Vector2 point)
    {
        foreach (var area in items) {
            if (area.Contains(point)) return true;
        }
        return false;
    }
}
