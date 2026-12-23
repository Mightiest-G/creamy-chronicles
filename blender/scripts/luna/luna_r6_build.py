import os, math, bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, Euler

OUT_BLEND = os.environ["OUT_BLEND"]
OUT_GLB   = os.environ["OUT_GLB"]
TEX_DIR   = os.environ["TEX_DIR"]
os.makedirs(TEX_DIR, exist_ok=True)

BIANCA_BLEND = "/workspace/project2/bianca_repair/exports/char_bianca_nude_repaired_b24.blend"
LUNA_INTACT  = "/workspace/project2/source/Creamy_Chronicles/assets/char/test/char_luna_intact_test.glb"
TARGET_H     = 1.723

# 1) Open Bianca donor (read-only; we will save_as OUT_BLEND)
bpy.ops.wm.open_mainfile(filepath=BIANCA_BLEND)
for name in ["prop_bianca_rifle", "b24c"]:
    o = bpy.data.objects.get(name)
    if o: bpy.data.objects.remove(o, do_unlink=True)

arm = bpy.data.objects["Bianca_Rig"]
body = bpy.data.objects["char_bianca_nude"]
body.name = "luna_r6_nude"

# Extract Bianca basecolor & normal images before editing
def find_tex(mat, key):
    if not mat or not mat.use_nodes: return None
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image and key in n.image.name.lower():
            return n.image
    return None

b_mat = body.data.materials[0]
b_col_img = find_tex(b_mat, "basecolor")
b_nrm_img = find_tex(b_mat, "normal")

def bl_img_to_np(im):
    w, h = im.size
    arr = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    return arr

b_col_np = bl_img_to_np(b_col_img)
b_nrm_np = bl_img_to_np(b_nrm_img) if b_nrm_img else None
bW, bH = b_col_img.size

# 2) Cleanly cut Bianca's head, eyes, and hanging hair above z=1.355
bm = bmesh.new()
bm.from_mesh(body.data)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
uv_lay = bm.loops.layers.uv.active

# Delete eye material faces (mat_index != 0)
eye_f = [f for f in bm.faces if f.material_index != 0]
if eye_f: bmesh.ops.delete(bm, geom=eye_f, context="FACES")

# Delete dark hair faces hanging below neck cut (z > 1.24 and dark hair RGB)
hair_f = []
for f in bm.faces:
    c = f.calc_center_median()
    if c.z > 1.24:
        uvs = [l[uv_lay].uv for l in f.loops]
        u = sum(x.x for x in uvs)/len(uvs); v = sum(x.y for x in uvs)/len(uvs)
        rgb = b_col_np[int(np.clip(v,0,0.9999)*bH), int(np.clip(u,0,0.9999)*bW), :3]
        if rgb.mean() < 0.25:
            hair_f.append(f)
if hair_f:
    bmesh.ops.delete(bm, geom=hair_f, context="FACES")

# Bisect Bianca cleanly at mid-neck z = 1.358 and delete everything above!
Z_CUT_B = 1.358
geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, Z_CUT_B), plane_no=(0, 0, 1), clear_outer=True, clear_inner=False)

# Keep only largest connected component (drops any disconnected hair/ear scraps)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
vis = set(); comps = []
for v in bm.verts:
    if v.index in vis: continue
    q = [v]; vis.add(v.index); cur = []
    while q:
        u = q.pop(); cur.append(u)
        for e in u.link_edges:
            w = e.other_vert(u)
            if w.index not in vis: vis.add(w.index); q.append(w)
    comps.append(cur)
comps.sort(key=len, reverse=True)
if len(comps) > 1:
    drop = [v for c in comps[1:] for v in c]
    bmesh.ops.delete(bm, geom=drop, context="VERTS")

# Record Bianca's open neck loop center & radius
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
b_neck_verts = [v for v in bm.verts if any(len(e.link_faces)==1 for e in v.link_edges) and v.co.z > 1.30]
b_neck_ctr = sum((v.co for v in b_neck_verts), Vector((0,0,0))) / max(len(b_neck_verts), 1)
b_neck_rad = float(np.mean([math.hypot(v.co.x - b_neck_ctr.x, v.co.y - b_neck_ctr.y) for v in b_neck_verts]))
print(f"BIANCA_CUT: comps={[len(c) for c in comps[:4]]} neck_loop_v={len(b_neck_verts)} ctr={[round(x,3) for x in b_neck_ctr]} rad={b_neck_rad:.4f}")

# Sample Bianca's clean skin RGB & clean neck UV
b_neck_uvs = []
for f in bm.faces:
    if any(v in b_neck_verts for v in f.verts):
        for l in f.loops:
            b_neck_uvs.append((l[uv_lay].uv.x, l[uv_lay].uv.y))
b_skin_uv = (float(np.median([u for u,v in b_neck_uvs])), float(np.median([v for u,v in b_neck_uvs])))
b_skin_rgb = b_col_np[int(np.clip(b_skin_uv[1],0,0.9999)*bH), int(np.clip(b_skin_uv[0],0,0.9999)*bW), :3]
print(f"BIANCA_SKIN: uv={[round(x,3) for x in b_skin_uv]} linearRGB={[round(float(x),3) for x in b_skin_rgb]}")

# Remap Bianca body UVs to TOP half of combined atlas: v -> 0.5 + 0.5 * v
for f in bm.faces:
    for l in f.loops:
        l[uv_lay].uv.y = 0.5 + 0.5 * l[uv_lay].uv.y

bm.to_mesh(body.data)
bm.free()
body.data.update()

# 3) Import Luna Intact (read-only) to extract head + face + hair + rifle!
before_objs = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=LUNA_INTACT)
new_objs = [o for o in bpy.data.objects if o not in before_objs]
l_arm = [o for o in new_objs if o.type == "ARMATURE"][0]
l_body = [o for o in new_objs if o.type == "MESH" and "rifle" not in o.name.lower()][0]
l_rifle = [o for o in new_objs if o.type == "MESH" and "rifle" in o.name.lower()][0]

# Extract Luna Intact basecolor & normal
l_mat = l_body.data.materials[0]
l_col_img = find_tex(l_mat, "basecolor")
l_nrm_img = find_tex(l_mat, "normal")
l_col_np = bl_img_to_np(l_col_img)
l_nrm_np = bl_img_to_np(l_nrm_img) if l_nrm_img else None
lW, lH = l_col_img.size

# Cut Luna Intact head cleanly above hoodie collar (z = 1.352)
# Keep head + face + neck + full ponytail (including ponytail hanging down to z=1.28 behind neck y>0.035!)
bm_h = bmesh.new()
bm_h.from_mesh(l_body.data)
bm_h.verts.ensure_lookup_table(); bm_h.faces.ensure_lookup_table(); bm_h.edges.ensure_lookup_table()
uv_h = bm_h.loops.layers.uv.active

# First delete all faces clearly on the torso/arms/hoodie below z = 1.352, EXCEPT dark-brown ponytail behind neck (y > 0.045, z > 1.24)
# Wait: check if ponytail is connected to head above z=1.352; bisect at z=1.352 for the neck cylinder (y < 0.045)!
Z_CUT_L = 1.352
del_h = []
for f in bm_h.faces:
    c = f.calc_center_median()
    if c.z < 1.24:
        del_h.append(f); continue
    if c.z < Z_CUT_L:
        # Keep only ponytail behind head (y > 0.045, |x| < 0.14) if brown hair (not grey hoodie)
        if c.y > 0.055 and abs(c.x) < 0.14:
            uvs = [l[uv_h].uv for l in f.loops]
            u = sum(x.x for x in uvs)/len(uvs); v = sum(x.y for x in uvs)/len(uvs)
            rgb = l_col_np[int(np.clip(v,0,0.9999)*lH), int(np.clip(u,0,0.9999)*lW), :3]
            # Brown hair has R > B and darkish; grey hoodie has R~G~B
            if not (rgb[0] > rgb[2] + 0.015 and rgb.mean() < 0.30):
                del_h.append(f)
        else:
            del_h.append(f)
    elif c.z < 1.375 and math.hypot(c.x, c.y + 0.01) > 0.058 and c.y < 0.055:
        # Grey hoodie collar rim around the shoulders/clavicle
        uvs = [l[uv_h].uv for l in f.loops]
        u = sum(x.x for x in uvs)/len(uvs); v = sum(x.y for x in uvs)/len(uvs)
        rgb = l_col_np[int(np.clip(v,0,0.9999)*lH), int(np.clip(u,0,0.9999)*lW), :3]
        if not (rgb[0] > 0.45 and (rgb[0] - rgb[2]) > 0.06): # not skin
            del_h.append(f)

bmesh.ops.delete(bm_h, geom=del_h, context="FACES")

# Keep largest connected component (Luna's head + ponytail!)
bm_h.verts.ensure_lookup_table(); bm_h.faces.ensure_lookup_table(); bm_h.edges.ensure_lookup_table()
vis = set(); comps = []
for v in bm_h.verts:
    if v.index in vis: continue
    q = [v]; vis.add(v.index); cur = []
    while q:
        u = q.pop(); cur.append(u)
        for e in u.link_edges:
            w = e.other_vert(u)
            if w.index not in vis: vis.add(w.index); q.append(w)
    comps.append(cur)
comps.sort(key=len, reverse=True)
if len(comps) > 1:
    drop = [v for c in comps[1:] for v in c]
    bmesh.ops.delete(bm_h, geom=drop, context="VERTS")

# Cleanly planarize Luna's open neck loop (verts with boundary edge and y < 0.045, z < 1.38)
bm_h.verts.ensure_lookup_table(); bm_h.edges.ensure_lookup_table()
l_neck_verts = [v for v in bm_h.verts if any(len(e.link_faces)==1 for e in v.link_edges) and v.co.z < 1.385 and v.co.y < 0.05]
# Sample Luna's EXACT neck skin RGB from neck-ring faces!
l_skin_rgbs = []
for f in bm_h.faces:
    if any(v in l_neck_verts for v in f.verts):
        for l in f.loops:
            uv = l[uv_h].uv
            rgb = l_col_np[int(np.clip(uv.y,0,0.9999)*lH), int(np.clip(uv.x,0,0.9999)*lW), :3]
            if rgb[0] > 0.40 and (rgb[0] - rgb[2]) > 0.05:
                l_skin_rgbs.append(rgb)
l_neck_rgb = np.median(np.array(l_skin_rgbs), axis=0) if l_skin_rgbs else np.array([0.60, 0.38, 0.28], dtype=np.float32)

l_neck_ctr = sum((v.co for v in l_neck_verts), Vector((0,0,0))) / max(len(l_neck_verts), 1)
l_neck_rad = float(np.mean([math.hypot(v.co.x - l_neck_ctr.x, v.co.y - l_neck_ctr.y) for v in l_neck_verts]))
print(f"LUNA_HEAD: comps={[len(c) for c in comps[:4]]} neck_loop_v={len(l_neck_verts)} ctr={[round(x,3) for x in l_neck_ctr]} rad={l_neck_rad:.4f} linearRGB={[round(float(x),3) for x in l_neck_rgb]}")

# Align Luna head onto Bianca's neck!
# Scale head slightly if needed to match adult proportion (Bianca is 1.65m, Luna Intact is 1.63m -> ratio ~1.012)
head_scale = 1.012
# Target neck loop sits 12mm above Bianca's neck cut, centered at (b_neck_ctr.x, b_neck_ctr.y - 0.012, Z_CUT_B + 0.012)
target_neck = Vector((b_neck_ctr.x, b_neck_ctr.y - 0.010, Z_CUT_B + 0.014))
for v in bm_h.verts:
    v.co = (v.co - l_neck_ctr) * head_scale + target_neck

# Remap Luna head UVs to BOTTOM half of combined atlas: v -> 0.5 * v
for f in bm_h.faces:
    for l in f.loops:
        l[uv_h].uv.y = 0.5 * l[uv_h].uv.y

# Create clean temp head mesh object
head_me = bpy.data.meshes.new("luna_head_tmp")
bm_h.to_mesh(head_me)
bm_h.free()
head_ob = bpy.data.objects.new("luna_head_tmp", head_me)
bpy.context.collection.objects.link(head_ob)

# Assign Head/Neck weights to Luna head object (matching Bianca_Rig bone names!)
vg_head = head_ob.vertex_groups.new(name="mixamorig:Head")
vg_neck = head_ob.vertex_groups.new(name="mixamorig:Neck")
for v in head_me.vertices:
    # Smooth blend from Neck (at Z_CUT_B+0.014) to Head (at Z_CUT_B+0.045)
    t = max(0.0, min(1.0, (v.co.z - (Z_CUT_B + 0.014)) / 0.032))
    if t > 0.01: vg_head.add([v.index], t, 'REPLACE')
    if (1.0 - t) > 0.01: vg_neck.add([v.index], 1.0 - t, 'REPLACE')

# 4) Build Combined Tone-Matched 2048x2048 Atlas (top half = Bianca body shifted to Luna neck skin, bottom half = Luna head)
# Work in sRGB [0..255] for clean perceptual skin matching
def lin2srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0/2.4) - 0.055)

b_srgb = lin2srgb(b_col_np[:, :, :3])
l_srgb = lin2srgb(l_col_np[:, :, :3])
b_med = lin2srgb(b_skin_rgb)
l_med = lin2srgb(l_neck_rgb)
print(f"SKIN_MATCH sRGB: bianca={[round(float(x*255),1) for x in b_med]} -> luna={[round(float(x*255),1) for x in l_med]}")

# Shift Bianca skin pixels smoothly to Luna's exact neck sRGB (preserving dark shading/nipple contrast)
# Ratio gain per channel, smoothly gated on skin pixels (R > 0.25)
gain = l_med / np.maximum(b_med, 0.05)
b_shifted = b_srgb.copy()
skin_w = np.clip((b_srgb[:,:,0] - 0.20) / 0.25, 0.0, 1.0)[..., None]
# Smooth multiplicative match with soft clip
target_col = np.clip(b_srgb * gain[None, None, :], 0.0, 1.0)
b_shifted = b_srgb * (1.0 - skin_w) + target_col * skin_w

# Pack 2048x2048 atlas directly in Blender (bottom-up: rows 0..1023 = v in [0, 0.5] Luna head, rows 1024..2047 = v in [0.5, 1.0] Bianca body)
def srgb2lin(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))

def resize_half(arr_hw3, w=2048, h=1024):
    H0, W0 = arr_hw3.shape[:2]
    yi = np.clip((np.arange(h) * (H0 / h)).astype(np.int32), 0, H0 - 1)
    xi = np.clip((np.arange(w) * (W0 / w)).astype(np.int32), 0, W0 - 1)
    return arr_hw3[yi][:, xi]

def save_bl_atlas(top_hw3, bot_hw3, path, is_srgb=True):
    out = np.ones((2048, 2048, 4), dtype=np.float32)
    out[:1024, :, :3] = resize_half(bot_hw3, 2048, 1024)
    out[1024:, :, :3] = resize_half(top_hw3, 2048, 1024)
    if is_srgb:
        out[:, :, :3] = srgb2lin(out[:, :, :3])
    im = bpy.data.images.new(os.path.basename(path), width=2048, height=2048, alpha=False)
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw = path
    im.file_format = "JPEG"
    im.save()
    return path

col_path = save_bl_atlas(b_shifted, l_srgb, os.path.join(TEX_DIR, "luna_r6_basecolor.jpg"), is_srgb=True)
b_n3 = b_nrm_np[:, :, :3] if b_nrm_np is not None else np.full((64,64,3), [0.5,0.5,1.0], np.float32)
l_n3 = l_nrm_np[:, :, :3] if l_nrm_np is not None else np.full((64,64,3), [0.5,0.5,1.0], np.float32)
nrm_path = save_bl_atlas(b_n3, l_n3, os.path.join(TEX_DIR, "luna_r6_normal.jpg"), is_srgb=False)

# 5) Join head into body & bridge neck loops cleanly!
# Ensure single material on both before join
mat = bpy.data.materials.new("luna_r6_nude_mat")
mat.use_nodes = True
mat.use_backface_culling = True
nt = mat.node_tree
nt.nodes.clear()
out_n = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
bsdf.inputs["Roughness"].default_value = 0.62
bsdf.inputs["Specular IOR Level"].default_value = 0.35
tex_c = nt.nodes.new("ShaderNodeTexImage")
tex_c.image = bpy.data.images.load(col_path)
tex_c.image.pack()
tex_n = nt.nodes.new("ShaderNodeTexImage")
tex_n.image = bpy.data.images.load(nrm_path)
tex_n.image.colorspace_settings.name = "Non-Color"
tex_n.image.pack()
nrm_map = nt.nodes.new("ShaderNodeNormalMap")
nrm_map.inputs["Strength"].default_value = 0.85
nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(tex_n.outputs["Color"], nrm_map.inputs["Color"])
nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])
nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

body.data.materials.clear(); body.data.materials.append(mat)
head_ob.data.materials.clear(); head_ob.data.materials.append(mat)

# Join head_ob into body
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True); head_ob.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()

# Bridge the two open neck loops!
bm = bmesh.new()
bm.from_mesh(body.data)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
uv_lay = bm.loops.layers.uv.active
def_lay = bm.verts.layers.deform.active

# Find open boundary edges in neck zone (1.33 < z < 1.40, |x| < 0.10, y < 0.09)
neck_bnd = [e for e in bm.edges if len(e.link_faces) == 1
            and 1.33 < 0.5*(e.verts[0].co.z + e.verts[1].co.z) < 1.40
            and abs(0.5*(e.verts[0].co.x + e.verts[1].co.x)) < 0.10
            and 0.5*(e.verts[0].co.y + e.verts[1].co.y) < 0.11]
print(f"NECK_BRIDGE: open_edges_before={len(neck_bnd)}")
ret = bmesh.ops.bridge_loops(bm, edges=neck_bnd, use_pairs=False, use_cyclic=True, use_merge=False, twist_offset=0)
bridge_f = list(ret.get("faces", []))
# Subdivide bridge edges vertically once for smooth neck curve & weight blend
if bridge_f:
    # Triangulate & check outward normals
    bmesh.ops.triangulate(bm, faces=bridge_f)
    # Assign clean Bianca skin UV (in top half of atlas) to bridged faces
    skin_u, skin_v = b_skin_uv[0], 0.5 + 0.5 * b_skin_uv[1]
    neck_idx = body.vertex_groups["mixamorig:Neck"].index
    head_idx = body.vertex_groups["mixamorig:Head"].index
    sp2_idx  = body.vertex_groups["mixamorig:Spine2"].index
    for f in bm.faces:
        if not f.is_valid: continue
        c = f.calc_center_median()
        if (Z_CUT_B - 0.002) <= c.z <= (Z_CUT_B + 0.016) and abs(c.x) < 0.08 and c.y < 0.10:
            f.normal_update()
            out = Vector((c.x - b_neck_ctr.x, c.y - b_neck_ctr.y, 0.0))
            if out.length > 0.005 and f.normal.dot(out.normalized()) < 0.0:
                f.normal_flip()
            for l in f.loops:
                l[uv_lay].uv = (skin_u, skin_v)
    # Smooth neck seam weights across 1.335..1.400
    for v in bm.verts:
        if 1.335 < v.co.z < 1.400 and abs(v.co.x) < 0.085 and v.co.y < 0.095:
            t = max(0.0, min(1.0, (v.co.z - 1.335) / 0.065))
            d = v[def_lay]; d.clear()
            if t < 0.5:
                u = t * 2.0
                d[sp2_idx]  = 1.0 - u
                d[neck_idx] = u
            else:
                u = (t - 0.5) * 2.0
                d[neck_idx] = 1.0 - u
                d[head_idx] = u

neck_bnd_after = [e for e in bm.edges if len(e.link_faces) == 1
                  and 1.33 < 0.5*(e.verts[0].co.z + e.verts[1].co.z) < 1.40
                  and abs(0.5*(e.verts[0].co.x + e.verts[1].co.x)) < 0.10
                  and 0.5*(e.verts[0].co.y + e.verts[1].co.y) < 0.11]
print(f"NECK_BRIDGE: bridge_f={len(bridge_f)} open_edges_after={len(neck_bnd_after)}")

# 6) Uniform scale to TARGET_H = 1.723 m (mesh + edit bones + Hips location F-curves)
zs = [v.co.z for v in bm.verts]
zmin, zmax = min(zs), max(zs)
cur_h = zmax - zmin
S = TARGET_H / cur_h
print(f"SCALE: cur_h={cur_h:.4f} (z=[{zmin:.4f},{zmax:.4f}]) -> TARGET_H={TARGET_H:.4f} S={S:.5f}")
for v in bm.verts:
    v.co.z -= zmin
    v.co *= S

# Low-frequency adult proportion refinement (smoothly fit waist/hips/thighs slightly closer to Luna while keeping shoulders/armpits untouched!)
# Bianca is already an adult woman; apply gentle smooth radial adjustment only below z=1.18 (excluding shoulders/armpits/arms!)
for v in bm.verts:
    z = v.co.z
    # Only torso/waist/hips/legs (|x| < 0.22 below chest, excludes arms)
    if 0.05 < z < 1.15 and abs(v.co.x) < 0.22:
        # Smooth waist slightly trimmer (-3% at z=1.02) and hips/thighs balanced (+2% at z=0.86)
        w_waist = math.exp(-((z - 1.02) / 0.08) ** 2)
        w_hip   = math.exp(-((z - 0.85) / 0.10) ** 2)
        sx = 1.0 - 0.03 * w_waist + 0.02 * w_hip
        sy = 1.0 - 0.04 * w_waist + 0.01 * w_hip
        v.co.x *= sx
        v.co.y *= sy

bm.normal_update()
bm.to_mesh(body.data)
bm.free()
body.data.update()
for p in body.data.polygons: p.use_smooth = True

# Scale armature edit bones & Hips translation F-curves by S (with -zmin shift)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for eb in arm.data.edit_bones:
    eb.head = Vector((eb.head.x * S, eb.head.y * S, (eb.head.z - zmin) * S))
    eb.tail = Vector((eb.tail.x * S, eb.tail.y * S, (eb.tail.z - zmin) * S))
bpy.ops.object.mode_set(mode="OBJECT")

for act in bpy.data.actions:
    if act.name not in ("aim", "fire", "idle", "run", "walk"): continue
    for fc in act.fcurves:
        if fc.data_path.endswith("location"):
            for kp in fc.keyframe_points:
                kp.co.y *= S
                kp.handle_left.y *= S
                kp.handle_right.y *= S

# 7) Attach Luna's prop_story_rifle to weapon_r (child of mixamorig:RightHand -> passes RIFLE_POSE!)
# Detach l_rifle from l_arm and delete l_arm + l_body
bpy.ops.object.select_all(action="DESELECT")
l_rifle.parent = None
l_rifle.name = "prop_story_rifle"
l_rifle.matrix_world = Matrix.Identity(4)
bpy.data.objects.remove(l_body, do_unlink=True)
bpy.data.objects.remove(l_arm, do_unlink=True)

# Clean unused actions from Luna Intact import
for act in list(bpy.data.actions):
    if act.name not in ("aim", "fire", "idle", "run", "walk"):
        bpy.data.actions.remove(act)

# Evaluate Bianca_Rig in aim pose (frame 1) to place prop_story_rifle cleanly in RightHand -> LeftHand -> RightShoulder!
arm.animation_data.action = bpy.data.actions["aim"]
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()

pb_rh = arm.pose.bones["mixamorig:RightHand"]
pb_lh = arm.pose.bones["mixamorig:LeftHand"]
pb_wr = arm.pose.bones["weapon_r"]
rh_w = arm.matrix_world @ pb_rh.head
lh_w = arm.matrix_world @ pb_lh.head
print(f"AIM_HANDS: RH={[round(x,3) for x in rh_w]} LH={[round(x,3) for x in lh_w]} dist={(lh_w-rh_w).length:.3f}")

# Check rifle mesh local bounding box to see which axis is barrel!
rpts = np.array([v.co[:] for v in l_rifle.data.vertices])
rmin, rmax = rpts.min(axis=0), rpts.max(axis=0)
rext = rmax - rmin
print(f"RIFLE_LOCAL: min={[round(float(x),3) for x in rmin]} max={[round(float(x),3) for x in rmax]} ext={[round(float(x),3) for x in rext]}")

# Align rifle barrel axis (longest local axis) along (lh_w - rh_w), with rifle UP (+Z or +Y) pointing world +Z!
fwd = (lh_w - rh_w).normalized()
up_hint = Vector((0, 0, 1))
right = fwd.cross(up_hint).normalized()
up = right.cross(fwd).normalized()

# Determine rifle local axes: usually longest axis is X or Y or Z
long_ax = int(np.argmax(rext))
# Build rotation mapping rifle local long axis -> fwd, up -> +Z
# First inspect: in prop_story_rifle from Luna Intact, check which axis is longest & where grip is
if long_ax == 0: # +X is barrel (or -X)
    # Check if stock is at -X or +X (heavier/taller at one end)
    R_w = Matrix((fwd, right, up)).transposed().to_4x4()
elif long_ax == 1: # +Y is barrel
    R_w = Matrix((right, fwd, up)).transposed().to_4x4()
else: # +Z is barrel
    R_w = Matrix((right, up, fwd)).transposed().to_4x4()

# Place rifle so pistol grip (~35% from buttstock) sits right at RH palm!
# Center of rifle shifted forward by +0.10m along fwd so buttstock reaches right shoulder and forend reaches LeftHand
rifle_pos = rh_w + fwd * 0.10 + up * 0.035 + right * 0.015
M_rifle_w = Matrix.Translation(rifle_pos) @ R_w

# Parent l_rifle to arm bone weapon_r while preserving M_rifle_w in aim pose!
l_rifle.parent = arm
l_rifle.parent_type = "BONE"
l_rifle.parent_bone = "weapon_r"
# In Blender, child of BONE has parent space at bone TAIL!
M_bone_w = arm.matrix_world @ Matrix.Translation(pb_wr.tail) @ pb_wr.matrix.to_3x3().to_4x4()
# Actually Blender bone parent matrix is arm.matrix_world @ pb_wr.matrix @ Translation((0, pb_wr.length, 0))
M_parent = arm.matrix_world @ pb_wr.matrix @ Matrix.Translation((0, pb_wr.length, 0))
l_rifle.matrix_parent_inverse = Matrix.Identity(4)
l_rifle.matrix_basis = M_parent.inverted() @ M_rifle_w
bpy.context.view_layer.update()

# Save blend
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("SAVED_BLEND", OUT_BLEND)

# Export GLB with all 5 actions!
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True); body.select_set(True); l_rifle.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB,
    export_format="GLB",
    use_selection=True,
    export_apply=False,
    export_animations=True,
    export_animation_mode="ACTIONS",
    export_nla_strips=False,
    export_force_sampling=True,
    export_skins=True,
    export_all_influences=False,
    export_image_format="AUTO",
)
print("EXPORTED_GLB", OUT_GLB)
