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
from taxiways_c2_c4 import LIGHT, SHADE, TAR, curve, rounded, streaks, worn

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
BEHIND = [10.7, *[round(16.8 + 6.1 * k, 1) for k in range(22)], 154.9, 161, 167, 173, 179.1, 185.3, 209.5, 215.7, 221.8, 227.8]
STAINS = [((-88.5, -6.4, -81, -3.6), 1), ((-76.5, -6.2, -69.5, -3.4), .9), ((-99.5, -4.5, -96, -.5), .9), ((-81.5, .2, -78.5, 1.6), .9), ((-74, 7.6, -71, 8.6), 1), ((-41, -5, -37.5, .5), .8), ((-24, -4, -17, -1), .8), ((120, -5, 131, -1.5), 1)]
# the paint of the four ways to the hangars, taken off
FAN = [[(46, 5.9), (139, 6.3)], [(137, 6.3), (207.5, 35.4), (213.5, 35.8)], [(137, 6.3), (207.5, 22.3), (214.5, 22.5)], [(137, 6.3), (208, -7), (214.5, -7.1)], [(137, 6.3), (208, -20), (215, -20.2)]]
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


def slabs_of(way, joints, tones, wanted):
    """The slabs that have one of these tones."""
    us, vs = joints
    return [way.box(us[k] + .02, vs[n + 1] + .02, us[k + 1] - .02, vs[n] - .02) for n, row in enumerate(tones) for k, tone in enumerate(row) if tone in wanted]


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
    joints = [[(4.5, v), (190.8, v)] for v in (6, 2.3, -5.2, -9.1)] + [[(204, v), (231, v)] for v in (13, 9.4, 5.6, 1.8, -5.8, -9.5)] + [[(156, v), (190.8, v)] for v in (13.4, 9.6)] + [[(u, -12.7), (u, 9 if u < 156 else 18.4)] for u in BEHIND]
    old = [[(65.5, 9.2), (65.5, -.5)], [(138.7, 9.2), (138.7, -12.7)], [(159.4, 17.3), (191, 17.3)]]
    taken = [[(4.5, -1.4), (191, -1.6)], [(203.6, -1.9), (219, -2)], [(150.3, -12.4), (150.3, 9.4)]]
    taken += [rounded([(u, 18.4), (u, v), (u - 12, v + .1)], reach)[:-1] for u, v, reach in ((168.3, -1.5, 5), (181.5, -1.6, 6), (211.4, -1.9, 5), (224.4, -2, 5.5))]
    inside = [[(191.4, v), (203.2, v)] for v in (13, 9.5, 1.9, -1.7, -5.8)]
    diagonal += [("C5 slabs", look(STONE, NEW, OVER), solid(slabs.difference(strip.buffer(-.01)).union(strip))),
                 ("C5 slabs old strip", look(STONE, (136, 128, 118), BAND), solid(strip)),
                 ("C5 slabs foot", look(STONE, (131, 122, 112), BASE), solid(foot)),
                 ("C5 slabs paler", look(STONE, (170, 170, 168), BAND, 90), whole(SLABS.box(59.4, -12.6, 90, 6).intersection(slabs), .05)),
                 ("C5 slabs joints", look(DARK, SHADE, MARK, 66), whole(apart([SLABS.line(q, .11) for q in joints]).intersection(slabs.difference(strip)), .01)),
                 ("C5 slabs dark joints", look(DARK, SHADE, MARK + 1, 120), whole(apart([SLABS.line(q, .2) for q in old] + [SLABS.line(q, .14) for q in inside]).intersection(slabs), .01)),
                 ("C5 slabs strip line", look(STONE, LIGHT, PALE, 90), one(SLABS.box(197.3, -12.7, 197.7, 18).intersection(strip))),
                 ("C5 slabs taken off paint", look(DARK, BROWN, LINE, 105), whole(apart([SLABS.line(q, .38) for q in taken]).intersection(slabs), .05))]
    # C5
    black = apart([C5.line(q, w) for q, w in (([(-119, -7.1), (-88, -6.9), (-50, -7.2)], .55), ([(-34, -6.6), (-10, -6)], .55), ([(-8, -5.6), (3, -5.6)], .25), ([(43, -5.4), (90, -5.2), (117, -4.7), (133, -6.4), (146, -8.6)], .5),
                                              ([(-151, 15.3), (-124, 15.4)], .3), ([(-116, 15.5), (-72, 16.1)], .3), ([(-59, 16.9), (-12, 17)], .3))])
    ground = (C5, WEST, WEST_TONES), (C5, MIDDLE, MIDDLE_TONES), (C5, EAST, EAST_TONES), (C5, FRONT, FRONT_TONES)
    tone = lambda wanted: unary_union([g for q in ground for g in slabs_of(*q, wanted)])
    along = [[(us[0], v), (us[-1] - .1, v)] for _, (us, vs), _ in ground for v in vs[1:-1]]
    crossing = [[(u, vs[-1]), (u, vs[0])] for _, (us, vs), _ in ground for u in us]
    light = [C5.box(209.1, -30, 216.5, 45), C5.box(133, -3.5, 136.6, 4), C5.box(-137.6, 9, -134.5, 13)]
    across = [("C5 concrete", look(STONE, OLD, OVER), solid(c5)),
              ("C5 darker slabs", look(DARK, SHADE, BAND, 17), whole(tone("cd").intersection(c5), .5)),
              ("C5 dark slabs", look(DARK, SHADE, BAND + 1, 15), whole(tone("d").intersection(c5), .5)),
              ("C5 paler slabs", look(STONE, LIGHT, BAND, 34), whole(tone("kl").intersection(c5), .5)),
              ("C5 pale slabs", look(STONE, LIGHT, BAND + 1, 50), whole(tone("l").union(unary_union(light)).intersection(c5).difference(tone("d").buffer(.02)), .5)),
              ("C5 wheel marks", look(STONE, LIGHT, STREAK, 70), whole(apart([C5.shape(ring((152, 6.5), q, -50, 60, .2)) for q in (10, 12.3, 13.4, 14.6, 22)]).intersection(c5), .05)),
              ("C5 stains", look(DARK, (66, 58, 62), MARK, 46), whole(C5.shape(stains(STAINS, .42)).intersection(c5), .2)),
              ("C5 dirt of the joints", look(DARK, SHADE, STREAK + 1, 20), whole(apart([C5.line(q, .6) for q in along]).intersection(c5), .05)),
              ("C5 joints", look(DARK, SHADE, MARK + 1, 135), whole(apart([C5.line(q, .14) for q in along if q[0][0] == FRONT[0][0]]).intersection(c5), .01)),
              ("C5 joints of the taxiway", look(DARK, SHADE, MARK + 1, 85), whole(apart([C5.line(q, .12) for q in along if q[0][0] != FRONT[0][0]]).intersection(c5), .01)),
              ("C5 cross joints", look(DARK, SHADE, MARK + 1, 72), whole(apart([C5.line(q, .11) for q in along + crossing]).difference(unary_union([C5.line(q, .3) for q in along])).intersection(c5), .01)),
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
               ("C7 taken off paint", look(DARK, BROWN, LINE, 90), whole(apart([LineString(curve(q)).buffer(.17, cap_style="flat") for q in bends]).intersection(c7), .05)),
               ("C7 brown edges", look(DARK, BROWN, MARK, 55), whole(unary_union([LineString(curve(q)).buffer(w / 2) for q, w in edges]).intersection(c7), .05)),
               ("C7 sealed joint", look(DARK, TAR, LINE, 190), one(LineString([(1556.4, -221.4), (1577.2, -199.7)]).buffer(.22, cap_style="flat").intersection(c7)))]
    # C63: up to the holding bay
    beside = unary_union([Polygon([(1615, -152.6), (1652, -146.2), (1706, -136.6), (1706, -130), (1615, -140)]), Polygon([(1615, -173.6), (1655, -170), (1706, -161.6), (1706, -168), (1615, -180)])]).intersection(c63_new)
    lines = [[(1621.7, -163.4), (1652, -158.9), (1680, -154.6), (1719, -147)], [(1651, -158.6), (1719, -158.3)], [(1676, -155), (1719, -154.4)]]
    last = [("C63 concrete", look(STONE, CONCRETE, BASE), solid(c63)),
            ("C63 pale concrete", look(STONE, (146, 140, 130), OVER), solid(c63_new)),
            ("C63 weathered sides", look(STONE, WEATHERED, BAND, 140), whole(beside, .05)),
            ("C63 dark streaks", look(DARK, SHADE, STREAK, 36), whole(C63.streaks([(-9, .5), (4.6, .5), (8, .6), (-4, .4)], -80, 96, rnd, (12, -13, 9)).intersection(unary_union([c63, c63_new])).difference(beside.buffer(.2)), .05)),
            ("C63 taken off paint", look(DARK, BROWN, LINE, 100), whole(apart([LineString(q).buffer(.17, cap_style="flat") for q in lines]).intersection(c63.union(c63_new)), .05))]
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
