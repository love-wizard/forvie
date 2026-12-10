"""Bounded outer-hind-leg strip retopology experiment on v13 mother."""
import bpy, bmesh, json, math, sys
from collections import defaultdict
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

source, manifest, target = map(Path, sys.argv[sys.argv.index('--') + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects['WB_FS_v1.0_continuous_mobile_probe']
mesh = body.data
ids = set(json.loads(manifest.read_text())['face_ids'])
cut_ids = sorted(i for i in ids if -.44 < mesh.polygons[i].center.z < -.22)
assert len(cut_ids) == 135
source_coords = [v.co.copy() for v in mesh.vertices]
source_faces = [list(mesh.polygons[i].vertices) for i in cut_ids]
bvh = BVHTree.FromPolygons(source_coords, source_faces, all_triangles=False)
assert all(len(face) == 3 for face in source_faces)
uv_layer = mesh.uv_layers.active
assert uv_layer is not None
source_uv = [[uv_layer.data[l].uv.copy() for l in mesh.polygons[i].loop_indices] for i in cut_ids]
shape = mesh.shape_keys.key_blocks['Breathe']
source_breathe = [v.co.copy() for v in shape.data]
source_weights = []
for v in mesh.vertices:
    source_weights.append({g.group:g.weight for g in v.groups if g.weight>0})

def barycentric(point, a, b, c):
    v0, v1, v2 = b-a, c-a, point-a
    d00,d01,d11 = v0.dot(v0),v0.dot(v1),v1.dot(v1)
    d20,d21 = v2.dot(v0),v2.dot(v1)
    den=d00*d11-d01*d01
    u=(d11*d20-d01*d21)/den
    v=(d00*d21-d01*d20)/den
    return (1-u-v,u,v)

def sample(point):
    hit, normal, index, distance = bvh.find_nearest(point)
    assert index is not None and distance < .12
    face=source_faces[index]
    weights=barycentric(hit,*[source_coords[i] for i in face])
    uv=sum((source_uv[index][j]*weights[j] for j in range(3)),Vector((0,0)))
    breathe=sum((source_breathe[face[j]]*weights[j] for j in range(3)),Vector((0,0,0)))
    skin=defaultdict(float)
    for j,vi in enumerate(face):
        for group,value in source_weights[vi].items():skin[group]+=value*weights[j]
    return hit,uv,breathe,skin

bm=bmesh.new();bm.from_mesh(mesh);bm.faces.ensure_lookup_table();bm.verts.ensure_lookup_table()
selected={bm.faces[i] for i in cut_ids}
boundary=[e for e in bm.edges if len(e.link_faces)==2 and sum(f in selected for f in e.link_faces)==1]
assert len(boundary)==39
adj=defaultdict(list)
for e in boundary:
    a,b=e.verts;adj[a.index].append(b.index);adj[b.index].append(a.index)
start=min(adj,key=lambda i:bm.verts[i].co.z)
loop=[start];prev=None;cur=start
while True:
    nxt=next(i for i in adj[cur] if i!=prev)
    if nxt==start:break
    loop.append(nxt);prev,cur=cur,nxt
assert len(loop)==39 and loop[21]==4220 and loop[32]==4198
front=[bm.verts[i] for i in loop[:22]]
back=[bm.verts[i] for i in [loop[0]]+list(reversed(loop[32:]))]
top=[bm.verts[i] for i in loop[21:33]]
old_total_triangles=sum(len(f.verts)-2 for f in bm.faces)
bmesh.ops.delete(bm,geom=list(selected),context='FACES_ONLY')
for e in list(bm.edges):
    if not e.link_faces:bm.edges.remove(e)
shape_layer=bm.verts.layers.shape['Breathe']
deform_layer=bm.verts.layers.deform.verify()
uv_bm=bm.loops.layers.uv.active

# The ridge lies on the first-hit original skin, with directed vertices near
# the paw, shin, knee and lower hip. Boundary vertices are left untouched.
guides=[(-.079,-.077,-.440),(-.075,-.061,-.400),(-.062,-.065,-.350),
        (-.040,-.070,-.300),(-.010,-.083,-.260),(-.005,-.075,-.220)]
centers=[];uv_for={}
for x,y,z in guides:
    hit,uv,breathe,skin=sample(Vector((x,y,z)))
    v=bm.verts.new(hit)
    v[shape_layer]=breathe
    for group,value in skin.items():v[deform_layer][group]=value
    centers.append(v);uv_for[v]=uv

def advance_strip(chain):
    verts=chain
    def progress(seq):
        lengths=[0.0]
        for a,b in zip(seq,seq[1:]):lengths.append(lengths[-1]+(a.co-b.co).length)
        return [v/lengths[-1] for v in lengths]
    ta,tb=progress(verts),progress(centers)
    i=j=0;made=[]
    while i<len(verts)-1 or j<len(centers)-1:
        if j==len(centers)-1 or (i<len(verts)-1 and ta[i+1]<=tb[j+1]):
            face=bm.faces.new((verts[i],verts[i+1],centers[j]));i+=1
        else:
            face=bm.faces.new((verts[i],centers[j+1],centers[j]));j+=1
        made.append(face)
    return made

new_faces=advance_strip(front)+advance_strip(back)
cap=bm.faces.new(top+[centers[-1]])
new_faces.append(cap)
bmesh.ops.triangulate(bm,faces=[cap],quad_method='BEAUTY',ngon_method='BEAUTY')
new_faces=[f for f in bm.faces if any(v in centers for v in f.verts)]
for face in new_faces:
    face.material_index=0
    for loop_item in face.loops:
        v=loop_item.vert
        loop_item[uv_bm].uv=uv_for[v] if v in uv_for else sample(v.co)[1]
bmesh.ops.recalc_face_normals(bm,faces=new_faces)
boundary_edges=sum(e.is_boundary for e in bm.edges)
nonmanifold_edges=sum(not e.is_manifold for e in bm.edges)
triangles=sum(len(f.verts)-2 for f in bm.faces)
report={'cut_faces':len(cut_ids),'cut_boundary_edges':len(boundary),
        'ridge_vertices':len(centers),'replacement_triangles':len(new_faces),
        'source_triangles':old_total_triangles,'target_triangles':triangles,
        'boundary_edges':boundary_edges,'nonmanifold_edges':nonmanifold_edges,
        'status':'offline_visual_probe'}
bm.to_mesh(mesh);bm.free();mesh.update()
target.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
print('RETPO_HIND '+json.dumps(report))
