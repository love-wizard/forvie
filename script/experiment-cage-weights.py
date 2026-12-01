"""Test continuous-surface skin weights without replacing Forest 01's visible mesh.

Run after build-forest01-rig.py. The output is an experiment, never the demo
asset, until its rendered leg and face deformations pass visual review.
"""

import bpy
import os
import sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

base = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(base / 'art/forest01/forest01-rig-review.blend'))
mesh = next(obj for obj in bpy.data.objects if obj.type == 'MESH')
arm = next(obj for obj in bpy.data.objects if obj.type == 'ARMATURE')

cage = bpy.data.objects.new('Temporary weight cage', mesh.data.copy())
bpy.context.collection.objects.link(cage)
cage.shape_key_clear()
cage.parent = None
cage.modifiers.clear()
cage.vertex_groups.clear()
bpy.ops.object.select_all(action='DESELECT')
cage.select_set(True)
bpy.context.view_layer.objects.active = cage
remesh = cage.modifiers.new('Continuous surface', 'REMESH')
remesh.mode = 'VOXEL'
remesh.voxel_size = float(os.environ.get('WILDBOUND_CAGE_VOXEL', '.025'))
remesh.use_smooth_shade = True
bpy.ops.object.modifier_apply(modifier=remesh.name)
print('CAGE_VERTICES', len(cage.data.vertices), flush=True)

def smooth(a, b, value):
    t = max(0.0, min(1.0, (value - a) / (b - a)))
    return t * t * (3 - 2 * t)

legs = {'FrontL': (.29, .12), 'FrontR': (.10, -.08),
        'HindL': (-.11, .06), 'HindR': (-.20, -.10)}
groups = {bone.name: cage.vertex_groups.new(name=bone.name)
          for bone in arm.data.bones if bone.name != 'Root'}
for vertex in cage.data.vertices:
    x, y, z = vertex.co
    weights = {
        'Head': smooth(.11, .28, x) * smooth(-.015, .13, z) * .96,
        'Tail': (1 - smooth(-.31, -.12, x)) * (1 - smooth(.07, .20, z)) * .96,
    }
    for label, (lx, sy) in legs.items():
        spatial = ((1 - smooth(.055, .15, abs(x-lx)))
                   * (1 - smooth(.035, .13, abs(y-sy)))
                   * (1 - smooth(-.19, .035, z)))
        weights[f'{label}Upper'] = spatial * smooth(-.34, -.16, z)
        paw = 1 - smooth(-.34, -.27, z)
        weights[f'{label}Lower'] = spatial * (1 - smooth(-.34, -.16, z)) * (1 - paw)
        weights[f'{label}Paw'] = spatial * paw
    total = sum(weights.values())
    if total > .98:
        weights = {name: weight * .98 / total for name, weight in weights.items()}
        total = .98
    weights['Body'] = 1 - total
    top_four = sorted(weights.items(), key=lambda item: item[1], reverse=True)[:4]
    for name, weight in top_four:
        if weight > .005:
            groups[name].add([vertex.index], weight, 'REPLACE')

if os.environ.get('WILDBOUND_CAGE_COLOR') == '1' and (os.environ.get('WILDBOUND_CAGE_ONLY') == '1' or os.environ.get('WILDBOUND_HYBRID_LEGS') == '1'):
        source_uv = mesh.data.uv_layers.active.data
        image = bpy.data.images['Image_0']
        width, height = image.size
        pixels = image.pixels[:]
        tree = BVHTree.FromObject(mesh, bpy.context.evaluated_depsgraph_get())
        colors = cage.data.color_attributes.new(name='Projected fur colour', type='BYTE_COLOR', domain='CORNER')
        vertex_colors = []
        for vertex in cage.data.vertices:
            point, _normal, polygon_index, _distance = tree.find_nearest(vertex.co)
            if polygon_index is None:
                vertex_colors.append((.52, .26, .12, 1))
                continue
            polygon = mesh.data.polygons[polygon_index]
            loops = list(polygon.loop_indices)[:3]
            points = [mesh.data.vertices[mesh.data.loops[index].vertex_index].co for index in loops]
            u = points[1] - points[0]
            v = points[2] - points[0]
            w = point - points[0]
            dot_uu, dot_uv, dot_vv = u.dot(u), u.dot(v), v.dot(v)
            dot_wu, dot_wv = w.dot(u), w.dot(v)
            denominator = dot_uu * dot_vv - dot_uv * dot_uv
            if abs(denominator) < 1e-12:
                weights = (1.0, 0.0, 0.0)
            else:
                b = (dot_vv * dot_wu - dot_uv * dot_wv) / denominator
                c = (dot_uu * dot_wv - dot_uv * dot_wu) / denominator
                weights = (1 - b - c, b, c)
            uv = sum((source_uv[index].uv * weight for index, weight in zip(loops, weights)), Vector((0, 0)))
            pixel_index = 4 * ((int(uv.y * height) % height) * width + (int(uv.x * width) % width))
            vertex_colors.append(tuple(pixels[pixel_index + channel] for channel in range(3)) + (1,))
        for loop in cage.data.loops:
            colors.data[loop.index].color = vertex_colors[loop.vertex_index]
        print('CAGE_COLOR_SAMPLES', len(vertex_colors), 'IMAGE', width, height, flush=True)

if os.environ.get('WILDBOUND_HYBRID_LEGS') == '1':
    # Keep the source face, ears, torso and tail. Replace only the four leg
    # shafts with one continuous, skinned surface; overlap hides the cuts.
    def leg_zone(x, y, z, padding):
        return (-.37 - padding <= z <= -.08 + padding and
                any(abs(x - lx) < .075 + padding and abs(y - sy) < .065 + padding
                    for lx, sy in legs.values()))

    def trim_faces(obj, predicate):
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='DESELECT')
        bpy.ops.object.mode_set(mode='OBJECT')
        for face in obj.data.polygons:
            center = face.center
            face.select = predicate(center.x, center.y, center.z)
        selected = sum(face.select for face in obj.data.polygons)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.delete(type='FACE')
        bpy.ops.object.mode_set(mode='OBJECT')
        return selected

    # A broad cage shoulder overlaps the original fur; tiny original shards
    # inside the leg shaft must go or they create visible spikes when bent.
    original_cut = trim_faces(mesh, lambda x, y, z: leg_zone(x, y, z, 0))
    cage_cut = trim_faces(cage, lambda x, y, z: not leg_zone(x, y, z, .025))
    print('HYBRID_FACE_CUTS', original_cut, cage_cut,
          'REMAINING', len(mesh.data.polygons), len(cage.data.polygons), flush=True)
    cage.name = 'Continuous bending legs'
    cage.parent = arm
    skin = cage.modifiers.new('Quadruped skeleton', 'ARMATURE')
    skin.object = arm
    cage.data.materials.clear()
    material = bpy.data.materials.new('Projected fur colour')
    material.use_nodes = True
    color_node = material.node_tree.nodes.new('ShaderNodeVertexColor')
    color_node.layer_name = 'Projected fur colour'
    material.node_tree.links.new(color_node.outputs['Color'], material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    cage.data.materials.append(material)
    output = Path(os.environ.get('WILDBOUND_CAGE_OUTPUT', '/tmp/forest01-hybrid-legs.glb'))
    bpy.context.scene.frame_set(1)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB',
                              export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_apply=False)
    print('HYBRID_OUTPUT', output, flush=True)
    sys.exit(0)

if os.environ.get('WILDBOUND_CAGE_ONLY') == '1':
    bpy.data.objects.remove(mesh, do_unlink=True)
    cage.name = 'Continuous fox topology preview'
    cage.parent = arm
    skin = cage.modifiers.new('Quadruped skeleton', 'ARMATURE')
    skin.object = arm
    cage.data.materials.clear()
    material = bpy.data.materials.new('Topology review colour' if os.environ.get('WILDBOUND_CAGE_COLOR') == '1' else 'Topology review clay')
    material.diffuse_color = (.52, .26, .12, 1)
    material.use_nodes = True
    material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.52, .26, .12, 1)
    if os.environ.get('WILDBOUND_CAGE_COLOR') == '1':
        color_node = material.node_tree.nodes.new('ShaderNodeVertexColor')
        color_node.layer_name = 'Projected fur colour'
        material.node_tree.links.new(color_node.outputs['Color'], material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    cage.data.materials.append(material)
    output = Path(os.environ.get('WILDBOUND_CAGE_OUTPUT', '/tmp/forest01-topology-preview.glb'))
    bpy.context.scene.frame_set(1)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB',
                              export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_apply=False)
    print('CAGE_TOPOLOGY_OUTPUT', output, flush=True)
    sys.exit(0)

mesh.vertex_groups.clear()
for name in groups:
    mesh.vertex_groups.new(name=name)
for modifier in list(mesh.modifiers):
    mesh.modifiers.remove(modifier)
bpy.ops.object.select_all(action='DESELECT')
mesh.select_set(True)
bpy.context.view_layer.objects.active = mesh
transfer = mesh.modifiers.new('Transfer cage skin weights', 'DATA_TRANSFER')
transfer.object = cage
transfer.use_vert_data = True
transfer.data_types_verts = {'VGROUP_WEIGHTS'}
transfer.vert_mapping = 'POLYINTERP_NEAREST'
transfer.layers_vgroup_select_src = 'ALL'
transfer.layers_vgroup_select_dst = 'NAME'
bpy.ops.object.modifier_apply(modifier=transfer.name)
modifier = mesh.modifiers.new('Quadruped skeleton', 'ARMATURE')
modifier.object = arm

assert all(mesh.vertex_groups.get(name) is not None for name in groups)
for name in groups:
    count = sum(any(group.group == mesh.vertex_groups[name].index and group.weight > .4
                    for group in vertex.groups) for vertex in mesh.data.vertices)
    print('CAGE_WEIGHT', name, count, flush=True)

bpy.data.objects.remove(cage, do_unlink=True)
output = Path(os.environ.get('WILDBOUND_CAGE_OUTPUT',
                             base / 'art/forest01/forest01-cage-weights-experiment.glb'))
bpy.context.scene.frame_set(1)
bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB',
                          export_animations=True, export_animation_mode='NLA_TRACKS',
                          export_apply=False)
print('CAGE_OUTPUT', output, flush=True)
