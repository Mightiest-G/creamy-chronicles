import numpy as np, json
d=np.load("dump.npz"); V=d['V']; TV=d['TV']; H=d['H']; T=d['T']; names=list(d['names'])
B=lambda n: names.index("mixamorig:"+n)
def leg_line(X,s,z0,z1):
    pts=[]
    for z in np.linspace(z0,z1,12):
        m=(np.abs(X[:,2]-z)<0.01)&(s*X[:,0]>0.005)
        if m.sum()>10: pts.append(X[m].mean(0))
    return np.array(pts)
def fitline(P):
    c=P.mean(0); u=np.linalg.svd(P-c)[2][0]; 
    if u[2]<0: u=-u
    return c,u
def at_z(c,u,z): return c+u*(z-c[2])/u[2]
def arm_slices(X,s,z0,z1):
    out=[]
    for z in np.linspace(z0,z1,30):
        m=(np.abs(X[:,2]-z)<0.006)&(s*X[:,0]>0.05)
        if m.sum()<5: continue
        xs=np.sort(s*X[m,0]); g=np.diff(xs); 
        if len(g)==0: continue
        k=np.argmax(g)
        if g[k]>0.008:
            thr=xs[k]+g[k]/2; mm=m&(s*X[:,0]>thr); out.append(np.r_[X[mm].mean(0),z,s*X[mm,0].max(),s*X[mm,0].min()])
    return np.array(out)
R={}
for nm,X in [("v17",V),("tri",TV)]:
    r={}
    for side,s in [("Left",1),("Right",-1)]:
        th=leg_line(X,s,0.48,0.70); c,u=fitline(th); r[side+"thigh"]=(c.tolist(),u.tolist())
        sh=leg_line(X,s,0.16,0.33); c2,u2=fitline(sh); r[side+"shin"]=(c2.tolist(),u2.tolist())
        A=arm_slices(X,s,0.80,1.30); r[side+"arm"]=A.tolist()
        foot=X[(s*X[:,0]>0.0)&(X[:,2]<0.03)]
        r[side+"heel"]=foot[np.argmax(foot[:,1])].tolist(); r[side+"toe"]=foot[np.argmin(foot[:,1])].tolist()
        r[side+"zmin_arm"]=float(X[(s*X[:,0]>0.2)&(X[:,2]>0.5),2].min()) if nm=="v17" else None
    r["top"]=float(X[:,2].max())
    R[nm]=r
json.dump(R,open("lm.json","w"))
for nm in R:
    print(nm, "top",R[nm]["top"])
    for side in ["Left","Right"]:
        print(side,"thigh",np.round(R[nm][side+"thigh"][0],3),np.round(R[nm][side+"thigh"][1],3),"shin",np.round(R[nm][side+"shin"][0],3),np.round(R[nm][side+"shin"][1],3))
        print("  heel",np.round(R[nm][side+"heel"],3),"toe",np.round(R[nm][side+"toe"],3))
        A=np.array(R[nm][side+"arm"]); print("  arm slices",len(A)); 
        for a in A[::3]: print("    ",np.round(a,3))
for b in ["Hips","LeftUpLeg","LeftLeg","LeftFoot","LeftToeBase","LeftToe_End","LeftShoulder","LeftArm","LeftForeArm","LeftHand","LeftHandMiddle4","Neck","Head","HeadTop_End","RightUpLeg","RightLeg","RightFoot"]:
    i=B(b); print(b,np.round(H[i],3),np.round(T[i],3))
