"""Compila PackageSources/Modules/leto-claex-coches.wasm: los coches aparcados de la zona del CLAEX.

Son coches del juego base, llamados por su titulo. Es el mismo programa que el de la parcela del museo (naves_coches.cpp y naves_coches.py, que
tienen que estar al lado y no se modifican) con los sitios de claex_coches.txt: los pone de dia, con el avion a menos de 2,5 km, y los retira
de noche, porque encienden los faros solos. LETO.xml no se toca. Necesita las herramientas WASM del SDK de MSFS 2024 y que PackageDefinitions
tenga el grupo "modules". Los sitios van en los ejes s, t de claex.py, con el giro a izquierdas desde s.

    python reference/tools/claex_coches.py [--sdk PATH] [--salida PATH]
"""
import math, os, sys, tempfile
import naves_coches as N
from claex import latlon
from hangar_claex_entorno import rumbo

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "..", "PackageSources", "Modules", "leto-claex-coches.wasm")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(AQUI, "claex_coches.txt"), encoding="utf-8") as a, open(os.path.join(tmp, "naves_coches.txt"), "w", encoding="utf-8") as b:
            for x in a:
                if x[0] != "#":
                    n, s, t, g = x.split("|"); s, t, g = float(s), float(t), math.radians(float(g))
                    b.write(f"{n}|{s}|{t}|{rumbo(s, t, math.cos(g), math.sin(g)):.2f}\n")
        with open(os.path.join(AQUI, "naves_coches.cpp"), encoding="utf-8") as fh:
            programa = fh.read()
        if programa.count('"LETO naves coches"') != 1:
            sys.exit("naves_coches.cpp ha cambiado: revisar el nombre de la conexion")
        with open(os.path.join(tmp, "naves_coches.cpp"), "w", encoding="utf-8") as fh:
            fh.write(programa.replace('"LETO naves coches"', '"LETO CLAEX coches"'))
        N.AQUI, N.ll = tmp, lambda s, t: latlon((s, t))
        if not any(x.startswith("--salida") for x in sys.argv):
            sys.argv += ["--salida", SALIDA]
        N.main()


if __name__ == "__main__":
    main()
