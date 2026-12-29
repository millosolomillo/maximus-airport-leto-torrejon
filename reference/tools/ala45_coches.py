"""Compila PackageSources/Modules/leto-ala45-coches.wasm: los coches aparcados de la zona del Ala 45.

Son coches del juego base, llamados por su titulo. Es el mismo programa que el de la parcela del museo (naves_coches.cpp y naves_coches.py, que
tienen que estar al lado y no se modifican) con los sitios de ala45_coches.txt: los pone de dia, con el avion a menos de 2,5 km, y los retira
de noche, porque encienden los faros solos. LETO.xml no se toca. Necesita las herramientas WASM del SDK de MSFS 2024 y que PackageDefinitions
tenga el grupo "modules" (lo trae 3d-modeling).

    python reference/tools/ala45_coches.py [--sdk PATH] [--salida PATH]
"""
import os, sys, tempfile
import naves_coches as N

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "..", "PackageSources", "Modules", "leto-ala45-coches.wasm")
LAT0, LON0 = 40.48110, -3.45016                                              # origen de los ejes u, v de esta zona; el rumbo es el mismo que el del museo


def main():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(AQUI, "ala45_coches.txt"), encoding="utf-8") as a, open(os.path.join(tmp, "naves_coches.txt"), "w", encoding="utf-8") as b:
            b.write(a.read())
        with open(os.path.join(AQUI, "naves_coches.cpp"), encoding="utf-8") as fh:
            programa = fh.read()
        if programa.count('"LETO naves coches"') != 1:
            sys.exit("naves_coches.cpp ha cambiado: revisar el nombre de la conexion")
        with open(os.path.join(tmp, "naves_coches.cpp"), "w", encoding="utf-8") as fh:
            fh.write(programa.replace('"LETO naves coches"', '"LETO Ala 45 coches"'))
        N.AQUI, N.LAT0, N.LON0 = tmp, LAT0, LON0
        if not any(x.startswith("--salida") for x in sys.argv):
            sys.argv += ["--salida", SALIDA]
        N.main()


if __name__ == "__main__":
    main()
