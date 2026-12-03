extends Sprite2D

@onready var area: CollisionPolygon2D = $Area2D/CollisionPolygon2D
var dragging := false
var grab_offset := Vector2.ZERO

func _ready() -> void:
	PassthroughManager.RegisterClickArea(area)
	get_window().focus_exited.connect(_stop_drag)

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		dragging = event.pressed and Geometry2D.is_point_in_polygon(area.get_local_mouse_position(), area.polygon)
		if dragging:
			grab_offset = global_position - get_global_mouse_position()
	elif dragging and event is InputEventMouseMotion:
		global_position = get_global_mouse_position() + grab_offset
		PassthroughManager.UpdateClickArea(area)

func _stop_drag() -> void:
	dragging = false
