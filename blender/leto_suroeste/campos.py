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
T, N = 1680.0, 4096; K = N / T; BALDOSA = {'CTierra': 4.0, 'CHierba': 6.0, 'CSenda': 4.0, 'CSolar': 4.0}
# trozos del mapa: a y x de arriba a la izquierda, largo, alto, y su sitio en el mapa, en metros. Todo en multiplos de 24, la vuelta comun de las baldosas
PIEZA = [(-3528, 1008, 1104, 912, 0, 0), (-2424, 864, 528, 816, 1104, 0), (-1896, 792, 528, 768, 1104, 816), (-4584, 336, 1104, 768, 0, 912)]
TONOS = [np.array(q, 'f4') for q in (
    [(37, 30, 24), (71, 60, 46), (88, 71, 57), (102, 80, 65), (111, 87, 71), (119, 93, 76), (125, 98, 80), (131, 103, 84), (137, 108, 88), (142, 113, 92), (149, 120, 98), (157, 130, 106), (165, 139, 114), (174, 148, 123), (185, 162, 135), (197, 179, 155)],
    [(44, 33, 28), (49, 35, 31), (53, 49, 43), (66, 44, 38), (69, 57, 49), (82, 57, 46), (82, 67, 58), (96, 71, 56), (93, 78, 67), (106, 84, 68), (113, 92, 76), (123, 99, 81), (131, 107, 88), (140, 117, 95), (147, 125, 103), (156, 134, 110), (164, 142, 118), (172, 150, 125), (180, 159, 135), (189, 170, 145), (197, 179, 156), (206, 188, 167)])]
q = TONOS[0]; m = q.mean(0); u = q.mean(1, keepdims=True); TONOS[0] = (m.mean() + (u - m.mean()) * .92) * (q / u + (m / m.mean() - q / u) * .45)      # como en suelo.py: las vetas, algo menos rojas y marcadas
CLASE = {'CTierra': 'Senda', 'CHierba': 'Maleza', 'CSenda': 'Senda', 'CSolar': 'Senda'}                                                             # con que textura de suelo.py va cada una


def raster(formas, a0, x0, h, w, E=3):
    I = Image.new('L', (w * E, h * E)); D = ImageDraw.Draw(I); q = lambda P: [((a - a0) * K * E, (x0 - x) * K * E) for a, x in P]
    for f in formas: D.line(q(f[1]), fill=255, width=max(1, round(f[0] * K * E)), joint='curve') if isinstance(f[0], (int, float)) else D.polygon(q(f), fill=255)
    return np.asarray(I.resize((w, h), Image.BOX), 'f4') / 255


def pieza(q):
    a0, x0, L, Hm, u0, y0 = q; g = np.random.default_rng(300 + int(u0 + y0)); h, w = round(Hm * K), round(L * K)
    a = a0 + (np.arange(w, dtype='f4') + .5) / K; x = x0 - (np.arange(h, dtype='f4') + .5) / K; a, x = np.meshgrid(a, x)
    F = lambda m, n, p=.62: (lambda z: (z - z.mean()) / z.std())(sum(p ** i * s.ruido(g, h, w, max(m / 2 ** i * K, 1.01)) for i in range(n)))
    md, fi, pz = F(18, 5, .7), F(5, 3, .8), s.ruido(g, h, w, 1.4)
    Z = [r.strip() for r in open(os.path.join(AQUI, 'campos_tonos.txt'), encoding='utf-8') if r[0] != '#']; Z = np.array([[ord(k) for k in r] for r in Z])
    def tono(c, base, da, dx):
        i, j = edt(~((Z >= base) & (Z < base + 26)), return_distances=False, return_indices=True); C = TONOS[c][Z[i, j] - base]
        return np.dstack([map_coordinates(C[..., k], [(d.MARCO[3] - x - dx) / 5 - .5, (a + da - d.MARCO[0]) / 5 - .5], order=1, mode='nearest') for k in range(3)]).astype('f4')
    im = tono(1, 65, 1.6 * fi + 1.2 * pz, 1.6 * F(5, 3, .8) + 1.2 * pz); lab = np.zeros((h, w), 'f4')
    im *= (1 + .045 * fi + .085 * pz + .02 * md)[..., None]
    def mezcla(col, k): nonlocal im; im += (np.array(col, 'f4') * (1 + .04 * md + .05 * fi)[..., None] - im) * np.clip(k, 0, 1)[..., None]
    R = np.pad(g.standard_normal((256, 256)).astype('f4'), (0, 8), mode='wrap')
    for P, gr in d.LABRADOS:                                      # lo trabajado: el tono se rompe a lo largo del surco, con pasadas de apero de varios anchos
        if max(p[0] for p in P) < a0 or min(p[0] for p in P) > a0 + L: continue
        k = raster([P], a0, x0, h, w, 2); k = np.clip((gf(k, 1.5) + .07 * fi - .45) * 6, 0, 1); lab = np.maximum(lab, k); y, z = np.nonzero(k > 0); c, se = math.cos(math.radians(gr)), math.sin(math.radians(gr))
        A, X = a[y, z], x[y, z]; S, V = A * c + X * se, X * c - A * se; ru = lambda m, al: map_coordinates(R, [(V / m) % 256, (S / m / al) % 256], order=1)
        V2 = V + .5 * ru(40, 2); l1, l2, l3 = ru(9, 18), ru(3.2, 30), ru(1.3, 25); f = 1 + .022 * l1 + .04 * l2 + .03 * l3 + .02 * np.cos(2 * np.pi * V2 / 5.2) + .025 * pz[y, z] + .015 * fi[y, z]
        i, j = edt(~((Z >= 97) & (Z < 123)), return_distances=False, return_indices=True); C = TONOS[0][Z[i, j] - 97]; D = 3.2 * ru(4, 6); B = .7 * ru(2.5, 6)
        t = np.stack([map_coordinates(C[..., q], [(d.MARCO[3] - X - D * se - B * c) / 5 - .5, (A + D * c - B * se - d.MARCO[0]) / 5 - .5], order=1, mode='nearest') for q in range(3)], 1); im[y, z] += (t * f[:, None] - im[y, z]) * k[y, z][:, None]
    def motas(n, dens, r0, r1, cols, op):                         # matas una a una, con su sombra
        nonlocal im
        pu, pv, z = g.random(n) * w, g.random(n) * h, g.random((n, 4)); ok = dens[pv.astype(int), pu.astype(int)] > z[:, 0]; pu, pv, z = pu[ok], pv[ok], z[ok]; r = (r0 + (r1 - r0) * z[:, 1] ** 2.4) * K; E = 3
        for col in (None, *cols):
            I = Image.new('L', (w * E, h * E)); D = ImageDraw.Draw(I)
            for A, B, e, o, t in zip(pu, pv, r, z[:, 2], z[:, 3] * len(cols)):
                if col is None: D.ellipse(((A - e * .7) * E, (B - e * 1.25) * E, (A + e * 1.2) * E, (B + e * .6) * E), fill=int(150 + 60 * o))
                elif cols[int(t)] is col: D.ellipse(((A - e) * E, (B - e * .85) * E, (A + e) * E, (B + e * .85) * E), fill=int(140 + 115 * o))
            k = np.asarray(I.resize((w, h), Image.BOX), 'f4') / 255 * (op * .45 if col is None else op); im += (np.array(col or (52, 42, 34), 'f4') - im) * k[..., None]
    bo = raster(d.BOSQUE, a0, x0, h, w); mezcla((70, 58, 44), np.clip((gf(bo, 3) + .12 * fi - .35) * 3, 0, .92))                                         # suelo del pinar: pinocha y sombra
    li = np.clip(1 - np.abs(gf(lab, 3.5) - .5) * 2.4, 0, 1); se = raster([(4.5, p) for p in d.SETOS], a0, x0, h, w); mezcla((96, 78, 62), li * np.clip(.35 + .4 * fi + .3 * pz, 0, 1) * .5); mezcla((78, 62, 48), gf(se, 1) * np.clip(.7 + .4 * fi, 0, 1) * .8)
    osc = np.clip((140 - gf(im.mean(2), 4)) / 60, 0, 1) * (1 - lab); m = round(L * Hm / 29)
    motas(m, np.clip(osc * .5 + se * .8 + li * .12, 0, 1), .5, 1.9, [(66, 54, 42), (80, 62, 50), (74, 72, 48)], .6); motas(m * 3, np.clip((1 - lab) * (.12 + .4 * osc), 0, 1), .25, .7, [(98, 76, 62), (84, 68, 52), (150, 128, 100)], .4)
    # planta solar: explanada de tierra clara con su camino alrededor y en medio, y la sombra de las filas, muy suave
    so = raster([d.SOLAR], a0, x0, h, w)
    if so.max() > 0:
        (a1, x1), (a2, x2) = d.SOLAR[0], d.SOLAR[1]; q = math.atan2(x2 - x1, a2 - a1); t = (x - x1) * math.cos(q) - (a - a1) * math.sin(q); mezcla((158, 136, 110), np.clip((gf(so, 1) - .4) * 5, 0, 1)); im *= (1 - so * (.05 * np.cos(2 * np.pi * t / 9.2) + .03 * pz))[..., None]
        ca = raster([(6, d.SOLAR + d.SOLAR[:1]), (7, d.SOLAR_CAMINO)], a0, x0, h, w); mezcla((186, 166, 138), gf(ca, .7) * np.clip(.85 + .1 * fi, 0, 1))
    sm = np.zeros((h, w), 'f4')
    for an, dos, P in d.SENDAS:
        P = s.suave(P); k = raster([(an, P)], a0, x0, h, w)
        if k.max() == 0: continue
        k = np.clip((gf(k, .8) + .08 * fi - .3) * 3, 0, 1); mezcla((190, 166, 134), k * .85); sm = np.maximum(sm, k)
        o = raster([(an + 5, P)], a0, x0, h, w) * (1 - k); mezcla((112, 92, 68), o * np.clip(.2 + .35 * fi + .25 * pz, 0, .6))                              # cunetas con hierba seca
        if dos: mezcla((132, 110, 82), gf(raster([(an * .22, P)], a0, x0, h, w), .5) * np.clip(.7 + .4 * fi, 0, 1) * .75)
    val = lambda c: (np.maximum(im, 1) * s.LUZ * s.TOQUE[c] / s.NEUTRO[c]) ** (1 / s.POT[c]); k = np.clip(np.maximum(lab, np.maximum(sm, so)), 0, 1)[..., None]
    return val('Maleza') * (1 - k) + val('Senda') * k


def mapa(out):
    from concurrent.futures import ProcessPoolExecutor
    m = np.ones((N, N, 3), 'f4')
    with ProcessPoolExecutor(3) as ex:
        for (a0, x0, L, H, u, y), q in zip(PIEZA, ex.map(pieza, PIEZA)): i, j = round(y * K), round(u * K); q = q[:N - i, :N - j]; m[i:i + q.shape[0], j:j + q.shape[1]] = q
    m = np.clip(m * 127.5, 0, 255); Image.fromarray((m + .5).astype('uint8')).save(out + '/blender/textures/LETO_SO_Campos_Detalle_ALBD.png', compress_level=6); print('mapa', m.reshape(-1, 3).mean(0).round(), 'saturado %.2f %%' % ((m > 254).mean() * 100))


SITIO = {'CTierra': ('DIRT', 'LETO_SO_Tierra'), 'CHierba': ('GRASS', 'LETO_Naves_Hierba'), 'CSenda': ('DIRT', 'LETO_SO_Tierra'), 'CSolar': ('GRAVEL', 'LETO_SO_Tierra')}


def zonas(libre):
    from shapely.geometry import Polygon, LineString
    from shapely.ops import unary_union as U
    so = Polygon(d.SOLAR).buffer(3); se = U([LineString(s.suave(P)).buffer(an / 2, cap_style='flat') for an, _, P in d.SENDAS]).simplify(.1).difference(so); la = U([Polygon(p).buffer(0) for p, _ in d.LABRADOS]).difference(U([so, se]))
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
