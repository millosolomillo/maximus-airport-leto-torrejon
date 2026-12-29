"""Coloca en LETO.xml las personas de la parcela del museo del Ala 12.

Son figuras animadas del juego base, llamadas por su codigo como hace el autor con Pilot_Male_Casual_IDLE: no se anade ningun modelo.
Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada; --remove lo quita.

    python reference/tools/naves_personas.py [--write] [--remove]

El simulador no trae militares: son operarios de tierra con chaleco, en los dos hangares a los que se llega rodando. Los sitios son inventados.
"""
import argparse, math, re

from letoxml import XML_PATH

TAG = "Personas naves"
LAT0, LON0, RUMBO, M_LAT, M_LON = 40.49074, -3.43825, 43.2, 111040.0, 84870.0
MODELO = {"operario": "B6CDB0B2-D683-4489-A928-4098EC128A6C",                  # Tarmac_Worker_Idle
          "operario2": "09DF2956-FF97-4CA7-90B0-3B5D06AE82CE"}                 # TarmacWorker_Idle_Long
# modelo, u, v y el punto (u, v) al que mira
PERSONAS = [
    ("operario", 622.4, 218.6, 621.6, 221.0), ("operario2", 622.0, 220.2, 622.3, 218.9),      # hangar B: dos juntos, a un lado del porton abierto
    ("operario2", 531.5, 206.0, 540.0, 222.0),                                                # hangar A: uno, mirando hacia la plataforma
]


def ll(u, v):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (u * c + v * s) / M_LAT, LON0 + (u * s - v * c) / M_LON


def bloque():
    t = ""
    for i, (m, u, v, a, b) in enumerate(PERSONAS, 1):
        h = (RUMBO - math.degrees(math.atan2(b - v, a - u))) % 360
        t += ('\t<SceneryObject displayName="%s %d %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" '
              'snapToGround="TRUE" snapToNormal="FALSE">\n\t\t<LibraryObject name="{%s}" scale="1.000000"/>\n\t</SceneryObject>\n') % (TAG, i, m, *ll(u, v), h, MODELO[m])
    return t


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} [^"]*".*?</SceneryObject>\n', "", raw.replace("\r\n", "\n"), flags=re.S)
    assert s.count("\t<Airport ") == 1
    if not a.remove:
        s = s.replace("\t<Airport ", bloque() + "\t<Airport ")
    print(f"quitadas {old}, puestas {0 if a.remove else len(PERSONAS)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
