extends Node2D

@onready var visible_capsule: CollisionShape2D = $VisibleShapes/Area2D/Capsule
@onready var visible_shapes: Array[Node2D] = [$VisibleShapes/Polygon, visible_capsule]
@onready var hidden_shapes: Array[Node2D] = [$HiddenShapes/Polygon, $HiddenShapes/Area2D/Capsule]

func _ready() -> void:
	PassthroughManager.BindWindow(get_window(), 0)
	visible_capsule.draw.connect(_draw_visible_capsule)
	for node in visible_shapes:
		PassthroughManager.RegisterClickArea(node)
	for node in hidden_shapes:
		PassthroughManager.RegisterGeometryClickArea(node)

func _draw_visible_capsule() -> void:
	visible_capsule.shape.draw(visible_capsule.get_canvas_item(), Color(0.188, 1.0, 1.0))

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		if PassthroughManager.HasWindowClickAreaAtPoint(get_window(), event.position):
			var local_position := make_canvas_position_local(event.position)
			var shapes := visible_shapes if local_position.y < $HiddenShapes.position.y else hidden_shapes
			for node in shapes:
				node.rotate(PI / 12)
				PassthroughManager.UpdateClickArea(node)
