extends SceneTree

const Scene = preload("res://scenes/forest01_rig_experiment.tscn")

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var lab = Scene.instantiate()
	root.add_child(lab)
	await process_frame
	assert(lab.legs.size() == 4 and lab.knees.size() == 4 and lab.ankles.size() == 4)
	assert(lab.head != null and lab.tail != null)
	lab.set_process(false)
	lab._update_hop(0.0)
	assert(lab.hop_height == 0.0)
	lab._update_hop(0.5)
	assert(lab.hop_height > 30.0)
	for name in lab.knees:
		var knee = lab.knees[name]
		assert(absf(knee.rotation) > 0.5)
		assert(absf(lab.ankles[name].rotation) > 0.1)
		var lengths: Vector2 = lab.leg_lengths[name]
		var root_angle: float = lab.legs[name].rotation
		var toe := Vector2(-sin(root_angle) * lengths.x - sin(root_angle + knee.rotation) * lengths.y,
			cos(root_angle) * lengths.x + cos(root_angle + knee.rotation) * lengths.y)
		assert(toe.distance_to(lab.TUCK_TARGETS[name]) < 1.0)
	lab._update_hop(1.0)
	assert(lab.hop_height == 0.0)
	for knee in lab.knees.values():
		assert(absf(knee.rotation) < 0.001)
	for ankle in lab.ankles.values():
		assert(absf(ankle.rotation) < 0.001)
	var previous_height := 0.0
	var previous_knees := {}
	for name in lab.knees:
		previous_knees[name] = lab.knees[name].rotation
	for frame in range(1, 61):
		lab._update_hop(float(frame) / 60.0)
		assert(absf(lab.hop_height - previous_height) < 8.0)
		previous_height = lab.hop_height
		for name in lab.knees:
			var angle: float = lab.knees[name].rotation
			assert(absf(angle - previous_knees[name]) < 0.25)
			previous_knees[name] = angle
	lab._restart_hop()
	assert(lab.hop_elapsed == 0.0)
	lab._start_head_action("nod")
	assert(lab.hop_height == 0.0 and lab.head_action == "nod")
	lab._update_head_action(0.25)
	assert(lab.head.position.y > lab.head_rest_position.y)
	assert(lab.head.rotation > 0.0)
	assert((lab.head_material.get_shader_parameter("closed_mix") as float) > 0.0)
	lab._update_head_action(0.5)
	assert(lab.head_action.is_empty() and lab.head.position == lab.head_rest_position)
	assert(lab.head_material.get_shader_parameter("closed_mix") == 0.0)
	lab.touch_start = Vector2(170, 330)
	lab._finish_touch(Vector2(220, 330))
	assert(lab.head_action == "shake")
	lab._update_head_action(0.15)
	assert(absf(lab.head.position.x - lab.head_rest_position.x) > 0.0)
	lab._restart_hop()
	assert(lab.head_action.is_empty() and lab.head.position == lab.head_rest_position)
	lab.touch_start = Vector2(170, 500)
	lab._finish_touch(Vector2(170, 500))
	assert(lab.groom_elapsed == 0.0)
	lab._update_groom(0.88)
	assert(lab.head.position.y > lab.head_rest_position.y + 15.0)
	assert((lab.head_material.get_shader_parameter("lick_mix") as float) > 0.9)
	assert((lab.head_material.get_shader_parameter("closed_mix") as float) > 0.4)
	lab._update_groom(2.0)
	assert(lab.groom_elapsed < 0.0)
	assert(lab.head.position == lab.head_rest_position)
	assert(lab.head_material.get_shader_parameter("lick_mix") == 0.0)
	lab.touch_start = Vector2(170, 500)
	lab._finish_touch(Vector2(170, 400))
	assert(lab.hop_elapsed == 0.0 and lab.groom_elapsed < 0.0)
	lab.blink_elapsed = lab.blink_interval
	lab._update_idle_blink(0.0)
	assert(lab.blink_remaining == lab.BLINK_DURATION)
	lab._update_idle_blink(0.08)
	assert((lab.head_material.get_shader_parameter("closed_mix") as float) > 0.0)
	lab._update_idle_blink(0.20)
	assert(lab.head_material.get_shader_parameter("closed_mix") == 0.0)
	lab._update_hop(1.0)
	var planted_paws := {}
	for name in lab.ankles:
		planted_paws[name] = lab.ankles[name].global_position
	lab._update_idle_pose(0.8)
	assert(lab.body.scale.y > 1.0)
	assert(lab.joint_cover.scale == lab.body.scale)
	assert(lab.head.position != lab.head_rest_position)
	assert(absf(lab.tail.rotation) > 0.01)
	for name in lab.ankles:
		assert(lab.ankles[name].global_position.distance_to(planted_paws[name]) < 0.001)
	lab.queue_free()
	await process_frame
	print("Forest01 rig experiment: segmented legs, continuous hop, and replay passed")
	quit()
