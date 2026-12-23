# B12f: restore flattened lateral hip: per 1 cm slice, push the less-wide side out (parabolic over its lateral band) to match the other side's width
import bpy,bmesh,sys,json,collections
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[0],A[1]; Z0,Z1,BAND=0.60,0.96,0.035
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; VG={g.index:g.name for g in o.vertex_groups}
def anyarm(v): return sum(g.weight for g in v.groups if any(k in VG[g.group] for k in ('Hand','ForeArm','RightArm','LeftArm')))
isarm=[anyarm(v)>0.01 for v in me.vertices]
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
S=collections.defaultdict(list)
for v in bm.verts:
    if not isarm[v.index] and Z0-0.01<v.co.z<Z1+0.01: S[round(v.co.z*100)].append(v)
info={}
for k,vs in S.items():
    eL=max(v.co.x for v in vs); eR=-min(v.co.x for v in vs)
    info[k]=(eL,eR)
# smooth the per-slice deficit along z (3-slice median) to avoid steps
ks=sorted(info)
D={}
for k in ks:
    eL,eR=info[k]; D[k]=eL-eR   # >0: right side narrower
Ds={k:sorted([D.get(k-1,D[k]),D[k],D.get(k+1,D[k])])[1] for k in ks}
moved=0; mx=0; log=[]
for k in ks:
    d=Ds[k]
    if abs(d)<0.002: continue
    sgn=-1 if d>0 else 1   # side to push: x<0 if right narrower
    ext=info[k][1] if d>0 else info[k][0]
    band=[v for v in S[k] if sgn*v.co.x>ext-BAND]
    if len(band)<3: continue
    y0=min(v.co.y for v in band); y1=max(v.co.y for v in band); ym=(y0+y1)/2; hw=max((y1-y0)/2,1e-3)
    log.append((k,round(d*1000,1),len(band)))
    for v in band:
        z=v.co.z; zf=min(1,(z-Z0)/0.05,(Z1-z)/0.05); zf=max(0,zf); zf=zf*zf*(3-2*zf)
        u=(v.co.y-ym)/hw; a=max(0,1-u*u)
        b=(sgn*v.co.x-(ext-BAND))/BAND; b=b*b*(3-2*b)
        off=abs(d)*a*b*zf
        v.co.x+=sgn*off; moved+=1; mx=max(mx,off)
reg=set(v.index for k in ks for v in S[k])
nb={i:[e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges] for i in reg}
for it in range(10):
    lam=0.5 if it%2==0 else -0.53; new={}
    for i in reg:
        v=bm.verts[i]; c=sum((bm.verts[j].co for j in nb[i]),Vector())/len(nb[i]); new[i]=v.co+(c-v.co)*lam*0.6
    for i,c in new.items(): bm.verts[i].co=c
bm.to_mesh(me); bm.free()
print('BULGE',json.dumps(dict(moved=moved,max_mm=round(mx*1000,1),slices=log)))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
