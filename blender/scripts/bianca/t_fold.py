# fold test: per clip (step 3), edges whose dihedral angle grows past 100 deg while < 45 deg at rest (skin folding/crumpling); clusters by rest position
import bpy,sys,json,os,numpy as np,collections
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; arm=bpy.data.objects['Bianca_Rig']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
EF=np.array([(e.link_faces[0].index,e.link_faces[1].index,e.verts[0].index) for e in bm.edges if len(e.link_faces)==2]); bm.free()
def fn(m):
    n=np.empty(len(m.polygons)*3); m.polygons.foreach_get('normal',n); return n.reshape(-1,3)
R=np.array([v.co[:] for v in me.vertices]); N0=fn(me); a0=np.einsum('ij,ij->i',N0[EF[:,0]],N0[EF[:,1]])
cand=a0>np.cos(np.radians(45))
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; out={}
for c in os.environ.get('CL','idle,walk,run,aim,fire').split(','):
    ac=bpy.data.actions[c]; arm.animation_data.action=ac; worst=(0,None,None)
    for f in range(int(ac.frame_range[0]),int(ac.frame_range[1])+1,3):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh(); N=fn(m); oe.to_mesh_clear()
        a=np.einsum('ij,ij->i',N[EF[:,0]],N[EF[:,1]]); bad=cand&(a<np.cos(np.radians(100)))
        if bad.sum()>worst[0]: worst=(int(bad.sum()),f,EF[bad,2])
    cl=collections.Counter()
    for vi in (worst[2] if worst[2] is not None else []):
        p=R[vi]; cl[(round(p[0]*10)/10,round(p[2]*10)/10)]+=1
    out[c]=dict(fold_edges=worst[0],frame=worst[1],clusters_xz=[[k[0],k[1],n] for k,n in cl.most_common(6)])
    print('FOLD',c,out[c])
json.dump(out,open(A[1],'w'),indent=1)
