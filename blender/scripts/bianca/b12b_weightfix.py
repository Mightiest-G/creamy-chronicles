# B12b: limb-region weight gating. Arm region = verts reachable from the hand without crossing a plane just distal of the shoulder.
import bpy,bmesh,sys,json,collections,mathutils
from mathutils import Vector
from mathutils.geometry import intersect_point_line as ipl
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
W='/workspace/project2/bianca_repair/work/'; BN=json.load(open(W+'bones.json'))
H=lambda n:Vector(BN[n][0]); T=lambda n:Vector(BN[n][1])
bpy.ops.wm.open_mainfile(filepath=SRC)
body=bpy.data.objects['char_bianca_nude']; me=body.data
VG={g.index:g.name for g in body.vertex_groups}
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
eyes=set()  # eyeball verts: separate islands, skip
rep={}
for side in ('Left','Right'):
    a0=H(side+'Arm'); a1=H(side+'ForeArm'); ad=(a1-a0).normalized()
    pc=a0+ad*0.06   # plane 6 cm down the upper arm
    hh=H(side+'Hand')
    AS=[(H(side+'Arm'),H(side+'ForeArm')),(H(side+'ForeArm'),hh),(hh,T(side+'HandMiddle3'))]
    BS=[(H('Hips'),H('Spine2')),(H('Spine2'),H('Neck'))]+[(H(s2+'UpLeg'),H(s2+'Leg')) for s2 in ('Left','Right')]
    def sd(p,S): return min((p-(a+(b-a)*min(1,max(0,ipl(p,a,b)[1])))).length for a,b in S)
    def inarm(p):
        da=sd(p,AS); return da<0.075 and da<0.75*sd(p,BS)
    start=min(bm.verts,key=lambda v:(v.co-hh).length)
    reg=set(); st=[start]
    while st:
        v=st.pop()
        if v.index in reg or (v.co-pc).dot(ad)<0 or not inarm(v.co): continue
        reg.add(v.index); st.extend(e.other_vert(v) for e in v.link_edges)
    hipreach=[i for i in reg if bm.verts[i].co.z<H('Hips').z+0.08 and abs(bm.verts[i].co.x)<abs(hh.x)-0.06]
    armb=('mixamorig:'+side+'Arm','mixamorig:'+side+'ForeArm')
    armchain=lambda n:any(n.startswith(p) for p in armb) or n.startswith('mixamorig:'+side+'Hand')
    dropA=dropB=0
    for v in me.vertices:
        ws={VG[g.group]:g.weight for g in v.groups}
        if v.index in reg:
            # keep arm chain (+ shoulder near the top of the region)
            near_sh=(v.co-pc).dot(ad)<0.04
            bad=[n for n in ws if not armchain(n) and not (near_sh and n in ('mixamorig:'+side+'Shoulder','mixamorig:Spine2','mixamorig:Spine1'))]
            if bad and any(armchain(n) for n in ws):
                for n in bad: body.vertex_groups[n].remove([v.index]); dropA+=1
            elif bad and not any(armchain(n) for n in ws):
                # pure non-arm weights inside arm region -> give to nearest arm bone
                for n in bad: body.vertex_groups[n].remove([v.index]); dropA+=1
                q,u=ipl(v.co,a0,a1); bone='mixamorig:'+side+('ForeArm' if u>0.9 else 'Arm')
                body.vertex_groups[bone].add([v.index],1.0,'REPLACE')
        else:
            bad=[n for n in ws if (n.startswith('mixamorig:'+side+'ForeArm') or n.startswith('mixamorig:'+side+'Hand'))]
            nip=Vector((0.136 if side=='Left' else -0.136,-0.207,1.167))
            if (v.co-a0).length>0.10 or (v.co-nip).length<0.10: bad+= [n for n in ws if n in ('mixamorig:'+side+'Arm','mixamorig:'+side+'Shoulder')]
            for n in bad: body.vertex_groups[n].remove([v.index]); dropB+=1
    rep[side]=dict(region=len(reg),hipreach=len(hipreach),dropped_in_arm=dropA,dropped_outside=dropB)
bm.free()
bpy.context.view_layer.objects.active=body
for o in bpy.context.scene.objects: o.select_set(o==body)
# fill empties from nearest weighted neighbour (graph BFS so it stays in-region)
unw=[v.index for v in me.vertices if not v.groups]
adj=collections.defaultdict(list)
for e in me.edges: a,b=e.vertices; adj[a].append(b); adj[b].append(a)
for i in unw:
    seen={i}; fr=[i]; got=None
    while fr and got is None:
        nf=[]
        for j in fr:
            for k in adj[j]:
                if k in seen: continue
                seen.add(k)
                if me.vertices[k].groups: got=k; break
                nf.append(k)
            if got is not None: break
        fr=nf
    if got is not None:
        for g in me.vertices[got].groups: body.vertex_groups[g.group].add([i],g.weight,'REPLACE')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
rep['unweighted_before_fill']=len(unw); rep['unweighted_after']=sum(1 for v in me.vertices if not v.groups)
print('WFIX',json.dumps(rep))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
