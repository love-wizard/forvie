"""Check whether the candidate ear leaves follow the actual EarTouch action."""

import bpy, json, sys
from pathlib import Path
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:]
if len(args)<3:
    raise SystemExit("usage: Blender --python render_ear_touch_review.py -- CANDIDATE.blend EAR_ACTION.blend OUTPUT_PREFIX [--no-render]")
candidate,action_source,output_prefix=map(Path,args[:3])
render_views="--no-render" not in args[3:]
output_prefix.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(candidate.resolve()))
with bpy.data.libraries.load(str(action_source.resolve())) as (src,dst):
    dst.actions=["WB_FS_v1.0_EarTouch"]
action=dst.actions[0]
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
arm.animation_data_create()
arm.animation_data.action=action
scene=bpy.context.scene
cam=scene.camera
target=Vector((.26,.07,.35)); cam.location=target+Vector((.68,-.424,.16)); cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
if render_views:
    scene.render.engine="CYCLES"; scene.cycles.samples=12
    scene.world=bpy.data.worlds.new("ear touch review world"); scene.world.use_nodes=True
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.8,.8,.8,1)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.8
    ld=bpy.data.lights.new("ear key","AREA")
    light=bpy.data.objects.new("ear key",ld); scene.collection.objects.link(light)
    light.location=(1.2,-1,1.4); ld.energy=300; ld.size=2
leaves=[o for o in scene.objects if o.name.startswith("EarLeaf")]
def sample():
    deps=bpy.context.evaluated_depsgraph_get(); pts=[]
    for leaf in leaves:
        eval_obj=leaf.evaluated_get(deps); mesh=eval_obj.to_mesh()
        pts.extend([eval_obj.matrix_world @ v.co for v in mesh.vertices])
        eval_obj.to_mesh_clear()
    return pts
samples={}
for frame in (1,11,22,33,43):
    scene.frame_set(frame); bpy.context.view_layer.update()
    samples[frame]=sample()
    if render_views and frame in (1,22,43):
        scene.render.filepath=str(output_prefix.with_name(output_prefix.name+f"-{frame:03d}.png").resolve())
        bpy.ops.render.render(write_still=True)
base=samples[1]
report={}
for frame,pts in samples.items():
    dist=[(a-b).length for a,b in zip(pts,base)]
    report[str(frame)]={"max_displacement_m":round(max(dist),6),"mean_displacement_m":round(sum(dist)/len(dist),6)}
payload={"status":"offline_pose_preview_only","action":action.name,
         "leaf_vertex_count":len(base),"frames":report}
output_prefix.with_suffix(".json").write_text(json.dumps(payload,indent=2)+"\n")
print("EAR_TOUCH_LEAF_MOTION",json.dumps(payload),flush=True)
