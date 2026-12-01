import bpy, math, os
from pathlib import Path
from mathutils import Quaternion, Vector

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'apps/godot/WildboundLifeLab/assets/models/forest01-pixal3d-demo.glb'
BLEND = BASE / 'art/forest01/forest01-rig-review.blend'
GLB = BASE / 'apps/godot/WildboundLifeLab/assets/models/forest01-pixal3d-rigged.glb'
SOURCE = Path(os.environ.get('WILDBOUND_RIG_SOURCE', SOURCE))
BLEND = Path(os.environ.get('WILDBOUND_RIG_BLEND', BLEND))
GLB = Path(os.environ.get('WILDBOUND_RIG_GLB', GLB))

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
mesh = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
mesh.name = 'Forest 01 fox mesh'
for material in mesh.data.materials:
    if material is None or not material.use_nodes:
        continue
    shader = next((node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED'), None)
    if shader is None:
        continue
    for socket_name in ('Metallic', 'Roughness'):
        for link in list(shader.inputs[socket_name].links):
            material.node_tree.links.remove(link)
    shader.inputs['Metallic'].default_value = 0.0
    shader.inputs['Roughness'].default_value = 0.85
arm_data = bpy.data.armatures.new('Forest 01 skeleton')
arm = bpy.data.objects.new('Forest 01 skeleton', arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')

def bone(name, head, tail, parent=None):
    b = arm_data.edit_bones.new(name)
    b.head, b.tail = head, tail
    if parent:
        b.parent = arm_data.edit_bones[parent]
    return b
bone('Root', (0,0,-.22), (0,0,.02))
bone('Body', (-.12,-.05,.01), (.16,.07,.04), 'Root')
bone('Head', (.18,.09,.08), (.32,.15,.25), 'Root')
bone('Tail', (-.17,-.06,.02), (-.39,-.14,-.16), 'Root')
legs = {
    'FrontL': (.29, .12),
    'FrontR': (.10, -.08),
    'HindL': (-.11, .06),
    'HindR': (-.20, -.10),
}
for label, (x, y) in legs.items():
    bone(f'{label}Upper', (x,y,-.025), (x,y,-.205), 'Root')
    bone(f'{label}Lower', (x,y,-.205), (x,y,-.355), f'{label}Upper')
    bone(f'{label}Paw', (x,y,-.34), (x+.075,y,-.35), f'{label}Lower')
bpy.ops.object.mode_set(mode='OBJECT')

groups = {b.name: mesh.vertex_groups.new(name=b.name) for b in arm_data.bones if b.name != 'Root'}
strong_count = {name: 0 for name in groups}
strong_x = {name: 0.0 for name in groups}
vertex_count = len(mesh.data.vertices)
component_parent = list(range(vertex_count))
component_size = [1] * vertex_count
def find_component(index):
    while component_parent[index] != index:
        component_parent[index] = component_parent[component_parent[index]]
        index = component_parent[index]
    return index
for polygon in mesh.data.polygons:
    indices = polygon.vertices
    root = find_component(indices[0])
    for index in indices[1:]:
        other = find_component(index)
        if root != other:
            if component_size[root] < component_size[other]:
                root, other = other, root
            component_parent[other] = root
            component_size[root] += component_size[other]
component_center = {}
small_component_vertices = {}
for vert in mesh.data.vertices:
    root = find_component(vert.index)
    if component_size[root] <= 128:
        if root not in component_center:
            component_center[root] = Vector((0, 0, 0))
            small_component_vertices[root] = []
        component_center[root] += vert.co
        small_component_vertices[root].append(vert.index)
for root, center in component_center.items():
    component_center[root] = center / component_size[root]

# The image reconstruction made the dark eye details as separate mesh islands.
# Keep their original material and close them with a small morph rather than
# placing opaque eyelid cards over the face.
eye_candidates = {root for root, center in component_center.items()
                  if .26 < center.x < .35 and .195 < center.y < .245 and .19 < center.z < .24}
candidate_uvs = {}
uv_layer = mesh.data.uv_layers.active.data
for polygon in mesh.data.polygons:
    for loop_index in polygon.loop_indices:
        root = find_component(mesh.data.loops[loop_index].vertex_index)
        if root in eye_candidates and root not in candidate_uvs:
            candidate_uvs[root] = uv_layer[loop_index].uv.copy()
albedo = bpy.data.images['Image_0']
image_width, image_height = albedo.size
albedo_pixels = albedo.pixels[:]
mesh.shape_key_add(name='Basis')
blink_key = mesh.shape_key_add(name='Blink')
eye_vertices = {'left': set(), 'right': set()}
for root, uv in candidate_uvs.items():
    pixel_x = int(uv.x * image_width) % image_width
    pixel_y = int(uv.y * image_height) % image_height
    pixel_index = 4 * (pixel_y * image_width + pixel_x)
    luminance = sum(albedo_pixels[pixel_index + channel] for channel in range(3)) / 3
    if luminance >= .16:
        continue
    center = component_center[root]
    side = 'left' if center.x < .305 else 'right'
    eye_vertices[side].update(small_component_vertices[root])

# Most of the actual eye colour is baked into the connected facial mesh, not
# those dark detached islands. Include its dark UV samples as well.
for polygon in mesh.data.polygons:
    cx, cy, cz = polygon.center
    if not (.265 < cx < .35 and .195 < cy < .245 and .19 < cz < .24):
        continue
    for loop_index in polygon.loop_indices:
        uv = uv_layer[loop_index].uv
        pixel_x = int(uv.x * image_width) % image_width
        pixel_y = int(uv.y * image_height) % image_height
        pixel_index = 4 * (pixel_y * image_width + pixel_x)
        luminance = sum(albedo_pixels[pixel_index + channel] for channel in range(3)) / 3
        if luminance < .08:
            vertex_index = mesh.data.loops[loop_index].vertex_index
            eye_vertices['left' if cx < .305 else 'right'].add(vertex_index)
assert all(len(indices) > 100 for indices in eye_vertices.values()), f'Blink morph missed an eye: {eye_vertices}'
for side, indices in eye_vertices.items():
    coords = [mesh.data.vertices[index].co for index in indices]
    print('EYE_BOUNDS', side, [(min(co[axis] for co in coords), max(co[axis] for co in coords)) for axis in range(3)], flush=True)
for indices in eye_vertices.values():
    eye_center_z = sum(mesh.data.vertices[index].co.z for index in indices) / len(indices)
    for index in indices:
        original = mesh.data.vertices[index].co
        if os.environ.get('WILDBOUND_DEBUG_EYE_VERTICES') == '1':
            blink_key.data[index].co.z = original.z + .12
        else:
            blink_key.data[index].co.z = eye_center_z + (original.z - eye_center_z) * .05 - .002
blink_key.value = 0.0
print('BLINK_EYE_VERTICES', {side: len(indices) for side, indices in eye_vertices.items()}, flush=True)
def smooth(a,b,x):
    t = max(0.0,min(1.0,(x-a)/(b-a)))
    return t*t*(3-2*t)


for vert in mesh.data.vertices:
    center = component_center.get(find_component(vert.index))
    x,y,z = center if center is not None else vert.co
    weights = {}
    weights['Head'] = smooth(.11,.28,x)*smooth(-.015,.13,z)*.96
    weights['Tail'] = (1-smooth(-.31,-.12,x))*(1-smooth(.07,.20,z))*.96
    for label, (lx, sy) in legs.items():
        spatial = (1-smooth(.055,.15,abs(x-lx))) * (1-smooth(.035,.13,abs(y-sy))) * (1-smooth(-.19,.035,z))
        weights[f'{label}Upper'] = spatial * smooth(-.34,-.16,z)
        paw = 1-smooth(-.34,-.27,z)
        weights[f'{label}Lower'] = spatial * (1-smooth(-.34,-.16,z)) * (1-paw)
        weights[f'{label}Paw'] = spatial * paw
    total = sum(weights.values())
    if total > .98:
        weights = {k:v*.98/total for k,v in weights.items()}
        total = .98
    weights['Body'] = 1-total
    top_four = sorted(weights.items(), key=lambda item: item[1], reverse=True)[:4]
    top_total = sum(value for _, value in top_four)
    for name,value in top_four:
        if value > .005:
            groups[name].add([vert.index], value / top_total, 'REPLACE')
            if value / top_total > .4:
                strong_count[name] += 1
                strong_x[name] += x
assert strong_count['Head'] > .08 * vertex_count and strong_x['Head'] / strong_count['Head'] > .18
assert strong_count['Tail'] > .08 * vertex_count and strong_x['Tail'] / strong_count['Tail'] < -.18
assert all(strong_count[name] > .003 * vertex_count for name in groups if name.endswith('Upper'))
assert all(strong_count[name] > .002 * vertex_count for name in groups if name.endswith('Lower'))
assert all(strong_count[name] > .01 * vertex_count for name in groups if name.endswith('Paw'))
mesh.parent = arm
modifier = mesh.modifiers.new('Quadruped skeleton', 'ARMATURE')
modifier.object = arm

if os.environ.get('WILDBOUND_EYELID_EXPERIMENT') == '1':
    lid_vertices = []
    lid_faces = []
    closed_z = []
    for indices in eye_vertices.values():
        coords = [mesh.data.vertices[index].co for index in indices]
        x_min = min(co.x for co in coords) - .003
        x_max = max(co.x for co in coords) + .003
        z_min = min(co.z for co in coords) - .002
        z_max = max(co.z for co in coords) + .002
        y_front = max(co.y for co in coords) + .003
        start = len(lid_vertices)
        for row in range(5):
            for col in range(9):
                u = col / 8
                x = x_min + (x_max - x_min) * u
                y = y_front - .003 * (2 * u - 1) ** 2
                lid_vertices.append((x, y, z_max + .003 - row * .002))
                closed_z.append(z_max + .003 - (z_max - z_min + .006) * row / 4)
        for row in range(4):
            for col in range(8):
                a = start + row * 9 + col
                lid_faces.extend([(a, a+1, a+10), (a, a+10, a+9)])
    lid_data = bpy.data.meshes.new('Forest 01 eyelid surfaces')
    lid_data.from_pydata(lid_vertices, [], lid_faces)
    lid_data.update()
    lids = bpy.data.objects.new('Forest 01 eyelids', lid_data)
    bpy.context.collection.objects.link(lids)
    lids.shape_key_add(name='Basis')
    lid_blink = lids.shape_key_add(name='Blink')
    for index, z in enumerate(closed_z):
        lid_blink.data[index].co.z = z
    lid_blink.value = 0.0
    lid_group = lids.vertex_groups.new(name='Head')
    lid_group.add(list(range(len(lid_vertices))), 1.0, 'REPLACE')
    lids.parent = arm
    lid_skin = lids.modifiers.new('Eyelid skin', 'ARMATURE')
    lid_skin.object = arm
    lid_material = bpy.data.materials.new('Warm eyelid fur')
    lid_material.diffuse_color = (.56, .30, .14, 1)
    lid_material.use_nodes = True
    lid_shader = lid_material.node_tree.nodes.get('Principled BSDF')
    lid_shader.inputs['Base Color'].default_value = (.56, .30, .14, 1)
    lid_shader.inputs['Roughness'].default_value = .9
    lid_data.materials.append(lid_material)

def set_pose(frame, root_z=0, head=0, tail=0, front=0, hind=0, front_lower=0, hind_lower=0, head_roll=0, head_yaw=0, front_split=0, front_lower_split=0, hind_split=0):
    bpy.context.scene.frame_set(frame)
    root = arm.pose.bones['Root']
    # The Root bone points along world Z, which is its local Y axis.
    root.location.y = root_z
    root.keyframe_insert(data_path='location', frame=frame)
    for name,angle in [('Head',head),('Tail',tail),('FrontLUpper',front+front_split),('FrontRUpper',front-front_split),('FrontLLower',front_lower+front_lower_split),('FrontRLower',front_lower-front_lower_split),('HindLUpper',hind+hind_split),('HindRUpper',hind-hind_split),('HindLLower',hind_lower),('HindRLower',hind_lower)]:
        p = arm.pose.bones[name]
        p.rotation_mode = 'QUATERNION'
        rest_rotation = arm_data.bones[name].matrix_local.to_quaternion()
        world_axis = Vector((0,0,1)) if name == 'Tail' else (Vector((1,0,0)) if name == 'Head' else Vector((0,1,0)))
        local_axis = rest_rotation.inverted() @ world_axis
        rotation = Quaternion(local_axis, angle)
        if name == 'Head':
            roll_axis = rest_rotation.inverted() @ Vector((0,1,0))
            yaw_axis = rest_rotation.inverted() @ Vector((0,0,1))
            rotation = rotation @ Quaternion(yaw_axis, head_yaw) @ Quaternion(roll_axis, head_roll)
        p.rotation_quaternion = rotation
        p.keyframe_insert(data_path='rotation_quaternion', frame=frame)
    for label, angle in [
        ('FrontL', front+front_split+front_lower+front_lower_split),
        ('FrontR', front-front_split+front_lower-front_lower_split),
        ('HindL', hind+hind_split+hind_lower),
        ('HindR', hind-hind_split+hind_lower),
    ]:
        p = arm.pose.bones[f'{label}Paw']
        p.rotation_mode = 'QUATERNION'
        rest_rotation = arm_data.bones[p.name].matrix_local.to_quaternion()
        p.rotation_quaternion = Quaternion(rest_rotation.inverted() @ Vector((0,1,0)), -angle)
        p.keyframe_insert(data_path='rotation_quaternion', frame=frame)

bpy.context.scene.render.fps = 24
for frame, vals in [
    (1, dict()),
    (18, dict(root_z=.007, head=.035, tail=.12, head_roll=.018)),
    (36, dict(head=.015, tail=.02)),
    (54, dict(root_z=.006, head=-.025, tail=-.11, head_roll=-.016)),
    (72, dict()),
]:
    set_pose(frame, **vals)
action = arm.animation_data.action
action.name = 'Idle'
action.use_frame_range = True
action.frame_start = 1
action.frame_end = 72
arm.animation_data.action = None
for frame, vals in [
    (1, dict()),
    (5, dict(root_z=-.018, head=.08, tail=-.09, front=.20, hind=-.20, front_lower=-.22, hind_lower=.24, head_roll=.03)),
    (9, dict(root_z=.025, head=.13, tail=.12, front=-.32, hind=.34, front_lower=.56, hind_lower=-.56, head_roll=.05, front_split=.05, hind_split=-.04)),
    (14, dict(root_z=.035, head=.05, tail=.15, front=-.42, hind=.42, front_lower=.72, hind_lower=-.70, head_roll=.03, front_split=.07, hind_split=-.06)),
    (18, dict(root_z=-.01, head=-.04, tail=-.08, front=.16, hind=-.14, front_lower=-.13, hind_lower=.13, front_split=.03, hind_split=-.03)),
    (24, dict()),
]:
    set_pose(frame, **vals)
action = arm.animation_data.action
action.name = 'TurnHop'
action.use_frame_range = True
action.frame_start = 1
action.frame_end = 24
arm.animation_data.action = None

for frame, vals in [
    (1, dict()),
    (5, dict(head=-.16, head_roll=.02)),
    (10, dict(head=.20, head_roll=-.015)),
    (15, dict(head=-.10, head_roll=.01)),
    (21, dict()),
]:
    set_pose(frame, **vals)
action = arm.animation_data.action
action.name = 'Nod'
action.use_frame_range = True
action.frame_start = 1
action.frame_end = 21
arm.animation_data.action = None

for frame, vals in [
    (1, dict()),
    (5, dict(head_yaw=.36, head_roll=.045, tail=-.04)),
    (10, dict(head_yaw=-.40, head_roll=-.05, tail=.06)),
    (15, dict(head_yaw=.32, head_roll=.03, tail=-.03)),
    (21, dict()),
]:
    set_pose(frame, **vals)
action = arm.animation_data.action
action.name = 'Shake'
action.use_frame_range = True
action.frame_start = 1
action.frame_end = 21
arm.animation_data.action = None

for frame, vals in [
    (1, dict()),
    (8, dict(head=-.20, head_yaw=.35, head_roll=-.03, tail=.07)),
    (16, dict(head=-.36, head_yaw=.58, head_roll=-.05, tail=.10)),
    (22, dict(head=-.32, head_yaw=.55, head_roll=-.04, tail=.08)),
    (30, dict(head=-.38, head_yaw=.58, head_roll=-.05, tail=.12)),
    (40, dict()),
]:
    set_pose(frame, **vals)
action = arm.animation_data.action
action.name = 'Groom'
action.use_frame_range = True
action.frame_start = 1
action.frame_end = 40
arm.animation_data.action = None

for frame, vals in [
    (1, dict()),
    (8, dict(root_z=.006, head=.15, tail=.12, head_roll=.06)),
    (18, dict(root_z=.008, head=.12, tail=-.05, head_roll=.04)),
    (24, dict(root_z=.005, head=.09, tail=.04, head_roll=.03)),
]:
    set_pose(frame, **vals)
action = arm.animation_data.action
action.name = 'Look'
action.use_frame_range = True
action.frame_start = 1
action.frame_end = 24
arm.animation_data.action = None

for frame, vals in [
    (1, dict()),
    (8, dict(head=-.05, tail=-.13, front=.08, hind=-.06, front_lower=-.05, hind_lower=.04)),
    (24, dict(head=-.04, tail=-.18, front=.10, hind=-.08, front_lower=-.06, hind_lower=.05)),
]:
    set_pose(frame, **vals)
action = arm.animation_data.action
action.name = 'Held'
action.use_frame_range = True
action.frame_start = 1
action.frame_end = 24
arm.animation_data.action = None

# Keep each action discoverable by the glTF exporter.
for action in bpy.data.actions:
    if action.name in ('Idle','TurnHop','Look','Held','Nod','Shake','Groom'):
        track = arm.animation_data.nla_tracks.new()
        track.name = action.name
        track.strips.new(action.name, 1, action)
        track.mute = True

bpy.context.scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
bpy.ops.export_scene.gltf(filepath=str(GLB), export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS', export_apply=False)
print('SAVED', BLEND, GLB, 'VERTS', len(mesh.data.vertices), 'BONES', len(arm_data.bones), 'ACTIONS', [a.name for a in bpy.data.actions])
