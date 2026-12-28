"""Pave the surroundings of the control tower in LETO.xml: ground, bays, kerbs, car shelters and parked cars.

Measured on recent aerial imagery, in metres in the frame of the tower model: x along the building to the north-east,
y towards the apron. The number of bays is a reading of worn paint. The cars are SimObjects of the simulator
(fs24-microsoft-simobjects-vehicles): most stand where imagery shows one, those under the shelters and the van are made
up, and the models are examples.
It can be run again: what it wrote before is replaced.

    python reference/tools/tower_parking.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re
import uuid

from letoxml import XML_PATH

TAG = "TWR parking"
FIRST_GROUP, GROUPS = 7000, 300
LAT, LON, BEARING = 40.488905, -3.444338, 43.4                 # as the tower
KX, KY = 111320 * math.cos(math.radians(LAT)), 111132

ASPHALT, CONCRETE = "27C94335-87AB-4FBE-98FE-B16997A362BE", "5F176ECE-1D3C-4F09-90E6-767E651D5FDA"
ROAD, LOT, SLAB, PATH = (ASPHALT, 18.01, (112, 107, 101)), (ASPHALT, 18.01, (134, 127, 118)), (CONCRETE, 17.01, (116, 111, 102)), (CONCRETE, 17.01, (138, 133, 124))

# name, look, priority, outline
GROUND = [
    ("street", ROAD, 1, [(-66, -44), (66, -44), (66, -37.7), (64.2, -37.4), (62.6, -36.4), (61.9, -34.6), (61.8, 57.4), (56.6, 57.4), (56.6, -34.6), (56.2, -36.3), (55, -37.4), (53.2, -37.7), (-66, -37.7)]),
    ("lot", LOT, 2, [(-61.6, -37.75), (-50.3, -37.75), (-50.3, -36.4), (-17.1, -36.4), (-17.1, -37.75), (15.4, -37.75), (15.4, -36.4), (45.6, -36.4), (45.6, -10), (46.5, -10), (46.5, 11.2), (23.8, 11.2), (23.8, 5.6),
                     (-19.6, 5.6), (-19.6, 11.2), (-55.7, 11.2), (-55.7, 6.2), (-58.3, 5.6), (-60.2, 4.2), (-60.8, 2)]),
    ("tower slab", SLAB, 3, [(-17.8, 5), (-17.8, 57.6), (10.5, 57.6), (7.2, 50), (5.6, 40), (5.6, 28), (7.6, 20), (11.5, 14.6), (14.6, 5), (9, -6), (-9, -6)]),
    ("entrance", PATH, 4, [(-20.5, -30.4), (20.5, -30.4), (20.5, -24), (-20.5, -24)]),
    ("pavement west", PATH, 5, [(-49.6, -25.3), (-20.4, -25.3), (-20.4, -23), (-49.6, -23)]),
    ("pavement east", PATH, 6, [(20.4, -25.3), (51.2, -25.3), (51.2, -23), (20.4, -23)]),
    ("side path", PATH, 7, [(50, -16.8), (52.8, -16.8), (56.8, -19.6), (56.8, -18.2), (53.4, -15.2), (50, -15.2)])]

# first line, spacing, number of bays, y of both ends
BAYS = [(-55.5, 2.5, 14, 6.3, 11.0), (24, 2.5, 9, 6.3, 11.0), (-50.9, 2.5, 12, -6.7, -1.6), (20.5, 2.5, 5, -6.7, -1.6), (35.5, 2.58, 4, -6.7, -1.6),
        (-50.6, 2.5, 6, -30.4, -25.5), (-34.8, 2.5, 5, -30.4, -25.5), (20.6, 2.5, 2, -30.4, -25.5), (26.3, 2.4, 8, -30.4, -25.5)]

# the road is on the left of each run
KERBS = [[(-17.1, -37.6), (-50.3, -37.6)], [(-50.3, -36.5), (-17.1, -36.5)], [(53, -37.6), (15.4, -37.6)], [(15.4, -36.5), (45.6, -36.5)], [(45.7, -36.5), (45.7, -25.4)],
         [(-60.9, 2), (-60.9, -37.6)], [(-19.7, 11.3), (-55.7, 11.3)], [(46.5, 11.3), (23.8, 11.3)], [(46.6, -9.4), (46.6, 11.3)], [(23.7, 11.3), (23.7, 5.6)], [(-55.8, 11.3), (-55.8, 6.2)],
         [(20.5, -30.5), (-20.5, -30.5)], [(-20.5, -25.4), (-49.6, -25.4)], [(45.6, -25.4), (20.5, -25.4)]]

SHELTERS = [(x, -28.4, 0) for x in (-48.1, -43.1, -38.1, 23.1)] + [(x, -3.5, 180) for x in (38.05, 43.1)]

IN, OUT = 0, 180                                                 # nose towards +y or -y
CARS = [  # street side
    (-31.9, -27.6, IN, "Car_EUR_04_White"), (-24.4, -27.5, IN, "Car_EUR_03_Black"), (29.2, -27.5, IN, "Car_EUR_03_Red"), (31.6, -27.4, IN, "Car_EUR_02_Blue"), (34.0, -27.6, OUT, "Car_EUR_01_black"),
    (38.9, -27.3, IN, "Car_EUR_01_black"), (41.2, -27.6, IN, "Car_EUR_04_White"), (43.7, -27.5, IN, "Car_EUR_04_Blue"), (-46.8, -27.9, IN, "Car_EUR_02_Silver"), (-39.3, -27.8, IN, "MiniCar_01_Dark_Blue"), (24.4, -27.8, IN, "Car_EUR_03_Beige"),
    # apron side
    (-44.2, 8.7, IN, "Car_EUR_04_White"), (-39.2, 8.8, IN, "Car_EUR_04_White"), (25.3, 8.7, IN, "Car_EUR_03_Black"), (-49.6, -4.1, OUT, "Car_EUR_04_White"), (-44.6, -4.2, OUT, "Car_EUR_03_Blue"), (-39.6, -4.1, IN, "Car_EUR_01_black"),
    (-37.1, -4.2, OUT, "Car_EUR_02_Blue"), (-29.6, -4.1, OUT, "Car_EUR_02_Silver"), (24.3, -4.1, OUT, "Car_EUR_02_Silver"), (26.8, -4.0, OUT, "MiniCar_01_Cream"), (31.6, -4.2, OUT, "Van_EUR_Blue"), (36.8, -4.0, IN, "Car_EUR_04_White")]

MODELS = {n: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + n)).upper() + "}" for n in ("LETO_Bordillo_10", "LETO_Bordillo_2", "LETO_Marquesina")}
MODULES = (("LETO_Bordillo_10", 10), ("LETO_Bordillo_2", 2.5))


def latlon(x, y):
    a = math.radians(BEARING)
    return LAT + (x * math.cos(a) + y * math.sin(a)) / KY, LON + (x * math.sin(a) - y * math.cos(a)) / KX


def kerbs():
    """(model, centre, heading) of the modules along each run; what is left over is closed by one more, overlapping."""
    out = []
    for a, b in KERBS:
        size = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / size, (b[1] - a[1]) / size
        heading = (BEARING - math.degrees(math.atan2(uy, ux)) + 90) % 360
        at = 0
        while size - at > .3:
            name, step = next(((n, s) for n, s in MODULES if s <= size - at + .02), MODULES[-1])
            middle = at + step / 2 if at + step <= size + .02 else size - step / 2
            out.append((name, (a[0] + ux * middle, a[1] + uy * middle), heading))
            at += step
    return out


def cars():
    r = random.Random(4)
    return [("Microsoft_" + n, (x + r.uniform(-.1, .1), y + r.uniform(-.15, .15)), (BEARING - 90 + way + r.uniform(-1.5, 1.5)) % 360) for x, y, way, n in CARS]


def lines():
    return [((x0 + step * i, a), (x0 + step * i, b)) for x0, step, n, a, b in BAYS for i in range(n + 1)]


def insert(s):
    ours = "|".join(str(FIRST_GROUP + i) for i in range(GROUPS))
    for tag in ("Apron", "PaintedLine", "SceneryObject"):
        s = re.sub(rf'\t*<{tag} displayName="{TAG}[^>]*>.*?</{tag}>\n', "", s, flags=re.S)
    if re.search(rf'groupIndex="({ours})"', s):
        raise SystemExit("group indices already in use")
    group = FIRST_GROUP
    vertex = lambda p: '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % latlon(*p)
    aprons = painted = objects = ""
    for name, (surface, tiling, colour), priority, points in GROUND:
        aprons += (f'\t\t\t<Apron displayName="{TAG} {name}" parentGroupID="1" groupIndex="{group}" surface="{{{surface}}}" drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" '
                   f'priority="{priority}" tiling="{tiling:.6f}" heading="{math.radians(BEARING):.6f}" falloff="0.000000" opacity="255" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                   '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>\n' % colour + "".join(map(vertex, points)) + "\t\t\t</Apron>\n")
        group += 1
    for p in lines():
        painted += f'\t\t\t<PaintedLine displayName="{TAG} bays" parentGroupID="1" groupIndex="{group}" type="EDGE_SERVICE_SOLID" outlineType="NO_OUTLINE" trueAngle="NONE">\n' + "".join(map(vertex, p)) + "\t\t\t</PaintedLine>\n"
        group += 1
    placed = [(n, p, h, f'<LibraryObject name="{MODELS[n]}" scale="1.000000"/>', "TRUE") for n, p, h in kerbs() + [("LETO_Marquesina", (x, y), (BEARING + 90 + turn) % 360) for x, y, turn in SHELTERS]]
    placed += [(n, p, h, f'<SimObject containerTitle="{n}" scale="1.000000"/>', "FALSE") for n, p, h in cars()]
    for name, p, heading, what, normal in placed:
        objects += ('\t<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="NORMAL" altitudeIsAgl="TRUE" snapToGround="TRUE" snapToNormal="%s">\n'
                    "\t\t%s\n\t</SceneryObject>\n") % (TAG, name, *latlon(*p), heading, normal, what)
    for mark, text in (("\t\t</Aprons>", aprons), ("\t\t</PaintedElements>", painted), ('\t<SceneryObject displayName="LETO_QRA"', objects)):
        assert s.count(mark) == 1, mark
        s = s.replace(mark, text + mark)
    assert group - FIRST_GROUP <= GROUPS
    return s, f"{len(GROUND)} aprons, {len(lines())} lines, {len(kerbs())} kerbs, {len(SHELTERS)} shelters, {len(CARS)} cars"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = open(a.xml, encoding="utf-8", newline="").read()
    s, summary = insert(raw.replace("\r\n", "\n"))
    print(summary)
    if a.write:
        open(a.xml, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if "\r\n" in raw else s)


if __name__ == "__main__":
    main()
