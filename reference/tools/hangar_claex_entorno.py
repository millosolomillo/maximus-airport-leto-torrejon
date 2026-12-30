"""Alrededores del hangar del CLAEX en LETO.xml: calles de asfalto, paso de hormigon, bordillo y vallas.

En los ejes s, t de claex.py. Medido en la ortofoto de 2009 y en imagen reciente, que solo se miran: calles, explanada y paso (1 m, mas o menos).
Deducido: que las dos lineas rectas que se ven sean vallas, y el bordillo. Inventado: tipo y alto de la valla, manchas y remate gastado de las calles a unos 40 m de la PE7.
La PE7 y sus lineas son del autor y no se tocan: este suelo empieza en su borde y queda por debajo en prioridad.
La acera va dentro del modelo LETO_CLAEX. Va despues de hangar_claex.py. Se puede repetir: lo que escribio antes se sustituye. Sin --write no guarda nada.

python reference/tools/hangar_claex_entorno.py [--xml RUTA] [--write]
"""
import argparse, math, re, uuid

from claex import latlon
from letoxml import XML_PATH

TAG = "CLAEX entorno"
GRUPO, GRUPOS = 33000, 100
ASFALTO, PE7 = "{27C94335-87AB-4FBE-98FE-B16997A362BE}", "{BAD86A97-E757-4257-8327-8DACB05432E2}"      # asfalto de las calles vecinas y superficie de la PE7
CALLE, NUEVO, PASO = (124, 121, 116), (104, 104, 106), (133, 128, 117)

BORDE_E = [(-1168.0, 702.0), (-1170.9, 692.4), (-1171.4, 650.4), (-1167.6, 636.9), (-1163.1, 632.9)]     # bordillo del lado este de la calle; tramos multiplos de 2 m
BORDE_S = [(-1150.0, 625.5), (-1182.0, 625.5)]
VALLAS = [[(-1381.0, 620.0), (-1382.7, 542.0)], [(-1248.0, 700.8), (-1194.0, 700.3)]]                     # tramos multiplos de 6 m


def caja(s0, s1, t0, t1): return [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]


ALO_LARGO = 5.526061                                                          # rumbo de la baldosa para que las rodadas sigan una calle paralela a la pista; .813672, para una perpendicular
# nombre, superficie, baldosa, rumbo, color, opacidad, difuminado, prioridad, contorno
SUELO = [
    ("paso", PE7, 51, 5.527458, PASO, 255, 0, -4, [(-1193.7, 634.0), (-1193.65, 626.0), (-1181.9, 625.5), (-1181.9, 633.8)]),
    ("explanada", ASFALTO, 18, .813672, NUEVO, 255, 0, -4, [(-1182, 625.5), (-1163.1, 625.5), (-1163.1, 632.9), (-1167.6, 636.9), (-1168.45, 640), (-1180, 640), (-1182, 634)]),
    ("calle", ASFALTO, 18, .813672, CALLE, 255, 0, -5, [(-1180, 639.8), (-1168.4, 639.8), BORDE_E[2], BORDE_E[1], BORDE_E[0], (-1176, 702.2), (-1177.5, 690), (-1178, 650)]),
    ("cruce", ASFALTO, 18, ALO_LARGO, CALLE, 255, 0, -5, [(-1176.1, 702), (-1150, 702), (-1150, 709), (-1184, 712), (-1184, 705)]),
    ("acceso", ASFALTO, 18, ALO_LARGO, CALLE, 255, 0, -5, caja(-1163.3, -1150, 625.5, 632.9)),
    ("calle de enmedio", ASFALTO, 18, ALO_LARGO, CALLE, 255, 0, -5, [(-1193.2, 576.5), (-1150, 576.5), (-1150, 583), (-1193.2, 583)]),
    ("calle de abajo", ASFALTO, 18, ALO_LARGO, CALLE, 255, 0, -5, [(-1195.8, 511.5), (-1150, 511.5), (-1150, 520.5), (-1195.4, 520.5)])]
SUELO += [("rodada", ASFALTO, 18, ALO_LARGO, (92, 90, 88), 70, .5, -3, p) for p in (
    [(-1176.6, 644), (-1175.8, 644), (-1175.6, 698), (-1176.4, 698)], [(-1173.6, 644), (-1172.8, 644), (-1172.6, 696), (-1173.4, 696)],
    caja(-1190, -1152, 578.0, 578.8), caja(-1190, -1152, 580.8, 581.6), caja(-1190, -1152, 513.6, 514.4), caja(-1190, -1152, 517.0, 517.8))]
SUELO += [("parche", ASFALTO, 18, .813672, (90, 90, 91), 110, .4, -3, p) for p in (caja(-1179, -1172, 627.2, 629.6), caja(-1176.8, -1173.2, 664, 669), caja(-1172, -1167, 577.2, 579.6))]
SUELO += [("gastado", ASFALTO, 18, .813672, (96, 92, 84), 60, 1, -3, p) for p in (caja(-1191.5, -1185, 627.2, 629.4), caja(-1188, -1182.8, 630.6, 632.6))]


def piezas(linea, largo, fuera=0):
    """centro y direccion de cada pieza a lo largo de la linea; fuera = metros a su izquierda"""
    for (a, b), (c, d) in zip(linea, linea[1:]):
        l = math.hypot(c - a, d - b); n = round(l / largo); u, v = (c - a) / l, (d - b) / l
        assert abs(l / n - largo) < .03 * largo, f"tramo de {l:.2f} m: no es multiplo de {largo}"
        for i in range(n):
            k = (i + .5) * l / n; yield a + u * k - v * fuera, b + v * k + u * fuera, u, v


def rumbo(s, t, u, v):
    """rumbo geografico de la direccion (u, v)"""
    (a, b), (c, d) = latlon((s, t)), latlon((s + u * 10, t + v * 10))
    return math.degrees(math.atan2((d - b) * math.cos(math.radians(a)), c - a)) % 360


def objetos():
    """modelo, s, t, rumbo del frente (-Y): el eje X del modelo sigue la linea"""
    for l in (BORDE_E, BORDE_S):
        for s, t, u, v in piezas(l, 2, .075): yield "LETO_CLAEX_Bordillo", s, t, rumbo(s, t, u, v) + 90
    for l in VALLAS:
        p = list(piezas(l, 6))
        for s, t, u, v in p: yield "LETO_CLAEX_Valla", s, t, rumbo(s, t, u, v) + 90
        (s, t, u, v), (a, b, c, d) = p[0], p[-1]
        yield "LETO_CLAEX_Valla_Fin", *l[0], rumbo(s, t, u, v) + 90
        yield "LETO_CLAEX_Valla_Fin", *l[-1], rumbo(a, b, -c, -d) + 90


def insertar(s):
    for e in ("Apron", "SceneryObject"):
        s = re.sub(rf'\t*<{e} displayName="{TAG} (?:(?!</{e}>).)*</{e}>\n', "", s, flags=re.S)
    if set(map(int, re.findall(r'groupIndex="(\d+)"', s))) & set(range(GRUPO, GRUPO + GRUPOS)): raise SystemExit("groupIndex ya en uso")
    suelo = obj = ""
    for i, (n, sup, bal, rum, col, op, dif, pri, pts) in enumerate(SUELO):
        suelo += (f'\t\t\t<Apron displayName="{TAG} {n}" parentGroupID="1" groupIndex="{GRUPO + i}" surface="{sup}" drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" '
                  f'priority="{pri}" tiling="{bal + .01:.6f}" heading="{rum:.6f}" falloff="{dif:.6f}" opacity="{op}" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                  '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>\n' % col + "".join('\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % latlon(p) for p in pts) + "\t\t\t</Apron>\n")
    O = list(objetos())
    for i, (m, a, b, r) in enumerate(O, 1):
        g = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + m)).upper() + "}"; la, lo = latlon((a, b))
        ins = "\t\t<UseInstancing/>\n" if m.endswith("Bordillo") else ""
        obj += (f'\t<SceneryObject displayName="{TAG} {i}" lat="{la:.14f}" lon="{lo:.14f}" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="{r % 360:.6f}" imageComplexity="VERY_SPARSE" '
                f'altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="FALSE">\n{ins}\t\t<LibraryObject name="{g}" scale="1.000000"/>\n\t</SceneryObject>\n')
    for marca, texto in (("\t\t</Aprons>", suelo), ("\t<Airport ", obj)):
        assert s.count(marca) == 1, marca
        s = s.replace(marca, texto + marca)
    return s, f"{len(SUELO)} suelos (grupos {GRUPO} a {GRUPO + len(SUELO) - 1}), {len(O)} piezas de bordillo y valla"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH); p.add_argument("--write", action="store_true"); a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read(); s, dice = insertar(raw.replace("\r\n", "\n")); print(dice)
    if a.write: open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)
