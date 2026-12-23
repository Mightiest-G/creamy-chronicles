# B22 albedo-only: redo the crease recolour from the pre-B21 map (bianca18).
# Donor is the local mid-tone of neighbouring used texels (not a global light skin 0.427).
# Soft-feathered blend, no flat blocks. Covers remaining dark specks / atlas bleed in the same patch.
# Does not touch the normal map or rewrite the groin fill. Args: src out.
import bpy,sys,os,numpy as np
from pathlib import Path
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
LO=float(os.environ.get('LO','0.28'))  # only true dark outliers / bleed, not crease mid-tone
RAD=int(os.environ.get('RAD','10'))
FEA=float(os.environ.get('FEA','1.6'))  # gaussian feather sigma in px
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices])
# slightly tighter than B21 so we don't wander into unrelated charts
sel=(np.abs(R[:,0]-X0)<0.08)&(R[:,2]>0.54)&(R[:,2]<0.74)&(R[:,1]<0.04)
me.calc_loop_triangles()
uv=np.zeros(len(me.loops)*2); me.uv_layers['UVMap'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
# start from bianca18 (pre-B21 recolour), loaded through Blender so pixel order matches
src_png='/workspace/project2/bianca_repair/work/tex/bianca18_basecolor_2k.png'
img18=bpy.data.images.load(src_png, check_existing=False)
W_,H_=img18.size
px=np.empty(W_*H_*4,np.float32)
img18.pixels.foreach_get(px)
px=px.reshape(H_,W_,4)
print('SRC18', W_, H_, 'lum med', float((px[...,:3]@np.array([0.3,0.59,0.11])).mean()))
lum=(px[...,:3]@np.array([0.3,0.59,0.11],np.float32)).astype(np.float32)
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
# 2 px dilate for filter bleed only
dil=mask.copy()
for _ in range(2):
    dil=dil|np.roll(dil,1,0)|np.roll(dil,-1,0)|np.roll(dil,1,1)|np.roll(dil,-1,1)
# bad: used texels that are true dark outliers, plus near-black padding next to the island
bad=(mask&(lum<LO))|(dil&(~mask)&(lum<0.20))
print('SPECK2 tris',len(TRI),'mask',int(mask.sum()),'bad',int(bad.sum()),
      'bad lum min/med', (round(float(lum[bad].min()),3), round(float(np.median(lum[bad])),3)) if bad.any() else None)
# inpaint color buffer
inp=px[...,:3].copy()
ys,xs=np.where(bad)
nfix=0
for y,x in zip(ys,xs):
    y0,y1=max(0,y-RAD),min(H_,y+RAD+1); x0,x1=max(0,x-RAD),min(W_,x+RAD+1)
    patch=px[y0:y1,x0:x1,:3]; pl=lum[y0:y1,x0:x1]; pm=mask[y0:y1,x0:x1]
    # local mid-tone donors: in-mask, not themselves bad-dark, within the local p20-p80 lum band
    good=pm&(pl>=LO)
    if good.sum()<8:
        # wider
        y0,y1=max(0,y-RAD*2),min(H_,y+RAD*2+1); x0,x1=max(0,x-RAD*2),min(W_,x+RAD*2+1)
        patch=px[y0:y1,x0:x1,:3]; pl=lum[y0:y1,x0:x1]; pm=mask[y0:y1,x0:x1]
        good=pm&(pl>=LO)
        if not good.any():
            continue
    # restrict to local mid-tone (p25-p75 of good lum in the window)
    gl=pl[good]
    lo,hi=np.percentile(gl,[25,75])
    mid=good&(pl>=lo)&(pl<=hi)
    if not mid.any(): mid=good
    inp[y,x]=np.median(patch[mid],0)
    nfix+=1
print('SPECK2 inpainted',nfix,'local-median mid-tone')
# feather: weight 1 on bad, several neighbor averages ~ soft gaussian, blend
w=bad.astype(np.float32)
for _ in range(max(3,int(round(FEA*3)))):
    w=(4*w + np.roll(w,1,0)+np.roll(w,-1,0)+np.roll(w,1,1)+np.roll(w,-1,1))/8
w=np.clip(w,0,1)
# do not paint far outside the dilated island
w=w*dil.astype(np.float32)
new=px.copy()
new[...,:3]=px[...,:3]*(1-w[...,None])+inp*w[...,None]
print('SPECK2 feather max/mean on dil', round(float(w[dil].max()),3), round(float(w[dil].mean()),3),
      'lum of old-bad now', round(float((new[...,:3]@np.array([0.3,0.59,0.11],np.float32))[bad].mean()),3) if bad.any() else 0)
# pack
dst=bpy.data.images.new('bianca22_basecolor_2k',width=W_,height=H_,alpha=True)
dst.pixels.foreach_set(new.ravel()); dst.pack()
try:
    dst.filepath_raw='//tex/bianca22_basecolor_2k.png'; dst.file_format='PNG'; dst.save()
except Exception as e:
    print('SAVEIMG',e)
mat=me.materials[0]
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name:
        print('TEX swap', n.image.name,'->',dst.name)
        n.image=dst
# rest zeros
arm=bpy.data.objects['Bianca_Rig']
arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=True
for pb in arm.pose.bones: pb.matrix_basis.identity()
pb=arm.pose.bones['weapon_r']
for k in list(pb.keys()):
    if str(k).startswith('corr'): pb[k]=0.0
for kb in me.shape_keys.key_blocks: kb.value=0.0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
