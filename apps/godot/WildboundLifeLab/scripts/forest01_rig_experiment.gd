extends Node2D

const PARTS := preload("res://assets/2d/forest-spirit-2d-rig-parts-v1.png")
const HEAD := preload("res://assets/2d/forest-spirit-2d-rig-head-v1.png")
const HEAD_BLINK := preload("res://assets/2d/forest-spirit-2d-rig-head-blink-v1.png")
const HEAD_LICK := preload("res://assets/2d/forest-spirit-2d-rig-head-lick-v1.png")
const TORSO := preload("res://assets/2d/forest-spirit-2d-rig-torso-v1.png")
const REGIONS := {
	"head": Rect2(128, 0, 475, 520),
	"body": Rect2(720, 108, 556, 365),
	"front_far": Rect2(219, 540, 195, 475),
	"rear_far": Rect2(733, 535, 185, 480),
	"tail": Rect2(975, 575, 545, 365),
	"front_near": Rect2(28, 538, 182, 475),
	"rear_near": Rect2(460, 535, 205, 460),
}
const HOP_DURATION := 0.92
const HEAD_DURATION := 0.62
const GROOM_DURATION := 2.4
const BLINK_DURATION := 0.24
const HEAD_TOUCH := Rect2(78, 230, 184, 215)
const BODY_TOUCH := Rect2(75, 445, 260, 155)
const TUCK_TARGETS := {
	"front_near": Vector2(25, 92),
	"front_far": Vector2(18, 96),
	"rear_near": Vector2(-3, 91),
	"rear_far": Vector2(0, 95),
}

var rig_root: Node2D
var body: Node2D
var joint_cover: Node2D
var head: Node2D
var head_material: ShaderMaterial
var tail: Node2D
var legs := {}
var knees := {}
var ankles := {}
var leg_lengths := {}
var shadow: ColorRect
var hop_elapsed := 0.0
var hop_height := 0.0
var head_action := ""
var head_elapsed := 0.0
var groom_elapsed := -1.0
var head_rest_position := Vector2.ZERO
var touch_start := Vector2(-1, -1)
var blink_elapsed := 0.0
var blink_interval := 4.2
var blink_remaining := 0.0
var idle_elapsed := 0.0

func _ready() -> void:
	_build_stage()
	var capture_dir := OS.get_environment("WILDBOUND_CAPTURE_RIG")
	if not capture_dir.is_empty():
		_capture.call_deferred(capture_dir)
	var head_capture_dir := OS.get_environment("WILDBOUND_CAPTURE_RIG_HEAD")
	if not head_capture_dir.is_empty():
		_capture_head.call_deferred(head_capture_dir)
	var idle_capture_dir := OS.get_environment("WILDBOUND_CAPTURE_RIG_IDLE")
	if not idle_capture_dir.is_empty():
		_capture_idle.call_deferred(idle_capture_dir)
	var groom_capture_dir := OS.get_environment("WILDBOUND_CAPTURE_RIG_GROOM")
	if not groom_capture_dir.is_empty():
		_capture_groom.call_deferred(groom_capture_dir)

func _build_stage() -> void:
	var background := Sprite2D.new()
	background.texture = preload("res://assets/sunlit-forest-v2.png")
	background.position = Vector2(195, 422)
	background.scale = Vector2.ONE * (844.0 / float(background.texture.get_height()))
	add_child(background)
	shadow = ColorRect.new()
	shadow.position = Vector2(45, 554)
	shadow.size = Vector2(300, 48)
	shadow.pivot_offset = shadow.size * 0.5
	var shadow_material := ShaderMaterial.new()
	shadow_material.shader = preload("res://shaders/forest_contact_shadow.gdshader")
	shadow.material = shadow_material
	add_child(shadow)
	rig_root = Node2D.new()
	rig_root.position = Vector2(-29, 565)
	add_child(rig_root)
	legs["front_far"] = _leg("front_far", Vector2(150, 440), Vector2(126, 440), 0.28, 240)
	legs["rear_far"] = _leg("rear_far", Vector2(271, 450), Vector2(246, 450), 0.28, 250)
	tail = _part("tail", Vector2(256, 476), Vector2(231, 444), 0.28)
	body = _image_part("Body", TORSO, Vector2(142, 392), Vector2(128, 360), 0.14)
	legs["rear_near"] = _leg("rear_near", Vector2(242, 444), Vector2(215, 444), 0.28, 250)
	legs["front_near"] = _leg("front_near", Vector2(164, 442), Vector2(139, 442), 0.28, 232)
	joint_cover = _image_part("JointCover", TORSO, Vector2(142, 392), Vector2(128, 360), 0.14, true)
	head = _image_part("Head", HEAD, Vector2(185, 419), Vector2(90, 245), 0.16)
	head_rest_position = head.position
	var foreground := Sprite2D.new()
	foreground.texture = preload("res://assets/2d/forest-floor-foreground-v1.png")
	foreground.position = Vector2(195, 530)
	foreground.scale = Vector2.ONE * (390.0 / float(foreground.texture.get_width()))
	foreground.material = ShaderMaterial.new()
	(foreground.material as ShaderMaterial).shader = preload("res://shaders/forest_edge_cleanup.gdshader")
	add_child(foreground)
	var header := ColorRect.new()
	header.color = Color(0.02, 0.08, 0.07, 0.23)
	header.size = Vector2(390, 91)
	header.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(header)
	var brand := _label("W I L D B O U N D", Vector2(24, 27), 16, Color("f9f2e5"))
	brand.add_theme_font_override("font", ThemeDB.fallback_font)
	_label("FOREST SPIRIT", Vector2(24, 56), 10, Color("eee6d5"))
	var footer := ColorRect.new()
	footer.color = Color(0.02, 0.09, 0.09, 0.70)
	footer.position = Vector2(20, 715)
	footer.size = Vector2(350, 90)
	footer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(footer)
	var caption := _label("Come closer.", Vector2(23, 728), 23, Color("f5eddc"))
	caption.size = Vector2(344, 34)
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var hint := _label("TOUCH HEAD · TOUCH BODY · SWIPE UP", Vector2(23, 772), 10, Color("bdcbb9"))
	hint.size = Vector2(344, 20)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

func _label(value: String, at: Vector2, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = value
	label.position = at
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)
	return label

func _part(name: String, pivot: Vector2, top_left: Vector2, scale_factor: float) -> Node2D:
	var node := Node2D.new()
	node.name = name
	node.position = pivot - Vector2(0, 565)
	rig_root.add_child(node)
	_add_sprite(node, REGIONS[name], top_left - pivot, scale_factor)
	return node

func _image_part(name: String, texture: Texture2D, pivot: Vector2, top_left: Vector2, scale_factor: float, cover := false) -> Node2D:
	var node := Node2D.new()
	node.name = name
	node.position = pivot - Vector2(0, 565)
	rig_root.add_child(node)
	var sprite := Sprite2D.new()
	sprite.texture = texture
	sprite.centered = false
	sprite.position = top_left - pivot
	sprite.scale = Vector2.ONE * scale_factor
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var material := ShaderMaterial.new()
	if cover:
		material.shader = preload("res://shaders/forest_rig_joint_cover.gdshader")
	elif name == "Head":
		material.shader = preload("res://shaders/forest_rig_head_expression.gdshader")
		material.set_shader_parameter("closed_texture", HEAD_BLINK)
		material.set_shader_parameter("lick_texture", HEAD_LICK)
		head_material = material
	else:
		material.shader = preload("res://shaders/forest_edge_cleanup.gdshader")
	sprite.material = material
	node.add_child(sprite)
	return node

func _leg(name: String, pivot: Vector2, top_left: Vector2, scale_factor: float, split_y: int) -> Node2D:
	var node := Node2D.new()
	node.name = name
	node.position = pivot - Vector2(0, 565)
	rig_root.add_child(node)
	var region: Rect2 = REGIONS[name]
	var overlap := 12.0
	_add_sprite(node, Rect2(region.position, Vector2(region.size.x, split_y + overlap)),
		top_left - pivot, scale_factor)
	var knee := Node2D.new()
	knee.name = "Knee"
	knee.position = Vector2(0, top_left.y + split_y * scale_factor - pivot.y)
	node.add_child(knee)
	var ankle_y := region.size.y - 85.0
	_add_sprite(knee, Rect2(region.position + Vector2(0, split_y - overlap),
		Vector2(region.size.x, ankle_y - split_y + overlap * 2.0)),
		top_left - pivot + Vector2(0, (split_y - overlap) * scale_factor) - knee.position,
		scale_factor)
	var ankle := Node2D.new()
	ankle.name = "Ankle"
	ankle.position = Vector2(0, (ankle_y - split_y) * scale_factor)
	knee.add_child(ankle)
	_add_sprite(ankle, Rect2(region.position + Vector2(0, ankle_y - overlap),
		Vector2(region.size.x, region.size.y - ankle_y + overlap)),
		top_left - pivot + Vector2(0, (ankle_y - overlap) * scale_factor) - knee.position - ankle.position,
		scale_factor)
	knees[name] = knee
	ankles[name] = ankle
	leg_lengths[name] = Vector2(knee.position.y, ankle.position.y)
	return node

func _add_sprite(parent: Node2D, region: Rect2, at: Vector2, scale_factor: float) -> void:
	var atlas := AtlasTexture.new()
	atlas.atlas = PARTS
	atlas.region = region
	var sprite := Sprite2D.new()
	sprite.texture = atlas
	sprite.centered = false
	sprite.position = at
	sprite.scale = Vector2.ONE * scale_factor
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/forest_edge_cleanup.gdshader")
	sprite.material = material
	parent.add_child(sprite)

func _smooth01(value: float) -> float:
	var amount := clampf(value, 0.0, 1.0)
	return amount * amount * (3.0 - 2.0 * amount)

func _process(delta: float) -> void:
	if groom_elapsed >= 0.0:
		_update_groom(delta)
		return
	if hop_elapsed < HOP_DURATION:
		hop_elapsed += delta
		_update_hop(minf(hop_elapsed / HOP_DURATION, 1.0))
	_update_head_action(delta)
	if head_action.is_empty() and hop_elapsed >= HOP_DURATION:
		_update_idle_pose(delta)
		_update_idle_blink(delta)

func _update_idle_pose(delta: float) -> void:
	idle_elapsed += delta
	var breath := sin(TAU * idle_elapsed / 3.2)
	var glance := sin(TAU * idle_elapsed / 6.4)
	body.scale = Vector2(1.0 + 0.003 * breath, 1.0 + 0.009 * breath)
	joint_cover.scale = body.scale
	head.position = head_rest_position + Vector2(1.2 * glance, -1.4 * breath)
	head.rotation = 0.008 * glance
	tail.rotation = 0.035 * sin(TAU * idle_elapsed / 2.8)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			touch_start = event.position
		else:
			_finish_touch(event.position)
	elif event is InputEventScreenTouch:
		if event.pressed:
			touch_start = event.position
		else:
			_finish_touch(event.position)

func _finish_touch(at: Vector2) -> void:
	var start := touch_start
	touch_start = Vector2(-1, -1)
	if HEAD_TOUCH.has_point(start):
		var delta := at - start
		_start_head_action("shake" if absf(delta.x) > 30.0 and absf(delta.x) > absf(delta.y) else "nod")
	elif BODY_TOUCH.has_point(start):
		if start.y - at.y > 35.0:
			_restart_hop()
		else:
			_start_groom()
	elif start.x >= 0.0:
		_restart_hop()

func _start_groom() -> void:
	head_action = ""
	hop_elapsed = HOP_DURATION
	_update_hop(1.0)
	body.scale = Vector2.ONE
	joint_cover.scale = Vector2.ONE
	blink_remaining = 0.0
	head_material.set_shader_parameter("closed_mix", 0.0)
	head_material.set_shader_parameter("lick_mix", 0.0)
	groom_elapsed = 0.0

func _update_groom(delta: float) -> void:
	groom_elapsed += delta
	var progress := minf(groom_elapsed / GROOM_DURATION, 1.0)
	var bend := _smooth01(progress / 0.25) * (1.0 - _smooth01((progress - 0.74) / 0.26))
	var lick := 0.0
	if progress >= 0.32 and progress < 0.70:
		lick = pow(maxf(0.0, sin(TAU * 2.0 * (progress - 0.32) / 0.38)), 1.5)
	head.position = head_rest_position + Vector2(-10.0 * bend, (21.0 + 1.5 * lick) * bend)
	head.rotation = -0.04 * bend
	tail.rotation = 0.025 * bend * sin(TAU * progress)
	head_material.set_shader_parameter("lick_mix", lick)
	head_material.set_shader_parameter("closed_mix", 0.55 * lick)
	if progress >= 1.0:
		groom_elapsed = -1.0
		head.position = head_rest_position
		head.rotation = 0.0
		tail.rotation = 0.0
		head_material.set_shader_parameter("lick_mix", 0.0)
		head_material.set_shader_parameter("closed_mix", 0.0)

func _start_head_action(kind: String) -> void:
	assert(kind in ["nod", "shake"])
	groom_elapsed = -1.0
	hop_elapsed = HOP_DURATION
	_update_hop(1.0)
	body.scale = Vector2.ONE
	joint_cover.scale = Vector2.ONE
	head_action = kind
	head_elapsed = 0.0
	head.position = head_rest_position
	head.rotation = 0.0
	blink_remaining = 0.0
	head_material.set_shader_parameter("closed_mix", 0.0)
	head_material.set_shader_parameter("lick_mix", 0.0)

func _update_head_action(delta: float) -> void:
	if head_action.is_empty():
		return
	head_elapsed += delta
	var progress := minf(head_elapsed / HEAD_DURATION, 1.0)
	var envelope := sin(PI * progress)
	if head_action == "nod":
		head.rotation = 0.085 * envelope
		head.position = head_rest_position + Vector2(0, 4.0 * envelope)
		head_material.set_shader_parameter("closed_mix", _smooth01((progress - 0.18) / 0.14) * (1.0 - _smooth01((progress - 0.62) / 0.16)))
	else:
		var sway := sin(TAU * 1.5 * progress) * envelope
		head.rotation = 0.052 * sway
		head.position = head_rest_position + Vector2(4.0 * sway, 0)
		head_material.set_shader_parameter("closed_mix", 0.0)
	if progress >= 1.0:
		head_action = ""
		head.position = head_rest_position
		head.rotation = 0.0
		head_material.set_shader_parameter("closed_mix", 0.0)

func _update_idle_blink(delta: float) -> void:
	if blink_remaining > 0.0:
		blink_remaining = maxf(0.0, blink_remaining - delta)
		var progress := 1.0 - blink_remaining / BLINK_DURATION
		var amount := _smooth01(progress / 0.36) * (1.0 - _smooth01((progress - 0.36) / 0.64))
		head_material.set_shader_parameter("closed_mix", amount)
	else:
		blink_elapsed += delta
		if blink_elapsed >= blink_interval:
			blink_elapsed = 0.0
			blink_interval = randf_range(3.4, 6.0)
			blink_remaining = BLINK_DURATION

func _restart_hop() -> void:
	groom_elapsed = -1.0
	head_action = ""
	head.position = head_rest_position
	head.rotation = 0.0
	blink_remaining = 0.0
	head_material.set_shader_parameter("closed_mix", 0.0)
	head_material.set_shader_parameter("lick_mix", 0.0)
	hop_elapsed = 0.0
	body.scale = Vector2.ONE
	joint_cover.scale = Vector2.ONE
	_update_hop(0.0)

func _update_hop(progress: float) -> void:
	var crouch := _smooth01(progress / 0.22) * (1.0 - _smooth01((progress - 0.22) / 0.16))
	crouch = maxf(crouch, _smooth01((progress - 0.70) / 0.14) * (1.0 - _smooth01((progress - 0.84) / 0.16)))
	var flight := _smooth01((progress - 0.23) / 0.15) * (1.0 - _smooth01((progress - 0.65) / 0.19))
	var tuck := _smooth01((progress - 0.27) / 0.17) * (1.0 - _smooth01((progress - 0.60) / 0.12))
	hop_height = flight * (36.0 + 8.0 * sin(PI * clampf((progress - 0.23) / 0.61, 0.0, 1.0)))
	rig_root.position.y = 565.0 - hop_height
	rig_root.scale = Vector2(1.05 * (1.0 + crouch * 0.025),
		1.08 * (1.0 - crouch * 0.08 + flight * 0.02))
	for name in legs:
		_solve_leg(name, tuck)
	if head_action.is_empty():
		head.rotation = 0.035 * sin(PI * progress)
	tail.rotation = 0.10 * sin(TAU * progress)
	var airborne := hop_height / 44.0
	shadow.scale = Vector2(1.0 - 0.20 * airborne, 1.0 - 0.15 * airborne)
	(shadow.material as ShaderMaterial).set_shader_parameter("hop_amount", airborne)

func _solve_leg(name: String, tuck: float) -> void:
	var lengths: Vector2 = leg_lengths[name]
	var upper := lengths.x
	var lower := lengths.y
	var target: Vector2 = Vector2(0, upper + lower).lerp(TUCK_TARGETS[name], tuck * tuck)
	var distance := clampf(target.length(), absf(upper - lower) + 0.001, upper + lower)
	var cosine := clampf((distance * distance - upper * upper - lower * lower) / (2.0 * upper * lower), -1.0, 1.0)
	var knee_angle := acos(cosine) * (1.0 if name.begins_with("front") else -1.0)
	var target_angle := atan2(-target.x, target.y)
	var relative_angle := atan2(lower * sin(knee_angle), upper + lower * cos(knee_angle))
	legs[name].rotation = target_angle - relative_angle
	knees[name].rotation = knee_angle
	ankles[name].rotation = -(legs[name].rotation + knee_angle) * 0.8 * tuck

func _capture(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	for index in 56:
		_update_hop(float(index) / 55.0)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("2D rig capture: ", directory)
	get_tree().quit()

func _capture_head(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	for kind in ["nod", "shake"]:
		_start_head_action(kind)
		for index in 40:
			_update_head_action(1.0 / 60.0)
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var image := get_viewport().get_texture().get_image()
			if image.save_png(directory.path_join("%s_%03d.png" % [kind, index])) != OK:
				get_tree().quit(1)
				return
	print("2D rig head capture: ", directory)
	get_tree().quit()

func _capture_idle(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	hop_elapsed = HOP_DURATION
	_update_hop(1.0)
	for index in 180:
		_update_idle_pose(1.0 / 60.0)
		_update_idle_blink(1.0 / 60.0)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("2D rig idle capture: ", directory)
	get_tree().quit()

func _capture_groom(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	_start_groom()
	for index in 144:
		_update_groom(1.0 / 60.0)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("2D rig groom capture: ", directory)
	get_tree().quit()
