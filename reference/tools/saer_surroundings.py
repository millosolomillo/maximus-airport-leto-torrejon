"""Surroundings of the SAER building in LETO.xml: road and gate, car parks, zebra crossings, lawns, trees and parked cars.

In the frame of saer_buildings.py (s along the apron, t to the north). Traced on aerial imagery; the crossing in front of the west
wing, the gate, the firs, the olive trees, the almonds and the street lamps were located on an aerial photo by solving its camera with 23
corners of the buildings (about 0.5 m). Made up: the crossing and the lines of the west car park, the arrows, the exact number of bays,
the hatched patch of the gravel island, which cars are parked and what is written where
the two lanes meet the apron (the imagery shows a word there, not which one). The asphalt is flat apron with painted lines, so the cars of the simulator stand on it;
pavements, kerbs and lawns are the model LETO_SAER_Entorno; the meadow is LETO_SAER_Pradera, projected on the terrain.
It can be run again: what it wrote before is replaced. The models are made from these same outlines.

    python reference/tools/saer_surroundings.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

from letoxml import XML_PATH
from saer_buildings import BEARING, guid, latlon

TAG = "SAER surroundings"
FIRST_GROUP, GROUPS = 7400, 500
ASPHALT, CONCRETE = "{27C94335-87AB-4FBE-98FE-B16997A362BE}", "{5F176ECE-1D3C-4F09-90E6-767E651D5FDA}"      # as tower_parking.py
APRON = "{93EBCB82-56F2-4F47-9413-0279381D58E4}"             # surface of the SAER apron: with its same tiling, heading and colour the asphalt goes on without a seam
WHITE, GREEN = (226, 226, 220), (92, 128, 92)
KERB = 179.4                                              # where the lawns begin; the apron ends 0.8 to 1.7 m before, at t = 177.68 (west) to 178.63 m (east)

EDGE_N = [(-70, 246.3), (-60, 250), (-50, 253.4), (-40, 256.3), (-30, 258.8), (-20, 260.3), (-10, 261), (0, 261.3), (11, 261.6)]           # north side of the road
EDGE_S = [(-5.2, 253.2), (-10, 252.4), (-20, 250.6), (-30, 249), (-40, 246.4), (-50, 243), (-60, 239), (-70, 234.6)]
# name, surface, tiling, colour, opacity, falloff, priority, outline
GROUND = [
    ("apron edge", APRON, 28, (91, 90, 90), 255, 0, 0, [(-.12, 177.3), (199.58, 178.2), (199.62, KERB + .1), (-.3, KERB + .1)]),
    ("hangar west pad", CONCRETE, 17, (140, 135, 126), 255, 0, 2, [(65.6, KERB), (77.2, KERB), (77.2, 182.4), (65.6, 182.4)]),
    ("hangar east pad", CONCRETE, 17, (140, 135, 126), 255, 0, 2, [(162.6, KERB), (174.7, KERB), (174.7, 182.4), (162.6, 182.4)]),
    ("rear building pad", CONCRETE, 17, (146, 140, 129), 255, 0, 2, [(186.9, KERB), (199.6, KERB), (198.4, 187.3), (186.9, 187.3)]),
    ("road", ASPHALT, 18, (112, 108, 102), 255, 0, 1, EDGE_N + [(11, 253.2), (-1.5, 253.2)] + EDGE_S),
    ("yard", ASPHALT, 18, (130, 124, 115), 255, 0, 2, [(11, 253.2), (67, 253.2), (67, 250.4), (127, 250.4), (127, 247.3), (170.3, 247.3), (170.3, 240.2), (174.5, 240.2), (174.5, KERB), (187, KERB), (187, 251.7), (201.6, 251.7), (202.4, 258), (200, 264.6),
                                                      (187, 270.4), (175, 275), (161.5, 279.4), (66.5, 279.4), (66.5, 272.2), (51, 271.8), (44, 272.4), (32, 269.4), (28.6, 268.2), (28.6, 264.6), (20, 264.6), (10.6, 264.6), (10.6, 261.4)]),
    ("west car park", ASPHALT, 18, (138, 131, 121), 255, 0, 3, [(-1.6, 253.4), (11.2, 253.4), (11.2, KERB), (-.3, KERB), (-.4, 184), (-1.6, 191)]),
    ("west bays", CONCRETE, 17, (150, 144, 133), 255, 0, 4, [(-3.7, 192.8), (1.2, 192.8), (1.2, 239.4), (-3.7, 239.4)]),
    ("rear lane", CONCRETE, 17, (138, 133, 124), 255, 0, 3, [(174.6, KERB), (178.2, KERB), (178.2, 247), (174.6, 247)]),
    ("flag pad", CONCRETE, 17, GREEN, 255, 0, 5, [(11.2, 262), (19.4, 262), (19.4, 264.4), (11.2, 264.4)])]
# darker repairs and worn strips, see-through
GROUND += [("patch %d" % i, ASPHALT, 18, c, o, .6, 6, [(a, c0), (b, c0), (b, d), (a, d)]) for i, (a, b, c0, d, c, o) in enumerate([
    (33, 47.5, 257.2, 259.1, (84, 82, 80), 120), (70, 100, 255.2, 256.3, (88, 85, 82), 110), (104, 109, 251.5, 257.6, (80, 78, 76), 130), (163, 172, 256, 263, (92, 88, 82), 100), (176.6, 178.4, 196, 238, (86, 84, 80), 110),
    (2.6, 4.0, 196, 246, (92, 89, 84), 90), (-34, -22, 253.4, 255, (78, 76, 74), 120), (92, 150, 269.4, 270.6, (90, 87, 82), 100)])]

# the two ways into the apron and the foot of the kerb: the colour changes little by little, and the wheels leave their marks over the joint
GROUND += [("joint", ASPHALT, 18, c, o, f, 6, [(a, c0), (b, c0), (b, d), (a, d)]) for a, b, c0, d, c, o, f in (
    (-.2, 11.1, KERB - .9, 183.2, (100, 98, 95), 150, 1.4), (.4, 10.6, KERB, 188.5, (108, 104, 99), 90, 2.4), (174.8, 186.9, KERB - .9, 183.2, (100, 98, 95), 150, 1.4), (175.4, 186.5, KERB, 188.5, (108, 104, 99), 90, 2.4),
    (11.4, 65.8, KERB - 1.1, KERB + .1, (112, 106, 95), 90, .5), (2.2, 2.9, 175.2, 193, (62, 61, 60), 70, .3), (4.0, 4.7, 175.2, 193, (62, 61, 60), 70, .3), (181.7, 182.4, 175.2, 196, (62, 61, 60), 70, .3), (183.6, 184.3, 175.2, 196, (62, 61, 60), 70, .3))]


def zebra(name, s0, s1, t0, t1, along):
    """bars 0.5 m wide every 1 m; `along` is the way people walk"""
    a, b = (s0, s1) if along == "s" else (t0, t1)
    n = int((b - a + .5) // 1)
    m = a + (b - a - (n - .5)) / 2
    for i in range(n):
        u = m + i
        yield "crossing " + name, [(u, t0), (u + .5, t0), (u + .5, t1), (u, t1)] if along == "s" else [(s0, u), (s1, u), (s1, u + .5), (s0, u + .5)]


def arrow(s, t, turn):
    c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return "arrow", [(s + x * c - y * q, t + x * q + y * c) for x, y in ((-.08, -1.6), (.08, -1.6), (.08, .2), (.36, .2), (0, 1.6), (-.36, .2), (-.08, .2))]


CROSSINGS = [("west wing", 20.7, 24.6, 254.6, 261.4, "t"), ("car park", 1.6, 10.6, 249.4, 252.4, "s"), ("entrance", 60.6, 63.6, 253.9, 257.9, "t")]
PAINT = [z for c in CROSSINGS for z in zebra(*c)]
PAINT += [("stop line", p) for p in ([(-1.0, 253.4), (4.6, 253.4), (4.6, 253.8), (-1.0, 253.8)], [(25.6, 258.1), (26.0, 258.1), (26.0, 261.2), (25.6, 261.2)], [(19.2, 254.6), (19.6, 254.6), (19.6, 257.9), (19.2, 257.9)])]
PAINT += [arrow(3.8, 214, 180), arrow(3.8, 236, 180), arrow(116, 270.1, -90), arrow(80, 270.1, -90), arrow(181, 222, 180), arrow(42, 256.4, -90), arrow(31, 260.4, 90)]



def stop(s, t):
    """STOP for whoever drives out to the apron: s of its middle, t of its foot; letters 0.52 x 1.6 m"""
    w, h, k = .52, 1.6, .13
    m = (h - k) / 2
    letters = ([[(0, 0), (w, 0), (w, m + k), (k, m + k), (k, h - k), (w, h - k), (w, h), (0, h), (0, m), (w - k, m), (w - k, k), (0, k)]],
               [[((w - k) / 2, 0), ((w + k) / 2, 0), ((w + k) / 2, h - k), (w, h - k), (w, h), (0, h), (0, h - k), ((w - k) / 2, h - k)]],
               [[(0, 0), (w, 0), (w, k), (k, k), (k, h - k), (w, h - k), (w, h), (0, h)], [(w - k, k), (w, k), (w, h - k), (w - k, h - k)]],
               [[(0, 0), (k, 0), (k, m), (w, m), (w, m + k), (k, m + k), (k, h - k), (w, h - k), (w, h), (0, h)], [(w - k, m + k), (w, m + k), (w, h - k), (w - k, h - k)]])
    for i, letter in enumerate(letters):
        for p in letter:
            yield "stop", [(s + 1.31 - .7 * i - x, t - y) for x, y in p]


PAINT += [*stop(3.6, 179.1), *stop(183.0, 179.1)] + [("stop line", [(a, 176.0), (b, 176.0), (b, 176.4), (a, 176.4)]) for a, b in ((1.75, 7.0), (180.4, 186.1))]


def island(o, a0=90, a1=270, n=16):
    """round end of the gravel island of the Bo 105, o metres out"""
    return [(59.9 - 2.9 + (4.1 + o) * math.cos(math.radians(a)), 263.9 + 1.35 + (4.1 + o) * math.sin(math.radians(a))) for a in (a0 + (a1 - a0) * i / n for i in range(n + 1))]


# painted lines: bays (runs of parallel lines) and the rest
LINES = [("bays", [(-3.6, 193.2 + 2.55 * i), (1.2, 193.2 + 2.55 * i)]) for i in range(19)] + [("bays", [(1.2, 193.2), (1.2, 239.1)])]
LINES += [("bays", [(6.4, 184.6 + 2.7 * i), (10.9, 182.8 + 2.7 * i)]) for i in range(24)]
LINES += [("bays", [(130.6 + 2.42 * i, 247.8), (130.6 + 2.42 * i, 252.9)]) for i in range(17)] + [("bays", [(172.4, 247.8), (172.4, 252.9)]), ("bays", [(174.9, 247.8), (174.9, 252.9)])]
LINES += [("bays", [(30 + 2.5 * i, 263.9 + .33 * 2.5 * i), (30 + 2.5 * i, 268.4 + .3 * 2.5 * i)]) for i in range(6)]
LINES += [("bays", [(69.5 + 2.5 * i, 262.7), (69.5 + 2.5 * i, 267.4)]) for i in range(37)]
LINES += [("bays", [(92.9 + 2.5577 * i, 273.0), (92.9 + 2.5577 * i, 277.8)]) for i in range(27)]
LINES += [("bays", [(68.9 + 6.05 * i, 258.6), (68.9 + 6.05 * i, 260.7)]) for i in range(16)] + [("bays", [(68.9, 258.6), (159.6, 258.6)])]
LINES += [("hatch", [(123.6, 250.9), (130.4, 250.9), (130.4, 253.1), (123.6, 253.1), (123.6, 250.9)])] + [("hatch", [(123.6 + 1.1 * i, 250.9), (124.7 + 1.1 * i, 253.1)]) for i in range(6)]
LINES += [("island", island(1.9))] + [("island", [p, q]) for p, q in list(zip(island(.35), island(1.9, 98, 278)))[1:-2:2]]
# the lanes run on into the lines the apron has for its road
LINES += [("lane", p) for p in ([(1.2, 193.2), (1.35, 182), (1.66, 174.4)], [(5.3, 188), (5.4, 180.8), (6.2, 178.2), (7.7, 175.9), (8.69, 174.1)], [(180.3, 189), (180.2, 176.6), (179.91, 174.36)], [(186.3, 189), (186.3, 174.6)])]
_centre = [[(-70, 240.6), (-60, 244.6), (-50, 248.3), (-40, 251.4), (-30, 254), (-20, 255.6), (-12, 256.5)], [(27.5, 257.8), (52, 257.4)], [(68, 256.2), (128, 256.2)]]


def dashes(p, on=2.0, off=3.5):
    """dashes along a run of points; the dashed line of the simulator is a double row"""
    at = 0
    for a, b in zip(p, p[1:]):
        size = math.dist(a, b)
        while at + on <= size:
            yield [(a[0] + (b[0] - a[0]) * u / size, a[1] + (b[1] - a[1]) * u / size) for u in (at, at + on)]
            at += on + off
        at = max(at - size, 0)


CENTRE = [d for p in _centre for d in dashes(p)]

# raised pieces of LETO_SAER_Entorno: kind, outline counter-clockwise
LAWNS = [[(11.3, 181), (11.3, 179.4), (26.4, 179.4), (26.4, 185.4), (15.4, 185.4), (15.4, 253.2), (11.3, 253.2)],                       # verge of the west wing
         [(33.1, 179.4), (59.2, 179.4), (59.2, 189.2), (51.2, 189.2), (51.2, 240.1), (58.95, 240.1), (58.95, 253.2), (31.4, 253.2), (31.4, 240.1), (40.8, 240.1), (40.8, 189.2), (33.1, 189.2)],
         [(26.2, 240.1), (28.4, 240.1), (28.4, 253.2), (26.2, 253.2)], [(58.9, 200.2), (65.8, 200.2), (65.8, 227), (58.9, 227)], [(26.2, 200.2), (33.1, 200.2), (33.1, 227), (26.2, 227)]]
PAVING = [[(58.95, 236.1), (65.8, 236.1), (65.8, 253.2), (58.95, 253.2)], [(26.2, 236.1), (33.1, 236.1), (33.1, 240.1), (31.4, 240.1), (31.4, 253.2), (28.4, 253.2), (28.4, 240.1), (26.2, 240.1)]]
SLABS = [[(26.4, 179.4), (33.1, 179.4), (33.1, 192), (26.4, 192)], [(59.2, 179.4), (65.8, 179.4), (65.8, 192), (59.2, 192)], [(66.6, 276.8), (91.4, 276.8), (91.4, 279.5), (66.6, 279.5)]]
BEDS = [[(68.8, 260.95), (160.2, 260.95), (160.2, 262.15), (68.8, 262.15)], [(91.4, 278.3), (161.3, 278.3), (161.3, 279.6), (91.4, 279.6)]]      # planted strips
MEADOW = [(-70, 246.4), (-60, 250.1), (-50, 253.5), (-40, 256.4), (-30, 258.9), (-20, 260.4), (-10, 261.1), (0, 261.4), (10.4, 261.7), (10.4, 264.8), (28.3, 264.8), (28.3, 268.5), (32, 269.7), (44, 272.7), (51, 272.1), (66.3, 272.5), (66.3, 279.6), (161.6, 279.6), (175.1, 275.2), (187.1, 270.6), (200.2, 264.8), (202.6, 258),
          (201.7, 230), (201.7, 219.6), (217, 219.6), (217, 264.4), (205, 268.5), (191, 274.6), (179, 282), (168, 291), (158.5, 302), (152, 312), (140, 314), (118, 312), (100, 309), (84, 306), (70, 301.5), (50, 297.6), (20, 296.2), (-10, 294.6), (-40, 291.6), (-70, 288.6)]
MEADOW_W = [(-70, 234.5), (-60, 238.9), (-50, 242.9), (-40, 246.3), (-30, 248.9), (-20, 250.5), (-10, 252.3), (-5.2, 253.1), (-1.7, 253.1), (-1.7, 239.6), (-2.2, 239.6), (-2.2, 239.6), (-3.9, 239.6), (-3.9, 192.6), (-1.65, 190.9), (-.42, 184), (-.3, 177.6), (-.14, 170), (-.6, 165.6), (-3.4, 164.4), (-7, 162.2), (-12, 162.8), (-17, 161.2), (-23, 164.6), (-29, 167), (-34, 172), (-38, 190), (-36, 208), (-33, 226), (-32, 240), (-44, 240.6), (-58, 235.6), (-70, 230.2)]
MEADOW_E = [(198.4, 219.7), (198.4, 187.3), (199.6, 179.4), (199.62, 172.6), (203, 170.8), (208, 172), (213, 171.4), (216.4, 176), (218, 186), (217, 200), (217, 219.7)]
NO_GRASS = [(-12.6, 167.6, -5.8, 187), (203.2, 201.8, 210, 221.2), (203.8, 186.2, 214, 196.4)]                # bases of the gas and water tanks

# trees: model, s, t, scale
TREES = [("Abeto", 41, 276.4, .98), ("Abeto", 34.8, 275.1, 1.06), ("Abeto", 30.2, 273.3, .9), ("Abeto", 49.0, 243.6, .5), ("Olivo", 54.9, 249.9, .95), ("Olivo", 38, 249.6, 1.5), ("Olivo", 12.9, 243.8, .85), ("Olivo", 34.5, 244.6, .9), ("Almendro", 62.4, 281.5, 1.2), ("Almendro", 50.6, 278.3, 1.1), ("Olivo", 17.5, 268.6, 1.2), ("Olivo", 22.6, 269.8, 1.1)]
TREES += [("Joven", 13.2, t, h) for t, h in ((250.2, 1.0), (237.6, .8), (228, .85), (217.5, 1.25), (203.8, 1.15), (196.7, 1.05), (188, .9), (183.3, 1.1))]
TREES += [("Joven", s, 261.6, h) for s, h in ((71, .95), (76.5, .8), (81, .72), (86.5, .8), (93.5, .74), (97.5, .85), (102, .72), (107, .7), (112, .78), (117, .72), (121, .8), (125, .74), (130, .68), (135.5, .78), (142, .85), (144.5, .74), (149.5, .85), (154, .7), (159, .74))]
TREES += [("Almendro", s, 282.4, h) for s, h in ((70, 1), (76.5, .85), (82.5, .9), (90, 1.05), (97, .8), (102.5, .95), (107, .9), (112.5, 1.1), (121, .95), (125.5, .9), (131, 1.1), (135.5, 1), (145.5, 1.15), (155.5, 1.1), (160.5, 1.15))]
TREES += [("Almendro", s, t, h) for s, t, h in ((124.5, 293, 1), (130, 293.4, 1.1), (135, 292, .7), (125, 299, 1.1), (139.5, 299, 1), (134, 298, .6), (133.5, 304, 1.1), (140, 305.5, 1.3), (149, 303.5, 1.7), (160, 293.6, .6), (161, 287.4, 1.05), (167, 289, 1), (51, 291, 1.7), (-9.5, 235.4, 1.2), (-7.7, 220, 1.1), (-8.4, 211.6, 1.15), (-9.3, 204.7, 1.1), (-8.8, 198.6, .9), (-25, 221, 1.4), (-31, 191, 1.2))]
TREES += [("Joven", -14.5, 250.4, 1.75), ("Joven", -19.2, 248.6, 1.65)]
TREES += [("Mata", s, t, h) for s, t, h in ((14, 267.2, 1.5), (11.6, 268.4, 1.2), (20, 267.4, 1.2), (25.6, 270.2, 1.4), (28, 275.5, 1.3), (38, 279.6, 1.4), (45, 276.2, 1.2), (47, 280.4, 1.5), (55, 276.4, 1), (57.8, 281, 1.3), (8, 270.5, 1.2), (4, 267.6, 1.1), (14, 275, 1.6), (20, 279, 1.7), (25.5, 283, 1.5), (33, 287, 1.7), (30, 281, 1.4), (58, 294, 1.6), (64, 293, 1.8), (72, 296, 1.7), (80, 299, 1.8), (90, 300, 1.8), (99, 303, 1.6), (108, 303, 1.7),
                                               (-6, 243, 1.7), (-9.5, 246.6, 1.5), (-5.6, 247.6, 1.2), (-12, 240, 1.4), (-6, 229.5, 1.1), (-13.4, 214, 1.2), (-6.4, 194, 1.2), (-15, 205, 1.2), (-18.6, 228, 1.3), (172, 284, 1.1), (153, 287, 1), (106, 290, .9), (91, 288, .9), (205, 252, 1.1), (206, 236, 1))]
TREES += [("Olivo", 203.4, 182.6, 1.35), ("Olivo", 208.4, 180.2, 1.2), ("Mata", 201.6, 186.2, 1.5), ("Mata", 201.4, 178.4, 1.3), ("Mata", 206, 176.2, 1.5), ("Mata", 212.4, 178, 1.4), ("Mata", -4, 188.8, 1.1), ("Mata", -14.6, 184, 1.3), ("Mata", -15, 170.6, 1.4), ("Mata", -3.4, 166.6, 1.0)]

# cars: s, t, heading in the frame (degrees from t, clockwise), model
N, E_, S, W = 0, 90, 180, 270
_c = ("Car_EUR_04_White", "Car_EUR_02_Silver", "Car_EUR_03_Black", "Car_EUR_02_Blue", "Car_EUR_04_White", "Car_EUR_01_black", "Car_EUR_03_Red", "Car_EUR_03_Blue", "MiniCar_01_Dark_Blue", "Car_EUR_04_Blue", "Car_EUR_03_Beige", "MiniCar_01_Cream")


def cars():
    r = random.Random(11)
    out = [(-1.2, 194.5 + 2.55 * i, r.choice((E_, E_, W))) for i in (0, 4, 7, 12, 15)]
    out += [(8.7, 185 + 2.7 * i, 112) for i in (0, 4, 9, 14, 18)]
    out += [(131.8 + 2.42 * i, 250.3, r.choice((N, S))) for i in (0, 3, 6, 11)] + [(173.7, 250.3, S)]
    out += [(31.2 + 2.5 * i, 266.5 + .32 * 2.5 * i, N) for i in (1, 4)]
    out += [(70.75 + 2.5 * i, 265.1, r.choice((N, N, S))) for i in (1, 5, 9, 16, 21, 28, 33)]
    out += [(94.2 + 2.5577 * i, 275.4, r.choice((N, N, S))) for i in (0, 4, 11, 15, 22)]
    out += [(71.9 + 6.05 * i, 259.7, E_) for i in (2, 10)] + [(195.2, 261.4, 15)]
    cars_ = [("Microsoft_" + _c[(i * 5 + i // 7) % len(_c)], s + r.uniform(-.1, .1), t + r.uniform(-.15, .15), h + r.uniform(-1.6, 1.6)) for i, (s, t, h) in enumerate(out)]
    return cars_ + [("Microsoft_Van_EUR_Blue", 181.4, 243.5, 2), ("Microsoft_Van_EUR_Blue", 189.5, 264.6, 14)]


def inside(p, o):
    k = False
    for (a, b), (c, d) in zip(o, o[1:] + o[:1]):
        if (b > p[1]) != (d > p[1]) and p[0] < (c - a) * (p[1] - b) / (d - b) + a:
            k = not k
    return k


def tufts():
    """patches of tall grass over the meadow, denser near what is looked at from the yard"""
    r, out = random.Random(5), []
    for m in (MEADOW, MEADOW_W, MEADOW_E):
        s = -46
        while s < 220:
            t = 162
            while t < 312:
                p = (s + r.uniform(-1.6, 1.6), t + r.uniform(-1.6, 1.6))
                near = min(abs(p[1] - 268), abs(p[0] + 6)) < 26
                if inside(p, m) and all(inside((p[0] + a, p[1] + b), m) for a, b in ((2.1, 0), (-2.1, 0), (0, 2.1), (0, -2.1))) and r.random() < (.62 if near else .3) and not any(a < p[0] < c and b < p[1] < d for a, b, c, d in NO_GRASS):
                    out.append(("Hierba", *p, r.uniform(.85, 1.2)))
                t += 4.2
            s += 4.2
    return out


def insert(s):
    for tag in ("Apron", "PaintedLine", "SceneryObject", "ProjectedMesh"):
        s = re.sub(rf'\t*<{tag} displayName="{TAG}(?:(?!</{tag}>).)*</{tag}>\n', "", s, flags=re.S)
    if set(map(int, re.findall(r'groupIndex="(\d+)"', s))) & set(range(FIRST_GROUP, FIRST_GROUP + GROUPS)):
        raise SystemExit("group indices already in use")
    group = FIRST_GROUP
    vertex = lambda p: '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % latlon(*p)
    aprons = lines = objects = ""
    for name, surface, tiling, colour, opacity, falloff, priority, points in GROUND + [(n, CONCRETE, 17, WHITE, 235, 0, 9, p) for n, p in PAINT]:
        aprons += (f'\t\t\t<Apron displayName="{TAG} {name}" parentGroupID="1" groupIndex="{group}" surface="{surface}" drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" '
                   f'priority="{priority}" tiling="{tiling + .01:.6f}" heading="{5.445427 if surface == APRON else math.radians(BEARING):.6f}" falloff="{falloff:.6f}" opacity="{opacity}" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                   '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>\n' % colour + "".join(map(vertex, points)) + "\t\t\t</Apron>\n")
        group += 1
    for kind, name, points in [("EDGE_SERVICE_SOLID", n, p) for n, p in LINES] + [("EDGE_SERVICE_SOLID", "centre", p) for p in CENTRE]:
        lines += f'\t\t\t<PaintedLine displayName="{TAG} {name}" parentGroupID="1" groupIndex="{group}" type="{kind}" outlineType="NO_OUTLINE" trueAngle="NONE">\n' + "".join(map(vertex, points)) + "\t\t\t</PaintedLine>\n"
        group += 1
    assert group <= FIRST_GROUP + GROUPS, group
    r = random.Random(3)
    head = '<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="%.14f" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="%s" altitudeIsAgl="TRUE" snapToGround="%s" snapToNormal="%s">'
    placed = [("LETO_SAER_Entorno", 120, 202, BEARING + 90, "VERY_SPARSE", "FALSE", "FALSE", 1, 0)]
    placed += [("LETO_SAER_" + n, x, y, r.uniform(0, 360), "NORMAL", "TRUE", "TRUE" if n == "Hierba" else "FALSE", z, 1) for n, x, y, z in TREES + tufts()]
    placed += [(n, x, y, BEARING - 90 + h, "NORMAL", "TRUE", "FALSE", 1, 0) for n, x, y, h in cars()]
    for name, x, y, h, density, snap, normal, scale, many in placed:
        what = f'<SimObject containerTitle="{name}" scale="1.000000"/>' if name.startswith("Microsoft") else f'<LibraryObject name="{guid(name)}" scale="{scale:.6f}"/>'
        objects += "\t" + head % (TAG, name, *latlon(x, y), 0, h % 360, density, snap, normal) + "\n" + ("\t\t<UseInstancing/>\n" if many else "") + "\t\t" + what + "\n\t</SceneryObject>\n"
    mesh = (f'\t<ProjectedMesh displayName="{TAG} meadow" groupIndex="{FIRST_GROUP + GROUPS - 1}" priority="0" groundMerging="FALSE">\n\t\t' + head % (TAG, "LETO_SAER_Pradera", *latlon(120, 202), 0, (BEARING + 90) % 360, "VERY_SPARSE", "TRUE", "FALSE")
            + f'\n\t\t\t<LibraryObject name="{guid("LETO_SAER_Pradera")}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for mark, text in (("\t\t</Aprons>", aprons), ("\t\t</PaintedElements>", lines), ('\t<SceneryObject displayName="LETO_QRA"', mesh + objects)):
        assert s.count(mark) == 1, mark
        s = s.replace(mark, text + mark)
    return s, f"{len(GROUND)} aprons, {len(PAINT)} painted shapes, {len(LINES) + len(CENTRE)} lines, {len(TREES)} trees, {len(tufts())} patches of grass, {len(cars())} cars; groups up to {group - 1}"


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
