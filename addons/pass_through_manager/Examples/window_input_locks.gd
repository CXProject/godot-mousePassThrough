extends Node2D

@onready var owner_a: Button = $OwnerA
@onready var owner_b: Button = $OwnerB
@onready var status: Label = $Status
@onready var test_area: ColorRect = $TestArea
@onready var counter: Label = $TestArea/Counter

var click_count := 0

func _ready() -> void:
	if not PassthroughManager.BindWindow(get_window(), 0):
		status.text = "Run in a separate game window"
		owner_a.disabled = true
		owner_b.disabled = true
		return
	for button in [owner_a, owner_b]:
		PassthroughManager.RegisterClickArea(button)
		button.toggled.connect(_set_lock.bind(button))
	_update_status()

func _set_lock(enabled: bool, owner: Button) -> void:
	if not PassthroughManager.SetWindowForceClickable(get_window(), owner, enabled):
		owner.set_pressed_no_signal(not enabled)
	_update_status()

func _update_status() -> void:
	var locked: bool = PassthroughManager.HasWindowForceClickableLock(get_window())
	status.text = "Window locked" if locked else "Hotspots only"
	test_area.color = Color(0.13, 0.38, 0.33) if locked else Color(0.20, 0.25, 0.33)

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		if test_area.get_global_rect().has_point(event.position):
			click_count += 1
			counter.text = "Test area clicks: %d" % click_count
