extends Node2D

var motes: Array[Vector3] = []
var elapsed := 0.0

func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 81
	for index in 14:
		motes.append(Vector3(rng.randf_range(18, 372),
			rng.randf_range(180, 625), rng.randf_range(0.0, TAU)))

func _process(delta: float) -> void:
	elapsed += delta
	queue_redraw()

func _draw() -> void:
	for mote in motes:
		var phase := elapsed * 0.75 + mote.z
		var position := Vector2(mote.x + sin(phase) * 8.0,
			mote.y + cos(phase * 0.7) * 5.0)
		var strength := 0.35 + (sin(phase * 2.1) + 1.0) * 0.28
		draw_circle(position, 7.0, Color(0.96, 0.76, 0.38, strength * 0.07))
		draw_circle(position, 3.0, Color(1.0, 0.84, 0.48, strength * 0.16))
		draw_circle(position, 1.1, Color(1.0, 0.91, 0.66, strength * 0.78))
