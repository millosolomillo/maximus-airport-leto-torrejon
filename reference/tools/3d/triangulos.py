"""Busca dibujos del suelo que al partirse en triangulos rellenan de mas (uniones que rozan esquinas): en el simulador salen triangulos oscuros.

blender -b --factory-startup --python triangulos.py -- reference/tools/OBJETO_suelo.txt      un dibujo por linea, con los puntos en el octavo campo, como naves_suelo.txt"""
import sys, collections
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
mal = collections.Counter(); tot = collections.Counter()
for l in open(sys.argv[-1], encoding="utf-8"):
    if l[0] == "#": continue
    c = l.rstrip("\n").split("|"); q = list(map(float, c[7].split())); p = [Vector((a, b, 0)) for a, b in zip(q[::2], q[1::2])]; tot[c[0]] += 1
    fuera = 0
    for a, b, d in tessellate_polygon([p]):
        ar = abs((p[b] - p[a]).cross(p[d] - p[a]).z) / 2; x, y, _ = (p[a] + p[b] + p[d]) / 3; dentro = False
        if ar < .05: continue
        for m, n in zip(p, p[1:] + p[:1]):
            if (m.y > y) != (n.y > y) and x < (n.x - m.x) * (y - m.y) / (n.y - m.y) + m.x: dentro = not dentro
        if not dentro: fuera += ar
    if fuera > .5: mal[c[0]] += 1; print("MAL", c[0], "rellena de mas", round(fuera, 1), "m2  u", round(min(q[::2])), round(max(q[::2])), "v", round(min(q[1::2])), round(max(q[1::2])))
print("DIBUJOS", sum(tot.values()), "MAL", sum(mal.values()), dict(mal))
