"""Coloca en LETO.xml los ocho puestos de combustible y el suelo de los tres campos entre la pista y la plataforma.

python reference/tools/depositos.py [--xml RUTA] [--write] [--remove] [--solo puestos|suelo]

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada; --remove lo quita. No toca nada de nadie mas.
Sitios de las piezas: blender/leto_depositos/datos.py. Hierba y tierra: depositos_campo.txt. Caminos, explanadas y roderas: depositos_firme.txt.
Todo el suelo son mallas proyectadas, por debajo de los pavimentos del autor: donde se cruzan, se ve lo suyo.
"""
import argparse, math, os, re, sys, uuid

from letoxml import ROOT, XML_PATH

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "blender", "leto_depositos"))
from datos import sitios
from campo_datos import CAMPOS

AQUI = os.path.dirname(os.path.abspath(__file__))
TAG, SUELO, HIERBA, LISO = "Depositos", 24001, 24201, 24301                               # etiqueta y primeros numeros de grupo
LAT0, LON0, RUMBO = 40.49674601491930, -3.44587428999611, 43.38              # centro y rumbo de la pista, los de runway.py
M_LAT, M_LON = 111035.0, 111320 * math.cos(math.radians(LAT0)) * 1.0017
guid = lambda n: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + n)).upper() + "}"


def ll(a, x):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (a * c + x * s) / M_LAT, LON0 + (a * s - x * c) / M_LON


def filas(f):
    with open(os.path.join(AQUI, f), encoding="utf-8") as h:
        return [r.rstrip("\n").split("|") for r in h if r[0] != "#"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true")
    p.add_argument("--solo", choices=("puestos", "suelo"))
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s, old = raw.replace("\r\n", "\n"), 0
    for t in ("Polygon", "ProjectedMesh", "SceneryObject", "Apron"):
        s, n = re.subn(rf'\t*<{t} (?:version="[^"]*" )?displayName="{TAG} [^"]*".*?</{t}>\n', "", s, flags=re.S)
        old += n
    P = [] if a.remove or a.solo == "suelo" else list(sitios())
    S, H = ([], []) if a.remove or a.solo == "puestos" else (filas("depositos_firme.txt"), filas("depositos_campo.txt"))
    usados = {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)}
    if usados & (set(range(SUELO, SUELO + len(S))) | set(range(HIERBA, HIERBA + len(H))) | set(range(LISO, LISO + len(CAMPOS)))) or SUELO + len(S) > HIERBA or HIERBA + len(H) > LISO:
        raise SystemExit("indices de grupo ya usados: cambiar SUELO, HIERBA o LISO")
    cab = '<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
    new = ""                                                                 # la X de todos los modelos va a lo largo de la pista y su frente (-Y) mira a la plataforma
    pisos = {"Campo": 0, "Tierra": 1, "firme": 2, "arriba": 3}                 # quien se dibuja encima de quien
    for grupo, filas_ in ((HIERBA, H), (SUELO, S)):
        for i, (k, u, v, tipo, *piso) in enumerate(filas_):                  # surface: el tipo de suelo; sin el, el simulador lo toma todo por asfalto y no pone hierba
            m = "LETO_JP_" + k
            new += (f'\t<ProjectedMesh displayName="{TAG} {k.replace("_", " ").lower()}" groupIndex="{grupo + i}" priority="{pisos[(piso or [k.split("_")[0]])[0]]}" surface="{tipo}" groundMerging="FALSE">\n\t\t' + cab % (TAG, m, *ll(float(u), float(v)), RUMBO + 90)
                    + f'\t\t\t<LibraryObject name="{guid(m)}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for i, C in enumerate(CAMPOS if H else []):                              # sin esto el relieve fino del terreno deforma las mallas en bandas (fallo conocido de MSFS 2024); no quita ni aplana nada mas
        V = [p for j, p in enumerate(C) if math.dist(p, C[j - 1]) > .5]
        new += (f'\t<Polygon version="0.5.0" displayName="{TAG} campo {i + 1} sin relieve fino" groupIndex="{LISO + i}" altitude="608.800000">\n'
                + f'\t\t<Attribute name="UniqueGUID" guid="{{359C73E8-06BE-4FB2-ABCB-EC942F7761D0}}" type="GUID" value="{guid(f"depositos-campo-{i + 1}")}"/>\n'
                + '\t\t<Attribute name="ExcludeSecondaryHeightmap" guid="{10AC14E9-4656-4480-AA8C-3563EE6D127F}" type="UINT8" value="1"/>\n'
                + "".join('\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % ll(*p) for p in V) + "\t</Polygon>\n")
    for i, (m, puesto, u, v, giro) in enumerate(P, 1):
        m = "LETO_JP_" + m
        new += "\t" + cab % (TAG, f"{m} P{puesto} {i}", *ll(u, v), (RUMBO + 90 - giro) % 360) + f'\t\t<LibraryObject name="{guid(m)}" scale="1.000000"/>\n\t</SceneryObject>\n'
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestos {len(P)} objetos, {len(H)} mallas de hierba y tierra y {len(S)} de firmes, bordes y losas")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
