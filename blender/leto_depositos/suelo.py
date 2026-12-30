"""Pasa los caminos y firmes de campo_datos.py a reference/tools/depositos_suelo.txt, que lee reference/tools/depositos.py. python suelo.py REPO   (necesita shapely)"""
import sys, os
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import campo_datos as c
TINTE = {'A': ('N', '101 105 106', 255, .25), 'H': ('P', '128 120 110', 255, .2), 'G': ('P', '118 117 108', 215, .6)}; BORDE = ('P', '92 79 60', 120, .8)        # colores ya usados en el escenario
NOMBRE = {'A': 'asfalto', 'H': 'losas', 'G': 'grava'}; NIVEL = {'A': -66, 'H': -64, 'G': -68}; L = []


def fila(n, m, nivel, g, giro=0):
    for q in getattr(g, 'geoms', [g]): L.append(f"{n}|{m[0]}|{m[1]}|{nivel}|{m[2]}|{m[3]}|{giro}|" + ' '.join(f'{v:.2f}' for p in list(orient(q).exterior.coords)[:-1] for v in p) + '\n')


for t, an, P in c.CAMINOS:
    if t not in TINTE: continue
    P = c.curva(P); g = LineString(P)
    if t == 'A': fila('Borde camino', BORDE, -70, g.buffer(an / 2 + .7, cap_style=2, join_style=1, quad_segs=2).simplify(.08))
    fila('Camino ' + NOMBRE[t], TINTE[t], NIVEL[t], g.buffer(an / 2, cap_style=2, join_style=1, quad_segs=2).simplify(.05), 1)
for t, P in c.FIRMES: fila('Firme ' + NOMBRE[t], TINTE[t], NIVEL[t] + 1, Polygon(P))
for i, tono in enumerate('102 101 95,136 129 116,114 114 105,128 121 108,134 127 113,104 104 98,130 122 110,112 111 103,120 115 104,138 131 118,108 107 100,126 120 109'.split(',')):      # patio de losas de dos tonos, tres filas de cuatro
    a, x = -853 + i % 4 * 7.25, -261 - i // 4 * 7.67; fila('Losa del patio', ('P', tono, 255, .15), NIVEL['H'] + 2, Polygon([(a + .06, x - .06), (a + 7.19, x - .06), (a + 7.19, x - 7.61), (a + .06, x - 7.61)]))
fila('Tierra clara', ('P', '150 142 124', 190, 1.5), NIVEL['A'] + 1, Polygon([(-499, -251), (-494, -247), (-489, -249), (-486, -254), (-482, -257), (-485, -262), (-491, -265), (-498, -263), (-500, -257)]))      # junto al puesto 5
with open(os.path.join(sys.argv[1], 'reference/tools/depositos_suelo.txt'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# nombre|material (P hormigon, N asfalto)|rojo verde azul|nivel|opacidad|borde|girado|a x a x ... en metros de runway.py. Lo escribe blender/leto_depositos/suelo.py\n' + ''.join(L))
print(len(L), 'dibujos')
