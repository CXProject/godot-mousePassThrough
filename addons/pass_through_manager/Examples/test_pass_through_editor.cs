using Godot;

// Attach to a Node2D in the window whose registered geometry you want to inspect.
public partial class test_pass_through_editor : Node2D
{
    [Export] public Color AreaColor { get; set; } = new Color(0.12f, 1f, 0.68f, 0.85f);
    [Export] public Color HoverColor { get; set; } = Colors.Gold;

    public override void _Process(double delta)
    {
        if (IsVisibleInTree()) QueueRedraw();
    }

    public override void _Draw() =>
        PassthroughManager.Instance?.DrawClickAreas(this, AreaColor, HoverColor);
}
