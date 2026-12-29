"""Lay out the ground of the plot of the engine test hangars and write it to motores_suelo.txt, which motores.py places.

    python reference/tools/motores_trazado.py

Metres in the frame of the tower (see motores_datos.py). Measured on aerial images of 2026, within 1 m: outlines of streets, yards, slabs and tracks, and the zebra crossing.
Made up, with a fixed seed: the place of every joint, crack, stain, patch and wheel mark. All priorities are negative: they stay below the author's ground, which shows where they cross.
The kerbs (LETO_PTN_Bordillo_3 and _1, pieces of 3 and 1 m) go to motores_bordillos.txt: they are only along the grass, never where another pavement joins.
Each row: name|material (P concrete, N asphalt)|red green blue|priority|opacity (1: not seen, it only takes the vegetation away)|falloff|turned|x y x y ...
"""
import math, os, random

from tower_parking import STREET_C, box, inside

R = random.Random(12)
VIEJO, HORM, GRAVA, TIERRA, JUNTA, HIERBAJO = (101, 105, 106), (128, 120, 110), (126, 113, 95), (92, 79, 60), (62, 53, 43), (74, 68, 46)
FILAS, DUROS, TIERRAS = [], [], []


def pon(nombre, mat, color, nivel, op, borde, pts, giro=0):
    FILAS.append("|".join((nombre, mat, "%d %d %d" % tuple(color), str(nivel), str(op), str(borde), str(giro), " ".join("%.2f %.2f" % tuple(p) for p in pts))))


# ---- geometry
def cinta(eje, w):
    """outline of a road from its axis; w = width or list of widths"""
    w = w if isinstance(w, (list, tuple)) else [w] * len(eje); a, b = [], []
    for i, p in enumerate(eje):
        q, r = eje[max(0, i - 1)], eje[min(len(eje) - 1, i + 1)]; L = math.dist(q, r); n = -(r[1] - q[1]) / L, (r[0] - q[0]) / L
        a.append((p[0] + n[0] * w[i] / 2, p[1] + n[1] * w[i] / 2)); b.append((p[0] - n[0] * w[i] / 2, p[1] - n[1] * w[i] / 2))
    return a + b[::-1]


def suave(eje, n=4):
    """curve through the points (Catmull-Rom)"""
    P = [eje[0]] + list(eje) + [eje[-1]]; out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n):
            t = i / n; out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out + [tuple(eje[-1])]


def area(P): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2


def desplaza(eje, d):
    out = []
    for i, p in enumerate(eje):
        q, r = eje[max(0, i - 1)], eje[min(len(eje) - 1, i + 1)]; L = math.dist(q, r) or 1; out.append((p[0] - (r[1] - q[1]) / L * d, p[1] + (r[0] - q[0]) / L * d))
    return out


def corta(P, eje, v):
    """stretches of the line axis = v (0: x, 1: y) inside the outline"""
    o = 1 - eje; c = sorted(a[o] + (b[o] - a[o]) * (v - a[eje]) / (b[eje] - a[eje]) for a, b in zip(P, P[1:] + P[:1]) if (a[eje] > v) != (b[eje] > v))
    return [(p, q) for p, q in zip(c[::2], c[1::2]) if q - p > .6]


def raya(a, b, w):
    L = math.dist(a, b); n = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2
    return [(a[0] + n[0], a[1] + n[1]), (a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1]), (b[0] + n[0], b[1] + n[1])]


def mancha(x, y, rx, ry, n=11, k=.28): a0 = R.uniform(0, 6); P = [(x + rx * (1 + R.uniform(-k, k)) * math.cos(a0 + 6.2832 * i / n), y + ry * (1 + R.uniform(-k, k)) * math.sin(a0 + 6.2832 * i / n)) for i in range(n)]; Q = P[-1:] + P + P[:2]; return [tuple(.5 * (2 * b[c] + (d[c] - a[c]) * t + (2 * a[c] - 5 * b[c] + 4 * d[c] - e[c]) * t * t + (3 * b[c] - a[c] - 3 * d[c] + e[c]) * t ** 3) for c in (0, 1)) for a, b, d, e in zip(Q, Q[1:], Q[2:], Q[3:]) for t in (0, 1 / 3, 2 / 3)]
def dentro(P, m=.6):
    x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
    for _ in range(200):
        c = R.uniform(x0, x1), R.uniform(y0, y1)
        if all(inside((c[0] + dx, c[1] + dy), P) for dx, dy in ((m, 0), (-m, 0), (0, m), (0, -m))): return c
    return None


def roto(P, k=.32, paso=.55):
    """the outline P broken by hand: no straight side is left; k = how far it goes in and out, in metres"""
    P = P if area(P) > 0 else P[::-1]; S = random.Random(round(P[0][0] * 97 + P[0][1] * 31)); out, w = [], 0.
    for a, b in zip(P, P[1:] + P[:1]):
        L = math.dist(a, b); m = max(1, round(L / paso)); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        for i in range(m):
            t = i / m; w = max(-1., min(1., w * .86 + S.uniform(-.5, .5))); d = k * (w + S.uniform(-.35, .35)) * min(1., min(t, 1 - t) * L + .25); out.append((a[0] + (b[0] - a[0]) * t + u[1] * d, a[1] + (b[1] - a[1]) * t - u[0] * d))
    return out


# ---- pieces
def suelto(nombre, color, P, nivel=-59, mat="P", k=.34, tonos=1.):
    """bare earth, gravel or rubble: solid, with a broken outline and its own tones. No blurred edge: grass and stones cover it (LETO_PTN_Borde)"""
    Q = roto(P, k) if k else P; pon(nombre, mat, color, nivel, 255, .04, Q); TIERRAS.append((nombre, Q)); a = abs(area(Q))
    for _ in range(round(tonos * min(14, 2 + int(a / 22)))):
        c = dentro(Q, .5)
        if c: t = R.choice((.80, .87, .93, 1.09, 1.16)); q = R.uniform(.5, min(2.8, .4 + a ** .5 / 5)); m = next((m for m in (roto(mancha(*c, q * z, q * z * R.uniform(.45, .9)), .10, .4) for z in (1., .75, .5, .3)) if all(inside(p, Q) for p in m)), None); m and pon(nombre + " tono", mat, tuple(min(255, round(v * t)) for v in color), nivel + 1, R.randint(90, 190), .10, m)


def losa(nombre, P, mat, color, nivel=-57, junta=None, tonos=0, grietas=0, manchas=0, parches=0, borde=0, gasto=True, giro=0, hierba=0.):
    """a paved ground with its slabs and wear. junta = (step in x, step in y, width, opacity, offset x, offset y); hierba = share of the joints with weeds"""
    pon(nombre, mat, color, nivel, 255, borde, P, giro); DUROS.append((nombre, P, gasto)); x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); cl = lambda c, k: tuple(max(0, min(255, round(v * k))) for v in c)
    if junta:
        dx, dy, w, op, ox, oy = junta
        for _ in range(tonos):                                                 # whole slabs of another tone
            c = dentro(P, 1.)
            if not c: continue
            i, j = math.floor((c[0] - ox) / dx), math.floor((c[1] - oy) / dy); q = box(ox + i * dx, ox + (i + R.choice((1, 1, 2))) * dx, oy + j * dy, oy + (j + 1) * dy)
            if all(inside((a * .98 + c[0] * .02, b * .98 + c[1] * .02), P) for a, b in q): pon(nombre + " tono", mat, cl(color, R.choice((.86, .90, 1.08, 1.13))), -56, R.randint(50, 105), 0, q, giro)
        for e, d, o in ((0, dx, ox), (1, dy, oy)):
            v = o + math.ceil(((x0, y0)[e] - o + .4) / d) * d
            while v < (x1, y1)[e] - .4:
                for p, q in corta(P, e, v):
                    f = (lambda t: (v, t)) if e == 0 else (lambda t: (t, v)); pon("Junta", "N", JUNTA, -54, op, 0, raya(f(p), f(q), w))
                    if hierba and q - p > 3:
                        t = p + R.uniform(0, 4)
                        while t < q - 1:
                            l = R.uniform(1.2, 5.); u = min(q, t + l)
                            if R.random() < hierba: pon("Junta con hierba", "P", HIERBAJO, -54, R.randint(120, 200), .08, raya(f(t), f(u), R.uniform(.12, .24)))
                            t = u + R.uniform(1, 7)
                v += d
    for _ in range(grietas):
        c = dentro(P, .8)
        if not c: continue
        a = R.uniform(0, 6.28); E = [c]
        for _ in range(R.randint(5, 11)):
            a += R.uniform(-.6, .6); l = R.uniform(.5, 1.5); n = (E[-1][0] + l * math.cos(a), E[-1][1] + l * math.sin(a))
            if not inside(n, P): break
            E.append(n)
        if len(E) > 2: pon("Grieta", "N", (54, 48, 40), -54, R.randint(120, 190), 0, cinta(E, [R.uniform(.03, .07) for _ in E]))
    for _ in range(manchas):
        c = dentro(P, 1.4)
        if c: r = R.uniform(.8, 3.4); pon("Mancha", mat, cl(color, R.choice((.74, .80, .86, 1.12, 1.18))), -55, R.randint(36, 80), round(r * .45, 2), mancha(*c, r, r * R.uniform(.5, 1.)), giro)
    for _ in range(parches):
        c = dentro(P, 2.2)
        if c: pon("Parche", "N" if mat == "N" else R.choice("PN"), cl(color, R.uniform(.62, .84)), -55, R.randint(130, 215), .03, box(c[0] - R.uniform(.6, 2), c[0] + R.uniform(.6, 2), c[1] - R.uniform(.5, 1.4), c[1] + R.uniform(.5, 1.4)), giro)


def rodadas(eje, sep=1.55, w=.55, color=(98, 92, 84), op=46, nivel=-55, mat="N"):
    for s in (-1, 1): pon("Rodada", mat, color, nivel, op, round(w * .4, 2), cinta(desplaza(eje, s * sep / 2), w))


def camino(nombre, eje, w, color=GRAVA):
    """gravel track: base, earth edge, pale wheel marks and some grass in the middle"""
    e = suave(eje); suelto(nombre, color, cinta(e, [w * R.uniform(.96, 1.10) for _ in e]), -58, k=.22, tonos=1.5)
    rodadas(e, 1.6, .7, tuple(min(255, round(c * 1.14)) for c in color), 95, -57, "P"); pon(nombre + " centro", "P", (98, 88, 62), -57, 80, .3, cinta(e, .7))
    for _ in range(int(len(e) / 2)): i = R.randrange(1, len(e) - 1); c = e[i]; pon("Bache", "P", (100, 88, 72), -56, R.randint(60, 120), .3, mancha(c[0] + R.uniform(-1, 1), c[1] + R.uniform(-1, 1), R.uniform(.4, 1.3), R.uniform(.3, .8)))


# ==== grass: not painted; these only take away what the simulator grows (the grass is a mesh)
CAMPO = [box(-64.9, 58.2, -42.4, 46.5), box(-64.8, 58.2, -233.6, -42.4), box(58.2, 180, -233.6, -42.6), box(180, 330, -233.6, -28), box(330, 490, -233.6, -28), box(103.4, 176, -28, 47), box(198, 266, -4, 47.4), box(303, 312.4, 0, 47.4), box(339.3, 366, -28, 47.4), box(391, 417.3, -28, 47.4), box(431.3, 446.3, -28, 47.4), box(488.3, 497, -19, 47.4), box(446.3, 490, -28, 13)]
for p in CAMPO: pon("Campo", "P", (86, 83, 42), -82, 1, 0, p)

# ==== asphalt streets
EJE_O = 0
pon("Calle suroeste", "N", VIEJO, -79, 255, 0, [(-74.9, -50.), (-65.1, -50.), (-65.1, -170.), (-64.6, -205.), (-63.8, -214.), (-60.5, -222.5), (-54.5, -229.), (-46., -233.7), (494.3, -233.7), (494.3, -241.5), (-48., -241.3), (-60., -248.), (-66.8, -262.), (-73.6, -262.), (-74.6, -250.), (-80., -243.4), (-93., -241.2), (-93., -233.8), (-81., -231.), (-74.6, -223.), (-72.8, -205.), (-73.4, -180.), (-74.6, -170.), (-74.9, -165.)], 1)
DUROS.append(("Calle suroeste", [(-74.9, -50.), (-65.1, -50.), (-65.1, -170.), (-64.6, -205.), (-63.8, -214.), (-60.5, -222.5), (-54.5, -229.), (-46., -233.7), (494.3, -233.7), (494.3, -241.5), (-48., -241.3), (-60., -248.), (-74.6, -250.), (-93., -241.2), (-93., -233.8), (-81., -231.), (-74.6, -223.), (-72.8, -205.), (-73.4, -180.), (-74.9, -165.)], True))
for i in range(14): k = 1 - (i + .5) / 14; pon("Calle suroeste empalme", "N", tuple(round(a + (b - a) * k) for a, b in zip(VIEJO, STREET_C)), -78, 255, 0, box(-75.05, -65.1, -50 - 2.4 * (i + 1), -50 - 2.4 * i), 1)
for y, r in ((-52.7, 5.), (-112.5, 6.), (-156.5, 6.)):                          # mouths of the streets opposite
    m = 4.3; pon("Boca", "N", VIEJO, -78, 255, 0, [(-74., y + m + r), (-75.6, y + m + r * .45), (-78., y + m + r * .12), (-81., y + m), (-84., y + m), (-84., y - m), (-81., y - m), (-78., y - m - r * .12), (-75.6, y - m - r * .45), (-74., y - m - r)])
    pon("Boca fin", "N", VIEJO, -81, 150, 2.5, box(-88.5, -83., y - m, y + m))
for x0, x1 in ((-26.5, -13.5), (70.5, 82.5), (296., 306.5)): pon("Boca", "P", HORM, -78, 255, 0, [(x0 - 1.8, -241.2), (x1 + 1.8, -241.2), (x1 + .3, -243.), (x1 - .6, -246.), (x1 - 1., -250.5), (x0 + 1., -250.5), (x0 + .6, -246.), (x0 - .3, -243.)]); pon("Boca fin", "P", HORM, -81, 140, 2., box(x0 + 1., x1 - 1., -254., -250.))
CALLE = [(73.4, -42.3), (120., -42.4), (137., -42.4), (143., -41.3), (150., -39.2), (158., -36.6), (168., -35.0), (174., -35.9), (179.5, -38.8), (182.2, -42.4), (182.6, -47.6), (187.6, -47.6), (187.9, -42.), (188.2, -36.), (190., -34.6), (200., -34.3), (222.8, -34.6), (223.2, -28.), (214., -29.2), (196., -29.2), (183., -29.1), (172., -29.0), (165., -29.4), (158., -30.8), (150., -33.6), (143., -35.7), (137.4, -36.0), (73.4, -35.94)]
losa("Calle interior", CALLE, "N", (112, 109, 106), -58, grietas=34, manchas=16, parches=7)
rodadas(suave([(75, -40.6), (120, -40.6), (138, -40.4), (150, -37.6), (160, -34.4), (172, -32.9), (200, -32.6), (222, -32.3)]), 1.6, .6); rodadas(suave([(75, -37.6), (120, -37.7), (138, -37.7), (150, -35.0), (160, -32.0), (172, -30.6), (200, -30.6), (222, -30.4)]), 1.6, .6)
for x in range(76, 134, 6): pon("Trazo", "P", (204, 202, 195), -52, 95, 0, box(x, x + 2, -39.35, -39.25))
for a, b, n in ((-40., 488., 0), ):                                             # road of the south-east: dashed axis, edges and wear
    x = a
    while x < b: pon("Trazo", "P", (204, 202, 195), -74, 120, 0, box(x, x + 3, -237.57, -237.45)); x += 9
    for y in (-234.15, -240.85):
        x = a
        while x < b: l = R.uniform(24, 60); pon("Borde pintado", "P", (196, 194, 186), -74, R.randint(60, 120), 0, box(x, min(b, x + l), y - .06, y + .06)); x += l + R.uniform(0, 5)
    for y in (-235.6, -239.3): rodadas([(a, y), (b, y)], 1.7, .6, (84, 86, 86), 44, -76)
    for _ in range(46): x = R.uniform(a, b); pon("Parche", "N", R.choice(((84, 86, 88), (92, 95, 96), (114, 116, 114))), -75, R.randint(90, 190), .04, box(x, x + R.uniform(1.2, 7), *sorted((R.uniform(-241, -234), R.uniform(-241, -234)))))
    for _ in range(60):
        x, y = R.uniform(a, b), R.uniform(-240.8, -234.2); E = [(x, y)]
        for _ in range(R.randint(4, 9)): E.append((E[-1][0] + R.uniform(.4, 1.6), max(-241., min(-234., E[-1][1] + R.uniform(-.6, .6)))))
        pon("Grieta", "N", (58, 56, 54), -74, R.randint(120, 190), 0, cinta(E, .05))
y = -58.
while y > -218: pon("Trazo", "P", (204, 202, 195), -74, 120, 0, box(-69.9, -69.78, y - 3, y)); y -= 9
for x in (-74.2, -65.5): pon("Borde pintado", "P", (196, 194, 186), -74, 95, 0, box(x - .06, x + .06, -168, -52))
for x in (-72.2, -67.6): rodadas([(x, -56), (x, -205)], 1.7, .6, (84, 86, 86), 44, -76)
for _ in range(16): y = R.uniform(-200, -60); x = R.uniform(-73, -68); pon("Parche", "N", R.choice(((84, 86, 88), (92, 95, 96), (114, 116, 114))), -75, R.randint(90, 180), .04, box(x, x + R.uniform(1, 3), y, y + R.uniform(1.5, 6)))

# ==== yard of the building with the lookout
T1 = (135, 126, 116)
losa("Patio mirador", [(62.86, -29.2), (79.8, -29.2), (79.8, -36.05), (137.5, -36.05), (137.5, 27.9), (62.9, 27.9)], "P", T1, -57, (5.9, 6.1, .06, 120, 62.9, -36.), tonos=52, grietas=26, manchas=44, parches=5)
losa("Aparcamiento mirador", [(66.4, -34.4), (73.4, -34.4), (73.4, -29.), (66.4, -29.)], "P", (140, 132, 121), -57, manchas=3); pon("Arranque plazas", "P", (140, 132, 121), -57, 255, 0, box(66.4, 73.4, -29.3, -28.9))
rodadas(suave([(64.5, -26), (80, -26.6), (96, -27.4), (110, -25.6), (119, -20.5), (124, -12), (126, 0), (126, 24)]), 1.7, .7, (84, 78, 72), 60, -55, "P"); rodadas(suave([(66, 25), (90, 24), (112, 24.5), (126, 20), (130, 8), (131, -14), (131, -34)]), 1.7, .7, (92, 86, 78), 44, -55, "P")
for i in range(11): pon("Cebra", "P", (214, 211, 203), -52, R.randint(165, 215), 0, box(122.6 + i * 1.05, 123.12 + i * 1.05, 3.9, 6.5))
for i in range(7): pon("Rayado", "P", (214, 211, 203), -52, 170, 0, [(131.6 + i * .95, -35.6), (131.8 + i * .95, -35.6), (137.1, -30.3 - i * .95 - .2 + 0), (137.1, -30.3 - i * .95)] if i < 5 else [(131.6 + i * .95, -35.6), (131.8 + i * .95, -35.6), (137.1, -35.6 + (5.5 - i * .95) - .2), (137.1, -35.6 + (5.5 - i * .95))])
for x in (66.4, 68.7, 71.05, 73.4): pon("Plaza", "P", (204, 202, 195), -52, 150, 0, box(x - .05, x + .05, -34.2, -29.4))
ROTA = roto([(104., 46.), (106., 41.6), (112, 40.6), (121, 40.8), (122, 39.9), (131, 40.2), (140.4, 40.), (141., 44.6), (134, 46.1), (133, 43.4), (122, 43.2), (116, 47.)], .30, .7); losa("Losa rota", ROTA, "P", (139, 130, 118), -58, (4.6, 3.3, .09, 150, 104.8, 38.6), grietas=11, manchas=6, hierba=.7)      # remains of an old slab beside the apron, broken all around
suelto("Senda roja", (122, 98, 80), [(151.6, -14.6), (156.8, -16.2), (158.6, -23.), (160.2, -30.2), (154.6, -32.), (153.4, -25.)])

# ==== scrap yard
CHAT = [(176.6, 25.2), (197.7, 25.2), (198.6, 16.6), (213., 15.2), (212.6, -3.), (193.2, -5.6), (191.6, -16.8), (193.4, -29.4), (183.2, -29.4), (183.4, -6.), (173.6, -2.6), (164., -1.6), (164., 17.), (176.6, 17.2)]
losa("Patio chatarra", CHAT, "P", (136, 126, 113), -57, (6.2, 5.4, .06, 95, 176.6, -.4), tonos=16, grietas=16, manchas=34, parches=3, hierba=.25)
suelto("Escombro", (112, 97, 78), [(171.5, -4.), (184., -5.), (184., -26.), (174., -27.5), (176., -14.)]); suelto("Escombro", (104, 92, 72), [(193., -5.), (214., -3.), (213., -14.), (202., -28.), (193., -28.)])
for _ in range(26): x, y = R.uniform(172, 210), R.uniform(-25, 16); pon("Resto", "P", R.choice(((92, 62, 46), (84, 78, 70), (150, 142, 128))), -54, R.randint(60, 130), .4, mancha(x, y, R.uniform(.4, 2.), R.uniform(.3, 1.2)))

# ==== large yard of slabs and the one of the long shed
GRAN = [(223., -41.4), (309., -41.6), (312.35, -44.6), (312.35, -10.4), (306.8, -10.2), (274.6, -9.8), (274.6, 17.4), (264.5, 17.4), (262.6, 14.), (262.2, -3.4), (227.2, -3.6), (227., -13.), (224.6, -18.), (225., -26.8), (222.7, -28.2)]
losa("Gran patio", GRAN, "P", (131, 121, 109), -57, (12.6, 3.8, .07, 135, 223., -41.4), tonos=60, grietas=60, manchas=46, parches=6, hierba=.32)
LARGA = [(309., -41.6), (313., -48.6), (339.2, -48.8), (339.3, -6.6), (312.3, -6.6), (312.3, -41.6)]
losa("Patio cobertizo", LARGA, "P", (134, 125, 115), -57, (9., 6.1, .06, 110, 312.3, -48.8), tonos=14, grietas=14, manchas=20, parches=2, hierba=.15)
suelto("Entre naves", (120, 108, 92), box(306.4, 312.6, -10.4, 18.)); suelto("Entre naves", (112, 100, 82), box(244.4, 262., -4., 3.6)); losa("Frente de la nave", [(227.2, -3.8), (245., -3.7), (245.2, 3.8), (227.2, 3.8)], "P", (128, 118, 106), -58, (5.2, 3.7, .06, 120, 227.2, -3.7), tonos=8, grietas=6, manchas=9, hierba=.2); suelto("Junto a la nave", (112, 98, 78), [(219., 20.), (227.8, 19.), (227.8, 2.), (222., 4.), (219.6, 12.)])      # the slab reaches the gates
rodadas(suave([(270., 16.), (268., 2.), (266., -10.), (258., -20.), (240., -28.), (224., -30.8)]), 1.8, .7, (96, 88, 78), 55, -55, "P"); rodadas(suave([(224., -32.6), (260., -32.), (300., -32.4), (322., -36.), (326., -46.)]), 1.8, .7, (96, 88, 78), 50, -55, "P")
pon("Arqueta", "P", (150, 142, 130), -55, 230, 0, box(306., 308.6, -45.6, -42.))
suelto("Orla patio", (104, 90, 68), box(222., 309., -43.4, -41.))

# ==== hangar 2
losa("Patio hangar 2 oeste", [(351.2, 17.4), (357.8, 17.4), (357.8, -14.), (351.6, -10.), (350.2, -9.), (345.2, -9.), (345.2, 1.6), (350.4, 1.8), (350.4, 14.)], "P", (138, 128, 114), -57, (6.6, 5.2, .06, 100, 351.2, -9.), tonos=6, grietas=5, manchas=8)
losa("Patio hangar 2 sur", [(357.8, -13.), (388.4, -13.), (388.4, -19.2), (392.4, -20.9), (402., -26.), (395.8, -30.8), (384.4, -22.4), (369., -22.2), (363.6, -20.2), (357.8, -14.4)], "P", (142, 130, 112), -57, (5.1, 4.6, .06, 105, 368., -22.2), tonos=8, grietas=6, manchas=10)
losa("Solar almacen", [(361.8, -24.4), (367.6, -24.4), (367.6, -41.6), (361.8, -41.6)], "P", (124, 114, 100), -57, (5.8, 4.3, .06, 110, 361.8, -41.6), grietas=4, manchas=5, hierba=.5); suelto("Suelo almacen", (106, 92, 72), box(348.2, 371.3, -43.8, -24.4))

# ==== the pavement of the apron reaches the gates (same surface, tiling and tone as the author's, which ends 1.3 to 2 m before the walls)
losa("Umbral hangar 1", [(274.2, 13.4), (306.8, 13.4), (306.8, 18.4), (303., 24.), (303., 17.6), (274.2, 17.6)], "P", (140, 131, 121), -57, (6.1, 9., .05, 105, 274.2, 9.), tonos=4, grietas=4, manchas=8)
losa("Umbral hangar 2", box(357.6, 393.2, 13.4, 17.6), "P", (140, 131, 121), -57, (6.1, 9., .05, 105, 357.6, 9.), tonos=4, grietas=4, manchas=8)
for x0, x1, y, w in ((276.6, 305.6, 16.68, .31), (369.1, 390.6, 16.13, .62)):       # footing of the door rail in front of the leaves: darker, with the guide, its grease and the joint with the slab
    pon("Zapata del carril", "P", (116, 109, 99), -50, 240, 0, box(x0, x1, y - .2, y + w)); pon("Junta de zapata", "N", JUNTA, -48, 210, 0, box(x0, x1, y + w - .02, y + w + .03))
    pon("Grasa del carril", "N", (58, 52, 46), -49, 120, .06, box(x0, x1, y - .1, y + .20)); pon("Carril", "N", (72, 68, 64), -48, 240, 0, box(x0, x1, y + .06, y + .12))
losa("Frente rojiblanca", roto(box(149.8, 156., .8, 6.4), .16, .8), "P", (132, 123, 111), -57, (3.1, 2.8, .06, 120, 149.8, .8), grietas=3, manchas=4, hierba=.4); losa("Losa caseta", box(163.6, 170.4, -6.6, .4), "P", (132, 123, 111), -57)

# ==== engine test hangars
losa("Paso", [(417.3, -18.4), (431.3, -18.4), (432.2, -25.4), (409.4, -25.8), (413.6, -22.8), (416.4, -20.6)], "P", (130, 121, 111), -57, (7., 6., .06, 110, 417.3, -30.4), grietas=6, manchas=6)
MS = [(395.4, -30.8), (401.6, -26.), (409.4, -25.6), (432.2, -25.2), (432.4, -58.8), (434., -60.2), (441., -70.4), (441., -75.4), (434., -75.6), (433.6, -86.2), (426.6, -86.4), (426.6, -88.6), (383.2, -88.7), (383.2, -60.2), (383.5, -57.), (390.9, -47.6), (391., -41.), (393., -35.4)]
losa("Patio motores S", MS, "P", (137, 128, 117), -57, (7.4, 6.2, .06, 105, 396.6, -58.6), tonos=30, grietas=22, manchas=34, parches=3)
losa("Patio motores N", [(446.3, 13.), (488.3, 13.), (483.2, -13.6), (452.6, -13.6), (441., -13.2), (441., -2.4), (437., -2.2), (433.4, -4.6), (431.2, -7.), (431.2, 9.4), (435., 6.2), (446.3, 5.4)], "P", (133, 124, 113), -57, (7.2, 5.2, .06, 105, 431.2, -13.6), tonos=8, grietas=10, manchas=14, hierba=.3)
pon("Losa oscura", "N", (104, 96, 86), -56, 200, .05, box(389.2, 395.4, -67.6, -61.4)); pon("Escape", "N", (70, 66, 62), -55, 60, 2.2, mancha(411.4, -52., 7., 5.)); pon("Escape", "N", (70, 66, 62), -55, 55, 2.2, mancha(468., 26., 7., 6.)); pon("Arqueta", "N", (58, 52, 48), -53, 235, 0, box(410.7, 412.2, -41.4, -40.6)); pon("Arqueta", "N", (62, 56, 50), -53, 235, 0, box(467.2, 468.2, 31.4, 32.8))
for ox, oy in ((468., 0.), (411.4, -72.9)):                                    # door rails in front, footing of the tube and burnt earth behind the deflector
    pon("Losa del tubo", "P", HORM, -57, 255, 0, box(ox - 3.4, ox + 3.4, oy - 37., oy - 13.)); DUROS.append(("tubo", box(ox - 4.4, ox + 4.4, oy - 45.6, oy - 13.), True)); pon("Losa del deflector", "P", (118, 110, 100), -57, 255, 0, box(ox - 4.4, ox + 4.4, oy - 45.6, oy - 36.)); pon("Quemado", "P", (62, 54, 44), -59, 150, 2.6, mancha(ox, oy - 48.6, 6.5, 4.6)); pon("Goteo", "N", (66, 60, 54), -55, 90, 1., mancha(ox + 1., oy - 33., 1.4, 3.))
    for x, y, r in ((-4., 21., 1.4), (6., 17., 1.), (-8., 27., 2.)): pon("Aceite", "N", (54, 48, 42), -55, 85, round(r * .4, 2), mancha(ox + x, oy + y, r, r * .7))
rodadas(suave([(424., 20.), (424., -14.), (420., -26.), (412., -38.), (411.4, -52.)]), 1.8, .7, (90, 83, 75), 60, -55, "P"); rodadas(suave([(429., 0.), (424., -12.), (412., -24.), (398., -26.), (386., -20.)]), 1.7, .7, (90, 83, 75), 50, -55, "P")
losa("Losa gemelas", box(469.4, 483.4, -70.4, -61.6), "P", (124, 115, 102), -57, manchas=3, hierba=0); losa("Losa caseta", box(341.2, 348.6, -16.6, -11.), "P", (130, 121, 108), -57); losa("Losa caseta", box(264.6, 272., -40.6, -35.8), "P", (134, 125, 114), -57)

# ==== building with the blue roof
suelto("Tierra azul", (106, 92, 74), [(137., -52.6), (144., -52.8), (147., -60.), (182., -60.), (190.6, -54.), (190.6, -94.2), (136.8, -94.2)])
losa("Patio azul", [(149., -61.6), (173.8, -61.6), (175.4, -69.6), (180.6, -72.4), (180.6, -82.), (181., -93.6), (150.6, -93.6), (150.6, -76.), (149., -75.4)], "P", (138, 128, 114), -57, (5.2, 6.4, .06, 115, 149., -75.4), tonos=7, grietas=9, manchas=12, hierba=.35)
P = cinta(suave([(185.1, -47.2), (185.2, -54.), (184., -61.), (181., -67.), (176.4, -71.), (173., -72.4)]), 5.); losa("Rampa azul", P, "P", (134, 125, 113), -57, manchas=5, grietas=4)
P = cinta(suave([(140.2, -42.), (140., -52.), (140.4, -64.), (143., -72.), (150., -73.)]), [5., 5.4, 5.6, 6., 6., 5.6, 5.2, 5., 5.4, 5.8, 6., 6., 6., 6., 6., 6., 6.][:17]); suelto("Entrada azul oeste", GRAVA, P, -58, k=.2); rodadas(suave([(140.2, -43.), (140., -52.), (140.4, -64.), (143., -72.)]), 1.6, .6, (146, 133, 114), 90, -57, "P")
for c in (box(155.6, 161.6, -100.6, -95.4), box(166.4, 172.6, -100.6, -94.8), box(179.8, 184.4, -108.6, -104.2)): losa("Losa caseta", c, "P", (136, 126, 113), -57)

# ==== tracks
camino("Camino del campo", [(186., -43.), (195., -47.4), (205., -50.4), (215., -56.), (225., -63.8), (235., -70.4), (245., -76.4), (255., -80.8), (265., -84.), (280., -87.4), (295., -90.2), (306., -91.4)], 4.6)
camino("Camino de motores", [(317.4, -48.), (318.6, -57.), (323.6, -67.), (331., -77.), (338., -85.), (346., -92.), (355., -98.), (365., -103.2), (380., -110.4), (395., -117.4), (405., -120.8), (415., -122.2), (425., -122.8), (435., -125.2), (447., -129.4), (460., -133.8), (475., -138.4), (486., -142.), (498.5, -145.)], 4.7)
camino("Camino de tierra", [(434., -21.), (437.4, -30.), (440., -39.), (442., -48.), (444.4, -58.), (447., -66.), (451.4, -73.), (458., -80.6), (465., -90.), (472., -99.), (480., -107.4), (488., -116.6), (493., -124.6), (496., -131.), (499., -138.)], 3.1, (118, 102, 80))
VA = roto([(455., -130.), (470., -134.4), (486., -138.6), (492., -134.), (498.2, -132.), (498.2, -152.), (491., -147.6), (478., -142.), (462., -137.4)], .4); VB = roto([(304., -88.8), (325., -88.6), (348., -90.4), (352., -97.), (340., -97.4), (318., -96.2), (303., -96.6)], .4)
for P in (VA, VB): losa("Asfalto viejo", P, "N", (108, 101, 97), -57, grietas=14, manchas=10, parches=2)

# ==== ruins: loose slabs
RU = dict(tonos=6, grietas=9, manchas=8, hierba=.75)
losa("Ruina", box(302.6, 314.4, -114.4, -97.8), "P", (138, 127, 112), -57, (4., 5.6, .08, 150, 302.6, -114.4), **RU); losa("Ruina", [(315., -103.6), (335.6, -102.8), (335.4, -113.2), (315., -114.)], "P", (132, 121, 106), -57, (5.1, 3.6, .08, 150, 315., -114.), **RU); losa("Ruina", box(341.8, 347.8, -112.4, -104.2), "P", (140, 129, 113), -57, (2.9, 4.1, .08, 140, 341.8, -112.4), tonos=2, grietas=3, manchas=3, hierba=.5)
losa("Ruina este", [(474.2, -151.4), (479.2, -151.6), (480.8, -161.6), (497.9, -161.6), (497.9, -190.), (492.6, -190.), (492.2, -179.4), (488.4, -179.2), (487., -186.8), (482.2, -186.8), (482., -179.6), (474.2, -179.), (472.6, -185.8), (467., -185.8), (466., -178.8), (459., -178.8), (458.6, -186.2), (453.6, -186.2), (453., -182.4), (446., -182.4), (444.6, -171.2), (452., -169.6), (473.6, -172.)], "P", (126, 113, 98), -57, (5.6, 5.4, .08, 135, 446., -186.2), tonos=18, grietas=22, manchas=26, hierba=.6)
losa("Ruina este", box(465.6, 471.8, -160.2, -151.8), "P", (134, 122, 106), -57, (3.1, 4.2, .07, 130, 465.6, -160.2), tonos=2, grietas=3, manchas=3, hierba=.5); suelto("Escombro", (118, 96, 78), mancha(460., -204., 7.6, 4.4)); suelto("Escombro", (112, 92, 76), mancha(492.5, -203., 3.4, 8.))

# ==== building with three roofs
losa("Losas naranja oeste", box(388.8, 399.9, -205.4, -176.6), "P", (134, 122, 106), -57, (3.4, 3.2, .1, 160, 388.8, -205.4), tonos=16, grietas=8, manchas=10, hierba=.8); losa("Losas naranja este", box(418.5, 429.4, -208.4, -176.6), "P", (134, 122, 106), -57, (3.4, 3.2, .1, 160, 419., -208.4), tonos=16, grietas=8, manchas=10, hierba=.7)
suelto("Tierra naranja", (112, 90, 74), [(400., -176.), (398., -152.), (404., -143.), (416., -136.), (433., -133.), (433., -139.4), (424., -143.), (421., -152.), (424., -176.)]); suelto("Tierra naranja sur", (118, 102, 82), [(399., -213.), (420., -213.), (418., -229.6), (402., -229.6)])
losa("Entrada naranja", [(404.4, -213.6), (413.6, -213.6), (413.8, -229.8), (417.4, -233.75), (402.4, -233.75), (404.2, -229.8)], "P", (130, 119, 104), -57, (3.1, 4.6, .08, 130, 404.4, -233.7), tonos=4, grietas=5, manchas=6, hierba=.5); rodadas(suave([(433., -136.), (424., -138.), (415., -146.), (411., -160.), (409., -174.)]), 1.6, .7, (138, 116, 96), 110, -57, "P")

# ==== gravel car park and weather station
G = [(-62.4, -49.6), (-54., -48.6), (-30., -49.2), (-19., -50.4), (-6., -49.), (0., -50.6), (0.2, -65.2), (-20., -65.6), (-40., -65.2), (-62.6, -65.8)]; suelto("Aparcamiento de grava", (136, 124, 106), G, -58)
for _ in range(26): c = dentro(G, 1.); pon("Mancha", "P", R.choice(((108, 96, 80), (150, 138, 118), (118, 106, 88))), -56, R.randint(50, 110), .8, mancha(*c, R.uniform(1, 3.4), R.uniform(.6, 1.8)))
for x in (-52., -38., -26., -10.): rodadas([(x, -50.5), (x + 1.5, -57.), (x + 8., -61.)], 1.6, .5, (106, 94, 78), 70, -56, "P")
suelto("Entrada grava", (132, 121, 104), [(-64.9, -50.), (-61., -50.4), (-61., -57.), (-64.9, -58.)]); P = cinta([(1.4, -42.4), (1.4, -51.), (2.6, -53.2)], 2.6); pon("Vereda", "P", (138, 128, 113), -57, 255, .1, P); DUROS.append(("Vereda", P, False)); P = cinta([(2., -52.8), (14.2, -57.6), (16.4, -58.2)], 1.5); pon("Vereda", "P", (138, 128, 113), -57, 255, .1, P); DUROS.append(("Vereda", P, False))
for p in (box(16.4, 17.0, -67.6, -56.6), box(27.0, 27.6, -67.6, -56.6), box(17., 27., -57.2, -56.6), box(17., 27., -67.6, -67.)): pon("Bordillo meteo", "P", (142, 132, 116), -57, 240, .04, p)
suelto("Tierra meteo", (100, 88, 66), box(17.2, 26.8, -66.8, -57.4)); losa("Peana meteo", box(23.2, 25.6, -65.4, -62.), "P", (146, 137, 123), -57, gasto=False)

# ==== ditches and paths in the field
for e, w, o in ((suave([(32.4, -48.), (32.2, -90.), (32.8, -130.), (32., -170.), (31.2, -217.)]), 1.7, 150), ([(-61.6, -78.), (-61.2, -130.), (-61., -190.)], 2.2, 95), ([(74., -45.6), (105., -46.), (136., -45.6)], 3.2, 130), (suave([(222., -44.), (260., -43.4), (296., -43.6), (305., -48.), (314., -52.)]), 1.2, 120)): pon("Cuneta", "P", (74, 64, 46), -61, o, round(w * .4, 2), cinta(e, w))
for e, w, o in ((suave([(35.6, -48.), (35.2, -130.), (34.6, -216.)]), 2.6, 90), (suave([(120., -52.), (108., -62.), (96., -74.), (86., -84.)]), 3., 70), (suave([(340., -200.), (347., -185.), (347.6, -165.), (344., -145.)]), 2.4, 46)): pon("Senda", "P", (112, 98, 74), -61, o, round(w * .4, 2), cinta(e, w))
for x, y in ((74., -126.), (86., -156.6), (132., -186.5), (19., -125.5), (150., -122.4)): suelto("Calva", (112, 94, 70), mancha(x, y, 3.4, 1.5), -61, k=.16)

# ==== where things meet
CON_BORDILLO = {"Calle interior", "Patio mirador", "Aparcamiento mirador", "Patio hangar 2 oeste", "Patio hangar 2 sur", "Patio azul", "Rampa azul", "Calle suroeste"}
PAVIMENTO = []                                                                 # every ground a kerb or an earth edge must not run across
BORDILLOS = []


def cortes(P, paso=.25, fuera=.45):
    """walk the outline anticlockwise: point, direction, length walked, and whether another ground is outside at that point"""
    P = P if area(P) > 0 else P[::-1]; out, s0 = [], 0.
    for a, b in zip(P, P[1:] + P[:1]):
        L = math.dist(a, b); m = max(1, round(L / paso)); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        for i in range(m):
            t = (i + .5) / m; c = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; f = c[0] + u[1] * fuera, c[1] - u[0] * fuera
            out.append((c, u, s0 + L * t, any(inside(f, Q) for Q in PAVIMENTO if Q is not P and Q != P and Q[::-1] != P)))
        s0 += L
    return out


# The street between this plot and Ala 45 belongs to ala45_suelo.py, 7 m wide as on the aerial images. It was first laid here, 10 m wide: cede() takes that out and leaves ours where theirs ends.
# What was drawn above for it stays only so that the seed goes on giving the same place to everything else.
SW = "Calle suroeste"
ALA45 = [(-72.9, -50.), (-66., -50.), (-66., -213.2), (-65.5, -221.4), (-65.2, -223.2), (-64.7, -224.8), (-63.9, -226.3), (-62.8, -227.7), (-61.5, -228.9), (-60., -229.8), (-51.5, -233.9), (-51.5, -240.1), (-60.9, -241.7), (-63.1, -242.7), (-64.5, -244.7), (-65.5, -247.2), (-72.9, -247.2)]
SUR = [(-51.5, -233.9), (-45., -233.7), (494.3, -233.7), (494.3, -241.5), (-45., -241.4), (-51.5, -240.1)]


def cede():
    def suya(f):
        v = [float(t) for t in f[7].split()]; return f[0] == SW or f[0] in (SW + " empalme", "Boca", "Boca fin", "Trazo", "Borde pintado", "Rodada", "Parche") and max(v[::2]) < -64.4 and max(v[1::2]) < -43
    FILAS[:] = [f for f in FILAS if not suya(f.split("|"))]; DUROS[:] = [d for d in DUROS if d[0] != SW] + [(SW, SUR, True), ("Calle del Ala 45", ALA45, True), ("Al otro lado", box(-100, -67, -262, 50), False), ("Al otro lado", box(-75, -64, -262, -247.2), False), ("Al otro lado", box(494.3, 520, -262, 60), False)]
    pon(SW, "N", VIEJO, -79, 255, 0, SUR, 1)
    for i in range(8): k, x = 1 - (i + .5) / 8, -51.5 + 2.4 * i; lo, hi = [max(-241.4, -240.1 - .2 * (t - x) - .48 * i) for t in (x, x + 2.4)], [min(-233.7, -233.9 + .03 * (t + 51.5)) for t in (x, x + 2.4)]; pon(SW + " empalme", "N", tuple(round(a + (b - a) * k) for a, b in zip(VIEJO, (115, 112, 112))), -78, 255, 0, [(x, lo[0]), (x + 2.4, lo[1]), (x + 2.4, hi[1]), (x, hi[0])], 1)
    P = roto(box(-65.95, -64.6, -57.8, -50.2), .12); pon("Entrada grava", "P", (132, 121, 104), -59, 255, .04, P); TIERRAS.append(("Entrada grava", P))


def tramos(C, libre=True):
    run = []
    for q in C:
        if q[3] != libre and (not run or math.dist(run[-1][0], q[0]) < 1.): run.append(q)
        else:
            if len(run) > 4: yield run
            run = [q] if q[3] != libre else []
    if len(run) > 4: yield run


def lado(run, d0, d1=None):
    """strip beside a stretch of outline, from d0 to d1 metres outside (negative: inside); d1 may be a list"""
    g = d1 if isinstance(d1, list) else [d1] * len(run); return [(c[0] + u[1] * d0, c[1] - u[0] * d0) for c, u, *_ in run] + [(c[0] + u[1] * e, c[1] - u[0] * e) for (c, u, *_), e in list(zip(run, g))[::-1]]


def ralea(run, k):
    """fewer points on the straight parts"""
    out = [run[0]]
    for q in run[1:-1]:
        if math.dist(q[0], out[-1][0]) > k or q[1][0] * out[-1][1][0] + q[1][1] * out[-1][1][1] < .9998: out.append(q)
    return out + [run[-1]]


def bordillos(nombre, P):
    n = 0
    for run in tramos(cortes(P)):
        if nombre in (SW, "Calle del Ala 45") and not (-168 < run[0][0][1] < -50 or -168 < run[-1][0][1] < -50): continue
        if nombre in (SW, "Calle del Ala 45"): run = [q for q in run if -168 < q[0][1] < -51]
        L = [0.]; [L.append(L[-1] + math.dist(a[0], b[0])) for a, b in zip(run, run[1:])]
        if L[-1] < 1.5: continue
        def en(d):
            j = min(range(len(L)), key=lambda i: abs(L[i] - d)); return run[j][0]
        d = 0.
        while d < L[-1] - .35:
            for l in (3., 1.):
                e = min(d + l, L[-1]); a, b, m = en(d), en(e), en((d + e) / 2); w = math.dist(a, b)
                if l == 1. or (e - d > 2.6 and abs((b[0] - a[0]) * (m[1] - a[1]) - (b[1] - a[1]) * (m[0] - a[0])) / max(w, .1) < .025): break
            if w < .3: break
            g = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 180.; c = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; BORDILLOS.append((int(l), c[0], c[1], g % 360)); d = e; n += 1
        q = ralea(run, 4.); pon("Rigola", "P", (142, 134, 121), -53, 165, .02, lado(q, -.27, .05)); pon("Barro del bordillo", "P", (84, 73, 56), -52, 120, .09, lado(q, -.13, .08)); q = ralea(run, .7); pon("Tierra tras el bordillo", "P", TIERRA, -60, 235, .05, lado(q, .0, [R.uniform(.22, .50) for _ in q]))
    return n


def juntas_entre():
    """joint with dirt where two pavements meet"""
    n, hecho = 0, set()
    for k, (nombre, P, si) in enumerate(DUROS):
        if not si or nombre.startswith(("Ruina", "Calle del Ala")): continue
        for run in tramos(cortes(P, .4, .12), False):
            c = tuple(round(v / 2) for v in run[len(run) // 2][0])
            if c in hecho: continue
            hecho.update((c[0] + i, c[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)); q = ralea(run, 6.)
            if len(q) > 1: pon("Junta de encuentro", "N", JUNTA, -52, 175, 0, lado(q, -.035, .04)); pon("Suciedad de junta", "P", (96, 84, 68), -53, 95, .16, lado(q, -.2, .2)); n += 1
    return n


def pies():
    """dirt at the foot of every building: the walls do not rise from a clean slab"""
    import motores_datos as M
    n = 0
    for m, x, y, g, *_ in M.MODELOS:
        for x0, x1, y0, y1 in M.HUELLA.get(m, ()):
            a = math.radians(g); f = lambda u, v: (x + math.cos(a) * u - math.sin(a) * v, y + math.sin(a) * u + math.cos(a) * v)
            for e0, e1, op, b, col in ((.20, .72, 92, .34, (82, 72, 57)), (.07, .20, 150, .08, (62, 54, 43))):        # irregular outside, so that it does not look like a frame
                o, w = [], (e0 + e1) / 2
                for (u, v), (du, dv), L in (((x0, y0), (1, 0), x1 - x0), ((x1, y0), (0, 1), y1 - y0), ((x1, y1), (-1, 0), x1 - x0), ((x0, y1), (0, -1), y1 - y0)):
                    k = max(2, round(L / 1.3))
                    for i in range(k): w = min(e1, max(e0, w + R.uniform(-.16, .16))); t = L * i / k; o.append(f(u + du * t + dv * w - (du * w if i == 0 else 0), v + dv * t - du * w - (dv * w if i == 0 else 0)))
                pon("Pie de " + m, "P", col, -51, op, b, o); n += 1
    return n


# ==== worn edge of the grass: outside every paved ground, below it
def orilla(solo=None):
    n = 0
    for k, (nombre, P, si) in enumerate(DUROS):
        if not si or solo and nombre not in solo: continue
        n0 = len(FILAS)
        P = P if area(P) > 0 else P[::-1]; B = []                              # to the left: the outside is on the right
        for a, b in zip(P, P[1:] + P[:1]):
            L = math.dist(a, b); m = max(1, round(L / 1.6)); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            for i in range(m): t = (i + .5) / m; c = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; f = c[0] + u[1] * .9, c[1] - u[0] * .9; B.append((c, u, any(inside(f, Q) for j, (_, Q, _) in enumerate(DUROS) if j != k)))
        run, g = [], R.uniform(.3, .7)
        for c, u, tapado in B + [(None, None, True)]:
            if tapado or len(run) > 40:
                if len(run) > 3:
                    v = []; w = R.uniform(.15, .4)
                    for (x, y), (ux, uy) in run: w = max(.12, min(.46, w + R.uniform(-.14, .14))); v.append((x + uy * w, y - ux * w))
                    pon("Orilla", "P", TIERRA, -60, 235, .05, v + [(x - uy * .3, y + ux * .3) for (x, y), (ux, uy) in run[::-1]]); n += 1
                run = run[-1:] if not tapado else []
            if not tapado: run.append((c, u))
        if nombre == SW and not solo: del FILAS[n0:]                           # see cede()
    return n


def pavimento():
    PAVIMENTO[:] = [P for _, P, _ in DUROS] + [P for n, P in TIERRAS if n.startswith(("Camino", "Entrada", "Aparcamiento", "Senda roja"))]
    for r in FILAS:
        c = r.split("|"); v = [float(t) for t in c[7].split()]
        if c[0] in ("Boca", SW, "Losa del tubo", "Losa del deflector", SW + " empalme"): PAVIMENTO.append(list(zip(v[::2], v[1::2])))


if __name__ == "__main__":
    pavimento(); nb = 0
    for k, P, _ in DUROS:
        if k in CON_BORDILLO:
            f, b = len(FILAS), len(BORDILLOS); nb += bordillos(k, P)
            if k == SW: nb -= len(BORDILLOS) - b; del FILAS[f:], BORDILLOS[b:]    # see cede()
    np_ = pies(); n = orilla(); cede(); pavimento(); R = random.Random(45); nb += bordillos("Calle del Ala 45", ALA45); nj = juntas_entre(); n += orilla((SW, "Calle del Ala 45"))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "motores_bordillos.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# length|x|y|turn: kerb pieces, in metres and degrees. Written by motores_trazado.py\n" + "".join("%d|%.3f|%.3f|%.2f\n" % b for b in BORDILLOS))
    print(nb, "bordillos;", nj, "juntas;", np_, "pies")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "motores_suelo.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# name|material (P concrete, N asphalt)|red green blue|priority|opacity (1: not seen, it only takes the vegetation away)|falloff|turned|x y x y ... in metres. Written by motores_trazado.py\n" + "\n".join(FILAS) + "\n")
    print(len(FILAS), "suelos;", n, "orillas;", sum(len(f.split("|")[7].split()) // 2 for f in FILAS), "vertices")
