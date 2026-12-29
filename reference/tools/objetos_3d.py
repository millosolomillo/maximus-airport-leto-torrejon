"""Coloca en LETO.xml todos los objetos de la rama 3d-objetos, en el orden bueno, y comprueba que el paquete los lleva enteros. Es lo que hay que pasar al integrar.

    python reference/tools/objetos_3d.py             solo comprueba
    python reference/tools/objetos_3d.py --write     coloca y comprueba

Cada script solo cambia lo que lleva su etiqueta y se puede repetir. Dos avisos:
- ala45_marco.py cambia nueve piezas del suelo del autor. Va el ultimo, y otra vez si se vuelve a ejecutar ala45_ground.py.
- Los coches no van en LETO.xml: los ponen los modulos de PackageSources/Modules (naves_coches.py y ala45_coches.py los compilan).
"""
import collections, glob, json, os, re, subprocess, sys

from letoxml import ROOT, XML_PATH

ORDEN = ["torre_luz", "poste_focos", "postes_qra", "vor", "naves", "naves_suelo", "naves_verde", "naves_personas", "aviones", "ala45", "ala45_suelo", "ala45_verde", "ala45_marco"]
AQUI = os.path.dirname(os.path.abspath(__file__))

if "--write" in sys.argv:
    for n in ORDEN:
        print("==", n, flush=True)
        subprocess.run([sys.executable, os.path.join(AQUI, n + ".py"), "--write"], check=True)

mal = []
xml = open(XML_PATH, encoding="utf-8").read()
lib, sin_poner, modelos = os.path.join(ROOT, "PackageSources", "ModelLib"), [], {}
for f in sorted(glob.glob(os.path.join(lib, "LETO_*", "*.xml"))):
    g = re.search(r'<ModelInfo[^>]*guid="([^"]+)"', open(f, encoding="utf-8").read())[1].upper()
    n = os.path.basename(f)[:-4]
    if g in modelos:
        mal.append(f"GUID repetido: {n} y {modelos[g]}")
    modelos[g] = n
    if g not in xml.upper():
        sin_poner.append(n)
    for h in glob.glob(os.path.join(os.path.dirname(f), "*.gltf")):
        j = json.load(open(h, encoding="utf-8"))
        for u in [b["uri"] for b in j.get("buffers", [])] + [i["uri"] for i in j.get("images", [])]:
            if not os.path.exists(os.path.join(os.path.dirname(h), u)):
                mal.append(f"{os.path.basename(h)}: falta {os.path.basename(u)}")
d = open(os.path.join(ROOT, "PackageDefinitions", "maximus-airport-leto-torrejon.xml"), encoding="utf-8").read()
if len(re.findall(r"<AssetDir>PackageSources\\ModelLib\\?</AssetDir>", d)) != 1:
    mal.append("PackageDefinitions: tiene que haber un solo grupo modelLib")
if glob.glob(os.path.join(ROOT, "PackageSources", "Modules", "*.wasm")) and "PackageSources\\Modules\\" not in d:
    mal.append("PackageDefinitions: falta el grupo modules; sin el no salen los coches")
rep = [k for k, n in collections.Counter(re.findall(r'<(\w+) [^>]*?groupIndex="(\d+)"', xml)).items() if n > 1]
if rep:
    mal.append(f"groupIndex repetidos: {rep[:5]}")
print(len(modelos), "modelos; sin colocar en LETO.xml:", ", ".join(sin_poner) or "ninguno")
print("MAL:\n  " + "\n  ".join(mal) if mal else "todo bien")
sys.exit(bool(mal))
