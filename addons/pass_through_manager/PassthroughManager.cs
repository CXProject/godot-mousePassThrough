using Godot;
using System;
using System.Collections.Generic;

public interface IPassthroughProvider : IDisposable
{
    void SetClickthrough(bool through);
}

public partial class PassthroughManager : Node
{
    public enum InputMode { Hotspots, AlwaysThrough, WindowBounds }
    public static PassthroughManager Instance { get; private set; }
    public Camera2D Camera { get; set; }
    public void SetMainCamera(Camera2D camera) => Camera = camera;

    private sealed class Binding
    {
        public Window Window;
        public InputMode Mode;
        public IPassthroughProvider Provider;
        public MouseButtonMask Drag;
        public Action Exit, Hide, Cancel;
        public Window.WindowInputEventHandler Input;
        public readonly Dictionary<Rid, CanvasAreas> Canvases = new();
    }

    private readonly Dictionary<Window, Binding> windows = new();
    private readonly Dictionary<CanvasItem, ClickArea> areas = new();
    private Window main;
    private bool dirty;
    [Signal] public delegate void QuadTreeUpdateEventHandler();
    public bool ForceClickable => main != null && windows[main].Drag != 0;
    public string BackendCapability => DisplayServer.GetName() switch {
        "Windows" => "win32-layered", "X11" or "macOS" => "godot-polygon-unverified", _ => "unsupported"
    };

    public override void _Ready() => Instance = this;
    public override void _ExitTree()
    {
        foreach (var window in new List<Window>(windows.Keys)) UnbindWindow(window);
        if (Instance == this) Instance = null;
    }

    public void Initialize(Window window, Camera2D camera = null, int maxDepth = 7,
        int maxItemCount = 1, bool keepExistingAreas = true)
    {
        if (!BindWindow(window)) return;
        main = window;
        Camera = camera;
        windows[main].Drag = 0;
        if (!keepExistingAreas) ClearAreas(windows[main]);
    }

    public bool BindWindow(Window window, InputMode mode = InputMode.Hotspots)
    {
        if (window == null || !window.IsInsideTree() || window.IsEmbedded()) return false;
        if (!windows.TryGetValue(window, out var binding))
        {
            binding = new Binding { Window = window };
            windows.Add(window, binding);
            binding.Exit = () => UnbindWindow(window);
            binding.Cancel = () => binding.Drag = 0;
            binding.Hide = () => {
                if (window.Visible) ApplyInitial(binding);
                else Suspend(binding);
            };
            binding.Input = ev => {
                if (ev is not InputEventMouseButton button || binding.Mode != InputMode.Hotspots) return;
                if (button.ButtonIndex < MouseButton.Left || button.ButtonIndex > MouseButton.Middle) return;
                var mask = (MouseButtonMask)(1 << ((int)button.ButtonIndex - 1));
                if (button.Canceled || !button.Pressed) binding.Drag &= ~mask;
                else if (binding.Drag != 0 || Hit(binding, button.Position)) binding.Drag |= mask;
            };
            window.TreeExiting += binding.Exit;
            window.VisibilityChanged += binding.Hide;
            window.FocusExited += binding.Cancel;
            window.WindowInput += binding.Input;
        }
        binding.Mode = mode;
        if (mode != InputMode.Hotspots) binding.Drag = 0;
        if (window.Visible) ApplyInitial(binding);
        return true;
    }

    private void ApplyInitial(Binding binding)
    {
        EnsureProvider(binding);
        bool through = binding.Mode == InputMode.AlwaysThrough ||
            (binding.Mode == InputMode.Hotspots && !Accepts(binding, DisplayServer.MouseGetPosition()));
        binding.Provider.SetClickthrough(through);
    }

    private void EnsureProvider(Binding binding)
    {
        if (binding.Provider != null) return;
#if GODOT_WINDOWS
        if (DisplayServer.GetName() == "Windows") {
            binding.Provider = new WindowsPassthroughProvider(binding.Window);
            return;
        }
#endif
        binding.Provider = new DefaultPassthroughProvider(binding.Window, BackendCapability == "godot-polygon-unverified");
    }

    private static void Suspend(Binding binding)
    {
        binding.Provider?.Dispose();
        binding.Provider = null;
        binding.Drag = 0;
    }

    public void UnbindWindow(Window window)
    {
        if (!windows.Remove(window, out var binding)) return;
        window.TreeExiting -= binding.Exit;
        window.VisibilityChanged -= binding.Hide;
        window.FocusExited -= binding.Cancel;
        window.WindowInput -= binding.Input;
        Suspend(binding);
        ClearAreas(binding);
        if (main == window) main = null;
    }

    private void ClearAreas(Binding binding)
    {
        foreach (var list in new List<CanvasAreas>(binding.Canvases.Values))
            foreach (var area in list.All.ToArray()) UnregisterClickArea(area.Node);
    }

    public void RegisterClickArea(CanvasItem root)
    {
        if (root == null || !root.IsInsideTree() || root.GetViewport() is not Window window ||
            root is not (Control or Polygon2D or CollisionPolygon2D or CollisionShape2D or Sprite2D or AnimatedSprite2D or IPassthroughHitArea)) return;
        if (!windows.TryGetValue(window, out var binding)) {
            if (!BindWindow(window)) return;
            binding = windows[window];
        }
        if (areas.ContainsKey(root)) { UpdateClickArea(root); return; }
        var area = new ClickArea(root);
        area.Exit = () => UnregisterClickArea(root);
        root.TreeExiting += area.Exit;
        if (!binding.Canvases.TryGetValue(area.Canvas, out var list))
            binding.Canvases.Add(area.Canvas, list = new());
        list.Add(area);
        areas.Add(root, area);
        dirty = true;
    }

    public bool SetSpritePixelHitTest(CanvasItem node, bool enabled)
    {
        if (node is not (Sprite2D or AnimatedSprite2D) || node is IPassthroughHitArea ||
            !areas.TryGetValue(node, out var area)) return false;
        area.PixelHitTest = enabled;
        return true;
    }

    public void RegisterControlClickArea(Control node) => RegisterClickArea(node);
    public void RegisterPolygon2DClickArea(Polygon2D node) => RegisterClickArea(node);
    public void RegisterCollisionPolygon2DClickArea(CollisionPolygon2D node) => RegisterClickArea(node);
    public void RegisterCollisionShape2DClickArea(CollisionShape2D node) => RegisterClickArea(node);

    public void UnregisterClickArea(CanvasItem root)
    {
        if (!areas.Remove(root, out var area)) return;
        root.TreeExiting -= area.Exit;
        if (windows.TryGetValue(area.Window, out var binding)) {
            var list = binding.Canvases[area.Canvas];
            list.Remove(area);
            if (list.All.Count == 0) binding.Canvases.Remove(area.Canvas);
        }
        dirty = true;
    }

    public void UpdateClickArea(CanvasItem root)
    {
        if (areas.TryGetValue(root, out var area)) { windows[area.Window].Canvases[area.Canvas].Refresh(area); dirty = true; }
    }

    public void UpdateAllClickArea()
    {
        foreach (var area in areas.Values) windows[area.Window].Canvases[area.Canvas].Refresh(area);
        dirty = true;
    }

    public bool HasClickAreaAtPoint(Vector2 pos) => HasWindowClickAreaAtPoint(main ?? GetWindow(), pos);
    public bool HasWindowClickAreaAtPoint(Window window, Vector2 pos) =>
        windows.TryGetValue(window, out var binding) && Hit(binding, pos);

    internal void DrawClickAreas(Node2D overlay, Color normal, Color hovered)
    {
        if (!windows.TryGetValue(overlay.GetWindow(), out var binding)) return;
        var transform = overlay.GetGlobalTransformWithCanvas();
        if (transform.Determinant() == 0) return;
        var viewportToOverlay = transform.AffineInverse();
        var mouse = overlay.GetViewport().GetMousePosition();
        foreach (var group in binding.Canvases.Values) {
            var canvas = group.All[0].Node.GetCanvasTransform();
            if (canvas.Determinant() == 0) continue;
            var point = canvas.AffineInverse() * mouse;
            var canvasToOverlay = viewportToOverlay * canvas;
            foreach (var area in group.All)
                area.Draw(overlay, canvasToOverlay, area.Contains(point) ? hovered : normal);
        }
        overlay.DrawSetTransformMatrix(Transform2D.Identity);
    }

    private static bool Hit(Binding binding, Vector2 viewportPoint)
    {
        foreach (var list in binding.Canvases.Values) {
            var canvas = list.All[0].Node.GetCanvasTransform();
            if (canvas.Determinant() == 0) continue;
            var point = canvas.AffineInverse() * viewportPoint;
            if (list.Contains(point)) return true;
        }
        return false;
    }

    private static bool Accepts(Binding binding, Vector2 desktop)
    {
        if (binding.Drag != 0) return true;
        var transform = binding.Window.GetScreenTransform();
        if (transform.Determinant() == 0) return false;
        var point = transform.AffineInverse() * (desktop - binding.Window.Position);
        if (!binding.Window.GetVisibleRect().HasPoint(point)) return false;
        return Hit(binding, point);
    }

    public override void _Process(double delta)
    {
        if (dirty) { dirty = false; EmitSignal(SignalName.QuadTreeUpdate); }
        Vector2? cursor = null;
        foreach (var binding in windows.Values) {
            if (!binding.Window.Visible) continue;
            EnsureProvider(binding);
            bool through = binding.Mode == InputMode.AlwaysThrough;
            if (binding.Mode == InputMode.Hotspots && binding.Drag == 0) {
                cursor ??= DisplayServer.MouseGetPosition();
                through = !Accepts(binding, cursor.Value);
            }
            binding.Provider.SetClickthrough(through);
        }
    }
}
