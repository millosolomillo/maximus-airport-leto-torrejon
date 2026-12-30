"""Hierba de los tres campos entre la pista y la plataforma: LETO_JP_Campo_1.. (mallas proyectadas) y su mapa de color LETO_JP_Campo_Detalle_ALBD.
python campo.py REPO     (necesita shapely). Escribe tambien reference/tools/depositos_campo.txt, con el centro de cada trozo.
La hierba es la comun del escenario (LETO_Naves_Hierba); el mapa de color la multiplica (128 = igual). Cada campo tiene su franja en el mapa: las UV se corren un numero entero de baldosas y no se nota."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as gf
import campo_datos as c, datos as d
BALDOSA, T, N, X1, FR = 6.0, 1104.0, 2048, -27.0, 276.0       # baldosa de hierba; vuelta del mapa; pixeles; canto de arriba y alto de cada franja
FRANJA = [(-1878, -1850, -1380), (-1368, -1340, -790), (-1146, -1120, -314), (-594, -314, 486)]      # a donde empieza la franja (multiplo de 6; la ultima, media vuelta despues) y tramo que cubren sus mallas
CAMPO = [0, 1, 2, 2]; HIERBA = np.array((97.4, 86.4, 57.4)); CLARO = 1.15                                # color medio de la hierba; el simulador aclara: se ajusta con capturas
COL = {'ocre': (166, 141, 105), 'tostado': (182, 153, 114), 'rojizo': (150, 114, 82), 'pardo': (132, 119, 94), 'marron': (104, 95, 80), 'gris': (86, 89, 83), 'grisverde': (88, 97, 71), 'verde': (62, 82, 49), 'mata': (54, 63, 41), 'oscuro': (72, 59, 50), 'tierra': (90, 64, 50), 'claro': (186, 170, 132)}
PC = {'C': (188, 172, 138), 'T': (186, 171, 138), 'Z': (100, 94, 68)}
K = N / T; MARGEN = 2.5


def franja(a0, g, w=N):
    h = round(FR * K); LA = w / K; a, x = np.meshgrid(a0 + (np.arange(w) + .5) / K, X1 - (np.arange(h) + .5) / K)
    def R(m, o=4, al=1):
        s = np.zeros((h, w)); f = 1
        for i in range(o): e = m / 2 ** i; q = g.random((int(FR / e) + 4, int(LA / e / al) + 4)).astype('f4'); s += f * np.asarray(Image.fromarray(q).resize((w, h), Image.BICUBIC)); f *= .6
        return (s - s.mean()) / s.std()
    wa, wx, n1, n2, n3 = R(16, 5) * 4.5, R(16, 5) * 3, R(10, 4, 1.8), R(4, 3, 1.4), g.standard_normal((h, w)); im = np.ones((h, w, 3)) * COL['ocre']
    v = np.clip((a + 1360) / 25, 0, 1)[..., None]; im = im * (1 - v) + np.array((147, 134, 104)) * v                  # pasada la C2 el campo es mas apagado
    v = np.clip((a + wa * 3 + 330) / 260, 0, 1) * .85; im = im * (1 - v[..., None]) + np.array((97, 99, 71)) * v[..., None]; im += (n1 * 7 + R(45) * 5)[..., None] * np.array([1, .95, .75])
    for t, ca, cx, ra, rx, f in c.MANCHAS:
        if not a0 - 150 < ca < a0 + LA + 150: continue
        q = np.sqrt(((a + wa - ca) / ra) ** 2 + ((x + wx - cx) / rx) ** 2) + n1 * .24 + n2 * .22; k = (np.clip((1.22 - q) / .42, 0, 1) * min(1, f * 1.12))[..., None]; im = im * (1 - k) + np.array(COL[t]) * k
    im += (n2 * 6 + n3 * 5 + R(2.5, 2, 30) * 3)[..., None] * np.array([1, .97, .85])                              # grano y rayas de siega, a lo largo de la pista
    Q = 3
    def capa(dib, col, op, var):
        nonlocal im
        m = Image.new('L', (w * Q, h * Q)); dib(ImageDraw.Draw(m)); m = np.asarray(m.resize((w, h), Image.BOX), float) / 255 * op; m = np.clip(m * (1 + n2 * var), 0, 1)[..., None]; im = im * (1 - m) + (np.array(col) + n1[..., None] * 4) * m
    p = lambda q: ((q[0] - a0) * K * Q, (X1 - q[1]) * K * Q); lin = lambda P, an: (lambda dd: dd.line([p(q) for q in P], fill=255, width=max(1, round(an * K * Q)), joint='curve'))
    for t, an, f, P in c.TRAZOS:                                     # con el borde deshecho, no una cinta
        m = Image.new('L', (w, h)); ImageDraw.Draw(m).line([((q[0] - a0) * K, (X1 - q[1]) * K) for q in c.curva(P)], fill=255, width=max(1, round(an * K)), joint='curve')
        q = gf(np.asarray(m, float) / 255, max(.8, an * K * .3)); k = (np.clip((q * (1 + .35 * n1 + .3 * n2) - .16) / .5, 0, 1) * f)[..., None]; im = im * (1 - k) + np.array(COL[t]) * k
    for ca, cx, ra, rx, n in c.MATAS:
        z = g.random((n, 4)); u, r = 2 * np.pi * z[:, 0], np.sqrt(z[:, 1]); pu, pv = ca + ra * r * np.cos(u), cx + rx * r * np.sin(u)
        capa(lambda dd: [dd.ellipse([*p((a_ - q, x_ + q)), *p((a_ + q, x_ - q))], fill=round(90 + 160 * b)) for a_, x_, q, b in zip(pu, pv, .3 + .7 * z[:, 2] ** 3, z[:, 3])], (52, 62, 42), .7, .1)
    for t, an, P in c.CAMINOS:
        P = c.curva(P)
        if t not in 'AG': capa(lin(P, an + 1.5), (118, 104, 74), .15 if t == 'Z' else .35, .3)
        else: capa(lin(P, an + 3), (126, 112, 82), .6, .35)                                                # tierra pisada a los lados del firme
        if t == 'T':
            P = np.array(P, float); V = np.gradient(P, axis=0); V /= np.linalg.norm(V, axis=1)[:, None]; [capa(lin(P + np.c_[-V[:, 1], V[:, 0]] * s, .95), PC[t], .6, .3) for s in (-.9, .9)]
        elif t in 'CZ': capa(lin(P, an), PC[t], .5 if t == 'C' else .5, .4)
    for q, L in d.TAPAS.items():                                                                             # el suelo pisado al pie de cada pieza
        for l, xx in zip(L, d.TAPA_X):
            for ca, _ in l: capa(lambda dd: dd.ellipse([*p((ca - 1.7, xx + 1.7)), *p((ca + 1.7, xx - 1.7))], fill=255), (112, 98, 70), .6, .3)
    return im


def mapa(out):
    g = np.random.default_rng(11); m = np.zeros((N, N, 3))
    f = franja(FRANJA[2][0], g, N * 3 // 2); assert FRANJA[3][0] - FRANJA[2][0] == T / 2                      # el campo grande se dibuja de una vez y se corta en dos franjas
    for i, q in enumerate((franja(FRANJA[0][0], g), franja(FRANJA[1][0], g), f[:, :N], f[:, N // 2:])): y = round(i * FR * K); m[y:y + q.shape[0]] = q[:N - y]
    m = np.clip(m / CLARO / HIERBA * 127.5, 0, 255); Image.fromarray((m + .5).astype('uint8')).save(out + '/blender/textures/LETO_JP_Campo_Detalle_ALBD.png', optimize=True); print('mapa', m.reshape(-1, 3).mean(0).round(), 'saturado', round((m > 254).mean() * 100, 2), '%')


def mallas(out):
    import bpy, bmesh
    from shapely.geometry import Polygon, box
    from shapely.geometry.polygon import orient
    from mathutils import Vector as V
    from mathutils.geometry import tessellate_polygon
    bpy.ops.wm.read_factory_settings(use_empty=True); n = 0; L = []; mat = bpy.data.materials.new('LETO_Naves_Hierba'); mat['detalle'] = 'LETO_JP_Campo_Detalle'; mat['detalle_uv'] = BALDOSA / T
    for i, (a0, a1, a2) in enumerate(FRANJA):
        G = Polygon(c.CAMPOS[CAMPO[i]]).buffer(MARGEN, join_style=2).simplify(.4); m = max(1, math.ceil((a2 - a1) / 222)); pa = (a2 - a1) / m
        for j in range(m):
            for x0, x1 in ((-301.5, -166), (-166, -30.5)):
                q = G.intersection(box(a1 + j * pa, x0, a1 + (j + 1) * pa, x1)); q = max(q.geoms, key=lambda g: g.area) if hasattr(q, 'geoms') else q
                if q.area < 30: continue
                P = list(orient(q).exterior.coords)[:-1]; b = q.bounds; ca, cx = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; assert b[2] - b[0] <= 226 and b[3] - b[1] <= 148; n += 1
                me = bpy.data.meshes.new('m'); me.from_pydata([(u - ca, v - cx, 0) for u, v in P], [], [t if (V((*P[t[1]], 0)) - V((*P[t[0]], 0))).cross(V((*P[t[2]], 0)) - V((*P[t[0]], 0))).z > 0 else t[::-1] for t in tessellate_polygon([[V((*r, 0)) for r in P]])]); me.materials.append(mat); l = me.uv_layers.new(name='UVMap')
                for k in me.loops: u, v = P[k.vertex_index]; l.data[k.index].uv = ((u - a0) / BALDOSA, 1 - (i * FR + X1 - v) / BALDOSA)
                z = [p.index for p in me.polygons if p.area < 1e-3]
                if z: bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[k] for k in z], context='FACES'); bm.to_mesh(me); bm.free()
                o = bpy.data.objects.new(f'LETO_JP_Campo_{n}_LOD00', me); bpy.context.scene.collection.objects.link(o); L.append((n, ca, cx))
    blend = out + '/blender/leto_depositos_campo.blend'; bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True); exp = compile(open(out + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
    for k, _, _ in L: sys.argv = ['x', '--', out, f'LETO_JP_Campo_{k}', '0']; exec(exp, {'__name__': '__main__'})
    with open(out + '/reference/tools/depositos_campo.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('# trozo de hierba|a|x del centro, en metros de runway.py. Lo escribe blender/leto_depositos/campo.py\n' + ''.join(f'{k}|{u:.3f}|{v:.3f}\n' for k, u, v in L))
    print('trozos', len(L), 'triangulos', sum(len(o.data.polygons) for o in bpy.data.objects))


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); que = sys.argv[2] if len(sys.argv) > 2 else 'todo'
    if que != 'mallas': mapa(out)
    if que != 'mapa': mallas(out)
