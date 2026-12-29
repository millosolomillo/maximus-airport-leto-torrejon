"""Coloca en LETO.xml el radar PAR (LETO_PAR) y sus casetas. No toca nada mas.

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
Posicion: la antena se ha situado con dos fotos publicas (torre y casetas como referencia) y con la imagen aerea; las casetas, por su tejado en la imagen aerea.
Las casetas beis y de ladrillo se repiten a lo largo de la pista: siete y ocho.
Rumbo: el eje X de los modelos es el de la pista (43.38), asi que el frente (-Y en Blender) queda a 133.38.

python reference/tools/par.py [--write]
"""
import argparse, re, uuid

from letoxml import XML_PATH

TAG = "PAR"                          # todo lo nuestro se llama "PAR <objeto> n": por ahi se encuentra y se sustituye
HDG = 133.38
PLACED = {
    "LETO_PAR": [(40.4943749012, -3.4459366508)],
    "LETO_PAR_Luces": [(40.4943749012, -3.4459366508)],          # destello de la baliza, en el mismo sitio que la antena (blender/leto_luces/luces.py)
    "LETO_PAR_Caseta_Blanca": [(40.4937550939, -3.4455223259)],
    "LETO_PAR_Caseta_Beis": [(40.4873251877, -3.4535389563),
              (40.4890711930, -3.4513752078),
              (40.4908570050, -3.4491646187),
              (40.4923505887, -3.4473149565),
              (40.4935680207, -3.4458103780),
              (40.4946984546, -3.4444110566),
              (40.4958661750, -3.4429665535)],
    "LETO_PAR_Caseta_Ladrillo": [(40.4857170880, -3.4555173893),
              (40.4872340972, -3.4536419756),
              (40.4889801025, -3.4514782272),
              (40.4907659145, -3.4492676380),
              (40.4922594981, -3.4474179759),
              (40.4934769302, -3.4459133973),
              (40.4946073641, -3.4445140759),
              (40.4957750845, -3.4430695729)],
}
p = argparse.ArgumentParser()
p.add_argument("--xml", default=XML_PATH)
p.add_argument("--write", action="store_true")
a = p.parse_args()
raw = open(a.xml, encoding="utf-8", newline="").read()
s = raw.replace("\r\n", "\n")
s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} LETO_PAR\w* \d+".*?</SceneryObject>\n', "", s, flags=re.S)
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
