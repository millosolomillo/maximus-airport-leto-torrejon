"""Coloca en LETO.xml el suelo del suroeste: los campos entre la pista vieja y la calle de rodaje, la isla junto a la plataforma, las franjas norte y sur
los campos exteriores (labrados del norte, matorral, suelo de la planta solar y extremo de la pista vieja)
y los del nordeste, entre la pista y el CLAEX.

python reference/tools/suroeste.py [--xml RUTA] [--write] [--remove]

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada; --remove lo quita. No toca nada de nadie mas.
Las mallas y su sitio: suroeste_suelo.txt y suroeste_campos.txt, que escriben blender/leto_suroeste/suelo.py y campos.py. Van por debajo de los pavimentos del autor: donde se cruzan, se ve lo suyo.
"""
import argparse, math, os, re, uuid

from letoxml import ROOT, XML_PATH

TAG, SUELO, LISO = "Suroeste", 25001, 25301                                   # etiqueta y primeros numeros de grupo
CAMPOS = 26001                                                               # y el de los campos exteriores
LAT0, LON0, RUMBO = 40.49674601491930, -3.44587428999611, 43.38000106811523   # centro y rumbo de la pista, los de runway.py
M_LAT, M_LON = 111035.0, 111320 * math.cos(math.radians(LAT0)) * 1.0017
PISO = {"Maleza": 0, "Labrado": 1, "Senda": 2, "Losa": 3, "Negro": 3, "CHierba": 0, "CTierra": 1, "CSenda": 2, "CSolar": 2, "CVial": 3, "CLosa": 3}         # quien se dibuja encima de quien
guid = lambda n: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + n)).upper() + "}"


def ll(a, x):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (a * c + x * s) / M_LAT, LON0 + (a * s - x * c) / M_LON


def contornos():
    """Contorno de cada campo, sin sus huecos, con un punto cada varios metros."""
    t = "".join(open(os.path.join(ROOT, "blender", "leto_suroeste", f), encoding="utf-8").read() for f in ("suelo_borde.wkt", "campos_borde.wkt"))
    for p in re.findall(r"\(\(([^()]*)\)", t):
        V = [tuple(map(float, q.split())) for q in p.split(",")]
        S = [V[0]]
        for q in V[1:-1]:
            if math.dist(q, S[-1]) > 4:
                S.append(q)
        yield S


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s, old = raw.replace("\r\n", "\n"), 0
    for t in ("Polygon", "ProjectedMesh"):
        s, n = re.subn(rf'\t*<{t} (?:version="[^"]*" )?displayName="{TAG} [^"]*".*?</{t}>\n', "", s, flags=re.S)
        old += n
    F, C = [], []
    if not a.remove:
        for f, g in (("suroeste_suelo.txt", SUELO), ("suroeste_campos.txt", CAMPOS)):
            R = [r.rstrip("\n").split("|") for r in open(os.path.join(ROOT, "reference", "tools", f), encoding="utf-8") if r[0] != "#"]
            F += [(g + i, *r[:4], float(r[4]) if len(r) > 4 else 0.0) for i, r in enumerate(R)]      # el ultimo: grados que gira para seguir el surco
        C = list(contornos())
    usados = {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)}
    nuevos = [f[0] for f in F] + list(range(LISO, LISO + len(C)))
    if usados & set(nuevos) or len(set(nuevos)) < len(nuevos):
        raise SystemExit("indices de grupo ya usados: cambiar SUELO, LISO o CAMPOS")
    new = ""
    for g, k, u, v, tipo, giro in F:                                               # surface: el tipo de suelo; sin el, el simulador lo toma todo por asfalto
        m = "LETO_SO_" + k
        new += (f'\t<ProjectedMesh displayName="{TAG} {k.replace("_", " ").lower()}" groupIndex="{g}" priority="{PISO[k.split("_")[0]]}" surface="{tipo}" groundMerging="FALSE">\n'
                + '\t\t<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n' % (TAG, m, *ll(float(u), float(v)), RUMBO + 90 - giro)
                + f'\t\t\t<LibraryObject name="{guid(m)}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for i, V in enumerate(C, 1):                                            # sin esto el relieve fino del terreno deforma las mallas en bandas (fallo conocido de MSFS 2024)
        new += (f'\t<Polygon version="0.5.0" displayName="{TAG} campo {i} sin relieve fino" groupIndex="{LISO + i - 1}" altitude="595.000000">\n'
                + f'\t\t<Attribute name="UniqueGUID" guid="{{359C73E8-06BE-4FB2-ABCB-EC942F7761D0}}" type="GUID" value="{guid(f"suroeste-campo-{i}")}"/>\n'
                + '\t\t<Attribute name="ExcludeSecondaryHeightmap" guid="{10AC14E9-4656-4480-AA8C-3563EE6D127F}" type="UINT8" value="1"/>\n'
                + "".join('\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % ll(*q) for q in V) + "\t</Polygon>\n")
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestas {len(F)} mallas de suelo y {len(C)} contornos sin relieve fino")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
