
import json,struct,numpy as np
def load(p):
    b=open(p,'rb').read()
    L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L])
    off=20+L; bl=struct.unpack('<I',b[off:off+4])[0]; bin_=b[off+8:off+8+bl]
    return j,bin_
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16,'MAT3':9,'MAT2':4}
def acc(j,bin_,i):
    a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]
    n=NC[a['type']]; dt=np.dtype(CT[a['componentType']])
    st=bv.get('byteStride') or n*dt.itemsize
    o=bv.get('byteOffset',0)+a.get('byteOffset',0)
    cnt=a['count']
    if st==n*dt.itemsize:
        arr=np.frombuffer(bin_,dtype=dt,count=cnt*n,offset=o).reshape(cnt,n)
    else:
        arr=np.stack([np.frombuffer(bin_,dtype=dt,count=n,offset=o+k*st) for k in range(cnt)])
    arr=arr.copy()
    if a.get('normalized'):
        arr=arr.astype(np.float32)/ (np.iinfo(dt).max if dt.kind=='u' else np.iinfo(dt).max)
    return arr
def qmat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def slerp(a,b,t):
    d=np.dot(a,b)
    if d<0: b=-b; d=-d
    if d>0.9995:
        r=a+(b-a)*t; return r/np.linalg.norm(r)
    th=np.arccos(d); return (np.sin((1-t)*th)*a+np.sin(t*th)*b)/np.sin(th)
def trs_mat(t,q,s):
    M=np.eye(4); M[:3,:3]=qmat(q)*np.array(s)[None,:]; M[:3,3]=t; return M
class Rig:
    def __init__(s,path):
        s.j,s.b=load(path); j=s.j
        s.nodes=j['nodes']; s.par={}
        for i,n in enumerate(s.nodes):
            for c in n.get('children',[]): s.par[c]=i
        s.skin=j['skins'][0]; s.joints=s.skin['joints']
        s.names=[s.nodes[i]['name'] for i in s.joints]
        s.ibm=acc(j,s.b,s.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        mn=[n for n in s.nodes if 'mesh' in n and 'skin' in n][0]; s.meshnode=mn
        pr=j['meshes'][mn['mesh']]['primitives']; s.prims=pr
        s.pos=np.concatenate([acc(j,s.b,p['attributes']['POSITION']) for p in pr])
        s.J=np.concatenate([acc(j,s.b,p['attributes']['JOINTS_0']) for p in pr]).astype(int)
        s.W=np.concatenate([acc(j,s.b,p['attributes']['WEIGHTS_0']) for p in pr]).astype(np.float64)
        s.idx=np.concatenate([acc(j,s.b,p['indices']).reshape(-1) for p in pr]).reshape(-1,3).astype(int) if len(pr)==1 else None
        s.anims={a['name']:a for a in j['animations']}
    def local_rest(s,i):
        n=s.nodes[i]; return n.get('translation',[0,0,0]),n.get('rotation',[0,0,0,1]),n.get('scale',[1,1,1])
    def clip_tracks(s,name):
        a=s.anims[name]; T={}
        for ch in a['channels']:
            sm=a['samplers'][ch['sampler']]
            t=acc(s.j,s.b,sm['input']).reshape(-1); v=acc(s.j,s.b,sm['output'])
            T[(ch['target']['node'],ch['target']['path'])]=(t,v)
        return T
    def pose(s,T,time):
        """world matrices for all joints at time; returns list of 4x4 for joints order and dict node->world"""
        loc={}
        for i,n in enumerate(s.nodes):
            loc[i]=list(map(np.array,s.local_rest(i)))
        for (nd,path),(t,v) in T.items():
            tt=min(max(time,t[0]),t[-1])
            k=np.searchsorted(t,tt,side='right')-1; k=min(k,len(t)-2)
            f=(tt-t[k])/(t[k+1]-t[k]) if t[k+1]>t[k] else 0
            if path=='rotation': val=slerp(v[k],v[k+1],f); loc[nd][1]=val
            elif path=='translation': loc[nd][0]=v[k]*(1-f)+v[k+1]*f
            else: loc[nd][2]=v[k]*(1-f)+v[k+1]*f
        world={}
        def W(i):
            if i in world: return world[i]
            M=trs_mat(*loc[i])
            if i in s.par: M=W(s.par[i])@M
            world[i]=M; return M
        for i in range(len(s.nodes)): W(i)
        return world
    def skinned(s,world):
        # mesh node world is ignored (inverse of mesh node applied per glTF)
        mw=world[s.nodes.index(s.meshnode)]
        inv=np.linalg.inv(mw)
        JM=np.stack([inv@world[j]@s.ibm[k] for k,j in enumerate(s.joints)])
        P=np.c_[s.pos,np.ones(len(s.pos))]
        out=np.zeros((len(P),3))
        for k in range(4):
            M=JM[s.J[:,k]]
            out+=s.W[:,k:k+1]*np.einsum('nij,nj->ni',M[:,:3,:],P)
        return out
