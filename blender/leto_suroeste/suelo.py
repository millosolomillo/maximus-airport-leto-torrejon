"""Suelo del suroeste: LETO_SO_Labrado_1.. (tierra arada), LETO_SO_Maleza_1.. (hierba seca y matas), LETO_SO_Senda_1.. (caminos y motas) y LETO_SO_Losa_1.., mallas proyectadas; y sus texturas.
python suelo.py REPO [mapa|labrado|mallas]     (necesita shapely). Escribe tambien reference/tools/suroeste_suelo.txt, con el centro de cada trozo.
El color sale de LETO_SO_Suelo_Detalle, pintado por codigo: tono de cada celda de 5 m (suelo_tonos.txt) con los bordes rotos, surcos, matas una a una, rodadas y corros. Multiplica a la textura de cada superficie (128 = igual)."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf, map_coordinates
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import suelo_datos as d
T, N = 1008.0, 4096; K = N / T; BALDOSA = {'Labrado': 8.0, 'Maleza': 6.0, 'Senda': 4.0, 'Losa': 12.0}
# franjas del mapa: a y x de arriba a la izquierda, largo, alto y fila del mapa, en metros. Entre franjas que se tocan, las filas van a multiplos de 24, la vuelta comun de las baldosas
FRANJA = [(-3720, -27, 1008, 273, 0), (-2712, -27, 1008, 273, 288), (-3720, -328, 1008, 95, 576), (-2712, -328, 960, 132, 672), (-3720, 106, 1008, 80, 816), (-2712, 106, 1008, 80, 912)]
TONOS = [np.array([(112, 79, 63), (125, 88, 66), (122, 92, 76), (131, 96, 73), (135, 101, 78), (139, 106, 82), (142, 111, 86), (147, 116, 90), (151, 122, 96), (156, 129, 103), (164, 138, 112), (172, 146, 121), (182, 156, 131), (193, 174, 148)], 'f4'), np.array([(72, 52, 46), (84, 64, 54), (95, 74, 62), (104, 83, 70), (118, 85, 65), (113, 91, 77), (120, 98, 83), (131, 100, 79), (128, 107, 89), (136, 113, 93), (140, 120, 100), (147, 126, 106), (155, 133, 110), (154, 136, 121), (166, 141, 116), (147, 138, 138), (172, 149, 125), (182, 158, 133), (190, 168, 141), (201, 181, 157)], 'f4')]                       # tierra arada; y maleza, sendas y motas
q = TONOS[0]; m = q.mean(0); u = q.mean(1, keepdims=True); TONOS[0] = (m.mean() + (u - m.mean()) * .88) * (q / u + (m / m.mean() - q / u) * .45)      # las vetas de lo arado, menos rojas y con menos contraste: en el simulador salian mas marcadas que en la imagen
# de la imagen al simulador: la calle de rodaje es (171, 155, 139) en la imagen y (218, 203, 196) alli; el azul se sube menos, a proposito, para no enfriar la tierra
# TOQUE sale de comparar dos capturas desde el aire con la imagen, celda a celda: el azul salia un 13 % alto y dejaba la tierra rosada y la maleza morada
LUZ = np.array((1.28, 1.26, 1.25)); TOQUE = {'Labrado': (.96, .99, .905), 'Maleza': (.985, 1., .89), 'Senda': (.985, 1., .93), 'Losa': (1., 1., .95)}; NEUTRO = {'Maleza': (166., 143, 92), 'Losa': (165., 150, 131), 'Labrado': (178., 136, 100), 'Senda': (178., 136, 100)}; POT = {'Maleza': 1.1, 'Losa': .88, 'Labrado': .95, 'Senda': .95}


def suave(P):                                                    # redondea las esquinas de una senda
    for _ in range(3): P = [P[0]] + [((1 - t) * p[0] + t * q[0], (1 - t) * p[1] + t * q[1]) for p, q in zip(P, P[1:]) for t in (.25, .75)] + [P[-1]]
    return P


def ruido(g, h, w, m, al=1.):                                   # ruido suave de tamano m (en pixeles), estirado al veces a lo largo de la pista
    q = Image.fromarray(g.standard_normal((int(h / m) + 5, int(w / m / al) + 5)).astype('f4')).transform((w, h), Image.AFFINE, (1 / m / al, 0, 1, 0, 1 / m, 1), Image.BICUBIC); q = np.asarray(q); return (q - q.mean()) / q.std()


def raster(formas, a0, x0, h, w, E=2):                          # poligonos o lineas (ancho, puntos) a mascara suave
    I = Image.new('L', (w * E, h * E)); D = ImageDraw.Draw(I); q = lambda P: [((a - a0) * K * E, (x0 - x) * K * E) for a, x in P]
    for f in formas: D.line(q(f[1]), fill=255, width=max(1, round(f[0] * K * E)), joint='curve') if isinstance(f, tuple) and not isinstance(f[1], (int, float)) else D.polygon(q(f), fill=255)
    return np.asarray(I.resize((w, h), Image.BOX), 'f4') / 255


def franja(q):
    a0, x0, L, Hm, y = q; g = np.random.default_rng(100 + int(y)); h, w = round(Hm * K), round(L * K); R = lambda m, al=1.: ruido(g, h, w, m * K, al)
    F = lambda m, n, p=.62, al=1.: (lambda s: (s - s.mean()) / s.std())(sum(p ** i * R(m / 2 ** i, al) for i in range(n)))
    md, fi, pz = F(16, 5, .7), F(4, 4, .8), F(.9, 2, .9); lar = F(5, 4, .75, 9)
    a = a0 + (np.arange(w, dtype='f4') + .5) / K; x = x0 - (np.arange(h, dtype='f4') + .5) / K; a, x = np.meshgrid(a, x)
    lab = raster(d.LABRADO + [d.ISLA], a0, x0, h, w); mota = raster(d.MOTAS, a0, x0, h, w); lab_ = np.clip((gf(lab, 1.2) + .1 * fi - .45) * 6, 0, 1)
    # el tono: celdas de 5 m con los bordes rotos; en lo arado se rompen a lo largo del surco
    Z = [r.strip() for r in open(os.path.join(AQUI, 'suelo_tonos.txt'), encoding='utf-8') if r[0] != '#']; Z = np.array([[ord(k) for k in r] for r in Z])
    from scipy.ndimage import distance_transform_edt as edt
    def tono(c, base, du, dv):
        i, j = edt(~((Z >= base) & (Z < base + 26)), return_distances=False, return_indices=True); C = TONOS[c][Z[i, j] - base]
        return np.dstack([map_coordinates(C[..., k], [(d.MARCO[3] - x) / 5 - .5 + dv, (a - d.MARCO[0]) / 5 - .5 + du], order=1, mode='nearest') for k in range(3)]).astype('f4')
    im = tono(1, 65, .3 * fi + .25 * pz, .3 * F(4, 4, .8) + .25 * pz); im += (tono(0, 97, .55 * lar + .3 * fi, .12 * fi) - im) * lab_[..., None]
    def mezcla(col, k): nonlocal im; im += (np.array(col, 'f4') * (1 + .05 * md + .06 * fi)[..., None] - im) * np.clip(k, 0, 1)[..., None]
    # surcos: cada pasada del apero (2,6 m) y rayas finas dentro, un poco torcidas
    f = x + .25 * lar + .1 * fi; pas = np.cos(2 * np.pi * f / 2.6) * .6 + np.cos(2 * np.pi * f / .87) * .4; im *= (1 + lab_ * (.028 * pas + .035 * lar + .03 * pz + .03 * fi))[..., None]
    mal = np.clip(1 - lab_ - mota, 0, 1); im *= (1 + mal * (.05 * fi + .11 * pz + .02 * md) + mota * (.03 * fi + .03 * pz))[..., None]
    # la linde: matas oscuras justo donde acaba lo arado
    li = np.clip(1 - np.abs(gf(lab, 3) - .5) * 2.4, 0, 1); mezcla((74, 58, 50), li * np.clip(.5 + .45 * fi + .4 * pz, 0, 1) * .75)
    for A, X, ra, rx in d.CORROS:
        if a0 - 9 < A < a0 + L + 9 and x0 - Hm < X < x0: k = np.exp(-(np.abs((a - A) / ra) ** 1.3 + np.abs((x - X) / rx) ** 1.6) + .25 * fi + .2 * pz); mezcla((186, 160, 122), np.clip(k * 1.7 - .3, 0, .8)); mezcla((92, 78, 52), np.clip(k * 2.4 - 1.05 + .3 * pz, 0, .9))
    for A, X, ra, rx in d.CALVAS:
        if a0 - 15 < A < a0 + L + 15 and x0 - Hm < X < x0: mezcla((196, 172, 138), np.clip(np.exp(-(((a - A) / ra) ** 2 + ((x - X) / rx) ** 2) ** 1.3 + .2 * fi) * 1.1 - .2, 0, .75))
    def motas(n, dens, r0, r1, cols, op):                       # matas una a una, con su pie en sombra
        nonlocal im
        pu, pv, z = g.random(n) * w, g.random(n) * h, g.random((n, 4)); s = dens[pv.astype(int), pu.astype(int)] > z[:, 0]; pu, pv, z = pu[s], pv[s], z[s]; r = (r0 + (r1 - r0) * z[:, 1] ** 2.4) * K; E = 2
        for col in (None, *cols):
            I = Image.new('L', (w * E, h * E)); D = ImageDraw.Draw(I); c = z[:, 3] * len(cols)
            for A, B, e, o, t in zip(pu, pv, r, z[:, 2], c):
                if col is None: D.ellipse(((A - e * .7) * E, (B - e * 1.25) * E, (A + e * 1.2) * E, (B + e * .6) * E), fill=int(150 + 60 * o))
                elif cols[int(t)] is col: D.ellipse(((A - e) * E, (B - e * .85) * E, (A + e) * E, (B + e * .85) * E), fill=int(140 + 115 * o))
            k = np.asarray(I.resize((w, h), Image.BOX), 'f4') / 255 * (op * .45 if col is None else op); im += (np.array(col or (52, 42, 34), 'f4') * (1 + .12 * pz)[..., None] - im) * k[..., None]
    m = w * h // 100; osc = np.clip((150 - gf(im.mean(2), 6)) / 60, 0, 1); espeso = mal * np.clip(.1 + .55 * osc + .18 * md, 0, 1)
    motas(m * 2, espeso * .6, .25, 1.1, [(72, 52, 48), (86, 64, 54), (78, 72, 52)], .5); motas(m * 8, espeso, .1, .34, [(98, 72, 66), (84, 66, 54), (146, 124, 100)], .42); motas(m, li * .7, .3, 1.0, [(70, 60, 42), (84, 62, 48)], .6)
    motas(m // 3, lab_ * .05, .15, .4, [(180, 154, 118), (96, 72, 54)], .5)                                            # terrones y piedras sueltas
    from shapely.geometry import LineString                                                                         # sendas
    for an, dos, P in d.SENDAS:
        P = suave(P); k = raster([(an, P)], a0, x0, h, w)
        if k.max() == 0: continue
        k = np.clip((gf(k, 1.6) + .12 * fi + .06 * pz - .4) * 4, 0, 1); mezcla((184, 160, 126), k * (.72 + .12 * md))
        if dos: B = LineString(P); mezcla((112, 90, 64), np.clip(gf(raster([(an * .2, P)], a0, x0, h, w), 1) * (.7 + .4 * fi) * 1.1, 0, .6)); [mezcla((202, 180, 146), gf(raster([(.7, list(B.offset_curve(s * .95).coords))], a0, x0, h, w), .8) * .55) for s in (-1, 1)]
    if mota.max() > 0: im = monticulos(im, a, x, mota, a0, x0, h, w, g, md, fi, pz)
    lo = raster(d.LOSAS, a0, x0, h, w); mezcla((196, 182, 158), lo)
    # donde manda cada superficie, el mapa multiplica a su textura
    se = np.clip(raster([(an, suave(P)) for an, _, P in d.SENDAS], a0, x0, h, w) + mota, 0, 1); val = lambda s: (np.maximum(im, 1) * LUZ * TOQUE[s] / NEUTRO[s]) ** (1 / POT[s])
    o = val('Maleza') * (1 - lab)[..., None] + val('Labrado') * lab[..., None]; o = o * (1 - se)[..., None] + val('Senda') * se[..., None]; return o * (1 - lo)[..., None] + val('Losa') * lo[..., None]


def monticulos(im, a, x, mota, a0, x0, h, w, g, md, fi, pz):
    """Tierra de los monticulos: cima lisa con rodadas, arista, taludes con costuras y regueros hacia abajo, matas al pie. Colores leidos en la imagen, algo mas oscuros para que el simulador no los queme."""
    from scipy.ndimage import distance_transform_edt as edt; from scipy.spatial import cKDTree; from shapely.geometry import Polygon; from shapely import wkt
    pie, cima = raster(d.PIES, a0, x0, h, w) > .5, raster(d.CIMAS, a0, x0, h, w) > .5; talud = pie & ~cima
    fuera, alto = edt(~pie) / K, edt(cima) / K; q = np.nonzero(talud); fr = np.array((.96, .95, .94))
    im = im.copy(); pinta = lambda col, k: (np.array(col, 'f4') * fr * (1 + .02 * md + .025 * fi + .035 * pz)[..., None] - im) * np.clip(k, 0, 1)[..., None]
    im += pinta((190, 165, 135), np.clip((gf(mota, 1.5) + .08 * fi - .45) * 6, 0, 1) * np.clip(1.7 - fuera / 14, 0, 1))
    if len(q[0]):
        B = []; U = []; V = []; c0 = 0.
        for p in d.CIMAS:
            l = Polygon(p).exterior; n = int(l.length * 3); t = np.arange(n) / 3; c = np.array([l.interpolate(v).coords[0] for v in t]); B.append(c); U.append(t + c0); c0 += l.length + 50
        B, U = np.concatenate(B), np.concatenate(U); A, X = a[q], x[q]; dc, i = cKDTree(B).query(np.c_[A, X]); u = U[i]; df = (edt(pie) / K)[q]; s = df / (df + dc + 1e-3)                  # s: 0 en el pie, 1 en la arista; u: metros a lo largo de ella
        r = np.random.default_rng(77); lin = lambda m: (lambda z: np.interp(u + .35 * fi[q], np.arange(len(z)) * m, z))(r.standard_normal(int(c0 / m) + 3))
        co = np.cumsum(r.uniform(6, 17, int(c0 / 6))); j = np.searchsorted(co, u); pan = r.normal(0, .03, len(co) + 1)[j]; dj = np.minimum(np.abs(u + .15 * fi[q] - co[np.clip(j, 0, len(co) - 1)]), np.abs(u + .15 * fi[q] - co[np.clip(j - 1, 0, len(co) - 1)]))   # costuras cada 6 a 17 m, y cada pano de un tono
        f = 1 + pan + (.022 * lin(.8) + .02 * lin(2.4)) * np.sin(np.pi * np.clip(s, 0, 1)) ** .5 - .13 * np.exp(-(dj / .3) ** 2) * r.uniform(.2, 1, len(co) + 1)[j] - .12 * np.exp(-(dc / .55) ** 2) + .05 * np.exp(-((dc - 1.6) / .8) ** 2)
        f *= 1 + .014 * fi[q] + .025 * pz[q]; um = np.clip((X - B[i, 1]) / (dc + .5) * 2, 0, 1)                                                                                   # la cara que da al norte, mas parda
        im[q] = (np.array((200, 176, 145)) * (1 - um[:, None]) + np.array((172, 146, 116)) * um[:, None]) * fr * f[:, None]
    c = np.nonzero(cima); f = 1 + .05 * sum(np.exp(-((alto - v + .15 * fi) / .3) ** 2) for v in (2.4, 4.3, 7.5, 9.4)) + .03 * np.exp(-(alto / .7) ** 2) + .014 * md + .014 * fi + .022 * pz; im[c] = (np.array((190, 166, 138)) * fr * f[..., None])[c]
    n = np.clip(.75 + .5 * fi + .4 * pz, 0, 1); al = np.exp(-((fuera - 1.6) / 1.0) ** 2) * (~pie); im += pinta((92, 74, 56), al * n * np.where((x > -165) | (x < -405), .8, .22))                    # matas secas al pie, sobre todo por fuera
    L = wkt.loads(open(os.path.join(AQUI, 'suelo_borde.wkt')).read()); pl = edt(raster([list(p.exterior.coords) for p in getattr(L, 'geoms', [L]) if p.area > 50], a0, x0, h, w) > .5) / K; z = (a > -2815) & (a < -2440) & (x < -192) & (x > -300)      # y junto a la plataforma: hierba, un hilo de tierra clara y otra linea de hierba
    for v, e, col, o in ((.5, .5, (96, 86, 58), .75), (1.7, .5, (196, 176, 142), .7), (3., .5, (118, 102, 72), .45)): im += pinta(col, np.exp(-((pl - v) / e) ** 2) * z * o * np.clip(.8 + .35 * fi + .2 * pz, 0, 1))
    return im


def mapa(out):
    from concurrent.futures import ProcessPoolExecutor
    m = np.ones((N, N, 3), 'f4')
    with ProcessPoolExecutor(3) as ex:
        for (a0, x0, L, H, y), q in zip(FRANJA, ex.map(franja, FRANJA)): i = round(y * K); q = q[:N - i]; m[i:i + q.shape[0], :q.shape[1]] = q
    m = np.clip(m * 127.5, 0, 255); Image.fromarray((m + .5).astype('uint8')).save(out + '/blender/textures/LETO_SO_Suelo_Detalle_ALBD.png', compress_level=6); print('mapa', m.reshape(-1, 3).mean(0).round(), 'saturado %.2f %%' % ((m > 254).mean() * 100))


def labrado(out, nom='Labrado', n=2048, m=8.0, surco=1., paja=2600):
    """Tierra de cerca: surcos a lo largo, terrones, piedrecillas y paja. Sin manchas grandes, para que desde el aire no se vea la cuadricula de la baldosa."""
    g = np.random.default_rng(5 + n); k = n / m
    def R(t, al=1.):                                            # ruido que casa por los bordes
        b = np.fft.fft2(g.standard_normal((n, n))); fy, fx = np.fft.fftfreq(n)[:, None] * k, np.fft.fftfreq(n)[None] * k; r = np.hypot(fy * t, fx * t * al); q = np.fft.ifft2(b * r * np.exp(-(r * 1.2) ** 2)).real; return (q / q.std()).astype('f4')
    y = np.arange(n)[:, None] / k; on = .06 * R(1.2, 5) + .025 * R(.3, 3); su = np.cos(2 * np.pi * (y / .4 + on * 2.5)); su = np.sign(su) * np.abs(su) ** .8
    te = np.maximum(R(.12), 0) ** 1.4 + .6 * np.maximum(R(.05), 0) ** 1.4; fg = R(.018); gr = R(1.6, 3)
    H = .028 * surco * su * (1 + .25 * R(.8, 3)) + .016 * te + .0022 * fg; sombra = np.clip(.5 + H / .09, 0, 1)
    c = np.array((127., 100, 77)); im = c * (1 + .1 * (sombra - .5) * 2 + .06 * R(.1) + .045 * fg)[..., None]
    I = Image.new('L', (n * 2, n * 2)); D = ImageDraw.Draw(I)                                                          # paja del ano pasado, casi toda a lo largo
    for u, v, t, l in zip(g.random(paja) * n * 2, g.random(paja) * n * 2, g.normal(0, .5 if surco else 2, paja), g.uniform(.03, .12, paja) * k * 2):
        for du in (0, -2 * n, 2 * n):
            for dv in (0, -2 * n, 2 * n):
                if -60 < u + du < 2 * n + 60 and -60 < v + dv < 2 * n + 60: D.line((u + du, v + dv, u + du + l * math.cos(t), v + dv + l * math.sin(t)), fill=int(g.uniform(90, 200)), width=2)
    p = np.asarray(I.resize((n, n), Image.BOX), 'f4')[..., None] / 255; im += (np.array((186, 160, 118)) - im) * p; ped = np.clip(R(.045) - 2.35, 0, 1)[..., None] * 1.4; im += (np.array((168, 152, 130)) - im) * np.clip(ped, 0, .9); H = H + .006 * ped[..., 0]
    L = gf(im, (n * .06, n * .06, 0), mode='wrap'); im = np.clip(im * (c / L), 0, 255); im *= c / im.reshape(-1, 3).mean(0); gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * k / 2, (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * k / 2; s = .75; q = np.dstack([-gx * s, gy * s, np.ones_like(gx)]); q /= np.linalg.norm(q, axis=2, keepdims=True)
    ao = np.clip(.72 + .28 * np.clip(sombra * 1.6, 0, 1), 0, 1)
    for t, v in (('ALBD', im / 255), ('COMP', np.dstack([ao, np.clip(.93 + .03 * gr, .85, 1), 0 * ao])), ('NORM', q * .5 + .5)): Image.fromarray((np.clip(v, 0, 1) * 255 + .5).astype('uint8')).save(f'{out}/blender/textures/LETO_SO_{nom}_{t}.png', optimize=True)
    print(nom, 'color medio', im.reshape(-1, 3).mean(0).round())


SITIO = {'Labrado': ('DIRT', 'LETO_SO_Labrado'), 'Maleza': ('GRASS', 'LETO_Naves_Hierba'), 'Senda': ('DIRT', 'LETO_SO_Tierra'), 'Losa': ('CONCRETE', 'LETO_JP_Firme'), 'Negro': ('ASPHALT', 'LETO_JP_Asfalto')}


def zonas(libre):
    """Reparte lo que deja libre el pavimento del autor entre las cinco superficies."""
    from shapely.geometry import Polygon, LineString
    from shapely.ops import unary_union as U
    lo, ne = U([Polygon(p) for p in d.LOSAS]), U([Polygon(p) for p in d.NEGRO]); se = U([LineString(suave(P)).buffer(an / 2, cap_style='flat') for an, _, P in d.SENDAS] + [Polygon(p).buffer(0) for p in d.MOTAS]).difference(lo).difference(ne)
    la = U([Polygon(p).buffer(0) for p in d.LABRADO + [d.ISLA]]).difference(U([lo, ne, se])); ma = libre.difference(U([lo, ne, se, la])); return {k: v.buffer(b).intersection(libre) for k, v, b in (('Labrado', la, .05), ('Maleza', ma, 0), ('Senda', se, .05), ('Losa', lo, .05), ('Negro', ne, .05))}      # 5 cm de solape, para que no asome una raya entre dos


def mallas(out):
    import bpy
    from shapely import constrained_delaunay_triangles, wkt
    from shapely.geometry import box
    from shapely.geometry.polygon import orient
    libre = wkt.loads(open(os.path.join(AQUI, 'suelo_borde.wkt')).read()); Zs = zonas(libre)
    bpy.ops.wm.read_factory_settings(use_empty=True); L = []; m2 = {}; tr = 0
    for nom, G in Zs.items():
        tipo, tex = SITIO[nom]; mat = bpy.data.materials.get(tex) or bpy.data.materials.new(tex); B = BALDOSA.get(nom, 4.0)
        if nom != 'Negro': mat['detalle'] = 'LETO_SO_Suelo_Detalle'; mat['detalle_uv'] = B / T
        n = 0
        for a0, x0, La, Hm, y in FRANJA:
            na = math.ceil(La / 224)
            for i in range(na):
                for xa in ((x0 - Hm / 2, x0), (x0 - Hm, x0 - Hm / 2)) if Hm > 148 else ((x0 - Hm, x0),):
                    q = G.intersection(box(a0 + i * La / na, xa[0], a0 + (i + 1) * La / na, xa[1])); q = [p for p in getattr(q, 'geoms', [q]) if p.geom_type == 'Polygon' and p.area > .05]
                    if sum(p.area for p in q) < 3: continue
                    ve, fa = {}, []; ix = lambda k: ve.setdefault((round(k[0], 4), round(k[1], 4)), len(ve))
                    for p in q:
                        for t in constrained_delaunay_triangles(p).geoms:
                            if t.area > 1e-3: f = [ix(k) for k in list(orient(t).exterior.coords)[:3]]; fa.append(f) if len(set(f)) == 3 else None
                    P = list(ve); A = np.array(P); ca, cx = (A.min(0) + A.max(0)) / 2; assert np.ptp(A[:, 0]) <= 226 and np.ptp(A[:, 1]) <= 148; n += 1; tr += len(fa); m2[nom] = m2.get(nom, 0) + sum(p.area for p in q)
                    me = bpy.data.meshes.new('m'); me.from_pydata([(u - ca, v - cx, 0) for u, v in P], [], fa); me.materials.append(mat); l = me.uv_layers.new(name='UVMap'); assert all(f.normal.z > .9 for f in me.polygons)
                    for k in me.loops: u, v = P[k.vertex_index]; l.data[k.index].uv = ((u - a0) / B, 1 - (y + x0 - v) / B)
                    k = f'{nom}_{n}'; o = bpy.data.objects.new(f'LETO_SO_{k}_LOD00', me); bpy.context.scene.collection.objects.link(o); L.append((k, ca, cx, tipo))
    bpy.ops.wm.save_as_mainfile(filepath=out + '/blender/leto_suroeste_suelo.blend', compress=True); exp = compile(open(out + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
    for k, *_ in L: sys.argv = ['x', '--', out, f'LETO_SO_{k}', '0']; exec(exp, {'__name__': '__main__'})
    with open(out + '/reference/tools/suroeste_suelo.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('# malla|a|x del centro, en metros de runway.py|tipo de suelo que se le dice al simulador. Lo escribe blender/leto_suroeste/suelo.py\n'); [f.write(f'{k}|{ca:.3f}|{cx:.3f}|{t}\n') for k, ca, cx, t in L]
    print('mallas', len(L), 'triangulos', tr, 'm2', {k: round(v) for k, v in m2.items()})


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); que = sys.argv[2] if len(sys.argv) > 2 else 'todo'
    for k, f in (('mapa', mapa), ('labrado', lambda o: (labrado(o), labrado(o, 'Tierra', 1024, 4.0, 0., 160))), ('mallas', mallas)):
        if que in (k, 'todo'): f(out)
