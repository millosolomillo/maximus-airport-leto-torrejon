"""Coloca en LETO.xml la zona de naves junto a los refugios de los cazas (LETO_Naves_*): hangares, naves, oficinas, paneles solares, marquesinas y tuberia.

Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.
python reference/tools/naves.py [--write]

Posicion: imagen aerea de 2026, solo mirada; coincide con OpenStreetMap y queda a unos 1,5 m del laser del IGN.
u: metros a lo largo de la carretera (rumbo 43,2) desde 40.49074, -3.43825; v: metros hacia la plataforma. El frente de los modelos mira a la plataforma (rumbo 313,2).
"""
import argparse, math, re, uuid

from letoxml import XML_PATH

TAG = "Naves"
LAT0, LON0, RUMBO, M_LAT, M_LON = 40.49074, -3.43825, 43.2, 111040.0, 84870.0
# u, v, giro del edificio en grados (antihorario), modelo (con *1.2, un 20 % mas grande)
OBJETOS = [
    (490.4, 124.6, 0, "Nave"),
    (490.4, 84.2, 180, "Nave"),
    (659.6, 123.7, 0, "Nave"),
    (761.5, 123.3, 180, "Nave"),
    (404.6, 84.9, 0, "Nave_Chapa"),
    (404.6, 124.6, 0, "Nave_Clara"),
    (490.3, 44.5, 0, "Nave_Parches"),
    (659.6, 63.4, 0, "Nave_Triple"),
    (760.8, 53.3, 0, "Nave_Doble"),
    (492.5, 209.4, 0, "Hangar_A"),
    (659.8, 209.2, 0, "Hangar_B"),
    (293.7, 172.0, 0, "Hangar_Medio"),
    (410.2, 171.5, 0, "Hangar_Medio"),
    (352.4, 174.6, 0, "Blanca"),
    (232.0, 223.5, 0, "Patio"),
    (363.5, 234.5, 0, "Taller"),
    (575.1, 141.2, 0, "Bloque"),
    (575.6, 71.0, 0, "Comedor"),
    (261.0, 44.0, 0, "Recinto"),
    (815.0, 219.0, 0, "Mando"),
    (850.0, 143.0, 0, "Oficina"),
    (843.0, 98.0, 0, "Garaje"),
    # "Banco" (-33.5, 234.0) no se coloca: su sitio es del hangar de pruebas 1 (LETO_PTN_Banco, de motores.py)
    (277.0, 106.0, 0, "Paneles"),
    (412.6, 104.75, 0, "Enlace"),
    (241.6, 183.4, 0, "Roja"),
    (910.4, 108.0, 0, "Almacen"),
    (836.0, 54.0, 0, "Deposito"),
    (473.4, 108.2, 0, "Trastero"),
    (337.5, 176.0, 90, "Modulo"),
    (334.3, 166.0, 270, "Modulo"),
    (869.0, 231.0, 0, "Modulo"),
    (691.0, 179.0, 0, "Modulo"),
    (814.5, 59.0, 90, "Modulo"),
    (324.95, 11.0, 0, "Tuberia_Media"),
    (302.0, 11.0, 0, "Tuberia_Remate"),
    (316.6, 11.0, 180, "Tuberia_Remate"),
    (533.7, 11.0, 0, "Tuberia_Remate"),
    (585.3, 12.6, 180, "Tuberia_Remate"),
    (785.7, 12.6, 0, "Tuberia_Remate"),
    (34.8, 11.0, 180, "Tuberia_Remate"),
    (51.5, 11.0, 0, "Tuberia"),
    (118.3, 11.0, 0, "Tuberia"),
    (185.1, 11.0, 0, "Tuberia"),
    (251.9, 11.0, 0, "Tuberia"),
    (383.4, 11.0, 0, "Tuberia"),
    (450.2, 11.0, 0, "Tuberia"),
    (517.0, 11.0, 0, "Tuberia"),
    (602.0, 12.6, 0, "Tuberia"),
    (668.8, 12.6, 0, "Tuberia"),
    (735.6, 12.6, 0, "Tuberia"),
    (84.9, 11.0, 0, "Tuberia_Lira"),
    (151.7, 11.0, 0, "Tuberia_Lira"),
    (218.5, 11.0, 0, "Tuberia_Lira"),
    (285.3, 11.0, 0, "Tuberia_Lira"),
    (350.0, 11.0, 0, "Tuberia_Lira"),
    (416.8, 11.0, 0, "Tuberia_Lira"),
    (483.6, 11.0, 0, "Tuberia_Lira"),
    (635.4, 12.6, 0, "Tuberia_Lira"),
    (702.2, 12.6, 0, "Tuberia_Lira"),
    (769.0, 12.6, 0, "Tuberia_Lira"),
    (264.0, 210.4, 180, "Marquesina"),
    (276.6, 210.4, 180, "Marquesina"),
    (307.1, 236.9, 90, "Marquesina"),
    (307.1, 224.3, 90, "Marquesina"),
    (327.2, 210.5, 180, "Marquesina"),
    (339.7, 210.5, 180, "Marquesina"),
    (352.2, 210.5, 180, "Marquesina"),
    (364.7, 210.5, 180, "Marquesina"),
    (377.2, 210.5, 180, "Marquesina"),
    (389.7, 210.5, 180, "Marquesina"),
    (837.5, 122.6, 180, "Marquesina"),
    (850.0, 122.6, 180, "Marquesina"),
    (652.6, 147.2, 0, "Marquesina"),
    (665.1, 147.2, 0, "Marquesina"),
    (775.0, 220.5, 90, "Marquesina"),
    (775.0, 208.0, 90, "Marquesina"),
    (580.0, 125.4, 0, "Marquesina_Azul"),
    (555.0, 5.2, 0, "Control"),
    (280.9, 225.1, 0, "Caseta"),
    (489.0, 167.2, 0, "Bordillo_1"),
    (559.8, 145.2, 0, "Bordillo_2"),
    (629.6, 145.3, 0, "Bordillo_3"),
    (702.3, 167.2, 0, "Bordillo_4"),
    (774.2, 199.0, 0, "Bordillo_5"),
    (843.2, 184.0, 0, "Bordillo_6"),
    (575.4, 175.4, 0, "Jardin"),
    (556.0, 177.0, 0, "Mastil"),
    (587.5, 170.5, 0, "Mastil_Bandera"),
    (564.5, 166.0, 0, "Poste_Red"),
    (548, 163.9, 0, "Farola"),
    (598, 163.9, 0, "Farola"),
    (521.5, 190, 90, "Farola"),
    (630.5, 190, -90, "Farola"),
    (12.2, -11, 0, "Farola*1.2"),
    (56.7, -8.8, 0, "Farola*1.2"),
    (105.5, -9, 0, "Farola*1.2"),
    (149.8, -8.8, 0, "Farola*1.2"),
    (194, -9, 0, "Farola*1.2"),
    (257.8, -9.5, 0, "Farola*1.2"),
    (318.7, -9, 0, "Farola*1.2"),
    (381.2, -9.5, 0, "Farola*1.2"),
    (442.7, -10, 0, "Farola*1.2"),
    (501.4, -10.5, 0, "Farola*1.2"),
    (563.2, -10.5, 0, "Farola*1.2"),
    (596, -13.6, 0, "Farola*1.2"),
    (621.8, -9, 0, "Farola*1.2"),
    (677.3, -9, 0, "Farola*1.2"),
    (736.7, -9.5, 0, "Farola*1.2"),
    (806.3, -9.5, 0, "Farola*1.2"),
    (838.2, -9.5, 0, "Farola*1.2"),
    (873.5, -13.6, 0, "Farola*1.2"),
    (877.0, 34.8, -90, "Farola*1.2"),
    (877.0, 84.8, -90, "Farola*1.2"),
    (877.0, 118.4, -90, "Farola*1.2"),
    (876.4, 179.7, -90, "Farola*1.2"),
    (454.2, 34.9, -235, "Farola"),
    (444.5, 69.1, -92, "Farola"),
    (442.5, 109.4, -96, "Farola"),
    (444.6, 143.4, -96, "Farola"),
    (528.4, 143.0, -90, "Farola"),
    (530.5, 105.3, -91, "Farola"),
    (528.1, 67.4, -90, "Farola"),
    (528.5, 29.4, -90, "Farola"),
    (620.8, 139.2, 92, "Farola"),
    (612.0, 101.2, -92, "Farola"),
    (612.3, 62.7, -86, "Farola"),
    (800.4, 142.0, -91, "Farola"),
    (799.8, 104.1, -91, "Farola"),
    (798.2, 66.1, -91, "Farola"),
    (568.6, 206.0, 169.4, "Proyector"),
    (575.2, 210.0, -180.0, "Proyector"),
    (581.8, 205.0, -170.9, "Proyector"),
    (570.0, 180.6, -143.0, "Proyector"),
    (584.0, 182.2, 135.0, "Proyector"),
    (575.4, 165.6, -0.0, "Proyector"),
    (562.4, 3.4, 0, "Barrera"),
    (577.0, 6.6, 180, "Barrera"),
    (297.4, 142.5, 0, "Valla_1"),
    (341.1, 142.4, 0, "Valla_2"),
    (436.6, 84.8, 0, "Valla_3"),
    (436.6, 46.5, 0, "Valla_4"),
    (520.0, 126.5, 0, "Valla_5"),
    (520.4, 79.5, 0, "Valla_6"),
    (520.7, 42.2, 0, "Valla_7"),
    (520.8, 18.2, 0, "Valla_8"),
    (738.7, 210.0, 0, "Valla_9"),
    (690.6, 172.2, 0, "Valla_10"),
    (716.5, 175.2, 0, "Valla_11"),
    (527.0, 51.5, 0, "Valla_12"),
    (548.2, 51.4, 0, "Valla_13"),
    (541.0, 40.5, 0, "Valla_14"),
    (689.7, 80.0, 0, "Valla_15"),
    (825.7, 136.6, 0, "Valla_16"),
]
guid = lambda n: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + n)).upper() + "}"


def ll(u, v):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (u * c + v * s) / M_LAT, LON0 + (u * s - v * c) / M_LON


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s = raw.replace("\r\n", "\n")
    s, old = re.subn(rf'\t<SceneryObject displayName="{TAG} \d+ .*?</SceneryObject>\n', "", s, flags=re.S)
    new = ""
    for i, (u, v, g, m) in enumerate(OBJETOS, 1):
        la, lo = ll(u, v)
        m, _, e = m.partition("*")
        new += (f'\t<SceneryObject displayName="{TAG} {i} {m}" lat="{la:.14f}" lon="{lo:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" '
                f'heading="{(RUMBO + 270 - g) % 360:.6f}" imageComplexity="VERY_SPARSE" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n'
                f'\t\t<LibraryObject name="{guid("LETO_Naves_" + m)}" scale="{float(e or 1):.6f}"/>\n\t</SceneryObject>\n')
    assert s.count("\t<Airport ") == 1
    s = s.replace("\t<Airport ", new + "\t<Airport ")
    print(f"quitados {old}, puestos {len(OBJETOS)}")
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
