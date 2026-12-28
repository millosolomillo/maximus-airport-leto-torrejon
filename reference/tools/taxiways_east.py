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
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from c6 import outline
from letoxml import XML_PATH
from main_apron import whole
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert
from taxiways_c2_c4 import CRACK, LIGHT, SHADE, TAR, streaks, worn

TAG, FIRST_GROUP = "TWY east", 11001
BASE, OVER, BAND, PALE, STREAK, MARK, LINE = 1, 2, 3, 4, 5, 6, 7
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

# where C5 is darker, and how much
C5_STAINS = [((-120, -6, -96, -2.5), .8), ((-100, -4, -95, 1), 1), ((-84, -5.5, -70, 3), .9), ((-66, -6, -48, 1), .8), ((-44, -5, -14, 2.5), 1), ((-64, 6, -58, 9), .7),
             ((96, -5.5, 133, -.5), 1), ((106, 2, 131, 13), .75), ((137, 1, 152, 16), .6), ((160, -13, 184, 2), .5)]
# the paint of the four ways to the hangars, taken off
FAN = [[(46, 5.9), (139, 6.3)], [(137, 6.3), (207.5, 35.4), (213.5, 35.8)], [(137, 6.3), (207.5, 22.3), (214.5, 22.5)], [(137, 6.3), (208, -7), (214.5, -7.1)], [(137, 6.3), (208, -20), (215, -20.2)]]
C5_JOINTS = [[(-128, 3.9), (-60, 3.7)], [(-58, 1), (-28, .8)], [(-90, .8), (-62, .9)], [(-112, -3), (-52, -3.2)], [(-44, 4.8), (-12, 5.2)], [(-60, 9.1), (-20, 9)], [(-42, -4.4), (-10, -4.6)],
             [(52, 11.5), (130, 11.8)], [(52, 1.1), (128, .8)], [(143, 17.7), (209, 17.9)], [(158, 26.2), (209, 26.3)], [(178, 34.2), (209, 34)], [(135, 10.6), (209, 10.7)], [(150, 3.9), (209, 3.7)], [(150, -4.6), (209, -4.6)],
             [(168, -12.6), (209, -12.6)], [(147, -8), (147, 20)], [(157, -11), (157, 24)], [(184.6, -24), (184.6, 36)], [(195.5, -25), (195.5, 37)], [(172, 5), (172, 33)]]
C62_DARK = [(-183.5, .35), (-187.4, .5), (-190, .4), (-179, .5), (-166, .4), (-203.8, .4)]
C62_LIGHT = [(-184.6, .7), (-181, .9), (-199, 1), (-202.4, .7), (-168.5, .8)]
C61_DARK = [(-5.5, .4), (6.1, .55), (-2.7, 1.3), (22.3, .6), (.6, .5), (-19, .5)]
C61_LIGHT = [(7.3, 1), (-4.5, .5), (13.8, .8), (-10, .9), (20.8, .6)]
C7_DARK = [(9.3, .8), (7.9, .5), (5.6, .5), (1.2, .7), (-.5, .5), (-4.5, .6), (12.4, .5), (-2.4, .4)]
C7_LIGHT = [(3.4, 1.2), (14, .7), (-.1, .6), (-3.2, .8), (10.6, .6)]


def ring(centre, radius, start, stop, wide, step=6):
    return LineString([(centre[0] + radius * math.cos(math.radians(d)), centre[1] + radius * math.sin(math.radians(d))) for d in range(start, stop + 1, step)]).buffer(wide / 2, cap_style="flat")


def apart(shapes, gap=.04):
    """Each one is cut where it meets those before it: two that cross would close a hole."""
    done = Polygon()
    for g in shapes:
        done = done.union(g.difference(done.buffer(gap)))
    return done


def stains(places, limit):
    """Dark ground, longer along the taxiway; places in its own u and v."""
    g = worn([((v0, u0, v1, u1), much) for (u0, v0, u1, v1), much in places], limit, 5)
    return unary_union([Polygon([(u, v) for v, u in p.exterior.coords]).buffer(0) for p in getattr(g, "geoms", [g])])


def scuffs(rnd, count, middle, spread, size):
    """Marks of wheels that turn, at random."""
    out = []
    for _ in range(count):
        r, d = rnd.uniform(*size), rnd.randrange(0, 300)
        c = middle[0] + rnd.uniform(-spread, spread), middle[1] + rnd.uniform(-spread, spread)
        out.append(ring(c, r, d, d + rnd.randrange(20, 60, 10), rnd.uniform(.12, .25), 10))
    return out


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
    foot = area(19, 1089).difference(slabs).difference(c5).difference(mine).buffer(0)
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
    joints = [[(4.5, v), (190.8, v)] for v in (5.4, -6.3)] + [[(u, -12.6), (u, 9)] for u in range(12, 188, 8)] + [[(u, -12.6), (u, 18)] for u in (159, 188, 207.4, 217.5)] + [[(156, 9.6), (190.8, 9.6)], [(204, 9.6), (229, 9.6)]]
    taken = [[(4.5, -1.5), (191, -1.7)], [(203.6, -1.8), (214.5, -2)], [(150, -12.4), (150, 9.4)]]
    taken += [[(u, 18), (u, 5), (u - .5, 1.8), (u - 2, 0), (u - 5, -1.4)] for u in (168.2, 181.6, 211.6, 224.7)] + [[(214.4, -2), (219.8, -1.5)]]
    diagonal += [("C5 slabs", look(STONE, NEW, OVER), solid(slabs.difference(strip.buffer(-.01)).union(strip))),
                 ("C5 slabs old strip", look(STONE, (136, 128, 118), BAND), solid(strip)),
                 ("C5 slabs foot", look(STONE, (131, 122, 112), BASE), solid(foot)),
                 ("C5 slabs of another tone", look(STONE, (146, 147, 143), BAND, 120), whole(unary_union([SLABS.box(*q) for q in ((60.1, -6.2, 92, 5.3), (108, -12.5, 148, -6.4), (12, 5.5, 28, 9), (154, -12.4, 172, -6.4))]).intersection(slabs), .05)),
                 ("C5 slabs joints", look(DARK, SHADE, MARK, 42), whole(apart([SLABS.line(q, .1) for q in joints]).intersection(slabs), .01)),
                 ("C5 slabs taken off paint", look(DARK, BROWN, LINE, 105), whole(apart([SLABS.line(q, .38) for q in taken]).intersection(slabs), .05))]
    # C5
    black = apart([C5.line(q, w) for q, w in (([(-119, -7.1), (-88, -6.9), (-50, -7.2)], .55), ([(-34, -6.6), (-10, -6)], .55), ([(-8, -5.6), (3, -5.6)], .25), ([(43, -5.4), (90, -5.2), (117, -4.7), (133, -6.4), (146, -8.6)], .5),
                                              ([(-151, 15.3), (-124, 15.4)], .3), ([(-116, 15.5), (-72, 16.1)], .3), ([(-59, 16.9), (-12, 17)], .3))])
    square = [C5.box(*q) for q in ((166.6, -20, 172.8, -12.5), (133, -3.5, 136.6, 4), (133.4, 13, 141.5, 20), (-137.6, 9, -134.5, 13), (199, -26, 209, -12.7))]
    across = [("C5 concrete", look(STONE, OLD, OVER), solid(c5)),
              ("C5 light slabs", look(STONE, LIGHT, PALE, 50), whole(unary_union(square).intersection(c5), .05)),
              ("C5 wheel marks", look(STONE, LIGHT, STREAK, 60), whole(apart([C5.shape(ring((152, 6.5), q, -50, 60, .2)) for q in (10, 12.3, 13.4, 14.6, 22)]).intersection(c5), .05)),
              ("C5 stains", look(DARK, SHADE, STREAK, 20), whole(C5.shape(stains(C5_STAINS, .36)).intersection(c5), .4)),
              ("C5 dark stains", look(DARK, (66, 58, 60), MARK, 24), whole(C5.shape(stains(C5_STAINS, .78)).intersection(c5), .4)),
              ("C5 joints", look(DARK, SHADE, MARK, 75), whole(apart([C5.line(q, .13) for q in C5_JOINTS]).intersection(c5), .01)),
              ("C5 taken off paint", look(DARK, BROWN, LINE, 125), whole(apart([C5.line(q, .28) for q in FAN]).intersection(c5), .05)),
              ("C5 overgrown edge", look(DARK, (52, 46, 36), LINE, 150), whole(black.intersection(c5), .05))]
    # C7 and the platform of its hangar
    bends = [[(1585, -222), (1594, -223.6), (1605, -224.4), (1611, -227.4), (1617, -233), (1626.4, -242.7)], [(1583, -222.6), (1585.6, -229), (1586.2, -242), (1590, -249), (1598, -257.4), (1605, -264)],
             [(1501, -183.6), (1530, -181), (1560, -176.8), (1590, -170), (1621.7, -163.4)]]
    edges = [([(1579, -203.2), (1586, -205.8), (1600, -204), (1615.5, -201)], .6), ([(1566.4, -224), (1565.4, -240), (1563, -257)], .6), ([(1620.6, -199.5), (1646, -225)], 1.1), ([(1567, -262), (1585, -281)], .9)]
    dots = [LineString([(c[0] + r * math.cos(math.radians(d + t)), c[1] + r * math.sin(math.radians(d + t))) for t in (0, 2)]).buffer(.22, quad_segs=1) for c, r, i, j in (((1582, -256.5), 12, 0, 360), ((1601, -219), 12.5, 60, 190)) for d in range(i, j, 9)]
    fringe = platform.difference(platform.buffer(-3.2)).difference(box(1590, -300, 1660, -232)).intersection(box(1500, -300, 1700, -100))
    across += [("C7 concrete", look(STONE, CONCRETE, BASE), solid(c7)),
               ("C7 pale concrete", look(STONE, (141, 133, 121), OVER), solid(c7_new)),
               ("C7 light streaks", look(STONE, (186, 175, 155), PALE, 46), whole(C7.streaks(C7_LIGHT, -84, 63, rnd, (12, -6, 14)).intersection(c7_new), .05)),
               ("C7 dark streaks", look(DARK, SHADE, STREAK, 46), whole(C7.streaks(C7_DARK, -80, 140, rnd, (22, -5.5, 14)).intersection(c7).difference(platform), .05)),
               ("C7 platform", look(STONE, CREAM, OVER), solid(platform)),
               ("C7 platform fringe", look(STONE, WEATHERED, BAND, 110), whole(fringe.difference(box(1583.9, -198, 1584, -190)), .05)),
               ("C7 platform wheel marks", look(STONE, (188, 178, 160), PALE, 48), whole(apart(scuffs(rnd, 38, (1612, -222), 14, (6, 24)) + scuffs(rnd, 38, (1592, -248), 16, (6, 26))).intersection(platform), .05)),
               ("C7 platform dots", look(DARK, BROWN, MARK, 70), whole(unary_union(dots).intersection(platform), .05)),
               ("C7 taken off paint", look(DARK, BROWN, LINE, 90), whole(apart([LineString(q).buffer(.17, cap_style="flat") for q in bends]).intersection(c7), .05)),
               ("C7 brown edges", look(DARK, BROWN, MARK, 55), whole(unary_union([LineString(q).buffer(w / 2) for q, w in edges]).intersection(c7), .05)),
               ("C7 sealed joint", look(DARK, TAR, LINE, 190), one(LineString([(1556.4, -221.4), (1577.2, -199.7)]).buffer(.22, cap_style="flat").intersection(c7)))]
    # C63: up to the holding bay
    beside = unary_union([Polygon([(1615, -152.6), (1652, -146.2), (1706, -136.6), (1706, -130), (1615, -140)]), Polygon([(1615, -173.6), (1655, -170), (1706, -161.6), (1706, -168), (1615, -180)])]).intersection(c63_new)
    old = [[(1621.7, -163.4), (1652, -158.9), (1680, -154.6), (1719, -147)], [(1651, -158.6), (1719, -158.3)], [(1676, -155), (1719, -154.4)]]
    last = [("C63 concrete", look(STONE, CONCRETE, BASE), solid(c63)),
            ("C63 pale concrete", look(STONE, (146, 140, 130), OVER), solid(c63_new)),
            ("C63 weathered sides", look(STONE, WEATHERED, BAND, 140), whole(beside, .05)),
            ("C63 dark streaks", look(DARK, SHADE, STREAK, 36), whole(C63.streaks([(-9, .5), (4.6, .5), (8, .6), (-4, .4)], -80, 96, rnd, (12, -13, 9)).intersection(unary_union([c63, c63_new])).difference(beside.buffer(.2)), .05)),
            ("C63 taken off paint", look(DARK, BROWN, LINE, 100), whole(apart([LineString(q).buffer(.17, cap_style="flat") for q in old]).intersection(c63.union(c63_new)), .05))]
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
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
