"""Suelo de los campos exteriores del suroeste: LETO_SO_CTierra_1.. (labrado), LETO_SO_CHierba_1.. (matorral y hierba seca), LETO_SO_CSenda_1.. y LETO_SO_CSolar_1.., mallas proyectadas; y su mapa de color.
python campos.py REPO [mapa ["arado 0"]|junta|mallas]     (necesita shapely). Escribe tambien reference/tools/suroeste_campos.txt, con el centro de cada trozo.
Como suelo.py. Cada arado se dibuja en la direccion de su surco, con la misma tierra arada (LETO_SO_Labrado) y los mismos 4 pixeles por metro que los campos junto a la pista; el resto, a 2,7. Los trozos se encajan en los mapas LETO_SO_Campos1.. _Detalle.
El tono de cada celda de 5 m esta en campos_tonos.txt y campos_tonos_ne.txt."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf, map_coordinates, distance_transform_edt as edt
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import campos_datos as d, suelo as s
from shapely.geometry import LineString
N = 4096; KH, KA = 8 / 3, 4.0                                                          # pixeles por metro: hierba y caminos, y tierra arada
BALDOSA = {'CTierra': 8.0, 'CHierba': 6.0, 'CSenda': 4.0, 'CSolar': 4.0, 'CVial': 12.0, 'CLosa': 12.0}
CLASE = {'CTierra': 'Labrado', 'CHierba': 'Maleza', 'CSenda': 'Senda', 'CSolar': 'Senda', 'CVial': 'Losa', 'CLosa': 'Losa'}      # con que textura de suelo.py va cada una
# lienzos de lo que no es arado: a y x de arriba a la izquierda, largo, alto y calco. Todo en multiplos de 24, la vuelta comun de las baldosas
PIEZA = [(-3528, 1008, 1104, 912, 0), (-2424, 864, 528, 816, 0), (-1896, 792, 528, 768, 0), (-4584, 336, 1104, 768, 0), (-1368, 600, 960, 576, 1), (-408, 600, 936, 576, 1)]
CALCO = [('campos_tonos', d.MARCO), ('campos_tonos_ne', d.MARCO_NE)]


class Lienzo:
    """Un trozo de suelo visto desde arriba: s0 y v1 son su esquina, en metros, con el eje S girado an grados desde +a hacia +x."""
    def __init__(L, an, s0, v1, largo, alto, k, semilla):
        L.an, L.c, L.se, L.s0, L.v1, L.k = an, math.cos(math.radians(an)), math.sin(math.radians(an)), s0, v1, k; L.w, L.h = round(largo * k), round(alto * k); L.g = np.random.default_rng(semilla)
        L.S, L.V = np.meshgrid(s0 + (np.arange(L.w, dtype='f4') + .5) / k, v1 - (np.arange(L.h, dtype='f4') + .5) / k); L.a, L.x = (L.S, L.V) if an == 0 else (L.S * L.c - L.V * L.se, L.S * L.se + L.V * L.c)

    def px(L, P): return [((a * L.c + x * L.se - L.s0) * L.k, (L.v1 - x * L.c + a * L.se) * L.k) for a, x in P]

    def raster(L, formas, E=3):
        I = Image.new('L', (L.w * E, L.h * E)); D = ImageDraw.Draw(I)
        for f in formas:
            q = [(u * E, v * E) for u, v in L.px(f[1] if isinstance(f[0], (int, float)) else f)]; u, v = zip(*q)
            if max(u) < -99 or min(u) > L.w * E + 99 or max(v) < -99 or min(v) > L.h * E + 99: continue
            D.line(q, fill=255, width=max(1, round(f[0] * L.k * E)), joint='curve') if isinstance(f[0], (int, float)) else D.polygon(q, fill=255)
        return np.asarray(I.resize((L.w, L.h), Image.BOX) if E > 1 else I, 'f4') / 255

    def ruido(L, m, al=1.): return s.ruido(L.g, L.h, L.w, max(m * L.k, 1.01), al)

    def F(L, m, n, p=.62):
        z = sum(p ** i * L.ruido(m / 2 ** i) for i in range(n)); return (z - z.mean()) / z.std()

    def mezcla(L, col, q, tex): L.im += (np.array(col, 'f4') * tex[..., None] - L.im) * np.clip(q, 0, 1)[..., None]

    def val(L, c): return (np.maximum(L.im, 1) * s.LUZ * s.TOQUE[c] / s.NEUTRO[c]).astype('f4') ** (1 / s.POT[c])


def parcelas():
    """Los LABRADOS con las esquinas de fuera redondeadas: el tractor no apura las puntas. Donde dos se tocan, siguen juntas."""
    from shapely.geometry import Polygon; from shapely.ops import unary_union as U
    todo = U([Polygon(P).buffer(.8, join_style='mitre') for P, *_ in d.LABRADOS]); todo = todo.buffer(-10).buffer(10)
    for P, an, sur in d.LABRADOS:
        q = Polygon(P).buffer(0).intersection(todo); q = max(getattr(q, 'geoms', [q]), key=lambda v: v.area); yield [tuple(v) for v in q.simplify(.15).exterior.coords[:-1]], an, sur


def leer(n):
    """Color de cada celda de 5 m, y cuales son de tierra trabajada."""
    nom, MARCO = CALCO[n]; R = [r.rstrip('\n') for r in open(os.path.join(AQUI, nom + '.txt'), encoding='utf-8')]; C = np.zeros((128, 3), 'f4')
    for e in R[1][2:].split(';'): C[ord(e[0])] = [int(v) for v in e[2:].split()]
    Z = np.array([[ord(k) for k in r] for r in R[2:]]); m = C[34:128]; h, w = Z.shape
    I = Image.new('L', (w * 5, h * 5)); D = ImageDraw.Draw(I); [D.polygon([(a - MARCO[0], MARCO[3] - x) for a, x in P], fill=1) for P, *_ in d.LABRADOS]
    la = np.asarray(I, 'f4').reshape(h, 5, w, 5).mean((1, 3)); T = C[Z]; hay = Z != ord('.')
    q = T[hay & (la > .9)]; m = q.mean(0); u = np.maximum(T.mean(2, keepdims=True), 1); tie = (m.mean() + (u - m.mean()) * .95) * (T / u + (m / m.mean() - T / u) * np.clip((1.0 - T[..., 1:2] / np.maximum(T[..., :1], 1)) / .1, 0, 1) * np.clip(.3 + (T[..., 1:2] / np.maximum(T[..., :1], 1) - .8) * 3, .3, .6))           # la tierra, con las vetas algo menos rojas, como en suelo.py; lo que verdea se queda
    S = []
    for V, b in ((tie, hay & (la > .9)), (T, hay & (la < .1))): i, j = edt(~b, return_distances=False, return_indices=True); S.append(V[i, j])
    return S, MARCO


def tono(T, MARCO, a, x): return np.stack([map_coordinates(T[..., k], [(MARCO[3] - x) / 5 - .5, (a - MARCO[0]) / 5 - .5], order=1, mode='nearest', output='f4') for k in range(3)], -1)


def lindes(L, tx, fi, gr, pz):
    """Lo que cruza arado y hierba por igual: matas de las lindes, rodadas y caminos. Devuelve cuanto hay de camino."""
    se = L.raster([(3.6, p) for p in d.SETOS]); L.mezcla((92, 74, 57), gf(se, .5 * L.k) * np.clip(.55 + .5 * fi + .3 * gr, 0, 1) * .8, tx)
    for P in d.RODADAS: B = LineString(s.suave(P)); L.mezcla((178, 154, 124), gf(L.raster([(.7, list(B.offset_curve(v).coords)) for v in (-1, 1)]), .2 * L.k) * np.clip(.4 + .3 * fi, 0, .7), tx)
    for an, dos, P, fu in d.SENDAS:                               # tierra pisada con sus dos rodadas claras, el centro con hierba y los bordes comidos
        P = s.suave(P); k = L.raster([(an, P)])
        if k.max() == 0: continue
        k = np.clip((gf(k, .37 * L.k) + .1 * fi + .07 * gr - .35) * 2.6, 0, 1); o = L.raster([(an + 6, P)]); L.mezcla((116, 95, 72), gf(o, .6 * L.k) * (1 - k) * np.clip(.1 + .4 * fi + .3 * gr, 0, .6), tx); L.mezcla((180, 155, 124), k * fu * (.6 if dos else .85), tx)
        if dos:
            B = LineString(P); L.mezcla((136, 114, 86), gf(L.raster([(an * .25, P)]), .2 * L.k) * np.clip(.6 + .45 * fi + .2 * gr, 0, 1) * .7 * fu ** .5, tx)
            for v in (-1, 1): L.mezcla((198, 175, 143), gf(L.raster([(.9, list(B.offset_curve(v * an * .29).coords))]), .2 * L.k) * np.clip(.6 + .35 * fi + .15 * gr, 0, 1) * min(1, fu * 1.1), tx)
        else:
            B = LineString(P); [L.mezcla((204, 182, 150), gf(L.raster([(1.0, list(B.offset_curve(v * an * .2).coords))]), .3 * L.k) * np.clip(.45 + .35 * fi + .15 * gr, 0, 1) * .6 * fu, tx) for v in (-1, 1)]
    return se


def caja(P, an, m=24, orla=8):
    """Esquina y tamano, en multiplos de m, de lo que ocupa un contorno visto en la direccion an."""
    c, z = math.cos(math.radians(an)), math.sin(math.radians(an)); S, V = [a * c + x * z for a, x in P], [x * c - a * z for a, x in P]; s0, v1 = math.floor((min(S) - orla) / m) * m, math.ceil((max(V) + orla) / m) * m
    return s0, v1, math.ceil((max(S) + orla - s0) / m) * m, math.ceil((v1 - min(V) + orla) / m) * m


def arado(n, crudo=False):
    """Un labrado entero, dibujado en la direccion de sus surcos: pasadas del apero, rayas claras del tractor, vetas de tono y cabeceras; el tractor rodea las islas de maleza."""
    P, an, sur = list(parcelas())[n]; L = Lienzo(an, *caja(P, an), KA, 500 + n); R = L.ruido; fi, gr, pz = L.F(5, 3, .8), L.F(2.6, 2, .9), L.F(.9, 2, .9); tx = 1 + .05 * fi + .03 * pz
    k0 = Image.new('L', (L.w, L.h)); ImageDraw.Draw(k0).polygon(L.px(P), fill=1); k0 = np.asarray(k0) > 0; de = edt(np.pad(k0, 1, constant_values=False)[1:-1, 1:-1]).astype('f4') / KA
    V = L.V + .5 * R(38, 3) + .14 * R(6, 5) + .06 * R(1.5, 3); isla = np.zeros_like(V)                    # V: a que surco pertenece cada punto
    for a, x, ra, rx in d.ISLETAS:
        S0, V0 = a * L.c + x * L.se, x * L.c - a * L.se
        if an or not (L.s0 < S0 < L.s0 + L.w / KA and L.v1 - L.h / KA < V0 < L.v1): continue
        i0, i1, j0, j1 = [round(v) for v in ((L.v1 - V0 - 40) * KA, (L.v1 - V0 + 40) * KA, (S0 - L.s0 - 70) * KA, (S0 - L.s0 + 70) * KA)]; q = np.s_[max(i0, 0):max(i1, 0), max(j0, 0):max(j1, 0)]; u, v = L.S[q] - S0, L.V[q] - V0; r = np.hypot(u / ra, v / rx) + .16 * fi[q] + .1 * pz[q]
        V[q] -= np.sign(v) * rx * .9 * np.exp(-(u / (ra * 1.7)) ** 2) * np.exp(-np.abs(v) / (rx * 2.2)); isla[q] = np.maximum(isla[q], np.clip((1.25 - r) * 2, 0, 1))
    b = np.clip((13 - de) / 4, 0, 1); f = 1 + .032 * R(8, 9) + .036 * R(3, 14) + .03 * R(1, 14) + .02 * R(.6, 3) + .032 * pz + .01 * gr + .015 * fi
    pas = V / 5.2; pa = np.abs(pas - np.floor(pas) - .5) * 5.2; ya = np.clip(.7 + .35 * R(4, 14) + .2 * R(1, 5), 0, 1.4); f += .095 * np.exp(-(pa / .42) ** 2) * ya - .045 * np.exp(-((pa - 1.05) / .5) ** 2) * ya; del pas, pa      # cada pasada del apero: una raya clara y la tierra vuelta, mas oscura, al lado
    f += .024 * np.cos(2 * np.pi * V / 1.3) + .018 * np.cos(2 * np.pi * V / .65)
    m = np.floor(V / 15.6); r = V - 15.6 * (m + .5) + 2 * np.sin(m * 7.1); f += np.where(np.sin(m * 12.9) > -.2, .09, -.07) * (np.exp(-((r - 1) / .3) ** 2) + np.exp(-((r + 1) / .3) ** 2)) * np.clip(.7 + .4 * R(5, 14), 0, 1.3); del m, r, ya             # rodadas, cada tres pasadas
    dc = de + .45 * R(16) + .05 * gr; f += b * (.034 * np.cos(2 * np.pi * dc / 2.6) + .02 * np.cos(2 * np.pi * dc / 1.3) - .55 * (f - 1)); f = 1 + (f - 1) * sur             # cabeceras: las ultimas pasadas siguen la linde
    (T, _), MARCO = leer(int(P[0][0] > -1360)); z = np.s_[::4, ::4]; D, B = (2.2 * R(3, 7) + 1.2 * fi)[z], (1.6 * fi + .6 * gr)[z]; A, X = L.a[z], L.x[z]          # las manchas mueren suaves a lo largo del surco, sin picos
    t = sum(p * tono(T, MARCO, A + (D + o) * L.c - B * L.se, X + (D + o) * L.se + B * L.c) for o, p in ((-11, .12), (-5.5, .22), (0, .32), (5.5, .22), (11, .12))); L.im = np.stack([np.asarray(Image.fromarray(t[..., c]).resize((L.w, L.h), Image.BICUBIC)) for c in range(3)], -1) * f[..., None]; del t, f
    for Q, ang, o in d.VERDES:                                     # lo que verdea, a vetas en el sentido del surco
        k = L.raster([Q], 1)
        if k.max() > 0: L.mezcla((92, 90, 62), gf(k, 6 * KA / 2.4) * np.clip(.36 + .34 * R(1.4, 14) + .26 * R(5, 5) + .15 * gr, 0, .75) * o, tx)
    L.mezcla((112, 90, 70), np.clip(1 - np.abs(de - .8) / 1.6, 0, 1) * np.clip(.3 + .45 * fi + .4 * pz, 0, 1) * .4, tx); L.mezcla((118, 104, 72), isla * np.clip(.55 + .3 * pz + .2 * gr, 0, .9), tx); L.mezcla((84, 74, 50), np.clip(isla * 1.6 - .8 + .3 * pz, 0, .7), tx)
    lindes(L, tx, fi, gr, pz); return L.im if crudo else (L.val('Labrado'), L)


def hierba(n, crudo=False):
    """Lo que no es arado: matorral, pasto, caminos, calles de servicio y explanadas."""
    a0, x0, La, Hm, cal = PIEZA[n]; L = Lienzo(0, a0, x0, La, Hm, KH, 300 + n); g, w, h, K, a, x = L.g, L.w, L.h, KH, L.a, L.x; F = L.F; md, fi, pz, gr = F(18, 5, .7), F(5, 3, .8), L.ruido(.5), F(2.6, 2, .9); tx = 1 + .04 * md + .05 * fi
    (_, T), MARCO = leer(cal); L.im = im = tono(T, MARCO, a + 2.6 * fi + 1.6 * gr, x + 2.6 * F(5, 3, .8) + 1.6 * F(2.6, 2, .9)); lab = gf(L.raster([P for P, *_ in parcelas()], 2), 1); br = im.mean(2)
    osc = np.clip((150 - gf(br, 3)) / 70, 0, 1)                    # donde hay matorral, el suelo es a manchones; donde hay pasto, fino
    im *= (1 + .04 * fi + (.04 + .05 * osc) * pz + (.02 + .1 * osc) * gr + .02 * md)[..., None]
    def motas(n, dens, r0, r1, cols, op):                         # matas una a una, con su sombra
        pu, pv, z = g.random(n) * w, g.random(n) * h, g.random((n, 4)); ok = dens[pv.astype(int), pu.astype(int)] > z[:, 0]; pu, pv, z = pu[ok], pv[ok], z[ok]; r = (r0 + (r1 - r0) * z[:, 1] ** 2.4) * K; E = 3
        for col in (None, *cols):
            I = Image.new('L', (w * E, h * E)); D = ImageDraw.Draw(I)
            for A, B, e, o, t in zip(pu, pv, r, z[:, 2], z[:, 3] * len(cols)):
                if col is None: D.ellipse(((A - e * .7) * E, (B - e * 1.25) * E, (A + e * 1.2) * E, (B + e * .6) * E), fill=int(150 + 60 * o))
                elif cols[int(t)] is col: D.ellipse(((A - e) * E, (B - e * .85) * E, (A + e) * E, (B + e * .85) * E), fill=int(140 + 115 * o))
            k = np.asarray(I.resize((w, h), Image.BOX), 'f4') / 255 * (op * .45 if col is None else op); L.im += (np.array(col or (52, 42, 34), 'f4') - L.im) * k[..., None]
    M = lambda col, q: L.mezcla(col, q, tx)
    bo = L.raster(d.BOSQUE); M((112, 95, 70), gf(bo, 9) * np.clip(.42 + .25 * fi + .15 * gr + .12 * md, 0, .65)); M((78, 70, 48), gf(bo, 5) * np.clip(.3 * F(5, 3) - .05, 0, .4))                               # suelo del bosquete
    M((112, 90, 70), np.clip(1 - np.abs(gf(lab, 2.5) - .5) * 2.6, 0, 1) * np.clip(.3 + .45 * fi + .4 * pz, 0, 1) * .45)
    ra = np.clip((gf(L.raster(d.RASTROJO), 1.5) * (1 + .15 * fi) - .4) * 4, 0, 1); M((160, 132, 100), ra * np.clip(.55 + .4 * gr + .2 * pz, 0, 1)); M((112, 84, 58), ra * np.clip(.9 * F(2, 2) - .55, 0, 1))
    osc *= 1 - np.clip(lab, 0, 1); m = round(La * Hm / 29); se = L.raster([(3.6, p) for p in d.SETOS])
    motas(m * 2, np.clip(osc * .5 + se * .6, 0, 1), .45, 1.7, [(66, 54, 42), (80, 62, 50), (74, 72, 48)], .55); motas(m * 4, np.clip((1 - lab) * (.05 + .55 * osc), 0, 1), .25, .8, [(92, 72, 58), (78, 62, 48), (156, 134, 106), (142, 118, 94)], .42)
    motas(m // 30, np.clip(1 - osc - lab, 0, 1) * .5, .5, 1.5, [(92, 76, 56), (84, 74, 50)], .6)                                                        # y en el pasto, alguna suelta
    # planta solar: explanada de tierra clara con su camino alrededor y en medio, y la sombra de las filas, muy suave
    so = L.raster([d.SOLAR])
    if so.max() > 0:
        (a1, x1), (a2, x2) = d.SOLAR[0], d.SOLAR[1]; q = math.atan2(x2 - x1, a2 - a1); t = (x - x1) * math.cos(q) - (a - a1) * math.sin(q); M((158, 136, 110), np.clip((gf(so, 1) - .4) * 5, 0, 1)); L.im *= (1 - so * (.05 * np.cos(2 * np.pi * t / 9.2) + .03 * pz))[..., None]
        ca = L.raster([(6, d.SOLAR + d.SOLAR[:1]), (7, d.SOLAR_CAMINO)]); M((186, 166, 138), gf(ca, .7) * np.clip(.85 + .1 * fi, 0, 1))
    A, X, ra, rx = d.ANILLO
    if a0 < A < a0 + La:                                           # anillo de tierra: circulo ocre, cuneta con hierba, y la pista de alrededor
        r = np.hypot((a - A) / ra, (x - X) / rx) * ra + .7 * gr; M((190, 168, 134), np.clip((gf(L.raster([anillo(), d.ANILLO_ENTRADA]), 1.4) + .12 * fi - .4) * 3.5, 0, 1) * np.clip(.86 + .1 * gr, 0, 1)); M((204, 184, 150), np.exp(-((r - 39.5) / 1.6) ** 2) * np.clip(.5 + .3 * fi, 0, .8))
        M((166, 140, 102), np.clip((ra - r) / 1.5, 0, 1) * np.clip(.9 + .1 * gr, 0, 1)); M((132, 98, 70), np.clip((ra * .55 - r) / 9, 0, 1) * np.clip(.35 + .35 * gr, 0, .7)); M((104, 92, 62), np.exp(-((r - ra - 1.6) / 1.5) ** 2) * np.clip(.65 + .35 * gr, 0, 1))
    lindes(L, tx, fi, gr, pz)
    vi = L.raster([(w_, s.suave(P)) for w_, P in d.VIALES])        # calles de servicio: firme viejo, con el borde comido, rodadas algo mas claras y juntas selladas
    if vi.max() > 0:
        o = L.raster([(w_ + 3, s.suave(P)) for w_, P in d.VIALES]); M((150, 128, 98), gf(o, 1.6) * np.clip(.45 + .4 * fi + .25 * gr, 0, .85)); M((174, 163, 145), np.clip(vi * 1.05, 0, 1)); L.im *= (1 + vi * (.02 * md + .025 * gr + .03 * pz))[..., None]
        for w_, P in d.VIALES: B = LineString(s.suave(P)); [M((188, 177, 158), gf(L.raster([(.9, list(B.offset_curve(v * w_ * .24).coords))]), 1) * .45) for v in (-1, 1)]; M((158, 145, 126), gf(L.raster([(.5, list(B.coords))]), .8) * .4)
    lo = L.raster(d.LOSAS); M((196, 184, 162), lo); L.im *= (1 + lo * .03 * pz)[..., None]
    if crudo: return L.im
    k = np.maximum(L.raster([(an, s.suave(P)) for an, _, P, _ in d.SENDAS]), np.maximum(so, L.raster([anillo(), d.ANILLO_ENTRADA])))[..., None]; f = np.maximum(vi, lo)[..., None]      # cada superficie, segun la malla que la lleva
    return (L.val('Maleza') * (1 - k) + L.val('Senda') * k) * (1 - f) + L.val('Losa') * f, L


def anillo():
    A, X, ra, rx = d.ANILLO; return [(A + (ra + 14) * math.cos(t), X + (rx + 13) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]


SITIO = {'CTierra': ('DIRT', 'LETO_SO_Labrado'), 'CHierba': ('GRASS', 'LETO_Naves_Hierba'), 'CSenda': ('DIRT', 'LETO_SO_Tierra'), 'CSolar': ('GRAVEL', 'LETO_SO_Tierra'), 'CVial': ('ASPHALT', 'LETO_JP_Firme'), 'CLosa': ('CONCRETE', 'LETO_JP_Firme')}


def zonas(libre):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union as U
    lo = U([Polygon(p) for p in d.LOSAS]); vi = U([LineString(s.suave(P)).buffer(an / 2, cap_style='flat') for an, P in d.VIALES]).simplify(.05).difference(lo); so = Polygon(d.SOLAR).buffer(3); fi = U([lo, vi])
    se = U([LineString(s.suave(P)).buffer(an / 2, cap_style='flat') for an, _, P, _ in d.SENDAS] + [Polygon(anillo()), Polygon(d.ANILLO_ENTRADA).buffer(0)]).simplify(.1).difference(U([so, fi])); la = U([Polygon(p).buffer(0) for p, *_ in parcelas()]).difference(U([so, se, fi]))
    ma = libre.difference(U([so, se, la, fi])); return {k: v.buffer(b).intersection(libre) for k, v, b in (('CTierra', la, .05), ('CHierba', ma, 0), ('CSenda', se, .05), ('CSolar', so, .05), ('CVial', vi, .05), ('CLosa', lo, .05))}


def celdas():
    """Reparte cada superficie en mallas de 226 x 148 m como mucho y da a cada una su hueco en los mapas de color. Lo arado, en la direccion de su surco."""
    from shapely import wkt
    from shapely.affinity import affine_transform as gira
    from shapely.geometry import Polygon, box
    libre = wkt.loads(open(os.path.join(AQUI, 'campos_borde.wkt')).read()); Z = zonas(libre); C = []
    def trozos(nom, G, an, lienzo, s0, v1, La, Hm, ce, m, k):
        c, z = math.cos(math.radians(an)), math.sin(math.radians(an)); G = gira(G, [c, z, -z, c, 0, 0])
        for i in range(math.ceil(La / ce[0])):
            for j in range(math.ceil(Hm / ce[1])):
                q = G.intersection(box(s0 + i * ce[0], max(v1 - (j + 1) * ce[1], v1 - Hm), min(s0 + (i + 1) * ce[0], s0 + La), v1 - j * ce[1])); q = [p for p in getattr(q, 'geoms', [q]) if p.geom_type == 'Polygon' and p.area > .05]
                if sum(p.area for p in q) < 3: continue
                b = np.array([p.bounds for p in q]); u0, w0, u1, w1 = b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max(); 
                C.append(dict(nom=nom, an=an, lienzo=lienzo, q=q, k=k, m=m, caja=(u0, w0, u1, w1), hueco=(lienzo, i, j)))
    ya = Polygon()
    for n, (P, an, _) in enumerate(parcelas()): Q = Polygon(P).buffer(.05); trozos('CTierra', Z['CTierra'].intersection(Q).difference(ya), an, ('arado', n), *caja(P, an), (216, 144), 8, KA); ya = ya.union(Q)
    ya = Polygon()
    for n, (a0, x0, La, Hm, cal) in enumerate(PIEZA):
        B = box(a0, x0 - Hm, a0 + La, x0); L = (box(-9999, -999, -1361, 9999) if cal == 0 else box(-1361, -999, 9999, 9999))
        for nom in Z:
            if nom != 'CTierra': trozos(nom, Z[nom].intersection(L).difference(ya), 0, ('hierba', n), a0, x0, La, Hm, (216, 144), 24, KH)
        ya = ya.union(B)
    # hueco de cada celda: lo que ocupan juntas sus superficies, con 2 m de orla
    R = {}
    for q in C: b = R.setdefault(q['hueco'], dict(k=q['k'], m=q['m'], c=q['caja'])); b['c'] = (*map(min, b['c'][:2], q['caja'][:2]), *map(max, b['c'][2:], q['caja'][2:]))
    for b in R.values(): (u0, w0, u1, w1), m, k = b['c'], b['m'], b['k']; b['S0'], b['V1'] = math.floor((u0 - 2) / m) * m, math.ceil((w1 + 2) / m) * m; b['px'] = (math.ceil((u1 + 2 - b['S0']) * k / 32) * 32, math.ceil((b['V1'] - w0 + 2) * k / 32) * 32)
    # encaje de los rectangulos en los mapas: cada uno, en el hueco libre donde menos sobra
    M = []
    for q in sorted(R.values(), key=lambda q: (-q['px'][1], -q['px'][0])):
        w, h = q['px']; paso = 32 if q['k'] == KA else 64; best = None
        for im, H in enumerate(M + [[(0, 0, N, N)]]):
            for x, y, W, A in H:
                X, Y = -(-x // paso) * paso, -(-y // paso) * paso
                if X + w <= x + W and Y + h <= y + A: best = min(best or (9, 9, 9 ** 9, 0, 0), (im, min(W - w, A - h), max(W - w, A - h), X, Y))
            if best: break
        im, _, _, X, Y = best; M += [[(0, 0, N, N)]] if im == len(M) else []; H = []
        for x, y, W, A in M[im]:
            if X >= x + W or X + w <= x or Y >= y + A or Y + h <= y: H.append((x, y, W, A)); continue
            if X > x: H.append((x, y, X - x, A))
            if X + w < x + W: H.append((X + w, y, x + W - X - w, A))
            if Y > y: H.append((x, y, W, Y - y))
            if Y + h < y + A: H.append((x, Y + h, W, y + A - Y - h))
        M[im] = [r for i, r in enumerate(H) if not any((r[0] >= t[0] and r[1] >= t[1] and r[0] + r[2] <= t[0] + t[2] and r[1] + r[3] <= t[1] + t[3]) and (r != t or i > j) for j, t in enumerate(H) if i != j)]; q.update(mapa=im + 1, sitio=(X, Y))
    for q in C: q.update({e: R[q['hueco']][e] for e in ('S0', 'V1', 'px', 'mapa', 'sitio')})
    return C, len(M)


def pinta(j):
    que, n = j; v, L = (arado if que == 'arado' else hierba)(n); np.save(f'{TMP}/{que}{n}.npy', np.clip(v * 127.5 + .5, 0, 255).astype('uint8')); print(que, n, v.shape[:2], flush=True)


TMP = os.environ.get('TMPDIR', '/tmp')


def mapa(out, solo=None):
    """Pinta los lienzos (solo = 'arado 0', para uno) y los reparte en LETO_SO_Campos1.. _Detalle_ALBD."""
    J = sorted({q['lienzo'] for q in celdas()[0]})
    for j in J:
        if solo in (None, f'{j[0]} {j[1]}'): pinta(j)
    if solo is None: junta(out)


def junta(out):
    C, n = celdas(); V = {}
    for i in range(1, n + 1):
        m = np.full((N, N, 3), 128, 'uint8'); hay = np.zeros((N, N), bool)
        for q in C:
            if q['mapa'] != i: continue
            L = V.setdefault(q['lienzo'], np.load('%s/%s%d.npy' % (TMP, *q['lienzo']), mmap_mode='r')); s0, v1 = caja(list(parcelas())[q['lienzo'][1]][0], q['an'])[:2] if q['lienzo'][0] == 'arado' else PIEZA[q['lienzo'][1]][:2]
            u, v = round((q['S0'] - s0) * q['k']), round((v1 - q['V1']) * q['k']); X, Y = q['sitio']; w, h = q['px']; r = L[np.clip(np.arange(v, v + h), 0, L.shape[0] - 1)][:, np.clip(np.arange(u, u + w), 0, L.shape[1] - 1)]; m[Y:Y + h, X:X + w] = r; hay[Y:Y + h, X:X + w] = 1
        a, b = edt(~hay, return_distances=False, return_indices=True); m = m[a, b]; Image.fromarray(m).save(f'{out}/blender/textures/LETO_SO_Campos{i}_Detalle_ALBD.png', compress_level=6); print('mapa', i, 'lleno %.0f %%' % (hay.mean() * 100), 'medio', m[hay].mean(0).round(), 'saturado %.2f %%' % ((m == 255).mean() * 100))


def mallas(out):
    import bpy
    from shapely import constrained_delaunay_triangles
    from shapely.geometry.polygon import orient
    bpy.ops.wm.read_factory_settings(use_empty=True); L = []; m2 = {}; tr = 0; C, _ = celdas(); num = {}
    for q in C:
        nom, k = q['nom'], q['k']; tipo, tex = SITIO[nom]; B = BALDOSA[nom]; nm = f"{tex}__{'A' if k == KA else 'H'}{q['mapa']}"; mat = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); mat['detalle'] = f"LETO_SO_Campos{q['mapa']}_Detalle"; mat['detalle_uv'] = B * k / N
        ve, fa = {}, []; ix = lambda t: ve.setdefault((round(t[0], 4), round(t[1], 4)), len(ve))
        for p in q['q']:
            for t in constrained_delaunay_triangles(p).geoms:
                if 2 * t.area / t.length > .002: f = [ix(e) for e in list(orient(t).exterior.coords)[:3]]; fa.append(f) if len(set(f)) == 3 else None
        P = list(ve); u0, w0, u1, w1 = q['caja']; cs, cv = (u0 + u1) / 2, (w0 + w1) / 2; assert u1 - u0 <= 226 and w1 - w0 <= 148; tr += len(fa); m2[nom] = m2.get(nom, 0) + sum(p.area for p in q['q']); num[nom] = num.get(nom, 0) + 1
        me = bpy.data.meshes.new('m'); me.from_pydata([(u - cs, v - cv, 0) for u, v in P], [], fa); me.materials.append(mat); l = me.uv_layers.new(name='UVMap'); assert all(f.normal.z > .9 for f in me.polygons); X, Y = q['sitio']
        for e in me.loops: u, v = P[e.vertex_index]; l.data[e.index].uv = ((X / k + u - q['S0']) / B, 1 - (Y / k + q['V1'] - v) / B)
        c, z = math.cos(math.radians(q['an'])), math.sin(math.radians(q['an'])); n = f'{nom}_{num[nom]}'; o = bpy.data.objects.new(f'LETO_SO_{n}_LOD00', me); bpy.context.scene.collection.objects.link(o); L.append((n, cs * c - cv * z, cs * z + cv * c, tipo, q['an']))
    bpy.ops.wm.save_as_mainfile(filepath=out + '/blender/leto_suroeste_campos.blend', compress=True); exp = compile(open(out + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
    for k, *_ in L: sys.argv = ['x', '--', out, f'LETO_SO_{k}', '0']; exec(exp, {'__name__': '__main__'})
    with open(out + '/reference/tools/suroeste_campos.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('# malla|a|x del centro, en metros de runway.py|tipo de suelo que se le dice al simulador|grados que gira para seguir el surco. Lo escribe blender/leto_suroeste/campos.py\n'); [f.write(f'{k}|{ca:.3f}|{cx:.3f}|{t}|{an}\n') for k, ca, cx, t, an in L]
    print('mallas', len(L), 'triangulos', tr, 'm2', {k: round(v) for k, v in m2.items()})


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); que = sys.argv[2] if len(sys.argv) > 2 else 'todo'
    if que in ('mapa', 'todo'): mapa(out, ' '.join(sys.argv[3:]) or None)
    if que == 'junta': junta(out)
    if que in ('mallas', 'todo'): mallas(out)
