"""Puestos de combustible en desuso: LETO_JP_Equipos_4 y _3 (recinto con equipos), _Losa, _Tapa_Blanca, _Tapa_Gris, _Poste y _Cuello.
X = hacia la 22, Y = hacia la pista, Z arriba, a ras de suelo; origen en el centro de cada pieza. El frente (-Y) mira a la plataforma.
Todo sale de este archivo, de datos.py (medidas) y de atlas.py (texturas): python monta.py REPO"""
import bpy, bmesh, math
from mathutils import Vector as V
import datos as d, atlas
HUNDE, SUELO = -.45, .1                     # lo que entra la base en el terreno; suelo del recinto sobre el terreno
EQ, HO, LO, CO = 'LETO_JP_Equipo', 'LETO_JP_Hormigon', 'LETO_JP_Losa', 'LETO_JP_Colision'


class Malla:
    def __init__(s, lod=0): s.l = lod; s.v = []; s.f = []; s.m = []; s.uv = []; s.k = 0
    def cara(s, p, uv, m=EQ): i = len(s.v); s.v += [tuple(q) for q in p]; s.f.append(tuple(range(i, i + len(p)))); s.m.append(m); s.uv.append(uv)
    def horm(s, p):                                              # hormigon en baldosa: proyectado segun hacia donde mira la cara
        p = [V(q) for q in p]; n = (p[1] - p[0]).cross(p[2] - p[0]); a = max(range(3), key=lambda i: abs(n[i])); q = [(r.y, r.z - 1.3) if a == 0 else (r.x, r.z - 1.3) if a == 1 else (r.x, r.y) for r in p]
        s.cara(p, [(x / atlas.HM + .5, y / atlas.HM + .5) for x, y in q], HO)
    def tira(s, p, n):                                           # tira comun, a escala real y cada vez otro trozo
        p = [V(q) for q in p]; w, a, _ = atlas.Z[n]; L, H = (p[1] - p[0]).length, (p[-1] - p[0]).length
        if H > L and len(p) == 4: p = p[1:] + p[:1]; L, H = H, L
        L, H = min(L, w), min(H, a); s.k += 1; u, v = (s.k * .377 % 1) * (w - L), (s.k * .619 % 1) * (a - H); s.cara(p, [atlas.uv(n, u + x, v + y) for x, y in ((0, 0), (L, 0), (L, H), (0, H))][:len(p)])
    def caja(s, x0, x1, y0, y1, z0, z1, n, arriba=None, base=False):
        P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; f = lambda p, n: s.horm(p) if n is None else s.tira(p, n)
        for a, b in zip(P, P[1:] + P[:1]): f([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], n)
        f([(*p, z1) for p in P], arriba or n)
        if base: f([(*p, z0) for p in P[::-1]], n)
    def lados(s, g): return max([g, round(g * .6), 9 if g > 13 else 4, 5 if g > 13 else 4][s.l], [6, 5, 4, 3][s.l])
    def torno(s, c, perfil, g, n):                               # perfil [(r, z)] de abajo arriba; zona a medida, desenrollada
        g = s.lados(g); w, a, _ = atlas.Z[n]; A = [0]; [A.append(A[-1] + math.dist(p, q)) for p, q in zip(perfil, perfil[1:])]; e = a / A[-1] if not n.startswith('t_') else 1
        for (r0, z0), (r1, z1), c0, c1 in zip(perfil, perfil[1:], A, A[1:]):
            for i in range(g):
                t, u = 2 * math.pi * i / g, 2 * math.pi * (i + 1) / g; W = w if not n.startswith('t_') else min(w, 2 * math.pi * max(r0, r1))
                q = [(V((c[0] + r * math.cos(k), c[1] + r * math.sin(k), z)), atlas.uv(n, W * j / g, h * e)) for r, z, k, j, h in ((r0, z0, t, i, c0), (r0, z0, u, i + 1, c0), (r1, z1, u, i + 1, c1), (r1, z1, t, i, c1))]
                if r1 < 1e-6: q = q[:3]
                elif r0 < 1e-6: q = [q[0], q[2], q[3]]
                s.cara([x[0] for x in q], [x[1] for x in q])
    def disco(s, c, r, z, z1, g, n):                             # tapa abombada vista desde arriba
        g = s.lados(g); w, a, _ = atlas.Z[n]; e = [(math.cos(2 * math.pi * i / g), math.sin(2 * math.pi * i / g)) for i in range(g)]
        for (x, y), (p, q) in zip(e, e[1:] + e[:1]): s.cara([(c[0] + r * x, c[1] + r * y, z), (c[0] + r * p, c[1] + r * q, z), (c[0], c[1], z1)], [atlas.uv(n, w / 2 + r * x, a / 2 + r * y), atlas.uv(n, w / 2 + r * p, a / 2 + r * q), atlas.uv(n, w / 2, a / 2)])
    def tubo(s, P, D, g, n, puntas=False):                       # tubo por una linea de puntos; D: diametro o uno por punto
        P = [V(p) for p in P]; D = D if isinstance(D, (list, tuple)) else [D] * len(P); T = [(b - a).normalized() for a, b in zip(P, P[1:])]; g = s.lados(g)
        dirs = [T[0]] + [(a + b).normalized() for a, b in zip(T, T[1:])] + [T[-1]]; x = T[0].orthogonal().normalized(); R = []; w, a, _ = atlas.Z[n]; s.k += 1; o = s.k * .377 % 1; zona = n == 'tanque'
        for i, (p, t) in enumerate(zip(P, dirs)):
            x = (x - t * x.dot(t)).normalized(); y = t.cross(x); k = 1 if i in (0, len(P) - 1) else 1 / max(.5, t.dot(T[i])); R.append([p + (x * math.cos(q) + y * math.sin(q)) * D[i] / 2 * k for q in (2 * math.pi * j / g for j in range(g))])
        l = 0; tot = sum((b - a).length for a, b in zip(P, P[1:]))
        for A, B, p, q, dd in zip(R, R[1:], P, P[1:], D):
            L = (q - p).length; c = min(a, math.pi * max(D)); u0 = l * (a / tot) if zona else (o * w + l) % max(.01, w - min(L, w - .02)); L_ = L * (a / tot) if zona else min(L, w)
            for j in range(g):
                k = (j + 1) % g; v = lambda t: (t / g) * (w if zona else c); s.cara([A[j], A[k], B[k], B[j]], [atlas.uv(n, v(t), h) if zona else atlas.uv(n, h, v(t)) for t, h in ((j, u0), (j + 1, u0), (j + 1, u0 + L_), (j, u0 + L_))])
            l += L
        if puntas:
            for A, p, q in ((R[0][::-1], P[0], D[0]), (R[-1], P[-1], D[-1])): z = atlas.Z[n][1] / 2 if not zona else .4; s.cara(A, [atlas.uv(n, z + (r - p).dot(x), z + (r - p).dot(y)) for r in A])
    def brida(s, p, t, D, e=.05):
        if s.l < 1: p, t = V(p), V(t).normalized(); s.tubo([p - t * e / 2, p + t * e / 2], D, 10, 't_oxido', True)
    def objeto(s, nombre):
        me = bpy.data.meshes.new(nombre); me.from_pydata(s.v, [], s.f); M = sorted(set(s.m)); [me.materials.append(bpy.data.materials.get(x) or bpy.data.materials.new(x)) for x in M]; l = me.uv_layers.new(name='UVMap'); i = 0
        for p, x, u in zip(me.polygons, s.m, s.uv):
            p.material_index = M.index(x)
            for q in u: l.data[i].uv = q; i += 1
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.triangulate(b, faces=b.faces); z = [f for f in b.faces if f.calc_area() < 1e-8]; bmesh.ops.delete(b, geom=z, context='FACES') if z else None
        for f in b.faces: f.smooth = True
        for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(9) < math.radians([38, 50, 75, 95][s.l])
        b.to_mesh(me); b.free(); o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); return o


def bomba(s, x, y, z):                       # bomba vertical: motor arriba, descarga hacia +X
    if s.l < 2: s.caja(x - .4, x + .4, y - .4, y + .4, z, z + .12, 't_horm')
    z += .12; P = [(.3, 0), (.3, .05), (.17, .05), (.17, .5), (.27, .5), (.27, .56), (.23, .56), (.23, 1.12), (.25, 1.14), (.25, 1.2), (.16, 1.33), (0, 1.37)]
    P = [P, [P[i] for i in (0, 2, 3, 6, 9, 11)], [(.22, 0), (.24, 1.2), (0, 1.37)], [(.24, 0), (.24, 1.25), (0, 1.36)]][s.l]; s.torno((x, y), [(r, z + h) for r, h in P], 16, 'bomba')
    if s.l < 2: s.caja(x - .36, x - .2, y - .09, y + .09, z + .7, z + .95, 't_gris', base=True)
    return z + .3


def filtro(s, x, y, z):                      # filtro separador vertical, con tapa atornillada y tres patas
    if s.l < 2:
        for i in range(3):
            t = 2 * math.pi * (i / 3 + .25); a, b = x + .36 * math.cos(t), y + .36 * math.sin(t); s.tubo([(a, b, z), (a, b, z + .62)], .1, 6, 't_blanco')
            if s.l == 0: s.caja(a - .15, a + .15, b - .15, b + .15, z, z + .06, 't_horm')
    P = [(0, .33), (.25, .36), (.42, .48), (.45, .6), (.45, 1.42), (.53, 1.42), (.53, 1.52), (.45, 1.52), (.42, 1.58), (.25, 1.66), (0, 1.69)]
    P = [P, [P[i] for i in (0, 2, 3, 4, 5, 6, 8, 10)], [(0, .33), (.46, .5), (.48, 1.5), (0, 1.69)], [(.44, 0), (.48, 1.5), (0, 1.69)]][s.l]; s.torno((x, y), [(r, z + h) for r, h in P], 20, 'filtro')
    if s.l == 0: s.tubo([(x, y, z + 1.66), (x, y, z + 1.8)], .06, 6, 't_oxido', True)


def valvula(s, p, t, D):                     # valvula de compuerta con volante, sobre el tubo
    if s.l > 1: return
    p, t = V(p), V(t); [s.brida(p + t * k * .13, t, D + .12) for k in (-1, 1)]; s.tubo([p - t * .12, p + t * .12], D + .05, 8, 't_gris', True)
    s.tubo([p, p + V((0, 0, .36))], .08, 6, 't_oxido')
    if s.l == 0: s.disco((p.x, p.y), .13, p.z + .385, p.z + .4, 10, 'volante'); s.tubo([p + V((0, 0, .355)), p + V((0, 0, .385))], .26, 10, 't_oxido', True)


def tumbado(s):                              # fila de la plataforma del puesto 2: deposito tumbado, tubos bajos y dos tomas (foto e imagen aerea)
    y, x0, x1, r = -1.6, .1, 4.0, .47; z = SUELO + .12 + r; P = [(0, 0), (.05, .6), (.2, .9), (.38, 1)]; P = [(x0 + a, k) for a, k in P] + [(x1 - a, k) for a, k in P[::-1]]
    if s.l > 1: P = [P[i] for i in (0, 3, 4, 7)]
    s.tubo([(x, y, z) for x, _ in P], [max(.02, 2 * r * k) for _, k in P], 20 if s.l < 2 else 6, 'tanque')
    if s.l < 3:
        for x in (x0 + .9, x1 - .9): s.caja(x - .12, x + .12, y - .36, y + .36, SUELO, z - r * .6, 't_horm')
    bomba(s, -4.4, y, SUELO)
    Z = SUELO + .62
    if s.l < 3:
        s.tubo([(-3.36, y + .55, Z), (-.7, y + .55, Z), (-.7, y - .6, Z), (-3.3, y - .6, Z), (-3.3, y + .62, Z)], .14, 8, 't_blanco', True)
        s.tubo([(-.7, y, Z), (x0 + .1, y, Z)], .14, 8, 't_blanco'); s.tubo([(-3.3, y, Z), (-4.3, y, Z)], .14, 8, 't_blanco'); s.tubo([(-.8, y - .6, Z), (-.8, -d.FONDO / 2 - .12, Z + .12), (-.8, -d.FONDO / 2 - .22, Z + .02), (-.8, -d.FONDO / 2 - .22, HUNDE)], .12, 8, 't_blanco')   # el que salta el murete
        for a in (-3.3, -.7):
            for b in (.55, -.6): s.tubo([(a, y + b, SUELO), (a, y + b, Z)], .1, 6, 't_blanco')
        valvula(s, (-2, y - .6, Z), (1, 0, 0), .14); s.brida((-.35, y, Z), (1, 0, 0), .26); s.brida((-3.7, y, Z), (1, 0, 0), .26)
    for a, h in ((5.3, 1.42), (5.75, 1.1)):
        if s.l < 3: s.tubo([(a, -2.4, SUELO), (a, -2.4, h - .28), (a, -2.4, h - .27), (a, -2.4, h)] if s.l < 2 else [(a, -2.4, SUELO), (a, -2.4, h)], [.11, .11, .2, .2] if s.l < 2 else .16, 8, 't_blanco', True)


def equipos(n, lod):
    s = Malla(lod); X, Y, m, h, c = d.LARGO[n] / 2, d.FONDO / 2, d.MURO, d.ALTO, .025 if lod == 0 else 0; f = [(-X + m, -Y + m), (X - m, -Y + m), (X - m, Y - m), (-X + m, Y - m)]; F = [(-X, -Y), (X, -Y), (X, Y), (-X, Y)]
    s.horm([(*p, SUELO) for p in f]); k = lambda P, e: [(x - math.copysign(e, x), y - math.copysign(e, y)) for x, y in P]
    for i in range(4):                                           # murete en una pieza, con el canto matado y la cara de arriba blanca
        j = (i + 1) % 4; a, b, p, q = F[i], F[j], f[i], f[j]; A, B = k(F, c)[i], k(F, c)[j]; P, Q = k(f, -c)[i], k(f, -c)[j]
        s.horm([(*a, HUNDE), (*b, HUNDE), (*b, h - c), (*a, h - c)]); s.horm([(*q, SUELO), (*p, SUELO), (*p, h - c), (*q, h - c)])
        N = max(1, math.ceil(math.dist(a, b) / 3.8)) if lod < 2 else 1
        L = lambda u, v, t: (u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)
        for t in range(N): e, g = t / N, (t + 1) / N; s.tira([(*L(A, B, e), h), (*L(A, B, g), h), (*L(P, Q, g), h), (*L(P, Q, e), h)], 't_blanco2')
        if c: s.tira([(*a, h - c), (*b, h - c), (*B, h), (*A, h)], 't_blanco2'); s.tira([(*q, h - c), (*p, h - c), (*P, h), (*Q, h)], 't_blanco2')
    xi = -X + d.BOMBA0; xf = xi + d.PASO * (n - 1) + d.FILTRO; zc = SUELO + .32
    if lod < 3:
        s.tubo([(xi + .6, 0, zc), (xf + .35, 0, zc)], .22, 10, 't_blanco2', True)                                # colector entre las dos filas
        for x in (xi + .62, xf + .33): s.brida((x, 0, zc), (1, 0, 0), .34)
        for i in range(n):
            if lod < 2: x = xi + 1.1 + d.PASO * i; s.caja(x - .12, x + .12, -.16, .16, SUELO, zc - .1, 't_horm')
    for i in range(n):
        for y in (d.FILAS if n == 4 else d.FILAS[:1]):
            xb = xi + d.PASO * i; k_ = -1 if y > 0 else 1; z = bomba(s, xb, y, SUELO); x = xb + d.FILTRO; filtro(s, x, y, SUELO)
            if lod > 2: continue
            z2 = SUELO + .62; s.tubo([(xb + .15, y, z), (x - .25, y, z)], .17, 8, 't_blanco'); valvula(s, (xb + .95, y, z), (1, 0, 0), .17); s.brida((xb + .3, y, z), (1, 0, 0), .29)
            C = [(x, y + k_ * .4, z2), (x, y + k_ * .72, z2), (x, y + k_ * .82, z2 - .06), (x, y + k_ * .86, z2 - .16), (x, y + k_ * .86, zc + .1), (x, y + k_ * .96, zc), (x, 0, zc)]
            s.tubo(C if lod < 1 else [C[i] for i in (0, 2, 5, 6)], .17, 8, 't_blanco'); s.brida((x, y + k_ * .56, z2), (0, 1, 0), .29)
    if n == 3: tumbado(s)
    return s


def losa(lod):
    s = Malla(lod); X, Y, c = d.LOSA[0] / 2, d.LOSA[1] / 2, d.LOSA[2]; h = .12; e = .03 if lod == 0 else 0; uv = lambda q: (q[0] / (2 * X) + .5, q[1] / (2 * Y) + .5)
    p = [(-X + c, -Y), (X, -Y), (X, Y), (-X + c, Y), (-X, Y - c), (-X, -Y + c)]; q = [(x * (1 - e / X), y * (1 - e / Y)) for x, y in p]; s.cara([(*t, h) for t in q], [uv(t) for t in q], LO)
    for a, b, A, B in zip(p, p[1:] + p[:1], q, q[1:] + q[:1]):
        s.horm([(*a, HUNDE), (*b, HUNDE), (*b, h - e), (*a, h - e)]); s.cara([(*a, h - e), (*b, h - e), (*B, h), (*A, h)], [uv(a), uv(b), uv(B), uv(A)], LO) if e else None
    for i in range(4):                                           # restos: el tubo cortado de cada bomba con su brida ciega, y la toma del filtro a ras
        for y in d.FILAS:
            x = -X + d.BOMBA0 + .3 + d.PASO * i
            if lod < 2: s.torno((x, y), [(.1, h - .02), (.1, h + .2), (.19, h + .2), (.19, h + .235), (.19, h + .24), (.19, h + .275), (0, h + .28)] if lod == 0 else [(.17, h - .02), (.19, h + .275), (0, h + .28)], 16, 't_oxido')
            if lod == 0:
                for k in range(8): t = math.pi * (k + .5) / 4; s.torno((x + .15 * math.cos(t), y + .15 * math.sin(t)), [(.016, h + .27), (.016, h + .3), (0, h + .301)], 6, 't_oxido')
                f = x + d.FILTRO; s.torno((f, y), [(.13, h - .02), (.13, h + .03), (.05, h + .035), (.05, h + .12), (0, h + .125)], 12, 't_oxido')
    return s


def tapa(z, lod):
    s = Malla(lod); r, h = d.TAPA_D / 2, d.TAPA_H; t = 't_blanco' if z == 'tapa_b' else 't_horm'
    if lod == 0:
        s.torno((0, 0), [(r + .3, HUNDE), (r + .3, .05), (r + .28, .06), (r - .08, .08)], 28, 't_horm'); s.torno((0, 0), [(r - .08, .08), (r - .08, h - .12), (r, h - .12), (r, h - .05)], 28, t); s.disco((0, 0), r, h - .05, h + .06, 28, z)
        s.tubo([(-.14, 0, h + .02), (-.12, 0, h + .13), (.12, 0, h + .13), (.14, 0, h + .02)], .03, 6, 't_oxido')
    elif lod == 1: s.torno((0, 0), [(r + .3, HUNDE), (r + .3, .06), (r - .08, .08)], 24, 't_horm'); s.torno((0, 0), [(r - .08, .08), (r - .08, h - .12), (r, h - .12), (r, h - .05)], 24, t); s.disco((0, 0), r, h - .05, h + .06, 24, z)
    else: s.torno((0, 0), [(r + .3, HUNDE), (r + .3, .06), (r, .08)], 14, 't_horm'); s.torno((0, 0), [(r, .08), (r, h - .05)], 14, t); s.disco((0, 0), r, h - .05, h + .06, 14, z)
    return s


def poste(lod):
    s = Malla(lod); a, h = d.POSTE_D / 2, d.POSTE_H
    if lod == 0: s.torno((0, 0), [(.2, HUNDE), (.2, .06), (.17, .08), (a, .08)], 12, 't_horm')
    else: s.torno((0, 0), [(.19, HUNDE), (.19, .08), (a, .081)], 10, 't_horm')
    s.tubo([(0, 0, .08 if lod == 0 else HUNDE), (0, 0, h - .06), (0, 0, h - .055), (0, 0, h)] if lod == 0 else [(0, 0, HUNDE), (0, 0, h)], [2 * a, 2 * a, 2 * a + .06, 2 * a + .06] if lod == 0 else 2 * a, 12 if lod == 0 else 8, 't_blanco', True); return s


def cuello(lod):                             # sube, gira 180 grados hacia -Y y acaba en una boca acampanada
    s = Malla(lod); r = d.CUELLO_V / 2; z = d.CUELLO_H - r - .055; k = [10, 5, 3][lod]
    if lod == 0: s.torno((0, 0), [(.2, HUNDE), (.2, .06), (.17, .08), (.055, .08)], 12, 't_horm')
    elif lod == 1: s.torno((0, 0), [(.19, HUNDE), (.19, .08), (.055, .081)], 10, 't_horm')
    P = [(0, 0, .08 if lod == 0 else HUNDE), (0, 0, z)] + [(0, -r + r * math.cos(t), z + r * math.sin(t)) for t in (math.pi * i / k for i in range(1, k))] + [(0, -2 * r, z), (0, -2 * r, z - .12), (0, -2 * r, z - .32), (0, -2 * r, z - .36)]
    D = [.11] * (len(P) - 2) + [.27, .27]
    if lod == 2: P, D = P[:-1], D[:-1]
    s.tubo(P, D, [14, 10, 8][lod], 't_blanco', True); return s


def colision(n):                             # solo el murete y las filas de aparatos
    s = Malla(); X, Y, m = d.LARGO[n] / 2, d.FONDO / 2, d.MURO; c = lambda *a: s.caja(*a, None)
    for a in ((-X, X, -Y, -Y + m), (-X, X, Y - m, Y), (-X, -X + m, -Y + m, Y - m), (X - m, X, -Y + m, Y - m)): c(*a, HUNDE, d.ALTO)
    for y in d.FILAS: c(-X + d.BOMBA0 - .3, X - .5, y - .5, y + .5, SUELO, 1.7 if y > 0 or n == 4 else 1.3)
    s.m = [CO] * len(s.m); return s


MODELOS = {'Equipos_4': (lambda l: equipos(4, l), '50,20,5,0'), 'Equipos_3': (lambda l: equipos(3, l), '50,20,5,0'), 'Losa': (losa, '20,6,0'), 'Tapa_Blanca': (lambda l: tapa('tapa_b', l), '20,6,0'),
           'Tapa_Gris': (lambda l: tapa('tapa_g', l), '20,6,0'), 'Poste': (poste, '14,0'), 'Cuello': (cuello, '20,6,0')}


def todo():
    for k, (f, t) in MODELOS.items():
        for l in range(t.count(',') + 1): f(l).objeto(f'LETO_JP_{k}_LOD{l:02d}')
    for n in (3, 4): colision(n).objeto(f'COL_LETO_JP_Equipos_{n}')
