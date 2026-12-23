# Hands: soften hard weight seams between bone pairs (e.g. Thumb1|Index1 web) by Laplacian smoothing of the bone
# weights within RINGS rings of the seam edges. Bone groups only; top-4 normalised; non-bone groups untouched.
import bpy, bmesh, os, re
b=bpy.data.objects['char_maya']; me=b.data; arm=bpy.data.objects['Armature']
bones={g.index for g in b.vertex_groups if g.name in arm.data.bones and g.name!='neutral_bone'}
nm={g.index:g.name for g in b.vertex_groups}
PAIRS=[tuple(p.split(':')) for p in os.environ.get('PAIRS','Thumb1:Index1').split(',')]
RINGS=int(os.environ.get('RINGS','2')); IT=int(os.environ.get('IT','8')); OUT=os.environ['OUT']
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); dl=bm.verts.layers.deform.active
def dom(v):
    w=[(g,x) for g,x in v[dl].items() if g in bones]; return max(w,key=lambda t:t[1])[0] if w else None
seam=set()
for e in bm.edges:
    a,c=e.verts; da,dc=dom(a),dom(c)
    if da is None or dc is None or da==dc: continue
    na,nc=nm[da],nm[dc]
    for p,q in PAIRS:
        if (na.endswith(p) and nc.endswith(q)) or (na.endswith(q) and nc.endswith(p)):
            if na[:14]==nc[:14] or True: seam.update([a,c])
print('seam verts',len(seam))
zone={v:0 for v in seam}; fr=list(seam)
for r in range(1,RINGS+1):
    nf=[]
    for v in fr:
        for e in v.link_edges:
            o=e.other_vert(v)
            if o not in zone: zone[o]=r; nf.append(o)
    fr=nf
print('zone verts',len(zone))
W={v:{g:x for g,x in v[dl].items() if g in bones} for v in bm.verts if v in zone}
for it in range(IT):
    new={}
    for v,r in zone.items():
        acc={}; nb=[e.other_vert(v) for e in v.link_edges]
        for o in nb:
            src=W.get(o) or {g:x for g,x in o[dl].items() if g in bones}
            for g,x in src.items(): acc[g]=acc.get(g,0)+x/len(nb)
        lam=0.5 if r<RINGS else 0.25
        mix={g:(1-lam)*W[v].get(g,0)+lam*acc.get(g,0) for g in set(W[v])|set(acc)}
        new[v]=mix
    W.update(new)
for v,mix in W.items():
    top=sorted(mix.items(),key=lambda t:-t[1])[:4]; s=sum(x for _,x in top) or 1
    for g in [g for g in v[dl].keys() if g in bones]: del v[dl][g]
    for g,x in top:
        if x>1e-4: v[dl][g]=x/s
bm.to_mesh(me); me.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT); print('SAVED')
