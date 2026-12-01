extends RefCounted
class_name ForestReliefMesh

const COLUMNS := 72
const ROWS := 68

static func make_mesh(width: float, height: float) -> ArrayMesh:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	for row in ROWS + 1:
		var v := float(row) / float(ROWS)
		for column in COLUMNS + 1:
			var u := float(column) / float(COLUMNS)
			var x := (u - 0.5) * width
			var y := (0.5 - v) * height
			vertices.append(Vector3(x, y, _depth(u, v)))
			uvs.append(Vector2(u, v))
			var epsilon := 0.004
			var depth_x := (_depth(u + epsilon, v) - _depth(u - epsilon, v)) / (2.0 * epsilon * width)
			var depth_y := -(_depth(u, v + epsilon) - _depth(u, v - epsilon)) / (2.0 * epsilon * height)
			normals.append(Vector3(-depth_x, -depth_y, 1.0).normalized())
	for row in ROWS:
		for column in COLUMNS:
			var a := row * (COLUMNS + 1) + column
			var b := a + 1
			var c := a + COLUMNS + 1
			var d := c + 1
			indices.append_array(PackedInt32Array([a, c, b, b, c, d]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh

static func _depth(u: float, v: float) -> float:
	return 0.06 \
		+ 0.36 * _lobe(u, v, 0.31, 0.32, 0.18, 0.20) \
		+ 0.29 * _lobe(u, v, 0.43, 0.68, 0.27, 0.25) \
		+ 0.19 * _lobe(u, v, 0.79, 0.73, 0.21, 0.16) \
		+ 0.16 * _lobe(u, v, 0.12, 0.18, 0.09, 0.18) \
		+ 0.16 * _lobe(u, v, 0.43, 0.18, 0.10, 0.17) \
		+ 0.11 * _lobe(u, v, 0.27, 0.84, 0.14, 0.23) \
		+ 0.10 * _lobe(u, v, 0.58, 0.85, 0.13, 0.21)

static func _lobe(u: float, v: float, center_u: float, center_v: float,
		radius_u: float, radius_v: float) -> float:
	var dx := (u - center_u) / radius_u
	var dy := (v - center_v) / radius_v
	return exp(-0.5 * (dx * dx + dy * dy))
