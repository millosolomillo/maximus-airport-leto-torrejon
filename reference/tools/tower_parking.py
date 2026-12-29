"""Surroundings of the control tower in LETO.xml: streets, car park, tower slab, bays, kerbs, lawns, trees, street furniture and parked cars.

In metres in the frame of the tower model: x along the building to the north-east, y towards the apron. Traced on recent satellite imagery (Google,
Airbus 2026), which matches the vertices of the author's aprons in this frame. The author's ground, lines and STOPs stay as they are: the slab, the
west street and the side street start on the vertices of his "Main apron" exits and go on with his same surface, tiling, heading and colour; the side
street turns from his concrete into asphalt little by little. The slab joints run over both sides of the seam.
The asphalt of the car park is darker than on the imagery on purpose, as newly laid. Made up: the lamps, signs, benches and bins, the stains, the cars
in the shade of the building and the van; the kind of trees and hedge. The high floodlight mast at (-51, 15.5) is left out: it comes in a separate model.
The streets are flat aprons that follow the ground, so the cars of the simulator stand on them; kerbs, verges and pavements are the model
LETO_TWR_Entorno, made from these outlines and from the measured height of the ground; the lawns are LETO_TWR_Terreno, projected on the terrain; lamps
and signs are LETO_TWR_Calle. It can be run again: what it wrote before is replaced.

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

ASPHALT, CONCRETE = "{27C94335-87AB-4FBE-98FE-B16997A362BE}", "{5F176ECE-1D3C-4F09-90E6-767E651D5FDA}"
ALONG, ACROSS = 5.526061, 0.813672                             # headings of the two families of ground of the author
EXIT_C, SIDE_C, STREET_C, LOT_C, FRONT_C = (140, 131, 121), (146, 137, 126), (115, 112, 112), (76, 75, 77), (150, 143, 132)
WHITE_C, JOINT_C, SEAL_C = (204, 202, 195), (62, 53, 43), (36, 34, 33)


def latlon(x, y):
    a = math.radians(BEARING)
    return LAT + (x * math.cos(a) + y * math.sin(a)) / KY, LON + (x * math.sin(a) - y * math.cos(a)) / KX


def arc(x, y, r, a0, a1, n=8):
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def box(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def inside(p, outline):
    c = False
    for (a, b), (d, e) in zip(outline, outline[1:] + outline[:1]):
        if (b > p[1]) != (e > p[1]) and p[0] < (d - a) * (p[1] - b) / (e - b) + a:
            c = not c
    return c


def ramp(x0, x1, y0, y1, a, b, n):
    """from colour a (at y0) to colour b (at y1) in n steps too small to be seen"""
    mix = lambda i: tuple(round(p + (q - p) * (i + .5) / n) for p, q in zip(a, b))
    return [("side street blend", ASPHALT, 18, ACROSS, mix(i), 255, 0, 2, box(x0, x1, y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n)) for i in range(n)]


CORNER_W, CORNER_E, CORNER_F = arc(-59.6, -30.4, 5.5, 180, 270), arc(54.2, -31.8, 4.16, 270, 360), arc(67.0, -31.8, 4.14, 180, 270)
LOT_SW, LOT_NW = arc(-56.65, -31.2, 3.3, 180, 270), arc(-56.4, 4.7, 3.4, 90, 180)

# name, surface, tiling, heading, colour, opacity, falloff, priority, outline
GROUND = [
    ("west street", ASPHALT, 18, ACROSS, STREET_C, 255, 0, 1, [(-65.11, -19.40), (-75.11, -19.42), (-75.11, -50), (-65.1, -50)]),
    ("street", ASPHALT, 18, ALONG, STREET_C, 255, 0, 1, [(-65.1, -42.3), (74, -42.3), (74, -35.94), (67.0, -35.94), *CORNER_F[::-1], (62.862, -29), (58.363, -29), *CORNER_E[::-1], *CORNER_W[::-1]]),
    ("side street", CONCRETE, 17, ACROSS, SIDE_C, 255, 0, 1, [(62.862, -19.225), (58.363, -19.231), (58.363, -29), (62.862, -29)]),
    ("lot", ASPHALT, 18, ALONG, LOT_C, 255, 0, 2, [(-15.8, -35.94), (17.0, -35.94), (17.0, -34.5), (46.45, -34.5), (46.45, -24.0), (51.2, -24.0), (51.2, -5.0), (46.5, -5.0), (46.5, 13.35), (21.55, 13.35), (21.55, 8.8), (0, 8.8), (-16.59, 13.15), (-54.95, 13.15),
                                                   (-54.95, 8.1), *LOT_NW, *LOT_SW, (-15.8, -34.5)]),
    ("tower slab", CONCRETE, 17, ALONG, EXIT_C, 255, 0, 3, [(-16.589, 28.65), (-16.589, 5.4), (-12.4, 1.2), (12.0, 1.2), (15.3, 4.5), (15.3, 19.9), (4.906, 28.68)]),
    ("entrance", CONCRETE, 17, ALONG, FRONT_C, 255, 0, 3, box(-20.4, 20.7, -28.75, -21.4))]
GROUND += [("worn end", ASPHALT, 18, h, STREET_C, 150, 3, 0, b) for h, b in ((ACROSS, box(-75.11, -65.1, -56, -47)), (ALONG, box(71, 80, -42.3, -35.94)))]
GROUND += ramp(58.363, 62.862, -20.6, -29.0, SIDE_C, STREET_C, 12)
# dust carried from one ground to the next, thinner the further it gets, in steps too small to be seen
def dust(surface, colour, top, n, step, x0, x1, y0, y1, dx, dy):
    """n bands next to each other from the first one on, going to (dx, dy), from opacity top down to nothing"""
    return [("dust", surface, 17 if surface == CONCRETE else 18, ALONG, colour, round(top * (1 - i / n) ** 1.4), 0, 4, box(x0 + dx * step * i, x1 + dx * step * i, y0 + dy * step * i, y1 + dy * step * i)) for i in range(n)]


GROUND += dust(ASPHALT, STREET_C, 190, 12, .35, -15.8, 17.0, -35.94, -35.59, 0, 1) + dust(ASPHALT, EXIT_C, 90, 7, .25, -12.4, 12.0, .95, 1.2, 0, -1) + dust(ASPHALT, EXIT_C, 90, 7, .25, -16.839, -16.589, 5.4, 13.15, -1, 0)
GROUND += dust(ASPHALT, FRONT_C, 80, 7, .25, -20.4, 20.7, -29.0, -28.75, 0, -1) + dust(CONCRETE, (92, 87, 82), 64, 7, .4, -12.4, 12.0, 1.2, 1.6, 0, 1) + dust(CONCRETE, (92, 87, 82), 56, 6, .3, -20.4, 20.7, -28.75, -28.45, 0, 1)
# wheel marks, damp, repairs and oil, see-through; three of them lie across the seam with the author's concrete
GROUND += [("stain", s, 17 if s == CONCRETE else 18, ALONG, c, o, f, 5, box(*b)) for s, c, o, f, b in (
    (CONCRETE, (104, 97, 90), 70, 2.4, (-11.5, 2.5, 21.5, 37)), (CONCRETE, (168, 160, 148), 60, 2.0, (-15.8, -12.8, 14, 40)), (CONCRETE, (112, 104, 96), 60, 1.6, (-3, 4.4, 27, 45)), (CONCRETE, (108, 101, 94), 60, 2, (6, 14, 6, 17)), (CONCRETE, (176, 168, 156), 80, .9, (-12.2, -8.0, 26.6, 33.2)),
    (ASPHALT, (98, 96, 95), 80, .5, (-45, -8, -32.6, -31.9)), (ASPHALT, (98, 96, 95), 80, .5, (-45, -8, -30.6, -29.9)), (ASPHALT, (98, 96, 95), 80, .5, (4, 44, -32.6, -31.9)), (ASPHALT, (98, 96, 95), 80, .5, (4, 44, -30.6, -29.9)), (ASPHALT, (98, 96, 95), 80, .5, (-57.6, -56.9, -28, 3)), (ASPHALT, (98, 96, 95), 80, .5, (-55.2, -54.5, -28, 3)),
    (ASPHALT, (98, 96, 95), 70, .5, (-50, -20, 4.9, 5.6)), (ASPHALT, (98, 96, 95), 70, .5, (18, 44, 4.9, 5.6)), (ASPHALT, (60, 59, 61), 120, .2, (-41.6, -33.8, 2.2, 5.0)), (ASPHALT, (60, 59, 61), 120, .2, (26.4, 29.9, -34.4, -31.2)),
    (ASPHALT, (92, 91, 92), 110, .2, (-31, -22.4, -41.9, -39.4)), (ASPHALT, (92, 91, 92), 110, .2, (38, 45.4, -38.6, -36.2)), (ASPHALT, (96, 94, 92), 80, .5, (-64, 72, -38.2, -37.5)), (ASPHALT, (96, 94, 92), 80, .5, (-64, 72, -41.1, -40.4)))]
GROUND += [("oil", ASPHALT, 18, ALONG, (44, 43, 43), 110, .5, 6, box(x - a, x + a, y - .6, y + .6)) for x, y, a in ((-50.2, 9.9, .5), (-43.7, 10.2, .6), (-28.7, 9.8, .5), (30.4, 10.0, .6), (-33.8, -26.9, .5), (-26.4, -26.6, .6), (30.1, -26.8, .5), (37.7, -26.7, .6), (45.2, -26.9, .5), (-44.6, -1.9, .5), (24.2, -1.8, .6))]


def joint(a, b, w=.09, c=JOINT_C, o=140):
    n = w / 2 / math.dist(a, b)
    dx, dy = -(b[1] - a[1]) * n, (b[0] - a[0]) * n
    return ("slab joint", ASPHALT, 18, ALONG, c, o, 0, 6, [(a[0] + dx, a[1] + dy), (a[0] - dx, a[1] - dy), (b[0] - dx, b[1] - dy), (b[0] + dx, b[1] + dy)])


# the joints of the imagery at x -12.5 and y 38.7 and 26.3, carried on at the same pace to the car park
GROUND += [joint(a, b) for a, b in (((-12.5, 1.4), (-12.5, 46.2)), ((-3.8, 1.4), (-3.8, 46.2)), ((4.9, 1.4), (4.9, 28.5)), ((-12.5, 38.7), (4.9, 38.7)), ((-16.5, 26.3), (7.7, 26.3)), ((-16.5, 13.9), (15.2, 13.9)))]
GROUND += [joint(a, b, .07, SEAL_C, 215) for a, b in (((-16.589, 5.4), (-16.589, 13.1)), ((-16.589, 5.4), (-12.4, 1.2)), ((-12.4, 1.2), (12.0, 1.2)), ((12.0, 1.2), (15.3, 4.5)), ((15.3, 4.5), (15.3, 8.8)), ((-20.4, -28.75), (20.7, -28.75)), ((-15.8, -35.9), (17.0, -35.9)))]
GROUND += [joint((x, -28.7), (x, -24.4), .05, JOINT_C, 120) for x in (-14.5, -8.7, -2.9, 2.9, 8.7, 14.5)]

# painted bays: first line, spacing, number of bays, y of both ends
BAYS = [(-54.9, 2.5, 15, 8.4, 13.05), (21.6, 2.488, 10, 8.75, 13.25), (-50.9, 2.5, 12, -4.7, .35), (20.5, 2.5, 5, -4.7, .35), (36.2, 2.5, 4, -4.7, .35),
        (-50.1, 2.5, 6, -28.75, -24.2), (-35.1, 2.5, 5, -28.75, -24.2), (21.0, 2.55, 2, -28.75, -24.2), (26.4, 2.5, 8, -28.75, -24.2)]


def arrow(x, y, turn):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [(x + a * c - b * s, y + a * s + b * c) for a, b in ((-.08, -1.5), (.08, -1.5), (.08, .2), (.34, .2), (0, 1.5), (-.34, .2), (-.08, .2))]


def lines():
    """painted shapes: (name, colour, opacity, outline)"""
    out = [("bay", WHITE_C, 205, box(x0 + step * i - .06, x0 + step * i + .06, a, b)) for x0, step, n, a, b in BAYS for i in range(n + 1)]
    out += [("give way", WHITE_C, 200, box(-14.8 + 1.0 * i, -14.3 + 1.0 * i, -35.6, -35.3)) for i in range(15)] + [("arrow", WHITE_C, 190, arrow(*p)) for p in ((8.5, -32.4, 0), (-7.5, -32.4, 180))]
    out += [("dash", WHITE_C, 120, box(x, x + 2, -39.35, -39.25)) for x in range(-54, 70, 6)]
    # no parking in front of the lift door of the tower and of the planters
    k = 5
    out += [("hatch", (214, 170, 60), 190, [(x, -.5), (x + .14, -.5), (x + 1.44, 1.1), (x + 1.30, 1.1)]) for x in (-11.6 + 1.5 * i for i in range(k))] + [("hatch", (214, 170, 60), 190, b) for b in (box(-11.8, -4.0, -.62, -.5), box(-11.8, -4.0, 1.1, 1.22))]
    return out


# ---- LETO_TWR_Entorno: raised pieces with a kerb around them (surface, outline), free kerbs (the grass is on the left of each run) and steps
RAISED = [("Pradera", [(-57.2, -34.5), (-17.4, -34.5), (-16.4, -34.75), (-16.0, -35.22), (-16.4, -35.69), (-17.4, -35.94), (-57.2, -35.94)]),
          ("Pradera", [(18.6, -34.5), (46.45, -34.5), (46.45, -35.94), (18.6, -35.94), (17.6, -35.69), (17.2, -35.22), (17.6, -34.75)]),
          ("Adoquin", [(-50.4, -24.1), (-16.32, -24.1), (-16.32, -21.45), (-49.05, -21.45), (-49.05, -7.5), (-13.25, -7.5), (-13.25, -4.8), (-50.4, -4.8)]),
          ("Adoquin", [(18.02, -24.1), (52.4, -24.1), (52.4, -21.5), (51.6, -20.8), (51.6, -16.2), (52.8, -16.2), (58.37, -20.33), (58.37, -18.75), (53.4, -14.6), (51.6, -14.6), (51.6, -4.8), (13.95, -4.8), (13.95, -7.5), (50.15, -7.5), (50.15, -21.45), (18.02, -21.45)])]
KERBS = [[*[(x, y) for x, y in (LOT_SW[::-1])], *LOT_NW[::-1], (-54.95, 8.1), (-54.95, 13.15), (-16.9, 13.15)],
         [(15.45, 8.8), (21.55, 8.8), (21.55, 13.35), (46.5, 13.35), (46.5, -4.7)],
         [(46.45, -24.2), (46.45, -34.5)], [(46.45, -35.94), *CORNER_E, (58.3, -20.36)], [(58.3, -18.72), (58.3, -14.0)],
         [(-65.05, -19.5), *CORNER_W, (-57.2, -35.94)]]
STEPS = [(-12.25, 13.35, -24.3, -22.95, .165)]                                       # x, x, y, y, top over the ground of the tower

# ---- LETO_TWR_Terreno: lawn, with drier and bare patches in it; it is cut out along every hard ground
MEADOW = [box(-65.1, -16.5, -36, 46.65), box(4.85, 58.4, -36, 46.72), [(-65.1, -42.2), (3, -42.2), (3, -46.9), (-16, -46.3), (-40, -47.1), (-65.1, -46.4)], [(3, -42.2), (74, -42.2), (74, -46.2), (55, -47.0), (30, -46.4), (8, -47.2), (3, -46.9)]]
DRY = [[(-40, 27), (-33, 22), (-25, 24), (-19, 21), (-18, 30), (-27, 33), (-36, 32)], [(-63, 12), (-57, 11), (-52, 15.5), (-55, 20), (-62, 19)], [(-30, 14), (-18, 13.6), (-18, 18), (-26, 18.5)], [(-52, 36), (-44, 34), (-41, 41), (-50, 43)], [(-64.5, -14), (-60.5, -16), (-60.4, -4), (-64, -2)],
       [(29, 24), (38, 19), (46, 22), (44, 31), (34, 33)], [(48, 8), (57, 10), (56, 23), (50, 20)], [(17, 13), (21, 14.5), (28, 15), (24, 21), (18, 22)], [(47, -33), (56, -31), (57.5, -24), (49, -25)], [(-50, -45.8), (-30, -44), (-12, -45.6), (-14, -47.4), (-50, -47.4)], [(6, -45.4), (28, -44), (60, -45), (72, -44.6), (72, -47.6), (6, -47.6)]]
BARE = [[(15.8, 15.5), (18.4, 15), (20.4, 18), (18.4, 21), (16.2, 20.4)], [(-55, 13.6), (-50, 13.6), (-49, 15.4), (-53.6, 16)], [(50, -31), (54, -31.6), (55, -28), (51.4, -27)], [(-49, -42.3), (-43, -42.3), (-43.4, -44.6), (-48, -44.8)], [(-8, -42.4), (0, -42.4), (3, -46), (-6, -46.6)], [(52, 16), (55.4, 17), (54.6, 20.4), (52, 19.6)]]

# ---- trees and hedge: model, x, y, scale
TREES = [("43_Arbol", -46.4, -43.4, .62), ("43_Arbol", -3.4, -45.6, .68), ("SAER_Olivo", -61.6, -17.6, 1.15), ("43_Arbol", 60.2, -46.2, .55), ("SAER_Joven", 54.2, -27.2, .85), ("SAER_Mata", -60.6, 1.8, .9), ("SAER_Mata", 54.6, -8.4, 1.1), ("SAER_Mata", 53.4, -2.0, .9), ("SAER_Mata", -62.8, 24.2, 1.0), ("SAER_Mata", 16.9, 18.4, .8)]
TREES += [("SAER_Mata", x, -35.22 + .1 * math.sin(i * 2.3), .52 + .11 * math.sin(i * 1.7)) for i, x in enumerate([-55.8 + 1.45 * j for j in range(27)] + [19.4 + 1.45 * j for j in range(19)]) if i % 9 != 4]
TREES += [("SAER_Mata", x, y, s) for x, y, s in ((-17.2, -.6, .72), (-15.6, -.7, .80), (-14.1, -.55, .68), (14.9, -.6, .74), (16.5, -.7, .66), (17.9, -.55, .80))]          # in the planters beside the shaft

# ---- LETO_TWR_Calle: what, x, y, turn (the light of a lamp and the face of a sign look to -y at 0)
STREET = [("farola", x, y, r) for x, y, r in ((-30.0, -35.22, 180), (31.6, -35.22, 180), (-36.0, 13.9, 0), (34.0, 14.1, 0), (-60.7, -9.0, 90))]
STREET += [("stop", 57.4, -34.2, 180), ("park", 18.6, -35.22, 0), ("v20", -20.0, -35.22, 0), ("hidrante", -49.8, -23.4, 0), ("hidrante", 52.6, -11.6, 0)] + [("papelera", x, y, r) for x, y, r in ((-17.2, -21.9, 0), (18.9, -21.9, 0), (-14.2, -7.0, 180))]
STREET += [("banco", x, y, r) for x, y, r in ((-20.4, -22.1, 0), (22.0, -22.1, 0))] + [("bici", 24.6 + .75 * i, -22.4, 90) for i in range(4)] + [("bolardo", x, -24.95, 0) for x in (-16.0, -13.6, 14.7, 17.6)] + [("tapa", x, y, 0) for x, y in ((-24, -33.2), (30, -33.4), (-58.3, -6), (-30, 3.4), (26, 4.2), (2, -40.2), (-9.4, 20.4))]

SHELTERS = [(x, -26.65, 0) for x in (-47.6, -42.6, -37.6, 23.55)] + [(x, -1.55, 180) for x in (38.7, 43.7)]

IN, OUT = 0, 180                                                 # nose towards +y or -y
CARS = [  # street side: as on the imagery
    (-33.85, -26.62, IN, "Car_EUR_04_White"), (-31.35, -26.82, IN, "Car_EUR_03_Red"), (-26.35, -26.52, IN, "Car_EUR_02_Silver"), (27.65, -26.52, IN, "Car_EUR_03_Red"), (30.15, -26.72, OUT, "Car_EUR_02_Silver"), (32.65, -26.42, IN, "Car_EUR_04_White"), (35.15, -26.62, IN, "Car_EUR_01_black"),
    (37.65, -26.62, IN, "Car_EUR_02_Silver"), (40.15, -26.72, OUT, "Car_EUR_04_White"), (42.65, -26.52, IN, "Car_EUR_03_Black"), (45.15, -26.42, IN, "Car_EUR_04_Blue"), (-46.35, -26.52, IN, "Car_EUR_02_Silver"), (-38.85, -26.42, IN, "MiniCar_01_Dark_Blue"), (22.3, -26.42, IN, "Car_EUR_03_Beige"),
    # apron side: two in each row of the lawn and one by the corner on the imagery, the rest in the shade
    (-51.15, 10.9, IN, "MiniCar_01_Cream"), (-43.65, 10.9, IN, "Car_EUR_04_White"), (25.35, 11.1, IN, "Car_EUR_03_Black"), (30.35, 11.1, IN, "Car_EUR_04_White"), (-49.65, -2.1, OUT, "Car_EUR_03_Red"), (-44.65, -2.2, OUT, "Car_EUR_03_Blue"), (-37.15, -2.2, OUT, "Car_EUR_02_Blue"),
    (-29.65, -2.1, OUT, "Car_EUR_02_Silver"), (24.25, -2.1, OUT, "Car_EUR_02_Silver"), (26.75, -2.0, OUT, "MiniCar_01_Cream"), (31.75, -1.95, OUT, "Van_EUR_Blue"), (37.45, -2.0, IN, "Car_EUR_04_White")]


def guid(name):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "maximus-airport-leto-torrejon/" + name)).upper() + "}"


def cars():
    r = random.Random(4)
    return [("Microsoft_" + n, x + r.uniform(-.1, .1), y + r.uniform(-.15, .15), (BEARING - 90 + way + r.uniform(-1.5, 1.5)) % 360) for x, y, way, n in CARS]


def tufts():
    """tall grass here and there on the lawns, away from every hard ground"""
    r, out = random.Random(7), []
    hard = [g[-1] for g in GROUND if g[5] == 255] + [p for _, p in RAISED]
    for z in MEADOW:
        x0, x1, y0, y1 = min(p[0] for p in z) + 1.6, max(p[0] for p in z) - 1.6, min(p[1] for p in z) + 1.6, max(p[1] for p in z) - 1.6
        for _ in range(int((x1 - x0) * (y1 - y0) / 26)):
            p = r.uniform(x0, x1), r.uniform(y0, y1)
            ring = [(p[0] + 2.2 * math.cos(a), p[1] + 2.2 * math.sin(a)) for a in (0, .8, 1.6, 2.4, 3.1, 3.9, 4.7, 5.5)]
            dry = any(inside(p, q) for q in DRY + BARE)
            if r.random() < (.75 if dry else .3) and not any(inside(q, h) for q in ring + [p] for h in hard) and all(math.dist(p, q[1:3]) > 3 for q in out) and not (45.5 < p[0] < 60 and -22 < p[1] < -12):
                out.append(("SAER_Hierba", *p, r.uniform(.45, .8)))
    return out


def insert(s):
    for tag in ("Apron", "PaintedLine", "SceneryObject", "ProjectedMesh"):
        s = re.sub(rf'\t*<{tag} displayName="{TAG}(?:(?!</{tag}>).)*</{tag}>\n', "", s, flags=re.S)
    if set(map(int, re.findall(r'groupIndex="(\d+)"', s))) & set(range(FIRST_GROUP, FIRST_GROUP + GROUPS)):
        raise SystemExit("group indices already in use")
    group = FIRST_GROUP
    vertex = lambda p: '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % latlon(*p)
    aprons = objects = ""
    paint = [(n, CONCRETE, 17, ALONG, c, o, 0, 9, p) for n, c, o, p in lines()]
    for name, surface, tiling, heading, colour, opacity, falloff, priority, points in GROUND + paint:
        aprons += (f'\t\t\t<Apron displayName="{TAG} {name}" parentGroupID="1" groupIndex="{group}" surface="{surface}" drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" '
                   f'priority="{priority}" tiling="{tiling + .01:.6f}" heading="{heading:.6f}" falloff="{falloff:.6f}" opacity="{opacity}" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                   '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>\n' % colour + "".join(map(vertex, points)) + "\t\t\t</Apron>\n")
        group += 1
    assert group < FIRST_GROUP + GROUPS, group
    r = random.Random(4)
    head = '<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="0.00000000000000" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="%s" altitudeIsAgl="TRUE" snapToGround="%s" snapToNormal="%s">'
    placed = [("LETO_TWR_" + n, 0, 0, BEARING + 90, "VERY_SPARSE", "FALSE", "FALSE", 1, 0) for n in ("Entorno", "Calle")]
    placed += [("LETO_Marquesina", x, y, BEARING + 90 + turn, "NORMAL", "TRUE", "TRUE", 1, 0) for x, y, turn in SHELTERS]
    placed += [("LETO_" + n, x, y, r.uniform(0, 360), "NORMAL", "TRUE", "TRUE" if n == "SAER_Hierba" else "FALSE", z, 1) for n, x, y, z in TREES + tufts()]
    placed += [(n, x, y, h, "NORMAL", "TRUE", "FALSE", 1, 0) for n, x, y, h in cars()]
    for name, x, y, h, density, snap, normal, scale, many in placed:
        what = f'<SimObject containerTitle="{name}" scale="1.000000"/>' if name.startswith("Microsoft") else f'<LibraryObject name="{guid(name)}" scale="{scale:.6f}"/>'
        objects += "\t" + head % (TAG, name, *latlon(x, y), h % 360, density, snap, normal) + "\n" + ("\t\t<UseInstancing/>\n" if many else "") + "\t\t" + what + "\n\t</SceneryObject>\n"
    mesh = (f'\t<ProjectedMesh displayName="{TAG} terrain" groupIndex="{FIRST_GROUP + GROUPS - 1}" priority="0" groundMerging="FALSE">\n\t\t' + head % (TAG, "LETO_TWR_Terreno", *latlon(0, 0), (BEARING + 90) % 360, "VERY_SPARSE", "TRUE", "FALSE")
            + f'\n\t\t\t<LibraryObject name="{guid("LETO_TWR_Terreno")}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for mark, text in (("\t\t</Aprons>", aprons), ('\t<SceneryObject displayName="LETO_QRA"', mesh + objects)):
        assert s.count(mark) == 1, mark
        s = s.replace(mark, text + mark)
    return s, f"{len(GROUND)} aprons, {len(paint)} painted shapes, {len(SHELTERS)} shelters, {len(TREES)} trees and bushes, {len(tufts())} patches of grass, {len(CARS)} cars; groups up to {group - 1}"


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
