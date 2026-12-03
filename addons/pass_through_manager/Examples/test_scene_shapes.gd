extends Node2D

@onready var polygon: Polygon2D = $Polygon
@onready var capsule: CollisionShape2D = $Area2D/Capsule

func _ready() -> void:
	PassthroughManager.BindWindow(get_window(), 0)
	PassthroughManager.RegisterClickArea(polygon)
	PassthroughManager.RegisterClickArea(capsule)

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		if PassthroughManager.HasWindowClickAreaAtPoint(get_window(), event.position):
			polygon.rotate(PI / 12)
			capsule.rotate(PI / 12)
			PassthroughManager.UpdateClickArea(polygon)
			PassthroughManager.UpdateClickArea(capsule)
