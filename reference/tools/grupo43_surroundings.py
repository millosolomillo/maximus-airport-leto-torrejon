"""Surroundings of the 43 Grupo in LETO.xml: car parks, streets, kerbs, lawns, earth, fences, trees and parked cars.

In the frame of grupo43_buildings.py (s along the front of the hangar to the north-east, t to the apron). Traced on aerial imagery (Esri and the
2009 orthophoto). The apron, the ways into it, their lines and their STOPs are the author's and stay as they are: this ground starts at their edge
and goes on with their same surface, tiling, heading and colour, below them in priority.
Made up: the fence and its gates, the traffic signs, the number of bays where the picture is not clear, which cars are parked, the kind of trees and the low
street lamps along the streets. The lamp of the east island was located by its shadow. The two high floodlight masts are left out: they come in a separate, more detailed model.
The asphalt is flat apron that follows the ground, so the cars of the simulator stand on it; lawns, pavements and kerbs are the model LETO_43_Entorno,
which was made from these outlines and from the measured height of the ground; the dry grass and the earth are LETO_43_Terreno, projected on the terrain;
fences, lamps and signs are LETO_43_Calle. It can be run again: what it wrote before is replaced.

    python reference/tools/grupo43_surroundings.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

from letoxml import XML_PATH
from grupo43_buildings import BEARING, guid, latlon
from saer_surroundings import ASPHALT, CONCRETE, WHITE, inside

TAG = "43 surroundings"
FIRST_GROUP, GROUPS = 8000, 800
ALONG, ACROSS = 5.526061, 0.813672                      # headings of the two families of ground of the author
APRON_C, YARD_C, STREET_C, REAR_C, OLD_C = (146, 137, 126), (135, 126, 116), (115, 112, 112), (128, 124, 118), (138, 134, 126)


def edge(s):
    """where the apron of the author ends"""
    return 59.15 - .0053 * s


def arc(s, t, r, a0, a1, n=8):
    return [(s + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), t + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def box(s0, s1, t0, t1):
    return [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]


# name, surface, tiling, heading, colour, opacity, falloff, priority, outline
GROUND = [
    ("hangar front", CONCRETE, 17, ALONG, APRON_C, 255, 0, 0, [(-28.4, 13), (31.2, 13), (31.2, 24.9), (19.0, 24.9), (19.0, 23.4), (-18.7, 23.7), (-18.7, 26.1), (-28.4, 26.1)]),
    ("hangar side", CONCRETE, 17, ALONG, OLD_C, 255, 0, 0, box(-35.4, 34.6, -26.4, 13)),
    ("hangar drive", CONCRETE, 17, ALONG, (152, 146, 135), 255, 0, 1, box(-13.0, -8.2, -30.4, -23.4)),
    ("offices", CONCRETE, 17, ALONG, OLD_C, 255, 0, 0, box(40.4, 57.7, -23.9, 22.3)),
    ("path to the apron", CONCRETE, 17, ALONG, (152, 146, 135), 255, 0, 1, [(46.1, 22), (48.9, 22), (48.9, edge(48.9) + .1), (46.1, edge(46.1) + .1)]),
    ("path of the hangar", CONCRETE, 17, ALONG, OLD_C, 255, 0, 0, box(34.4, 40.6, 14.6, 17.2)),
    ("west car park", CONCRETE, 17, ACROSS, YARD_C, 255, 0, 0, [(-76, -3.2), (-41.0, -3.2), (-40.7, 19.2), (-76, 19.4)]),
    ("office street", ASPHALT, 18, ACROSS, STREET_C, 255, 0, 0, [(63.6, 20.5), (64.6, 8), (64.6, -26.4), (63.6, -28.8), (61.2, -30.5), (75.8, -30.5), (73.4, -28.8), (72.4, -26.4), (72.4, 8), (71.6, 20.5)]),
    ("office street corner", ASPHALT, 18, ACROSS, STREET_C, 255, 0, 0, [(59, edge(59)), (63.7, edge(63.7)), (63.7, 54)]),
    ("office street corner", ASPHALT, 18, ACROSS, STREET_C, 255, 0, 0, [(72.2, 54), (72.2, edge(72)), (77, edge(77))]),
    ("street bays", ASPHALT, 18, ACROSS, STREET_C, 255, 0, 0, box(71.4, 77.5, 16.3, 25.1)),
    ("rear street", ASPHALT, 18, ALONG, REAR_C, 255, 0, 1, box(-60, 300, -38.2, -30.4)),
    ("rear street worn end", ASPHALT, 18, ALONG, REAR_C, 150, 3, 0, box(-64, -58, -38.2, -30.4)),
    ("rear street worn end", ASPHALT, 18, ALONG, REAR_C, 150, 3, 0, box(298, 304, -38.2, -30.4)),
    ("rear car park", ASPHALT, 18, ALONG, OLD_C, 255, 0, 0, [(127, 13.7), (127, -3), (131.2, -8), (131.2, -26.4), (130.2, -29), (128, -30.6), (156, -30.6), (191.2, -18), (191.2, 13.6)]),
    ("terminal car park", ASPHALT, 18, ALONG, (112, 109, 109), 255, 0, 1, [(191.0, -6), (240.4, -6), (240.4, -26), (241.4, -28.6), (244.4, -30.6), (229.4, -30.6), (232.4, -28.9), (233.2, -26.8), (233.2, -18), (191.0, -18)]),
    ("garages", ASPHALT, 18, ACROSS, STREET_C, 255, 0, 0, [(244.1, 32.4), (264.7, 32.4), (264.7, 39.4), (261.3, 39.5), (244.1, 39.6)]),
    ("yard of the green roof", CONCRETE, 17, ALONG, (146, 139, 128), 255, 0, 0, box(77.4, 122.2, 13.4, 22.4)),
    ("plot of the green roof", CONCRETE, 17, ALONG, (131, 127, 119), 255, 0, 1, box(91, 127.1, -2.4, 13.5))]
GROUND += [("rear bays", CONCRETE, 17, ALONG, (142, 137, 128), 255, 0, 2, box(a, b, -30.45, -25.7)) for a, b in ((-39.2, -16.5), (12.4, 27.6), (41.4, 56.6), (78.2, 115.9))]
# darker repairs, wheel marks and damp, see-through
GROUND += [("patch", ASPHALT, 18, ALONG, c, o, f, 4, box(*b)) for b, c, o, f in (
    ((125, 153, -34.2, -31.0), (92, 92, 94), 140, .3), ((61.8, 72, -36.8, -31), (100, 100, 101), 110, .3), ((64.9, 72.1, -14, -11.4), (88, 86, 86), 110, .3), ((158, 174, -5.8, 1.2), (112, 110, 104), 90, 1.6), ((133, 149, -24, 4), (120, 116, 108), 60, 2),
    ((-40, -12, -34.6, -33.8), (96, 94, 90), 80, .5), ((-7, 40, -34.6, -33.8), (96, 94, 90), 80, .5), ((80, 126, -36, -35.2), (96, 94, 90), 80, .5), ((156, 300, -34.6, -33.6), (96, 94, 90), 80, .5), ((192, 232, -10.6, -9.0), (92, 90, 89), 90, .6), ((66.0, 66.7, -27, 20), (92, 90, 90), 90, .4), ((70.3, 71.0, -27, 20), (92, 90, 90), 90, .4))]
GROUND += [("oil", ASPHALT, 18, ALONG, (70, 68, 66), 90, .9, 5, box(s - a, s + a, t - .7, t + .7)) for s, t, a in ((-57.0, 11.2, .6), (-61.4, 32, .7), (-45.4, 41, .6), (134, 8.2, .7), (161.6, -15.2, .8), (174.4, -15.4, .6), (201, -14.6, .7), (214.6, -15, .8), (74.4, 21, .7), (248.4, 35.6, .8), (256.8, 35.4, .7))]


def skew(s, t, ds, dt, w=.12):
    """painted line of width w from (s, t) on by (ds, dt)"""
    n = w / 2 / math.hypot(ds, dt)
    return [(s - dt * n, t + ds * n), (s + dt * n, t - ds * n), (s + ds + dt * n, t + dt - ds * n), (s + ds - dt * n, t + dt + ds * n)]


def arrow(s, t, turn):
    c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return "arrow", [(s + x * c - y * q, t + x * q + y * c) for x, y in ((-.08, -1.6), (.08, -1.6), (.08, .2), (.36, .2), (0, 1.6), (-.36, .2), (-.08, .2))]


def stop(s, t, turn=0):
    """STOP: s, t of the middle of its foot, turned from the direction of -t; letters 0.52 x 1.6 m"""
    w, h, k = .52, 1.6, .13
    m = (h - k) / 2
    letters = ([[(0, 0), (w, 0), (w, m + k), (k, m + k), (k, h - k), (w, h - k), (w, h), (0, h), (0, m), (w - k, m), (w - k, k), (0, k)]],
               [[((w - k) / 2, 0), ((w + k) / 2, 0), ((w + k) / 2, h - k), (w, h - k), (w, h), (0, h), (0, h - k), ((w - k) / 2, h - k)]],
               [[(0, 0), (w, 0), (w, k), (k, k), (k, h - k), (w, h - k), (w, h), (0, h)], [(w - k, k), (w, k), (w, h - k), (w - k, h - k)]],
               [[(0, 0), (k, 0), (k, m), (w, m), (w, m + k), (k, m + k), (k, h - k), (w, h - k), (w, h), (0, h)], [(w - k, m + k), (w, m + k), (w, h - k), (w - k, h - k)]])
    c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for i, letter in enumerate(letters):
        for p in letter:
            yield "stop", [(s + a * c - b * q, t + a * q + b * c) for a, b in ((-1.31 + .7 * i + x, y) for x, y in p)]


def bays(first, n, pitch, t, ds, dt):
    return [("bay", skew(first + pitch * i, t, ds, dt)) for i in range(n)]


# west car park: a spine with bays to both sides, and one more row by the lawn
PAINT = [("bay", box(-59.06, -58.94, 5.8, 55.4))] + [("bay", box(a, b, 5.8 + 2.61 * i - .06, 5.8 + 2.61 * i + .06)) for i in range(20) for a, b in ((-64, -59.05), (-58.95, -54))]
PAINT += [("bay", box(-46.2, -41.4, 27.6 + 2.6 * i - .06, 27.6 + 2.6 * i + .06)) for i in range(12)]
# along the rear street, by the offices and in both rear car parks
PAINT += [("bay", box(a + 2.5 * i - .06, a + 2.5 * i + .06, -30.3, -26)) for a, n in ((-39, 10), (12.6, 7), (41.6, 7), (78.4, 16)) for i in range(n)]
PAINT += [("bay", box(72.2, 77.2, 16.7 + 2.65 * i - .06, 16.7 + 2.65 * i + .06)) for i in range(4)]
PAINT += bays(128.2, 9, 2.9, 10.3, 3.2, -4.3) + bays(132.2, 7, 2.9, -4.4, 3.2, -4.2) + bays(132.2, 7, 2.9, -4.2, 3.2, 4.0) + [("bay", box(132.1, 149.8, -4.36, -4.24))]
PAINT += bays(155.4, 14, 2.62, -17.8, 1.8, 4.6) + bays(192.2, 5, 2.72, -17.8, 1.8, 4.6) + bays(210.3, 6, 2.72, -17.8, 1.8, 4.6)
# crossings: the slanted one from the terminal to the median, the raised one of the rear street and the one of the porch of the offices
PAINT += [("crossing", skew(204.0 + .66 * i - .9, -17.4 + 1.05 * i, 2.9, 0, .5)) for i in range(11)]
PAINT += [("crossing", box(203.2 + 1.0 * i, 203.7 + 1.0 * i, -37.9, -30.8)) for i in range(5)] + [("crossing", box(64.9 + 1.0 * i, 65.4 + 1.0 * i, -3.2, .6)) for i in range(8)]
# lines and words
PAINT += [("stop line", box(131.7, 140.2, -27.4, -27.0)), *stop(136, -25.9, 180), ("stop line", box(233.5, 236.7, -27.4, -27.0)), *stop(235.1, -25.9, 180), ("stop line", box(64.9, 68.4, -27.2, -26.8)), *stop(66.7, -25.6, 180)]
PAINT += [("centre", box(68.52, 68.68, -26.8, 30.0)), ("centre", box(140.3, 140.46, -29.8, -12)), ("centre", box(236.8, 236.94, -29.6, -12))]
PAINT += [("edge", box(a, b, -37.95, -37.83)) for a, b in ((-60, -51), (-39, 45), (54, 132), (134, 142), (150, 203), (208, 300))] + [("edge", box(a, b, -30.78, -30.66)) for a, b in ((-60, -39), (-7, 12), (28, 41), (76.5, 78), (157, 203), (245, 300))]
PAINT += [("dash", box(a, a + 2, -34.36, -34.26)) for a in (x * 5.5 - 58 for x in range(65)) if not 200 < a < 210]
PAINT += [("dash", box(a, a + 2, -9.9, -9.78)) for a in (154, 162, 170, 178, 186, 194, 212, 220, 228)]
PAINT += [arrow(138, -14, 180), arrow(144.6, -14, 0), arrow(158, -11.6, -90), arrow(188, -7.8, 90), arrow(226, -11.8, -90), arrow(238.6, -20, 0), arrow(235, -20, 180), arrow(66.7, 2.6, 180), arrow(70.5, 2.6, 0)]
# no parking in front of the garages and by the crossing
YELLOW = [("hatch", p) for p in [box(244.6, 263.6, 38.6, 38.72)] + [skew(246.4 + 4.1 * i + j * 1.1, 33.9, .9, .9, .12) for i in range(4) for j in range(3)] + [skew(206.2 + .9 * i, -17.6, 1.7, 4.4, .12) for i in range(5)]]

# ---- raised pieces of LETO_43_Entorno, up to the edge of the ground of the author. Surface, outline, and strips (from s, to s, surface)
_E3 = [(77.7, 22.6), (122.05, 22.6), (122.15, 29.0), (123.05, 32.8), (125.25, 37.2), (126.05, 40.9), (125.65, 50.4), (125.35, edge(125.4)), (76.6, edge(76.6)), (74.4, 58.0), (72.9, 56.6), (72.3, 54.5), (71.75, 25.3), (77.7, 25.3)]
LAWNS = [("Pradera", [(-40.55, 26.2), (-18.85, 26.2), (-18.68, 58.5), (-18.85, 59.0), (-19.1, 59.2), (-40.5, 59.33)], []),
         ("Cesped", [(19.2, 25), (46.0, 25), (46.0, edge(46)), (20.0, 59.0), (19.6, 58.7), (19.45, 58.3)], []),
         ("Cesped", [(49.0, 24.2), (62.0, 24.2), (63.5, 25.6), (63.35, 54.4), (62.7, 56.5), (61.2, 58.1), (59.2, edge(59)), (49.0, edge(49))], []),
         ("Pradera", _E3, [(92.2, 93.7, "Tierra")]),
         ("Pradera", [(140.4, 21.75), (170.6, 21.35), (201.1, 21.15), (202.45, 24.3), (202.95, 27.5), (203.1, 49.5), (202.2, 53.1), (199.3, 57.95), (146.4, 58.25), (142.75, 56.4), (140.75, 54.8), (139.25, 52.8), (138.2, 50.5), (137.75, 48.1), (137.45, 44.9), (137.35, 28.9), (138.05, 25.6)], [(171.2, 172.6, "Tierra")]),
         ("Cesped", [(217.3, 36.1), (244.0, 36.1), (244.25, 57.8), (219.5, 57.85), (215.75, 55.2), (213.95, 53.1), (212.95, 50.7), (212.85, 49.7), (217.3, 49.7)], []),
         ("Cesped", [(264.9, 27.2), (270.95, 27.2), (271.15, 56.9), (270.55, 57.6), (261.5, 57.65), (261.4, 39.7), (264.9, 39.6)], []),
         ("Pradera", [(233.0, -18.3), (233.0, -26.8), (232.2, -28.8), (229.4, -30.3), (157, -30.3), (153.4, -29.3), (150.6, -26.8), (149.2, -23.8), (149.0, -20.8), (149.9, -19.0), (151.7, -18.2)], [(204.4, 206.9, "Adoquin")]),
         ("Tierra", [(191.0, -5.8), (191.0, 13.3), (175.6, 13.3), (175.6, 8), (176.4, 1), (177.6, -2), (179.8, -4.7), (182.2, -5.8)], []),
         ("Tierra", [(127.3, 10.8), (175.3, 10.8), (175.3, 13.35), (127.3, 13.35)], []),
         ("Tierra", [(240.6, -6.3), (250.4, -6.3), (250.4, -30.2), (244.8, -30.2), (241.8, -28.4), (240.6, -25.8)], [])]
PAVING = [[(191.15, -6.0), (250.4, -6.0), (250.4, -3.4), (195.6, -3.4), (195.6, 10.1), (218.6, 10.1), (218.6, 34.6), (238.3, 34.6), (243.9, 33.5), (243.9, 36.0), (217.2, 36.0), (217.2, 49.6), (212.8, 49.6), (212.4, 47.4), (212.2, 13.35), (191.15, 13.35)],
          [(57.6, -3.9), (64.4, -3.9), (64.4, 2.0), (57.6, 2.0)]]
KERBS = [[(64.45, 2.1), (64.45, 8), (63.5, 20.3), (63.5, 24.4)], [(64.45, -4.0), (64.45, -26.4), (63.5, -28.7), (61.2, -30.35), (56.8, -30.35), (56.8, -25.6), (41.2, -25.6), (41.2, -30.35), (27.8, -30.35), (27.8, -25.6), (12.2, -25.6), (12.2, -30.35), (-8.1, -30.35), (-8.1, -26.5)],
         [(-13.1, -26.5), (-13.1, -30.35), (-16.3, -30.35), (-16.3, -25.6), (-39.4, -25.6), (-39.4, -30.35), (-60, -30.35)],
         [(72.55, 16.2), (72.55, -26.4), (73.5, -28.7), (75.8, -30.35), (78.0, -30.35), (78.0, -25.6), (116.1, -25.6), (116.1, -30.35), (128, -30.35), (130.1, -28.9), (131.05, -26.4), (131.05, -8), (127.3, -3.4)],
         [(250.6, -30.35), (300, -30.35)], [(54, -38.3), (132, -38.3)], [(150, -38.3), (300, -38.3)], [(-39, -38.3), (45, -38.3)]]

# ---- projected on the terrain: dry grass with holes, and bare earth in them
MEADOW = [[(-60, -30.6), (64.9, -30.6), (64.9, 28), (-41, 28), (-41, -3.1), (-60, -3.1)], box(72.2, 131.4, -30.6, 13.6), box(72.0, 77.6, 13.6, 16.6), box(240.2, 271.3, -30.6, 27.4), box(217, 265, 26, 36.4)]
BARE = [[(34.8, -21), (38.6, -23), (39.9, -17), (39.6, -8), (40.1, 2), (39.8, 12.5), (37.2, 14.2), (35.2, 12), (35.6, 3), (34.9, -9)], [(58.2, 4), (61, 2.8), (64.2, 4.4), (63.9, 12), (62.8, 19.6), (60, 21), (58, 17), (58.6, 10)],
        [(58.4, -21), (61.5, -23.4), (64, -19), (63.6, -9), (62.2, -5), (58.6, -6), (59.2, -13)], [(74.6, -3), (81, -4.4), (88, -3.4), (90, 3.6), (89.2, 10.4), (82, 12.4), (76, 11), (74, 5)], [(-56, -10), (-49, -13), (-42, -10.6), (-39, -5.6), (-46, -4.4), (-54, -5)],
        [(-39, 6), (-37.2, -2), (-36, 5), (-36.2, 15), (-32, 20.4), (-34, 24.6), (-39.6, 23), (-40.2, 13)], [(80, -21), (92, -23.2), (106, -22), (118, -23.6), (127, -20), (124, -12), (112, -9.4), (98, -8), (86, -11)],
        [(252, -26), (261, -28), (268.6, -23), (269, -9), (266, 4), (268, 17), (266.4, 25), (265.2, 14), (260, 1), (254, -8)], [(1, -27.2), (9, -28.4), (11, -27.4), (6, -26.7), (0, -26.6)]]

# fences (runs of points, with gates of LETO_43_Calle at their ends), used by the models
FENCES = [[(-40.7, -3.3), (-59.8, -3.3)], [(-40.5, 18.6), (-40.7, -3.3)], [(-31.2, 17.2), (-40.5, 18.6)], [(40.3, 18.2), (36.2, 17.4)], [(32.4, 16.8), (31.4, 16.6)], [(63.5, 15.2), (55.3, 15.2)], [(77.2, 13.0), (73.0, 14.8)], [(127.4, 12.2), (77.2, 13.0)], [(174.9, 12.2), (127.4, 12.2)], [(190.6, 12.4), (174.9, 12.2)], [(270.8, 30.2), (263.7, 30.2)]]

# trees: model, s, t, scale
TREES = [("43_Arbol", s, t, h) for s, t, h in ((36.5, 10.4, .96), (36.6, -9.8, .98), (36.4, -19.4, .9), (-37.2, 13.2, 1.0), (-37.4, .6, 1.05), (-42.4, -9.6, 1.1), (-51.2, -8.2, .95), (-46.6, -18.6, 1.15), (-38.2, -16.4, 1.1), (-56.6, -17.4, 1.05), (-54, -25.6, .9), (-37.6, -23.4, .85),
                                             (79.6, -12.4, 1.1), (77.2, -21.6, .9), (118.4, -14.2, 1.15), (126, -11.6, 1.0), (124.6, -21.4, 1.05), (257.4, -15.6, 1.2), (145.6, 41, .92), (60.6, -24.8, .85))]
TREES += [("SAER_Olivo", s, t, h) for s, t, h in ((29.2, 54.6, 1.35), (28, 41.2, 1.5), (56.8, 33.4, 1.15), (170.2, 45.8, .8), (178, 40.8, .9), (223.6, 44, .55), (186.6, 9.6, 1.2), (184.4, -1.4, 1.0), (61.2, 12.4, 1.25), (91, -18.6, 1.2), (109, -16, 1.35), (247, -12, 1.0), (266.8, 12.6, 1.3))]
TREES += [("SAER_Joven", s, t, h) for s, t, h in ((60.4, 19.0, .95), (62.4, 7.0, .85), (61.4, -8.4, 1.0), (62.2, -16.2, 1.1), (84, 7.6, 1.1), (81.4, 1.2, .9), (180.4, 10.2, 1.15), (188.2, 3.6, 1.0), (245.6, -20.8, .9), (268.2, 45, .8), (268, 34, .75), (231.6, 50.6, .6), (156.2, -20.8, .8), (178.4, -21, .75), (216.2, -21.4, .8), (4.6, -28.4, 1.2), (97, -14.4, 1.1))]
TREES += [("SAER_Mata", s, t, h) for s, t, h in ((36.8, 2.4, 1.4), (39, -4.6, 1.2), (35.8, -14.6, 1.3), (38.8, 5.8, 1.1), (59.6, 5.4, 1.0), (60.2, -6.4, 1.2), (59.2, -12.6, 1.1), (59.4, -19.2, 1.3), (59.4, 17.6, 1.1), (87.2, 11, 1.3), (76, 8.8, 1.2), (74.8, -8, 1.4), (83.6, -19, 1.5), (102, -20.4, 1.6), (114.8, -20.6, 1.5), (121.2, -7.2, 1.4), (-41.2, -14, 1.5), (-48.4, -23, 1.6), (-44, -5.2, 1.2), (-39, 7.4, 1.4), (-36.6, 21.6, 1.3),
                                               (-39.2, 19.8, 1.1), (178, 6.4, 1.2), (188.6, 9.2, 1.3), (187, -3.8, 1.0), (180.6, -3.2, .9), (189.4, -4, .9), (182.8, 5, 1.1), (254, -21, 1.5), (263.4, -20, 1.4), (264.6, -4.6, 1.6), (267.8, 22.6, 1.3), (254.6, -9.4, 1.2), (247.4, -25.4, 1.1), (243.6, -17, 1.0), (243.2, -9.6, .9), (194.6, 24.4, .8), (161.4, 27.2, .7))]
TREES += [("SAER_Mata", 153.8 + 1.72 * i, -27.4 + .25 * math.sin(i * 2.1), .62 + .13 * math.sin(i * 1.3)) for i in range(45) if not 203.2 < 153.8 + 1.72 * i < 208.2]          # hedge of the median

N, E_, S, W = 0, 90, 180, 270
_c = ("Car_EUR_04_White", "Car_EUR_02_Silver", "Car_EUR_03_Black", "Car_EUR_02_Blue", "Car_EUR_04_White", "Car_EUR_01_black", "Car_EUR_03_Red", "Car_EUR_03_Blue", "MiniCar_01_Dark_Blue", "Car_EUR_04_Blue", "Car_EUR_03_Beige", "MiniCar_01_Cream")


def cars():
    r = random.Random(43)
    out = [(-61.6, 7.1 + 2.61 * i, r.choice((E_, E_, W))) for i in (1, 2, 5, 9, 10, 14)] + [(-56.4, 7.1 + 2.61 * i, r.choice((W, W, E_))) for i in (0, 3, 6, 7, 11, 16)] + [(-43.8, 28.9 + 2.6 * i, r.choice((E_, W))) for i in (0, 2, 3, 6, 9)]
    out += [(a + 1.25 + 2.5 * i, -28.1, r.choice((N, N, S))) for a, k in ((-39, (0, 2, 3, 6)), (12.6, (0, 1, 4)), (41.6, (1, 3, 4)), (78.4, (0, 3, 4, 9, 12))) for i in k]
    out += [(74.7, 18.0 + 2.65 * i, r.choice((E_, W))) for i in (0, 2)]
    out += [(131.25 + 2.9 * i, 8.1, 323) for i in (1, 4, 6)] + [(135.25 + 2.9 * i, -6.4, 323) for i in (1, 3)] + [(135.25 + 2.9 * i, -2.2, r.choice((38, 218))) for i in (0, 1, 4)]
    out += [(157.6 + 2.62 * i, -15.6, r.choice((21, 21, 201))) for i in (1, 2, 5, 8, 11)] + [(194.45 + 2.72 * i, -15.6, 21) for i in (0, 1, 3)] + [(212.55 + 2.72 * i, -15.6, r.choice((21, 201))) for i in (0, 1, 3)]
    cars_ = [("Microsoft_" + _c[(i * 5 + i // 7) % len(_c)], s + r.uniform(-.1, .1), t + r.uniform(-.15, .15), h + r.uniform(-1.6, 1.6)) for i, (s, t, h) in enumerate(out)]
    return cars_ + [("Microsoft_Van_EUR_Blue", 205.6, 17.6, 92), ("Microsoft_Van_EUR_Blue", 25.8, 21.4, 88)]


def tufts():
    """tall grass on the earth and the dry grass, never on asphalt, under a building or on a path"""
    r, out = random.Random(6), []
    solid = [box(195, 257.5, -6, 27), box(218, 264, 26, 35), box(121.9, 131.5, 13.5, 23), box(-42, -40, -4, 28)] + [g[-1] for g in GROUND if g[0] not in ("patch", "oil")] + [p for p in PAVING]
    zones = [(m, .55) for m in MEADOW] + [(o, .34 if m == "Pradera" else .5) for m, o, _ in LAWNS if m != "Cesped"]
    for z, much in zones:
        s0, s1, t0, t1 = min(p[0] for p in z), max(p[0] for p in z), min(p[1] for p in z), max(p[1] for p in z)
        s = s0 + 2.3
        while s < s1:
            t = t0 + 2.3
            while t < t1:
                p = (s + r.uniform(-1.4, 1.4), t + r.uniform(-1.4, 1.4))
                ring = [(p[0] + a, p[1] + b) for a, b in ((0, 0), (2.1, 0), (-2.1, 0), (0, 2.1), (0, -2.1), (1.5, 1.5), (-1.5, 1.5), (1.5, -1.5), (-1.5, -1.5))]
                if r.random() < much and all(inside(q, z) for q in ring) and not any(inside(q, o) for q in ring for o in solid) and not any(abs(p[0] - a) < 3 for a in (93, 171.9, 205.6) if t > 20 or t < -17):
                    out.append(("SAER_Hierba", *p, r.uniform(.6, 1.0)))
                t += 4.4
            s += 4.4
    return out


def insert(s):
    for tag in ("Apron", "PaintedLine", "SceneryObject", "ProjectedMesh"):
        s = re.sub(rf'\t*<{tag} displayName="{TAG}(?:(?!</{tag}>).)*</{tag}>\n', "", s, flags=re.S)
    if set(map(int, re.findall(r'groupIndex="(\d+)"', s))) & set(range(FIRST_GROUP, FIRST_GROUP + GROUPS)):
        raise SystemExit("group indices already in use")
    group = FIRST_GROUP
    vertex = lambda p: '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>\n' % latlon(*p)
    aprons = objects = ""
    paint = [(n, CONCRETE, 17, ALONG, c, 225, 0, 9, p) for c, l in ((WHITE, PAINT), ((214, 170, 60), YELLOW)) for n, p in l]
    for name, surface, tiling, heading, colour, opacity, falloff, priority, points in GROUND + paint:
        aprons += (f'\t\t\t<Apron displayName="{TAG} {name}" parentGroupID="1" groupIndex="{group}" surface="{surface}" drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" '
                   f'priority="{priority}" tiling="{tiling + .01:.6f}" heading="{heading:.6f}" falloff="{falloff:.6f}" opacity="{opacity}" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">\n'
                   '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>\n' % colour + "".join(map(vertex, points)) + "\t\t\t</Apron>\n")
        group += 1
    assert group < FIRST_GROUP + GROUPS, group
    r = random.Random(4)
    head = '<SceneryObject displayName="%s %s" lat="%.14f" lon="%.14f" alt="%.14f" pitch="0.000000" bank="0.000000" heading="%.6f" imageComplexity="%s" altitudeIsAgl="TRUE" snapToGround="%s" snapToNormal="%s">'
    placed = [("LETO_43_" + n, 100, 0, BEARING + 90, "VERY_SPARSE", "FALSE", "FALSE", 1, 0) for n in ("Entorno", "Calle")]
    placed += [("LETO_" + n, x, y, r.uniform(0, 360), "NORMAL", "TRUE", "TRUE" if n == "SAER_Hierba" else "FALSE", z, 1) for n, x, y, z in TREES + tufts()]
    placed += [(n, x, y, BEARING - 90 + h, "NORMAL", "TRUE", "FALSE", 1, 0) for n, x, y, h in cars()]
    for name, x, y, h, density, snap, normal, scale, many in placed:
        what = f'<SimObject containerTitle="{name}" scale="1.000000"/>' if name.startswith("Microsoft") else f'<LibraryObject name="{guid(name)}" scale="{scale:.6f}"/>'
        objects += "\t" + head % (TAG, name, *latlon(x, y), 0, h % 360, density, snap, normal) + "\n" + ("\t\t<UseInstancing/>\n" if many else "") + "\t\t" + what + "\n\t</SceneryObject>\n"
    mesh = (f'\t<ProjectedMesh displayName="{TAG} terrain" groupIndex="{FIRST_GROUP + GROUPS - 1}" priority="0" groundMerging="FALSE">\n\t\t' + head % (TAG, "LETO_43_Terreno", *latlon(100, 0), 0, (BEARING + 90) % 360, "VERY_SPARSE", "TRUE", "FALSE")
            + f'\n\t\t\t<LibraryObject name="{guid("LETO_43_Terreno")}" scale="1.000000"/>\n\t\t</SceneryObject>\n\t</ProjectedMesh>\n')
    for mark, text in (("\t\t</Aprons>", aprons), ('\t<SceneryObject displayName="LETO_QRA"', mesh + objects)):
        assert s.count(mark) == 1, mark
        s = s.replace(mark, text + mark)
    return s, f"{len(GROUND)} aprons, {len(paint)} painted shapes, {len(TREES)} trees, {len(tufts())} patches of grass, {len(cars())} cars; groups up to {group - 1}"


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
