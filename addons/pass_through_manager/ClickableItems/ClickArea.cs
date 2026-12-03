using Godot;
using System;

internal sealed class ClickArea
{
    public readonly CanvasItem Node;
    public readonly Window Window;
    public readonly Rid Canvas;
    public Action Exit;
    private Transform2D inverse;
    private bool invertible;
    public Rect2 Bounds { get; private set; }
    private Rect2 localBounds;
    private Vector2[] polygon;
    private Shape2D shape;
    private Vector2 offset;
    private static readonly CircleShape2D Point = new() { Radius = 0 };

    public ClickArea(CanvasItem node)
    {
        Node = node;
        Window = node.GetWindow();
        Canvas = node.GetCanvas();
        Refresh();
    }

    public void Refresh()
    {
        var transform = Node.GetGlobalTransform();
        invertible = transform.Determinant() != 0;
        if (!invertible) return;
        inverse = transform.AffineInverse();
        switch (Node) {
            case Control control:
                localBounds = new Rect2(Vector2.Zero, control.Size);
                break;
            case Polygon2D visual:
                polygon = visual.Polygon;
                offset = visual.Offset;
                break;
            case CollisionPolygon2D collision:
                polygon = collision.Polygon;
                break;
            case CollisionShape2D collider:
                shape = collider.Shape;
                localBounds = shape?.GetRect() ?? default;
                break;
        }
        if (polygon != null) {
            localBounds = polygon.Length == 0 ? default : new Rect2(polygon[0] + offset, Vector2.Zero);
            foreach (var vertex in polygon) localBounds = localBounds.Expand(vertex + offset);
        }
        Bounds = (transform * localBounds).Grow(0.0001f);
    }

    internal void Draw(Node2D overlay, Transform2D canvasToOverlay, Color color)
    {
        if (!invertible || !Node.IsVisibleInTree()) return;
        if (Node is CollisionPolygon2D collision && collision.Disabled) return;
        if (Node is CollisionShape2D collider && collider.Disabled) return;
        var toOverlay = canvasToOverlay * inverse.AffineInverse();
        overlay.DrawSetTransformMatrix(toOverlay);
        if (polygon != null) {
            if (polygon.Length < 3) return;
            for (int i = 0; i < polygon.Length; i++)
                overlay.DrawLine(polygon[i] + offset, polygon[(i + 1) % polygon.Length] + offset, color, 2, true);
        } else if (Node is Control) {
            overlay.DrawRect(localBounds, color, false, 2, true);
        } else {
            shape?.Draw(overlay.GetCanvasItem(), color);
        }
    }

    public bool Contains(Vector2 point)
    {
        if (!invertible || !Bounds.HasPoint(point) || !Node.IsVisibleInTree()) return false;
        var local = inverse * point;
        if (Node is Control) return localBounds.HasPoint(local);
        if (Node is CollisionPolygon2D collision && collision.Disabled) return false;
        if (polygon != null) return polygon.Length >= 3 && Geometry2D.IsPointInPolygon(local - offset, polygon);
        if (shape == null || ((CollisionShape2D)Node).Disabled) return false;
        return shape switch {
            RectangleShape2D => localBounds.HasPoint(local),
            CircleShape2D circle => local.LengthSquared() <= circle.Radius * circle.Radius,
            _ => shape.Collide(Transform2D.Identity, Point, new Transform2D(0,local))
        };
    }
}
