extends Node

const SHAPES := preload("res://addons/pass_through_manager/Examples/testScene_shapes.tscn")

func _ready() -> void:
	var first := get_window()
	first.title = "Hotspots A"
	first.size = Vector2i(390, 240)
	add_child(SHAPES.instantiate())
	var second := Window.new()
	second.visible = false
	second.force_native = true
	second.transient = true
	second.borderless = true
	second.transparent = true
	second.transparent_bg = true
	second.title = "Hotspots B"
	second.size = first.size
	second.position = first.position + Vector2i(150, 45)
	add_child(second)
	second.close_requested.connect(second.queue_free)
	second.show()
	second.add_child(SHAPES.instantiate())
