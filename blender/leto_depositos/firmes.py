"""Firmes viejos de los tres campos: caminos, explanadas y roderas con textura propia (LETO_JP_Firme, baldosa de 12 m) su borde roto (LETO_JP_Borde_Malla: media textura es el borde comido por la hierba y media la rodera de un camino de tierra) y las losas vacias (LETO_JP_Losa_Malla).
python firmes.py REPO [texturas|mallas|Firme|Losa_Malla|Borde_Malla]     (necesita shapely). Mallas LETO_JP_Firme_1..; escribe reference/tools/depositos_firme.txt con el centro de cada una.
El color de cada sitio lo pone el mapa de los campos, LETO_JP_Campo_Detalle, que multiplica al firme igual que a la hierba."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import atlas, campo_datos as c, datos as d
S, ruido, mez, norm = atlas.S, atlas.ruido, atlas.mez, atlas.norm
N, TF = 2048, 12.0                                  # firme: 170 px/m
TA, NEGRO = 4.0, 4.7                                 # asfalto nuevo: baldosa y ancho de la calzada
BL, BA = 8.0, 2.0                                   # borde: largo y ancho de la tira; 256 px/m
DENTRO = .75                                        # lo que el borde se mete en el firme


def grietas(g, n, L, h, w, m, abre=.35):            # lineas quebradas que se ramifican, siguiendo de un borde al opuesto; devuelve distancia aproximada como mascara fina y ancha
    im = Image.new('L', (w, h)); dr = ImageDraw.Draw(im)
    for _ in range(n):
        ramas = [(g.random() * w, g.random() * h, g.random() * 6.28, L * (.5 + g.random()))]
        while ramas:
            x, y, t, l = ramas.pop()
            while l > 0:
                t += g.normal() * abre; q = m * (.08 + .1 * g.random()); X, Y = x + math.cos(t) * q, y + math.sin(t) * q; an = max(1, int(m * .012 * (.5 + l / L)))
                for i in (-w, 0, w):
                    for j in (-h, 0, h): dr.line([(x + i, y + j), (X + i, Y + j)], fill=255, width=an)
                x, y = X, Y; l -= q / m
                if g.random() < .06 and l > .6: ramas.append((x, y, t + g.choice((-1, 1)) * (.7 + g.random() * .6), l * .6))
    q = np.asarray(im, float) / 255; return gf(q, 1, mode='wrap'), gf(q, m * .035, mode='wrap')


def briznas(g, n, h, w, m, col, dens, largo=.13):    # hierba seca dibujada hoja a hoja donde dens > azar
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); X, Y, A = g.random(n) * w, g.random(n) * h, g.random(n) * 6.28
    for x, y, t, r, k in zip(X, Y, A, g.random(n), g.random((n, 2))):
        if dens[int(y), int(x)] < r: continue
        l = m * largo * (.4 + k[0]); b = col[int(k[1] * len(col))]; f = .75 + .5 * k[0]; P = [(x, y)]; [P.append((P[-1][0] + math.cos(t + v) * l / 4, P[-1][1] + math.sin(t + v) * l / 4)) for v in (0, .13 + .2 * k[1], .3 + .3 * k[1], .5 + .4 * k[1])]
        for i in (-w, 0, w): dr.line([(p + i, q) for p, q in P], fill=(*[int(min(255, v * f)) for v in b], 255), width=max(1, round(m * .007)))
    a = np.asarray(im, float) / 255; return a[..., :3], gf(a[..., 3], .5)


PAJA = [(92, 86, 56), (112, 103, 68), (76, 76, 46), (62, 68, 38), (86, 82, 56), (54, 62, 34)]


def firme():
    g = np.random.default_rng(21); m = N / TF; r = lambda s: ruido(g, N, N, s * m, True); f1, f2, f3, f4 = r(1.4), r(.35), r(.06), r(.014)
    pi = g.random((N, N)); ar = gf(pi, 1.1, mode='wrap'); ar = (ar - ar.mean()) / ar.std(); cl, os_ = np.clip(ar - 1.3, 0, 1.5), np.clip(-ar - 1.2, 0, 1.5)            # arido a la vista: piedras claras y huecos
    col = S(116, 114, 107) * np.ones((N, N, 3)) * (1 + .05 * f1 + .05 * f2 + .04 * f3 + .03 * f4)[..., None]; H = .002 * cl - .002 * os_ + .0012 * f3
    col = mez(col, cl * .55, S(172, 166, 152)); col = mez(col, os_ * .55, S(66, 64, 58)); col = mez(col, np.clip(f2 + .6 * f3 - 1.1, 0, 1) * .6, S(142, 132, 112))              # polvo
    P = np.clip((r(.9) - 1.15) * 5, 0, 1); col = mez(col, P * .15, S(96, 94, 88)); H += .002 * P                                                                         # parches
    pc = g.random((420, 2)) * N; from scipy.spatial import cKDTree; Q = np.concatenate([pc + (i, j) for i in (-N, 0, N) for j in (-N, 0, N)]); yy, xx = np.mgrid[0:N:2, 0:N:2]; w1 = gf(g.standard_normal((N // 2, N // 2)), 9, mode='wrap'); w1 *= 7 / w1.std()
    t = cKDTree(Q).query(np.c_[(yy + w1).ravel(), (xx - w1.T).ravel()], k=2)[0]; e = np.asarray(Image.fromarray((t[:, 1] - t[:, 0]).reshape(N // 2, -1).astype('f4')).resize((N, N), Image.BICUBIC)); piel = .55 * np.exp(-(e / 2.6) ** 2) * np.clip((r(1.1) - .35) * 2.5, 0, 1)                 # piel de cocodrilo, a corros
    a, b = grietas(g, 11, 5.5, N, N, m); q = np.clip(a * 1.2 + piel * .8, 0, 1); col = mez(col, b * .55, S(98, 92, 76)); col = mez(col, q * .6, S(66, 62, 52)); H -= .007 * q
    br, al = briznas(g, 26000, N, N, m, PAJA, np.clip(b * 2.6 + piel * .25 + np.clip(f1 * .5 + f2 * .6 - 1.55, 0, 1), 0, .9), .1); col = mez(col, al, br); H += .006 * al
    return col, .9 + .04 * f2 - .05 * P, H


def borde():
    g = np.random.default_rng(8); m = N / BL; h = int(BA * m); r = lambda s, o=N: ruido(g, N, N, s * m, True)[:h]; V = (np.arange(h) + .5)[:, None] / m * np.ones((1, N)); f1, f2, f3, f4 = r(.8), r(.25), r(.07), r(.02)
    tierra = S(92, 84, 64) * np.ones((h, N, 3)) * (1 + .07 * f2 + .06 * f3 + .05 * f4)[..., None]; pie = gf(g.random((h, N)), 1.6, mode=('nearest', 'wrap')); pie = (pie - pie.mean()) / pie.std(); tierra = mez(tierra, np.clip(pie - 1.5, 0, 1) * .8, S(128, 122, 108)); H = .002 * f3 + .003 * np.clip(pie - 1.5, 0, 1)
    # 1. borde: V = 0 dentro del firme, V = BA en la hierba. La lengua de tierra y hierba entra a trompicones; por fuera se deshace
    lin = DENTRO + .22 * f1 + .2 * f2 + .07 * f3; hue = np.clip(.62 + .5 * f1 - .3 * f2, .12, 1); q = np.clip((V - lin) / .05, 0, 1) * np.clip((1.3 + .22 * f2 + .14 * f3 - V) / .5, 0, 1) * hue; som = np.exp(-((V - lin + .03) / .05) ** 2) * .22                                       # y el canto oscuro del firme roto
    c1 = mez(tierra, np.exp(-((V - lin) / .07) ** 2) * .3, S(70, 63, 48)); br, al = briznas(g, 60000, h, N, m, PAJA, np.clip(np.exp(-((V - lin - .12 - .05 * f2) / .2) ** 2) * hue * .8, 0, 1) * (V > .3) * (V < 1.75), .1); c1 = mez(c1, al, br) * np.array((.76, .76, .84)); a1 = np.clip(np.maximum(np.maximum(q * .92, som), al), 0, 1)
    # 2. rodera: dos huellas hundidas a +-0,75 m del eje, con reborde, piedras y terrones; hierba baja en medio
    U = V / BA * 2.6 - 1.3; f = [ruido(g, N, N, s * m, True)[:h] for s in (1.3, .35, .09, .025)]; e = [np.abs(U - s + .009 * f[0] + .008 * f[1]) / (.2 + .008 * f[1]) for s in (-.75, .75)]; hu = np.maximum.reduce([np.exp(-q ** 4) for q in e]); re_ = np.maximum.reduce([np.exp(-((q - 1.35) / .3) ** 2) for q in e])
    pi = gf(g.random((h, N)), 2.2, mode=('nearest', 'wrap')); pi = np.clip((pi - pi.mean()) / pi.std() - 1.5, 0, 1.5); te = np.clip(.6 * f[2] + .5 * f[3], -1.5, 1.5); cen = np.exp(-(U / .85) ** 6)
    pared = np.clip(np.maximum.reduce([np.exp(-((q - 1.0) / .2) ** 2) for q in e]), 0, 1); den = np.clip(hu - .4 * pared, 0, 1)                      # talud de la huella, que queda en sombra, y su fondo
    gr = gf(g.random((h, N)), 5, mode=('nearest', 'wrap')); gr = (gr - gr.mean()) / gr.std(); gr = np.clip((gr - 1.9) * 2.5, 0, 1); pp = np.clip(pi, 0, 1); an = np.clip(gf(np.maximum(gr, pp), 3.5) * 2.2 - np.maximum(gr, pp), 0, 1)   # piedras de 1 a 4 cm y su sombra de apoyo
    gi, _ = grietas(g, 40, 1.6, N, N, m, .5); gi = np.clip(gi[:h] * 1.3, 0, 1) * den; X_ = (np.arange(N) + .5)[None] / m; taco = np.clip(np.sin(2 * np.pi * (X_ / (BL / 88) + .9 * np.abs((U + .75) % 1.5 - .75) / .21 * .25)) * 3, -1, 1) * den * np.clip(f[0] * .8 + .6 * f[1] - .1, 0, 1)      # barro seco agrietado y dibujo del neumatico, a tramos
    fg = ruido(g, N, N, .011 * m, True)[:h]; te2 = np.clip(ruido(g, N, N, .05 * m, True)[:h] * .8 + .6 * f[3], -1.6, 1.6)
    c2 = S(113, 97, 77) * np.ones((h, N, 3)) * (1 + .06 * f[0] + .09 * f[1] + .1 * f[2] + .09 * f[3] + .08 * te2 + .1 * fg)[..., None]; c2 = mez(c2, den * .45, S(136, 118, 95)); c2 = mez(c2, pared * .38, S(70, 57, 44)); c2 = mez(c2, re_ * .3, S(95, 80, 62)); c2 *= (1 + .03 * taco)[..., None]
    c2 = mez(c2, gi * .75, S(54, 46, 32)); c2 = mez(c2, an * .7, S(52, 45, 32)); c2 = mez(c2, np.maximum(gr, pp * .8) * .85, S(146, 138, 120) * (1 + .12 * f[2])[..., None])
    H2 = -.06 * hu + .03 * re_ + (.009 * te + .007 * te2 + .0016 * fg) * np.clip(hu + re_ + .3, 0, 1) + .013 * pp + .022 * gr + .0022 * taco - .012 * gi; br, a2 = briznas(g, 60000, h, N, m, [(118, 104, 80), (127, 112, 89), (105, 92, 70), (92, 86, 63)], np.clip(np.exp(-(U / .34) ** 4) * (.26 + .24 * f[1]) + re_ * .3 + np.exp(-((np.abs(U) - 1.12) / .1) ** 2) * .2, 0, 1) * (1 - hu * .95) * (np.abs(U) < 1.22), .08)
    c2 = mez(c2, a2, br); A2 = np.clip(np.maximum.reduce([hu * np.clip(.92 + .08 * f[1], .6, 1), re_ * np.clip(.6 + .25 * f[1], 0, .9), a2 * .9, cen * (.1 + .07 * f[1])]), 0, 1) * np.clip((1.28 - np.abs(U)) / .08, 0, 1)
    col = np.concatenate([c1, c2, np.zeros((0, N, 3))]); al = np.concatenate([a1, A2]); H = np.concatenate([H + .008 * (a1 > .5) * gf(a1, 3), .6 * H2 + .004 * a2]); return col, al, np.full(al.shape, .94), H


MAR = .8                                            # hierba que rodea a la losa dentro de su textura


def losa():
    """Losa vacia, a ras de suelo: 18,5 x 9 m mas un margen, con transparencia (204 px/m). Hormigon viejo gris verdoso, muy roto, con la hierba metida en juntas y esquinas y los huecos oscuros que se ven en la imagen aerea. No lleva equipos: no se distingue ninguno."""
    g = np.random.default_rng(14); w, h = 4096, 2048; LX, LY = d.LOSA[0] + 2 * MAR, d.LOSA[1] + 2 * MAR; m = w / LX; r = lambda s: np.tile(ruido(g, h, h, s * m, True), (1, 2)); f1, f2, f3, f4 = r(1.6), r(.4), r(.09), r(.02); x = ((np.arange(w) + .5) / w * LX - LX / 2)[None] + np.zeros((h, 1)); y = (LY / 2 - (np.arange(h) + .5) / h * LY)[:, None] + np.zeros((1, w))
    X, Y, c_ = d.LOSA[0] / 2, d.LOSA[1] / 2, d.LOSA[2]; bo = np.minimum.reduce([X - x, Y - y, Y + y, X + x, (X + x + Y - np.abs(y) - c_) / 1.414]); jx = np.array([-7.0, -2.75, 1.5, 5.75]); j = np.minimum(np.abs(x[..., None] - jx).min(-1), np.abs(y - .1)); pano = np.searchsorted(jx, x) + 5 * (y > .1)
    col = S(113, 109, 98) * np.ones((h, w, 3)) * (np.array([1.08, .95, 1.03, .92, 1.0, 1.04, .9, .98, 1.06, .94])[pano] * (1 + .07 * f1 + .07 * f2 + .05 * f3 + .04 * f4))[..., None]; H = .0015 * f3 + .001 * f4
    pi = gf(g.random((h, w)), 1.3); pi = (pi - pi.mean()) / pi.std(); gas = np.clip(.35 + f1 * .5 + f2 * .5, 0, 1); col = mez(col, np.clip(pi - 1.1, 0, 1) * gas, S(138, 134, 118)); col = mez(col, np.clip(-pi - 1.2, 0, 1) * gas, S(52, 51, 43)); H += .0018 * np.clip(pi, -2, 2) * gas                    # arido a la vista
    col = mez(col, np.clip(r(.9) * .7 + f2 * .5 - .3, 0, 1) * .3, S(84, 84, 66)); col = mez(col, np.clip(r(.5) + .6 * f3 - .9, 0, 1) * .6, S(128, 124, 106))                                                      # verdin y lechada clara
    a, b = grietas(g, 26, 4, h, w, m); q = np.clip(a * 1.2, 0, 1); jj = np.exp(-((j + .012 * f3) / .03) ** 2); ro = np.clip(f2 * .7 + f3 * .5 + .35 * f1 - .55, 0, 1) * np.clip(np.exp(-(j / .35) ** 2) + b * 1.5 + np.exp(-(bo / .6) ** 2), 0, 1); ro = np.clip(ro * 2.2, 0, 1)                # trozos saltados, con tierra dentro
    col = mez(col, b * .5, S(68, 65, 50)); col = mez(col, np.maximum(q, jj) * .85, S(40, 38, 28)); col = mez(col, ro * .85, S(80, 71, 50)); H -= .014 * np.maximum(np.maximum(q, jj), ro * .8)
    hue = np.zeros((h, w))                                                                       # huecos oscuros con matas: dos por deposito y fila, junto a las juntas
    for px in jx:
        for py in (2.9, 1.3, -1.2, -2.8):
            if g.random() < .72: u, v = x - px - g.normal() * .15, y - py - g.normal() * .15; hue = np.maximum(hue, np.clip(1.6 - np.hypot(u, v) / g.uniform(.2, .38) - .3 * f3, 0, 1))
    col = mez(col, hue * .85, S(38, 40, 27)); H -= .03 * hue; col = mez(col, np.clip(1 - (bo - .12 * f2) / .35, 0, 1) * .7, S(80, 74, 50))
    veg = np.clip(np.exp(-(j / .09) ** 2) * np.clip(.45 + f2 * .5, 0, 1) + b * 1.1 * (f1 > -.2) + ro * .6 + hue * .8 + np.clip(1 - (bo - .25 * f1 - .2 * f2) / .7, 0, 1) * np.clip(.65 + .4 * f2, 0, 1) + np.clip(f1 * .5 + f2 * .5 - 1.05, 0, .6), 0, 1) * (bo > -.6); br, al = briznas(g, 120000, h, w, m, PAJA, veg, .13); col = mez(col, al, br); H += .006 * al
    alfa = np.clip((bo - .16 * f2 - .22 * np.clip(f1, 0, 2) - .1 * f3 + .05) / .07, 0, 1); mu = np.exp(-(np.abs(x[..., None] - jx).min(-1) / .3) ** 4) * np.clip((.75 + .2 * f3 - (Y - np.abs(y))) / .08, 0, 1); alfa = alfa * (1 - mu); alfa = np.maximum(alfa, al * np.clip((bo + .75) / .3, 0, 1)); return col, alfa, .93 + .02 * f2, H


def asfalto():
    """Asfalto nuevo, gris oscuro y neutro: baldosa de 4 m, 256 px/m. Uniforme a proposito, para que no dibuje cuadricula."""
    g = np.random.default_rng(33); n = 1024; m = n / TA; r = lambda s: ruido(g, n, n, s * m, True); f1, f2, f3 = r(.5), r(.12), r(.03)
    pi = gf(g.random((n, n)), 1.1, mode='wrap'); pi = (pi - pi.mean()) / pi.std(); col = S(54, 53, 52) * np.ones((n, n, 3)) * (1 + .025 * f1 + .04 * f2 + .05 * f3)[..., None]; col = mez(col, np.clip(pi - 1.2, 0, 1) * .5, S(112, 109, 104)); col = mez(col, np.clip(-pi - 1.1, 0, 1) * .5, S(30, 30, 30))
    return col, .88 + .03 * f2, .0016 * np.clip(pi, -2, 2)


def guarda(out, cuales=('Firme', 'Losa_Malla', 'Borde_Malla', 'Asfalto')):
    for k in cuales:
        if k == 'Borde_Malla': col, al, ro, H = borde(); m = N / BL
        elif k == 'Losa_Malla': col, al, ro, H = losa(); m = 4096 / (d.LOSA[0] + 2 * MAR)
        elif k == 'Asfalto': (col, ro, H), al, m = asfalto(), None, 1024 / TA
        else: (col, ro, H), al, m = firme(), None, N / TF
        a = np.clip(col, 0, 1); a = a if al is None else np.dstack([a, al])
        for s, t in (('ALBD', a), ('COMP', np.dstack([np.ones_like(ro), ro, 0 * ro])), ('NORM', norm(H, m))): Image.fromarray((np.clip(t, 0, 1) * 255 + .5).astype('uint8')).save(f'{out}/LETO_JP_{k}_{s}.png', optimize=True)
        print(k, a.shape, 'color medio', (a[..., :3].reshape(-1, 3).mean(0) * 255).round(1))


def planta():
    """Poligono de todos los firmes; roderas [(ancho, puntos, remate al principio, remate al final)], ya enganchadas al firme o a otra rodera, y bocas donde la rodera entra en el firme."""
    from shapely.geometry import LineString, Polygon, Point, box
    from shapely.ops import unary_union as une, nearest_points
    F, T = [], []; L = {p: a - d.LARGO[n] / 2 for p, (n, a) in d.RECINTO.items()} | {p: a - d.LOSA[0] / 2 for p, a in d.VACIA.items()}; acc = [id(q) for q in c.ACCESOS.values()]
    for q in c.CAMINOS:
        t, an, P = q
        if t in 'AGN': F.append(LineString(P if id(q) in acc else c.curva(P)).buffer(an / 2, cap_style=2, join_style=2))
        elif t == 'T': T.append((an, LineString(c.curva(P, 1))))
    for p, (t, an, P) in c.ACCESOS.items(): 
        a, m, iz = P[0][0], an / 2, c.SALIENTE.get(p, an / 2); F.append(box(a - iz, -248.4, L[p] + .4, -245.2)); F.append(Polygon([(a - (m + 4 if iz > 5 else m), -248.3), (a + m + 4, -248.3), (a + m, -253.5), (a - m, -253.5)]))      # brazo con sus chaflanes
        F.append(Polygon([(a - m, -288), (a + m, -288), (a + 8.6, -297.2), (a + 8.6, -299), (a - 8.6, -299), (a - 8.6, -297.2)]))                                                            # y abanico corto en la calle de rodaje
    def roto(P, g):                                       # contorno de explanada vieja: nunca recto del todo
        l = LineString(list(P) + [P[0]]); n = max(8, round(l.length / 1.3)); Q = np.array([l.interpolate(l.length * k / n).coords[0] for k in range(n)]); z = g.normal(size=(n, 2)) * .22; return Polygon(Q + z).buffer(0)
    g = np.random.default_rng(4); calle = box(-3000, -310, 3000, -297.5); pista = box(-3000, -34, 3000, 0); G = une(F + [calle, pista]); G = G.buffer(2.5, join_style=1, quad_segs=3).buffer(-2.5, join_style=1, quad_segs=3).difference(une([box(-3000, -310, 3000, -298.5), box(-3000, -31.5, 3000, 0)]))
    G = G.intersection(une(F).buffer(12)); G = une([G] + [roto(P, g) for _, P in c.FIRMES]).buffer(0).simplify(.05); R = []; B = []
    for i, (an, l) in enumerate(T):
        P = list(l.coords); fin = []; corta = []
        for k in (0, -1):
            e = Point(P[k]); o = une([q for m, (_, q) in enumerate(T) if m != i]); q = nearest_points(G, e)[0]; r = nearest_points(o, e)[0]
            if e.distance(q) < 8: P.insert(0 if k == 0 else len(P), q.coords[0]) if e.distance(q) > .3 else None; fin.append(any(t == 'P' and Polygon(w).distance(q) < 1 for t, w in c.FIRMES))      # en la pera se deshace en la senda que la rodea
            elif e.distance(r) < 4: P.insert(0 if k == 0 else len(P), r.coords[0]) if e.distance(r) > .3 else None; corta.append(r); fin.append(False)
            else: fin.append(True)
        l = LineString(P)
        for r in corta: z = l.difference(r.buffer(.95)); l = max(getattr(z, 'geoms', [z]), key=lambda q: q.length)                     # acaba en la huella de la otra rodera, no en su eje: sin corte recto en medio
        P = list(l.coords); z = l.difference(G.buffer(-.9)); z = [q for q in getattr(z, 'geoms', [z]) if q.length > 3]; x = l.intersection(G.boundary); B += [q.buffer(1.7) for q in getattr(x, 'geoms', [x]) if q.geom_type == 'Point']
        for q in z: Q = list(q.coords); R.append((an, Q, fin[0] and Q[0] == P[0], fin[1] and Q[-1] == P[-1]))
    return G, R, une(B)


def suelos(G):
    """Los firmes por tipo de suelo del simulador: asfalto, hormigon y grava. Se pisan 5 cm, con la misma textura."""
    from shapely.geometry import LineString, Polygon, box
    from shapely.ops import unary_union as une
    q = {t: une([Polygon(P).buffer(0) for k, P in c.FIRMES if k in t] + [LineString(c.curva(P)).buffer(an / 2 + .5, cap_style=2) for k, an, P in c.CAMINOS if k in t and k == 'G']).buffer(.3) for t in ('H', 'GP')}
    h = G.intersection(q['H']); r = G.intersection(q['GP']).difference(h); h = h.union(une([box(*q) for q in c.soleras()]).difference(G))                    # y lo de debajo de las soleras, que no se ve
    return {'ASPHALT': G.difference(une([h, r]).buffer(-.05)), 'CONCRETE': h, 'GRAVEL': r}


def mallas(out):
    import bpy, campo
    from shapely.geometry import box
    from shapely.geometry.polygon import orient
    from mathutils import Vector as V
    from mathutils.geometry import tessellate_polygon
    G, T, B_ = planta(); bpy.ops.wm.read_factory_settings(use_empty=True); MA = mf, mb, ml, mn = [bpy.data.materials.new('LETO_' + k) for k in ('JP_Firme', 'JP_Borde_Malla', 'JP_Losa_Malla', 'JP_Asfalto')]; mf['detalle'] = 'LETO_JP_Campo_Detalle'; mf['detalle_uv'] = TF / campo.T; Z = {}; L = []
    X0, PA, XM = -1880, 200, -166; caja = lambda a, x: (int((a - X0) // PA), int(x > XM))
    uvc = lambda a, x: next(((a - f[0]) / TF, 1 - (i * campo.FR + campo.X1 - x) / TF) for i, f in enumerate(campo.FRANJA) if (f[1] - 4 <= a <= f[2] + 4 and campo_de(a, x) == campo.CAMPO[i]))
    from shapely.geometry import Polygon, Point; CP = [Polygon(q) for q in c.CAMPOS]; campo_de = lambda a, x: min(range(3), key=lambda i: CP[i].distance(Point(a, x)))
    def pon(k, P, uv, mat, tipo=None): z = Z.setdefault((mat > 0, tipo or 'DIRT', *k), ([], [], [], [])); i = len(z[0]); z[0].extend(P); z[1].append(tuple(range(i, i + len(P)))); z[2].append(uv); z[3].append(mat)
    SU = suelos(G); PZ = []
    for i in range(12):
        for j in (0, 1):
            ca_ = box(X0 + i * PA, -300 if j == 0 else XM, X0 + (i + 1) * PA, XM if j == 0 else -30)
            for tipo, q in SU.items(): q = q.intersection(ca_); PZ += [(i, j, tipo, p) for p in getattr(q, 'geoms', [q])]
    for i, j, tipo, p in PZ:
        if p.geom_type != 'Polygon' or p.area < .05: continue
        p = orient(p); R = [list(r.coords)[:-1] for r in (p.exterior, *p.interiors)]; W = [w for r in R for w in r]; ce = p.representative_point(); fr = next(n for n, f in enumerate(campo.FRANJA) if f[1] - 4 <= ce.x <= f[2] + 4 and campo_de(ce.x, ce.y) == campo.CAMPO[n])
        for t in tessellate_polygon([[V((*w, 0)) for w in r] for r in R]):
            P = [W[n] for n in t]; ar = (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]); P = P if ar > 0 else P[::-1]
            if abs(ar) > 2e-3: pon((i, j), P, [((a - campo.FRANJA[fr][0]) / TF, 1 - (fr * campo.FR + campo.X1 - x) / TF) for a, x in P], 0, tipo)
    def tira(P, o0, o1, v0, v1, cierra, afila=(False, False)):               # tira a lo largo de una linea, de o0 a o1 metros a su derecha
        P = np.array(P, float); n = len(P); Q = np.concatenate([P[-1:], P, P[:1]]) if cierra else np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); D = np.diff(Q, axis=0); l = np.linalg.norm(D, axis=1); D /= l[:, None]; M = np.c_[D[:, 1], -D[:, 0]]; B = M[:-1] + M[1:]; B /= np.maximum((B * M[1:]).sum(1), .7)[:, None]
        s = np.concatenate([[0], np.cumsum(l[1:-1] if not cierra else l[1:])]); k = max(1, round(s[-1] / BL)) / s[-1] if cierra else 1 / BL; k0 = np.ones(n); L_ = s[:n]; k0 = np.minimum(k0, np.clip(.25 + L_ / 16, 0, 1)) if afila[0] else k0; k0 = np.minimum(k0, np.clip(.25 + (L_[-1] - L_) / 16, 0, 1)) if afila[1] else k0; I, E = P + B * o0 * k0[:, None], P + B * o1 * k0[:, None]; m = n if cierra else n - 1
        for i in range(m): j = (i + 1) % n; ce = P[i]; q = [I[i], E[i], E[j], I[j]]; u0, u1 = s[i] * k, s[i + 1] * k; pon(caja(*ce), [tuple(w) for w in q], [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], 1)
    parte = lambda P, m: [tuple(np.array(a) + (np.array(b) - a) * t / k) for a, b in zip(P, P[1:]) for k in [max(1, math.ceil(math.dist(a, b) / m))] for t in range(k)]
    from shapely.geometry import LineString; from shapely.ops import linemerge, unary_union
    LO = {p: box(a - d.LOSA[0] / 2, d.XC - d.LOSA[1] / 2, a + d.LOSA[0] / 2, d.XC + d.LOSA[1] / 2) for p, a in d.VACIA.items()}; no = unary_union([B_] + [q.buffer(.2) for q in LO.values()])
    for p in getattr(G, 'geoms', [G]):
        for r in (orient(p).exterior, *orient(p).interiors):                                       # el exterior, en sentido contrario al reloj: la hierba queda a la derecha. Sin borde donde entra una rodera o empieza una losa
            l = LineString(r.coords); z = l.difference(no)
            if z.length > l.length - .01: tira(parte(list(r.coords), 12), -DENTRO, BA - DENTRO, 1, .5, True); continue
            z = linemerge(z) if z.geom_type == 'MultiLineString' else z
            for q in getattr(z, 'geoms', [z]): Q = list(q.coords); tira(parte(Q, 12) + [Q[-1]], -DENTRO, BA - DENTRO, 1, .5, False) if q.length > .8 else None
    for an, P, a0, a1 in T: tira(parte(P, 4 if a0 or a1 else 12) + [P[-1]], -1.3, 1.3, .5, 0, False, (a0, a1))
    for p, a in d.VACIA.items():                                                                 # las cuatro losas vacias; en 6 y 7 las esquinas rotas caen del otro lado
        X, Y = d.LOSA[0] / 2 + MAR, d.LOSA[1] / 2 + MAR; u = [(0, 0), (1, 0), (1, 1), (0, 1)]; pon(caja(a, d.XC), [(a - X, d.XC - Y), (a + X, d.XC - Y), (a + X, d.XC + Y), (a - X, d.XC + Y)], [(1 - t, 1 - v) for t, v in u] if p > 5 else u, 2, 'CONCRETE')
    for t, an, P in c.CAMINOS:                                                                    # calzada nueva: malla y textura propias, con el borde limpio
        if t != 'N': continue
        P = parte(c.curva(P), 3) + [P[-1]]; A = np.array(P); D = np.gradient(A, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; M = np.c_[-D[:, 1], D[:, 0]] * NEGRO / 2; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))] / TA
        for k in range(len(P) - 1): w = NEGRO / TA; pon(caja(*P[k]), [tuple(q) for q in (A[k] - M[k], A[k + 1] - M[k + 1], A[k + 1] + M[k + 1], A[k] + M[k])], [(0, s[k]), (0, s[k + 1]), (w, s[k + 1]), (w, s[k])], 3, 'ASPHALT')
    for n, ((_, tipo, i, j), (vv, ff, uu, mm)) in enumerate(sorted(Z.items()), 1):
        A = np.array(vv); ca, cx = (A.min(0) + A.max(0)) / 2; assert np.ptp(A[:, 0]) < 226 and np.ptp(A[:, 1]) < 148, np.ptp(A, 0); me = bpy.data.meshes.new('f'); me.from_pydata([(a - ca, x - cx, 0) for a, x in vv], [], ff); us = sorted(set(mm)); [me.materials.append(MA[q]) for q in us]; mm = [us.index(q) for q in mm]; l = me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('material_index', mm)
        for f, u in zip(me.polygons, uu):
            for k, q in zip(f.loop_indices, u): l.data[k].uv = q
        import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.normal_update(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < .9 or f.calc_area() < 1e-5], context='FACES'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(f'LETO_JP_Firme_{n}_LOD00', me); bpy.context.scene.collection.objects.link(o); L.append((n, ca, cx, tipo, 'arriba' if _ else 'firme', len(me.polygons)))
    bpy.ops.wm.save_as_mainfile(filepath=out + '/blender/leto_depositos_firme.blend', compress=True); exp = compile(open(out + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
    for k, *_ in L: sys.argv = ['x', '--', out, f'LETO_JP_Firme_{k}', '0']; exec(exp, {'__name__': '__main__'})
    with open(out + '/reference/tools/depositos_firme.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('# malla|a|x del centro, en metros de runway.py|tipo de suelo que se le dice al simulador|firme, o arriba si va sobre el: bordes, roderas y losas. Lo escribe blender/leto_depositos/firmes.py\n' + ''.join(f'Firme_{k}|{a:.3f}|{x:.3f}|{t}|{q}\n' for k, a, x, t, q, _ in L))
    print('trozos', len(L), 'triangulos', sum(q[-1] for q in L), 'firme m2', {k: round(v.area) for k, v in SU.items()})


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); que = sys.argv[2] if len(sys.argv) > 2 else 'todo'
    if que in ('Firme', 'Losa_Malla', 'Borde_Malla', 'Asfalto'): guarda(out + '/blender/textures', (que,)); sys.exit()                # una sola
    if que != 'mallas': guarda(out + '/blender/textures')
    if que != 'texturas': mallas(out)
