extends SceneTree


func _initialize() -> void:
	call_deferred("_capture")


func _capture() -> void:
	var review := preload("res://scenes/fox_companion_review.tscn").instantiate()
	root.add_child(review)
	await process_frame
	for item in review.fox_model.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := item as MeshInstance3D
		if mesh_instance.name.begins_with("Fox_Part"):
			var aabb := mesh_instance.get_aabb()
			var lower := Vector3(INF, INF, INF)
			var upper := Vector3(-INF, -INF, -INF)
			for corner in 8:
				var point: Vector3 = mesh_instance.global_transform * aabb.get_endpoint(corner)
				lower = lower.min(point)
				upper = upper.max(point)
			print("Fox bounds: ", mesh_instance.name, " min=", lower, " max=", upper)
	await RenderingServer.frame_post_draw
	var output := OS.get_environment("WILDBOUND_CAPTURE_PATH")
	if output.is_empty():
		output = "user://fox-companion-review.png"
	var image := root.get_texture().get_image()
	var error := image.save_png(output)
	assert(error == OK)
	print("Fox review screenshot: ", output, " (", image.get_width(), "×", image.get_height(), ")")
	quit()
