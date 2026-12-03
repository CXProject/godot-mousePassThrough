using Godot;

/// Implement on a CanvasItem to provide a custom local-space hit test.
public interface IPassthroughHitArea
{
    Rect2 GetLocalClickBounds();
    bool ContainsLocalClickPoint(Vector2 point);
}
