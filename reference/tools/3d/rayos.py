"""Busca caras del reves y huecos en un modelo ya exportado: lanza rayos desde fuera y cuenta los que dan primero en la espalda de una cara, con el sitio.

blender -b --factory-startup --python rayos.py -- REPO LETO_Objeto [NIVEL 0]

Mira lo mismo que vera el simulador, que no dibuja las caras por detras. Las laminas de dos caras (vallas, hojas) pueden contar de mas.
Sitios en ejes de Blender: X derecha, -Y frente, Z arriba.
"""
import collections, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from leer_gltf import primitivas

a = sys.argv[sys.argv.index("--") + 1:]
repo, name, niv = a[0], a[1], int(a[2]) if len(a) > 2 else 0
random.seed(4)
vs, fs, de = [], [], []
for mat, pos, _, _, tri, nodo, _ in primitivas(os.path.join(repo, "PackageSources", "ModelLib", name, f"{name}_LOD{niv:02d}.gltf")):
    if (nodo or "").startswith("COL_"):
        continue
    b = len(vs)
    vs += [Vector((x, -z, y)) for x, y, z in pos.tolist()]
    fs += [[b + i for i in t] for t in tri.tolist()]
    de += [mat] * len(tri)
t = BVHTree.FromPolygons(vs, fs, all_triangles=True)
X, Y, Z = (max(abs(v[i]) for v in vs) for i in range(3))
R, mal, ej, tot = 3 * max(X, Y) + 5, collections.Counter(), {}, 0
for _ in range(120000):
    g, h = random.uniform(0, 2 * math.pi), random.choice((1.7, 1.7, 8, 40))
    o = Vector((R * math.cos(g), R * math.sin(g), h))
    r = (Vector((random.uniform(-X, X), random.uniform(-Y, Y), random.uniform(.03, max(Z, .04)))) - o).normalized()
    p, n, k, _ = t.ray_cast(o, r)
    if p is None:
        continue
    tot += 1
    if n.dot(r) > 1e-4:
        w = de[k], round(p.x) // 4 * 4, round(p.y) // 4 * 4, round(p.z) // 3 * 3
        mal[w] += 1
        ej.setdefault(w, tuple(round(x, 2) for x in p))
print("RAYOS", name, "nivel", niv, tot, "del reves", sum(mal.values()))
for w, n in mal.most_common(6):
    print("   ", n, w[0], "en", ej[w])
