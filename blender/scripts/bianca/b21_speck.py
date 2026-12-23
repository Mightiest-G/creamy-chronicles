# B21 step 2: albedo-only recolour of dark jagged crease speckles. Does not touch the normal map or the
# already-repaired groin fill, except to replace dark outlier texels (and 3 px of atlas-bleed padding)
# with the neighbouring skin tone. Args: src out. Env LO (lum below this is a speckle, default 0.36),
# SKIN band for the donor colour, RAD in texels.
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
LO=float(os.environ.get('LO','0.36')); SK0=float(os.environ.get('SK0','0.39')); SK1=float(os.environ.get('SK1','0.46'))
RAD=int(os.environ.get('RAD','8')); X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices])
sel=(np.abs(R[:,0]-X0)<0.085)&(R[:,2]>0.52)&(R[:,2]<0.76)&(R[:,1]<0.04)
me.calc_loop_triangles()
uv=np.zeros(len(me.loops)*2); me.uv_layers['UVMap'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
mat=me.materials[0]
img=[n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name][0]
W_,H_=img.size; px=np.empty(W_*H_*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H_,W_,4)
lum=(px[...,:3]@np.array([0.3,0.59,0.11])).astype(np.float32)
mask=np.zeros((H_,W_),bool)
TRI=[(t.vertices[:],t.loops[:]) for t in me.loop_triangles if t.material_index==0 and sel[list(t.vertices)].sum()>=2]
for vs,ls in TRI:
    P=uv[list(ls)]*np.array([W_,H_]); x0,y0=np.floor(P.min(0)).astype(int); x1,y1=np.ceil(P.max(0)).astype(int)
    x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,W_-1),min(y1,H_-1)
    if x1<x0 or y1<y0: continue
    X,Y=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5); Q=np.stack([X.ravel(),Y.ravel()],1)
    T=np.array([[P[0,0]-P[2,0],P[1,0]-P[2,0]],[P[0,1]-P[2,1],P[1,1]-P[2,1]]])
    if abs(np.linalg.det(T))<1e-12: continue
    l12=np.linalg.solve(T,(Q-P[2]).T).T; b=np.column_stack([l12,1-l12.sum(1)])
    ins=(b>=-0.05).all(1)
    if not ins.any(): continue
    q=np.clip((Q[ins]-0.5).astype(int),0,[W_-1,H_-1]); mask[q[:,1],q[:,0]]=True
# dilate for filter bleed / atlas padding
dil=mask.copy()
for _ in range(3):
    dil=dil|np.roll(dil,1,0)|np.roll(dil,-1,0)|np.roll(dil,1,1)|np.roll(dil,-1,1)
bad=(mask&(lum<LO))|(dil&(lum<0.28)&~mask)
print('SPECK tris',len(TRI),'mask px',int(mask.sum()),'bad',int(bad.sum()),'bad lum min/median',round(float(lum[bad].min()) if bad.any() else 0,3),round(float(np.median(lum[bad])) if bad.any() else 0,3))
# donor: mask texels in the skin band
donor=mask&(lum>=SK0)&(lum<=SK1)
print('SPECK donors',int(donor.sum()),'donor lum median',round(float(np.median(lum[donor])),3) if donor.any() else None)
new=px.copy(); ys,xs=np.where(bad)
nfix=0
for y,x in zip(ys,xs):
    y0,y1=max(0,y-RAD),min(H_,y+RAD+1); x0,x1=max(0,x-RAD),min(W_,x+RAD+1)
    patch=new[y0:y1,x0:x1,:3]; pl=lum[y0:y1,x0:x1]; pm=donor[y0:y1,x0:x1]
    if not pm.any():
        # fallback: any mask pixel in a wider window with reasonable lum
        y0,y1=max(0,y-RAD*2),min(H_,y+RAD*2+1); x0,x1=max(0,x-RAD*2),min(W_,x+RAD*2+1)
        patch=new[y0:y1,x0:x1,:3]; pl=lum[y0:y1,x0:x1]; pm=mask[y0:y1,x0:x1]&(pl>=SK0)
        if not pm.any(): continue
    new[y,x,:3]=np.median(patch[pm],0); nfix+=1
print('SPECK recoloured',nfix)
# write a new packed image and swap the node
dst=bpy.data.images.new('bianca21_basecolor_2k',width=W_,height=H_,alpha=True)
dst.pixels.foreach_set(new.ravel()); dst.pack(); dst.filepath='//tex/bianca21_basecolor_2k.png'
# save a file copy too
try:
    import os
    os.makedirs('tex',exist_ok=True)
    # blender save
    dst.filepath_raw='//tex/bianca21_basecolor_2k.png'; dst.file_format='PNG'; dst.save()
except Exception as e:
    print('SAVEIMG',e)
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name:
        n.image=dst; print('TEX swapped',n.name)
# also dump a before/after crop of the worst area for debug
np.save('/tmp/b21/speck_mask.npy', np.stack([mask,bad,donor]))
print('SPECK done lum now min in old-bad', round(float((new[...,:3]@np.array([0.3,0.59,0.11]))[bad].min()),3) if bad.any() else 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
