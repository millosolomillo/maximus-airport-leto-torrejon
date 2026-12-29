"""Lee un .gltf ya exportado: primitivas(ruta) -> lista de (material, posiciones, normales, uv, triangulos), en ejes glTF (y arriba)."""
import json, os, numpy as np
K = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; Z = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def primitivas(f):
    g = json.load(open(f)); B = [open(os.path.join(os.path.dirname(f), b["uri"]), "rb").read() for b in g["buffers"]]
    def r(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; k = Z[a["type"]]; t = np.dtype(K[a["componentType"]]); s = v.get("byteStride") or k * t.itemsize; o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        q = np.frombuffer(B[v["buffer"]], "u1", (a["count"] - 1) * s + k * t.itemsize, o); return np.lib.stride_tricks.as_strided(q, (a["count"], k * t.itemsize), (s, 1)).copy().view(t).reshape(-1, k)
    out = []
    for n in g["nodes"]:
        if "mesh" not in n: continue
        for p in (q for q in g["meshes"][n["mesh"]]["primitives"] if "TEXCOORD_0" in q["attributes"] and "material" in q): a = p["attributes"]; out.append((g["materials"][p["material"]]["name"], r(a["POSITION"]).astype("f8") + np.array(n.get("translation", (0, 0, 0))), r(a["NORMAL"]), r(a["TEXCOORD_0"]), r(p["indices"]).reshape(-1, 3), n.get("name"), {k: r(v) for k, v in a.items() if k not in ("POSITION", "NORMAL", "TEXCOORD_0")}))
    return out
