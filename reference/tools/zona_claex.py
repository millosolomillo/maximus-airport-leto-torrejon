"""Zona al este del hangar del CLAEX en LETO.xml: sede, edificios junto a la plataforma, calles, aparcamiento, marquesinas y carpas.

En los ejes s, t de claex.py. Medido en la ortofoto de 2009 y en imagen reciente, que solo se miran: plantas, calles, aparcamiento y marquesinas (1 m).
Deducido: las plazas se repiten cada 2,5 m. Inventado: manchas del asfalto y donde acaban las calles que siguen fuera de esta zona.
Las carpas y las marquesinas son las que ya habia: LETO_Caseta_Caza y LETO_Marquesina, sin tocarlas. Cada carpa va centrada en la linea amarilla que
ya pasa por alli (claex.py). Se ponen siempre, con el visto bueno dado el 30-12-2026; --sin-carpas las quita.
Va despues de hangar_claex_entorno.py: sus calles acaban en s = -1150 y aqui siguen. Se puede repetir. Sin --write no guarda nada.

python reference/tools/zona_claex.py [--xml RUTA] [--sin-carpas] [--write]
"""
import argparse, math, re, uuid

from claex import LAST, NORTH, latlon
from hangar_claex_entorno import ALO_LARGO, ASFALTO, CALLE, NUEVO, PASO, PE7, caja, rumbo
from letoxml import XML_PATH

TAG = "CLAEX zona"
GRUPO, GRUPOS = 33100, 300
LOTE, BLANCO, CLARO = (112, 110, 107), (204, 202, 195), (146, 140, 128)


def suaviza(p, n=2):
    for _ in range(n):
        q = [p[0]]
        for (a, b), (c, d) in zip(p, p[1:]): q += [(a * .75 + c * .25, b * .75 + d * .25), (a * .25 + c * .75, b * .25 + d * .75)]
        p = q + [p[-1]]
    return p


def banda(p, ancho, curva=True):
    """contorno de una calle a partir de su eje"""
    p = suaviza(p) if curva and len(p) > 2 else p; i, d = [], []
    for k, (a, b) in enumerate(p):
        (x0, y0), (x1, y1) = p[max(k - 1, 0)], p[min(k + 1, len(p) - 1)]; l = math.hypot(x1 - x0, y1 - y0); u, v = (x1 - x0) / l * ancho / 2, (y1 - y0) / l * ancho / 2
        i.append((a - v, b + u)); d.append((a + v, b - u))
    return d + i[::-1]


def trozos(p, ancho, giro_max=9):
    """la calle en trozos que comparten vertices, cada uno con la baldosa a lo largo: las rodadas del asfalto siguen la calle"""
    p = suaviza(p) if len(p) > 2 else p; b = banda(p, ancho, False); n = len(p); der, izq = b[:n], b[n:][::-1]
    r = [math.degrees(math.atan2(d - y, c - x)) for (x, y), (c, d) in zip(p, p[1:])]; i = 0
    while i < n - 1:
        j = i + 1
        while j < n - 1 and abs(r[j] - r[i]) < giro_max: j += 1
        g = math.degrees(math.atan2(p[j][1] - p[i][1], p[j][0] - p[i][0])); yield (ALO_LARGO - math.radians(g)) % (2 * math.pi), der[i:j + 1] + izq[i:j + 1][::-1]; i = j


def esquina(s, t, ds, dt, r=5):
    """relleno curvo donde se juntan dos bordillos; (ds, dt) apunta a la hierba"""
    return [(s - ds * .3, t - dt * .3), (s + ds * r, t - dt * .3)] + [(s + ds * r * (1 - math.sin(a)), t + dt * r * (1 - math.cos(a))) for a in (math.pi / 2 * k / 6 for k in range(7))] + [(s - ds * .3, t + dt * r)]


def giro(s, t, g, p):
    c, n = math.cos(math.radians(g)), math.sin(math.radians(g)); return [(s + a * c - b * n, t + a * n + b * c) for a, b in p]


NORTE = [(-1036, 704.6), (-1000, 701.6), (-960, 700.6), (-900, 699.7), (-872, 698.8), (-852, 695), (-836, 688), (-800, 669), (-760, 649), (-731, 635), (-700, 620), (-678, 607.5)]
CALLES = [("cruce", 7, [(-1150.2, 705.5), (-1100, 705.6), (-1036, 704.6)]), ("calle norte", 6.4, NORTE), ("acceso", 7.4, [(-1150.2, 629.2), (-1096.2, 629)]), ("bajada", 7, [(-1099.7, 631), (-1099.7, 597)]),
          ("calle de la sede", 8.8, [(-1131.2, 596), (-1060, 596), (-1000, 595.2), (-940, 595), (-900, 594.6), (-872, 595.6), (-850, 598), (-830, 602.4), (-808, 608.5), (-788, 616.5), (-772, 628), (-761, 641), (-756, 647)]),
          ("calle de abajo", 8.8, [(-1150.2, 516), (-1125, 516.3), (-1105, 521), (-1080, 531), (-1050, 543.5), (-1016, 560.5), (-985, 575.5), (-962, 588), (-950, 594)]), ("calle oeste", 9, [(-1024.8, 596), (-1024.8, 703)]),
          ("calle este", 6.2, [(-917, 596), (-917, 699)]), ("calle del pinar", 6, [(-1009, 703), (-998, 714), (-988, 732), (-978, 752), (-972, 772), (-966, 800), (-958, 828), (-950, 852)]),
          ("calle de enmedio", 6.5, [(-1150.2, 579.75), (-1144.8, 579.75)]), ("salida este", 8, [(-752, 646), (-742, 653), (-730, 666), (-714, 688), (-706, 708), (-703, 740), (-700, 780)])]
# nombre, superficie, baldosa, rumbo, color, opacidad, difuminado, prioridad, contorno
SUELO = [(n, ASFALTO, 18, r, CALLE, 255, 0, -5, q) for n, a, p in CALLES for r, q in trozos(p, a)]
SUELO += [("remate", ASFALTO, 18, (ALO_LARGO - math.radians(g)) % (2 * math.pi), CALLE, 150, 1.5, -6, giro(s, t, g, caja(-3, 3, 1.5 - a, a - 1.5))) for s, t, g, a in ((-950, 852, 72, 3), (-700, 780, 87, 4), (-678, 607.5, -30, 3.2))]
SUELO += [("esquina", ASFALTO, 18, ALO_LARGO, CALLE, 255, 0, -5, esquina(*e)) for e in ((-1103.2, 600.4, -1, 1, 6), (-1096.2, 600.4, 1, 1, 9), (-1096.2, 625.3, 1, -1, 4), (-1103.2, 625.5, -1, -1, 3), (-1029.3, 600.0, -1, 1, 4), (-1029.3, 701.0, -1, -1, 5),
                                                                                     (-1020.3, 699.8, 1, -1, 7), (-913.9, 599.2, 1, 1, 4), (-913.9, 696.4, 1, -1, 4), (-920.1, 599.4, -1, 1, 3), (-920.1, 696.9, -1, -1, 3))]
SUELO += [(n, ASFALTO, 18, .813672, LOTE, 255, 0, -4, p) for n, p in (("aparcamiento", [(-914, 604.3), (-838, 604.3), (-838, 683), (-846, 690), (-862, 692), (-914, 692)]), ("aparcamiento oeste", caja(-1162.3, -1140, 632.6, 671)), ("bajo la marquesina", caja(-1033.8, -1029.2, 674.5, 693)), ("patio de casetas", caja(-1118.2, -1098.4, 563, 592.2)))]
SUELO += [(n, PE7, 51, 5.527458, c, 255, 0, -4, p) for n, c, p in (
    ("explanada de la sede", CLARO, [(-1020.3, 599.7), (-985, 599.6), (-985, 604.4), (-920, 604.0), (-920, 696.4), (-1009, 696.6), (-1012, 692), (-1020.3, 692)]), ("explanada de exposicion", (158, 146, 131), [(-1068.5, 600.6), (-1034, 600.4), (-1031.3, 603.5), (-1029.4, 607), (-1029.4, 617.9), (-1068.5, 617.9)]),
    ("paseo", CLARO, caja(-1096.1, -1029.4, 617.8, 620.7)), ("camino", CLARO, caja(-1049.9, -1048.3, 620.6, 631)), ("patio", PASO, caja(-1124.5, -1091.6, 632.6, 657.8)), ("acceso al garaje", PASO, caja(-965, -951.5, 703.4, 716.4)),
    ("calle de la garita", PASO, banda([(-1050.5, 543), (-1047.5, 533), (-1045.6, 526)], 5.5, False)), ("solera de la garita", PASO, giro(-1042.4, 522.7, -82, caja(-8, 9.5, -6.2, 6.2))),
    ("entrada", CLARO, caja(-1148.6, -1145, 616, 625.6)))]
pinta = lambda n, p, o=205: (n, PE7, 51, 5.527458, BLANCO, o, 0, -2, p)
FILAS = [(-902.5, -891.9), (-886.2, -875.6), (-870.2, -859.6), (-854.2, -843.6)]                    # plazas dobles, a cada lado de su linea central
for a, b in FILAS:
    for t0, n in ((609, 13), (646.5, 14)):
        SUELO += [pinta("plaza", caja(a, b, t0 + 2.5 * i - .06, t0 + 2.5 * i + .06)) for i in range(n + 1)] + [pinta("plaza", caja((a + b) / 2 - .06, (a + b) / 2 + .06, t0, t0 + 2.5 * n))]
SUELO += [pinta("cebra", caja(-1028.6 + i, -1028.1 + i, 617.8, 621.8)) for i in range(8)] + [pinta("eje", caja(-1024.86, -1024.74, 626 + 6 * i, 629 + 6 * i), 150) for i in range(11)]
MANCHA = lambda n, c, o, d, p: (n, ASFALTO, 18, ALO_LARGO if n == "rodada" else .813672, c, o, d, -3, p)
SUELO += [MANCHA("rodada", (92, 90, 88), 70, .5, p) for p in (caja(-1127, -1034, 597.8, 598.6), caja(-1127, -1034, 593.4, 594.2), caja(-1146, -1104, 627.0, 627.8), caja(-1146, -1104, 630.4, 631.2), caja(-1000, -925, 597.2, 598), caja(-1000, -925, 592.4, 593.2), caja(-1145, -1040, 703.6, 704.3), caja(-1145, -1040, 706.8, 707.5))]
SUELO += [MANCHA("parche", (88, 88, 89), 120, .3, p) for p in (caja(-1072, -1064, 593, 596), caja(-990, -981.5, 699.8, 702.8), caja(-1027.6, -1023.4, 652, 659), caja(-944, -935, 594, 597), caja(-1120, -1115, 627, 630))]
SUELO += [MANCHA("aceite", (52, 51, 51), 90, .5, caja(s - .6, s + .6, t - .8, t + .8)) for s, t in ((-900, 615.2), (-894.5, 627.7), (-884, 620.3), (-899.7, 660.2), (-878, 667.8), (-1158, 645), (-1143, 655))]

# modelo, s, t, giro a izquierdas; el frente del modelo mira a -t
EDIFICIOS = [("Sede", -962.5, 650, -1.5), ("Linea", -1147, 588, 0), ("Roja", -1112.5, 664.4, 0), ("Roja_Chica", -1084.6, 639.3, 0), ("Bajo", -1048, 650.8, 0), ("Garaje", -958.4, 724, 0), ("Modulo", -1155.4, 684, -2), ("Garita", -1042.4, 522.7, -82),
             ("Cuarto", -1095.0, 582.8, -90), ("Cuarto", -1118.0, 560.3, 180), ("Cuarto", -1106.0, 560.3, 180), ("Cuarto", -1125.8, 639.4, 0)]
# eje de cada fila de marquesinas, de extremo a extremo, y lado por el que se entra
MARQUESINAS = [((-1016.7, 689.5), (-1018.3, 638.5), -1), ((-910.9, 684.9), (-911.3, 647.2), 1), ((-911.4, 641.8), (-911.5, 624.4), 1), ((-911.6, 621.8), (-911.8, 609.6), 1), ((-900.4, 637.5), (-900.6, 609), 1), ((-1031, 692), (-1031, 675.5), 1),
               ((-1158.7, 670.5), (-1159.3, 636), 1), ((-1143.2, 670.5), (-1143.6, 636.5), -1), ((-1001.6, 602.9), (-984.4, 602.9), -1)]
BORDILLOS = [[(-1068, 600.4), (-1036, 600.4)], [(-984, 599.6), (-926, 599.3)], [(-910, 599.1), (-878, 599.4)], [(-837.9, 610), (-837.9, 682)], [(-908, 692.2), (-864, 692.2)], [(-1029.4, 625), (-1029.4, 673)]]                                                          # siguen el terreno (snapToNormal); entre dos firmes no hay


def filas():
    """centro y giro de cada modulo de 5 m; el modelo se abre hacia -Y"""
    for (a, b), (c, d), lado in MARQUESINAS:
        l = math.hypot(c - a, d - b); n = max(1, round(l / 5)); u, v = (c - a) / l, (d - b) / l; g = math.degrees(math.atan2(v, u))
        x, y = -v, u                                                                                # +Y del modelo con giro g
        if (x if abs(u) < .5 else y) * lado > 0: g += 180
        for i in range(n): k = l / 2 + (i - (n - 1) / 2) * 5; yield a + u * k, b + v * k, g


def carpas():
    """una en cada linea, con la variante de pendiente que mejor va aqui"""
    for linea, t in ((LAST, 546.5), (NORTH, 546.5)):
        for (a, b), (c, d) in zip(linea, linea[1:]):
            if min(b, d) <= t <= max(b, d) and abs(d - b) > 20:
                if d < b: a, b, c, d = c, d, a, b
                yield a + (c - a) * (t - b) / (d - b), t, math.degrees(math.atan2(d - b, c - a)) + 90


def objetos(con_carpas):
    """modelo, s, t, rumbo, altura, pegado al suelo"""
    f = lambda s, t, g: rumbo(s, t, math.sin(math.radians(g)), -math.cos(math.radians(g)))
    for n, s, t, g in EDIFICIOS: yield "LETO_CLAEX_" + n, s, t, f(s, t, g), 0
    for s, t, g in filas(): yield "LETO_Marquesina", s, t, f(s, t, g), 0
    for l in BORDILLOS:
        for (a, b), (c, d) in zip(l, l[1:]):
            L = math.hypot(c - a, d - b); u, v = (c - a) / L, (d - b) / L
            for i in range(int(L / 2 + .01)): s, t = a + u * (2 * i + 1), b + v * (2 * i + 1); yield "LETO_CLAEX_Bordillo", s, t, rumbo(s, t, u, v) + 90, 0
    if C101: yield "LETO_Avion_C101", *C101[:2], C101[2] and f(*C101), 0
    if con_carpas:
        for s, t, g in carpas(): yield "LETO_Caseta_Caza_2", s, t, f(s, t, g), 0


C101 = (-778.3, 642.7, 86.2)                                                       # pie del pedestal; el morro mira al este


def insertar(s, con_carpas=True):
    for e in ("Apron", "SceneryObject"):
        s = re.sub(rf'\t*<{e} displayName="{TAG} (?:(?!</{e}>).)*</{e}>\n', "", s, flags=re.S)
    if set(map(int, re.findall(r'groupIndex="(\d+)"', s))) & set(range(GRUPO, GRUPO + GRUPOS)): raise SystemExit("groupIndex ya en uso")
    assert len(SUELO) <= GRUPOS, len(SUELO); suelo = obj = ""
    for i, (n, sup, bal, rum, col, op, dif, pri, pts) in enumerate(SUELO):
        suelo += (f'\t\t\t<Apron displayName="{TAG} {n}" parentGroupID="1" groupIndex="{GRUPO + i}" surface="{sup}" drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" '
                  f'priority="{pri}" tiling="{bal + .01:.6f}" heading="{rum:.6f}" falloff="{dif:.6f}" opacity="{op}" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                  '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>\n' % col + "".join('\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % latlon(p) for p in pts) + "\t\t\t</Apron>\n")
    O = list(objetos(con_carpas))
    for i, (m, a, b, r, h) in enumerate(O, 1):
        g = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + m)).upper() + "}"; la, lo = latlon((a, b))
        ins = "\t\t<UseInstancing/>\n" if m.endswith(("Bordillo", "Marquesina")) else ""; nor = "TRUE" if m.endswith(("Marquesina", "Bordillo")) else "FALSE"
        obj += (f'\t<SceneryObject displayName="{TAG} {i}" lat="{la:.14f}" lon="{lo:.14f}" alt="{h:.14f}" pitch="0.000000" bank="0.000000" heading="{r % 360:.6f}" imageComplexity="VERY_SPARSE" '
                f'altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="{nor}">\n{ins}\t\t<LibraryObject name="{g}" scale="1.000000"/>\n\t</SceneryObject>\n')
    for marca, texto in (("\t\t</Aprons>", suelo), ("\t<Airport ", obj)):
        assert s.count(marca) == 1, marca
        s = s.replace(marca, texto + marca)
    return s, f"{len(SUELO)} suelos (grupos {GRUPO} a {GRUPO + len(SUELO) - 1}), {len(O)} objetos, carpas: {'si' if con_carpas else 'no'}"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH); p.add_argument("--carpas", action="store_true", help="ya no hace falta"); p.add_argument("--sin-carpas", action="store_true"); p.add_argument("--write", action="store_true"); a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read(); s, dice = insertar(raw.replace("\r\n", "\n"), not a.sin_carpas); print(dice)
    if a.write: open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)
