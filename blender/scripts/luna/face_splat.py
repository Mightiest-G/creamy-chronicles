import sys; sys.path.insert(0,'/workspace/project2/cast300k/scripts')
from eye_probe import *
# orthographic front splat of the head from per-face texture colour (z-buffer), to locate eyes; prints the image
ims=[]
for path in sys.argv[1:]:
    R,base,uv=load_state(path); P=R.pos; F=R.idx; top=P[:,1].max(); a=np.array(base).astype(float); H,W,_=a.shape
    S=300; x0,x1,y0,y1=-0.10,0.10,top-0.26,top-0.0
    img=np.zeros((S,S,3)); zb=np.full((S,S),-9.)
    # dense sample points on triangles
    sel=np.flatnonzero((P[F].mean(1)[:,1]>y0)&(P[F].mean(1)[:,2]>-0.05))
    for bc in [(1/3,1/3),(0.6,0.2),(0.2,0.6),(0.2,0.2),(0.45,0.45),(0.1,0.45),(0.45,0.1)]:
        w=np.array([bc[0],bc[1],1-bc[0]-bc[1]])
        p=(P[F[sel]]*w[None,:,None]).sum(1); u=(uv[F[sel]]*w[None,:,None]).sum(1)
        ix=((p[:,0]-x0)/(x1-x0)*S).astype(int); iy=((y1-p[:,1])/(y1-y0)*S).astype(int)
        ok=(ix>=0)&(ix<S)&(iy>=0)&(iy<S)
        col=a[np.clip((u[:,1]*H).astype(int),0,H-1),np.clip((u[:,0]*W).astype(int),0,W-1)]
        for k in np.flatnonzero(ok):
            if p[k,2]>zb[iy[k],ix[k]]: zb[iy[k],ix[k]]=p[k,2]; img[iy[k],ix[k]]=col[k]
    ims.append(Image.fromarray(img.astype(np.uint8)).resize((300,300)))
o=Image.new('RGB',(300*len(ims),300))
for i,im in enumerate(ims): o.paste(im,(300*i,0))
o.save('/tmp/face_splat.png')
