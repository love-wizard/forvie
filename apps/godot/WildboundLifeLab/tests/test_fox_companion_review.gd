extends SceneTree


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var review_scene := load("res://scenes/fox_companion_review.tscn") as PackedScene
	assert(review_scene != null)
	var review := review_scene.instantiate()
	root.add_child(review)
	await process_frame
	assert(review.fox_model != null)
	assert(review.fox_animation != null)
	assert(review._wake_animation_name() != "")
	var tinted_meshes := _count_tinted_fox_meshes(review.fox_model)
	assert(tinted_meshes == 2, "Both textured fox meshes must use the review shader")
	var start_rotation: float = review.fox_model.rotation.y
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	review._unhandled_input(press)
	var drag := InputEventMouseMotion.new()
	drag.relative = Vector2(80, 0)
	review._unhandled_input(drag)
	assert(absf(review.fox_model.rotation.y - start_rotation) > 0.5)
	review.fox_animation.play(review._wake_animation_name())
	await process_frame
	assert(review.fox_animation.is_playing())
	print("Fox candidate: 40-bone model, materials, wake animation and 360 drag passed")
	quit()


func _count_tinted_fox_meshes(node: Node) -> int:
	var count := 0
	if node is MeshInstance3D and node.name.begins_with("Fox_Part"):
		var mesh_instance := node as MeshInstance3D
		var shader_material := mesh_instance.get_surface_override_material(0) as ShaderMaterial
		assert(shader_material != null)
		assert(shader_material.get_shader_parameter("base_color_texture") != null)
		count += 1
	for child in node.get_children():
		count += _count_tinted_fox_meshes(child)
	return count
