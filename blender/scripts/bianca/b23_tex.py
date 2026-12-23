# B23 step 1: albedo-only lift of remaining dark texels on the left inner thigh /
# crease notch (local-donor mid-tone, feathered). Starts from the packed B22 map.
# Does not touch geometry, normals, or corr_idle_front. Args: src out.
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
LO=float(os.environ.get('LO','0.405'))  # lift leftover mid-dark, not already-mid 0.427
RAD=int(os.environ.get('RAD','12'))
FEA=float(os.environ.get('FEA','2.4'))
X0=-0.0195
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
R=np.array([v.co[:] for v in me.vertices])
# left inner thigh (her left = +X) just below the groin, plus the crease notch walls
# slightly wider than B22 so the leftover speck island is included
sel=(np.abs(R[:,0]-X0)<0.085)&(R[:,2]>0.52)&(R[:,2]<0.70)&(R[:,1]<0.05)
# emphasise her left inner thigh
selL=(R[:,0]>X0-0.01)&(R[:,0]<X0+0.08)&(R[:,2]>0.52)&(R[:,2]<0.68)&(R[:,1]<0.045)
sel=sel|selL
me.calc_loop_triangles()
uv=np.zeros(len(me.loops)*2); me.uv_layers['UVMap'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
mat=me.materials[0]
img=[n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name][0]
W_,H_=img.size
px=np.empty(W_*H_*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H_,W_,4)
print('SRC', img.name, W_, H_, 'lum med', float((px[...,:3]@np.array([0.3,0.59,0.11])).mean()))
lum=(px[...,:3]@np.array([0.3,0.59,0.11],np.float32)).astype(np.float32)
mask=np.zeros((H_,W_),bool)
TRI=[]
for t in me.loop_triangles:
    if t.material_index!=0: continue
    vs=list(t.vertices)
    if sel[vs].sum()<2: continue
    Puv=uv[list(t.loops)]
    # skip UV-span outliers that would flood the atlas
    if np.linalg.norm(Puv.max(0)-Puv.min(0))>0.04: continue
    TRI.append((vs,list(t.loops)))
for vs,ls in TRI:
    Puv=uv[ls]*np.array([W_,H_])
    x0,y0=np.floor(Puv.min(0)).astype(int); x1,y1=np.ceil(Puv.max(0)).astype(int)
    x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,W_-1),min(y1,H_-1)
    if x1<x0 or y1<y0: continue
    X,Y=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5); Q=np.stack([X.ravel(),Y.ravel()],1)
    T=np.array([[Puv[0,0]-Puv[2,0],Puv[1,0]-Puv[2,0]],[Puv[0,1]-Puv[2,1],Puv[1,1]-Puv[2,1]]])
    if abs(np.linalg.det(T))<1e-12: continue
    l12=np.linalg.solve(T,(Q-Puv[2]).T).T; b=np.column_stack([l12,1-l12.sum(1)])
    ins=(b>=-0.05).all(1)
    if not ins.any(): continue
    q=np.clip((Q[ins]-0.5).astype(int),0,[W_-1,H_-1]); mask[q[:,1],q[:,0]]=True
dil=mask.copy()
for _ in range(3):
    dil=dil|np.roll(dil,1,0)|np.roll(dil,-1,0)|np.roll(dil,1,1)|np.roll(dil,-1,1)
# used dark in the island, plus near-black / mid-dark padding next to it
core=(mask&(lum<LO))|(dil&(~mask)&(lum<0.36))
# grow the lift to the whole soft blotch (avoids a darker ring around a lifted centre)
grow=core.copy()
for _ in range(8):
    grow=grow|np.roll(grow,1,0)|np.roll(grow,-1,0)|np.roll(grow,1,1)|np.roll(grow,-1,1)
bad=core|(grow&mask&(lum<0.422))|(grow&dil&(lum<0.40))
print('TEX23 tris',len(TRI),'mask',int(mask.sum()),'bad',int(bad.sum()),
      'bad lum min/med', (round(float(lum[bad].min()),3), round(float(np.median(lum[bad])),3)) if bad.any() else None)
inp=px[...,:3].copy()
ys,xs=np.where(bad)
nfix=0
for y,x in zip(ys,xs):
    y0,y1=max(0,y-RAD),min(H_,y+RAD+1); x0,x1=max(0,x-RAD),min(W_,x+RAD+1)
    patch=px[y0:y1,x0:x1,:3]; pl=lum[y0:y1,x0:x1]; pm=mask[y0:y1,x0:x1]
    good=pm&(pl>=0.415)  # surrounding mid-tone donors
    if good.sum()<8:
        y0,y1=max(0,y-RAD*2),min(H_,y+RAD*2+1); x0,x1=max(0,x-RAD*2),min(W_,x+RAD*2+1)
        patch=px[y0:y1,x0:x1,:3]; pl=lum[y0:y1,x0:x1]; pm=mask[y0:y1,x0:x1]
        good=pm&(pl>=0.415)
        if not good.any():
            continue
    gl=pl[good]
    lo,hi=np.percentile(gl,[25,75])
    mid=good&(pl>=lo)&(pl<=hi)
    if not mid.any(): mid=good
    donor=np.median(patch[mid],0)
    # lift toward donor (stronger on darker texels, never past donor)
    old=px[y,x,:3]
    ol=(old@[0.3,0.59,0.11])
    t=np.clip((LO-ol)/max(LO-0.15,1e-3), 0.88, 0.98)  # strong lift toward mid-tone
    inp[y,x]=old*(1-t)+donor*t
    nfix+=1
print('TEX23 lifted',nfix)
w=bad.astype(np.float32)
for _ in range(max(3,int(round(FEA*3)))):
    w=(4*w + np.roll(w,1,0)+np.roll(w,-1,0)+np.roll(w,1,1)+np.roll(w,-1,1))/8
w=np.clip(w,0,1)*dil.astype(np.float32)
new=px.copy()
new[...,:3]=px[...,:3]*(1-w[...,None])+inp*w[...,None]
if bad.any():
    print('TEX23 feather max/mean on dil', round(float(w[dil].max()),3), round(float(w[dil].mean()),3),
          'lum of old-bad now', round(float((new[...,:3]@np.array([0.3,0.59,0.11],np.float32))[bad].mean()),3),
          'min', round(float((new[...,:3]@np.array([0.3,0.59,0.11],np.float32))[bad].min()),3))
dst=bpy.data.images.new('bianca23_basecolor_2k',width=W_,height=H_,alpha=True)
dst.pixels.foreach_set(new.ravel()); dst.pack()
try:
    os.makedirs('/workspace/project2/bianca_repair/work/tex', exist_ok=True)
    dst.filepath_raw='/workspace/project2/bianca_repair/work/tex/bianca23_basecolor_2k.png'
    dst.file_format='PNG'; dst.save()
    print('SAVEDPNG', dst.filepath_raw)
except Exception as e:
    print('SAVEIMG',e)
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name:
        print('TEX swap', n.image.name,'->',dst.name)
        n.image=dst
# rest zeros, do not touch shape-key values as stored
arm=bpy.data.objects['Bianca_Rig']
arm.animation_data.action=None
for t in arm.animation_data.nla_tracks: t.mute=True
for pb in arm.pose.bones: pb.matrix_basis.identity()
pb=arm.pose.bones['weapon_r']
for k in list(pb.keys()):
    if str(k).startswith('corr'): pb[k]=0.0
if me.shape_keys:
    for kb in me.shape_keys.key_blocks: kb.value=0.0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
