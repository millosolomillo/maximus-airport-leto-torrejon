"""Coloca en LETO.xml el TACAN TJZ (LETO_TACAN: antena, torre y caseta) y el destello de sus balizas (LETO_TACAN_Luces), en el mismo sitio. La radioayuda (<Vor>) no se toca: la escribe navaids.py.

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
Posicion: la de ENAIRE (enaire/navaids.geojson), la misma de la radioayuda. En imagen reciente y en la oficial de 2009 cae en el pie de la antena, a menos de 1 m.
Rumbo: el frente mira a la pista (43.38 + 90); la caseta esta alineada con ella.

python reference/tools/tacan.py [--write]
"""
import argparse, re, uuid

from letoxml import XML_PATH

MODELS = ("LETO_TACAN", "LETO_TACAN_Luces")
TAG = "TACAN_TJZ"                    # unico en todo LETO.xml: por el se encuentra y se sustituye lo nuestro
# latitud, longitud, metros sobre el suelo, rumbo geografico del frente (-Y en Blender)
PLACED = [(40.4988942203, -3.4454880800, 0.0, 133.38)]

guid = lambda model: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + model)).upper() + "}"
p = argparse.ArgumentParser()
p.add_argument("--xml", default=XML_PATH)
p.add_argument("--write", action="store_true")
a = p.parse_args()
raw = open(a.xml, encoding="utf-8", newline="").read()
s = raw.replace("\r\n", "\n")
s, old = re.subn(rf'\t<SceneryObject displayName="{re.escape(TAG)} \d+".*?</SceneryObject>\n', "", s, flags=re.S)
new = "".join(f'\t<SceneryObject displayName="{TAG} {i}" lat="{lat:.14f}" lon="{lon:.14f}" alt="{alt:.14f}" pitch="0.000000" bank="0.000000" '
              f'heading="{hdg:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="{"FALSE" if alt else "TRUE"}" snapToNormal="FALSE">\n'
              f'\t\t<LibraryObject name="{guid(model)}" scale="1.000000"/>\n\t</SceneryObject>\n' for i, (model, (lat, lon, alt, hdg)) in enumerate([(m, w) for w in PLACED for m in MODELS], 1))
assert s.count("\t<Airport ") == 1
s = s.replace("\t<Airport ", new + "\t<Airport ")
print(f"quitados {old}, puestos {len(PLACED) * len(MODELS)}")
if a.write:
    open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)
