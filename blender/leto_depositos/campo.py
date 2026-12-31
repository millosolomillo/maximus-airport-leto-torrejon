"""Hierba de los tres campos entre la pista y la plataforma: LETO_JP_Campo_1.. y su tierra, LETO_JP_Tierra_1.. (mallas proyectadas, aparte porque el tipo de suelo es uno por malla), y su mapa de color LETO_JP_Campo_Detalle_ALBD, pintado por codigo.
python campo.py REPO [mapa|mallas]     (necesita shapely). Escribe tambien reference/tools/depositos_campo.txt, con el centro de cada trozo.
La hierba es la comun del escenario (LETO_Naves_Hierba); el mapa de color la multiplica (128 = igual), y donde hay firme multiplica a LETO_JP_Firme. Cada campo tiene su franja en el mapa: las UV se corren un numero entero de baldosas y no se nota."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as gf, map_coordinates, distance_transform_edt
import campo_datos as c, datos as d
BALDOSA, T, N, X1, FR = 6.0, 1104.0, 4096, -27.0, 276.0       # baldosa de hierba; vuelta del mapa; pixeles; canto de arriba y alto de cada franja
FRANJA = [(-1878, -1850, -1380), (-1368, -1340, -790), (-1146, -1120, -314), (-594, -314, 486)]      # a donde empieza la franja (multiplo de 6; la ultima, media vuelta despues) y tramo que cubren sus mallas
CAMPO = [0, 1, 2, 2]
# colores tal como se quieren ver, a la luz de la imagen aerea: las letras de campo_tonos.txt (A-Z, a-r), de oscuro a claro
PALETA = np.array([(36,59,41), (52,46,39), (46,64,45), (65,56,46), (54,71,50), (64,68,51), (77,64,52), (63,77,55), (72,74,56), (88,70,57), (73,82,61), (81,76,60), (90,78,63), (83,85,65), (93,85,68), (102,81,64), (91,92,71), (101,88,72), (99,96,76), (112,90,71), (107,94,76), (113,98,79), (108,102,82), (122,99,78), (118,103,84), (121,108,89), (126,107,85), (127,111,92), (133,113,90), (132,115,96), (137,118,95), (137,120,101), (142,123,99), (142,124,105), (146,127,103), (146,128,109), (151,131,108), (151,134,115), (156,136,112), (159,140,118), (167,145,120), (164,148,130), (175,153,129), (184,165,143)], 'f4')
COL = {'pajizo': (180, 158, 128), 'pardo': (105, 90, 62), 'marron': (90, 74, 58), 'tierra': (136, 118, 95), 'claro': (170, 152, 126)}
FIRME = {'A': (160, 150, 131), 'H': (162, 153, 137), 'G': (163, 153, 133), 'P': (146, 136, 119)}
# lo que ensena el simulador segun lo que se pinta: con el mapa neutro (127.5) sale NEUTRO, y de ahi sube con la potencia POT. Medido en dos capturas del 30-12-2026, una de cerca (puesto 5) y otra desde el aire; en la hierba, el termino medio de las dos.
# LUZ lleva los tonos de la imagen a los del simulador: con ella el camino viejo queda cerca del tono de la calle de rodaje, que alli sale (218, 203, 196). El firme, un 12 % mas oscuro que en la cuarta version, que salio pasada de blanco. El de la hierba sale de otra captura desde el aire de la quinta version, que quedo verdosa y un 13 % oscura, a medias con lo que se ve de cerca
LUZ = {'hierba': np.array((1.36, 1.35, 1.2)), 'firme': np.array((1.29, 1.26, 1.31))}; NEUTRO = {'hierba': np.array((166., 143, 92)), 'firme': np.array((165., 150, 131))}; POT = {'hierba': np.array((1.1, 1.1, 1.1)), 'firme': np.array((.85, .87, .96))}
K = N / T; MARGEN = 2.5; SUPERFICIE = {'Campo': 'GRASS', 'Tierra': 'DIRT'}


def franja(a0, g, w=N):
    import firmes
    from scipy.ndimage import zoom
    h = round(FR * K); LA = w / K; ej = a0 + (np.arange(w, dtype='f4') + .5) / K; a, x = np.meshgrid(ej, X1 - (np.arange(h, dtype='f4') + .5) / K)
    def R(m, al=1.):                                                                                       # ruido de tamano m metros, estirado al veces a lo largo de la pista
        q = g.standard_normal((int(FR / m) + 5, int(LA / m / al) + 5)).astype('f4'); Y = np.arange(h) / K / m + 1; X = np.arange(w) / K / m / al + 1
        q = np.asarray(Image.fromarray(q).transform((w, h), Image.AFFINE, (1 / K / m / al, 0, 1, 0, 1 / K / m, 1), Image.BICUBIC)); return (q - q.mean()) / q.std()
    def F(m, n, p=.62, al=1.): s = sum(p ** i * R(m / 2 ** i, al) for i in range(n)); return (s - s.mean()) / s.std()   # suma de escalas
    gr, md, fi, pz = F(60, 5), F(18, 5, .7), F(4.5, 4, .85), F(.9, 2, .9); raya = F(3.2, 3, .7, 14) * .7 + R(1.1, 30) * .5
    wa, wx = F(22, 4) * 6, F(22, 4) * 4.5
    Z = np.array([['ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.'.index(k) for k in r.strip()] for r in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'campo_tonos.txt'), encoding='utf-8') if r[0] != '#'])
    i_, j_ = distance_transform_edt(Z == 52, return_distances=False, return_indices=True); Z = PALETA[Z[i_, j_]]; q = [(X1 - x) / 3 - .5 + .22 * fi + .3 * pz, (a + 1884) / 3 - .5 + .35 * fi + .3 * pz]      # celdas de 3 m con los bordes rotos por el azar
    im = np.dstack([map_coordinates(Z[..., i], q, order=1, mode='nearest') for i in range(3)]).astype('f4'); lum = im.mean(2); ver = np.clip((im[..., 1] - im[..., 0] + 4) / 16, 0, 1); seca = np.clip((lum - 98) / 28, 0, 1) * (1 - ver); roja = np.clip((im[..., 0] - im[..., 1] - 12) / 7, 0, 1) * np.clip((108 - lum) / 22, 0, 1)      # verde, pajizo y mata rojiza
    im *= (1 + .025 * md + .045 * fi + .022 * raya * (1 - roja) + .05 * pz * (1 + roja))[..., None]
    def mezcla(t, k): nonlocal im; im += (np.array(COL[t], 'f4') * (1 + .06 * md + .08 * fi)[..., None] - im) * k[..., None]
    lin = lambda P, an, E=1: (lambda I: (ImageDraw.Draw(I).line([((q[0] - a0) * K * E, (X1 - q[1]) * K * E) for q in P], fill=255, width=max(1, round(an * K * E)), joint='curve'), np.asarray(I.resize((w, h), Image.BOX) if E > 1 else I, 'f4') / 255)[1])(Image.new('L', (w * E, h * E)))
    for A, X_, ra, rx in c.CALVAS:
        u = slice(*np.searchsorted(ej, (A - 2.5 * ra - 8, A + 2.5 * ra + 8)))
        if u.stop - u.start > 2: k = np.zeros((h, w), 'f4'); d_ = np.exp(-(((a[:, u] + .25 * wa[:, u] - A) / ra) ** 2 + ((x[:, u] + .25 * wx[:, u] - X_) / rx) ** 2) ** 1.4); k[:, u] = np.clip(d_ * 1.3 + (.18 * md + .2 * fi)[:, u] - .3, 0, .85) * (d_ > .03); mezcla('claro', k)
    im *= (1 + .06 * pz + .015 * raya * (1 + seca) + .03 * g.standard_normal((h, w)).astype('f4'))[..., None]                                                           # grano y rayas de siega
    def motas(n, dens, r0, r1, col, op, sombra=.0):                                                          # matas una a una; el sitio lo decide dens
        nonlocal im
        pu, pv, z = g.random(n) * w, g.random(n) * h, g.random((n, 3)); y = dens[pv.astype(int), pu.astype(int)] > z[:, 0]; pu, pv, z = pu[y], pv[y], z[y]; r = (r0 + (r1 - r0) * z[:, 1] ** 2.5) * K; Q = 3
        for des, co, o in ((.45, (38, 40, 30), sombra), (0, col, op)):
            if not o: continue
            m = Image.new('L', (w * Q, h * Q)); dr = ImageDraw.Draw(m); [dr.ellipse(((A - e + des * e) * Q, (B_ - e * .85 - des * e) * Q, (A + e + des * e) * Q, (B_ + e * .85 - des * e) * Q), fill=int(255 * (.55 + .45 * b))) for A, B_, e, b in zip(pu, pv, r, z[:, 2])]
            m = np.asarray(m.resize((w, h), Image.BOX), 'f4') / 255 * o; im += (np.array(co, 'f4') * (1 + .12 * pz)[..., None] - im) * m[..., None]
    sue = np.clip(F(26, 5, .7) * .5 - .25, 0, 1); m = w * h // 100
    motas(m * 3, np.clip(ver * .6 + sue * .2, 0, 1), .2, .9, (56, 62, 45), .34, .12); motas(m * 6, np.clip(.1 + .3 * sue + .3 * ver, 0, 1), .14, .34, (74, 73, 55), .18); motas(m * 5, np.clip(.08 + .3 * seca + .2 * np.clip(md, 0, 1), 0, 1), .14, .4, (154, 135, 108), .13)
    motas(m * 5, np.clip(roja * (.55 + .3 * md), 0, 1), .2, .8, (82, 56, 45), .5, .3); motas(m * 6, roja * .6, .12, .3, (128, 98, 74), .4)                                  # matas secas rojizas
    G, RO, _ = firmes.planta()
    for an, P, *_ in RO:                                                                                         # caminos de tierra: dos rodadas
        P = np.array([p for p in P], float); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; D = np.arange(0, L_[-1], 1.); P = np.c_[np.interp(D, L_, P[:, 0]), np.interp(D, L_, P[:, 1])]; V = np.gradient(P, axis=0); V /= np.linalg.norm(V, axis=1)[:, None]
        mezcla('pajizo', np.clip(gf(lin(P, 2.4), 2) * (.62 + .15 * md + .18 * fi), 0, .8)); [mezcla('pajizo', lin(P + np.c_[-V[:, 1], V[:, 0]] * s_, .5, 3) * np.clip(.4 + .2 * md + .2 * fi, .05, .7)) for s_ in (-.78, .78)]
    for t, an, P in c.CAMINOS:
        if t in 'CSZ': mezcla({'C': 'pajizo', 'S': 'claro', 'Z': 'marron'}[t], np.clip(gf(lin(c.curva(P), an * .9), 1.8) * np.clip({'S': 1.0}.get(t, .6) + .2 * md + .25 * fi, {'S': .6}.get(t, .15), 1.3), 0, {'C': .42, 'S': .75, 'Z': .7}[t]))
    for t, an, P in c.CAMINOS:                                                                                    # rodadas sueltas de un coche por la hierba
        if t == 'R': [mezcla('claro', lin([(u, v + s_) for u, v in c.curva(P)], an, 3) * np.clip(.42 + .22 * md + .2 * fi, .08, .7)) for s_ in (-.85, .85)]
    for A in c.ARQUETAS: k = np.exp(-(((a - A + wa * .2) / 5.5) ** 2 + ((x + 284.5 + wx * .2) / 4.5) ** 2) ** 1.5); mezcla('claro', np.clip(k * 1.1 + .15 * fi - .2, 0, .75) * (k > .02))          # tierra clara alrededor de cada arqueta
    for A in d.CASETA.values(): mezcla('tierra', np.clip(np.exp(-(((a - A - 5) / 14) ** 2 + ((x + 248) / 9) ** 2) ** 2) * (.55 + .25 * md + .3 * fi), 0, .7))                    # el suelo pisado entre las casetas
    # firmes: aqui el mapa multiplica a LETO_JP_Firme, no a la hierba
    q = Image.new('L', (w * 2, h * 2)); dq = ImageDraw.Draw(q); p2 = lambda r: [((u - a0) * K * 2, (X1 - v) * K * 2) for u, v in r.coords]
    for p in getattr(G, 'geoms', [G]): dq.polygon(p2(p.exterior), fill=255); [dq.polygon(p2(r), fill=0) for r in p.interiors]
    q = (np.asarray(q.resize((w, h), Image.BOX), 'f4') / 255)[..., None]; to = np.ones((h, w, 3), 'f4') * FIRME['A']
    for t, P in c.FIRMES:
        I = Image.new('L', (w, h)); ImageDraw.Draw(I).polygon([((u - a0) * K, (X1 - v) * K) for u, v in P], fill=255); to[np.asarray(I) > 0] = FIRME[t]
        if t == 'P': k = lin(list(P) + [P[0]], 1.6, 2)[..., None]; to += (np.array((176, 166, 146)) - to) * k * .7                                                                 # la pera tiene el borde mas claro
    for t, an, P in c.CAMINOS:
        if t == 'G': to[lin(c.curva(P), an + 1) > 0] = FIRME['G']
    for i in range(12): A, X_ = -853 + i % 4 * 7.25, -261 - i // 4 * 7.67; o = (a > A) & (a < A + 7.25) & (x < X_) & (x > X_ - 7.67); to[o] *= (.8, 1.08, .9, 1.02, 1.06, .82, 1.04, .88, .95, 1.1, .85, 1.0)[i]; to[o & ((a < A + .3) | (x > X_ - .3))] = (96, 94, 70)       # patio de losas de dos tonos
    to *= (1 + .07 * md + .05 * fi)[..., None]; k = np.exp(-(((a + 491) / 8.5) ** 2 + ((x + 256 + .5 * (a + 491)) / 6.5) ** 2) ** 1.5); k = (np.clip(k * 1.5 + .2 * fi - .35, 0, 1) * (k > .02) * .85)[..., None]                          # tierra clara junto al puesto 5
    im += (np.array((172, 158, 128)) - im) * k; to += (np.array((172, 158, 128)) - to) * k
    val = lambda t, k: (np.maximum(t, 1) * LUZ[k] / NEUTRO[k]) ** (1 / POT[k]); return val(im, 'hierba') * (1 - q) + val(to, 'firme') * q


def mapa(out):
    import firmes; firmes.TEX = out + '/blender/textures/LETO_JP_Firme_ALBD.png'
    from concurrent.futures import ProcessPoolExecutor
    m = np.zeros((N, N, 3), 'f4'); assert FRANJA[3][0] - FRANJA[2][0] == T / 2                                   # el campo grande se dibuja de una vez y se corta en dos franjas
    with ProcessPoolExecutor(3) as ex: A, B, f = ex.map(_una, [(FRANJA[0][0], 11, N, firmes.TEX), (FRANJA[1][0], 12, N, firmes.TEX), (FRANJA[2][0], 13, N * 3 // 2, firmes.TEX)])
    for i, q in enumerate((A, B, f[:, :N], f[:, N // 2:])): y = round(i * FR * K); m[y:y + q.shape[0]] = q[:N - y]
    m = np.clip(m * 127.5, 0, 255); Image.fromarray((m + .5).astype('uint8')).save(out + '/blender/textures/LETO_JP_Campo_Detalle_ALBD.png', compress_level=6); print('mapa', m.reshape(-1, 3).mean(0).round(), 'saturado', round(float((m > 254).mean()) * 100, 2), '%')


def _una(q): import firmes; firmes.TEX = q[3]; return franja(q[0], np.random.default_rng(q[1]), q[2])


def tierras():
    """Suelo que en la imagen aerea es tierra y no hierba: roderas, sendas, calvas, suelo pisado entre las casetas y alrededor de las arquetas. Tambien lo de debajo de las losas vacias. Devuelve el poligono de tierra y el de los firmes."""
    import firmes
    from shapely.geometry import LineString, Point, box, Polygon
    from shapely.affinity import scale, translate
    from shapely.ops import unary_union as une
    g = np.random.default_rng(21); G, RO, _ = firmes.planta()
    def mancha(a, x, ra, rx): t = np.linspace(0, 2 * np.pi, 19)[:-1]; r = .8 + .11 * g.normal(size=18); return Polygon(np.c_[a + ra * r * np.cos(t), x + rx * r * np.sin(t)]).buffer(0)
    Q = [LineString(P).buffer(1.05, cap_style=2) for _, P, *_ in RO] + [LineString(c.curva(P)).buffer(an * .4, cap_style=2) for t, an, P in c.CAMINOS if t in 'CS']
    Q += [mancha(*q) for q in c.CALVAS] + [mancha(A, -284.5, 5.5, 4.5) for A in c.ARQUETAS] + [mancha(A + 5, -248, 14, 9) for A in d.CASETA.values()] + [mancha(-491, -256, 8.5, 6.5)]
    Q += [box(a - d.LOSA[0] / 2, d.XC - d.LOSA[1] / 2, a + d.LOSA[0] / 2, d.XC + d.LOSA[1] / 2) for a in d.VACIA.values()]; return une(Q).simplify(.12), G


def mallas(out):
    import bpy, bmesh
    from shapely import constrained_delaunay_triangles
    from shapely.geometry import Polygon, box
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union as une
    TI, FI = tierras(); FI = une([FI.buffer(-.6)] + [box(*q) for q in c.soleras()])                                                                     # la hierba no pasa por debajo de los firmes ni de la tierra: ahi no puede brotar nada
    bpy.ops.wm.read_factory_settings(use_empty=True); L = []; mat = bpy.data.materials.new('LETO_Naves_Hierba'); mat['detalle'] = 'LETO_JP_Campo_Detalle'; mat['detalle_uv'] = BALDOSA / T; cu = {'Campo': 0, 'Tierra': 0}; m2 = {'Campo': 0, 'Tierra': 0}
    for i, (a0, a1, a2) in enumerate(FRANJA):
        G = Polygon(c.CAMPOS[CAMPO[i]]).buffer(MARGEN, join_style=2).simplify(.4); m = max(1, math.ceil((a2 - a1) / 222)); pa = (a2 - a1) / m
        for j in range(m):
            for x0, x1 in ((-301.5, -166), (-166, -30.5)):
                q = G.intersection(box(a1 + j * pa, x0, a1 + (j + 1) * pa, x1))
                if q.area < 30: continue
                for nom, w in (('Campo', q.difference(TI).difference(FI)), ('Tierra', q.intersection(TI.buffer(.04)).difference(FI))):
                    w = [p for p in getattr(w, 'geoms', [w]) if p.geom_type == 'Polygon' and p.area > .02]
                    if sum(p.area for p in w) < 2: continue
                    ve, fa = {}, []; ix = lambda k: ve.setdefault((round(k[0], 4), round(k[1], 4)), len(ve))
                    for p in w:
                        for t in constrained_delaunay_triangles(p).geoms:
                            if t.area > 1e-3: f = [ix(k) for k in list(orient(t).exterior.coords)[:3]]; fa.append(f) if len(set(f)) == 3 else None
                    P = list(ve); A = np.array(P); ca, cx = (A.min(0) + A.max(0)) / 2; assert np.ptp(A[:, 0]) <= 226 and np.ptp(A[:, 1]) <= 148; cu[nom] += 1; m2[nom] += sum(p.area for p in w)
                    me = bpy.data.meshes.new('m'); me.from_pydata([(u - ca, v - cx, 0) for u, v in P], [], fa); me.materials.append(mat); l = me.uv_layers.new(name='UVMap'); assert all(f.normal.z > .9 for f in me.polygons)
                    for k in me.loops: u, v = P[k.vertex_index]; l.data[k.index].uv = ((u - a0) / BALDOSA, 1 - (i * FR + X1 - v) / BALDOSA)
                    k = f'{nom}_{cu[nom]}'; o = bpy.data.objects.new(f'LETO_JP_{k}_LOD00', me); bpy.context.scene.collection.objects.link(o); L.append((k, ca, cx, SUPERFICIE[nom]))
    blend = out + '/blender/leto_depositos_campo.blend'; bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True); exp = compile(open(out + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
    for k, *_ in L: sys.argv = ['x', '--', out, f'LETO_JP_{k}', '0']; exec(exp, {'__name__': '__main__'})
    with open(out + '/reference/tools/depositos_campo.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('# malla|a|x del centro, en metros de runway.py|tipo de suelo que se le dice al simulador. Lo escribe blender/leto_depositos/campo.py\n' + ''.join(f'{k}|{u:.3f}|{v:.3f}|{t}\n' for k, u, v, t in L))
    print('trozos', len(L), 'triangulos', sum(len(o.data.polygons) for o in bpy.data.objects), 'm2', {k: round(v) for k, v in m2.items()})


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); que = sys.argv[2] if len(sys.argv) > 2 else 'todo'
    if que != 'mallas': mapa(out)
    if que != 'mapa': mallas(out)
