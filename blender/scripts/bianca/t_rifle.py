# rifle test (inside = ray parity, 2 of 3 dirs): per clip (step 3) left/right palm centroid -> rifle surface distance, rifle verts inside body (count, max depth)
import bpy,sys,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
arm=bpy.data.objects['Bianca_Rig']; body=bpy.data.objects['char_bianca_nude']; rif=bpy.data.objects['prop_bianca_rifle']
VG={g.index:g.name for g in body.vertex_groups}
def palm(s): return np.array([v.index for v in body.data.vertices if sum(g.weight for g in v.groups if VG[g.group]=='mixamorig:'+s+'Hand')>0.6])
PR,PL=palm('Right'),palm('Left')
for t in arm.animation_data.nla_tracks: t.mute=True
sc=bpy.context.scene; R={}
rv=np.array([v.co[:] for v in rif.data.vertices])[::7]
import os
for c in os.environ.get('CL','idle,walk,run,aim,fire').split(','):
    a=bpy.data.actions[c]; arm.animation_data.action=a; rows=[]
    for f in range(int(a.frame_range[0]),int(a.frame_range[1])+1,3):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
        be=body.evaluated_get(dg); bt=BVHTree.FromObject(be,dg); m=be.to_mesh(); P=np.array([v.co[:] for v in m.vertices]); be.to_mesh_clear()
        Mw=body.matrix_world; rt=BVHTree.FromObject(rif.evaluated_get(dg),dg)
        Mr=rif.matrix_world; Mb_inv=Mw.inverted(); Mr_inv=Mr.inverted()
        d={}
        for nm,ix in (('R',PR),('L',PL)):
            c0=Mw@Vector(P[ix].mean(0)); loc,n,i,dist=rt.find_nearest(Mr_inv@c0); d[nm]=round(dist*1000,1)
        ins=0; dep=0; IW=[]
        for v in rv:
            w=Mb_inv@(Mr@Vector(v)); votes=0
            for dvec in (Vector((0,0,1)),Vector((0.3,1,0.2)).normalized(),Vector((-1,0.1,-0.3)).normalized()):
                o=w.copy(); k=0
                for _ in range(40):
                    loc,n,i,dd=bt.ray_cast(o,dvec)
                    if loc is None: break
                    k+=1; o=loc+dvec*1e-5
                votes+=k%2
            if votes>=2:
                loc,n,i,dist=bt.find_nearest(w); ins+=1; dep=max(dep,dist); IW.append((Mw@w)[:]+tuple(v))
        rows.append(dict(ins_world=[round(x,3) for x in np.array(IW).mean(0)] if IW else None,ins_zrange=[round(float(np.array(IW)[:,2].min()),3),round(float(np.array(IW)[:,2].max()),3)] if IW else None,ins_riflex=[round(float(np.array(IW)[:,3].min()),3),round(float(np.array(IW)[:,3].max()),3)] if IW else None,f=f,palmR_mm=d['R'],palmL_mm=d['L'],rifle_in_body=ins,depth_mm=round(dep*1000,1)))
    R[c]=dict(frames=rows,max_palmR=max(r['palmR_mm'] for r in rows),max_palmL=max(r['palmL_mm'] for r in rows),
              max_rifle_in_body=max(r['rifle_in_body'] for r in rows),max_depth=max(r['depth_mm'] for r in rows))
    print('RIF',c,{k:v for k,v in R[c].items() if k!='frames'})
json.dump(R,open(A[1],'w'),indent=1)
