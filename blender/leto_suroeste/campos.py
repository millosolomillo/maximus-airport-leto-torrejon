"""Suelo de los campos exteriores del suroeste: LETO_SO_CTierra_1.. (labrado), LETO_SO_CHierba_1.. (matorral y hierba seca), LETO_SO_CSenda_1.. y LETO_SO_CSolar_1.., mallas proyectadas; y su mapa de color.
python campos.py REPO [mapa|mallas]     (necesita shapely). Escribe tambien reference/tools/suroeste_campos.txt, con el centro de cada trozo.
Como suelo.py, pero para verse de lejos: un solo mapa a 2,4 pixeles por metro para 1,8 km2. El tono de cada celda de 5 m esta en campos_tonos.txt."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf, map_coordinates, distance_transform_edt as edt
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import campos_datos as d, suelo as s
from shapely.geometry import LineString
T, N = 1680.0, 4096; K = N / T; BALDOSA = {'CTierra': 4.0, 'CHierba': 6.0, 'CSenda': 4.0, 'CSolar': 4.0}
# trozos del mapa: a y x de arriba a la izquierda, largo, alto, y su sitio en el mapa, en metros. Todo en multiplos de 24, la vuelta comun de las baldosas
PIEZA = [(-3528, 1008, 1104, 912, 0, 0), (-2424, 864, 528, 816, 1104, 0), (-1896, 792, 528, 768, 1104, 816), (-4584, 336, 1104, 768, 0, 912)]
CLASE = {'CTierra': 'Senda', 'CHierba': 'Maleza', 'CSenda': 'Senda', 'CSolar': 'Senda'}                                                             # con que textura de suelo.py va cada una


def raster(formas, a0, x0, h, w, E=3):
    I = Image.new('L', (w * E, h * E)); D = ImageDraw.Draw(I); q = lambda P: [((a - a0) * K * E, (x0 - x) * K * E) for a, x in P]
    for f in formas: D.line(q(f[1]), fill=255, width=max(1, round(f[0] * K * E)), joint='curve') if isinstance(f[0], (int, float)) else D.polygon(q(f), fill=255)
    return np.asarray(I.resize((w, h), Image.BOX), 'f4') / 255


def parcelas():
    """Los LABRADOS con las esquinas de fuera redondeadas: el tractor no apura las puntas. Donde dos se tocan, siguen juntas."""
    from shapely.geometry import Polygon; from shapely.ops import unary_union as U
    todo = U([Polygon(P).buffer(.8, join_style='mitre') for P, *_ in d.LABRADOS]); todo = todo.buffer(-10).buffer(10)
    for P, an, sur in d.LABRADOS:
        q = Polygon(P).buffer(0).intersection(todo); q = max(getattr(q, 'geoms', [q]), key=lambda v: v.area); yield [tuple(v) for v in q.simplify(.15).exterior.coords[:-1]], an, sur


def leer():
    """Color de cada celda de 5 m, y cuales son de tierra trabajada."""
    R = [r.rstrip('\n') for r in open(os.path.join(AQUI, 'campos_tonos.txt'), encoding='utf-8')]; C = np.zeros((128, 3), 'f4')
    for e in R[1][2:].split(';'): C[ord(e[0])] = [int(v) for v in e[2:].split()]
    Z = np.array([[ord(k) for k in r] for r in R[2:]]); m = C[34:128]; h, w = Z.shape
    I = Image.new('L', (w * 5, h * 5)); D = ImageDraw.Draw(I); [D.polygon([(a - d.MARCO[0], d.MARCO[3] - x) for a, x in P], fill=1) for P, *_ in d.LABRADOS]
    la = np.asarray(I, 'f4').reshape(h, 5, w, 5).mean((1, 3)); T = C[Z]; hay = Z != ord('.')
    q = T[hay & (la > .9)]; m = q.mean(0); u = np.maximum(T.mean(2, keepdims=True), 1); tie = (m.mean() + (u - m.mean()) * .95) * (T / u + (m / m.mean() - T / u) * np.where(T[..., 1:2] > T[..., :1] * .88, 0, .3))           # la tierra, con las vetas algo menos rojas, como en suelo.py; lo que verdea se queda
    S = []
    for V, b in ((tie, hay & (la > .9)), (T, hay & (la < .1))): i, j = edt(~b, return_distances=False, return_indices=True); S.append(V[i, j])
    return S


def pieza(q, crudo=False):
    a0, x0, L, Hm, u0, y0 = q; g = np.random.default_rng(300 + int(u0 + y0)); h, w = round(Hm * K), round(L * K)
    a = a0 + (np.arange(w, dtype='f4') + .5) / K; x = x0 - (np.arange(h, dtype='f4') + .5) / K; a, x = np.meshgrid(a, x)
    F = lambda m, n, p=.62: (lambda z: (z - z.mean()) / z.std())(sum(p ** i * s.ruido(g, h, w, max(m / 2 ** i * K, 1.01)) for i in range(n)))
    md, fi, pz, gr = F(18, 5, .7), F(5, 3, .8), s.ruido(g, h, w, 1.2), F(2.6, 2, .9); TT = leer()
    def tono(c, A, X): return np.stack([map_coordinates(TT[c][..., k], [(d.MARCO[3] - X) / 5 - .5, (A - d.MARCO[0]) / 5 - .5], order=1, mode='nearest') for k in range(3)], -1).astype('f4')
    im = tono(1, a + 2.6 * fi + 1.6 * gr, x + 2.6 * F(5, 3, .8) + 1.6 * F(2.6, 2, .9)); lab = np.zeros((h, w), 'f4'); br = im.mean(2)
    osc = np.clip((150 - gf(br, 3)) / 70, 0, 1)                    # donde hay matorral, el suelo es a manchones; donde hay pasto, fino
    im *= (1 + .04 * fi + (.04 + .05 * osc) * pz + (.02 + .1 * osc) * gr + .02 * md)[..., None]
    def mezcla(col, k): nonlocal im; im += (np.array(col, 'f4') * (1 + .04 * md + .05 * fi)[..., None] - im) * np.clip(k, 0, 1)[..., None]
    R = np.pad(g.standard_normal((256, 256)).astype('f4'), (0, 8), mode='wrap')
    for P, an, sur in parcelas():                                      # lo trabajado: el tono se rompe a lo largo del surco, con pasadas de apero de varios anchos
        if max(p[0] for p in P) < a0 or min(p[0] for p in P) > a0 + L: continue
        k0 = raster([P], a0, x0, h, w, 2); k = np.clip((gf(k0, 1.2) + .05 * fi - .45) * 6, 0, 1); lab = np.maximum(lab, k); y, z = np.nonzero(k > 0); c, se = math.cos(math.radians(an)), math.sin(math.radians(an))
        A, X = a[y, z], x[y, z]; S, V = A * c + X * se, X * c - A * se; ru = lambda m, al: map_coordinates(R, [(V / m) % 256, (S / m / al) % 256], order=1)
        V2 = V + .5 * ru(40, 2); l1, l2, l3 = ru(9, 22), ru(3.2, 40), ru(1.1, 45); f = 1 + .03 * l1 + .052 * l2 + .05 * l3 + .022 * np.cos(2 * np.pi * V2 / 5.2) + .035 * pz[y, z] + .015 * fi[y, z]
        n = np.floor(V2 / 15.6); r = V2 - 15.6 * (n + .5) + 2 * np.sin(n * 7.1); f += (np.where(np.sin(n * 12.9) > -.2, .1, -.09) * (np.exp(-((r - 1) / .33) ** 2) + np.exp(-((r + 1) / .33) ** 2)))        # rodadas del tractor, cada tres pasadas
        D, B = 2.2 * ru(3, 7) + 1.2 * fi[y, z], 1.6 * fi[y, z] + .6 * gr[y, z]; t = sum(p * tono(0, A + (D + o) * c - B * se, X + (D + o) * se + B * c) for o, p in ((-11, .12), (-5.5, .22), (0, .32), (5.5, .22), (11, .12)))      # las manchas mueren suaves a lo largo del surco, sin picos
        de = edt(np.pad(k0 > .5, 1, constant_values=True))[1:-1, 1:-1][y, z] / K; b = np.clip((13 - de) / 4, 0, 1)                                    # cabeceras: las ultimas pasadas siguen la linde
        f += b * (.05 * np.cos(2 * np.pi * (de + .4 * fi[y, z]) / 2.7) - .4 * (f - 1)); f = 1 + (f - 1) * sur; im[y, z] += (t * f[:, None] - im[y, z]) * k[y, z][:, None]
    def motas(n, dens, r0, r1, cols, op):                         # matas una a una, con su sombra
        nonlocal im
        pu, pv, z = g.random(n) * w, g.random(n) * h, g.random((n, 4)); ok = dens[pv.astype(int), pu.astype(int)] > z[:, 0]; pu, pv, z = pu[ok], pv[ok], z[ok]; r = (r0 + (r1 - r0) * z[:, 1] ** 2.4) * K; E = 3
        for col in (None, *cols):
            I = Image.new('L', (w * E, h * E)); D = ImageDraw.Draw(I)
            for A, B, e, o, t in zip(pu, pv, r, z[:, 2], z[:, 3] * len(cols)):
                if col is None: D.ellipse(((A - e * .7) * E, (B - e * 1.25) * E, (A + e * 1.2) * E, (B + e * .6) * E), fill=int(150 + 60 * o))
                elif cols[int(t)] is col: D.ellipse(((A - e) * E, (B - e * .85) * E, (A + e) * E, (B + e * .85) * E), fill=int(140 + 115 * o))
            k = np.asarray(I.resize((w, h), Image.BOX), 'f4') / 255 * (op * .45 if col is None else op); im += (np.array(col or (52, 42, 34), 'f4') - im) * k[..., None]
    for P, an, o in d.VERDES:                                     # lo que verdea, a vetas en el sentido del surco
        k = raster([P], a0, x0, h, w)
        if k.max() == 0: continue
        c, se = math.cos(math.radians(an)), math.sin(math.radians(an)); V, S = x * c - a * se, a * c + x * se; ru = lambda m, al: map_coordinates(R, [(V / m) % 256, (S / m / al) % 256], order=1); mezcla((82, 82, 58), gf(k, 6) * np.clip(.42 + .4 * ru(1.4, 14) + .3 * ru(5, 5) + .15 * gr, 0, .85) * o)
    bo = raster(d.BOSQUE, a0, x0, h, w); mezcla((112, 95, 70), gf(bo, 9) * np.clip(.42 + .25 * fi + .15 * gr + .12 * md, 0, .65)); mezcla((78, 70, 48), gf(bo, 5) * np.clip(.3 * F(5, 3) - .05, 0, .4))                               # suelo del bosquete, para que no se lea como una mancha mientras no tenga arboles
    li = np.clip(1 - np.abs(gf(lab, 2.5) - .5) * 2.6, 0, 1); se = raster([(3.6, p) for p in d.SETOS], a0, x0, h, w); mezcla((112, 90, 70), li * np.clip(.3 + .45 * fi + .4 * pz, 0, 1) * .45); mezcla((92, 74, 57), gf(se, 1.2) * np.clip(.55 + .5 * fi + .3 * gr, 0, 1) * .8)
    ra = np.clip((gf(raster(d.RASTROJO, a0, x0, h, w), 1.5) * (1 + .15 * fi) - .4) * 4, 0, 1); mezcla((160, 132, 100), ra * np.clip(.55 + .4 * gr + .2 * pz, 0, 1)); mezcla((112, 84, 58), ra * np.clip(.9 * F(2, 2) - .55, 0, 1))
    osc *= 1 - lab; m = round(L * Hm / 29)
    motas(m * 2, np.clip(osc * .5 + se * .6 + li * .1, 0, 1), .45, 1.7, [(66, 54, 42), (80, 62, 50), (74, 72, 48)], .55); motas(m * 4, np.clip((1 - lab) * (.05 + .55 * osc), 0, 1), .25, .8, [(92, 72, 58), (78, 62, 48), (156, 134, 106), (142, 118, 94)], .42)
    motas(m // 30, np.clip(1 - osc - lab, 0, 1) * .5, .5, 1.5, [(92, 76, 56), (84, 74, 50)], .6)                                                        # y en el pasto, alguna suelta
    # planta solar: explanada de tierra clara con su camino alrededor y en medio, y la sombra de las filas, muy suave
    so = raster([d.SOLAR], a0, x0, h, w)
    if so.max() > 0:
        (a1, x1), (a2, x2) = d.SOLAR[0], d.SOLAR[1]; q = math.atan2(x2 - x1, a2 - a1); t = (x - x1) * math.cos(q) - (a - a1) * math.sin(q); mezcla((158, 136, 110), np.clip((gf(so, 1) - .4) * 5, 0, 1)); im *= (1 - so * (.05 * np.cos(2 * np.pi * t / 9.2) + .03 * pz))[..., None]
        ca = raster([(6, d.SOLAR + d.SOLAR[:1]), (7, d.SOLAR_CAMINO)], a0, x0, h, w); mezcla((186, 166, 138), gf(ca, .7) * np.clip(.85 + .1 * fi, 0, 1))
    for P in d.RODADAS: B = LineString(s.suave(P)); mezcla((178, 154, 124), gf(raster([(.7, list(B.offset_curve(v).coords)) for v in (-1, 1)], a0, x0, h, w), .5) * np.clip(.4 + .3 * fi, 0, .7))
    sm = np.zeros((h, w), 'f4')
    for an, dos, P, fu in d.SENDAS:                               # caminos: tierra pisada con sus dos rodadas claras, el centro con hierba y los bordes comidos
        P = s.suave(P); k = raster([(an, P)], a0, x0, h, w)
        if k.max() == 0: continue
        k = np.clip((gf(k, .9) + .1 * fi + .07 * gr - .35) * 2.6, 0, 1); sm = np.maximum(sm, k * fu)
        o = raster([(an + 6, P)], a0, x0, h, w); mezcla((116, 95, 72), gf(o, 1.5) * (1 - k) * np.clip(.1 + .4 * fi + .3 * gr, 0, .6)); mezcla((180, 155, 124), k * fu * (.6 if dos else .85))                              # cunetas con hierba seca
        if dos:
            B = LineString(P); mezcla((136, 114, 86), gf(raster([(an * .25, P)], a0, x0, h, w), .5) * np.clip(.6 + .45 * fi + .2 * gr, 0, 1) * .7 * fu ** .5)
            for v in (-1, 1): mezcla((198, 175, 143), gf(raster([(.9, list(B.offset_curve(v * an * .29).coords))], a0, x0, h, w), .5) * np.clip(.6 + .35 * fi + .15 * gr, 0, 1) * min(1, fu * 1.1))
    if crudo: return im
    val = lambda c: (np.maximum(im, 1) * s.LUZ * s.TOQUE[c] / s.NEUTRO[c]) ** (1 / s.POT[c]); k = np.clip(np.maximum(lab, np.maximum(raster([(an, s.suave(P)) for an, _, P, _ in d.SENDAS], a0, x0, h, w), so)), 0, 1)[..., None]      # cada superficie, segun la malla que la lleva
    return val('Maleza') * (1 - k) + val('Senda') * k


def mapa(out):
    from concurrent.futures import ProcessPoolExecutor
    m = np.ones((N, N, 3), 'f4')
    with ProcessPoolExecutor(3) as ex:
        for (a0, x0, L, H, u, y), q in zip(PIEZA, ex.map(pieza, PIEZA)): i, j = round(y * K), round(u * K); q = q[:N - i, :N - j]; m[i:i + q.shape[0], j:j + q.shape[1]] = q
    m = np.clip(m * 127.5, 0, 255); Image.fromarray((m + .5).astype('uint8')).save(out + '/blender/textures/LETO_SO_Campos_Detalle_ALBD.png', compress_level=6); print('mapa', m.reshape(-1, 3).mean(0).round(), 'saturado %.2f %%' % ((m > 254).mean() * 100))


SITIO = {'CTierra': ('DIRT', 'LETO_SO_Tierra'), 'CHierba': ('GRASS', 'LETO_Naves_Hierba'), 'CSenda': ('DIRT', 'LETO_SO_Tierra'), 'CSolar': ('GRAVEL', 'LETO_SO_Tierra')}


def zonas(libre):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union as U
    so = Polygon(d.SOLAR).buffer(3); se = U([LineString(s.suave(P)).buffer(an / 2, cap_style='flat') for an, _, P, _ in d.SENDAS]).simplify(.1).difference(so); la = U([Polygon(p).buffer(0) for p, *_ in parcelas()]).difference(U([so, se]))
    ma = libre.difference(U([so, se, la])); return {k: v.buffer(b).intersection(libre) for k, v, b in (('CTierra', la, .05), ('CHierba', ma, 0), ('CSenda', se, .05), ('CSolar', so, .05))}


def mallas(out):
    import bpy
    from shapely import constrained_delaunay_triangles, wkt
    from shapely.geometry import box
    from shapely.geometry.polygon import orient
    libre = wkt.loads(open(os.path.join(AQUI, 'campos_borde.wkt')).read()); bpy.ops.wm.read_factory_settings(use_empty=True); L = []; m2 = {}; tr = 0; cajas = [box(a, x - H, a + La, x) for a, x, La, H, *_ in PIEZA]
    for nom, G in zonas(libre).items():
        tipo, tex = SITIO[nom]; mat = bpy.data.materials.get(tex) or bpy.data.materials.new(tex); B = BALDOSA[nom]; mat['detalle'] = 'LETO_SO_Campos_Detalle'; mat['detalle_uv'] = B / T; n = 0
        for ip, (a0, x0, La, Hm, u0, y0) in enumerate(PIEZA):
            na, nx = math.ceil(La / 224), math.ceil(Hm / 147)
            Gp = G
            for b in cajas[:ip]: Gp = Gp.difference(b)          # donde dos trozos se pisan, manda el primero
            for i in range(na):
                for j in range(nx):
                    q = Gp.intersection(box(a0 + i * La / na, x0 - (j + 1) * Hm / nx, a0 + (i + 1) * La / na, x0 - j * Hm / nx)); q = [p for p in getattr(q, 'geoms', [q]) if p.geom_type == 'Polygon' and p.area > .05]
                    if sum(p.area for p in q) < 3: continue
                    ve, fa = {}, []; ix = lambda k: ve.setdefault((round(k[0], 4), round(k[1], 4)), len(ve))
                    for p in q:
                        for t in constrained_delaunay_triangles(p).geoms:
                            if 2 * t.area / t.length > .002: f = [ix(k) for k in list(orient(t).exterior.coords)[:3]]; fa.append(f) if len(set(f)) == 3 else None
                    P = list(ve); A = np.array(P); ca, cx = (A.min(0) + A.max(0)) / 2; assert np.ptp(A[:, 0]) <= 226 and np.ptp(A[:, 1]) <= 148; n += 1; tr += len(fa); m2[nom] = m2.get(nom, 0) + sum(p.area for p in q)
                    me = bpy.data.meshes.new('m'); me.from_pydata([(u - ca, v - cx, 0) for u, v in P], [], fa); me.materials.append(mat); l = me.uv_layers.new(name='UVMap'); assert all(f.normal.z > .9 for f in me.polygons)
                    for k in me.loops: u, v = P[k.vertex_index]; l.data[k.index].uv = ((u0 + u - a0) / B, 1 - (y0 + x0 - v) / B)
                    k = f'{nom}_{n}'; o = bpy.data.objects.new(f'LETO_SO_{k}_LOD00', me); bpy.context.scene.collection.objects.link(o); L.append((k, ca, cx, tipo))
    bpy.ops.wm.save_as_mainfile(filepath=out + '/blender/leto_suroeste_campos.blend', compress=True); exp = compile(open(out + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
    for k, *_ in L: sys.argv = ['x', '--', out, f'LETO_SO_{k}', '0']; exec(exp, {'__name__': '__main__'})
    with open(out + '/reference/tools/suroeste_campos.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('# malla|a|x del centro, en metros de runway.py|tipo de suelo que se le dice al simulador. Lo escribe blender/leto_suroeste/campos.py\n'); [f.write(f'{k}|{ca:.3f}|{cx:.3f}|{t}\n') for k, ca, cx, t in L]
    print('mallas', len(L), 'triangulos', tr, 'm2', {k: round(v) for k, v in m2.items()})


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); que = sys.argv[2] if len(sys.argv) > 2 else 'todo'
    for k, f in (('mapa', mapa), ('mallas', mallas)):
        if que in (k, 'todo'): f(out)
