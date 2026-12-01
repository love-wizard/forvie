"""Fit a four-influence review rig to its original multi-bone deformation.

Usage: blender -b --python script/fit-four-influence-pet-skin.py -- SOURCE.blend TARGET.blend REPORT.json
Select four original bones per vertex and solve their weights against sampled
poses rather than simply renormalizing truncated weights.
"""

import json
import sys
from itertools import combinations
from pathlib import Path

import bpy
import numpy as np


source, target, report_path = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
armature = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
body = next(obj for obj in bpy.data.objects if obj.type == "MESH" and any(
    modifier.type == "ARMATURE" and modifier.object == armature for modifier in obj.modifiers
))
sample_frames = sorted(set((scene.frame_start, scene.frame_end, 5, 8, 11, 16, 20, 24, 27, 30)))
sample_frames = [frame for frame in sample_frames if scene.frame_start <= frame <= scene.frame_end]
all_frames = range(scene.frame_start, scene.frame_end + 1)


def evaluated_points(frame):
    scene.frame_set(frame)
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    return points


before = {frame: evaluated_points(frame) for frame in all_frames}
bone_matrices = {}
for frame in sample_frames:
    scene.frame_set(frame)
    bone_matrices[frame] = {
        name: armature.matrix_world @ pose.matrix @
        armature.data.bones[name].matrix_local.inverted() @ armature.matrix_world.inverted()
        for name, pose in armature.pose.bones.items()
    }

changed = 0
fit_errors = []
for vertex in body.data.vertices:
    influences = sorted(((item.group, item.weight) for item in vertex.groups
                         if item.weight > 0 and
                         body.vertex_groups[item.group].name in armature.pose.bones),
                        key=lambda item: -item[1])
    if len(influences) <= 4:
        continue
    changed += 1
    base = body.matrix_world @ vertex.co
    columns = []
    for group, _ in influences:
        bone = body.vertex_groups[group].name
        columns.append(np.array([
            tuple(bone_matrices[frame][bone] @ base)
            for frame in sample_frames
        ], dtype=np.float64).reshape(-1))
    desired = np.array([
        tuple(before[frame][vertex.index]) for frame in sample_frames
    ], dtype=np.float64).reshape(-1)
    def fit(selected):
        best_error = float("inf")
        best_weights = None
        # Enumerating positive active sets avoids the large errors caused by
        # clipping a negative unconstrained coefficient afterward.
        for size in range(1, len(selected) + 1):
            for active in combinations(selected, size):
                reference = columns[active[-1]]
                if size == 1:
                    active_weights = np.array([1.0])
                else:
                    matrix = np.stack([columns[index] - reference
                                       for index in active[:-1]], axis=1)
                    solved, *_ = np.linalg.lstsq(matrix, desired - reference, rcond=None)
                    active_weights = np.concatenate((solved, [1.0 - solved.sum()]))
                if np.any(active_weights < -1e-8):
                    continue
                trial = np.zeros(len(influences))
                trial[list(active)] = np.maximum(active_weights, 0.0)
                trial /= trial.sum()
                prediction = sum(column * weight for column, weight in zip(columns, trial))
                error = float(np.linalg.norm(prediction - desired))
                if error < best_error:
                    best_error, best_weights = error, trial
        return best_error, best_weights

    selected = []
    best_error = float("inf")
    weights = None
    for _ in range(4):
        candidates = (fit(selected + [candidate]) + (candidate,)
                      for candidate in range(len(influences)) if candidate not in selected)
        best_error, weights, candidate = min(candidates, key=lambda item: item[0])
        selected.append(candidate)
    # A local exchange corrects early greedy choices without searching every
    # combination of the up-to-twelve source influences.
    for _ in range(2):
        best_exchange = None
        for old in selected:
            for new in range(len(influences)):
                if new in selected:
                    continue
                trial = [new if index == old else index for index in selected]
                error, trial_weights = fit(trial)
                if error < best_error - 1e-9:
                    best_exchange = (error, trial_weights, old, new)
                    best_error = error
        if best_exchange is None:
            break
        best_error, weights, old, new = best_exchange
        selected[selected.index(old)] = new

    assert weights is not None
    predicted = sum(column * weight for column, weight in zip(columns, weights))
    fit_errors.append(float(np.linalg.norm(predicted - desired)))
    for (group, _), weight in zip(influences, weights):
        if weight <= 1e-10:
            body.vertex_groups[group].remove([vertex.index])
        else:
            body.vertex_groups[group].add([vertex.index], float(weight), "REPLACE")

worst = {"frame": None, "vertex": None, "delta_m": 0.0}
frame_max = {}
max_output_influences = max(sum(item.weight > 1e-10 for item in vertex.groups)
                            for vertex in body.data.vertices)
assert max_output_influences <= 4
for frame in all_frames:
    after = evaluated_points(frame)
    maximum = 0.0
    for index, (original, fitted) in enumerate(zip(before[frame], after)):
        delta = (original - fitted).length
        if delta > worst["delta_m"]:
            worst = {"frame": frame, "vertex": index, "delta_m": delta}
        maximum = max(maximum, delta)
    frame_max[str(frame)] = maximum

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
report = {
    "source": str(source), "target": str(target),
    "sample_frames": sample_frames,
    "changed_vertices": changed,
    "max_output_influences": max_output_influences,
    "max_fit_residual": max(fit_errors),
    "max_mesh_delta_m": worst,
    "frame_max_delta_m": frame_max,
    "status": "diagnostic_candidate_only",
}
report_path.write_text(json.dumps(report, indent=2) + "\n")
print("FIT_FOUR_INFLUENCES " + json.dumps({
    "changed_vertices": changed,
    "max_mesh_delta_m": worst,
    "report": str(report_path),
}))
