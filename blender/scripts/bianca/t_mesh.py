# (B16: hand-inside now confirmed by ray parity vs the closed main shell, hand polys ignored)
# mesh tests: shells watertight, tri count, height, finger fusion (edges joining different fingers), hand-to-thigh min distance at rest and per clip
import bpy,bmesh,sys,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; arm=bpy.data.objects['Bianca_Rig']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
# shells
lab=[-1]*len(bm.verts); shells=[]
for s in bm.verts:
    if lab[s.index]>=0: continue
    k=len(shells); st=[s]; vs=[]
    while st:
        v=st.pop()
        if lab[v.index]>=0: continue
        lab[v.index]=k; vs.append(v.index); st.extend(e.other_vert(v) for e in v.link_edges)
    shells.append(vs)
res={'shells':[]}
for k,vs in enumerate(shells):
    S=set(vs); es=set(e for i in vs for e in bm.verts[i].link_edges); fs=set(f for i in vs for f in bm.verts[i].link_faces)
    sub=bmesh.new()
    res['shells'].append(dict(verts=len(vs),faces=len(fs),boundary=sum(1 for e in es if e.is_boundary),nonmanifold=sum(1 for e in es if not e.is_manifold),
        nonmanifold_verts=sum(1 for i in vs if not bm.verts[i].is_manifold)))
res['tris']=sum(len(f.verts)-2 for f in bm.faces); res['verts']=len(bm.verts)
Z=[v.co.z for v in bm.verts]; res['height_m']=round(max(Z)-min(Z),4)
res['volume_l']=round(bm.calc_volume(signed=True)*1000,2)
# finger fusion: edges whose two ends are dominated by different fingers (distal segments 2/3)
dom=[max(v.groups,key=lambda g:g.weight) if v.groups else None for v in me.vertices]
def fing(i):
    g=dom[i]
    if g is None: return None
    n=VG[g.group]
    for F in ('Thumb','Index','Middle','Ring','Pinky'):
        if F in n and (n.endswith('2') or n.endswith('3')): return n[:n.index(F)+len(F)]
    return None
fuse=[(e.verts[0].index,e.verts[1].index) for e in bm.edges if fing(e.verts[0].index) and fing(e.verts[1].index) and fing(e.verts[0].index)!=fing(e.verts[1].index)]
res['finger_fusion_edges']=len(fuse)
bm.free()
# hand-to-body (non-arm) min distance, rest + per clip
hand=np.array([sum(g.weight for g in v.groups if 'Hand' in VG[g.group])>0.5 for v in me.vertices])
armish=np.array([sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','LeftArm','RightArm')))>0.05 for v in me.vertices])
polys=[tuple(p.vertices) for p in me.polygons if not any(armish[i] for i in p.vertices) and lab[p.vertices[0]]==lab[0]]
allp=[tuple(p.vertices) for p in me.polygons if lab[p.vertices[0]]==lab[0]]
handpoly=[any(hand[i] for i in p) for p in allp]
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; out={}
def mind():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh(); co=[v.co.copy() for v in m.vertices]; oe.to_mesh_clear()
    t=BVHTree.FromPolygons(co,polys); TF=BVHTree.FromPolygons(co,allp); best=9; inside=0
    for i in np.where(hand)[0]:
        loc,n,_,d=t.find_nearest(co[i],0.5)
        if loc is None: continue
        if (co[i]-loc).dot(n)<0:
            # parity confirm (3 rays, 2 of 3 odd) against the full closed main shell, ignoring hits on the hand's own polys
            vt=0
            for dv in (Vector((0,0,1)),Vector((0.3,1,0.2)).normalized(),Vector((-1,0.1,-0.3)).normalized()):
                oo=co[i]+dv*1e-4; k=0
                for _ in range(60):
                    l2,n2,fi,dd=TF.ray_cast(oo,dv)
                    if l2 is None: break
                    if not handpoly[fi]: k+=1
                    oo=l2+dv*1e-5
                vt+=k%2
            if vt<2: continue
            inside+=1; d=-d
        best=min(best,d)
    return best,inside
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis.identity()
sc.frame_set(1); d,ins=mind(); out['rest']=dict(min_mm=round(d*1000,1),hand_verts_inside_body=ins)
for act in ('idle','walk','run','aim','fire'):
    a=bpy.data.actions[act]; arm.animation_data.action=a; worst=(9,0,None)
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1,3):
        sc.frame_set(f); d,ins=mind()
        if d<worst[0]: worst=(d,ins,f)
    out[act]=dict(min_mm=round(worst[0]*1000,1),hand_verts_inside=worst[1],frame=worst[2])
res['hand_to_body']=out
print('MESHTEST',json.dumps(res))
json.dump(res,open(A[1],'w'),indent=1)
