using Godot;

// The marker uses the same viewport-space query as the native window update.
public partial class test_pass_through_editor : Node2D
{
#if DEBUG
    public override void _Process(double delta) => QueueRedraw();
    public override void _Draw()
    {
        var point = GetViewport().GetMousePosition();
        if (PassthroughManager.Instance?.HasWindowClickAreaAtPoint(GetWindow(), point) == true)
            DrawCircle(GetGlobalTransformWithCanvas().AffineInverse() * point, 4, Colors.Green);
    }
#endif
}
