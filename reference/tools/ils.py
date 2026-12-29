"""Coloca en LETO.xml los modelos del ILS de la pista 22: localizador y su caseta, senda con el DME y su caseta, y los equipos de al lado. No toca nada mas.

Solo son modelos: la radioayuda (ITJA) la escribe runway_aids.py y aqui no se cambia.
Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
Posicion: coordenadas del Real Decreto 120/2019 para el localizador y la senda, ajustadas menos de un metro con la imagen aerea; lo demas, de la imagen aerea.
Rumbo: el eje X de los modelos es el de la pista (43.38), asi que el frente (-Y en Blender) queda a 133.38.

python reference/tools/ils.py [--write]
"""
import argparse, re, uuid

from letoxml import XML_PATH
from runway import latlon

TAG = "ILS"                          # todo lo nuestro se llama "ILS <objeto> n": por ahi se encuentra y se sustituye
HDG = 133.38
PLACED = {                           # con runway.latlon: metros a lo largo del eje de pista y a su izquierda, mirando a la 22
    "LETO_ILS_LOC": [(-2765.3, -.66)],
    "LETO_ILS_LOC_Luces": [(-2765.3, -.66)],                        # destellos de las balizas, en el mismo sitio que su objeto (blender/leto_luces/luces.py)
    "LETO_ILS_Caseta": [(-2771.7, -83.9)],
    "LETO_ILS_GP": [(1422.2, 109.1)],
    "LETO_ILS_GP_Luces": [(1422.2, 109.1)],
    "LETO_ILS_Equipos": [(1399.3, 109.9)],
}
p = argparse.ArgumentParser()
p.add_argument("--xml", default=XML_PATH)
p.add_argument("--write", action="store_true")
a = p.parse_args()
raw = open(a.xml, encoding="utf-8", newline="").read()
s = raw.replace("\r\n", "\n")
s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} LETO_ILS\w* \d+".*?</SceneryObject>\n', "", s, flags=re.S)
new = ""
for model, where in PLACED.items():
    guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + model)).upper() + "}"
    for i, (along, left) in enumerate(where, 1):
        lat, lon = latlon((1829 + along, left))
        new += (f'\t<SceneryObject displayName="{TAG} {model} {i}" lat="{lat:.14f}" lon="{lon:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                f'heading="{HDG:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                f'\t\t<LibraryObject name="{guid}" scale="1.000000"/>\n\t</SceneryObject>\n')
assert s.count("\t<Airport ") == 1
s = s.replace("\t<Airport ", new + "\t<Airport ")
print(f"quitados {old}, puestos {sum(map(len, PLACED.values()))}")
if a.write:
    open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)
