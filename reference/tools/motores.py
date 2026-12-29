"""Place in LETO.xml the plot of the engine test hangars: ground, buildings, fences, pipes, vehicles, grass, trees and bushes, from the control tower to the street at the north-east.

    python reference/tools/motores.py [--xml PATH] [--write] [--remove]

It can be run again: it only touches what carries its tag, and replaces it. Without --write nothing is saved; --remove takes it out. Its data are beside it:
motores_suelo.txt and motores_bordillos.txt (written by motores_trazado.py), motores_datos.py (place of every model) and motores_verde.txt (plants). Metres in the frame of the tower.
All the ground has negative priorities, below the author's, which stays as it is. Grass, bushes and the way they are spread follow the plot of the Ala 12 museum and use its
LETO_Naves_* files, which have to be in the package. The trees are the simulator's; their altitude is the IGN terrain plus 0.82 m, which is how much higher the simulator is at the tower.
"""
import argparse, os, re

import no_trees
from letoxml import XML_PATH
from motores_datos import CESPED, COCHES, ELEVA, MODELOS
from tower_parking import ACROSS, ALONG, ASPHALT, BEARING, CONCRETE, guid, latlon

TAG, SUELO, HIERBA, LIMPIO = "Motores", 20001, 23001, 23101
ARBOL = {                                                                     # our name: species and model of the base simulator
    "Roble_1": ("PlatanusOccidentalis", "A8C4F558-8CC5-4187-B3A9-18759C244051"), "Roble_2": ("PlatanusOccidentalis", "FC0360D6-A4E8-4271-B386-9BD9A485954C"),
    "Roble_bosque": ("PlatanusOccidentalis", "13ABAA45-83FA-4776-9BEC-F04B08CDD252"), "Roble_joven": ("PlatanusOccidentalis", "B953700F-BDDE-429C-8364-8452E7EA61D7"),
    "Cerezo": ("PrunusCerasus", "5819C094-51AC-4FFB-8E2E-759891A61160"), "Sauce": ("SalixCinerea", "DD9EB793-2B37-4E37-A8E3-970C9AE59AFF"), "Sauce_2": ("SalixCinerea", "067972F3-97CA-4095-AA8E-C1C08925D729"),
    "Pino_pinaster": ("PinusPinaster", "8FDC8AA3-593B-4CB7-A0AD-7D31EEFD91F9"), "Pinaster_3": ("PinusPinaster", "8F8A023D-380F-4CB3-8ED8-25D1595AF998"),
    "Olivo": ("OleaEuropaea", "0E0BC77D-5DBB-4D42-9E0B-EEBE60882BF5"), "Olivo_joven": ("OleaEuropaea", "234FFAE9-738B-44C1-A616-EF026D6BDB5D")}
MATA = {"Enebro": "2ADE52E8-C6D5-4F36-92CD-575FA23BC249", "Artemisa_1": "7AEA879E-57BB-460D-99AF-AAC0961669DE", "Artemisa_2": "31DA18F3-07E1-4341-9833-6664D49C25D6"}      # shrubs of the base simulator


def filas(nombre):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), nombre), encoding="utf-8") as fh:
        return [r.rstrip("\n").split("|") for r in fh if r[0] != "#"]


def quita(s):
    n = 0
    for t in ("Apron", "ProjectedMesh", "SceneryObject", "Polygon"):
        s, k = re.subn(rf'\t*<{t} [^>\n]*displayName="{TAG} (?:(?!</{t}>).)*</{t}>\n', "", s, flags=re.S)
        n += k
    s, k = re.subn(rf'\t<Tree displayName="{TAG} [^"]*"[^>]*/>\n', "", s)
    return s, n + k


def suelos():
    out = []
    for i, (nombre, mat, color, nivel, opaco, borde, girado, puntos) in enumerate(filas("motores_suelo.txt")):
        c = [float(v) for v in puntos.split()]
        out.append(f'\t\t\t<Apron displayName="{TAG} {nombre}" parentGroupID="1" groupIndex="{SUELO + i}" surface="{CONCRETE if mat == "P" else ASPHALT}" drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" '
                   f'priority="{nivel}" tiling="{17.01 if mat == "P" else 18.01:.6f}" heading="{ACROSS if int(girado) else ALONG:.6f}" falloff="{float(borde):.6f}" opacity="{opaco}" groundMerging="FALSE" excludeVegetationAround="FALSE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                   '\t\t\t\t<Coloration red="%s" green="%s" blue="%s" alpha="255" override="TRUE"/>\n' % tuple(color.split())
                   + "".join('\t\t\t\t<Vertex lat="%.10f" lon="%.10f"/>\n' % latlon(*p) for p in zip(c[::2], c[1::2])) + "\t\t\t</Apron>\n")
    assert SUELO + len(out) <= HIERBA, len(out)
    return out


CAB = '<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="%s" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="%s">'
SI = {0: "FALSE", 1: "TRUE"}


def objetos():
    out = []
    for i, (x, y) in enumerate(CESPED, 1):                                   # pieces of 226 x 148 m at most: a larger mesh is not drawn
        m = f"LETO_PTN_Cesped_{i}"
        out.append(f'\t<ProjectedMesh displayName="{TAG} cesped {i}" groupIndex="{HIERBA + i - 1}" priority="0" groundMerging="FALSE">\n\t\t' + CAB % (TAG, m, *latlon(x, y), (BEARING + 90) % 360, "VERY_SPARSE", "FALSE")
                   + f'\n\t\t\t<LibraryObject name="{guid(m)}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for i, (x, y) in enumerate(CESPED, 1):                                   # the edges between grass, earth and pavement, drawn over the aprons
        m = f"LETO_PTN_Borde_{i}"
        out.append(f'\t<ProjectedMesh displayName="{TAG} borde {i}" groupIndex="{HIERBA + len(CESPED) + i - 1}" priority="1" drawOrder="APRON" groundMerging="FALSE">\n\t\t' + CAB % (TAG, m, *latlon(x, y), (BEARING + 90) % 360, "VERY_SPARSE", "FALSE")
                   + f'\n\t\t\t<LibraryObject name="{guid(m)}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for n, x, y, g, detalle, sigue in MODELOS:
        cab = CAB % (TAG, "LETO_PTN_" + n, *latlon(x, y), (BEARING + 90 - g) % 360, detalle, SI[sigue]); h = ELEVA.get((n, x, y))
        if h: cab = cab.replace('alt="0.00000000000000"', f'alt="{h:.14f}"').replace('snapToGround="TRUE"', 'snapToGround="FALSE"')
        out.append("\t" + cab + f'\n\t\t<LibraryObject name="{guid("LETO_PTN_" + n)}" scale="1.000000"/>\n\t</SceneryObject>\n')
    for l, x, y, g in filas("motores_bordillos.txt"):                         # each piece follows the ground on its own
        n = "LETO_PTN_Bordillo_" + l; out.append("\t" + CAB % (TAG, n, *latlon(float(x), float(y)), (BEARING + 90 - float(g)) % 360, "SPARSE", "TRUE") + f'\n\t\t<UseInstancing/>\n\t\t<LibraryObject name="{guid(n)}" scale="1.000000"/>\n\t</SceneryObject>\n')
    for n, x, y, g in COCHES:
        out.append("\t" + CAB % (TAG, "Microsoft_" + n, *latlon(x, y), (BEARING - g) % 360, "NORMAL", "FALSE") + f'\n\t\t<SimObject containerTitle="Microsoft_{n}" scale="1.000000"/>\n\t</SceneryObject>\n')
    for m, x, y, g, e, d in filas("motores_verde.txt"):
        tipo, n = m.split(":"); la, lo = latlon(float(x), float(y))
        if tipo == "Arbol":                                                 # the last column is the altitude: with 0 the tree does not show
            out.append(f'\t<Tree displayName="{TAG} {n}" specieName="{ARBOL[n][0]}" modelGUID="{{{ARBOL[n][1]}}}" lat="{la:.14f}" lon="{lo:.14f}" altitude="{float(d):.2f}" heading="{float(g):.1f}" scale="{float(e):.3f}" snapToGround="TRUE"/>\n')
        elif tipo == "Mata":
            out.append("\t" + CAB % (TAG, n, la, lo, float(g), d, "FALSE") + f'\n\t\t<LibraryObject name="{{{MATA[n]}}}" scale="{float(e):.6f}"/>\n\t</SceneryObject>\n')
        else:
            out.append("\t" + CAB % (TAG, "LETO_Naves_" + n, la, lo, float(g), d, "TRUE") + f'\n\t\t<UseInstancing/>\n\t\t<LibraryObject name="{guid("LETO_Naves_" + n)}" scale="{float(e):.6f}"/>\n\t</SceneryObject>\n')
    return out


def limpio():
    """no buildings nor trees of the simulator in the rest of the plot; the strip of the hangars is already in no_trees.json"""
    p = no_trees.polygon("parcela", [latlon(*q) for q in ((-76, -30), (-76, -242.5), (498, -242.5), (498, -30))], LIMPIO, "\n", TAG, no_trees.BUILDINGS + no_trees.NO_VEGETATION)
    return p.replace(f'displayName="{TAG} - parcela"', f'displayName="{TAG} parcela limpia"')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true")
    a = p.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        raw = fh.read()
    s, n = quita(raw.replace("\r\n", "\n"))
    ap, ob = ([], []) if a.remove else (suelos(), [limpio()] + objetos())
    if {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)} & {int(g) for g in re.findall(r'groupIndex="(\d+)"', "".join(ap + ob))}:
        raise SystemExit("group indices already in use")
    assert s.count("\t\t</Aprons>") == 1 and s.count("\t<Airport ") == 1
    s = s.replace("\t\t</Aprons>", "".join(ap) + "\t\t</Aprons>").replace("\t<Airport ", "".join(ob) + "\t<Airport ")
    print(f"{n} removed, {len(ap)} aprons and {len(ob)} objects added")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
