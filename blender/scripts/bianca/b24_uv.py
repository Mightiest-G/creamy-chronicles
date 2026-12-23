# B24 step 2: re-UV body chest/shoulder/breast/armpit faces that sample dark
# hair or padding (lum < 0.36) into neighbouring skin UVs (lum >= 0.41).
# Does not paint the hair island (that would punch holes in the hair).
# Also lifts a small darker smudge that already sits in a skin island
# (right-chest UV ~0.337,0.865, lum 0.319) back to mid-tone skin, and
# reports the right-breast UV / normal-map seam.
# Args: src out
import bpy,sys,os,numpy as np
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
X0=-0.0195
LO=0.36; SK=0.41
SKIN=np.array([153,94,69],np.float32)/255.0  # mid-tone packed skin
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data
mat=me.materials[0]
img=[n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'basecolor' in n.image.name.lower() or (n.type=='TEX_IMAGE' and n.image and 'color' in (n.image.name.lower()+((n.image.filepath or '').lower())))]
# more reliable pick
imgs=[]
for n in mat.node_tree.nodes:
    if n.type=='TEX_IMAGE' and n.image:
        imgs.append((n.image.name, n.image.filepath, n.image))
        print('TEX',n.image.name, n.image.filepath, n.image.size[:])
# prefer basecolor
img=None
for name,fp,im in imgs:
    if 'basecolor' in name.lower() or 'basecolor' in (fp or '').lower() or 'base_color' in name.lower():
        img=im; break
if img is None:
    img=imgs[0][2]
print('USING',img.name, img.filepath, img.size[:])

# also find normal map if packed
nmap=None
for name,fp,im in imgs:
    if 'normal' in name.lower() or 'normal' in (fp or '').lower():
        nmap=im; break
print('NMAP', nmap.name if nmap else None)

W_,H_=img.size
px=np.empty(W_*H_*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(H_,W_,4)
lum=(px[...,:3]@np.array([0.3,0.59,0.11],np.float32))
uvl=me.uv_layers['UVMap']
uv=np.zeros(len(me.loops)*2,np.float32); uvl.data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
loop_v=np.array([l.vertex_index for l in me.loops],np.int32)
R=np.array([v.co[:] for v in me.vertices],np.float64)

def sample(u,v):
    xs=np.clip(np.floor(np.asarray(u)*W_).astype(int),0,W_-1)
    ys=np.clip(np.floor(np.asarray(v)*H_).astype(int),0,H_-1)
    return lum[ys,xs]

# conservative body (not hair cap / braid / scalp)
# chest, breasts, shoulders, armpits, upper arms, upper back below the nape
body=(R[:,2]>1.08)&(R[:,2]<1.38)&(np.abs(R[:,0])<0.30)
# exclude nape/scalp-adjacent and hanging braid (back, high, often +X)
body &= ~((R[:,2]>1.34)&(R[:,1]>0.10))
body &= ~((R[:,2]>1.32)&(R[:,1]>0.08)&(R[:,0]>X0+0.02))
print('body verts',int(body.sum()))

cand=np.where(body[loop_v])[0]
sl=sample(uv[cand,0], uv[cand,1])
bad_m=sl<LO
bad=cand[bad_m]
good=cand[sl>=SK]
print('loops in body',len(cand),'bad',len(bad),'good',len(good),
      'bad lum min/med', (round(float(sl[bad_m].min()),3), round(float(np.median(sl[bad_m])),3)) if bad_m.any() else None)

new_uv=uv.copy()
nfix=nfb=n_same=n_r1=n_r2=0
if len(bad):
    good_of={}
    for li in good:
        good_of.setdefault(int(loop_v[li]), []).append(uv[li])
    NB=[[] for _ in range(len(me.vertices))]
    for e in me.edges:
        a,b=e.vertices; NB[a].append(b); NB[b].append(a)
    good_verts=np.array(sorted(good_of.keys()),np.int32) if good_of else np.zeros(0,np.int32)
    good_P=R[good_verts] if len(good_verts) else None
    for li in bad:
        vi=int(loop_v[li])
        if vi in good_of:
            new_uv[li]=np.median(good_of[vi],0); nfix+=1; n_same+=1; continue
        acc=[]
        for j in NB[vi]:
            if j in good_of: acc.extend(good_of[j])
        if acc:
            new_uv[li]=np.median(acc,0); nfix+=1; n_r1+=1; continue
        acc=[]
        for j in NB[vi]:
            for k in NB[j]:
                if k in good_of: acc.extend(good_of[k])
        if acc:
            new_uv[li]=np.median(acc,0); nfix+=1; n_r2+=1; continue
        if good_P is not None and len(good_verts):
            k=int(np.linalg.norm(good_P-R[vi],axis=1).argmin())
            # only use nearest if it's reasonably close (< 8 cm)
            if np.linalg.norm(good_P[k]-R[vi])<0.08:
                new_uv[li]=np.median(good_of[int(good_verts[k])],0); nfb+=1; nfix+=1
    uvl.data.foreach_set('uv', new_uv.ravel())
    sl2=sample(new_uv[bad,0], new_uv[bad,1])
    print('UV fixed',nfix,'same-vert',n_same,'r1',n_r1,'r2',n_r2,'nearest',nfb,
          'bad lum now min/med/p90',[round(float(x),3) for x in np.percentile(sl2,[0,50,90])],
          'still <LO',int((sl2<LO).sum()))
else:
    print('NO bad UVs in body region')

# --- paint the isolated darker smudge in a skin island (not hair) ---
# UV ~ (0.33-0.35, 0.85-0.87), lum 0.25-0.40, surrounded by 0.427 skin
# only touch texels that are already in a mid-brown range (not hair 0.07, not eyes)
painted=0
yy,xx=np.mgrid[0:H_,0:W_]
# region around the diagnosed smudge (blender v=0 at bottom, so y = v*H)
u0,u1,v0,v1=0.310,0.360,0.845,0.885
xs=np.where((xx/W_>=u0)&(xx/W_<=u1)&(yy/H_>=v0)&(yy/H_<=v1))
# also any small mid-dark islands fully surrounded by skin in the chest UV range
# keep this first patch tight
for y,x in zip(*xs):
    L=lum[y,x]
    if 0.20<=L<0.40:
        # only if neighborhood has mostly skin
        y0,y1=max(0,y-6),min(H_,y+7); x0,x1=max(0,x-6),min(W_,x+7)
        neigh=lum[y0:y1,x0:x1]
        if (neigh>=0.40).mean()>0.5:
            # feather toward skin
            t=np.clip((0.40-L)/0.20,0,1)  # stronger for darker
            px[y,x,:3]=px[y,x,:3]*(1-t)+SKIN*t
            painted+=1
if painted:
    lum=(px[...,:3]@np.array([0.3,0.59,0.11],np.float32))
    img.pixels.foreach_set(px.ravel())
    img.update()
    texdir='/workspace/project2/bianca_repair/work/tex'
    os.makedirs(texdir,exist_ok=True)
    outpng=os.path.join(texdir,'bianca24_basecolor_2k.png')
    # save via blender
    src_fp=img.filepath
    img.filepath_raw=outpng
    img.file_format='PNG'
    img.save()
    print('PAINTED smudge texels',painted,'wrote',outpng)
    # pack
    img.pack()
    print('PACKED',img.name,'packed',img.packed_file is not None)
else:
    print('PAINTED 0')

# --- right breast seam report ---
# edges whose two loops have a UV jump, on the right breast
rbreast=(R[:,0]<X0)&(R[:,0]>X0-0.16)&(R[:,2]>1.14)&(R[:,2]<1.32)&(R[:,1]<0.04)
# loop of each poly
# build vert-pair -> loop UVs
seams=0; seam_uv_gaps=[]; seam_pos=[]
# polygon loop ranges
for p in me.polygons:
    vs=list(p.vertices)
    if not any(rbreast[v] for v in vs): continue
    n=p.loop_total; s=p.loop_start
    for k in range(n):
        i1=s+k; i2=s+((k+1)%n)
        a,b=loop_v[i1],loop_v[i2]
        if not (rbreast[a] or rbreast[b]): continue
        gap=float(np.linalg.norm(new_uv[i1]-new_uv[i2]))
        # a UV seam on a short 3D edge
        elen=float(np.linalg.norm(R[a]-R[b]))
        if gap>0.02 and elen<0.03:
            seams+=1
            seam_uv_gaps.append(gap)
            seam_pos.append((R[a]+R[b])/2)
print('R breast UV-seams (uv gap>0.02 on short edges)',seams,
      'gap p50/max',[round(float(x),3) for x in np.percentile(seam_uv_gaps,[50,100])] if seam_uv_gaps else None)
if seam_pos:
    C=np.array(seam_pos)
    print('  seam midpoints bbox x',np.round(C[:,0].min(),3),np.round(C[:,0].max(),3),
          'z',np.round(C[:,2].min(),3),np.round(C[:,2].max(),3),'n unique ~',len(C))

# sample normal map along those seam UVs if present
if nmap is not None and seam_uv_gaps:
    nw,nh=nmap.size
    npx=np.empty(nw*nh*4,np.float32); nmap.pixels.foreach_get(npx); npx=npx.reshape(nh,nw,4)
    # report vector length and a jump estimate at a few seam loops — already printed counts
    print('NMAP size',nw,nh,'mean |rgb-0.5|',round(float(np.mean(np.linalg.norm(npx[...,:3]-0.5,axis=-1))),3))

# final body-loop lum check
sl3=sample(new_uv[cand,0], new_uv[cand,1])
print('FINAL body loops lum<0.36',int((sl3<LO).sum()),'lum<0.30',int((sl3<0.30).sum()),
      'lum p0/p10/p50',[round(float(x),3) for x in np.percentile(sl3,[0,10,50])])

os.makedirs('/tmp/b24/uvfix',exist_ok=True)
# no heavy renders here; verify script will shoot
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT)
