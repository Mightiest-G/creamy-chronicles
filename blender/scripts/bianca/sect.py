import numpy as np,sys
from PIL import Image,ImageDraw
P=np.load('/workspace/project2/bianca_repair/work/cache/b_rm_P.npy'); T=np.load('/workspace/project2/bianca_repair/work/cache/b_rm_T.npy')
def section(axis,val):
    d=P[:,axis]-val; dt=d[T]; s=np.sign(dt)
    m=~((s[:,0]==s[:,1])&(s[:,1]==s[:,2]))
    segs=[]
    for tri,dd in zip(T[m],dt[m]):
        pts=[]
        for a,b in ((0,1),(1,2),(2,0)):
            if (dd[a]>0)!=(dd[b]>0):
                t=dd[a]/(dd[a]-dd[b]); pts.append(P[tri[a]]+(P[tri[b]]-P[tri[a]])*t)
        if len(pts)==2: segs.append(pts)
    return segs
def draw(segs,ax2,lim,out,size=700,marks=()):
    im=Image.new('RGB',(size,size),(255,255,255)); dr=ImageDraw.Draw(im)
    (u0,u1),(v0,v1)=lim
    f=lambda p:((p[ax2[0]]-u0)/(u1-u0)*size, size-(p[ax2[1]]-v0)/(v1-v0)*size)
    # grid each cm
    for g in np.arange(np.ceil(u0*100)/100,u1,0.01):
        x=(g-u0)/(u1-u0)*size; dr.line([(x,0),(x,size)],fill=(225,225,225) if round(g*100)%5 else (180,180,255))
    for g in np.arange(np.ceil(v0*100)/100,v1,0.01):
        y=size-(g-v0)/(v1-v0)*size; dr.line([(0,y),(size,y)],fill=(225,225,225) if round(g*100)%5 else (180,180,255))
    for a,b in segs: dr.line([f(a),f(b)],fill=(0,0,0),width=2)
    dr.text((5,5),out,fill=(255,0,0))
    im.save(out)
import os
mode=sys.argv[1]
if mode=='sag':
    for x in [float(v) for v in sys.argv[2].split(',')]:
        draw(section(0,x),(1,2),((-0.2,0.2),(0.55,0.95)),f'prev/sag_x{x:+.3f}.png')
elif mode=='cor':
    for y in [float(v) for v in sys.argv[2].split(',')]:
        draw(section(1,y),(0,2),((-0.2,0.2),(0.55,0.95)),f'prev/cor_y{y:+.3f}.png')
elif mode=='ax':
    for z in [float(v) for v in sys.argv[2].split(',')]:
        draw(section(2,z),(0,1),((-0.25,0.25),(-0.25,0.25)),f'prev/ax_z{z:+.3f}.png')
