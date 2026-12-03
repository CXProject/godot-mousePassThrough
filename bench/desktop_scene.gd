extends Node

var output: FileAccess
var command_path: String
var root: Window
var child: Window
var topology := OS.get_environment("PT_TOPOLOGY")
var sequence := 0
var root_area: ColorRect

func _ready() -> void:
	_start.call_deferred()

func _start() -> void:
	root = get_window()
	root.title = "PT overlay A"
	root.position = Vector2i(120, 120)
	root.size = Vector2i(320, 220)
	root.transparent_bg = true
	output = FileAccess.open(OS.get_environment("PT_EVENTS"), FileAccess.WRITE)
	command_path = OS.get_environment("PT_COMMAND")
	if topology == "pair":
		var host := Node.new()
		host.set_script(load("res://addons/pass_through_manager/Examples/paired_windows.gd"))
		add_child(host)
		await get_tree().process_frame
		child = host.get("interaction")
		root.title = "PT overlay A"
		child.title = "PT overlay B"
		child.window_input.connect(record.bind("B"))
	else:
		add_surface(root, false)
		PassthroughManager.Initialize(root, null, 7, 1, true)
	if topology == "multi":
		create_child()
	root.window_input.connect(record.bind("A"))
	print("root ",root.position," size ", root.size," viewport ",root.get_visible_rect()," transform ",root.get_screen_transform())
	output.store_line("ready")
	output.flush()

func add_surface(window: Window, upper: bool) -> void:
	var decoration := ColorRect.new()
	decoration.size = Vector2(320, 220)
	decoration.color = Color(0.2, 0.35, 0.55, 0.55)
	window.add_child(decoration)
	var area := ColorRect.new()
	area.position = Vector2(25, 25)
	area.size = Vector2(75 if upper else 145, 90)
	area.color = Color.GOLD
	window.add_child(area)
	PassthroughManager.RegisterClickArea(area)
	if not upper:
		root_area = area

func create_child() -> void:
	child = Window.new()
	child.visible = false
	child.force_native = true
	child.transparent = true
	child.transparent_bg = true
	child.borderless = true
	child.transient = true
	child.always_on_top = false
	child.title = "PT overlay B"
	add_child(child)
	child.position = root.position
	child.size = root.size
	child.show()
	PassthroughManager.BindWindow(child, 0)
	add_surface(child, true)
	child.window_input.connect(record.bind("B"))

func record(event: InputEvent, receiver: String) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		# Record dispatched Godot events alongside the independent Win32 underlay.
		output.store_line("%s,%s,%d" % [receiver, "down" if event.pressed else "up", roundi(Time.get_unix_time_from_system()*1000000)])
		output.flush()

func _process(_delta: float) -> void:
	var incoming := "%s.%d" % [command_path, sequence + 1]
	if not FileAccess.file_exists(incoming):
		return
	var line := FileAccess.get_file_as_string(incoming).strip_edges()
	var parts := line.split(" ")
	if parts.size() != 2 or int(parts[0]) <= sequence:
		return
	sequence = int(parts[0])
	DirAccess.remove_absolute(incoming)
	match parts[1]:
		"move": root.position += Vector2i(11, 7); root.size += Vector2i(3, 2)
		"reset": root.position = Vector2i(120, 120); root.size = Vector2i(320, 220)
		"toggle": root.always_on_top = not root.always_on_top
		"hide": child.hide()
		"show": child.show()
		"unbind": PassthroughManager.UnbindWindow(child)
		"bind": PassthroughManager.BindWindow(child, 0); PassthroughManager.RegisterClickArea(child.get_child(-1))
		"close": child.free()
		"recreate": create_child()
		"quit": get_tree().quit()
	output.store_line("ack,%d" % sequence)
	output.flush()
