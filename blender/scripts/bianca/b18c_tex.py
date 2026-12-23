# B18 steps 3/4: texture repaint.
#  (a) Groin: replace the dark, smeared vulva bake with a clean skin bake.
#      - Per-vertex colour samples are harmonically filled from the ring of skin around the zone.
#      - The result is written back to every texel of the zone's triangles (barycentric), plus the original high-pass clamped to +-TH (pores only).
#      - The normal map in the zone is blended toward its own low-pass. This removes the smeared streak detail; the slit shape comes from the geometry.
#  (b) Specks: in the hip and upper-glute boxes, texels darker than their local blur by more than SPK are replaced by the blur (dilated by 1 px).
# Args: src out
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195; TH=float(os.environ.get('TH','0.012')); SPK=float(os.environ.get('SPK','0.06'))
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; nv=len(me.vertices)
R=np.array([v.co[:] for v in me.vertices])
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
GZ=[float(x) for x in os.environ.get('GZ','0.030,0.675,0.835,0.03').split(',')]
dx,z0,z1,yb=GZ
XC=float(os.environ.get('XC','0.0'))
wg=ss((dx-np.abs(R[:,0]-XC))/0.012)*ss((R[:,2]-z0)/0.012)*ss((z1-R[:,2])/0.012)*ss((yb-R[:,1])/0.012)
E=np.array([e.vertices[:] for e in me.edges]); nbr=[[] for _ in range(nv)]
for a,b in E: nbr[a].append(b); nbr[b].append(a)
NB=[np.array(n) for n in nbr]
me.calc_loop_triangles()
uv=np.zeros(len(me.loops)*2); me.uv_layers['UVMap'].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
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
def raster(TRI,W_,H_,fn):
    for vs,ls in TRI:
        P=uv[list(ls)]*np.array([W_,H_]); x0,y0=np.floor(P.min(0)).astype(int); x1,y1=np.ceil(P.max(0)).astype(int)
        x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,W_-1),min(y1,H_-1)
        if x1<x0 or y1<y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5); Q=np.stack([X.ravel(),Y.ravel()],1)
        T=np.array([[P[0,0]-P[2,0],P[1,0]-P[2,0]],[P[0,1]-P[2,1],P[1,1]-P[2,1]]])
        if abs(np.linalg.det(T))<1e-12: continue
        l12=np.linalg.solve(T,(Q-P[2]).T).T; b=np.column_stack([l12,1-l12.sum(1)])
        ins=(b>=-0.03).all(1)
        if not ins.any(): continue
        b=np.clip(b[ins],0,1); b/=b.sum(1,keepdims=True); q=np.clip((Q[ins]-0.5).astype(int),0,[W_-1,H_-1])
        fn(vs,q,b)
wide=wg.copy()
for _ in range(3): wide=np.maximum(wide,np.array([wide[n].max()*0.999 if len(n) else 0 for n in NB]))
TRI=[(t.vertices[:],t.loops[:]) for t in me.loop_triangles if t.material_index==0 and wide[list(t.vertices)].max()>0.01]
zone=np.zeros(nv,bool)
for vs,ls in TRI: zone[list(vs)]=True
print('GROIN tris',len(TRI),'zone verts',int(zone.sum()),'core',int((wg>0.99).sum()))
out={}
for key in ('basecolor','normal'):
    img=[i for n,i in imgs.items() if key in n][0]; px,W_,H_=load(img); bl=blur(px[...,:3],3)
    new=px.copy(); wt=np.zeros((H_,W_),np.float32)
    if key=='basecolor':
        cs=np.zeros((nv,3)); cn=np.zeros(nv)
        for vs,ls in TRI:
            for v,l in zip(vs,ls):
                x=int(np.clip(uv[l,0]*W_,0,W_-1)); y=int(np.clip(uv[l,1]*H_,0,H_-1)); cs[v]+=bl[y,x]; cn[v]+=1
        c=cs/np.maximum(cn,1)[:,None]
        ring=zone&(wg<0.02); lum=c@np.array([0.3,0.59,0.11])
        print('GROIN ring lum median',round(float(np.median(lum[ring])),3),'core lum median',round(float(np.median(lum[wg>0.99])),3),'core min',round(float(lum[wg>0.99].min()),3))
        s=c.copy(); free=np.where(zone&(wg>0.02))[0]
        s[free]=np.median(c[ring],0)
        for it in range(600):
            s[free]=np.array([s[NB[i][zone[NB[i]]]].mean(0) for i in free])
        tgt=c+(s-c)*wg[:,None]
        hp=px[...,:3]-blur(px[...,:3],4); acc=np.zeros((H_,W_,3),np.float32)
        def fn(vs,q,b):
            ww=b@wg[list(vs)]; col=b@tgt[list(vs)]
            sel=ww>wt[q[:,1],q[:,0]]
            wt[q[sel,1],q[sel,0]]=ww[sel]; acc[q[sel,1],q[sel,0]]=col[sel]
        raster(TRI,W_,H_,fn)
        rep=acc+np.clip(hp,-TH,TH)
        m=wt[...,None]; new[...,:3]=px[...,:3]*(1-m)+rep*m
    else:
        def fn(vs,q,b):
            ww=b@wg[list(vs)]; sel=ww>wt[q[:,1],q[:,0]]; wt[q[sel,1],q[sel,0]]=ww[sel]
        raster(TRI,W_,H_,fn)
        lo=blur(px[...,:3],6); m=(wt*0.85)[...,None]; new[...,:3]=px[...,:3]*(1-m)+lo*m
        n3=new[...,:3]*2-1; n3/=np.maximum(np.linalg.norm(n3,axis=2,keepdims=True),1e-6); new[...,:3]=n3*0.5+0.5
    out[key]=[img,new,W_,H_]
    print('GROIN',key,'texels',int((wt>0.01).sum()),'max change',round(float(np.abs(new-px).max()),3))
img,new,W_,H_=out['basecolor']
boxes={'hipR':(-0.22,-0.04,-0.25,0.06,0.78,1.02),'hipL':(0.0,0.2,-0.25,0.06,0.78,1.02),'gluteL':(-0.01,0.22,0.02,0.3,0.80,1.05),'gluteR':(-0.24,-0.03,0.02,0.3,0.80,1.05)}
lo=blur(new[...,:3],5); W3=np.array([0.3,0.59,0.11],np.float32)
dark=((lo-new[...,:3])@W3)>SPK
for nm,(x0,x1,y0,y1,z0,z1) in boxes.items():
    inb=(R[:,0]>x0)&(R[:,0]<x1)&(R[:,1]>y0)&(R[:,1]<y1)&(R[:,2]>z0)&(R[:,2]<z1)
    T2=[(t.vertices[:],t.loops[:]) for t in me.loop_triangles if t.material_index==0 and inb[list(t.vertices)].all()]
    mask=np.zeros((H_,W_),bool)
    def fn(vs,q,b): mask[q[:,1],q[:,0]]=True
    raster(T2,W_,H_,fn)
    sp=dark&mask
    sp2=(sp|np.roll(sp,1,0)|np.roll(sp,-1,0)|np.roll(sp,1,1)|np.roll(sp,-1,1))&mask
    new[sp2,:3]=lo[sp2]
    print('SPECK',nm,'tris',len(T2),'texels',int(sp2.sum()))
for key,(img,nw,W_,H_) in out.items():
    nw[...,:3]=np.clip(nw[...,:3],0,1)
    nm='bianca18_%s_2k'%key; ni=bpy.data.images.new(nm,W_,H_,alpha=True,float_buffer=False); ni.colorspace_settings.name=img.colorspace_settings.name
    ni.pixels.foreach_set(nw.ravel()); ni.filepath_raw='/workspace/project2/bianca_repair/work/tex/%s.png'%nm; ni.file_format='PNG'; ni.save(); ni.pack()
    for n in mat.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image==img: n.image=ni
print('TEX swapped')
bpy.ops.wm.save_as_mainfile(filepath=OUT)
