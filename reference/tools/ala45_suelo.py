"""Pinta en LETO.xml el suelo de la zona del Ala 45: calles, aparcamientos, tierra, juntas, desgaste y pintura.

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada; --remove lo quita.
python reference/tools/ala45_suelo.py [--write] [--remove]

Los dibujos estan en ala45_suelo.txt, al lado de este script: nombre, material, color, nivel, opacidad, borde, girado y puntos en metros
(u a lo largo de la carretera, rumbo 43,2, desde 40.48110, -3.45016; v hacia la plataforma). Usa los dos materiales que ya usa el autor.
Todos los niveles son negativos y quedan por debajo de los suyos: donde se cruzan, se ve lo suyo.
"""
import argparse, math, os, re

from letoxml import XML_PATH

TAG, PRIMERO = "Suelo Ala 45", 40001
LAT0, LON0, RUMBO, M_LAT, M_LON = 40.48110, -3.45016, 43.2, 111040.0, 84870.0
MATERIAL = {"P": ("{5F176ECE-1D3C-4F09-90E6-767E651D5FDA}", 17.010002), "N": ("{27C94335-87AB-4FBE-98FE-B16997A362BE}", 18.01)}


def ll(u, v):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (u * c + v * s) / M_LAT, LON0 + (u * s - v * c) / M_LON


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s, old = re.subn(rf'\t*<Apron displayName="{TAG} [^"]*".*?</Apron>\n', "", raw.replace("\r\n", "\n"), flags=re.S)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ala45_suelo.txt"), encoding="utf-8") as fh:
        filas = [] if a.remove else [r.rstrip("\n").split("|") for r in fh if r[0] != "#"]
    usados = {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)}
    if usados & set(range(PRIMERO, PRIMERO + len(filas))):
        raise SystemExit("indices de grupo ya usados: cambiar PRIMERO")
    new = []
    for i, (nombre, mat, color, nivel, opaco, borde, girado, puntos) in enumerate(filas):
        g, t = MATERIAL[mat]
        r, v, z = color.split()
        new.append(f'\t\t\t<Apron displayName="{TAG} {nombre}" parentGroupID="1" groupIndex="{PRIMERO + i}" surface="{g}" drawSurface="TRUE" drawDetail="TRUE" '
                   f'localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" priority="{nivel}" tiling="{t:.6f}" heading="{math.radians(360 - RUMBO - 90 * int(girado)):.6f}" '
                   f'falloff="{float(borde):.6f}" opacity="{opaco}" groundMerging="FALSE" excludeVegetationAround="FALSE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                   f'\t\t\t\t<Coloration red="{r}" green="{v}" blue="{z}" alpha="255" override="TRUE"/>\n')
        c = [float(x) for x in puntos.split()]
        new += ['\t\t\t\t<Vertex lat="%.10f" lon="%.10f"/>\n' % ll(*q) for q in zip(c[::2], c[1::2])] + ["\t\t\t</Apron>\n"]
    assert s.count("</Aprons>") == 1
    at = s.rindex("\n", 0, s.index("</Aprons>")) + 1
    s = s[:at] + "".join(new) + s[at:]
    print(f"quitados {old}, puestos {len(filas)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
