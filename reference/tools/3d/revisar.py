"""Revisa lo exportado: triangulos por nivel, triangulos degenerados, texturas, pixeles por metro y GUID repetidos.

python revisar.py REPO LETO_Objeto
"""
import collections, glob, json, os, re, sys
import numpy as np
from PIL import Image

repo, name = sys.argv[1:3]
lib = os.path.join(repo, "PackageSources", "ModelLib")
KIND = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
SIZE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
bad = []


def read(g, blob, i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    n = SIZE[a["type"]]
    return np.frombuffer(blob, KIND[a["componentType"]], a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)


levels = sorted(glob.glob(os.path.join(lib, name, name + "_LOD*.gltf")))
assert levels, "no hay nada exportado de " + name
before = None
for path in levels:
    g = json.load(open(path, encoding="utf-8"))
    blob = open(path[:-5] + ".bin", "rb").read()
    images = [os.path.join(os.path.dirname(path), i["uri"]) for i in g.get("images", [])]
    bad += ["falta la textura " + os.path.basename(i) for i in images if not os.path.exists(i)]
    bad += ["falta el .xml de " + os.path.basename(i) for i in images if not os.path.exists(i + ".xml")]
    total = flat = 0
    density = {}
    for node in g["nodes"]:
        if "mesh" not in node or node["name"].startswith("COL_"):
            continue
        for p in g["meshes"][node["mesh"]]["primitives"]:
            idx = read(g, blob, p["indices"]).reshape(-1, 3)
            t = read(g, blob, p["attributes"]["POSITION"])[idx].astype(float)
            area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
            total += len(idx)
            flat += int((area < 1e-10).sum())
            m = g["materials"][p["material"]]
            b = m["pbrMetallicRoughness"].get("baseColorTexture")
            if b is None or not os.path.exists(images[g["textures"][b["index"]]["source"]]):
                continue
            w, h = Image.open(images[g["textures"][b["index"]]["source"]]).size
            uv = read(g, blob, p["attributes"]["TEXCOORD_0"])[idx] * (w, h)
            d, e = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
            ok = area > 1e-8
            px = np.sqrt(np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0])[ok] / 2 / area[ok])
            order = np.argsort(px)
            c = np.cumsum(area[ok][order])
            density[m["name"]] = round(float(px[order][np.searchsorted(c, c[-1] / 2)]))
    print(os.path.basename(path), total, "triangulos,", flat, "degenerados; px/m:", density)
    if flat:
        bad.append(f"{os.path.basename(path)}: {flat} triangulos degenerados")
    if before is not None and total >= before:
        bad.append(f"{os.path.basename(path)}: no tiene menos triangulos que el nivel anterior")
    before = total
ids = collections.Counter()
for x in glob.glob(os.path.join(lib, "*", "*.xml")):
    ids.update(re.findall(r'<ModelInfo[^>]*guid="([^"]+)"', open(x, encoding="utf-8").read()))
bad += ["GUID repetido " + k for k, n in ids.items() if n > 1]
print("MAL:" if bad else "todo bien", *bad, sep="\n  " if bad else " ")
sys.exit(bool(bad))
