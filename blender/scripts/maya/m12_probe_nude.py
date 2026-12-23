"""Probe Maya-Nude.glb and Maya-Underwear.glb: objects, textures, bounds, vs M11."""
import bpy, os, math
from mathutils import Vector

LOG='/workspace/project2/maya_repair/work/m12_log.txt'
def log(s):
    print(s, flush=True)
    with open(LOG,'a') as f: f.write(s+'\n')

os.makedirs('/workspace/project2/maya_repair/work/m12', exist_ok=True)
with open(LOG,'a') as f: f.write('\n--- M12 probe Maya-Nude / Underwear ---\n')

def purge():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def inspect(path, tag, extract_tex_dir=None):
    purge()
    bpy.ops.import_scene.gltf(filepath=path)
    log(f'=== {tag} {path} ===')
    meshes=[]
    for o in bpy.data.objects:
        if o.type=='MESH':
            bb=[o.matrix_world@Vector(c) for c in o.bound_box]
            xs=[p.x for p in bb]; ys=[p.y for p in bb]; zs=[p.z for p in bb]
            mats=[m.name if m else None for m in o.data.materials]
            log(f'  MESH {o.name} v={len(o.data.vertices)} f={len(o.data.polygons)} uv={len(o.data.uv_layers)} mats={mats}')
            log(f'    bbox x {min(xs):.3f}:{max(xs):.3f} y {min(ys):.3f}:{max(ys):.3f} z {min(zs):.3f}:{max(zs):.3f} parent={o.parent.name if o.parent else None}')
            meshes.append(o)
        elif o.type=='ARMATURE':
            log(f'  ARM {o.name} bones={len(o.data.bones)}')
            for b in list(o.data.bones)[:8]:
                log(f'    {b.name}')
            log(f'    ... total {len(o.data.bones)}')
        else:
            log(f'  {o.type} {o.name}')
    # images
    for img in bpy.data.images:
        fp=img.filepath or ''
        log(f'  IMG {img.name} size={tuple(img.size)} packed={img.packed_file is not None} path={fp}')
        if extract_tex_dir and img.size[0]>64:
            os.makedirs(extract_tex_dir, exist_ok=True)
            out=os.path.join(extract_tex_dir, f'{tag}_{img.name}.png'.replace('/','_'))
            try:
                img.filepath_raw=out
                img.file_format='PNG'
                img.save()
                log(f'    saved {out}')
            except Exception as ex:
                log(f'    save fail {ex}')
    return

inspect('/workspace/drive_nov15/ex/Maya-Nude.glb','nude','/workspace/project2/maya_repair/work/m12/src_tex')
inspect('/workspace/drive_nov15/ex/Maya-Underwear.glb','uw','/workspace/project2/maya_repair/work/m12/src_tex')
# also high poly intact quickly (names/bbox only, no huge tex dump if many)
purge()
bpy.ops.import_scene.gltf(filepath='/workspace/drive_nov15/ex/Maya-Intact-HighPoly.glb')
log('=== intact highpoly ===')
for o in bpy.data.objects:
    if o.type=='MESH':
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        xs=[p.x for p in bb]; ys=[p.y for p in bb]; zs=[p.z for p in bb]
        log(f'  MESH {o.name} v={len(o.data.vertices)} f={len(o.data.polygons)} bbox z {min(zs):.3f}:{max(zs):.3f}')
    elif o.type=='ARMATURE':
        log(f'  ARM {o.name} bones={len(o.data.bones)}')
for img in bpy.data.images:
    if img.size[0]>64:
        log(f'  IMG {img.name} {tuple(img.size)}')
print('NUDE_PROBE_DONE')
