import numpy as np, trimesh, sys
d=np.load("dump.npz")
def mk(which):
    if which=="tri": return trimesh.Trimesh(d['TV'],d['TF'],process=False)
    return None
M=mk("tri")
def slice_(z,M=M):
    s=M.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    if s is None: return []
    out=[]
    for ent in s.discrete:
        Q=np.array(ent); 
        p2=Q[:,:2]; 
        # polygon centroid (area-weighted)
        x,y=p2[:,0],p2[:,1]; a=x*np.roll(y,-1)-np.roll(x,-1)*y; A=a.sum()/2
        c=np.array([((x+np.roll(x,-1))*a).sum(),((y+np.roll(y,-1))*a).sum()])/(6*A) if abs(A)>1e-8 else p2.mean(0)
        out.append((c,x.min(),x.max(),y.min(),y.max(),abs(A)))
    return sorted(out,key=lambda o:o[0][0])
if __name__=="__main__":
    zs=[float(a) for a in sys.argv[1:]] or np.arange(0.02,1.66,0.05)
    for z in zs:
        print(f"z={z:.2f}", "  ".join(f"[c({c[0]:+.3f},{c[1]:+.3f}) x{a:+.3f}..{b:+.3f} y{e:+.3f}..{f:+.3f} A{A*1e4:.0f}]" for c,a,b,e,f,A in slice_(z)))
