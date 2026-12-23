# Post-export fixes for char_valerie_all.glb (run after build_all.py):
#  1) zero-length tangents -> unit tangent orthogonal to the vertex normal (w=1)
#  2) drop unused TANGENT/TEXCOORD_0 on primitives whose material is Nude_skin_fill (no textures there)
import json,struct,sys,numpy as np
p=sys.argv[1]; b=open(p,'rb').read()
jl=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+jl]); bo=20+jl; bl=struct.unpack('<I',b[bo:bo+4])[0]
bin_=bytearray(b[bo+8:bo+8+bl])
def view(ai):
    a=j['accessors'][ai]; bv=j['bufferViews'][a['bufferView']]; off=bv.get('byteOffset',0)+a.get('byteOffset',0)
    n={'VEC3':3,'VEC4':4,'VEC2':2}[a['type']]; assert a['componentType']==5126 and bv.get('byteStride',n*4)==n*4
    return np.frombuffer(bin_,dtype='<f4',count=a['count']*n,offset=off).reshape(-1,n),a
fixed=0; dropped=[]
skin_fill=[i for i,m in enumerate(j['materials']) if m['name']=='Nude_skin_fill']
for mi,m in enumerate(j['meshes']):
    for pi,pr in enumerate(m['primitives']):
        at=pr['attributes']
        mat=j['materials'][pr['material']] if 'material' in pr else {}
        textured=bool(mat.get('normalTexture') or mat.get('pbrMetallicRoughness',{}).get('baseColorTexture'))
        if pr.get('material') in skin_fill and not textured:
            for k in ('TANGENT','TEXCOORD_0'):
                if k in at: del at[k]; dropped.append(f"mesh{mi}/prim{pi}/{k}")
            continue
        if 'TANGENT' in at:
            t,ta=view(at['TANGENT']); nrm,_=view(at['NORMAL']); t=t.copy()
            L=np.linalg.norm(t[:,:3],axis=1); bad=np.where(np.abs(L-1)>1e-3)[0]
            for i in bad:
                n=nrm[i]; ref=np.array([1,0,0]) if abs(n[0])<0.9 else np.array([0,1,0])
                v=ref-n*np.dot(ref,n); t[i,:3]=v/np.linalg.norm(v); t[i,3]=1.0
            if len(bad):
                bv=j['bufferViews'][ta['bufferView']]; off=bv.get('byteOffset',0)+ta.get('byteOffset',0)
                bin_[off:off+t.nbytes]=t.astype('<f4').tobytes(); fixed+=len(bad)
                ta['min']=t.min(0).tolist(); ta['max']=t.max(0).tolist()
# remove accessors no longer referenced? leave (validator reports as info only)
js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*((4-len(js)%4)%4)
out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(bin_))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bin_),0x004E4942)+bytes(bin_)
open(p,'wb').write(out); print("fixed_tangents",fixed,"dropped",dropped)
