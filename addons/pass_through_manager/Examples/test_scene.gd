extends Node2D

func _ready() -> void:
	PassthroughManager.BindWindow(get_window(), 0)
