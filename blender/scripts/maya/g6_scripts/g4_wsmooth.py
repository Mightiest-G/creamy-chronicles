# smooth bone weights in the right-armpit pocket zone (welded/fill area) so the fill moves with neighbours
import bpy, bmesh, numpy as np, os
body=bpy.data.objects['char_maya']; me=body.data
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
MW=body.matrix_world
bones={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:')}
bm=bmesh.new(); bm.from_mesh(me); dl=bm.verts.layers.deform.active
P=np.array([tuple(MW@v.co) for v in bm.verts]); d=P-cr
fw=d@f*1000; sd=d@u*1000; z=(P[:,2]-cr[2]+0.529)*1000
M=float(os.environ.get('MARG','10')); IT=int(os.environ.get('IT','12'))
B=[float(x) for x in os.environ.get('BOX','-42,32,72,92,692,738').split(',')]
def w(i):
    dx=max(0,B[0]-fw[i],fw[i]-B[1]); dy=max(0,B[2]-sd[i],sd[i]-B[3]); dz=max(0,B[4]-z[i],z[i]-B[5])
    return max(0,1-np.sqrt(dx*dx+dy*dy+dz*dz)/M)
Z_=[(v,w(v.index)) for v in bm.verts]; Z_=[(v,x) for v,x in Z_ if x>0]
print('weight-smooth verts',len(Z_))
def bw(v): return {g:x for g,x in v[dl].items() if g in bones}
for it in range(IT):
    new={}
    for v,x in Z_:
        acc={}
        nb=[e.other_vert(v) for e in v.link_edges]
        for n in nb:
            for g,val in bw(n).items(): acc[g]=acc.get(g,0)+val/len(nb)
        cur=bw(v); keys=set(acc)|set(cur)
        mix={g:(1-0.6*x)*cur.get(g,0)+0.6*x*acc.get(g,0) for g in keys}
        new[v]=mix
    for v,mix in new.items():
        top=sorted(mix.items(),key=lambda t:-t[1])[:4]; s=sum(t[1] for t in top)
        for g in list(v[dl].keys()):
            if g in bones: del v[dl][g]
        for g,val in top:
            if val>1e-4: v[dl][g]=val/s
bm.to_mesh(me); me.update()
bpy.ops.wm.save_as_mainfile(filepath=os.environ['OUT']); print('SAVED')
