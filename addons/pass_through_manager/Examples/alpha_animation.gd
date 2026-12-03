extends Node2D

@export var image_pixel_hit_test := true
@export var flipbook_pixel_hit_test := true

@onready var still: Sprite2D = $Image
@onready var flipbook: AnimatedSprite2D = $Flipbook
@onready var rendered: Sprite2D = $Rendered
@onready var buffer: SubViewport = $Character
@onready var player: AnimationPlayer = $Character/Player

func _ready() -> void:
	var first := _frame(12)
	var second := _frame(44)
	still.texture = first
	var frames := SpriteFrames.new()
	frames.add_frame(&"default", first)
	frames.add_frame(&"default", second)
	frames.set_animation_speed(&"default", 2)
	flipbook.sprite_frames = frames
	flipbook.play()
	# Both bone skinning and AnimationPlayer vertex tracks are composited here.
	rendered.texture = buffer.get_texture()
	var mesh: Polygon2D = $Character/Mesh
	mesh.add_bone(^"Root", PackedFloat32Array([1, 0, 0, 1]))
	mesh.add_bone(^"Root/Tip", PackedFloat32Array([0, 1, 1, 0]))
	var motion := Animation.new()
	motion.length = 2.0
	motion.loop_mode = Animation.LOOP_PINGPONG
	var track := motion.add_track(Animation.TYPE_VALUE)
	motion.track_set_path(track, ^"Skeleton/Root/Tip:rotation")
	motion.track_insert_key(track, 0.0, 0.0)
	motion.track_insert_key(track, 2.0, PI / 2)
	var patch: Polygon2D = $Character/Patch
	var start := patch.polygon
	var end := start.duplicate()
	end[2] += Vector2(0, 36)
	end[3] += Vector2(0, 36)
	track = motion.add_track(Animation.TYPE_VALUE)
	motion.track_set_path(track, ^"Patch:polygon")
	motion.track_insert_key(track, 0.0, start)
	motion.track_insert_key(track, 2.0, end)
	var library := AnimationLibrary.new()
	library.add_animation(&"pose", motion)
	player.add_animation_library(&"", library)
	player.play(&"pose")
	PassthroughManager.BindWindow(get_window(), 0)
	for sprite in [still, flipbook, rendered]:
		PassthroughManager.RegisterClickArea(sprite)
	PassthroughManager.SetSpritePixelHitTest(still, image_pixel_hit_test)
	PassthroughManager.SetSpritePixelHitTest(flipbook, flipbook_pixel_hit_test)

func _frame(hole_x: int) -> ImageTexture:
	var image := Image.create_empty(72, 64, false, Image.FORMAT_RGBA8)
	image.fill(Color.TRANSPARENT)
	image.fill_rect(Rect2i(4, 4, 64, 56), Color.CORNFLOWER_BLUE)
	image.fill_rect(Rect2i(hole_x, 18, 16, 24), Color.TRANSPARENT)
	return ImageTexture.create_from_image(image)

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		if PassthroughManager.HasWindowClickAreaAtPoint(get_window(), event.position):
			if player.is_playing():
				player.pause()
				flipbook.pause()
			else:
				player.play()
				flipbook.play()
