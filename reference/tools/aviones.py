"""Coloca en LETO.xml los cuatro aviones expuestos entre los hangares grandes de la zona de naves (LETO_Avion_*).

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
python reference/tools/aviones.py [--write]

Posicion y rumbo medidos en la imagen aerea de 2026, solo mirada (unos 0,5 m y 3 grados de margen).
u: metros a lo largo de la carretera (rumbo 43,2) desde 40.49074, -3.43825; v: metros hacia la plataforma.
"""
import argparse, math, re, uuid

from letoxml import XML_PATH

TAG = "Aviones"
LAT0, LON0, RUMBO, M_LAT, M_LON = 40.49074, -3.43825, 43.2, 111040.0, 84870.0
# u, v del centro, angulo del morro (90 = hacia la plataforma), modelo
OBJETOS = [
    (575.4, 174.5, 90, "F86F"),
    (575.2, 195.3, 90, "F104G"),
    (565.6, 191.0, 111.7, "RF4C"),
    (584.0, 189.3, 71, "F4C"),
]
guid = lambda n: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + n)).upper() + "}"


def ll(u, v):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (u * c + v * s) / M_LAT, LON0 + (u * s - v * c) / M_LON


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = raw.replace("\r\n", "\n")
    s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} \d+ .*?</SceneryObject>\n', "", s, flags=re.S)
    new = ""
    for i, (u, v, g, m) in enumerate(OBJETOS, 1):
        la, lo = ll(u, v)
        new += (f'\t<SceneryObject displayName="{TAG} {i} {m}" lat="{la:.14f}" lon="{lo:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                f'heading="{(RUMBO - g) % 360:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                f'\t\t<LibraryObject name="{guid("LETO_Avion_" + m)}" scale="1.000000"/>\n\t</SceneryObject>\n')
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestos {len(OBJETOS)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
