"""Coloca en LETO.xml los cuatro postes de luz del hangar QRA del fondo de la C7 (LETO_Poste_QRA_Simple y _Doble) y el objeto con sus luces (LETO_Poste_QRA_Luces).

Las luces van aparte, en un solo objeto grande, para que se vean desde lejos: un poste de 8 m deja de dibujarse pronto.
Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
python reference/tools/postes_qra.py [--write]

Posicion (+-0,5 m): pies leidos en la imagen aerea de 2009 y en las actuales, solo miradas. Alturas por la sombra (+-1 m).
Numero de focos: puntos claros de la imagen. Rumbo hacia el que alumbran: supuesto; en el SE, el segundo foco queda al sureste en la imagen.
"""
import argparse, re, uuid

from letoxml import XML_PATH

TAG = "PosteQRA"
LAT0, LON0, M_LAT, M_LON = 40.485553340645886, -3.4488958658198423, 111040.0, 84870.0
# metros al este y al norte del origen, rumbo del frente, tipo
POSTES = [
    (1536.3, 2288.6, 168, "Simple"),        # noroeste
    (1581.8, 2289.8, 212, "Simple"),        # noreste
    (1520.6, 2195.3, 22, "Simple"),         # suroeste
    (1568.4, 2197.1, 314, "Doble"),         # sureste
]
guid = lambda t: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/LETO_Poste_QRA_" + t)).upper() + "}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = raw.replace("\r\n", "\n")
    s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} \w+".*?</SceneryObject>\n', "", s, flags=re.S)
    poner = [(str(i), *q) for i, q in enumerate(POSTES, 1)] + [("Luces", *POSTES[-1][:2], 0, "Luces")]      # las luces, con origen en el poste SE y frente al norte
    new = "".join(f'\t<SceneryObject displayName="{TAG} {i}" lat="{LAT0 + n / M_LAT:.14f}" lon="{LON0 + e / M_LON:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                  f'heading="{r:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                  f'\t\t<LibraryObject name="{guid(t)}" scale="1.000000"/>\n\t</SceneryObject>\n' for i, e, n, r, t in poner)
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestos {len(poner)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
