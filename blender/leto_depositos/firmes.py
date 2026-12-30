"""Firmes viejos de los tres campos: caminos, explanadas y roderas con textura propia (LETO_JP_Firme, baldosa de 12 m) y su borde roto (LETO_JP_Borde_Malla: media textura es el borde comido por la hierba y media la rodera de un camino de tierra).
python firmes.py REPO [texturas|mallas|Firme|Losa|Borde_Malla]     (necesita shapely). Mallas LETO_JP_Firme_1..; escribe reference/tools/depositos_firme.txt con el centro de cada una.
El color de cada sitio lo pone el mapa de los campos, LETO_JP_Campo_Detalle, que multiplica al firme igual que a la hierba."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import atlas, campo_datos as c, datos as d
S, ruido, mez, norm = atlas.S, atlas.ruido, atlas.mez, atlas.norm
N, TF = 2048, 12.0                                  # firme: 170 px/m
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
        l = m * largo * (.4 + k[0]); b = col[int(k[1] * len(col))]; f = .75 + .5 * k[0]; P = [(x, y), (x + math.cos(t) * l * .5, y + math.sin(t) * l * .5), (x + math.cos(t + .4) * l, y + math.sin(t + .4) * l)]
        for i in (-w, 0, w): dr.line([(p + i, q) for p, q in P], fill=(*[int(min(255, v * f)) for v in b], 255), width=max(1, round(m * .007)))
    a = np.asarray(im, float) / 255; return a[..., :3], gf(a[..., 3], .5)


PAJA = [(92, 86, 56), (112, 103, 68), (76, 76, 46), (62, 68, 38), (86, 82, 56), (54, 62, 34)]


def firme():
    g = np.random.default_rng(21); m = N / TF; r = lambda s: ruido(g, N, N, s * m, True); f1, f2, f3, f4 = r(1.4), r(.35), r(.06), r(.014)
    pi = g.random((N, N)); ar = gf(pi, 1.1, mode='wrap'); ar = (ar - ar.mean()) / ar.std(); cl, os_ = np.clip(ar - 1.3, 0, 1.5), np.clip(-ar - 1.2, 0, 1.5)            # arido a la vista: piedras claras y huecos
    col = S(116, 114, 107) * np.ones((N, N, 3)) * (1 + .05 * f1 + .05 * f2 + .04 * f3 + .03 * f4)[..., None]; H = .002 * cl - .002 * os_ + .0012 * f3
    col = mez(col, cl * .55, S(172, 166, 152)); col = mez(col, os_ * .55, S(66, 64, 58)); col = mez(col, np.clip(f2 + .6 * f3 - 1.1, 0, 1) * .6, S(142, 132, 112))              # polvo
    P = np.clip((r(.9) - 1.15) * 5, 0, 1); col = mez(col, P * .5, S(84, 83, 80)); H += .004 * P                                                                         # parches
    pc = g.random((420, 2)) * N; from scipy.spatial import cKDTree; Q = np.concatenate([pc + (i, j) for i in (-N, 0, N) for j in (-N, 0, N)]); yy, xx = np.mgrid[0:N:2, 0:N:2]; w1 = gf(g.standard_normal((N // 2, N // 2)), 9, mode='wrap'); w1 *= 7 / w1.std()
    t = cKDTree(Q).query(np.c_[(yy + w1).ravel(), (xx - w1.T).ravel()], k=2)[0]; e = np.asarray(Image.fromarray((t[:, 1] - t[:, 0]).reshape(N // 2, -1).astype('f4')).resize((N, N), Image.BICUBIC)); piel = np.exp(-(e / 2.6) ** 2) * np.clip((r(1.1) - .35) * 2.5, 0, 1)                 # piel de cocodrilo, a corros
    a, b = grietas(g, 11, 5.5, N, N, m); q = np.clip(a * 1.2 + piel * .8, 0, 1); col = mez(col, b * .55, S(98, 92, 76)); col = mez(col, q * .8, S(50, 47, 38)); H -= .012 * q
    br, al = briznas(g, 26000, N, N, m, PAJA, np.clip(b * 2.6 + piel * .25 + np.clip(f1 * .5 + f2 * .6 - 1.55, 0, 1), 0, .9), .1); col = mez(col, al, br); H += .006 * al
    return col, .9 + .04 * f2 - .05 * P, H


def borde():
    g = np.random.default_rng(8); m = N / BL; h = int(BA * m); r = lambda s, o=N: ruido(g, N, N, s * m, True)[:h]; V = (np.arange(h) + .5)[:, None] / m * np.ones((1, N)); f1, f2, f3, f4 = r(.8), r(.25), r(.07), r(.02)
    tierra = S(92, 84, 64) * np.ones((h, N, 3)) * (1 + .07 * f2 + .06 * f3 + .05 * f4)[..., None]; pie = gf(g.random((h, N)), 1.6, mode=('nearest', 'wrap')); pie = (pie - pie.mean()) / pie.std(); tierra = mez(tierra, np.clip(pie - 1.5, 0, 1) * .8, S(128, 122, 108)); H = .002 * f3 + .003 * np.clip(pie - 1.5, 0, 1)
    # 1. borde: V = 0 dentro del firme, V = BA en la hierba. La lengua de tierra y hierba entra a trompicones; por fuera se deshace
    lin = DENTRO + .16 * f1 + .15 * f2 + .06 * f3; hue = np.clip(.62 + .5 * f1 - .3 * f2, .12, 1); q = np.clip((V - lin) / .05, 0, 1) * np.clip((1.3 + .22 * f2 + .14 * f3 - V) / .5, 0, 1) * hue; som = np.exp(-((V - lin + .03) / .05) ** 2) * .5                                       # y el canto oscuro del firme roto
    c1 = mez(tierra, np.exp(-((V - lin) / .07) ** 2) * .6, S(60, 54, 42)); br, al = briznas(g, 34000, h, N, m, PAJA, np.clip(np.exp(-((V - lin - .12 - .05 * f2) / .2) ** 2) * hue * .8, 0, 1) * (V > .3) * (V < 1.75), .17); c1 = mez(c1, al, br); a1 = np.clip(np.maximum(np.maximum(q * .92, som), al), 0, 1)
    # 2. rodera: dos huellas de tierra apretada a +-0,72 m del eje y hierba baja en medio
    U = V / BA * 2.6 - 1.3; f = [ruido(g, N, N, s * m, True)[:h] for s in (.9, .22, .06)]; hu = np.maximum.reduce([np.exp(-(np.abs(U - s + .05 * f[0]) / (.2 + .035 * f[1])) ** 2) for s in (-.72, .72)])
    c2 = mez(tierra * 1.15, hu * .45, S(134, 121, 94)); c2 = mez(c2, np.exp(-((np.abs(np.abs(U) - .72) - .3) / .06) ** 2) * .35, S(82, 72, 54)); br, a2 = briznas(g, 30000, h, N, m, PAJA, np.clip(np.exp(-(U / .3) ** 2) * .3 + np.exp(-((np.abs(U) - 1.08) / .1) ** 2) * .15 + .1 * f[1], 0, 1) * (1 - hu) * (np.abs(U) < 1.2), .13)
    c2 = mez(c2, a2, br); A2 = np.clip(np.maximum(hu * np.clip(.42 + .16 * f[1] + .1 * f[0], 0, .8), np.maximum(a2 * .9, np.exp(-(U / .85) ** 6) * (.08 + .04 * f[1]))), 0, 1) * np.clip((1.28 - np.abs(U)) / .08, 0, 1)
    col = np.concatenate([c1, c2, np.zeros((0, N, 3))]); al = np.concatenate([a1, A2]); H = np.concatenate([H + .008 * (a1 > .5) * gf(a1, 3), H - .02 * gf(hu, 3)]); return col, al, np.full(al.shape, .94), H


def losa():
    """Losa vacia de 18,5 x 9 m, dibujada entera (221 px/m): panos de distinto tono, juntas con hierba, grietas, cercos de oxido y la huella de los equipos que hubo."""
    g = np.random.default_rng(14); w, h = 4096, 2048; m = w / d.LOSA[0]; r = lambda s: np.tile(ruido(g, h, h, s * m, True), (1, 2)) * 1.; f1, f2, f3, f4 = r(1.3), r(.3), r(.07), r(.014); x = (np.arange(w) + .5)[None] / m - d.LOSA[0] / 2; y = d.LOSA[1] / 2 - (np.arange(h) + .5)[:, None] / m * (d.LOSA[1] / (h / m)); x, y = x + 0 * y, y + 0 * x
    col = S(112, 113, 101) * np.ones((h, w, 3)) * (1 + .06 * f1 + .05 * f2 + .04 * f3 + .035 * f4)[..., None]; H = .0012 * f3 + .001 * f4; jx, jy = np.array([-7.85, -3.35, 1.15, 5.65]), 0.
    pano = np.searchsorted(jx, x) + 5 * (y > jy); col *= np.array([1.02, .9, 1.06, .95, 1.1, .93, 1.05, .97, .88, 1.03])[pano][..., None]
    pi = gf(g.random((h, w)), 1.2); pi = (pi - pi.mean()) / pi.std(); gas = np.clip(f1 * .6 + f2 * .7 - .5, 0, 1); col = mez(col, np.clip(pi - 1.2, 0, 1) * gas, S(160, 154, 138)); col = mez(col, np.clip(-pi - 1.3, 0, 1) * gas, S(62, 60, 52)); H += .0015 * np.clip(pi, -2, 2) * gas      # lechada gastada: asoma el arido
    col = mez(col, np.clip(r(.8) * .7 + f2 * .5 - .35, 0, 1) * .55, S(74, 78, 62)); col = mez(col, np.clip(r(.6) + .5 * f3 - 1.1, 0, 1) * .5, S(148, 142, 124))                                             # verdin y zonas claras
    j = np.minimum(np.abs(x[..., None] - jx).min(-1), np.abs(y - jy)); roto = np.clip(f2 * .6 + f3 * .5 - .55, 0, 1) * np.exp(-(j / .16) ** 2); col = mez(col, roto * 1.6, S(84, 78, 64)); H -= .012 * np.clip(roto * 1.6, 0, 1)
    a, b = grietas(g, 13, 4, h, w, m); q = np.clip(a * 1.2, 0, 1); jj = np.exp(-(j / .02) ** 2); col = mez(col, b * .5, S(78, 74, 58)); col = mez(col, np.maximum(q, jj) * .85, S(44, 41, 32)); H -= .012 * np.maximum(q, jj)
    for i in range(4):
        for k, yy in enumerate(d.FILAS):
            for dx, rr, fu in ((0, .22, 1), (d.FILTRO, .42, .8)):                                       # bomba y filtro: cerco de la bancada, pernos y oxido escurrido hacia la plataforma
                px = -d.LOSA[0] / 2 + d.BOMBA0 + .3 + d.PASO * i + dx; u, v = x - px, y - yy; R = np.hypot(u, v); L_ = np.maximum(np.abs(u), np.abs(v)); la = rr + .24; ro_ = np.clip(.55 + .55 * f2 + .4 * f3 + g.uniform(-.9, .15), 0, 1); col = mez(col, np.clip((la - L_) / .05, 0, 1) * .28 * ro_, S(136, 130, 114) if g.random() < .4 else S(74, 72, 60)); col = mez(col, np.exp(-((L_ - la - .012 * f3) / .02) ** 2) * .55 * ro_, S(56, 50, 40))
                ox = g.uniform(0, .6) * fu; col = mez(col, np.exp(-(R / (rr * (1 + .25 * f2))) ** 2) * np.clip(.4 + .5 * f2 + .4 * f3, 0, 1) * .75 * ox, S(84, 60, 42)); vv = -(v - .1); col = mez(col, np.exp(-((u + .03 * f1) / (.07 + .04 * f2 ** 2)) ** 2) * np.clip(vv / .12, 0, 1) * np.exp(-np.clip(vv, 0, 9) / .5) * .5 * ox, S(92, 66, 46))
                for sx in (-1, 1):
                    for sy in (-1, 1): z = np.hypot(u - sx * (la - .09), v - sy * (la - .09)); p_ = g.random(); col = mez(col, np.exp(-(z / .02) ** 2) * .9 * (p_ > .25), S(52, 36, 26)); col = mez(col, np.exp(-(z / .07) ** 2) * .35 * p_, S(92, 62, 42)); H += .008 * (z < .015) * (p_ > .25)
        for (px, yy, rr) in ((g.uniform(-8, 8), g.uniform(-4, 4), g.uniform(.3, .8)),): col = mez(col, np.exp(-(np.hypot(x - px, y - yy) / rr) ** 4) * (.35 + .15 * f2), S(58, 54, 46))                    # manchas viejas de combustible
    bo = np.minimum(d.LOSA[0] / 2 - np.abs(x), d.LOSA[1] / 2 - np.abs(y)); col = mez(col, np.clip(1 - (bo - .06 * f2) / .22, 0, 1) * .75, S(98, 88, 64))
    dens = np.clip(np.exp(-(j / .07) ** 2) * np.clip(.35 + f2 * .5, 0, 1) + b * 1.2 * (f1 > .1) + np.clip(1 - bo / .3, 0, 1) * np.clip(.4 + .5 * f2, 0, 1), 0, 1); br, al = briznas(g, 60000, h, w, m, PAJA, dens, .13); col = mez(col, al, br); H += .006 * al
    return col, .92 + .03 * f2, H


def guarda(out, cuales=('Firme', 'Losa', 'Borde_Malla')):
    for k in cuales:
        if k == 'Borde_Malla': col, al, ro, H = borde(); m = N / BL
        else: (col, ro, H), al, m = {'Firme': firme, 'Losa': losa}[k](), None, N / TF if k == 'Firme' else 4096 / d.LOSA[0]
        a = np.clip(col, 0, 1); a = a if al is None else np.dstack([a, al])
        for s, t in (('ALBD', a), ('COMP', np.dstack([np.ones_like(ro), ro, 0 * ro])), ('NORM', norm(H, m))): Image.fromarray((np.clip(t, 0, 1) * 255 + .5).astype('uint8')).save(f'{out}/LETO_JP_{k}_{s}.png', optimize=True)
        print(k, a.shape, 'color medio', (a[..., :3].reshape(-1, 3).mean(0) * 255).round(1))


def planta():
    """Poligono de todos los firmes y lista de roderas. Los caminos se abren al llegar a otro pavimento, con las esquinas redondeadas."""
    from shapely.geometry import LineString, Polygon, box
    from shapely.ops import unary_union as une
    F, T = [], []; L = {p: a - d.LARGO[n] / 2 for p, (n, a) in d.RECINTO.items()} | {p: a - d.LOSA[0] / 2 for p, a in d.VACIA.items()}
    for t, an, P in c.CAMINOS:
        if t in 'AG': F.append(LineString(c.curva(P) if (t, an, P) not in c.ACCESOS.values() else P).buffer(an / 2, cap_style=2, join_style=2))
        elif t == 'T': T.append((an, P))
    for p, (t, an, P) in c.ACCESOS.items(): F.append(box(P[0][0] - c.SALIENTE.get(p, an / 2), -250.8, L[p] + .4, -245.5))
    calle = box(-3000, -310, 3000, -296); pista = box(-3000, -35, 3000, 0); g = une(F + [calle, pista]); g = g.buffer(6.5, join_style=1, quad_segs=5).buffer(-6.5, join_style=1, quad_segs=5).difference(une([box(-3000, -310, 3000, -298.5), box(-3000, -31.5, 3000, 0)]))
    g = g.intersection(une(F).buffer(12)); return une([g] + [Polygon(P) for _, P in c.FIRMES]).buffer(0).simplify(.04), T


def mallas(out):
    import bpy, campo
    from shapely.geometry import box
    from shapely.geometry.polygon import orient
    from mathutils import Vector as V
    from mathutils.geometry import tessellate_polygon
    G, T = planta(); bpy.ops.wm.read_factory_settings(use_empty=True); mf, mb = bpy.data.materials.new('LETO_JP_Firme'), bpy.data.materials.new('LETO_JP_Borde_Malla'); mf['detalle'] = 'LETO_JP_Campo_Detalle'; mf['detalle_uv'] = TF / campo.T; Z = {}; L = []
    X0, PA, XM = -1880, 200, -166; caja = lambda a, x: (int((a - X0) // PA), int(x > XM))
    uvc = lambda a, x: next(((a - f[0]) / TF, 1 - (i * campo.FR + campo.X1 - x) / TF) for i, f in enumerate(campo.FRANJA) if (f[1] - 4 <= a <= f[2] + 4 and campo_de(a, x) == campo.CAMPO[i]))
    from shapely.geometry import Polygon, Point; CP = [Polygon(q) for q in c.CAMPOS]; campo_de = lambda a, x: min(range(3), key=lambda i: CP[i].distance(Point(a, x)))
    def pon(k, P, uv, mat): z = Z.setdefault(k, ([], [], [], [])); i = len(z[0]); z[0].extend(P); z[1].append(tuple(range(i, i + len(P)))); z[2].append(uv); z[3].append(mat)
    for i in range(12):
        for j in (0, 1):
            q = G.intersection(box(X0 + i * PA, -300 if j == 0 else XM, X0 + (i + 1) * PA, XM if j == 0 else -30))
            for p in getattr(q, 'geoms', [q]):
                if p.geom_type != 'Polygon' or p.area < .05: continue
                p = orient(p); R = [list(r.coords)[:-1] for r in (p.exterior, *p.interiors)]; W = [w for r in R for w in r]; ce = p.representative_point(); fr = next(n for n, f in enumerate(campo.FRANJA) if f[1] - 4 <= ce.x <= f[2] + 4 and campo_de(ce.x, ce.y) == campo.CAMPO[n])
                for t in tessellate_polygon([[V((*w, 0)) for w in r] for r in R]):
                    P = [W[n] for n in t]; ar = (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]); P = P if ar > 0 else P[::-1]
                    if abs(ar) > 2e-3: pon((i, j), P, [((a - campo.FRANJA[fr][0]) / TF, 1 - (fr * campo.FR + campo.X1 - x) / TF) for a, x in P], 0)
    def tira(P, o0, o1, v0, v1, cierra):               # tira a lo largo de una linea, de o0 a o1 metros a su derecha
        P = np.array(P, float); n = len(P); Q = np.concatenate([P[-1:], P, P[:1]]) if cierra else np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); D = np.diff(Q, axis=0); l = np.linalg.norm(D, axis=1); D /= l[:, None]; M = np.c_[D[:, 1], -D[:, 0]]; B = M[:-1] + M[1:]; B /= np.maximum((B * M[1:]).sum(1), .7)[:, None]
        s = np.concatenate([[0], np.cumsum(l[1:-1] if not cierra else l[1:])]); k = max(1, round(s[-1] / BL)) / s[-1] if cierra else 1 / BL; I, E = P + B * o0, P + B * o1; m = n if cierra else n - 1
        for i in range(m): j = (i + 1) % n; ce = P[i]; q = [I[i], E[i], E[j], I[j]]; u0, u1 = s[i] * k, s[i + 1] * k; pon(caja(*ce), [tuple(w) for w in q], [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], 1)
    parte = lambda P, m: [tuple(np.array(a) + (np.array(b) - a) * t / k) for a, b in zip(P, P[1:]) for k in [max(1, math.ceil(math.dist(a, b) / m))] for t in range(k)]
    for p in getattr(G, 'geoms', [G]):
        for r in (orient(p).exterior, *orient(p).interiors): tira(parte(list(r.coords), 12), -DENTRO, BA - DENTRO, 1, .5, True)          # el exterior, en sentido contrario al reloj: la hierba queda a la derecha
    for an, P in T: tira(parte(P, 12) + [P[-1]], -1.3, 1.3, .5, 0, False)
    for n, ((i, j), (vv, ff, uu, mm)) in enumerate(sorted(Z.items()), 1):
        A = np.array(vv); ca, cx = (A.min(0) + A.max(0)) / 2; assert np.ptp(A[:, 0]) < 226 and np.ptp(A[:, 1]) < 148, np.ptp(A, 0); me = bpy.data.meshes.new('f'); me.from_pydata([(a - ca, x - cx, .002 * mm_) for (a, x), mm_ in zip(vv, [m for f, m in zip(ff, mm) for _ in f])], [], ff); me.materials.append(mf); me.materials.append(mb); l = me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('material_index', mm)
        for f, u in zip(me.polygons, uu):
            for k, q in zip(f.loop_indices, u): l.data[k].uv = q
        import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.normal_update(); assert all(f.normal.z > 0 for f in bm.faces) or not print('del reves', sum(f.normal.z <= 0 for f in bm.faces)); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(f'LETO_JP_Firme_{n}_LOD00', me); bpy.context.scene.collection.objects.link(o); L.append((n, ca, cx, len(me.polygons)))
    bpy.ops.wm.save_as_mainfile(filepath=out + '/blender/leto_depositos_firme.blend', compress=True); exp = compile(open(out + '/reference/tools/3d/exportar.py', encoding='utf-8').read(), 'exportar', 'exec')
    for k, *_ in L: sys.argv = ['x', '--', out, f'LETO_JP_Firme_{k}', '0']; exec(exp, {'__name__': '__main__'})
    with open(out + '/reference/tools/depositos_firme.txt', 'w', encoding='utf-8', newline='\n') as f: f.write('# trozo de firme|a|x del centro, en metros de runway.py. Lo escribe blender/leto_depositos/firmes.py\n' + ''.join(f'{k}|{a:.3f}|{x:.3f}\n' for k, a, x, _ in L))
    print('trozos', len(L), 'triangulos', sum(q[3] for q in L), 'firme m2', round(G.area))


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); que = sys.argv[2] if len(sys.argv) > 2 else 'todo'
    if que in ('Firme', 'Losa', 'Borde_Malla'): guarda(out + '/blender/textures', (que,)); sys.exit()                # una sola
    if que != 'mallas': guarda(out + '/blender/textures')
    if que != 'texturas': mallas(out)
