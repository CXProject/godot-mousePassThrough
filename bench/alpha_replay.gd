extends "res://addons/pass_through_manager/Examples/alpha_animation.gd"

var failures := 0
var checks := 0

func _ready() -> void:
	super()
	_verify.call_deferred()

func check_point(label: String, sprite: CanvasItem, local: Vector2, expected: bool) -> void:
	var point := sprite.get_global_transform_with_canvas() * local
	var actual: bool = PassthroughManager.HasWindowClickAreaAtPoint(get_window(), point)
	checks += 1
	if actual != expected:
		failures += 1
		push_error("%s: expected %s, got %s" % [label, expected, actual])

func settle() -> void:
	for i in 3:
		await RenderingServer.frame_post_draw
	await get_tree().process_frame

func _verify() -> void:
	player.pause()
	player.seek(0, true)
	flipbook.pause()
	flipbook.frame = 0
	await settle()
	check_point("source hole", still, Vector2(18, 25), false)
	check_point("source solid", still, Vector2(50, 25), true)
	check_point("frame 0 hole", flipbook, Vector2(18, 25), false)
	PassthroughManager.SetSpritePixelHitTest(still, false)
	check_point("rectangle includes hole", still, Vector2(18, 25), true)
	check_point("rectangle excludes outside", still, Vector2(-1, 25), false)
	check_point("per-sprite isolation", flipbook, Vector2(18, 25), false)
	still.hide()
	check_point("hidden rectangle", still, Vector2(18, 25), false)
	still.show()
	PassthroughManager.SetSpritePixelHitTest(still, true)
	check_point("pixel mode restored", still, Vector2(18, 25), false)
	PassthroughManager.SetSpritePixelHitTest(flipbook, false)
	flipbook.frame = 1
	check_point("new frame rectangle includes hole", flipbook, Vector2(50, 25), true)
	PassthroughManager.SetSpritePixelHitTest(flipbook, true)
	flipbook.frame = 1
	check_point("frame 1 solid", flipbook, Vector2(18, 25), true)
	check_point("frame 1 hole", flipbook, Vector2(50, 25), false)
	flipbook.flip_h = true
	check_point("flipped hole", flipbook, Vector2(21, 25), false)
	check_point("bind pose", rendered, Vector2(104, 70), true)
	check_point("bind pose blank", rendered, Vector2(68, 110), false)
	check_point("short patch", rendered, Vector2(143, 58), false)
	player.seek(1.98, true)
	await settle()
	check_point("old pose transparent", rendered, Vector2(104, 70), false)
	check_point("bent bone solid", rendered, Vector2(70, 110), true)
	check_point("deformed patch", rendered, Vector2(143, 58), true)
	var atlas := AtlasTexture.new()
	atlas.atlas = still.texture
	atlas.region = Rect2(12, 18, 32, 24)
	atlas.margin = Rect2(3, 0, 6, 0)
	still.texture = atlas
	still.rotation = 0.31
	check_point("atlas margin", still, Vector2(1, 8), false)
	check_point("atlas hole", still, Vector2(8, 8), false)
	check_point("atlas solid", still, Vector2(26, 8), true)
	still.self_modulate.a = 0
	check_point("faded sprite", still, Vector2(26, 8), false)
	still.self_modulate.a = 1
	for i in 256:
		var filler := Control.new()
		filler.position = Vector2(2000 + i, 2000)
		filler.size = Vector2.ONE
		add_child(filler)
		PassthroughManager.RegisterClickArea(filler)
	still.position += Vector2(512, 0)
	check_point("animated transform across grid cells", still, Vector2(26, 8), true)
	var replacement := Image.create_empty(72, 64, false, Image.FORMAT_RGBA8)
	replacement.fill(Color.TRANSPARENT)
	(atlas.atlas as ImageTexture).update(replacement)
	check_point("changed source image", still, Vector2(26, 8), false)
	print("Alpha regression: %d checks, %d failures" % [checks, failures])
	get_tree().quit(1 if failures else 0)
