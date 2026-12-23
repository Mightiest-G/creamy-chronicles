# Dump the base-colour texture (PNG) + zone face UVs (npz) for offline inspection/editing. Read-only on the blend.
import bpy, numpy as np, os
b=bpy.data.objects['char_maya']; me=b.data
Z=np.load('/workspace/project2/maya_repair/work/g2/logs/body_base.npz'); f=Z['f']; u=Z['u']; cr=Z['crotch']
B=[float(x) for x in os.environ['BOX'].split(',')]
im=bpy.data.images['m10_basecolor_g3']; W,H=im.size
px=np.empty(W*H*4,np.float32); im.pixels.foreach_get(px); px=px.reshape(H,W,4)
np.save(os.environ['OUTPX'],(np.clip(px,0,1)*255).astype(np.uint8))
P=np.array([tuple(b.matrix_world@v.co) for v in me.vertices]); d=P-cr
fw=d@f*1000; sd=d@u*1000; z=(P[:,2]-cr[2]+0.529)*1000
inb=(fw>B[0])&(fw<B[1])&(sd>B[2])&(sd<B[3])&(z>B[4])&(z<B[5])
uv=me.uv_layers.active.data; tris=[]
for p in me.polygons:
    if all(inb[i] for i in p.vertices):
        L=[uv[li].uv[:] for li in range(p.loop_start,p.loop_start+p.loop_total)]
        for k in range(1,len(L)-1): tris.append([L[0],L[k],L[k+1]])
np.save(os.environ['OUTUV'],np.array(tris,np.float32)); print('zone tris',len(tris),'tex',W,H)
