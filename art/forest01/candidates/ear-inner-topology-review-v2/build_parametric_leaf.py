"""Build a static, editable ear-leaf shape probe from the mobile mother asset.

This is a visual candidate. It transfers only the local ear/head weights; it
does not repair the old baked ear texture or pass production motion gates.
"""

import bpy, json, math, sys
from collections import defaultdict
from pathlib import Path
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:]
if len(args)<3:
    raise SystemExit("usage: Blender --python build_parametric_leaf.py -- SOURCE.blend OUTPUT.blend REVIEW_PREFIX [--no-render]")
source_path,output_blend,output_prefix=map(Path,args[:3])
render_views="--no-render" not in args[3:]
output_blend.parent.mkdir(parents=True,exist_ok=True)
output_prefix.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
scene=bpy.context.scene
body=next(o for o in bpy.data.objects if o.type=="MESH")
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
specs=[("Upper",(455,535),(548,456),17),("Middle",(450,595),(550,516),20),("Lower",(445,655),(550,575),21)]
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
            uvs.append(((350+(j-4)*.15)/2048,1-(1800+k*.15)/2048))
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
armature.data.pose_position="POSE"
bpy.context.view_layer.update()
leaf_faces=sum(len(o.data.polygons) for o in scene.objects if o.name.startswith("EarLeaf"))
report={"source_triangles":len(body.data.polygons),"leaf_triangles":leaf_faces,
        "candidate_triangles":len(body.data.polygons)+leaf_faces,
        "skinned_leaf_vertices":skinned_vertices,
        "leaf_bones":["ear_l_base","ear_l_tip","head"],
        "leaf_objects":sorted(o.name for o in scene.objects if o.name.startswith("EarLeaf")),
        "status":"skinned_visual_candidate_only"}
bpy.ops.wm.save_as_mainfile(filepath=str(output_blend.resolve()))
output_blend.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n")
print("EAR_LEAF_CANDIDATE "+json.dumps(report),flush=True)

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
