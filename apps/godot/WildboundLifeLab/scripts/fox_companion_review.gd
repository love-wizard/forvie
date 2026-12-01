extends Node3D

const MODEL_PATH := "res://assets/models/fox-forest-study.glb"
const MOSS_SHADER := preload("res://shaders/fox_moss_review.gdshader")

var fox_model: Node3D
var fox_animation: AnimationPlayer
var dragging := false


func _ready() -> void:
	_build_stage()
	var model_scene := load(MODEL_PATH) as PackedScene
	assert(model_scene != null, "Fox candidate GLB did not import")
	fox_model = model_scene.instantiate() as Node3D
	add_child(fox_model)
	fox_model.scale = Vector3.ONE * 2.2
	fox_model.position.y = -0.14
	_apply_moss_material(fox_model)
	fox_animation = fox_model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	assert(fox_animation != null, "Fox candidate has no AnimationPlayer")
	var wake_name := _wake_animation_name()
	assert(wake_name != "", "Fox candidate has no wake animation")
	fox_animation.play(wake_name)
	fox_animation.seek(250.0 / 24.0, true)
	fox_animation.pause()


func _build_stage() -> void:
	var camera := Camera3D.new()
	camera.name = "ReviewCamera"
	camera.position = Vector3(0.0, 1.2, 4.6)
	camera.fov = 48.0
	add_child(camera)
	camera.look_at(Vector3(0.0, 0.48, 0.0))
	var sunlight := DirectionalLight3D.new()
	sunlight.name = "Sunlight"
	sunlight.light_energy = 1.2
	sunlight.rotation_degrees = Vector3(-45.0, -30.0, 0.0)
	sunlight.shadow_enabled = true
	add_child(sunlight)
	var fill := OmniLight3D.new()
	fill.name = "SoftFill"
	fill.position = Vector3(-1.2, 1.5, 1.0)
	fill.light_energy = 0.45
	fill.omni_range = 6.0
	add_child(fill)
	var ground := MeshInstance3D.new()
	ground.name = "Ground"
	var plane := PlaneMesh.new()
	plane.size = Vector2(8.0, 8.0)
	ground.mesh = plane
	var earth := StandardMaterial3D.new()
	earth.albedo_color = Color(0.12, 0.16, 0.11)
	earth.roughness = 0.96
	ground.material_override = earth
	add_child(ground)
	var environment := WorldEnvironment.new()
	var settings := Environment.new()
	settings.background_mode = Environment.BG_COLOR
	settings.background_color = Color(0.15, 0.20, 0.18)
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	settings.ambient_light_color = Color(0.68, 0.72, 0.64)
	settings.ambient_light_energy = 0.42
	environment.environment = settings
	add_child(environment)
	var overlay := CanvasLayer.new()
	add_child(overlay)
	var label := Label.new()
	label.text = "拖动旋转  ·  空格播放醒来动作"
	label.position = Vector2(20, 30)
	label.add_theme_color_override("font_color", Color(0.96, 0.93, 0.83))
	overlay.add_child(label)


func _apply_moss_material(node: Node) -> void:
	if node is MeshInstance3D and node.name.begins_with("Fox_Part"):
		var mesh_instance := node as MeshInstance3D
		for surface_index in mesh_instance.mesh.get_surface_count():
			var source := mesh_instance.get_active_material(surface_index) as BaseMaterial3D
			assert(source != null and source.albedo_texture != null, "Fox base color texture missing")
			var material := ShaderMaterial.new()
			material.shader = MOSS_SHADER
			material.set_shader_parameter("base_color_texture", source.albedo_texture)
			material.set_shader_parameter("normal_texture", source.normal_texture)
			mesh_instance.set_surface_override_material(surface_index, material)
	for child in node.get_children():
		_apply_moss_material(child)


func _wake_animation_name() -> String:
	for name in fox_animation.get_animation_list():
		if "Waking Up" in name:
			return name
	return ""


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		dragging = event.pressed
	if event is InputEventMouseMotion and dragging:
		fox_model.rotation.y += event.relative.x * 0.012
	if event is InputEventScreenDrag:
		fox_model.rotation.y += event.relative.x * 0.012
	if event is InputEventKey and event.pressed and event.keycode == KEY_SPACE:
		fox_animation.play(_wake_animation_name())
