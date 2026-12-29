"""Coloca en LETO.xml el recinto de radio del INTA: tres torres con antenas, la nave de cubierta curva y la caseta de ladrillo. No toca nada mas.

Solo son modelos: no lleva ninguna radioayuda ni frecuencia.
Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
Posicion: de la imagen aerea; la de las torres, por el pie de su sombra, y contrastada con una foto hecha desde la C5.
Rumbo: el eje X de los modelos es el de la pista (43.38), asi que el frente (-Y en Blender) queda a 133.38.
Los edificios y arboles del simulador en ese sitio los quita no_trees.py ("INTA radio site").

python reference/tools/inta_radio.py [--write]
"""
import argparse, re, uuid

from letoxml import XML_PATH

TAG = "INTA radio"                   # todo lo nuestro se llama "INTA radio <objeto> n": por ahi se encuentra y se sustituye
HDG = 133.38
PLACED = {                           # latitud y longitud
    "LETO_INTA_Torre": [(40.4960030274, -3.4552369730),
                        (40.4960702997, -3.4551601913),
                        (40.4961226618, -3.4550953741)],
    "LETO_INTA_Nave": [(40.4961136919, -3.4549944891)],
    "LETO_INTA_Caseta": [(40.4959620974, -3.4550230859)],
}
p = argparse.ArgumentParser()
p.add_argument("--xml", default=XML_PATH)
p.add_argument("--write", action="store_true")
a = p.parse_args()
raw = open(a.xml, encoding="utf-8", newline="").read()
s = raw.replace("\r\n", "\n")
s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} LETO_INTA\w* \d+".*?</SceneryObject>\n', "", s, flags=re.S)
new = ""
for model, where in PLACED.items():
    guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + model)).upper() + "}"
    for i, (lat, lon) in enumerate(where, 1):
        new += (f'\t<SceneryObject displayName="{TAG} {model} {i}" lat="{lat:.14f}" lon="{lon:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                f'heading="{HDG:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                f'\t\t<LibraryObject name="{guid}" scale="1.000000"/>\n\t</SceneryObject>\n')
assert s.count("\t<Airport ") == 1
s = s.replace("\t<Airport ", new + "\t<Airport ")
print(f"quitados {old}, puestos {sum(map(len, PLACED.values()))}")
if a.write:
    open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)
