# B12g: weight sanity: leg chain weights only below hip line, no cross-leg weights below crotch, generic far-bone drop, refill + normalize
import bpy,sys,json,collections
from mathutils import Vector
from mathutils.geometry import intersect_point_line as ipl
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]
W='/workspace/project2/bianca_repair/work/'; BN=json.load(open(W+'bones.json'))
H=lambda n:Vector(BN[n][0]); T=lambda n:Vector(BN[n][1])
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
def seg(n): b=n.replace('mixamorig:',''); return (H(b),T(b)) if b in BN else None
def sd(p,s):
    a,b=s; u=min(1,max(0,ipl(p,a,b)[1])); return (p-(a+(b-a)*u)).length
LEG=lambda s:['mixamorig:'+s+k for k in ('UpLeg','Leg','Foot','ToeBase','Toe_End')]
legL,legR=set(LEG('Left')),set(LEG('Right'))
segL=[seg(n) for n in legL if seg(n)]; segR=[seg(n) for n in legR if seg(n)]
hipz=H('Hips').z; crotch=0.56
deform=[n for n in VG.values() if seg(n)]
c=collections.Counter()
for v in me.vertices:
    p=v.co; ws={VG[g.group]:g.weight for g in v.groups}
    if not ws: continue
    drop=set()
    if p.z>hipz+0.10: drop|={n for n in ws if n in legL|legR}; c['leg_above_hip']+=len(drop)
    if p.z<0.50:
        dl=min(sd(p,s) for s in segL); dr=min(sd(p,s) for s in segR)
        bad=legR if dl<dr else legL
        k={n for n in ws if n in bad}; drop|=k; c['cross_leg']+=len(k)
    # generic: far bones (skip hand/finger chain: handled by b12/b12b)
    ds={n:sd(p,seg(n)) for n in ws if seg(n)}
    if ds:
        dmin=min(sd(p,seg(n)) for n in deform)
        k={n for n,d in ds.items() if d>dmin+0.12 and 'Hand' not in n}; drop|=k; c['far']+=len(k)
    if drop and len(drop)<len(ws):
        for n in drop: o.vertex_groups[n].remove([v.index])
    elif drop:
        c['all_dropped']+=1
        for n in drop: o.vertex_groups[n].remove([v.index])
# refill empties by BFS
adj=collections.defaultdict(list)
for e in me.edges: a,b=e.vertices; adj[a].append(b); adj[b].append(a)
unw=[v.index for v in me.vertices if not v.groups]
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
        for g in me.vertices[got].groups: o.vertex_groups[g.group].add([i],g.weight,'REPLACE')
bpy.context.view_layer.objects.active=o
for x in bpy.context.scene.objects: x.select_set(x==o)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
c['refilled']=len(unw); c['unweighted_after']=sum(1 for v in me.vertices if not v.groups)
print('SANITY',json.dumps(c))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
