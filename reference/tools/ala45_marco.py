"""Cambia en LETO.xml piezas del autor del escenario que no casaban con la zona del Ala 45. PENDIENTES DE SU VISTO BUENO: solo se aplican si se ejecuta este script.

Son nueve: ocho del suelo pintado (salidas a la plataforma, paso entre los hangares 17 y 18, calle 202 y su STOP) y la nivelacion del terreno
bajo la terminal. Las pidio el modelador de la zona al verla en el simulador el 29-12-2026. No anade ni quita piezas, y se puede repetir.
La nivelacion (NIVEL) la escribe tambien ala45_ground.py: si se vuelve a ejecutar aquel, hay que repetir este.

    python reference/tools/ala45_marco.py [--write]

u: metros a lo largo de la carretera (rumbo 43,2) desde 40.48110, -3.45016; v: metros hacia la plataforma.
"""
import argparse, math, re

from letoxml import XML_PATH

s, c = math.sin(math.radians(43.2)), math.cos(math.radians(43.2))
LAT0, LON0, M_LAT, M_LON = 40.48110, -3.45016, 111040, 84870
ASFALTO = {"surface": "{27C94335-87AB-4FBE-98FE-B16997A362BE}", "tiling": "18.010000"}


def uv(lat, lon):
    n, e = (lat - LAT0) * M_LAT, (lon - LON0) * M_LON
    return n * c + e * s, n * s - e * c


def ll(u, v):
    return LAT0 + (u * c + v * s) / M_LAT, LON0 + (u * s - v * c) / M_LON


def por_punto(f):
    return lambda p: [f(*q) for q in p]


def lleva(u0):
    """Mueve la pieza en u hasta que su borde de menos u quede en u0; repetirlo no la mueve mas."""
    def f(p):
        d = u0 - min(u for u, _ in p)
        return [(u + d, v) for u, v in p]
    return f


# nombre, caja (u0, u1, v0, v1) que solo contiene esa pieza, tinte, atributos, vertices, por que
CAMBIOS = [
    ("Main apron exit across", (-28.5, -19, 216, 282), (101, 105, 106), ASFALTO, por_punto(lambda u, v: (-27.4 if u < -24 else -20.6, v)), "salida oeste: hormigon claro en medio del asfalto; pasa a asfalto, del ancho de la calle"),
    ("Main apron exit across", (579, 606, 254, 285), (101, 105, 106), ASFALTO, None, "salida entre los edificios 15 y 16: mismo asfalto que la calle que llega"),
    ("Main apron exit across", (629, 644, 214, 285), (144, 135, 124), {}, por_punto(lambda u, v: (u, max(v, 246.0))), "salida entre el 16 y el hangar 17: se corta donde empieza la explanada y toma su tono"),
    ("Main apron yard across", (693, 716, 280, 289), (142, 133, 122), {}, None, "paso entre los hangares 17 y 18: el gris, menos marcado"),
    ("Main apron yard across", (693, 716, 276, 282.4), (148, 139, 128), {}, None, "paso entre los hangares 17 y 18: la banda clara, menos marcada"),
    ("Main apron yard across", (693, 716, 214, 277), (142, 133, 122), {}, por_punto(lambda u, v: (694.4 if u < 702 else 715.1, max(v, 249.0))), "paso entre los hangares 17 y 18: rectangulo limpio hasta la explanada"),
    ("Main apron asphalt across", (189, 214, 216, 282), None, {}, lleva(190.93), "calle 202: 1,4 m al oeste, donde esta en la vista aerea"),
    ("Service road side stop", (200, 212.5, 260, 282), None, {}, lleva(200.92), "su STOP, con ella"),
]
# Terreno bajo la terminal: u0, u1, v del centro, ancho y las dos alturas escritas. Con estas, medido en el simulador el 29-12-2026: de 599,45 a 600,06 m
NIVEL, U0, U1, VC, ANCHO, Z0, Z1 = "Ground - Ala 45 building", 481.6, 560.1, 230.0, 88.0, 598.80, 599.17


def dentro(p, caja):
    us, vs = zip(*p)
    return caja[0] < min(us) and max(us) < caja[1] and caja[2] < min(vs) and max(vs) < caja[3]


def limpia(p):
    """Sin vertices repetidos ni en medio de un lado recto."""
    r = []
    for q in p:
        if not r or abs(q[0] - r[-1][0]) + abs(q[1] - r[-1][1]) > .02:
            r.append(q)
    while len(r) > 3 and abs(r[0][0] - r[-1][0]) + abs(r[0][1] - r[-1][1]) < .02:
        r.pop()
    n = len(r)
    return [r[i] for i in range(n) if abs((r[i][0] - r[i - 1][0]) * (r[(i + 1) % n][1] - r[i][1]) - (r[i][1] - r[i - 1][1]) * (r[(i + 1) % n][0] - r[i][0])) > 1e-4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    t = open(XML_PATH, encoding="utf-8", newline="").read()
    for nombre, caja, tinte, atributos, mueve, porque in CAMBIOS:
        hay = []
        for m in re.finditer(r'[ \t]*<Apron displayName="%s"[^>]*>.*?</Apron>' % re.escape(nombre), t, re.S):
            p = [uv(float(x), float(y)) for x, y in re.findall(r'<Vertex lat="([-\d.]+)" lon="([-\d.]+)"', m[0])]
            if p and dentro(p, caja):
                hay.append((m, p))
        if len(hay) != 1:
            raise SystemExit(f"{nombre} {caja}: esperaba una pieza y hay {len(hay)}. No se ha escrito nada")
        m, p = hay[0]
        x = m[0]
        for k, v in atributos.items():
            x = re.sub(r' %s="[^"]*"' % k, ' %s="%s"' % (k, v), x, count=1)
        if tinte:
            x = re.sub(r'red="\d+" green="\d+" blue="\d+"', 'red="%d" green="%d" blue="%d"' % tinte, x, count=1)
        if mueve:
            g = re.search(r"[ \t]*<Vertex [^>]*>\r?\n", x)[0]
            sangria, fin = re.match(r"[ \t]*", g)[0], g[g.index(">") + 1:]
            i, j = x.index(g), x.index(">", x.rindex("<Vertex")) + 1 + len(fin)
            x = x[:i] + "".join('%s<Vertex lat="%.14f" lon="%.14f"/>%s' % (sangria, *ll(*q), fin) for q in limpia(mueve(p))) + x[j:]
        t = t[:m.start()] + x + t[m.end():]
        print(nombre, "|", porque)
    m = re.findall(r'<Rectangle displayName="%s"[^>]*>' % NIVEL, t)
    if len(m) != 1:
        raise SystemExit(f"{NIVEL}: esperaba uno y hay {len(m)}. No se ha escrito nada")
    (la, lo), (la2, lo2), r = ll(U0, VC), ll(U1, VC), m[0]
    for k, v in dict(width=f"{ANCHO:.6f}", latitude=repr(la), longitude=repr(lo), altitude=f"{Z0:.6f}", latitude2=repr(la2), longitude2=repr(lo2), altitude2=f"{Z1:.6f}").items():
        r = re.sub(r' %s="[^"]*"' % k, ' %s="%s"' % (k, v), r)
    t = t.replace(m[0], r)
    print(NIVEL, "| terreno a ras de la terminal: el simulador tiene ahi un bulto de unos 4 m")
    if a.write:
        open(XML_PATH, "w", encoding="utf-8", newline="").write(t)
    print("escrito" if a.write else "solo mirando: --write para guardar")


if __name__ == "__main__":
    main()
