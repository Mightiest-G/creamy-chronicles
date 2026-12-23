# r5: nude rebuild weight repair after the right-arm cut.
# (a) arm islands carry faces (body-side caps / contact patches) that kept body weights -> they stay behind when the arm moves.
# (b) the body carries faces (arm-side caps) that got arm weights -> they fly with the arm, stretching sheets from thigh/hip.
# Fix: harmonic interpolation of weights over the mis-weighted region from its correctly weighted neighbours on the same island.
# env: BLEND OUTBLEND [ZMAX=1.25]
import bpy, bmesh, os, json
import numpy as np
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; ZMAX=float(os.environ.get('ZMAX','1.25'))
bpy.ops.wm.open_mainfile(filepath=BLEND)
ob=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; me=ob.data
gname={g.index:g.name.replace('mixamorig:','') for g in ob.vertex_groups}
def wsum(v,pref):
    return sum(g.weight for g in v.groups if gname[g.group].startswith(pref))
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); comps=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; seen.add(v.index); comp=[]
    while st:
        x=st.pop(); comp.append(x.index)
        for e in x.link_edges:
            o=e.other_vert(x)
            if o.index not in seen: seen.add(o.index); st.append(o)
    comps.append(comp)
comps.sort(key=len,reverse=True)
def harmonic(bad,iters=300):
    bad=set(bad); bnd=set()
    for i in bad:
        for e in bm.verts[i].link_edges:
            o=e.other_vert(bm.verts[i]).index
            if o not in bad: bnd.add(o)
    W={}
    for i in bnd:
        d={g.group:g.weight for g in me.vertices[i].groups}; s=sum(d.values()) or 1; W[i]={k:v/s for k,v in d.items()}
    for i in bad: W[i]={}
    nbr={i:[e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges] for i in bad}
    for it in range(iters):
        for i in bad:
            acc={}
            for j in nbr[i]:
                for k,v in W.get(j,{}).items(): acc[k]=acc.get(k,0)+v
            n=len(nbr[i]) or 1; W[i]={k:v/n for k,v in acc.items()}
    for i in bad:
        v=me.vertices[i]
        for g in list(v.groups): ob.vertex_groups[g.group].remove([i])
        top=sorted(W[i].items(),key=lambda kv:-kv[1])[:4]; s=sum(x for _,x in top) or 1
        for k,x in top:
            if x/s>1e-3: ob.vertex_groups[k].add([i],x/s,'REPLACE')
    return len(bad),len(bnd)
rep={}
body=comps[0]
for side,pref in [('L','Left'),('R','Right')]:
    armk=lambda v: sum(g.weight for g in v.groups if gname[g.group] in (pref+'Arm',pref+'ForeArm',pref+'Hand'))
    bad=[i for i in body if armk(me.vertices[i])>0.02 and me.vertices[i].co.z<ZMAX]
    if bad: rep['body_'+side]=harmonic(bad)
for comp in comps[1:]:
    if len(comp)<500: continue
    cx=np.mean([me.vertices[i].co.x for i in comp]); pref='Left' if cx>0 else 'Right'
    armk=lambda v: sum(g.weight for g in v.groups if gname[g.group] in (pref+'Arm',pref+'ForeArm',pref+'Hand',pref+'Shoulder'))
    bad=[i for i in comp if armk(me.vertices[i])<0.98]
    if bad: rep['arm_'+pref]=harmonic(bad)
print('ARMW',json.dumps(rep))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
