# Round-3 fix 1, stage C: add the self-collision corrective morph targets to state_nude in the exported GLB, as SPARSE
# accessors (POSITION + NORMAL deltas), plus one "weights" channel per clip on the state_nude node (LINEAR, per frame).
# Bone tracks, other meshes and the rifle are untouched. mesh.weights=0 default, extras.targetNames.
# python3 s11_glb_morph.py in.glb keys.npz weights.json out.glb
import json,struct,sys,numpy as np
from scipy.spatial import cKDTree
IN,KN,WJ,OUT=sys.argv[1:5]
b=open(IN,'rb').read(); jl=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+jl]); bo=20+jl; bl=struct.unpack('<I',b[bo:bo+4])[0]
bin_=bytearray(b[bo+8:bo+8+bl]); kz=np.load(KN); W=json.load(open(WJ)); names=[str(x) for x in kz['names']]; K=len(names)
def acc(ai):
    a=j['accessors'][ai]; bv=j['bufferViews'][a['bufferView']]; off=bv.get('byteOffset',0)+a.get('byteOffset',0)
    n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; dt={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
    x=np.frombuffer(bytes(bin_[off:off+a["count"]*n*np.dtype(dt).itemsize]),dtype=dt); return x.reshape(-1,n) if n>1 else x
def add_view(arr,target=None):
    global bin_
    while len(bin_)%4: bin_.append(0)
    off=len(bin_); data=arr.tobytes(); bin_+=data; v={"buffer":0,"byteOffset":off,"byteLength":len(data)}
    if target: v["target"]=target
    j['bufferViews'].append(v); return len(j['bufferViews'])-1
def add_acc(d): j['accessors'].append(d); return len(j['accessors'])-1
node=[i for i,n in enumerate(j['nodes']) if n.get('name')=="state_nude"][0]; mesh=j['meshes'][j['nodes'][node]['mesh']]
rest=kz['rest'].astype(np.float64); R_gl=np.stack([rest[:,0],rest[:,2],-rest[:,1]],1)   # Blender Z-up -> glTF Y-up
kt=cKDTree(R_gl)
def tog(v): return np.stack([v[...,0],v[...,2],-v[...,1]],-1)
Bfull={}; 
ids=kz['ids']; B=tog(kz['B'].astype(np.float64)); nids=kz['nids']; dN=tog(kz['dN'].astype(np.float64))
pos_d=np.zeros((K,len(rest),3)); pos_d[:,ids]=B; nrm_d=np.zeros((K,len(rest),3)); nrm_d[:,nids]=dN
stats=[]
for pr in mesh['primitives']:
    P=acc(pr['attributes']['POSITION']).astype(np.float64); d,m=kt.query(P); assert d.max()<1e-4,("vertex map failed",d.max())
    tg=[]
    for k in range(K):
        t={}
        for attr,src in (("POSITION",pos_d[k][m]),("NORMAL",nrm_d[k][m])):
            nz=np.where(np.abs(src).max(1)>(1e-6 if attr=="POSITION" else 1e-4))[0].astype(np.uint32)
            if len(nz)==0: nz=np.array([0],np.uint32)
            vals=src[nz].astype(np.float32)
            iv=add_view(nz.astype('<u4')); vv=add_view(vals.astype('<f4'))
            full_min=np.minimum(vals.min(0),0).tolist(); full_max=np.maximum(vals.max(0),0).tolist()
            t[attr]=add_acc({"componentType":5126,"count":len(P),"type":"VEC3","min":full_min,"max":full_max,
                    "sparse":{"count":int(len(nz)),"indices":{"bufferView":iv,"componentType":5125},"values":{"bufferView":vv}}})
            if attr=="POSITION": stats.append(int(len(nz)))
        tg.append(t)
    pr['targets']=tg
mesh['weights']=[0.0]*K; mesh.setdefault('extras',{})['targetNames']=names
# weights channels: reuse each clip's bone-track timing (time of first/last key), one key per Blender frame
for an in j['animations']:
    clip=an['name']; fr=sorted(W.get(clip,{}),key=int)
    if not fr: continue
    tin=acc(an['samplers'][an['channels'][0]['sampler']]['input']); t0,t1=float(tin.min()),float(tin.max())
    f=np.array([int(x) for x in fr]); T=(t0+(f-f.min())/(f.max()-f.min())*(t1-t0)).astype('<f4')
    Wv=np.array([[W[clip][x][n] for n in names] for x in fr],'<f4').ravel()
    ia=add_acc({"bufferView":add_view(T),"componentType":5126,"count":len(T),"type":"SCALAR","min":[float(T.min())],"max":[float(T.max())]})
    oa=add_acc({"bufferView":add_view(Wv),"componentType":5126,"count":len(Wv),"type":"SCALAR"})
    an['samplers'].append({"input":ia,"output":oa,"interpolation":"LINEAR"})
    an['channels'].append({"sampler":len(an['samplers'])-1,"target":{"node":node,"path":"weights"}})
    print("anim",clip,"keys",len(T),"t",round(t0,3),round(t1,3))
while len(bin_)%4: bin_.append(0)
j['buffers'][0]['byteLength']=len(bin_)
js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*((4-len(js)%4)%4)
out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(bin_))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bin_),0x004E4942)+bytes(bin_)
open(OUT,'wb').write(out); print("targets",K,"sparse POSITION counts per prim/key",stats[:K],"...","size",len(out))
