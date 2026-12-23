# B20 gap-width test: for rest (and optional clip:frame poses), at y in YS and z steps, cast along +x through x=X0 and report
# the width (mm) of the free interval that contains the mid-line point (0 = mid-line point is inside the body, i.e. fused).
# Free interval = widest gap between solid (>=4 mm thick) intervals near the leg mid-line; thinner solids count as fin hits.
# Args: blend out.json [clip:frame,...]
import bpy,sys,json,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.open_mainfile(filepath=A[0])
o=bpy.data.objects['char_bianca_nude']; arm=bpy.data.objects['Bianca_Rig']; sc=bpy.context.scene
for t in arm.animation_data.nla_tracks: t.mute=True
YS=[round(y,2) for y in np.arange(-0.10,0.101,0.02)]; ZS=[round(z,3) for z in np.arange(0.44,0.69,0.02)]
def meas(tag):
    dg=bpy.context.evaluated_depsgraph_get(); m=o.evaluated_get(dg).to_mesh()
    P=[v.co.copy() for v in m.vertices]; F=[p.vertices[:] for p in m.polygons]; o.evaluated_get(dg).to_mesh_clear()
    bt=BVHTree.FromPolygons(P,F); Pn=np.array([p[:] for p in P])
    # mid-line follows the posed pelvis/legs: use the mean x of verts in a z band (legs) as centre
    out={}; global FINS; FINS=[]
    for z in ZS:
        band=Pn[(np.abs(Pn[:,2]-z)<0.01)&(np.abs(Pn[:,1])<0.12)&(np.abs(Pn[:,0]+0.02)<0.25)]
        xc=float(np.median(band[:,0])) if len(band) else -0.0195
        row=[]
        for y in YS:
            hits=[]; org=Vector((xc-0.3,y,z))
            while True:
                h=bt.ray_cast(org,Vector((1,0,0)),0.6)
                if h[0] is None: break
                hits.append(h[0].x); org=h[0]+Vector((1e-5,0,0))
                if len(hits)>60: break
            ins=[(hits[i],hits[i+1]) for i in range(0,len(hits)-1,2)]
            fins=[iv for iv in ins if iv[1]-iv[0]<0.004 and abs((iv[0]+iv[1])/2-xc)<0.06]
            solid=[iv for iv in ins if iv[1]-iv[0]>=0.004]
            free=[(solid[i][1],solid[i+1][0]) for i in range(len(solid)-1) if abs((solid[i][1]+solid[i+1][0])/2-xc)<0.07]
            w=max([f[1]-f[0] for f in free],default=0.0)
            row.append(round(w*1000,1)); FINS.extend([(round(z,3),y) for _ in fins])
        out[str(z)]=row
        # front/back silhouette gap: rays every 5 mm in y; right leg's innermost end vs left leg's innermost start (solids >= 4 mm)
        rmax=-1; lmin=1
        for y in np.arange(-0.14,0.161,0.005):
            hits=[]; org=Vector((xc-0.3,y,z))
            while len(hits)<60:
                h=bt.ray_cast(org,Vector((1,0,0)),0.6)
                if h[0] is None: break
                hits.append(h[0].x); org=h[0]+Vector((1e-5,0,0))
            for i in range(0,len(hits)-1,2):
                a_,b_=hits[i],hits[i+1]
                if b_-a_<0.004: continue
                if (a_+b_)/2<xc: rmax=max(rmax,min(b_,xc))
                else: lmin=min(lmin,max(a_,xc))
        out['sil'+str(z)]=round(max(0.0,lmin-rmax)*1000,1)
    out['fin_hits']=len(FINS); out['fin_at']=sorted(set(map(tuple,FINS)))[:30]
    return out
R={'ys':YS}
sc.frame_set(1); arm.animation_data.action=None
for b in arm.pose.bones: b.matrix_basis.identity()
R['rest']=meas('rest')
for cf in (A[2].split(',') if len(A)>2 else []):
    c,f=cf.split(':'); arm.animation_data.action=bpy.data.actions[c]; sc.frame_set(int(f)); R[cf]=meas(cf)
for k,v in R.items():
    if k=='ys': continue
    print('GAPW',k,' '.join(f"{z}:{'/'.join(str(int(x)) for x in r)}" for z,r in v.items() if not z.startswith('fin') and not z.startswith('sil')),'SIL',' '.join(f'{z[3:]}:{v[z]}' for z in v if z.startswith('sil')),'FINHITS',v['fin_hits'])
json.dump(R,open(A[1],'w'),indent=1)
