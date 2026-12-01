extends Node3D

const PetState = preload("res://scripts/pet_state.gd")

var state = PetState.new()
var scene_camera: Camera3D
var pet_root: Node3D
var pointer_active := false
var pointer_start := Vector2.ZERO
var pointer_now := Vector2.ZERO
var pointer_time := 0.0
var pointer_moved := false
var show_settings := false
var sound_enabled := true
var haptics_enabled := true
var audio_player: AudioStreamPlayer
var hint_label: Label
var settings_panel: PanelContainer
var fox_model: Node3D
var fox_animation: AnimationPlayer
var fox_skeleton: Skeleton3D
var fox_mesh: MeshInstance3D
var blink_meshes: Array[MeshInstance3D] = []
var blink_shape_index := -1
var ground: MeshInstance3D
var rock_props: Array[Node3D] = []
var fern_props: Array[Node3D] = []
var contact_shadow: MeshInstance3D
var drag_start_yaw := 0.0
var return_elapsed := 0.0
var return_start_yaw := 0.0
var return_angle := 0.0
var return_start_position := Vector3.ZERO
var auto_turn := false
var held_release := false
var tap_reaction := false
var tap_count := 0
var idle_elapsed := 0.0
var idle_reaction_count := 0
var blink_elapsed := 0.0
var blink_phase := -1.0
var blink_interval := 4.1

func _ready() -> void:
	_load_preferences()
	_build_world()
	_build_fox()
	_build_ui()
	_build_audio()
	var capture_path := OS.get_environment("WILDBOUND_CAPTURE")
	var turntable_dir := OS.get_environment("WILDBOUND_CAPTURE_TURNTABLE")
	var hop_dir := OS.get_environment("WILDBOUND_CAPTURE_RETURN")
	var idle_dir := OS.get_environment("WILDBOUND_CAPTURE_IDLE")
	if not idle_dir.is_empty():
		_capture_idle.call_deferred(idle_dir)
	elif not hop_dir.is_empty():
		_capture_return.call_deferred(hop_dir)
	elif not turntable_dir.is_empty():
		_capture_turntable.call_deferred(turntable_dir)
	elif not capture_path.is_empty():
		_capture_preview.call_deferred(capture_path)

func _capture_preview(path: String) -> void:
	if OS.get_environment("WILDBOUND_CAPTURE_FACE") == "1":
		scene_camera.position = Vector3(-0.48, 1.5, 2.7)
		scene_camera.look_at(Vector3(-0.48, 1.38, 0))
	var yaw := OS.get_environment("WILDBOUND_CAPTURE_YAW")
	if not yaw.is_empty():
		state.send(PetState.Event.LOOK)
		pet_root.rotation_degrees.y = float(yaw)
	var animation_name := OS.get_environment("WILDBOUND_CAPTURE_ANIMATION")
	if not animation_name.is_empty() and fox_animation != null and fox_animation.has_animation(animation_name):
		fox_animation.play(animation_name)
		var capture_time_text := OS.get_environment("WILDBOUND_CAPTURE_ANIMATION_TIME")
		fox_animation.seek(0.5 if capture_time_text.is_empty() else float(capture_time_text), true)
	if OS.get_environment("WILDBOUND_CAPTURE_HOLD") == "1":
		pet_root.position.y = 0.65
		contact_shadow.scale = Vector3.ONE * 1.2
		_set_shadow_strength(0.6)
	if OS.get_environment("WILDBOUND_CAPTURE_BLINK") == "1":
		_set_blink(1.0)
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	var result := image.save_png(path)
	print("Preview capture: ", path, " result=", result)
	get_tree().quit(0 if result == OK else 1)

func _capture_turntable(directory: String) -> void:
	var created := DirAccess.make_dir_recursive_absolute(directory)
	if created != OK:
		get_tree().quit(1)
		return
	state.send(PetState.Event.LOOK)
	for index in 36:
		pet_root.rotation_degrees.y = float(index) * 10.0
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		var result := image.save_png(directory.path_join("frame_%03d.png" % index))
		if result != OK:
			get_tree().quit(1)
			return
	print("Turntable capture: ", directory)
	get_tree().quit()

func _capture_return(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK:
		get_tree().quit(1)
		return
	set_process(false)
	var yaw_text := OS.get_environment("WILDBOUND_CAPTURE_RETURN_YAW")
	var starting_yaw := PI if yaw_text.is_empty() else deg_to_rad(float(yaw_text))
	pet_root.rotation.y = starting_yaw
	return_start_yaw = starting_yaw
	return_angle = wrapf(-starting_yaw, -PI, PI)
	return_elapsed = 0.0
	auto_turn = true
	settings_panel.hide()
	show_settings = false
	if fox_animation != null and fox_animation.has_animation("TurnHop"):
		fox_animation.play("TurnHop", 0.0)
	state.send(PetState.Event.LOOK)
	state.send(PetState.Event.BEGIN_ROTATE)
	state.send(PetState.Event.RELEASE)
	for index in 31:
		_process(0.94 / 30.0)
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("Return capture: ", directory)
	get_tree().quit()

func _capture_idle(directory: String) -> void:
	if DirAccess.make_dir_recursive_absolute(directory) != OK or fox_animation == null or not fox_animation.has_animation("Idle"):
		get_tree().quit(1)
		return
	set_process(false)
	var length := fox_animation.get_animation("Idle").length
	fox_animation.play("Idle", 0.0)
	for index in 90:
		fox_animation.seek(length * float(index) / 90.0, true)
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		if image.save_png(directory.path_join("frame_%03d.png" % index)) != OK:
			get_tree().quit(1)
			return
	print("Idle capture: ", directory)
	get_tree().quit()

func _load_preferences() -> void:
	var config := ConfigFile.new()
	if config.load("user://settings.cfg") == OK:
		sound_enabled = bool(config.get_value("senses", "sound", true))
		haptics_enabled = bool(config.get_value("senses", "haptics", true))

func _save_preferences() -> void:
	var config := ConfigFile.new()
	config.set_value("senses", "sound", sound_enabled)
	config.set_value("senses", "haptics", haptics_enabled)
	config.save("user://settings.cfg")

func _build_fox() -> void:
	pet_root = Node3D.new()
	pet_root.name = "Forest fox · 3D turntable"
	add_child(pet_root)
	var reference_fox := OS.get_environment("WILDBOUND_REFERENCE_FOX") == "1"
	var model_path := "res://assets/models/reference/bake3d-fox-animated.glb" if reference_fox else "res://assets/models/forest01-pixal3d-rigged.glb"
	var model_override := OS.get_environment("WILDBOUND_FOX_MODEL_PATH")
	if not model_override.is_empty():
		model_path = model_override
	fox_model = load(model_path).instantiate()
	fox_model.name = "Rig reference fox" if reference_fox else "Forest 01 fox"
	fox_model.scale = Vector3.ONE * (2.2 if reference_fox else 2.3)
	fox_model.position.y = 0.045 if reference_fox else 0.87
	fox_model.rotation_degrees.y = 0.0 if reference_fox else 210.0
	pet_root.add_child(fox_model)
	if OS.get_environment("WILDBOUND_USE_VERTEX_COLOR") == "1":
		for node in fox_model.find_children("*", "MeshInstance3D", true, false):
			var colored_mesh := node as MeshInstance3D
			for surface in colored_mesh.mesh.get_surface_count():
				if not (colored_mesh.mesh.surface_get_format(surface) & Mesh.ARRAY_FORMAT_COLOR):
					continue
				var imported_material := colored_mesh.mesh.surface_get_material(surface) as BaseMaterial3D
				if imported_material != null:
					var colored_material := imported_material.duplicate() as BaseMaterial3D
					colored_material.vertex_color_use_as_albedo = true
					colored_mesh.set_surface_override_material(surface, colored_material)
	fox_animation = fox_model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	fox_skeleton = fox_model.find_child("Skeleton3D", true, false) as Skeleton3D
	for node in fox_model.find_children("*", "MeshInstance3D", true, false):
		var candidate := node as MeshInstance3D
		for index in candidate.mesh.get_blend_shape_count():
			if candidate.mesh.get_blend_shape_name(index) == "Blink":
				blink_meshes.append(candidate)
				if fox_mesh == null:
					fox_mesh = candidate
					blink_shape_index = index
				break
	if fox_animation != null and fox_animation.has_animation("Idle"):
		fox_animation.get_animation("Idle").loop_mode = Animation.LOOP_LINEAR
		fox_animation.play("Idle")
		fox_animation.animation_finished.connect(_on_fox_animation_finished)
	elif reference_fox and fox_animation != null and fox_animation.has_animation("Tail wag"):
		fox_animation.get_animation("Tail wag").loop_mode = Animation.LOOP_LINEAR
		fox_animation.play("Tail wag")

func _set_blink(amount: float) -> void:
	for mesh_instance in blink_meshes:
		for index in mesh_instance.mesh.get_blend_shape_count():
			if mesh_instance.mesh.get_blend_shape_name(index) == "Blink":
				mesh_instance.set_blend_shape_value(index, clampf(amount, 0.0, 1.0))

func _on_fox_animation_finished(animation_name: StringName) -> void:
	if animation_name in [&"Nod", &"Shake"] and state.state == PetState.State.IDLE:
		fox_animation.play("Idle", 0.18)

func _build_world() -> void:
	var environment := WorldEnvironment.new()
	var settings := Environment.new()
	settings.background_mode = Environment.BG_COLOR
	settings.background_color = Color("c4d8c1")
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	settings.ambient_light_color = Color("f3e9d3")
	settings.ambient_light_energy = 0.35
	settings.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.environment = settings
	add_child(environment)

	scene_camera = Camera3D.new()
	scene_camera.name = "Portrait camera"
	scene_camera.fov = 42.0
	scene_camera.position = Vector3(0, 1.65, 6.7)
	add_child(scene_camera)
	scene_camera.look_at(Vector3(0, 0.78, 0))
	scene_camera.current = true
	var fill := OmniLight3D.new()
	fill.name = "Soft face fill"
	fill.light_color = Color("fff3e2")
	fill.light_energy = 0.7
	fill.omni_range = 9.0
	fill.position = Vector3(0, 2.8, 3.5)
	add_child(fill)
	var side_fill := OmniLight3D.new()
	side_fill.name = "Tail fill"
	side_fill.light_color = Color("ffedcf")
	side_fill.light_energy = 0.3
	side_fill.omni_range = 6.0
	side_fill.position = Vector3(2.2, 2.0, 1.4)
	add_child(side_fill)

	var key := DirectionalLight3D.new()
	key.name = "Warm key light"
	key.light_color = Color("fff0dc")
	key.light_energy = 0.65
	key.shadow_enabled = true
	key.rotation_degrees = Vector3(-42, -32, 0)
	add_child(key)
	var rim := DirectionalLight3D.new()
	rim.name = "Cool rim light"
	rim.light_color = Color("8ecbc4")
	rim.light_energy = 0.2
	rim.rotation_degrees = Vector3(-24, 140, 0)
	add_child(rim)

	var backdrop := Sprite3D.new()
	backdrop.name = "Sunlit woodland"
	backdrop.texture = load("res://assets/sunlit-forest-v2.png")
	backdrop.pixel_size = 0.0061
	backdrop.shaded = false
	backdrop.position = Vector3(0, 0.73, -3.5)
	add_child(backdrop)

	ground = MeshInstance3D.new()
	ground.name = "Lit forest ground"
	var ground_mesh := PlaneMesh.new()
	ground_mesh.size = Vector2(12.0, 8.0)
	ground.mesh = ground_mesh
	ground.position = Vector3(0, 0.045, 0.4)
	var ground_material := ShaderMaterial.new()
	ground_material.shader = load("res://assets/terrain/ground_blend.gdshader")
	ground_material.set_shader_parameter("ground_albedo", load("res://assets/terrain/leafy_grass_diff_2k.jpg"))
	ground_material.set_shader_parameter("ground_normal", load("res://assets/terrain/leafy_grass_nor_gl_2k.jpg"))
	ground_material.set_shader_parameter("ground_roughness", load("res://assets/terrain/leafy_grass_rough_2k.jpg"))
	ground.material_override = ground_material
	add_child(ground)
	var rock_scene: PackedScene = load("res://assets/terrain/moss-rock-prop.glb")
	for transform in [
		[Vector3(-1.05, 0.025, -1.25), 0.18, -25.0],
		[Vector3(1.10, 0.025, -1.45), 0.16, 38.0],
		[Vector3(-0.95, 0.025, 1.25), 0.20, 115.0],
	]:
		var rock: Node3D = rock_scene.instantiate()
		rock.name = "Moss rock %d" % (rock_props.size() + 1)
		rock.position = transform[0]
		rock.scale = Vector3.ONE * transform[1]
		rock.rotation_degrees.y = transform[2]
		add_child(rock)
		rock_props.append(rock)
	var fern_scene: PackedScene = load("res://assets/terrain/fern-prop.glb")
	for transform in [
		[Vector3(-0.90, 0.06, 0.52), 0.75, -25.0],
		[Vector3(0.95, 0.06, 0.34), 0.66, 40.0],
		[Vector3(-1.18, 0.06, -0.70), 0.88, 115.0],
		[Vector3(1.16, 0.06, -0.88), 0.85, -75.0],
	]:
		var fern: Node3D = fern_scene.instantiate()
		fern.name = "Fern %d" % (fern_props.size() + 1)
		fern.position = transform[0]
		fern.scale = Vector3.ONE * transform[1]
		fern.rotation_degrees.y = transform[2]
		add_child(fern)
		fern_props.append(fern)

	contact_shadow = MeshInstance3D.new()
	contact_shadow.name = "Soft contact shadow"
	var shadow_mesh := QuadMesh.new()
	shadow_mesh.size = Vector2(1.65, 0.27)
	contact_shadow.mesh = shadow_mesh
	var shadow_material := ShaderMaterial.new()
	shadow_material.shader = load("res://assets/contact_shadow.gdshader")
	contact_shadow.material_override = shadow_material
	contact_shadow.position = Vector3(0, 0.05, 0.06)
	contact_shadow.rotation_degrees.x = -90.0
	add_child(contact_shadow)

func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var canvas := Control.new()
	canvas.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(canvas)

	var fireflies := Node2D.new()
	fireflies.name = "Foreground fireflies"
	fireflies.set_script(load("res://scripts/fireflies.gd"))
	canvas.add_child(fireflies)
	var header_scrim := ColorRect.new()
	header_scrim.name = "Header contrast"
	header_scrim.color = Color(0.06, 0.13, 0.08, 0.28)
	header_scrim.position = Vector2.ZERO
	header_scrim.size = Vector2(390, 112)
	header_scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(header_scrim)

	var brand := _label(canvas, "W I L D B O U N D", 16, Color("f4eddc"))
	brand.position = Vector2(26, 54)
	brand.size = Vector2(290, 30)
	var subtitle := _label(canvas, "FOREST 01  /  LIFE LAB", 10, Color("b9c9b7"))
	subtitle.position = Vector2(26, 82)
	subtitle.size = Vector2(250, 22)

	var settings := Button.new()
	settings.text = "SENSES"
	settings.position = Vector2(307, 54)
	settings.size = Vector2(63, 34)
	settings.add_theme_font_size_override("font_size", 10)
	var settings_style := StyleBoxFlat.new()
	settings_style.bg_color = Color(0.04, 0.13, 0.14, 0.68)
	settings_style.border_color = Color(0.75, 0.85, 0.76, 0.24)
	settings_style.set_border_width_all(1)
	settings_style.set_corner_radius_all(12)
	settings.add_theme_stylebox_override("normal", settings_style)
	settings.add_theme_stylebox_override("hover", settings_style)
	settings.add_theme_stylebox_override("pressed", settings_style)
	settings.pressed.connect(func() -> void:
		show_settings = not show_settings
		settings_panel.visible = show_settings)
	canvas.add_child(settings)

	settings_panel = PanelContainer.new()
	settings_panel.position = Vector2(85, 135)
	settings_panel.custom_minimum_size = Vector2(220, 0)
	settings_panel.visible = false
	canvas.add_child(settings_panel)
	var options := VBoxContainer.new()
	options.add_theme_constant_override("separation", 12)
	settings_panel.add_child(options)
	var heading := _label(options, "SENSES", 16, Color.WHITE)
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var sound := CheckButton.new()
	sound.text = "Sound"
	sound.button_pressed = sound_enabled
	sound.toggled.connect(func(enabled: bool) -> void:
		sound_enabled = enabled
		_save_preferences())
	options.add_child(sound)
	var haptics := CheckButton.new()
	haptics.text = "Haptics"
	haptics.button_pressed = haptics_enabled
	haptics.toggled.connect(func(enabled: bool) -> void:
		haptics_enabled = enabled
		_save_preferences())
	options.add_child(haptics)

	var caption_back := PanelContainer.new()
	caption_back.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	caption_back.offset_left = 20
	caption_back.offset_right = -20
	caption_back.offset_top = -128
	caption_back.offset_bottom = -37
	caption_back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var caption_style := StyleBoxFlat.new()
	caption_style.bg_color = Color(0.02, 0.09, 0.10, 0.72)
	caption_style.border_color = Color(0.74, 0.85, 0.73, 0.17)
	caption_style.set_border_width_all(1)
	caption_style.set_corner_radius_all(18)
	caption_back.add_theme_stylebox_override("panel", caption_style)
	canvas.add_child(caption_back)

	hint_label = _label(canvas, "Come closer.", 23, Color("f4eddc"))
	hint_label.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	hint_label.offset_top = -116
	hint_label.offset_bottom = -74
	hint_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var instruction := _label(canvas, "DRAG TO TURN  ·  HOLD TO LIFT", 10, Color("b9c9b7"))
	instruction.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	instruction.offset_top = -75
	instruction.offset_bottom = -48
	instruction.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

func _label(parent: Node, value: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = value
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

func _build_audio() -> void:
	audio_player = AudioStreamPlayer.new()
	var generator := AudioStreamGenerator.new()
	generator.mix_rate = 22050.0
	generator.buffer_length = 0.35
	audio_player.stream = generator
	audio_player.volume_db = -12
	add_child(audio_player)
	audio_player.play()

func _process(delta: float) -> void:
	_update_blink(delta)
	if state.state == PetState.State.IDLE and not pointer_active and fox_animation != null:
		idle_elapsed += delta
		if idle_elapsed >= 8.0:
			idle_elapsed = 0.0
			fox_animation.play("Nod" if idle_reaction_count % 2 == 0 else "Shake", 0.22)
			idle_reaction_count += 1
	var time := Time.get_ticks_msec() / 1000.0
	if pointer_active and not pointer_moved and state.state == PetState.State.ATTENTIVE:
		if time - pointer_time > 0.28:
			state.send(PetState.Event.BEGIN_HOLD)
			if fox_animation != null and fox_animation.has_animation("Held"):
				fox_animation.play("Held", 0.16)
			_feedback(1, 490.0, 690.0, 0.16)
			hint_label.text = "Easy now."
	if state.state == PetState.State.RECOVERING:
		return_elapsed += delta
		var duration := 0.94 if auto_turn else (0.55 if held_release else (0.90 if tap_reaction else 0.42))
		var progress := clampf(return_elapsed / duration, 0.0, 1.0)
		if auto_turn:
			_animate_step_return(progress)
		else:
			var eased := progress * progress * (3.0 - 2.0 * progress)
			pet_root.rotation.y = return_start_yaw + return_angle * eased
			pet_root.position = return_start_position.lerp(Vector3.ZERO, eased)
		if progress >= 1.0:
			pet_root.rotation.y = 0.0
			pet_root.position = Vector3.ZERO
			held_release = false
			tap_reaction = false
			contact_shadow.scale = Vector3.ONE
			_set_shadow_strength(1.0)
			if fox_animation != null and fox_animation.has_animation("Idle"):
				fox_animation.play("Idle", 0.18)
			state.send(PetState.Event.RECOVERED)
			hint_label.text = "Come closer."

func _update_blink(delta: float) -> void:
	if fox_mesh == null:
		return
	if blink_phase >= 0.0:
		blink_phase += delta
		_set_blink(sin(PI * clampf(blink_phase / 0.17, 0.0, 1.0)))
		if blink_phase >= 0.17:
			blink_phase = -1.0
			blink_elapsed = 0.0
			blink_interval = randf_range(3.2, 6.4)
	else:
		blink_elapsed += delta
		if blink_elapsed >= blink_interval:
			blink_phase = 0.0

func _animate_step_return(progress: float) -> void:
	if fox_animation != null and fox_animation.has_animation("TurnHop"):
		fox_animation.seek(progress * fox_animation.get_animation("TurnHop").length, true)
	var airborne_turn := clampf((progress - 0.24) / 0.45, 0.0, 1.0)
	var eased := airborne_turn * airborne_turn * (3.0 - 2.0 * airborne_turn)
	pet_root.rotation.y = return_start_yaw + return_angle * eased
	var rise := clampf((progress - 0.20) / 0.21, 0.0, 1.0)
	rise = rise * rise * (3.0 - 2.0 * rise)
	var fall := clampf((0.76 - progress) / 0.23, 0.0, 1.0)
	fall = fall * fall * (3.0 - 2.0 * fall)
	var airborne := rise * fall
	var crouch := sin(PI * clampf(progress / 0.24, 0.0, 1.0))
	var landing := sin(PI * clampf((progress - 0.76) / 0.20, 0.0, 1.0))
	pet_root.position.y = 0.29 * airborne - 0.035 * crouch - 0.012 * landing
	contact_shadow.scale = Vector3.ONE * (1.0 + 0.24 * airborne)
	_set_shadow_strength(1.0 - 0.42 * airborne)

func _set_shadow_strength(strength: float) -> void:
	var material := contact_shadow.material_override as ShaderMaterial
	if material != null:
		material.set_shader_parameter("strength", strength)

func _input(event: InputEvent) -> void:
	if not pointer_active:
		return
	if event is InputEventScreenTouch and not event.pressed:
		_pointer_up()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not event.pressed:
		_pointer_up()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			_pointer_down(event.position)
	elif event is InputEventScreenDrag:
		_pointer_move(event.position)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_pointer_down(event.position)
	elif event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_pointer_move(event.position)

func _pointer_down(point: Vector2) -> void:
	if show_settings or not _hit_pet(point):
		return
	if state.state == PetState.State.RECOVERING:
		state.send(PetState.Event.RECOVERED)
		pet_root.position = Vector3.ZERO
		contact_shadow.scale = Vector3.ONE
		_set_shadow_strength(1.0)
		if fox_animation != null and fox_animation.has_animation("Idle"):
			fox_animation.play("Idle", 0.12)
		tap_reaction = false
	pointer_active = true
	idle_elapsed = 0.0
	pointer_moved = false
	pointer_start = point
	pointer_now = point
	pointer_time = Time.get_ticks_msec() / 1000.0
	drag_start_yaw = pet_root.rotation.y
	state.send(PetState.Event.LOOK)
	if fox_animation != null and fox_animation.has_animation("Look"):
		fox_animation.play("Look", 0.15)
	hint_label.text = "It sees you."

func _pointer_move(point: Vector2) -> void:
	if not pointer_active:
		return
	pointer_now = point
	var movement := point - pointer_start
	if movement.length() > 12.0:
		pointer_moved = true
	if state.state == PetState.State.HELD:
		pet_root.position = Vector3(clampf(movement.x * 0.005, -1.25, 1.25),
			clampf(movement.y * -0.005 + 0.18, 0.0, 1.25), 0)
	elif pointer_moved:
		state.send(PetState.Event.BEGIN_ROTATE)
		pet_root.rotation.y = drag_start_yaw + movement.x * TAU / 300.0
		hint_label.text = "Around we go."

func _pointer_up() -> void:
	if not pointer_active:
		return
	var was_held: bool = state.state == PetState.State.HELD
	var was_rotating: bool = state.state == PetState.State.ROTATING
	if not pointer_moved and not was_held:
		_feedback(0, 760.0, 500.0, 0.13)
		tap_reaction = true
		if fox_animation != null:
			fox_animation.play("Nod" if tap_count % 2 == 0 else "Shake", 0.12)
			tap_count += 1
		if randf() < 0.35 and blink_phase < 0.0:
			blink_phase = 0.0
		idle_elapsed = 0.0
	else:
		tap_reaction = false
	pointer_active = false
	return_start_yaw = pet_root.rotation.y
	return_angle = wrapf(-return_start_yaw, -PI, PI)
	return_start_position = pet_root.position
	held_release = was_held
	auto_turn = was_rotating and absf(wrapf(return_start_yaw, -PI, PI)) > PI * 0.18
	return_elapsed = 0.0
	state.send(PetState.Event.RELEASE)
	if auto_turn and fox_animation != null and fox_animation.has_animation("TurnHop"):
		fox_animation.play("TurnHop", 0.0)
	if was_held:
		if fox_animation != null and fox_animation.has_animation("Idle"):
			fox_animation.play("Idle", 0.18)
		_feedback(2, 400.0, 220.0, 0.20)
	if auto_turn:
		_feedback(1, 470.0, 760.0, 0.14)
		hint_label.text = "It turns back to you."
	else:
		hint_label.text = "Safe again."

func _hit_pet(point: Vector2) -> bool:
	var center := scene_camera.unproject_position(Vector3(0, 0.8, 0))
	return point.distance_to(center) < 155.0

func _feedback(style: int, start_hz: float, end_hz: float, duration: float) -> void:
	_haptic(style)
	if not sound_enabled:
		return
	var playback := audio_player.get_stream_playback() as AudioStreamGeneratorPlayback
	if playback == null:
		return
	var count := mini(int(22050.0 * duration), playback.get_frames_available())
	var phase := 0.0
	for index in count:
		var progress := float(index) / float(count)
		phase += TAU * lerpf(start_hz, end_hz, progress) / 22050.0
		var envelope := pow(sin(PI * progress), 1.7)
		var sample := sin(phase) * envelope * 0.22
		playback.push_frame(Vector2(sample, sample))

func _haptic(style: int) -> void:
	if haptics_enabled and OS.has_feature("mobile"):
		Input.vibrate_handheld(20 + style * 18)

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and pointer_active:
		_pointer_up()
