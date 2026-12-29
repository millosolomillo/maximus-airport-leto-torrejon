"""Coloca en LETO.xml las 15 torres de iluminacion de la plataforma (LETO_Torre_Luz_30) y sus luces (LETO_Torre_Luz_Conjunto).

Las luces van aparte, en un solo objeto de 2 km: el simulador deja de dibujar lo que ocupa menos del 0,5 % de la pantalla, y con cada torre se iban sus luces a unos 3-5 km.
El AIP (AD 2 LETO) da 16 postes en PE1-PE6; aqui van 15 y el otro, mas bajo, en poste_focos.py. El objeto de las luces lleva tambien la suya.

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
python reference/tools/torre_luz.py [--write]

Posiciones: pie de la sombra en la ortofoto de 2009 de la Comunidad de Madrid (CC BY 4.0), +-1 m, comprobado con la imagen actual de Esri, solo mirada (18_pies.py).
Altura: 30 m para todas, por decision de quien modela. El laser MDSn del IGN (CC BY 4.0) da 30 m en ocho; la 13, la 14 y la 15, por la sombra; en las torres 6 a 9
el laser y la foto (6) o solo la sombra, +-2 m (7, 8 y 9), apuntan a unos 37 m.
"""
import argparse, re, uuid

from letoxml import XML_PATH

TAG = "TorreLuz"
FRENTE = 311.07          # rumbo del frente (-Y en Blender): perpendicular al borde sur, hacia la plataforma
LAT0, LON0, M_LAT, M_LON = 40.485553340645886, -3.4488958658198423, 111040.0, 84870.0
# altura del modelo, metros al este y al norte del origen, altura estimada en la realidad
TORRES = [
    (30, -499.3, -537.4),    # laser y sombra
    (30, -178.5, -200.3),    # laser y sombra
    (30, -119.0, -139.0),    # laser y sombra
    (30, -77.0, -94.0),      # laser y sombra
    (30, 3.7, -8.5),         # laser y sombra
    (30, 340.3, 346.1),      # unos 37 m: laser y foto, junto a la torre de control
    (30, 473.0, 489.0),      # unos 37 m: sombra
    (30, 591.3, 612.0),      # unos 37 m: sombra
    (30, 655.3, 678.3),      # unos 37 m: sombra
    (30, 994.4, 1039.2),     # laser y sombra
    (30, 1077.0, 1127.0),    # laser y sombra
    (30, 1162.0, 1216.9),    # laser y sombra
    (30, 911.1, 950.5),      # sombra en 2009; el laser no la da
    (30, -577.2, -619.4),    # no estaba en 2009: solo imagen actual, pie tapado por un arbol, +-2 m
    (30, 829.1, 862.9),      # no estaba en 2009: solo imagen actual, +-2 m
]


ORIGEN = 6                # la torre donde se apoya el objeto de las luces; las alturas van dentro del modelo


def guid(h):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"maximus-airport-leto-torrejon/LETO_Torre_Luz_{h}")).upper() + "}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = raw.replace("\r\n", "\n")
    s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} \d+".*?</SceneryObject>\n', "", s, flags=re.S)
    new = "".join(f'\t<SceneryObject displayName="{TAG} {i}" lat="{LAT0 + n / M_LAT:.14f}" lon="{LON0 + e / M_LON:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                  f'heading="{FRENTE:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                  f'\t\t<LibraryObject name="{guid(h)}" scale="1.000000"/>\n\t</SceneryObject>\n' for i, (h, e, n) in enumerate([*TORRES, ("Conjunto", *TORRES[ORIGEN - 1][1:])], 1))
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitadas {old}, puestas {len(TORRES)} y sus luces")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
