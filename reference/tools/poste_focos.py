"""Coloca en LETO.xml el poste bajo de focos de la PE4 (LETO_Poste_Focos). Su luz va en LETO_Torre_Luz_Conjunto, que coloca torre_luz.py.

Con las 15 torres completa los 16 postes que el AIP (AD 2 LETO) da en PE1-PE6.
Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
python reference/tools/poste_focos.py [--write]

Posicion, altura (+-2 m) y rumbo: deducidos de la sombra y de los focos en la imagen aerea actual de Google, solo mirada; el pie queda en la sombra de un edificio.
"""
import argparse, re, uuid

from letoxml import XML_PATH

TAG = "PosteFocos"
LAT0, LON0, M_LAT, M_LON = 40.485553340645886, -3.4488958658198423, 111040.0, 84870.0
# metros al este y al norte del origen, rumbo del frente
POSTES = [
    (134.9, 133.4, 348),
]
GUID = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/LETO_Poste_Focos")).upper() + "}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = raw.replace("\r\n", "\n")
    s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} \d+".*?</SceneryObject>\n', "", s, flags=re.S)
    new = "".join(f'\t<SceneryObject displayName="{TAG} {i}" lat="{LAT0 + n / M_LAT:.14f}" lon="{LON0 + e / M_LON:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                  f'heading="{r:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                  f'\t\t<LibraryObject name="{GUID}" scale="1.000000"/>\n\t</SceneryObject>\n' for i, (e, n, r) in enumerate(POSTES, 1))
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestos {len(POSTES)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
