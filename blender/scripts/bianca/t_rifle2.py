# rifle test v2 (B17): splits rifle-inside-body by what it is inside (hand/forearm vs torso/shoulder), plus stock-to-shoulder contact.
# inside = ray parity 2 of 3 dirs against the posed body. stock region = rifle verts within 7 cm of the butt end (PCA axis end nearer RightShoulder).
# stock_gap_mm = signed distance stock region -> non-hand body surface (negative = inside). palm = palm centroid -> rifle surface.
import bpy,sys,json,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; rif=bpy.data.objects['prop_bianca_rifle']
me=body.data; VG={g.index:g.name for g in body.vertex_groups}
def wsum(v,keys): return sum(g.weight for g in v.groups if any(k in VG[g.group] for k in keys))
HANDV=np.array([wsum(v,('Hand','ForeArm'))>0.5 for v in me.vertices])
HANDONLY=np.array([wsum(v,('Hand',))>0.5 for v in me.vertices])
def palm(s): return np.array([v.index for v in me.vertices if sum(g.weight for g in v.groups if VG[g.group]=='mixamorig:'+s+'Hand')>0.6])
PR,PL=palm('Right'),palm('Left')
polyv=[list(p.vertices) for p in me.polygons]
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; R={}
RV=np.array([v.co[:] for v in rif.data.vertices]); rv=RV[::5]
c0=RV.mean(0); U,S,Vt=np.linalg.svd(RV-c0,full_matrices=False); ax=Vt[0]; pr=(RV-c0)@ax
for c in os.environ.get('CL','idle,walk,run,aim,fire').split(','):
    a=bpy.data.actions[c]; arm.animation_data.action=a; rows=[]
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1,int(os.environ.get('STEP','3'))):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
        be=body.evaluated_get(dg); m=be.to_mesh(); P=np.array([v.co[:] for v in m.vertices]); be.to_mesh_clear()
        bt=BVHTree.FromPolygons([Vector(p) for p in P],polyv)
        npoly=[i for i,pv in enumerate(polyv) if not HANDV[pv].mean()>0.5]
        btb=BVHTree.FromPolygons([Vector(p) for p in P],[polyv[i] for i in npoly])
        Mr=rif.matrix_world; Mb_inv=body.matrix_world.inverted(); rt=BVHTree.FromObject(rif.evaluated_get(dg),dg)
        sh=Mb_inv@(arm.matrix_world@arm.pose.bones['mixamorig:RightShoulder'].head)
        endA=Mb_inv@(Mr@Vector(c0+ax*pr.max())); endB=Mb_inv@(Mr@Vector(c0+ax*pr.min()))
        butt=pr.max() if (endA-sh).length<(endB-sh).length else pr.min(); sgn=1 if butt==pr.max() else -1
        stock=RV[(sgn*(pr-butt))>-0.07][::3]
        d={}
        for nm,ix in (('R',PR),('L',PL)):
            q=Mr.inverted()@(body.matrix_world@Vector(P[ix].mean(0))); d[nm]=round(rt.find_nearest(q)[3]*1000,1)
        def inside(w):
            votes=0
            for dv in (Vector((0,0,1)),Vector((0.3,1,0.2)).normalized(),Vector((-1,0.1,-0.3)).normalized()):
                o=w.copy(); k=0
                for _ in range(40):
                    hit=bt.ray_cast(o,dv)
                    if hit[0] is None: break
                    k+=1; o=hit[0]+dv*1e-5
                votes+=k%2
            return votes>=2
        dh=0; db=0; nh=0; nb=0; nfa=0; dfa=0
        for v in rv:
            w=Mb_inv@(Mr@Vector(v))
            if inside(w):
                loc,n,i,dist=bt.find_nearest(w)
                if HANDONLY[polyv[i]].mean()>0.5: nh+=1; dh=max(dh,dist)
                elif HANDV[polyv[i]].mean()>0.5: nfa+=1; dfa=max(dfa,dist)
                else: nb+=1; db=max(db,dist)
        gap=1e9
        for v in stock:
            w=Mb_inv@(Mr@Vector(v)); loc,n,i,dist=btb.find_nearest(w)
            sd=-dist if inside(w) and not HANDV[polyv[npoly[i]]].mean()>0.5 else dist
            gap=min(gap,sd)
        rows.append(dict(f=f,palmR_mm=d['R'],palmL_mm=d['L'],in_hand=nh,in_hand_depth_mm=round(dh*1000,1),in_body=nb,in_forearm=nfa,in_forearm_depth_mm=round(dfa*1000,1),in_body_depth_mm=round(db*1000,1),stock_gap_mm=round(gap*1000,1)))
    R[c]=dict(frames=rows,max_palmR=max(r['palmR_mm'] for r in rows),max_palmL=max(r['palmL_mm'] for r in rows),
              max_in_body_depth=max(r['in_body_depth_mm'] for r in rows),max_in_hand_depth=max(r['in_hand_depth_mm'] for r in rows),max_in_forearm_depth=max(r['in_forearm_depth_mm'] for r in rows),
              stock_gap_range=[min(r['stock_gap_mm'] for r in rows),max(r['stock_gap_mm'] for r in rows)])
    print('RIF',c,{k:v for k,v in R[c].items() if k!='frames'},flush=True)
json.dump(R,open(A[1],'w'),indent=1)
