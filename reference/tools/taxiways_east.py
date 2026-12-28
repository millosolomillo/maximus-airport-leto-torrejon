"""Give the taxiways of the north-east their present look in LETO.xml: C5 with the platform of its two hangars and the pale slabs behind them,
C61, C62, C7, C63 and the platform of the hangar at the end of C7.

The outlines are those of the aprons already in the file, that stay below. The rest was read by eye on recent aerial imagery at its highest zoom;
the finest streaks and scuffs are filling, at random. The holding bay of runway 22 is not touched.
Few aprons: marks that look the same are one shape, joined by lines 6 mm wide. The grain goes along each taxiway.
It can be run again: what it wrote before is replaced. Run it after main_apron.py and taxiways_c2_c4.py, whose ground it goes around.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). A Way has its own u along and v across.

    python reference/tools/taxiways_east.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from c6 import outline
from letoxml import XML_PATH
from main_apron import whole
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert
from taxiways_c2_c4 import LIGHT, SHADE, TAR, curve, streaks

TAG, FIRST_GROUP = "TWY east", 11001
BASE, OVER, BAND, PALE, STREAK, MARK, LINE = 1, 2, 3, 4, 5, 6, 8
CONCRETE, OLD, NEW, CREAM = (134, 126, 118), (133, 126, 117), (156, 156, 151), (147, 139, 129)
BROWN, WEATHERED = (92, 80, 60), (137, 126, 111)


class Way:
    """A direction, in degrees from that of the runway towards the north-west, and the point where its u and v start."""

    def __init__(self, a, x, turn):
        self.a, self.x, self.turn, self.c, self.s = a, x, turn, math.cos(math.radians(turn)), math.sin(math.radians(turn))
        self.bearing = (HEADING - turn) % 360

    def put(self, u, v):
        return self.a + u * self.c - v * self.s, self.x + u * self.s + v * self.c

    def shape(self, g):
        return affine_transform(g, [self.c, -self.s, self.s, self.c, self.a, self.x])

    def line(self, points, wide):
        return self.shape(LineString(points).buffer(wide / 2, cap_style="flat"))

    def box(self, u0, v0, u1, v1):
        return self.shape(box(u0, v0, u1, v1))

    def streaks(self, places, u0, u1, rnd, fine=()):
        return streaks(places, u0, u1, rnd, self.put, fine).simplify(.03)


C62, C61, C5, C7, C63, SLABS = Way(0, 0, 0), Way(580, -258, 45), Way(640, -183, -45.6), Way(1450, -95, -46), Way(1622, -163, 9), Way(690, -503, 45)

# the slabs of C5: where their joints are and the tone of each, from the north-west side down (d dark, c darker, k paler, l pale)
WEST = [round(-127.1 + 6.05 * k, 2) for k in range(20)], [15.5, 11.6, 8, 4.2, .8, -2.2, -6]
WEST_TONES = ["kk-kkkkk--kk-k----k", "k--kkkkkk-kk-lkkk--", "kk--------k--k--c--", "------------c---dd-", "--c--c-c-ddcckccddd", "-cccddddddddd-ddddd"]
# the crossing with C61 and C62
MIDDLE = [-12.15, -6.1, 0, 6, 12, 18.1, 24.2, 30.3, 36.4, 42.4, 48.4, 52.1], WEST[1]
MIDDLE_TONES = ["----kkkk---", "-c-c-------", "cccd-------", "c-dcc------", "dc--kk---kk", "dd--kk-----"]
EAST = [52.1, 58.2, 64.3, 70.4, 76.5, 82.6, 88.7, 94.7, 100.8, 107, 113.2, 119.2, 125.2, 131.3, 137.3], WEST[1]
EAST_TONES = ["lkkkkkllkkccck", "k-k---k--ccddc", "k-------ccdddc", "k------cdddddd", "kklk-k---ddcdk", "---kdcddddddd-"]
FRONT = [137.3, 143.3, 149.3, 155.2, 161.2, 167.2, 173.2, 179.2, 185.2, 191.2, 197.3, 203.2, 208.9], [41, 33.7, 26, 18.3, 10.6, 3.8, -4.5, -11.9, -19.1, -26.5]
FRONT_TONES = ["...dd.lllllk", "...d-kkk-lkk", "d--kc-kc--k-", "cddddc----kk", "ddddddd-----", "ddddd---l-kk", ".dddddc-----", "....dlc-lkkk", ".......kllll"]
# and those behind the hangars, in SLABS; one stretch is paler
BEHIND = [round(191.3 - 6.02 * k, 2) for k in range(1, 31)] + [round(203.3 + 6.1 * k, 2) for k in range(1, 5)]
ROWS = [round(-1.5 + 3.77 * k, 2) for k in range(-3, 6)]
STAINS = [((-88.5, -6.4, -81, -3.6), 1), ((-76.5, -6.2, -69.5, -3.4), .9), ((-99.5, -4.5, -96, -.5), .9), ((-81.5, .2, -78.5, 1.6), .9), ((-74, 7.6, -71, 8.6), 1), ((-41, -5, -37.5, .5), .8), ((-24, -4, -17, -1), .8), ((120, -5, 131, -1.5), 1)]
# the lines of the platform of C7, south-west half: the way to the hangar and the dotted one, which leaves it, goes round and comes back to it, one dot
# every 1.25 m; old paint, brown by now. In the imagery the dotted ones are lost here and there, but the two halves are the same: each fills the gaps of the other
C7_WAY = [(1582.2, -220.1), (1583.8, -223), (1585.5, -229), (1586.4, -235), (1586.7, -240), (1587.7, -244.4), (1590, -248.4), (1594, -252.8), (1600, -258.6), (1605, -263.6)]
C7_DOTS = [(1582.2, -220.1), (1581.7, -223), (1581.3, -226), (1580.8, -230.2), (1578.2, -235.9), (1575.1, -240.1), (1572.2, -244.2), (1571, -247.8), (1570.3, -251.5), (1570.6, -255.4), (1571.5, -259),
           (1573.4, -262.6), (1576.5, -266), (1580.5, -268.4), (1584.6, -268.9), (1588.3, -267.9), (1591.3, -266), (1593.4, -263.2), (1594.6, -259.8), (1594.6, -256.5), (1593.6, -253.6), (1592, -250.7)]
C7_AXIS = 1362.3                                                     # a + x on the axis between them

# where wheels have turned on the platform of C5, in its u and v
C5_WHEELS = [[(162, 16), (164.5, 13), (166.2, 10), (166.8, 7), (166.5, 4), (165.2, 1.5)], [(160.7, 14.2), (163, 12), (164.2, 9), (164.5, 6.5), (163.5, 3), (160.2, -1)],
             [(168, 13), (169.2, 9), (169, 5.5), (167.5, 1), (164.5, -2.7)], [(176, 12), (174.5, 9), (172.5, 7), (170.5, 5.7)], [(150.7, 9), (150.4, 7.4), (148.5, 5.2)], [(140.5, 5.5), (140.2, 2), (139, -1)]]
C62_DARK = [(-183.5, .35), (-187.4, .5), (-190, .4), (-179, .5), (-166, .4), (-203.8, .4)]
C62_LIGHT = [(-184.6, .7), (-181, .9), (-199, 1), (-202.4, .7), (-168.5, .8)]
C61_DARK = [(-5.5, .4), (6.1, .55), (-2.7, 1.3), (22.3, .6), (.6, .5), (-19, .5)]
C61_LIGHT = [(7.3, 1), (-4.5, .5), (13.8, .8), (-10, .9), (20.8, .6)]
C7_DARK = [(9.3, .8), (7.9, .5), (5.6, .5), (1.2, .7), (-.5, .5), (-4.5, .6), (12.4, .5), (-2.4, .4)]
C7_LIGHT = [(3.4, 1.2), (14, .7), (-.1, .6), (-3.2, .8), (10.6, .6)]


def apart(shapes, gap=.04):
    """Each one is cut where it meets those before it: two that cross would close a hole."""
    done = Polygon()
    for g in shapes:
        done = done.union(g.difference(done.buffer(gap)))
    return done


def stains(places):
    """Dark ground in tatters: short strokes across and along the taxiway, thicker towards the middle; places in its own u and v."""
    rnd, out = random.Random(5), []
    for (u0, v0, u1, v1), much in places:
        middle, half = ((u0 + u1) / 2, (v0 + v1) / 2), ((u1 - u0) / 2, (v1 - v0) / 2)
        for _ in range(int(9 + 3.2 * half[0] * half[1] * much)):
            u, v = (m + rnd.gauss(0, .42) * h for m, h in zip(middle, half))
            long, wide = rnd.uniform(.5, 1.7), rnd.uniform(.12, .34)
            du, dv = (wide, long) if rnd.random() < .6 else (long, wide)
            out.append(Polygon([(u + a * du / 2 * rnd.uniform(.5, 1.2), v + b * dv / 2 * rnd.uniform(.6, 1.2)) for a, b in ((-1, -.7), (-.2, -1), (1, -.6), (.8, .5), (.1, 1), (-.9, .8))]).buffer(0))
    ground = unary_union(out).buffer(.07, 2).buffer(-.07, 2).simplify(.02)
    return apart([Polygon(g.exterior) for g in getattr(ground, "geoms", [ground]) if g.area > .12])


def overgrown(points, wide, rnd):
    """The edge the grass is eating: a dark line of uneven width that breaks here and there."""
    way, out, at = LineString(points), [], 0
    while at < way.length - .5:
        end = min(way.length, at + rnd.uniform(3, 17))
        steps = max(3, int((end - at) / .8))
        side = []
        for k in range(steps + 1):
            q = way.interpolate(at + (end - at) * k / steps)
            half = wide * rnd.uniform(.16, .62) * min(1, .15 + min(k, steps - k) * .6)
            side.append((q.x, q.y + rnd.uniform(-.07, .07), half))
        out.append(Polygon([(u, v + h) for u, v, h in side] + [(u, v - h) for u, v, h in reversed(side)]).buffer(0))
        at = end + rnd.choice((.15, .3, .5, 1.6))
    return out


def slabs_of(way, joints, tones, wanted):
    """The slabs that have one of these tones."""
    us, vs = joints
    return [way.box(us[k] + .02, vs[n + 1] + .02, us[k + 1] - .02, vs[n] - .02) for n, row in enumerate(tones) for k, tone in enumerate(row) if tone in wanted]


def tyre(rnd, path, wide=.42, strands=16, cover=.95):
    """The mark of a tyre along the path: thin broken threads, fewer towards its ends. Where it goes is read; the threads are at random."""
    way = LineString(path)
    out = []
    for _ in range(strands):
        off, s = rnd.gauss(0, wide / 3.5), rnd.uniform(0, 1.5)
        while s < way.length - .5:
            long = min(rnd.uniform(.8, 3.6), way.length - s)
            fade = min(1, .2 + min(s, way.length - s - long) / 3)
            if rnd.random() < cover * fade:
                n, w, left, right = max(3, round(long / .6)), rnd.uniform(.03, .1), [], []
                for k in range(n + 1):
                    a, b = way.interpolate(s + long * k / n - .05), way.interpolate(s + long * k / n + .05)
                    size = math.dist(a.coords[0], b.coords[0]) or 1
                    ux, uy, half = (b.x - a.x) / size, (b.y - a.y) / size, w / 2 * math.sin(math.pi * k / n)
                    left.append(((a.x + b.x) / 2 - uy * (off + half), (a.y + b.y) / 2 + ux * (off + half)))
                    right.append(((a.x + b.x) / 2 - uy * (off - half), (a.y + b.y) / 2 + ux * (off - half)))
                out.append(Polygon(left + right[-2:0:-1]).buffer(0))
            s += long + rnd.uniform(.1, .9)
    return out


def threads(shapes, area):
    """All of them as one shape: each is joined to the nearest one already in by a line 6 mm wide that crosses no other, so nothing is closed."""
    parts = [g for q in shapes for g in getattr(q.intersection(area), "geoms", [q.intersection(area)]) if g.area > .002]
    kept = []
    for g in parts:                                                         # two threads that touch would do as one: the second is left out
        if all(g.distance(k) > .012 for k in kept[-400:]):
            kept.append(g)
    done, left = [kept[0]], kept[1:]
    near = [(kept[0].distance(g), 0) for g in left]
    out = [kept[0]]
    while left:
        k = min(range(len(left)), key=lambda i: near[i][0])
        g = left.pop(k)
        a, b = nearest_points(done[near.pop(k)[1]], g)
        size = max(a.distance(b), 1e-6)
        ux, uy = (b.x - a.x) / size * .006, (b.y - a.y) / size * .006
        out += [LineString([(a.x - ux, a.y - uy), (b.x + ux, b.y + uy)]).buffer(.003, cap_style="flat"), g]
        done.append(g)
        near = [min(n, (g.distance(h), len(done) - 1)) for n, h in zip(near, left)]
    shape = unary_union(out)
    assert shape.geom_type == "Polygon" and not [r for r in shape.interiors if Polygon(r).area > .02], shape.geom_type
    return list(Polygon(shape.exterior).exterior.coords)[:-1]


def scuffs(rnd, count, middle, spread, size):
    """Paths of wheels that turn, at random."""
    out = []
    for _ in range(count):
        r, d = rnd.uniform(*size), rnd.randrange(0, 300)
        c = middle[0] + rnd.uniform(-spread, spread), middle[1] + rnd.uniform(-spread, spread)
        out.append([(c[0] + r * math.cos(math.radians(t)), c[1] + r * math.sin(math.radians(t))) for t in range(d, d + rnd.randrange(20, 60, 10) + 1, 5)])
    return out


def both(points):
    """The line and the one of the other half."""
    return points, [(C7_AXIS - x, C7_AXIS - a) for a, x in points]


def aprons(s):
    """By direction of the grain: the aprons."""
    rnd = random.Random(62)
    area = lambda *groups: unary_union([Polygon(outline(s, g)).buffer(0) for g in groups])
    solid = lambda g: one(max(getattr(g.buffer(0), "geoms", [g.buffer(0)]), key=lambda p: p.area))
    mine = unary_union([Polygon(outline(s, int(g))).buffer(0) for g in re.findall(r'<Apron displayName="(?:Main apron|TWY C2-C4 C4 concrete)[^"]*" parentGroupID="1" groupIndex="(\d+)"', s)])

    c5 = area(17, 3112).union(area(19).intersection(SLABS.box(100, 18.6, 300, 90))).buffer(.05, join_style="mitre").difference(mine).buffer(0)
    c5 = max(getattr(c5, "geoms", [c5]), key=lambda p: p.area)
    slabs = area(19).intersection(SLABS.box(4.3, -40, 300, 18.6))
    c5 = c5.difference(slabs)
    strip = area(19).intersection(SLABS.box(191.3, -40, 203.3, 18.6))
    foot = area(19, 1089).difference(slabs).difference(c5).difference(mine).buffer(-.05, join_style="mitre").buffer(.05, join_style="mitre")
    c61 = area(4).difference(mine).difference(c5).buffer(0)
    c61 = max(getattr(c61, "geoms", [c61]), key=lambda p: p.area)
    side = area(3110, 4).difference(mine).difference(c61.buffer(.002)).difference(c5).buffer(-.02).buffer(.02)
    c7 = area(3131)
    c62 = area(1557, 3115, 3116).difference(c7).difference(c5)
    c63 = area(3130).difference(c7)
    c7_new, c63_new, platform = area(1559), area(1558), area(3128)

    # C62 and C61
    lane = unary_union([box(700, -176.8, 1486, -172.9), box(716, -193.9, 1486, -191.6)])
    straight = [("C62 concrete", look(STONE, CONCRETE, BASE), solid(c62)),
                ("C62 darker sides", look(DARK, SHADE, BAND, 17), whole(lane.intersection(c62), .05)),
                ("C62 light streaks", look(STONE, LIGHT, PALE, 34), whole(C62.streaks(C62_LIGHT, 690, 1496, rnd, (8, -204, -163)).intersection(c62), .05)),
                ("C62 dark streaks", look(DARK, SHADE, STREAK, 38), whole(C62.streaks(C62_DARK, 672, 1500, rnd, (14, -194, -173)).intersection(c62), .05))]
    diagonal = [("C61 concrete", look(STONE, CONCRETE, BASE), solid(c61)),
                ("C61 side of the apron", look(STONE, (126, 117, 107), BASE), one([p for p in getattr(side, "geoms", [side]) if p.area > .5])),
                ("C61 light streaks", look(STONE, LIGHT, PALE, 34), whole(C61.streaks(C61_LIGHT, -62, 88, rnd, (6, -26, 18)).intersection(c61), .05)),
                ("C61 dark streaks", look(DARK, SHADE, STREAK, 42), whole(C61.streaks(C61_DARK, -84, 88, rnd, (12, -15, 20)).intersection(c61), .05)),
                ("C61 stain", look(DARK, SHADE, MARK, 70), one(C61.shape(LineString([(-36.5, 13), (-34.6, 11), (-33, 9), (-32.2, 7.7)]).buffer(.5)).intersection(c61)))]
    # the slabs behind the hangars of C5
    joints = [[(4, v), (232, v)] for v in ROWS[1:]] + [[(u, -13.5), (u, 19)] for u in BEHIND]
    old = [[(u, -13.5), (u, 19)] for u in (BEHIND[6], BEHIND[8])] + [[(156, ROWS[-1]), (191, ROWS[-1])]]             # the ones that show most
    # the old strip: two rows of slabs with a pale band between them, a dark line on each side of the band, and patches and manholes
    sides = [([(196.9, -12.7), (196.9, 17.2)], .16), ([(198.78, -12.7), (198.78, 17.2)], .16)]
    sides += [([(191.4, v), (196.82, v)], w) for v, w in ((13, .26), (9.45, .16), (5.7, .08), (1.85, .3), (-5.87, .18), (-9.6, .1))] + [([(198.86, v), (203.2, v)], w) for v, w in ((13, .1), (9.45, .1), (5.7, .08), (1.85, .16), (-5.87, .18), (-9.6, .08))]
    band = [SLABS.box(*b) for b in ((197.15, 1.2, 198.5, 17.2), (197.15, -12.7, 198.5, -2.6), (191.8, 2.7, 196.6, 4), (194.3, 13.15, 196.8, 13.6), (195, -11.1, 196.7, -10.3), (194.4, -3.9, 195.1, -2.8))]
    holes = [SLABS.shape(Point(u, v).buffer(w, 4)) for u, v, w in ((197.8, 5.05, .3), (194.2, 15.85, .32), (195.7, 17.1, .22), (201.35, 17, .38))]
    diagonal += [("C5 slabs", look(STONE, NEW, OVER), solid(slabs.difference(strip.buffer(-.01)).union(strip))),
                 ("C5 slabs old strip", look(STONE, (136, 128, 118), BAND), solid(strip)),
                 ("C5 slabs foot", look(STONE, (131, 122, 112), BASE), solid(foot)),
                 ("C5 slabs paler", look(STONE, (170, 170, 168), BAND, 90), whole(SLABS.box(BEHIND[21], ROWS[0], BEHIND[16], ROWS[5]).intersection(slabs), .05)),
                 ("C5 slabs joints", look(DARK, SHADE, MARK, 72), whole(apart([SLABS.line(q, .1) for q in joints]).intersection(slabs.difference(strip)), .01)),
                 ("C5 slabs dark joints", look(DARK, SHADE, MARK + 1, 85), whole(apart([SLABS.line(q, .15) for q in old] + holes).intersection(slabs), .01)),
                 ("C5 slabs strip joints", look(DARK, SHADE, MARK + 1, 64), whole(apart([SLABS.line(q, w) for q, w in sides]).intersection(strip), .01)),
                 ("C5 slabs strip band", look(STONE, LIGHT, PALE, 48), whole(unary_union(band).intersection(strip), .05))]
    # C5
    eaten = random.Random(7)
    black = apart([C5.shape(g) for q, w in (([(-119, -7.1), (-88, -6.9), (-50, -7.2)], .55), ([(-34, -6.6), (-10, -6)], .55), ([(-8, -5.6), (3, -5.6)], .25), ([(43, -5.4), (90, -5.2), (117, -4.7), (133, -6.4), (146, -8.6)], .5),
                                              ([(-151, 15.3), (-124, 15.4)], .3), ([(-116, 15.5), (-72, 16.1)], .3), ([(-59, 16.9), (-12, 17)], .3)) for g in overgrown(q, w, eaten)])
    ground = (C5, WEST, WEST_TONES), (C5, MIDDLE, MIDDLE_TONES), (C5, EAST, EAST_TONES), (C5, FRONT, FRONT_TONES)
    tone = lambda wanted: unary_union([g for q in ground for g in slabs_of(*q, wanted)])
    along = [[(us[0], v), (us[-1] - .1, v)] for _, (us, vs), _ in ground for v in vs[1:-1]]
    crossing = [[(u, vs[-1]), (u, vs[0])] for _, (us, vs), _ in ground for u in us]
    light = [C5.box(209.1, -30, 216.5, 45), C5.box(133, -3.5, 136.6, 4), C5.box(-137.6, 9, -134.5, 13), C5.box(167.2, -19.1, 173.2, -11.9)]
    across = [("C5 concrete", look(STONE, OLD, OVER), solid(c5)),
              ("C5 darker slabs", look(DARK, SHADE, BAND, 11), whole(tone("cd").intersection(c5), .5)),
              ("C5 dark slabs", look(DARK, SHADE, BAND + 1, 9), whole(tone("d").intersection(c5), .5)),
              ("C5 paler slabs", look(STONE, LIGHT, BAND, 21), whole(tone("kl").intersection(c5), .5)),
              ("C5 pale slabs", look(STONE, LIGHT, BAND + 1, 30), whole(tone("l").intersection(c5).difference(unary_union([tone("d"), *light]).buffer(.02)), .5)),
              ("C5 pale strip and patches", look(STONE, LIGHT, BAND + 1, 78), whole(unary_union(light).intersection(c5).difference(tone("d").buffer(.02)), .5)),
              *[("C5 wheel marks", look(STONE, LIGHT, STREAK, 92), threads([g for q in part for g in tyre(rnd, [C5.put(*p) for p in curve(q)])], c5)) for part in (C5_WHEELS[:2], C5_WHEELS[2:])],
              ("C5 stains", look(DARK, (66, 58, 62), MARK, 40), whole(C5.shape(stains(STAINS)).intersection(c5), .1)),
              ("C5 dirt of the joints", look(DARK, SHADE, STREAK + 1, 20), whole(apart([C5.line(q, .6) for q in along]).intersection(c5), .05)),
              ("C5 joints", look(DARK, SHADE, MARK + 1, 78), whole(apart([C5.line(q, .14) for q in along if q[0][0] == FRONT[0][0]]).intersection(c5), .01)),
              ("C5 joints of the taxiway", look(DARK, SHADE, MARK + 1, 60), whole(apart([C5.line(q, .12) for q in along if q[0][0] != FRONT[0][0]]).intersection(c5), .01)),
              ("C5 cross joints", look(DARK, SHADE, MARK + 1, 72), whole(apart([C5.line(q, .11) for q in along + crossing]).difference(unary_union([C5.line(q, .3) for q in along])).intersection(c5), .01)),
              ("C5 overgrown edge", look(DARK, (52, 46, 36), LINE, 150), whole(black.intersection(c5), .05))]
    # C7 and the platform of its hangar
    # the edge lines of C62 and C63 end in yellow and go on, worn, to the platform and around it
    edges = [([(1575.6, -187.6), (1575.4, -190.2), (1575.7, -193.2), (1576.6, -196.4), (1578.2, -199.4), (1580.4, -202), (1583, -204.1), (1586.2, -205.5), (1590, -205.8), (1595, -205.1), (1600, -204.2), (1615.5, -201)], .4),
             ([(1539.8, -195.8), (1549, -204.3), (1558.3, -213), (1563.4, -217.6), (1566.6, -221.2), (1567.4, -225), (1566.6, -232), (1565.4, -240), (1563, -257)], .4)]
    dirt = [([(1620.6, -199.5), (1646, -225)], 1.1), ([(1567, -262), (1585, -281)], .9)]
    ways = [LineString(curve(q)) for q in both(C7_DOTS)]
    dots = [Point(way.interpolate(1.25 * k)).buffer(.25, 3) for way in ways for k in range(1, int(way.length / 1.25))]
    fringe = platform.difference(platform.buffer(-3.2)).difference(box(1590, -300, 1660, -232)).intersection(box(1500, -300, 1700, -100))
    across += [("C7 concrete", look(STONE, CONCRETE, BASE), solid(c7)),
               ("C7 pale concrete", look(STONE, (141, 133, 121), OVER), solid(c7_new)),
               ("C7 light streaks", look(STONE, (186, 175, 155), PALE, 46), whole(C7.streaks(C7_LIGHT, -84, 63, rnd, (12, -6, 14)).intersection(c7_new), .05)),
               ("C7 dark streaks", look(DARK, SHADE, STREAK, 46), whole(C7.streaks(C7_DARK, -80, 140, rnd, (22, -5.5, 14)).intersection(c7).difference(platform), .05)),
               ("C7 platform", look(STONE, CREAM, OVER), solid(platform)),
               ("C7 platform fringe", look(STONE, WEATHERED, BAND, 110), whole(fringe.difference(box(1583.9, -198, 1584, -190)), .05)),
               *[("C7 platform wheel marks", look(STONE, (188, 178, 160), PALE, 72), threads([g for q in scuffs(rnd, 22, middle, spread, size) for g in tyre(rnd, q, .3, 6, .75)], platform))
                 for middle, spread, size in [((1612, -222), 14, (6, 24))] * 2 + [((1592, -248), 16, (6, 26))] * 2],
               ("C7 old paint", look(DARK, BROWN, LINE, 88), whole(apart([LineString(curve(q)).buffer(.16, cap_style="flat") for q in both(C7_WAY)] + dots).intersection(c7.union(platform)), .02)),
               ("C7 old edge lines", look(DARK, BROWN, LINE, 80), whole(unary_union([LineString(curve(q)).buffer(w / 2, cap_style="flat") for q, w in edges]).intersection(c7.union(platform)), .05)),
               ("C7 brown edges", look(DARK, BROWN, MARK, 55), whole(unary_union([LineString(curve(q)).buffer(w / 2) for q, w in dirt]).intersection(c7), .05)),
               ("C7 sealed joint", look(DARK, TAR, LINE, 190), one(LineString([(1553, -224.95), (1578.25, -199.3)]).buffer(.22, cap_style="flat").intersection(c7)))]
    # C63: up to the holding bay
    beside = unary_union([Polygon([(1615, -152.6), (1652, -146.2), (1706, -136.6), (1706, -130), (1615, -140)]), Polygon([(1615, -173.6), (1655, -170), (1706, -161.6), (1706, -168), (1615, -180)])]).intersection(c63_new)
    last = [("C63 concrete", look(STONE, CONCRETE, BASE), solid(c63)),
            ("C63 pale concrete", look(STONE, (146, 140, 130), OVER), solid(c63_new)),
            ("C63 weathered sides", look(STONE, WEATHERED, BAND, 140), whole(beside, .05)),
            ("C63 dark streaks", look(DARK, SHADE, STREAK, 36), whole(C63.streaks([(-9, .5), (4.6, .5), (8, .6), (-4, .4)], -80, 96, rnd, (12, -13, 9)).intersection(unary_union([c63, c63_new])).difference(beside.buffer(.2)), .05))]
    out = [(C62.bearing, straight), (C61.bearing, diagonal), (C5.bearing, across), (C63.bearing, last)]
    for name, _, p in [q for _, part in out for q in part]:
        assert Polygon(p).is_valid, name
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = clean(s, TAG)
    marks = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    group, flat = FIRST_GROUP, []
    for bearing, part in aprons(s):
        s = insert(s, nl, TAG, group, bearing, lambda p: latlon((p[0] + HALF, p[1])), part, [])
        group += len(part)
        flat += part
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    # there is no line in the middle of that platform: its taxi path is left without it
    s, found = re.subn(r'(<TaxiwayPath [^>]*centerLine=")(?:TRUE|FALSE)("[^>]*start="1085" end="23")', r"\1FALSE\2", s)
    assert found == 1
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
