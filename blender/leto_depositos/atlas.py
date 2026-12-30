"""Texturas de los depositos, dibujadas por codigo: LETO_JP_Equipo (zonas a medida y tiras) y LETO_JP_Hormigon (baldosa de 9 x 9 m). python atlas.py REPO
Todo lleva anos sin uso: blanco apagado, oxido en cantos y fijaciones, chorretones y polvo abajo."""
import numpy as np, os, sys, zlib
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, zoom
N, HM = 2048, 9.0
# zona: ancho m, alto m, pixeles por metro
Z = {'filtro': (2.83, 2.55, 300), 'bomba': (1.1, 2.0, 400), 'tanque': (2.96, 5.0, 230), 'tapa_b': (1.75, 1.75, 300), 'tapa_g': (1.75, 1.75, 300), 'volante': (.3, .3, 500),
     't_blanco': (4.0, .4, 300), 't_blanco2': (4.0, .4, 300), 't_gris': (2.6, .4, 300), 't_horm': (2.6, .5, 300), 't_oxido': (1.6, .4, 300)}
R = {}


def reparte():
    sky, G = [(0, 0, N)], 8
    for n in sorted(Z, key=lambda n: -Z[n][1] * Z[n][2]):
        w, a, d = Z[n]; W, H = round(w * d) + G, round(a * d) + G; best = None
        for i, (x, y, l) in enumerate(sky):
            if x + W > N: continue
            j, yy, r = i, 0, W
            while r > 0: yy = max(yy, sky[j][1]); r -= sky[j][2]; j += 1
            if yy + H <= N and (best is None or yy + H < best[0]): best = (yy + H, x, yy)
        assert best, "no cabe " + n
        _, x, y = best; R[n] = (x + G // 2, y + G // 2, W - G, H - G); new = [(x, y + H, W)]
        for sx, sy, sl in sky:
            if sx + sl <= x or sx >= x + W: new.append((sx, sy, sl)); continue
            if sx < x: new.append((sx, sy, x - sx))
            if sx + sl > x + W: new.append((x + W, sy, sx + sl - x - W))
        sky = sorted(new)


reparte()


def uv(n, u, v):                            # metros dentro de la zona, desde abajo a la izquierda
    x, y, w, a = R[n]; q = lambda t: min(max(t, 0), 1)
    return (x + .5 + q(u / Z[n][0]) * (w - 1)) / N, 1 - (y + .5 + (1 - q(v / Z[n][1])) * (a - 1)) / N


S = lambda *c: np.array(c, float) / 255
BLANCO, GRIS, HORM, OXIDO, POLVO = S(168, 164, 148), S(116, 118, 114), S(116, 113, 101), S(88, 56, 36), S(118, 106, 84)          # oscuros a proposito: el simulador los aclara 1,5 veces (medido en una captura)


def ruido(g, h, w, s, giro=False):          # ruido suave de tamano s; giro: sigue de un borde al opuesto
    k = max(1, int(s / 3)); a = gf(g.standard_normal((-(-h // k), -(-w // k))), s / k, mode='wrap'); a = (a - a.mean()) / (a.std() + 1e-9)
    return a[:h, :w] if k == 1 else zoom(np.pad(a, 2, mode='wrap'), k, order=1)[2 * k:2 * k + h, 2 * k:2 * k + w] if not giro else np.asarray(Image.fromarray(np.pad(a, 2, mode='wrap').astype('f4')).resize((w * (a.shape[1] + 4) // a.shape[1], h * (a.shape[0] + 4) // a.shape[0]), Image.BICUBIC))[2 * h // a.shape[0]:, 2 * w // a.shape[1]:][:h, :w]


def mez(c, q, t): q = np.clip(q, 0, 1)[..., None]; return c * (1 - q) + t * q


def zona(n):
    w, a, d = Z[n]; _, _, pw, pa = R[n]; g = np.random.default_rng(zlib.crc32(n.encode())); V, U = np.mgrid[0:pa, 0:pw].astype(float); U = (U + .5) / d; V = a - (V + .5) / d
    f1, f2, f3 = ruido(g, pa, pw, d * .16), ruido(g, pa, pw, d * .03), ruido(g, pa, pw, 1.2)
    base = {'t_gris': GRIS, 't_horm': HORM, 'tapa_g': HORM * .97, 't_oxido': OXIDO, 'volante': S(126, 42, 32)}.get(n, BLANCO)
    c = np.broadcast_to(base, (pa, pw, 3)) * (1 + .035 * f1 + .025 * f2 + .012 * f3)[..., None]; ro = .62 + .05 * f1 + .03 * f2; me = np.zeros((pa, pw)); H = .0005 * f3
    ch = gf(g.standard_normal((pa, pw)), (min(d * .4, pa * .3), d * .012)); ch /= ch.std()                     # chorretones verticales
    if n in ('t_horm', 'tapa_g'): ro = ro + .24; H = .0012 * f3 + .0008 * f2; c = mez(c, .5 * f1 - .3, S(116, 110, 96))
    if n == 'tapa_g': c = mez(c, .9 * f2 + .5 * f1 - 1.3, BLANCO * .93)                                       # le quedan restos de pintura
    if n == 't_oxido': c = mez(c, .5 * f2 + .3 * f1, S(74, 46, 32)); ro = ro + .2
    if n[:3] in ('fil', 'bom', 'tan'):
        x = V if n != 'tanque' else np.abs(U - w / 2) * 1.6                                                       # en el tumbado, abajo = los dos lados del desarrollo
        c = mez(c, (ch if n != 'tanque' else ch * .6) * .3 - .15, S(142, 116, 86)); c = mez(c, (.5 - x) * .9 + .16 * f1, POLVO)
        for t in {'filtro': (.57, 1.65, 1.95), 'bomba': (.06, .7, .87, 1.61), 'tanque': ()}[n]:       # cantos y bridas: el oxido sale ahi y escurre
            q = np.exp(-((V - t) / .018) ** 2); c = mez(c, q * (.35 + .35 * f1 + .2 * f2), OXIDO); c = mez(c, np.clip(1 - (t - V) / .3, 0, 1) * (V < t) * np.clip(ch - .7, 0, 1) * .6, OXIDO * 1.15)
        if n == 'filtro':
            for t in np.arange(.06, w, w / 16): q = np.hypot(U - t, V - 1.8); H += .006 * np.clip(1 - (q / .017) ** 2, 0, 1); c = mez(c, np.exp(-((q - .02) / .007) ** 2) * .7, OXIDO * .7)
        if n == 'tanque':
            for t in (.62, 1.75, 3.25, 4.38): q = np.exp(-((V - t) / .008) ** 2); H += .002 * q; c = mez(c, q * .35 + (np.abs(V - t) < .05) * np.clip(f2 - .9, 0, 1), OXIDO)
        if n == 'bomba':
            q = ((V > .95) & (V < 1.35)) * (.5 + .5 * np.cos(U * 2 * np.pi / .055)); H += .006 * q; c = c * (1 - .16 * ((V > .95) & (V < 1.35)) * (1 - q / np.maximum(q.max(), 1e-6)))[..., None]
    if n[:4] == 'tapa':
        r = np.hypot(U - w / 2, V - a / 2); c = mez(c, np.exp(-((r - .8) / .03) ** 2) * (.3 + .4 * f2), OXIDO if n[-1] == 'b' else S(104, 96, 80)); c = mez(c, .55 * f1 - .25, POLVO); H -= .003 * np.exp(-((r - .74) / .008) ** 2)
        c = mez(c, np.clip(ruido(g, pa, pw, d * .07) - 1.1, 0, 1) * .6, S(96, 92, 66))
    if n[:5] == 't_bla': c = mez(c, .9 * f2 + .5 * f1 - 1.7, OXIDO * 1.1); c = mez(c, .3 * f1, POLVO); ro += .06
    if n == 't_gris': c = mez(c, .8 * f2 + .7 * f1 - 1.2, OXIDO); me += .35 * (f2 + f1 < 1); ro -= .04
    ox = np.clip((np.abs(c - OXIDO).sum(2) < .28) * 1., 0, 1); ro = ro + .2 * gf(ox, 1); return c, ro, me * (1 - ox), H


def horm():
    g = np.random.default_rng(5); V, U = np.mgrid[0:N, 0:N].astype(float) / N * HM; r = lambda s: ruido(g, N, N, s * N / HM, True); f1, f2, f3, f4 = r(.5), r(.12), r(.03), r(.008)
    c = HORM * np.ones((N, N, 3)) * (1 + .03 * f1 + .03 * f2 + .03 * f3 + .02 * f4)[..., None]; H = .0008 * f4 + .001 * f3
    c = mez(c, .5 * f1 + .3 * f2 - .55, S(112, 106, 92)); c = mez(c, .6 * r(.3) + .4 * f3 - 1.1, S(168, 160, 142))
    e = lambda q, p: np.abs((q + p / 2) % p - p / 2); j = np.minimum(e(U - 1.1, 4.5), e(V, 4.5)) + .006 * np.clip(f3, -1, 1)       # juntas cada 4,5 m, con hierba seca dentro
    c = mez(c, np.exp(-(j / .016) ** 2) * .85, S(74, 66, 46)); c = mez(c, np.exp(-(j / .07) ** 2) * np.clip(f2 + .5 * f3, 0, 1) * .8, S(112, 104, 62)); H -= .008 * np.exp(-(j / .014) ** 2)
    k = r(.55); q = np.exp(-(k / .012) ** 2) * (r(.8) > .75); c = mez(c, q * .55, S(82, 74, 56)); H -= .003 * q                       # grietas finas
    return c, .9 + .03 * f2, np.zeros((N, N)), H


def norm(H, d):
    y, x = np.gradient(H * d); n = np.dstack([-x, y, np.ones_like(H)]); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def guarda(out):
    os.makedirs(out, exist_ok=True); A, C, M = np.zeros((N, N, 3)), np.zeros((N, N, 3)), np.zeros((N, N, 3)); A[:], C[:], M[:] = BLANCO, (1, .7, 0), (.5, .5, 1)
    for n, (x, y, w, a) in R.items():
        c, ro, me, H = zona(n); h = Z[n][2]; q = np.dstack([1 - .25 * np.clip(-ruido(np.random.default_rng(3), a, w, 9), 0, 1), ro, me]); G = 4; P = lambda t: np.pad(t, ((G, G), (G, G), (0, 0)), mode='edge'); s = np.s_[y - G:y + a + G, x - G:x + w + G]
        A[s], C[s], M[s] = P(c), P(q), P(norm(H, h))
    c, ro, me, H = horm()
    for k, (a, b, m) in {'Equipo': (A, C, M), 'Hormigon': (c, np.dstack([np.ones_like(ro), ro, me]), norm(H, N / HM))}.items():
        for s, t in (('ALBD', a), ('COMP', b), ('NORM', m)): Image.fromarray((np.clip(t, 0, 1) * 255 + .5).astype('uint8')).save(f'{out}/LETO_JP_{k}_{s}.png', optimize=True)


if __name__ == '__main__': guarda(sys.argv[1] + '/blender/textures')
