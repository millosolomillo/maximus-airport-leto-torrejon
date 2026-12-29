"""Coloca en LETO.xml el cesped, los arboles y los setos de la zona de naves.

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada; --remove lo quita.
python reference/tools/naves_verde.py [--write] [--remove]

Las posiciones estan en naves_verde.txt, al lado de este script. Los arboles y los arbustos son del juego base: los arboles (<Tree>) cambian con la estacion y tienen
colision en el tronco; su altitud va en metros y tiene que ser la del terreno: con 0 no salen. Nuestros son el cesped (LETO_Naves_Cesped_*),
la hierba suelta (LETO_Naves_Pasto) y el seto redondo (LETO_Naves_Boj): el juego base no los trae. Los vehiculos aparcados van aparte: naves_coches.py.
"""
import argparse, math, os, re, uuid

from letoxml import XML_PATH

TAG, GRUPO, NIVEL = "Verde naves", 32001, 0
ORDEN = ' drawOrder="APRON"'                                                  # dibujado despues de los pavimentos; sin esto, debajo de todos
LAT0, LON0, RUMBO, M_LAT, M_LON = 40.49074, -3.43825, 43.2, 111040.0, 84870.0
CESPED = [(u, v) for u in (101, 327, 553, 779) for v in (60, 208)] + [(343, 121), (565, 121), (785, 121)]   # los tres ultimos, parterres con pavimento debajo
ARBOL = {                                                                     # nombre nuestro: especie y modelo del juego base, leidos del editor del simulador (reference/catalogo-plantas.md)
    "Roble_1": ("PlatanusOccidentalis", "A8C4F558-8CC5-4187-B3A9-18759C244051"),
    "Roble_2": ("PlatanusOccidentalis", "FC0360D6-A4E8-4271-B386-9BD9A485954C"),
    "Roble_bosque": ("PlatanusOccidentalis", "13ABAA45-83FA-4776-9BEC-F04B08CDD252"),
    "Roble_joven": ("PlatanusOccidentalis", "B953700F-BDDE-429C-8364-8452E7EA61D7"),
    "Cerezo": ("PrunusCerasus", "5819C094-51AC-4FFB-8E2E-759891A61160"),
    "Sauce": ("SalixCinerea", "DD9EB793-2B37-4E37-A8E3-970C9AE59AFF"),
    "Sauce_2": ("SalixCinerea", "067972F3-97CA-4095-AA8E-C1C08925D729"),
    "Pinonero_1": ("PinusPinea", "F05B3BD0-1C1E-4865-A904-45F9DF37EBDF"),
    "Pinonero_2": ("PinusPinea", "6C3DD71F-38DB-4233-84E7-098759608330"),
    "Pino_pinaster": ("PinusPinaster", "8FDC8AA3-593B-4CB7-A0AD-7D31EEFD91F9"),
    "Pinaster_3": ("PinusPinaster", "8F8A023D-380F-4CB3-8ED8-25D1595AF998"),
    "Abeto": ("PseudotsugaMenziesii", "3DA02176-56D1-44AB-8D8F-6F2A54E78F1E"),
    "Abeto_joven": ("PseudotsugaMenziesii_Young", "6CE56FD4-E7A1-4005-A86A-466C658161CF"),
    "Cedro_1": ("CedrusLibani", "A38F098D-BA57-450C-93C5-BBAA977F5340"),
    "Cedro_3": ("CedrusLibani", "C4D85863-BFE8-4989-979B-41FF8C98F1CA"),
    "Cipres": ("CupressusSempervirens", "D49B152B-463B-4654-A7B0-9AEA48A27215"),
    "Olivo": ("OleaEuropaea", "0E0BC77D-5DBB-4D42-9E0B-EEBE60882BF5"),
    "Olivo_joven": ("OleaEuropaea", "234FFAE9-738B-44C1-A616-EF026D6BDB5D"),
}
MATA = {"Enebro": "2ADE52E8-C6D5-4F36-92CD-575FA23BC249", "Artemisa_1": "7AEA879E-57BB-460D-99AF-AAC0961669DE", "Artemisa_2": "31DA18F3-07E1-4341-9833-6664D49C25D6"}      # arbustos del juego base
guid = lambda n: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + n)).upper() + "}"


def ll(u, v):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (u * c + v * s) / M_LAT, LON0 + (u * s - v * c) / M_LON


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    p.add_argument("--remove", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = raw.replace("\r\n", "\n")
    old = 0
    for t in ("ProjectedMesh", "SceneryObject"):
        s, n = re.subn(rf'\t<{t} displayName="{TAG} [^"]*".*?</{t}>\n', "", s, flags=re.S)
        old += n
    s, n = re.subn(rf'\t<Tree displayName="{TAG} [^"]*"[^>]*/>\n', "", s)
    old += n
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "naves_verde.txt"), encoding="utf-8") as fh:
        filas = [] if a.remove else [r.rstrip("\n").split("|") for r in fh if r[0] != "#"]
    if re.search(rf'groupIndex="({"|".join(str(GRUPO + i) for i in range(len(CESPED)))})"', s):
        raise SystemExit("indice de grupo ya usado: cambiar GRUPO")
    cab = '<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="%s" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="%s">'
    new = ""
    if filas:
        for i, c in enumerate(CESPED, 1):                                   # las mallas proyectadas se dibujan debajo de los pavimentos: donde hay cesped no se pinta ninguno encima
            m = f"LETO_Naves_Cesped_{i}"
            new += (f'\t<ProjectedMesh displayName="{TAG} cesped {i}" groupIndex="{GRUPO + i - 1}" priority="{NIVEL}"{ORDEN * (i > 8)} groundMerging="FALSE">\n\t\t'
                    + cab % (TAG, m, *ll(*c), RUMBO + 270, "VERY_SPARSE", "FALSE")
                    + f'\n\t\t\t<LibraryObject name="{guid(m)}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for m, u, v, h, e, d, normal in filas:
        if m.startswith("Arbol:"):                                          # aqui la columna del detalle lleva la altura del terreno
            m, (la, lo) = m[6:], ll(float(u), float(v))
            new += f'\t<Tree displayName="{TAG} {m}" specieName="{ARBOL[m][0]}" modelGUID="{{{ARBOL[m][1]}}}" lat="{la:.14f}" lon="{lo:.14f}" altitude="{float(d):.2f}" heading="{float(h):.1f}" scale="{float(e):.3f}" snapToGround="TRUE"/>\n'
            continue
        if m.startswith("Mata:"):
            m = m[5:]
            new += "\t" + cab % (TAG, m, *ll(float(u), float(v)), float(h), d, "FALSE") + f'\n\t\t<LibraryObject name="{{{MATA[m]}}}" scale="{float(e):.6f}"/>\n\t</SceneryObject>\n'
            continue
        new += ("\t" + cab % (TAG, m, *ll(float(u), float(v)), float(h), d, "TRUE" if normal == "1" else "FALSE") + "\n"
                + f'\t\t<UseInstancing/>\n\t\t<LibraryObject name="{guid(m)}" scale="{float(e):.6f}"/>\n\t</SceneryObject>\n')
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestos {len(filas) + len(CESPED) * bool(filas)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
