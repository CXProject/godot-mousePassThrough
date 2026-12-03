using Godot;
using System.Runtime.CompilerServices;

// A frame is described in logical texture coordinates. Atlas margins are transparent.
internal sealed class SpriteAlpha
{
    private Texture2D texture;
    private Rect2 source;
    private bool flipH, flipV;
    private static readonly ConditionalWeakTable<Texture2D, Pixels> Images = new();

    private sealed class Pixels
    {
        private Image image;
        private bool dirty = true;
        private long frame = -1;

        public Pixels(Texture2D texture) => texture.Changed += Invalidate;
        private void Invalidate() => dirty = true;

        public bool HasAlpha(Texture2D tex, Vector2 point)
        {
            long drawn = Engine.GetFramesDrawn();
            if (dirty || (tex is ViewportTexture && drawn != frame)) {
                image?.Dispose();
                image = tex.GetImage();
                if (image != null && image.IsCompressed() && image.Decompress() != Error.Ok) {
                    image.Dispose();
                    image = null;
                }
                dirty = false;
                frame = drawn;
            }
            if (image == null || image.IsEmpty()) return false;
            var uv = point / tex.GetSize();
            var pixel = (Vector2I)(uv * image.GetSize()).Floor();
            return image.GetPixelv(pixel).A > 0;
        }
    }

    public Rect2 Refresh(CanvasItem node)
    {
        Vector2 origin;
        bool centered;
        if (node is Sprite2D sprite) {
            texture = sprite.Texture;
            if (texture == null) return default;
            var region = sprite.RegionEnabled ? sprite.RegionRect : new Rect2(Vector2.Zero, texture.GetSize());
            var size = region.Size / new Vector2(sprite.Hframes, sprite.Vframes);
            source = new Rect2(region.Position + sprite.FrameCoords * size, size);
            origin = sprite.Offset;
            centered = sprite.Centered;
            flipH = sprite.FlipH;
            flipV = sprite.FlipV;
        } else {
            var animated = (AnimatedSprite2D)node;
            var frames = animated.SpriteFrames;
            using var animation = animated.Animation;
            texture = frames != null && frames.HasAnimation(animation) &&
                animated.Frame >= 0 && animated.Frame < frames.GetFrameCount(animation)
                ? frames.GetFrameTexture(animation, animated.Frame) : null;
            if (texture == null) return default;
            source = new Rect2(Vector2.Zero, texture.GetSize());
            origin = animated.Offset;
            centered = animated.Centered;
            flipH = animated.FlipH;
            flipV = animated.FlipV;
        }
        if (centered) origin -= source.Size / 2;
        if (node.GetViewport().Snap2DTransformsToPixel) origin = (origin + Vector2.One * 0.5f).Floor();
        return new Rect2(origin, source.Size);
    }

    public bool Contains(CanvasItem node, Rect2 bounds, Vector2 local, bool pixelHitTest)
    {
        if (texture == null || !bounds.HasPoint(local)) return false;
        if (node.SelfModulate.A <= 0) return false;
        for (var item = node; item != null; item = item.TopLevel ? null : item.GetParent() as CanvasItem)
            if (item.Modulate.A <= 0) return false;
        if (!pixelHitTest) return true;
        var p = (local - bounds.Position).Floor();
        if (flipH) p.X = Mathf.Ceil(bounds.Size.X) - 1 - p.X;
        if (flipV) p.Y = Mathf.Ceil(bounds.Size.Y) - 1 - p.Y;
        p = (source.Position + p).Floor();
        var tex = texture;
        while (tex is AtlasTexture atlas) {
            var sheet = atlas.Atlas;
            if (sheet == null) return false;
            var region = atlas.Region;
            if (region.Size.X == 0) region.Size = new Vector2(sheet.GetWidth(), region.Size.Y);
            if (region.Size.Y == 0) region.Size = new Vector2(region.Size.X, sheet.GetHeight());
            p += region.Position - atlas.Margin.Position;
            if (!region.HasPoint(p)) return false;
            tex = sheet;
        }
        if (!new Rect2(Vector2.Zero, tex.GetSize()).HasPoint(p)) return false;
        return Images.GetValue(tex, static key => new Pixels(key)).HasAlpha(tex, p);
    }

    public void Draw(Node2D overlay, Rect2 bounds, Color color)
    {
        if (texture == null || !bounds.HasArea()) return;
        var size = bounds.Size * new Vector2(flipH ? -1 : 1, flipV ? -1 : 1);
        overlay.DrawTextureRectRegion(texture, new Rect2(bounds.Position, size), source, color);
    }
}
