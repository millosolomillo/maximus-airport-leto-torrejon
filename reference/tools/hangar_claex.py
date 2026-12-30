"""Coloca LETO_CLAEX (el hangar del CLAEX) en LETO.xml. Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.

python reference/tools/hangar_claex.py [--write]
"""
import argparse, re, uuid

from letoxml import XML_PATH

MODEL = "LETO_CLAEX"
TAG = "Hangar CLAEX"                  # unico en todo LETO.xml: por el se encuentra y se sustituye lo nuestro
# latitud, longitud, metros sobre el suelo, rumbo geografico del frente (-Y en Blender)
PLACED = [(40.49155182, -3.46090103, 0.055, 134.6)]   # centro de la linea de puertas; origen a 601,67 m, medido en el simulador el 30-12-2026

guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + MODEL)).upper() + "}"
p = argparse.ArgumentParser()
p.add_argument("--xml", default=XML_PATH)
p.add_argument("--write", action="store_true")
a = p.parse_args()
raw = open(a.xml, encoding="utf-8", newline="").read()
s = raw.replace("\r\n", "\n")
s, old = re.subn(rf'\t<SceneryObject displayName="{re.escape(TAG)} \d+".*?</SceneryObject>\n', "", s, flags=re.S)
new = "".join(f'\t<SceneryObject displayName="{TAG} {i}" lat="{lat:.14f}" lon="{lon:.14f}" alt="{alt:.14f}" pitch="0.000000" bank="0.000000" '
              f'heading="{hdg:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="{"FALSE" if alt else "TRUE"}" snapToNormal="FALSE">\n'
              f'\t\t<LibraryObject name="{guid}" scale="1.000000"/>\n\t</SceneryObject>\n' for i, (lat, lon, alt, hdg) in enumerate(PLACED, 1))
assert s.count("\t<Airport ") == 1
s = s.replace("\t<Airport ", new + "\t<Airport ")
print(f"quitados {old}, puestos {len(PLACED)}")
if a.write:
    open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)
