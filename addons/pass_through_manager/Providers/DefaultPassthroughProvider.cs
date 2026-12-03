using Godot;

public sealed class DefaultPassthroughProvider : IPassthroughProvider
{
    private readonly Window window;
    private readonly bool supported;
    private readonly Vector2[] original;
    private readonly Vector2[] empty = { Vector2.Zero, Vector2.Zero, Vector2.Zero };
    private bool? applied;
    public DefaultPassthroughProvider(Window window, bool supported)
    {
        this.window = window;
        this.supported = supported;
        if (supported) original = window.MousePassthroughPolygon;
    }
    public void SetClickthrough(bool through)
    {
        if (!supported || applied == through) return;
        window.MousePassthroughPolygon = through ? empty : original;
        applied = through;
    }
    public void Dispose()
    {
        if (supported) window.MousePassthroughPolygon = original;
    }
}
