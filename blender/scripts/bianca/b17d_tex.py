# B17 step 4b: feather the base-color and normal textures across the right-hip patch seams.
# Low-frequency correction on the surface (not in UV space, the UVs are fragmented): sample each texture at the vertices of the smoothed zone
# (hipsmooth17 weight), Laplacian-smooth those vertex samples over the mesh, and add the (smoothed - original) difference, barycentrically
# interpolated and weighted, to every texel of the zone's triangles. Texture detail is kept; seams/steps are blended. New PNGs are packed.
# Args: src out   env ITS (default 40)
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]; ITS=int(os.environ.get('ITS','40'))
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; nv=len(me.vertices)
w=np.zeros(nv); me.attributes['hipsmooth17'].data.foreach_get('value',w)
E=np.array([e.vertices[:] for e in me.edges]); nbr=[[] for _ in range(nv)]
for a,b in E: nbr[a].append(b); nbr[b].append(a)
NB=[np.array(n) for n in nbr]
# widen + soften weight 2 rings
for _ in range(2): w=np.maximum(w,np.array([w[n].max()*0.6 if len(n) else 0 for n in NB]))
me.calc_loop_triangles()
uv=np.zeros(len(me.loops)*2); me.uv_layers['UVMap'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
TRI=[(t.vertices[:],t.loops[:]) for t in me.loop_triangles if t.material_index==0 and w[list(t.vertices)].max()>0.02]
zone=np.zeros(nv,bool)
for vs,ls in TRI: zone[list(vs)]=True
ZV=np.where(zone)[0]; print('TEX tris',len(TRI),'zone verts',len(ZV))
mat=me.materials[0]; imgs={n.image.name:n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image}
def load(img):
    W_,H_=img.size; px=np.empty(W_*H_*4,np.float32); img.pixels.foreach_get(px); return px.reshape(H_,W_,4),W_,H_
def blur(a,k=3):
    out=a.copy()
    for ax in (0,1):
        acc=np.zeros_like(out)
        for s in range(-k,k+1): acc+=np.roll(out,s,axis=ax)
        out=acc/(2*k+1)
    return out
res={}
for key in ('basecolor','normal'):
    img=[i for n,i in imgs.items() if key in n][0]; px,W_,H_=load(img); bl=blur(px[...,:3])
    # vertex samples: average of corner samples (blurred image, nearest texel)
    cs=np.zeros((nv,3)); cn=np.zeros(nv)
    for vs,ls in TRI:
        for v,l in zip(vs,ls):
            x=int(np.clip(uv[l,0]*W_,0,W_-1)); y=int(np.clip(uv[l,1]*H_,0,H_-1)); cs[v]+=bl[y,x]; cn[v]+=1
    c=cs/np.maximum(cn,1)[:,None]; s=c.copy()
    for it in range(ITS):
        avg=np.array([s[NB[i][zone[NB[i]]]].mean(0) if zone[NB[i]].any() else s[i] for i in ZV]); s[ZV]+=0.5*w[ZV,None]*(avg-s[ZV])
    d=(s-c)*w[:,None]
    if key=='normal': d[:]=0   # tangent space differs per UV island: no cross-surface averaging for the normal map, only the local high-pass clamp below
    new=px.copy(); touched=0; wt=np.zeros((H_,W_),np.float32)
    for vs,ls in TRI:
        P=uv[list(ls)]*np.array([W_,H_]); x0,y0=np.floor(P.min(0)).astype(int); x1,y1=np.ceil(P.max(0)).astype(int)
        x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,W_-1),min(y1,H_-1)
        if x1<x0 or y1<y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5); Q=np.stack([X.ravel(),Y.ravel()],1)
        T=np.array([[P[0,0]-P[2,0],P[1,0]-P[2,0]],[P[0,1]-P[2,1],P[1,1]-P[2,1]]])
        if abs(np.linalg.det(T))<1e-9: continue
        l12=np.linalg.solve(T,(Q-P[2]).T).T; b=np.column_stack([l12,1-l12.sum(1)])
        ins=(b>=-0.02).all(1)
        if not ins.any(): continue
        b=np.clip(b[ins],0,1); b/=b.sum(1,keepdims=True); q=(Q[ins]-0.5).astype(int)
        dv=b@d[list(vs)]
        new[q[:,1],q[:,0],:3]=px[q[:,1],q[:,0],:3]+dv; touched+=len(q); wt[q[:,1],q[:,0]]=np.maximum(wt[q[:,1],q[:,0]],b@w[list(vs)])
    # thin seam lines baked into the texture: clamp the high-pass amplitude inside the zone (pores are low amplitude, seam lines high)
    TH=float(os.environ.get('TH_'+key,'0.025' if key=='basecolor' else '0.08')); K=int(os.environ.get('HPK','4'))
    lo=blur(new[...,:3],K); hp=new[...,:3]-lo; cl=lo+np.clip(hp,-TH,TH); ww=np.clip(wt*1.5,0,1)[...,None]
    new[...,:3]=new[...,:3]*(1-ww)+cl*ww
    if key=='normal':
        n3=new[...,:3]*2-1; n3/=np.maximum(np.linalg.norm(n3,axis=2,keepdims=True),1e-6); new[...,:3]=n3*0.5+0.5
    new[...,:3]=np.clip(new[...,:3],0,1)
    print('TEX',key,'texels',touched,'max change',round(float(np.abs(new-px).max()),3))
    nm='bianca17_%s_2k'%key; ni=bpy.data.images.new(nm,W_,H_,alpha=True,float_buffer=False); ni.colorspace_settings.name=img.colorspace_settings.name
    ni.pixels.foreach_set(new.ravel()); ni.filepath_raw='/workspace/project2/bianca_repair/work/tex/%s.png'%nm; ni.file_format='PNG'; ni.save(); ni.pack()
    for n in mat.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image==img: n.image=ni
    res[key]=ni.name
print('TEX swapped',res)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
