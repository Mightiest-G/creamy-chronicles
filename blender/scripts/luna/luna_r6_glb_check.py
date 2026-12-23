#!/usr/bin/env python3
"""Exported-GLB topology & winding check for Luna r6.
Checks open boundary edges (total and per anatomical zone: shoulders, armpits, neck, hips)
and inward-facing triangle patches directly on the exported GLB binary buffers.
"""
import sys, struct, json, numpy as np
from collections import Counter

def check_glb(path):
    b = open(path, "rb").read()
    jlen = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20+jlen])
    binb = b[20+jlen+8:]

    def acc(idx):
        a = j["accessors"][idx]
        bv = j["bufferViews"][a["bufferView"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        dt = {5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}[a["componentType"]]
        nc = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        arr = np.frombuffer(binb, dtype=dt, count=a["count"]*nc, offset=off)
        return arr.reshape(a["count"], nc) if nc > 1 else arr

    # Pick largest skinned mesh primitive (character body)
    best = None
    prim_count = 0
    for m in j.get("meshes", []):
        if "rifle" in (m.get("name") or "").lower(): continue
        for p in m.get("primitives", []):
            prim_count += 1
            c = j["accessors"][p["attributes"]["POSITION"]]["count"]
            if best is None or c > best[0]:
                best = (c, m.get("name"), p)
    _, mname, p = best
    pos = acc(p["attributes"]["POSITION"])
    idx = acc(p["indices"]).reshape(-1, 3)
    ymin, ymax = float(pos[:,1].min()), float(pos[:,1].max())
    h = ymax - ymin

    # Weld vertices within 0.2 mm to find true geometric boundary edges
    q = np.round(pos * 5000).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    tri_w = inv[idx]
    edges = Counter()
    for a, b_, c in tri_w:
        for u, v in ((a,b_), (b_,c), (c,a)):
            edges[(u,v) if u < v else (v,u)] += 1

    rep = np.zeros((int(inv.max()) + 1, 3), dtype=np.float32)
    rep[inv] = pos

    zones = {
        "neck":      lambda m: (0.80 <= (m[1]-ymin)/h <= 0.87) and abs(m[0]) < 0.12,
        "shoulders": lambda m: (0.71 <= (m[1]-ymin)/h <= 0.82) and abs(m[0]) >= 0.08,
        "armpits":   lambda m: (0.67 <= (m[1]-ymin)/h <= 0.76) and (0.08 <= abs(m[0]) <= 0.22),
        "hips":      lambda m: (0.44 <= (m[1]-ymin)/h <= 0.56),
    }
    bnd_total = 0
    bnd_z = {k: 0 for k in zones}
    for (u, v), cnt in edges.items():
        if cnt == 1:
            bnd_total += 1
            mid = 0.5 * (rep[u] + rep[v])
            for k, fn in zones.items():
                if fn(mid): bnd_z[k] += 1

    # Check inward-facing triangles on outer torso/shoulder shell
    v0, v1, v2 = pos[idx[:,0]], pos[idx[:,1]], pos[idx[:,2]]
    centers = (v0 + v1 + v2) / 3.0
    fn = np.cross(v1 - v0, v2 - v0)
    fn_n = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    out = np.stack([centers[:,0], np.zeros(len(centers)), centers[:,2]], axis=1)
    out_n = out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
    dots = np.sum(fn_n * out_n, axis=1)
    yf = (centers[:,1] - ymin) / h

    inw_z = {}
    for k, fn_z in zones.items():
        if k == "neck":
            mask = (yf >= 0.80) & (yf <= 0.87) & (np.abs(centers[:,0]) < 0.12)
        elif k == "shoulders":
            mask = (yf >= 0.71) & (yf <= 0.82) & (np.abs(centers[:,0]) >= 0.08)
        elif k == "armpits":
            mask = (yf >= 0.67) & (yf <= 0.76) & (np.abs(centers[:,0]) >= 0.08) & (np.abs(centers[:,0]) <= 0.22)
        else:
            mask = (yf >= 0.44) & (yf <= 0.56)
        tot = int(mask.sum())
        inw = int((mask & (dots < -0.25)).sum())
        inw_z[k] = (inw, tot, round(100.0*inw/max(tot,1), 1))

    mat = j["materials"][p.get("material", 0)]
    print(f"GLB_CHECK {path}")
    print(f"  mesh={mname} prims={prim_count} verts={len(pos)} tris={len(idx)} h={h:.3f}m y=[{ymin:.3f},{ymax:.3f}] mat={mat.get('name')} doubleSided={mat.get('doubleSided', False)}")
    print(f"  bnd_edges: total={bnd_total} {bnd_z}")
    print(f"  inward_tris(dot<-0.25): {inw_z}")

if __name__ == "__main__":
    for p in sys.argv[1:]:
        check_glb(p)
