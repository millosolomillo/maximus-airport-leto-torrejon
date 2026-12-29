"""Coloca en LETO.xml el DVOR/DME VTZ (LETO_VOR) y, a 100 m, su poste monitor (LETO_VOR_Monitor). La radioayuda (<Vor>) no se toca: la escribe navaids.py.

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
python reference/tools/vor.py [--write]

Posicion: la del AIP (AD 2.19), 40 28 32.2N 003 28 19.3W, con las decimas de mas de ENAIRE. En la imagen aerea coincide a unos 2 m.
Orientacion: el modelo ya va orientado (x este, y norte), por los pilares en tres fotos tomadas desde la carretera, solo miradas. Se coloca con rumbo 180.
Poste monitor: deducido de esas tres fotos, +-3 m. Que sea el monitor del VOR es una suposicion.
"""
import argparse, re, uuid

from letoxml import XML_PATH

TAG = "VOR_VTZ"
LAT0, LON0, M_LAT, M_LON = 40.4756027802, -3.4720333299, 111040.0, 84880.0
# metros al este y al norte del centro, modelo
OBJETOS = [
    (0.0, 0.0, "LETO_VOR"),
    (91.2, 41.5, "LETO_VOR_Monitor"),
]
guid = lambda n: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + n)).upper() + "}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = raw.replace("\r\n", "\n")
    s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} \d+".*?</SceneryObject>\n', "", s, flags=re.S)
    new = "".join(f'\t<SceneryObject displayName="{TAG} {i}" lat="{LAT0 + n / M_LAT:.14f}" lon="{LON0 + e / M_LON:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                  f'heading="180.000000" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                  f'\t\t<LibraryObject name="{guid(m)}" scale="1.000000"/>\n\t</SceneryObject>\n' for i, (e, n, m) in enumerate(OBJETOS, 1))
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestos {len(OBJETOS)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
