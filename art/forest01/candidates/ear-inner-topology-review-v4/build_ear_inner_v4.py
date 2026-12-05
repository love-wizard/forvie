"""Build the split-face Forest Spirit ear-inner UV and leaf review candidate.

The source is the v22 GreetBow Debug mother. This is an isolated visual
candidate, not a production asset or a passed RealityKit phone review.
"""

import bpy, json, math, sys
from collections import defaultdict
from pathlib import Path
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:]
if len(args)<3:
    raise SystemExit("usage: Blender --python build_ear_inner_v4.py -- SOURCE.blend OUTPUT.blend REVIEW_PREFIX [--no-render]")
source_path,output_blend,output_prefix=map(Path,args[:3])
render_views="--no-render" not in args[3:]
output_blend.parent.mkdir(parents=True,exist_ok=True)
output_prefix.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
scene=bpy.context.scene
body=bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
face_panel=bpy.data.objects["WB_FS_continuous_face_panel"]
assert len(body.data.vertices)==7234 and len(body.data.polygons)==14567
assert len(face_panel.data.polygons)==236
uv_layer=body.data.uv_layers.active.data
uv_faces=[]
for polygon in body.data.polygons:
    x,y,z=polygon.center
    points=[uv_layer[index].uv for index in polygon.loop_indices]
    u=sum(point.x for point in points)/len(points)
    v=sum(point.y for point in points)/len(points)
    if .20<x<.35 and .045<y<.20 and .225<z<.43 and .52<u<.555 and .34<v<.40:
        uv_faces.append(polygon.index)
        for index in polygon.loop_indices:
            point=uv_layer[index].uv
            point.y=.34+.18*(point.y-.34)
assert len(uv_faces)==64,len(uv_faces)
body.data.update()
face_panel.hide_set(True)
armature=next(o for o in bpy.data.objects if o.type=="ARMATURE")
armature.data.pose_position="REST"
camd=bpy.data.cameras.new("ear review camera"); cam=bpy.data.objects.new("ear review camera",camd); scene.collection.objects.link(cam); scene.camera=cam
camd.type="ORTHO"; camd.ortho_scale=.62
target=Vector((.26,.07,.35)); cam.location=target+Vector((.68,-.424,.16)); cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
scene.render.resolution_x=900; scene.render.resolution_y=900; scene.render.resolution_percentage=100
scene.frame_set(1); bpy.context.view_layer.update(); deps=bpy.context.evaluated_depsgraph_get()
direction=cam.matrix_world.to_quaternion() @ Vector((0,0,-1))
def surface_point(px,py,ridge):
    origin=cam.matrix_world @ Vector(((px/900-.5)*.62,(.5-py/900)*.62,0))
    hit,pt,norm,face,obj,_=scene.ray_cast(deps,origin,direction)
    if not hit or obj!=body: raise ValueError((px,py,hit,obj.name if obj else None))
    return pt+norm*(.0015+ridge),face
specs=[("Upper",(462,535),(542,464),14),("Middle",(457,593),(544,522),17),("Lower",(452,645),(544,580),18)]
skinned_vertices=0
for name,start,end,width in specs:
    vx=end[0]-start[0]; vy=end[1]-start[1]; length=math.hypot(vx,vy)
    nx=-vy/length; ny=vx/length
    vertices=[]; uvs=[]; faces=[]; source_faces=[]
    for j in range(9):
        t=j/8
        cx=start[0]+vx*t; cy=start[1]+vy*t
        hw=width*math.sin(math.pi*t)**.8
        for k in (-1,0,1):
            px=cx+nx*hw*k; py=cy+ny*hw*k
            vertex,source_face=surface_point(px,py,.001*(1-abs(k))*math.sin(math.pi*t))
            vertices.append(vertex)
            source_faces.append(source_face)
            uvs.append((.8052,.5058))
    for j in range(8):
        for k in range(2):
            a=j*3+k; b=a+1; c=(j+1)*3+k; d=c+1
            faces.extend([(a,c,b),(b,c,d)])
    mesh=bpy.data.meshes.new("EarLeaf"+name)
    mesh.from_pydata(vertices,[],faces); mesh.update()
    layer=mesh.uv_layers.new(name="UVMap")
    for p in mesh.polygons:
        for li in p.loop_indices:
            vi=mesh.loops[li].vertex_index
            layer.data[li].uv=uvs[vi]
        p.use_smooth=True
    mesh.materials.append(body.data.materials[0])
    obj=bpy.data.objects.new("EarLeaf"+name,mesh); scene.collection.objects.link(obj)
    groups={bone:obj.vertex_groups.new(name=bone) for bone in ("ear_l_base","ear_l_tip","head")}
    for vertex_index,face_index in enumerate(source_faces):
        source=body.data.polygons[face_index]
        weights=defaultdict(float)
        for source_vertex in source.vertices:
            for group in body.data.vertices[source_vertex].groups:
                bone=body.vertex_groups[group.group].name
                if bone in groups:
                    weights[bone]+=group.weight/len(source.vertices)
        total=sum(weights.values())
        if total<=0: raise ValueError((name,vertex_index,face_index,"no ear weights"))
        for bone,weight in weights.items():
            if weight/total>0.005:
                groups[bone].add([vertex_index],weight/total,"REPLACE")
        skinned_vertices+=1
    modifier=obj.modifiers.new("Ear armature","ARMATURE")
    modifier.object=armature
face_panel.hide_set(False)
armature.data.pose_position="POSE"
bpy.context.view_layer.update()
leaf_objects=[o for o in scene.objects if o.name.startswith("EarLeaf")]
leaf_faces=sum(len(o.data.polygons) for o in leaf_objects)
normal_group=body.vertex_groups.new(name="OriginalBodyOnlyNormals")
normal_group.add(list(range(7234)),1.0,"REPLACE")
normal_transfer=next(mod for mod in body.modifiers if mod.type=="DATA_TRANSFER")
normal_group_name=normal_group.name
normal_transfer.vertex_group=normal_group_name
for obj in bpy.context.selected_objects:
    obj.select_set(False)
body.select_set(True)
for obj in leaf_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.object.join()
assert len(body.data.vertices)==7315 and len(body.data.polygons)==14663
assert list(body.data.shape_keys.key_blocks.keys())==["Basis","Breathe"]
assert len(body.data.materials)==1 and len(armature.data.bones)==31
assert normal_transfer.vertex_group==normal_group_name
report={"source":str(source_path),"target":str(output_blend),
        "reprojected_uv_faces":len(uv_faces),"source_body_triangles":14567,
        "leaf_triangles":leaf_faces,"candidate_triangles":len(body.data.polygons)+len(face_panel.data.polygons),
        "skinned_leaf_vertices":skinned_vertices,
        "leaf_bones":["ear_l_base","ear_l_tip","head"],
        "normal_transfer_original_vertices":7234,
        "normal_transfer_group":normal_group_name,
        "status":"offline_visual_candidate_phone_unverified"}
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output_blend.resolve()))
output_blend.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n")
print("EAR_INNER_V4 "+json.dumps(report),flush=True)

if render_views:
    scene.render.engine="CYCLES"; scene.cycles.samples=16
    scene.world=bpy.data.worlds.new("ear review world"); scene.world.use_nodes=True
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.8,.8,.8,1)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.8
    ld=bpy.data.lights.new("ear key","AREA")
    light=bpy.data.objects.new("ear key",ld); scene.collection.objects.link(light)
    light.location=(1.2,-1,1.4); ld.energy=300; ld.size=2
    for view,offset in (("front",(.8,0,.16)),
                        ("threequarter",(.68,-.424,.16)),
                        ("side",(.08,-.8,.12)),("back",(-.7,.35,.16))):
        cam.location=target+Vector(offset)
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(output_prefix.with_name(output_prefix.name+"-"+view+".png").resolve())
        bpy.ops.render.render(write_still=True)
