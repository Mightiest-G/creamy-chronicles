# Step 4/5: build candidate blend from (a copy of) v17: replace state_nude with skinned Tripo mesh
import bpy,bmesh,numpy as np,sys
W="/workspace/project2/tripo_nude/work/"
OUT=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.open_mainfile(filepath="/workspace/project2/mixamo/valerie_all.blend")
arm=bpy.data.objects["Valerie_Rig"]; arm.animation_data.action=None
names=[b.name for b in arm.data.bones]
for nm in ("state_nude","state_nude_old"):
    o=bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.wm.append(filename="tripo_rest",directory=W+"s3_rest2.blend/Object/")
t=bpy.data.objects["tripo_rest"]; t.name="state_nude"; t.data.name="state_nude_tripo_mesh"
for g in list(t.vertex_groups): t.vertex_groups.remove(g)
for a in list(t.data.color_attributes): t.data.color_attributes.remove(a)
x=np.load(W+"xfer_rest_out.npz"); Wt=x['W'].copy()
V=np.array([v.co[:] for v in t.data.vertices])
bi=lambda n: names.index(n)
H=bi("mixamorig:Head")
# jaw (not animated) -> Head ; HeadTop_End -> Head
for n in ("jaw","mixamorig:HeadTop_End"): Wt[:,H]+=Wt[:,bi(n)]; Wt[:,bi(n)]=0
# head / hair bun rigid on Head above the chin
headish=Wt[:,H]+Wt[:,bi("mixamorig:Neck")]
m=(V[:,2]>1.58)&(headish>0.3); Wt[m]=0; Wt[m,H]=1; print("head rigid verts",m.sum())
# never weight non-deform helper bones
Wt[:,bi("weapon_r")]=0
# limit 4 + normalize
idx=np.argsort(-Wt,1)[:,4:]; np.put_along_axis(Wt,idx,0,1)
Wt[Wt<0.01]=0; Wt/=Wt.sum(1,keepdims=True)
# breast forward-projection reduction (rifle clearance in idle/walk): symmetric, scaled by jiggle weight
import os
K=float(os.environ.get("BREAST_K","0"))
if K>0:
    jw=Wt[:,bi("jiggle_breast_L")]+Wt[:,bi("jiggle_breast_R")]
    yb=-0.105; m=(V[:,1]<yb)&(jw>0)
    V[m,1]=yb+(V[m,1]-yb)*(1-K*np.clip(jw[m],0,1))
    t.data.vertices.foreach_set("co",V.ravel().astype(np.float32)); t.data.update(); print("breast K",K,"verts",m.sum(),"new min y",V[:,1].min())
used=np.where(Wt.sum(0)>0)[0]
for b in used:
    g=t.vertex_groups.new(name=names[b]); nz=np.where(Wt[:,b]>0)[0]
    for i in nz: g.add([int(i)],float(Wt[i,b]),'REPLACE')
print("groups",len(used))
# remove tiny loose islands
bm=bmesh.new(); bm.from_mesh(t.data); bm.verts.ensure_lookup_table()
seen=set(); kill=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    if len(comp)<300: kill+=comp
print("loose verts removed",len(kill))
bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(t.data); bm.free()
for p in t.data.polygons: p.use_smooth=True
# material
mat=bpy.data.materials.new("Nude_tripo_skin"); mat.use_nodes=True; nt=mat.node_tree; P=nt.nodes["Principled BSDF"]
ib=nt.nodes.new("ShaderNodeTexImage"); ib.image=bpy.data.images.load(W+"tripo_nude_base_2k.jpg"); ib.image.name="tripo_nude_base"
inn=nt.nodes.new("ShaderNodeTexImage"); inn.image=bpy.data.images.load(W+"tripo_nude_normal_2k.jpg"); inn.image.colorspace_settings.name='Non-Color'; inn.image.name="tripo_nude_normal"
nm=nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value=1.0
nt.links.new(ib.outputs["Color"],P.inputs["Base Color"]); nt.links.new(inn.outputs["Color"],nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"],P.inputs["Normal"])
P.inputs["Roughness"].default_value=0.5; P.inputs["Metallic"].default_value=0.0
t.data.materials.clear(); t.data.materials.append(mat)
# parent + armature modifier
t.parent=arm; t.matrix_parent_inverse.identity(); t.location=(0,0,0)
md=t.modifiers.new("Armature",'ARMATURE'); md.object=arm
print("final tris",sum(len(p.vertices)-2 for p in t.data.polygons),"verts",len(t.data.vertices))
ib.image.pack(); inn.image.pack()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
