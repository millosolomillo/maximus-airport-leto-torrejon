"""Afina en LETO.xml el relieve de los dos monticulos de tierra del suroeste, con las alturas del modelo del terreno del IGN.

python reference/tools/suroeste_monticulos.py [--xml RUTA] [--write] [--remove]

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada; --remove lo quita. Solo toca sus propios Rectangle.
Las alturas estan en suroeste_monticulos.txt. No son las que se ven, por dos cosas medidas en el simulador:
- un Heightmap pide la altura sobre el elipsoide, 51,81 m mas que sobre el mar; sin sumarla, el terreno sale 45 m hundido;
- el aeropuerto aplasta despues el relieve, un 2 % en el extremo oeste y hasta un 28 % en el este, y aqui va aumentado para compensarlo.
No llegan a la plataforma ni a la calle de rodaje.
"""
import argparse, math, os, re

from letoxml import ROOT, XML_PATH
from suroeste import ll

TAG, INDICE = "Suroeste monticulo", 25401
SURFACE = "{47D48287-3ADE-4FC5-8BEC-B6B36901E612}"        # la misma que los del SAER
DATOS = os.path.join(ROOT, "reference", "tools", "suroeste_monticulos.txt")


def rectangulos():
    F = [r.strip() for r in open(DATOS, encoding="utf-8") if r[0] != "#"]
    for i, (c, h) in enumerate(zip(F[::2], F[1::2])):
        n, *v = c.split("|")
        a, x, g, largo, ancho, falloff = map(float, v[:6])
        q, H = math.radians(g), h.split()
        nb = int(v[6])
        assert len(H) % nb == 0
        assert 630 < min(map(float, H)) and max(map(float, H)) < 670, "alturas sin pasar al elipsoide"
        medio = sum(map(float, H)) / len(H)
        (la, lo), (la2, lo2) = (ll(a + s * math.cos(q), x + s * math.sin(q)) for s in (-largo / 2, largo / 2))
        # las alturas van por filas, del lado 1 al 2, y en cada fila de izquierda a derecha mirando del 1 al 2
        yield (f'\t<Rectangle displayName="{TAG} {n}" groupIndex="{INDICE + i}" width="{ancho:.6f}" falloff="{falloff:.6f}" surface="{SURFACE}" priority="{i}" precision="TRUE" forceElevation="FALSE"'
               f' latitude="{la:.14f}" longitude="{lo:.14f}" altitude="{medio:.6f}" latitude2="{la2:.14f}" longitude2="{lo2:.14f}" altitude2="{medio:.6f}">\n'
               f'\t\t<Heightmap width="{nb}" data="{" ".join(H)}"/>\n\t</Rectangle>\n')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s, old = re.subn(rf'\t<Rectangle displayName="{TAG} [^>]*?>.*?</Rectangle>\n', "", raw.replace("\r\n", "\n"), flags=re.S)
    R = [] if a.remove else list(rectangulos())
    if {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)} & set(range(INDICE, INDICE + len(R))):
        raise SystemExit("indices de grupo ya usados: cambiar INDICE")
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", "".join(R) + "\t<Airport ")
    print(f"quitados {old} rectangulos de terreno, puestos {len(R)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
