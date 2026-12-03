extends Node

var display: Window
var interaction := Window.new()
var surface := ColorRect.new()

func _ready() -> void:
	_start.call_deferred()

func _start() -> void:
	display = get_window()
	display.title = "Passthrough display"
	display.always_on_top = true
	var decoration := ColorRect.new()
	decoration.color = Color(0.15, 0.4, 0.65, 0.65)
	display.add_child(decoration)
	decoration.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	PassthroughManager.BindWindow(display, 1)
	interaction.title = "Passthrough interaction"
	interaction.visible = false
	interaction.force_native = true
	interaction.borderless = true
	interaction.transparent = true
	interaction.transparent_bg = true
	interaction.transient = true
	interaction.always_on_top = false
	interaction.wrap_controls = false
	add_child(interaction)
	surface.color = Color(0.9, 0.65, 0.25, 0.8)
	surface.position = Vector2(32, 32)
	surface.size = Vector2(120, 80)
	interaction.add_child(surface)
	interaction.close_requested.connect(get_tree().quit)
	display.close_requested.connect(get_tree().quit)
	display.dpi_changed.connect(_align.call_deferred)
	_align()
	interaction.show()
	PassthroughManager.BindWindow(interaction, 0)
	PassthroughManager.RegisterClickArea(surface)
	surface.gui_input.connect(_clicked)

func _process(_delta: float) -> void:
	_align()

func _align() -> void:
	if interaction.current_screen != display.current_screen:
		interaction.current_screen = display.current_screen
	if interaction.position != display.position:
		interaction.position = display.position
	if interaction.size != display.size:
		interaction.size = display.size
	interaction.content_scale_mode = display.content_scale_mode
	interaction.content_scale_size = display.content_scale_size
	interaction.content_scale_factor = display.content_scale_factor

func _clicked(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		surface.color = Color.AQUAMARINE if surface.color != Color.AQUAMARINE else Color.GOLD
