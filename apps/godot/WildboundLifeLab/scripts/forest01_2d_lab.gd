extends Node2D

const ART := {
	"idle": preload("res://assets/forest-spirit-v1.png"),
	"blink": preload("res://assets/2d/forest-spirit-2d-blink-v1.png"),
	"lower": preload("res://assets/2d/forest-spirit-2d-lower-v1.png"),
	"crouch": preload("res://assets/2d/forest-spirit-2d-groom-crouch-v1.png"),
	"sit_supported": preload("res://assets/2d/forest-spirit-2d-groom-sit-supported-v1.png"),
	"sit_half": preload("res://assets/2d/forest-spirit-2d-groom-sit-half-v1.png"),
	"paw_half": preload("res://assets/2d/forest-spirit-2d-groom-paw-half-v1.png"),
	"pause": preload("res://assets/2d/forest-spirit-2d-groom-pause-v1.png"),
	"groom": preload("res://assets/2d/forest-spirit-2d-groom-v1.png"),
	"airborne": preload("res://assets/2d/forest-spirit-2d-hop-airborne-v1.png"),
	"hop_soft": preload("res://assets/2d/forest-spirit-2d-hop-soft-crouch-v1.png"),
	"hop_deep": preload("res://assets/2d/forest-spirit-2d-hop-deep-crouch-v1.png"),
	"hop_mid": preload("res://assets/2d/forest-spirit-2d-hop-mid-v1.png"),
}
const GROOM_SEQUENCE := [
	["lower", 0.16], ["crouch", 0.17], ["sit_supported", 0.12], ["sit_half", 0.12], ["paw_half", 0.14], ["pause", 0.18],
	["groom", 0.13], ["pause", 0.15], ["groom", 0.13],
	["pause", 0.17], ["paw_half", 0.14], ["sit_half", 0.12], ["sit_supported", 0.12], ["crouch", 0.16], ["lower", 0.16],
	["idle", 0.01],
]
const HEAD_TOUCH := Rect2(24, 245, 210, 205)
const BODY_TOUCH := Rect2(24, 350, 342, 270)
const HEAD_ACTION_DURATION := 0.76
const HOP_DURATION := 0.92
const BLINK_DURATION := 0.24

var pet: Sprite2D
var shadow: ColorRect
var foreground: Sprite2D
var current_pose := "idle"
var sequence_index := -1
var sequence_elapsed := 0.0
var blink_elapsed := 0.0
var blink_interval := 4.2
var blink_remaining := 0.0
var current_action := ""
var action_elapsed := 0.0
var touch_start := Vector2(-1, -1)
var groom_mix := 0.0
var groom_target := 0.0
var hop_height := 0.0
var crouch_amount := 0.0
var airborne_mix := 0.0

func _ready() -> void:
	_build_stage()
	var capture_dir := OS.get_environment("WILDBOUND_CAPTURE_2D")
	if not capture_dir.is_empty():
		_capture_groom.call_deferred(capture_dir)
	var head_capture_dir := OS.get_environment("WILDBOUND_CAPTURE_HEAD")
	if not head_capture_dir.is_empty():
		_capture_head.call_deferred(head_capture_dir)
	var hop_capture_dir := OS.get_environment("WILDBOUND_CAPTURE_HOP")
	if not hop_capture_dir.is_empty():
		_capture_hop.call_deferred(hop_capture_dir)
	var blink_capture_dir := OS.get_environment("WILDBOUND_CAPTURE_BLINK")
	if not blink_capture_dir.is_empty():
		_capture_blink.call_deferred(blink_capture_dir)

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
	shadow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var shadow_material := ShaderMaterial.new()
	shadow_material.shader = preload("res://shaders/forest_contact_shadow.gdshader")
	shadow.material = shadow_material
	add_child(shadow)

	pet = Sprite2D.new()
	pet.position = Vector2(195, 418)
	pet.scale = Vector2.ONE * 0.28
	pet.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var idle_material := ShaderMaterial.new()
	idle_material.shader = preload("res://shaders/forest_spirit_idle.gdshader")
	idle_material.set_shader_parameter("groom_texture", ART["groom"])
	idle_material.set_shader_parameter("airborne_texture", ART["airborne"])
	idle_material.set_shader_parameter("blink_texture", ART["blink"])
	pet.material = idle_material
	add_child(pet)
	_set_pose("idle")


	foreground = Sprite2D.new()
	foreground.texture = preload("res://assets/2d/forest-floor-foreground-v1.png")
	foreground.position = Vector2(195, 530)
	foreground.scale = Vector2.ONE * (390.0 / float(foreground.texture.get_width()))
	foreground.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var foreground_material := ShaderMaterial.new()
	foreground_material.shader = preload("res://shaders/forest_edge_cleanup.gdshader")
	foreground.material = foreground_material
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
	var hint := _label("TOUCH HEAD · SWIPE · TOUCH BODY", Vector2(23, 772), 10, Color("bdcbb9"))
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

func _set_pose(pose: String) -> void:
	assert(ART.has(pose))
	current_pose = pose
	pet.texture = ART["pause"] if pose == "groom" else ART["idle"] if pose == "blink" else ART[pose]
	(pet.material as ShaderMaterial).set_shader_parameter("blink_mix", 1.0 if pose == "blink" else 0.0)
	groom_target = 1.0 if pose == "groom" else 0.0
	if pose not in ["pause", "groom"]:
		groom_mix = 0.0
		(pet.material as ShaderMaterial).set_shader_parameter("groom_mix", groom_mix)
	pet.position.y = {"idle": 418.0, "blink": 418.0, "lower": 437.0,
		"crouch": 425.0, "sit_supported": 425.0, "sit_half": 425.0, "paw_half": 425.0, "pause": 425.0, "groom": 425.0}[pose]
	shadow.scale.x = 1.08 if pose in ["lower", "crouch", "sit_supported", "sit_half", "paw_half", "pause", "groom"] else 1.0
	(pet.material as ShaderMaterial).set_shader_parameter("motion_strength", 1.0 if pose in ["idle", "blink"] else 0.0)

func _start_groom() -> void:
	_stop_head_action()
	sequence_index = 0
	sequence_elapsed = 0.0
	blink_remaining = 0.0
	_set_pose(GROOM_SEQUENCE[0][0])

func _start_head_action(kind: String) -> void:
	if sequence_index >= 0:
		return
	assert(kind in ["nod", "shake"])
	_stop_head_action()
	current_action = kind
	action_elapsed = 0.0
	blink_remaining = 0.0
	_set_pose("idle")

func _start_hop() -> void:
	if sequence_index >= 0:
		return
	_stop_head_action()
	current_action = "hop"
	action_elapsed = 0.0
	blink_remaining = 0.0
	_set_pose("idle")
	_update_hop(0.0)

func _stop_head_action() -> void:
	current_action = ""
	action_elapsed = 0.0
	var material := pet.material as ShaderMaterial
	material.set_shader_parameter("nod_amount", 0.0)
	material.set_shader_parameter("shake_amount", 0.0)
	material.set_shader_parameter("blink_mix", 0.0)
	_update_hop(1.0)

func _smooth01(value: float) -> float:
	var amount := clampf(value, 0.0, 1.0)
	return amount * amount * (3.0 - 2.0 * amount)

func _update_hop(progress: float) -> void:
	var crouch := 0.0
	var height := 0.0
	if progress < 0.08:
		crouch = 0.25 * _smooth01(progress / 0.08)
	elif progress >= 0.92:
		crouch = 0.25 * (1.0 - _smooth01((progress - 0.92) / 0.08))
	if progress >= 0.22 and progress < 0.43:
		var takeoff := _smooth01((progress - 0.22) / 0.21)
		height = 22.0 * takeoff
	elif progress < 0.67:
		if progress >= 0.43:
			height = 22.0 + 6.0 * sin(PI * (progress - 0.43) / 0.24)
	elif progress < 0.84:
		var landing := _smooth01((progress - 0.67) / 0.17)
		height = 22.0 * (1.0 - landing)
	var texture_name := "idle"
	var base_y := 418.0
	if progress >= 0.08 and progress < 0.16 or progress >= 0.84 and progress < 0.92:
		texture_name = "hop_soft"
		base_y = 426.0
	elif progress >= 0.16 and progress < 0.27 or progress >= 0.77 and progress < 0.84:
		texture_name = "hop_deep"
		base_y = 446.0
	elif progress >= 0.27 and progress < 0.35 or progress >= 0.70 and progress < 0.77:
		texture_name = "hop_mid"
		base_y = 438.0
	elif progress >= 0.35 and progress < 0.70:
		base_y = 470.0
	hop_height = height
	crouch_amount = crouch
	airborne_mix = 1.0 if progress >= 0.35 and progress < 0.70 else 0.0
	pet.texture = ART[texture_name]
	pet.position.y = base_y - height
	(pet.material as ShaderMaterial).set_shader_parameter("crouch_amount", crouch)
	(pet.material as ShaderMaterial).set_shader_parameter("airborne_mix", airborne_mix)
	var airborne := height / 28.0
	shadow.scale = Vector2(1.0 - 0.20 * airborne, 1.0 - 0.15 * airborne)
	(shadow.material as ShaderMaterial).set_shader_parameter("hop_amount", airborne)

func _process(delta: float) -> void:
	if groom_mix != groom_target:
		groom_mix = move_toward(groom_mix, groom_target, delta / 0.09)
		(pet.material as ShaderMaterial).set_shader_parameter("groom_mix", groom_mix)
	if sequence_index >= 0:
		sequence_elapsed += delta
		while sequence_index >= 0 and sequence_elapsed >= float(GROOM_SEQUENCE[sequence_index][1]):
			sequence_elapsed -= float(GROOM_SEQUENCE[sequence_index][1])
			sequence_index += 1
			if sequence_index >= GROOM_SEQUENCE.size():
				sequence_index = -1
				_set_pose("idle")
			else:
				_set_pose(GROOM_SEQUENCE[sequence_index][0])
		return
	if not current_action.is_empty():
		action_elapsed += delta
		var duration := HOP_DURATION if current_action == "hop" else HEAD_ACTION_DURATION
		var progress := minf(action_elapsed / duration, 1.0)
		var envelope := sin(PI * progress)
		var material := pet.material as ShaderMaterial
		if current_action == "hop":
			_update_hop(progress)
		elif current_action == "nod":
			material.set_shader_parameter("nod_amount", envelope)
			material.set_shader_parameter("blink_mix", _smooth01((progress - 0.20) / 0.10) * (1.0 - _smooth01((progress - 0.58) / 0.12)))
		else:
			material.set_shader_parameter("shake_amount", envelope * sin(TAU * 2.0 * progress))
		if progress >= 1.0:
			_stop_head_action()
		return
	if blink_remaining > 0.0:
		blink_remaining = maxf(0.0, blink_remaining - delta)
		var blink_progress := 1.0 - blink_remaining / BLINK_DURATION
		var close_amount := _smooth01(blink_progress / 0.36)
		var open_amount := 1.0 - _smooth01((blink_progress - 0.36) / 0.64)
		(pet.material as ShaderMaterial).set_shader_parameter("blink_mix", close_amount * open_amount)
		if blink_remaining <= 0.0:
			_set_pose("idle")
	else:
		blink_elapsed += delta
		if blink_elapsed >= blink_interval:
			blink_elapsed = 0.0
			blink_interval = randf_range(3.4, 6.0)
			blink_remaining = BLINK_DURATION
			_set_pose("blink")
			(pet.material as ShaderMaterial).set_shader_parameter("blink_mix", 0.0)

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
		var delta := at - start
		if delta.y < -35.0 and absf(delta.y) > absf(delta.x):
			_start_hop()
		else:
			_start_groom()

func _capture_groom(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	_start_groom()
	for index in 144:
		_process(1.0 / 60.0)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("2D groom capture: ", directory)
	get_tree().quit()

func _capture_head(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	for action_name in ["nod", "shake"]:
		_start_head_action(action_name)
		for index in 19:
			_process(1.0 / 24.0)
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var image := get_viewport().get_texture().get_image()
			if image.save_png(directory.path_join("%s_%03d.png" % [action_name, index])) != OK:
				get_tree().quit(1)
				return
	print("2D head capture: ", directory)
	get_tree().quit()

func _capture_hop(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	_start_hop()
	for index in 56:
		_process(1.0 / 60.0)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("2D hop capture: ", directory)
	get_tree().quit()

func _capture_blink(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	blink_elapsed = blink_interval
	_process(0.0)
	for index in 16:
		_process(1.0 / 48.0)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("2D blink capture: ", directory)
	get_tree().quit()
