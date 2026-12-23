# B27: dump rest + posed meshes from b24_final for ARAP. Args: src out.npz
import bpy,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=A[:2]
bpy.ops.wm.open_mainfile(filepath=SRC)
o=bpy.data.objects['char_bianca_nude']; me=o.data; arm=bpy.data.objects['Bianca_Rig']
nv=len(me.vertices); sc=bpy.context.scene
R=np.array([v.co[:] for v in me.vertices],np.float64)
F=np.array([tuple(p.vertices) if len(p.vertices)==3 else tuple(p.vertices[:3])
            for p in me.polygons],np.int64)
E=np.array([tuple(e.vertices) for e in me.edges],np.int32)
print('MESH',nv,'faces',len(F),'edges',len(E),'fps',sc.render.fps)

def posed():
    dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); m=oe.to_mesh()
    P=np.empty(nv*3); m.vertices.foreach_get('co',P); oe.to_mesh_clear(); return P.reshape(-1,3)
def pose_clip(act, frame):
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=bpy.data.actions[act]
    sc.frame_set(int(frame)); bpy.context.view_layer.update()
    keys={}
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            keys[kb.name]=float(kb.value)
    return keys

out={'R':R,'F':F,'E':E,'fps':np.array([sc.render.fps],np.int32)}
# frame ranges
for name in ('idle','walk','run','aim','fire'):
    act=bpy.data.actions[name]
    out['range_'+name]=np.array([int(act.frame_range[0]),int(act.frame_range[1])],np.int32)
    print('RANGE',name,int(act.frame_range[0]),int(act.frame_range[1]))

# aim hold + a few extras; all fire frames; idle one frame for sanity
for act,frames in (
    ('aim', [1,15,34,50,70, int(bpy.data.actions['aim'].frame_range[1])]),
    ('fire', list(range(int(bpy.data.actions['fire'].frame_range[0]),
                        int(bpy.data.actions['fire'].frame_range[1])+1))),
    ('idle', [40]),
):
    arrs=[]
    for fr in frames:
        keys=pose_clip(act,fr)
        P=posed()
        arrs.append(P)
        print('DUMP',act,'f',fr,'keys',{k:round(v,3) for k,v in keys.items() if v>1e-4})
    out[act+'_frames']=np.array(frames,np.int32)
    out[act+'_P']=np.stack(arrs,0)

# also store smoking-gun rest length for later
a,b=27388,27781
print('REST edge 27388-27781 mm',np.linalg.norm(R[a]-R[b])*1000)
os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
np.savez_compressed(OUT, **out)
print('SAVED',OUT)
