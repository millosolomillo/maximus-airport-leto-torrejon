"""Give taxiways C2, C3 and C4 their present look in LETO.xml: colour, streaks along the way, cracks, tar and the pale end of C3.

The outlines are those of the aprons already in the file, that stay below. The rest was read by eye on recent aerial imagery at its highest zoom.
The three are of the same concrete as C6, so they take its colour. Few aprons: marks that look the same are one shape, joined by lines 6 mm wide.
The grain of the material goes along each taxiway. It can be run again: what it wrote before is replaced.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). C3 also has u along it and v across.

    python reference/tools/taxiways_c2_c4.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

import numpy as np
from contourpy import contour_generator
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from c6 import BEND, outline
from letoxml import XML_PATH
from main_apron import whole
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert

TAG, FIRST_GROUP = "TWY C2-C4", 10951
BASE, OVER, PALE, STREAK, MARK = 1, 2, 3, 4, 5
SHADE, LIGHT, TAR, CRACK = (62, 53, 43), (182, 172, 158), (40, 34, 34), (48, 42, 36)
TURN, ORIGIN = 30.3, (-1000, -183.5)                                # direction of C3 from that of the runway, and where its u and v start

# streaks along the taxiway: place across it, width
C2_DARK = [(-1381.1, .8), (-1376.6, .5), (-1366.5, .45), (-1359.7, .5), (-1357.4, .9), (-1350.9, .5), (-1339.6, .8), (-1337.8, .5)]
C2_LIGHT = [(-1367.5, .7), (-1363.1, .8), (-1356.1, 1), (-1352.6, .7), (-1344.7, .9)]
C3_DARK = [(-6.1, .6), (-8.8, 1.1), (-10.7, .5), (-16.2, .7), (2.3, .5), (.2, .4), (15.9, .5), (-26.7, .8)]
C3_LIGHT = [(-7.4, 1), (8.4, .9), (-2.6, .8), (12, .8), (-20.4, .7)]
C4_DARK = [(496.7, .4), (519.4, .5), (526.8, .5), (503.4, .4), (531.5, .4)]
C4_LIGHT = [(505.6, .7), (510.9, 1.4), (513.6, .8), (500.4, .8), (528.6, .6)]
# cracks of the west shoulder of C4
CRACKS = [[(474, -62), (479, -66), (484.5, -69), (487.5, -74), (489.3, -79), (489.7, -87), (489.7, -95), (488.6, -101), (489, -106.5), (489.9, -112), (489.5, -116)],
          [(482, -78), (487.5, -74.5)], [(479.5, -71.5), (483.5, -68.3)], [(481, -73.7), (485.5, -70)], [(488, -74.5), (492, -74.5)], [(490, -83.2), (492.2, -82.8)], [(475.5, -66.5), (478, -64)],
          [(482.5, -80), (485, -87.3), (485.1, -94.6)], [(485.5, -87.3), (493.5, -87.2)], [(483, -94.6), (493.6, -95)], [(492.2, -96), (492.1, -102)], [(490.4, -98), (490.4, -104.5), (493.4, -105.2)],
          [(485, -112.5), (491.5, -112.3)], [(484.4, -121.6), (494, -121.6)], [(489.4, -122), (489.4, -128), (490.1, -139.8), (489.2, -141), (488.6, -145.8), (488.5, -158), (488.5, -169), (489.8, -172),
          (489.9, -181), (490, -198.3), (489.8, -205), (489.6, -221), (489.4, -235)], [(489.5, -126), (491.8, -123.8)], [(484, -139.8), (495.4, -140)], [(488, -145.7), (493, -146)],
          [(482.9, -158.2), (495.4, -158)], [(486.9, -158.3), (487.1, -165)], [(485, -175), (489.5, -175.9)], [(489.9, -183), (493.8, -183)], [(487.8, -184.5), (488, -195)], [(490, -188.6), (493, -189)],
          [(482.5, -198.2), (495.4, -199)], [(491.5, -201), (491.9, -208), (493, -209), (493.2, -214), (493.3, -222), (494.4, -230)], [(493.2, -214.2), (495.4, -214.4)],
          [(490.4, -236.5), (490.7, -241)], [(492.7, -245), (492.2, -250), (493.2, -254)], [(490.4, -249.6), (493.4, -249.6)],
          [(429.5, -47.3), (430, -45)], [(437, -49.7), (438, -47.7)], [(441, -51.2), (442.5, -49)], [(456, -57), (457.5, -54.4)], [(460.5, -59), (462, -56.7)], [(470, -62.5), (470.5, -59.8)]]
# tar and black bars of C4: line, width
SEALED = [([(486.9, -257.2), (490.2, -257.8)], .45), ([(490.4, -258.5), (491, -263.3)], .5), ([(493.2, -258.6), (491.7, -263.3)], .45), ([(490.4, -258.6), (493.2, -258.6)], .25),
          ([(494.9, -242), (493, -259)], .35), ([(494.7, -301.8), (496.4, -298.2)], .5)]
SPILL = [(483.4, -103.6), (484.6, -103), (485.4, -102.6), (487, -102.4), (488.1, -102.8), (488, -104), (487.2, -105), (486.2, -105.2), (485.6, -104.2), (484.4, -104.2)]
WORN = [((498, -291, 518, -278), .8), ((494, -296, 511, -289), 1), ((505, -297, 512, -290), 1.2)]             # where C4 is darkest, next to C6: a, x and how much


def bent(u, v):
    t = math.radians(TURN)
    return ORIGIN[0] + u * math.cos(t) - v * math.sin(t), ORIGIN[1] + u * math.sin(t) + v * math.cos(t)


def along_c3(a, x):
    t = math.radians(TURN)
    return (a - ORIGIN[0]) * math.cos(t) + (x - ORIGIN[1]) * math.sin(t), (x - ORIGIN[1]) * math.cos(t) - (a - ORIGIN[0]) * math.sin(t)


def curve(points, steps=6):
    """A smooth line through the points (Catmull-Rom)."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(steps):
            t = k / steps
            out.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return out + [points[-1]]


def rounded(points, reach, steps=8):
    """The line with each corner turned into a bend that starts that far before it."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        p, q = (tuple(b[i] + (o[i] - b[i]) * min(.5, reach / math.dist(o, b)) for i in (0, 1)) for o in (a, c))
        out += [tuple((1 - t) ** 2 * p[i] + 2 * t * (1 - t) * b[i] + t * t * q[i] for i in (0, 1)) for t in (k / steps for k in range(steps + 1))]
    return out + [points[-1]]


def edge_line(s, name):
    """A painted line of the file, in metres."""
    (la0, lo0), h = latlon((HALF, 0)), math.radians(HEADING)
    text = re.search(r'<PaintedLine [^>]*displayName="%s".*?</PaintedLine\s*>' % re.escape(name), s, re.S)[0]
    out = []
    for la, lo in re.findall(r'<Vertex lat="([-\d.]+)" lon="([-\d.]+)"', text):
        e, n = (float(lo) - lo0) * 84771.9, (float(la) - la0) * 111044.2
        out.append((e * math.sin(h) + n * math.cos(h), n * math.sin(h) - e * math.cos(h)))
    return out


def c3_outline(s):
    """The apron of C3 is the only one without a group index."""
    text = next(m for m in re.findall(r"<Apron .*?</Apron\s*>", s, re.S) if "groupIndex" not in m[:m.index(">")])
    return outline(text.replace("<Apron ", '<Apron groupIndex="0" ', 1), 0)


def streaks(places, start, end, rnd, put=lambda t, across: (across, t), fine=()):
    """Bands that go along the taxiway: neither their width nor their ends are even, and they fade here and there.

    `fine` adds hair lines of its own: how many, and the strip they go in."""
    count, low, high = fine or (0, 0, 0)
    out = []
    for across, wide in list(places) + [(rnd.uniform(low, high), rnd.uniform(.1, .28)) for _ in range(count)]:
        t = start + rnd.uniform(0, 12)
        while t < end - 8:
            stop = min(end, t + rnd.uniform(25, 110))
            n = max(2, round((stop - t) / 12))
            at = [t, t + 2.5] + [t + (stop - t) * (k + rnd.uniform(-.3, .3)) / n for k in range(1, n)] + [stop - 2.5, stop]
            sides = [[.03] + [wide / 2 * rnd.uniform(.55, 1.25) for _ in at[2:]] + [.03] for _ in (0, 1)]
            middle = across + rnd.uniform(-.06, .06)
            g = Polygon([put(q, middle - h) for q, h in zip(at, sides[0])] + [put(q, middle + h) for q, h in zip(at, sides[1])][::-1])
            if all(g.distance(o) > .12 for o in out):                            # two that cross would close a hole
                out.append(g)
            t = stop + rnd.uniform(1, 16)
    return unary_union(out)


def worn(places, limit, seed=7, cell=.3):
    """Dark ground without a clear edge: noise that is stronger inside the places given, where it passes a limit."""
    rng = np.random.default_rng(seed)
    a0, x0 = min(b[0] for b, _ in places) - 4, min(b[1] for b, _ in places) - 4
    a, x = np.arange(a0, max(b[2] for b, _ in places) + 4, cell), np.arange(x0, max(b[3] for b, _ in places) + 4, cell)
    noise = lambda sa, sx: (lambda g: g / g.std())(gaussian_filter(rng.standard_normal((len(x), len(a))), (sx / cell, sa / cell)))
    thick = np.zeros((len(x), len(a)))
    for (b0, y0, b1, y1), much in places:
        thick[np.ix_((x > y0) & (x < y1), (a > b0) & (a < b1))] = much
    thick = gaussian_filter(thick, 1.6 / cell) * (1 + .3 * noise(.5, 2.6) + .3 * noise(1.3, 1.6))             # longer along the taxiway
    thick[[0, -1], :] = thick[:, [0, -1]] = 0
    solid = Polygon()
    for line in contour_generator(z=thick).lines(limit):
        if len(line) > 5:
            g = Polygon([(a0 + cell * q[0], x0 + cell * q[1]) for q in line]).simplify(.1).buffer(0)
            solid = solid.symmetric_difference(g) if g.area > .6 else solid
    # the small bare spots are filled: each hole costs a slit
    return unary_union([Polygon(g.exterior, [r for r in g.interiors if Polygon(r).area > 2.5]) for g in getattr(solid, "geoms", [solid])])


def aprons(s):
    """By taxiway: direction of its grain and its aprons."""
    rnd = random.Random(24)
    # C2: concrete, and asphalt by the runway
    concrete = unary_union([Polygon(outline(s, g)).buffer(0) for g in (9, 11, 3111)]).buffer(.05, join_style="mitre")
    c2 = [("C2 concrete", look(STONE, (134, 126, 118), BASE), one(concrete)),
          ("C2 asphalt", look(DARK, (116, 117, 119), OVER), outline(s, 3)),
          ("C2 asphalt streaks", look(DARK, (70, 66, 68), STREAK, 60), whole(streaks([], -92, -36, rnd, fine=(34, -1386, -1334)).intersection(Polygon(outline(s, 3)).buffer(-.1)), .05)),
          ("C2 dark streaks", look(DARK, SHADE, STREAK, 38), whole(streaks(C2_DARK, -311, -94, rnd, fine=(16, -1384, -1336)).intersection(concrete), .05)),
          ("C2 light streaks", look(STONE, LIGHT, PALE, 36), whole(streaks(C2_LIGHT, -311, -94, rnd, fine=(8, -1384, -1336)).intersection(concrete), .05))]
    # C3: the concrete by the runway is newer and paler, between the edge lines
    shape = Polygon(c3_outline(s)).buffer(0)
    north, south = ([p for p in edge_line(s, name) if along_c3(*p)[0] > 164 and p[1] < -33 and p[0] < -540 and shape.buffer(3).contains(Point(p))]
                    for name in ("TWY edge line C2 NE - C3 W", "TWY edge line C3 E - C6 - C4 SW"))
    north.sort(key=lambda p: along_c3(*p)[0])
    south.sort(key=lambda p: along_c3(*p)[0])
    width = lambda line, u: next((along_c3(*p)[1] for p in line if along_c3(*p)[0] >= u), 0)
    pale = Polygon([bent(164, width(north, 164))] + north + south[::-1] + [bent(164, width(south, 164))]).buffer(0).intersection(shape)
    pale = max(getattr(pale, "geoms", [pale]), key=lambda g: g.area)
    long = Polygon([bent(-262, -60), bent(164, -60), bent(164, 40), bent(-262, 40)]).intersection(shape).intersection(box(-1300, -312.5, 0, 0)).difference(Polygon(BEND).buffer(.1))
    lane = lambda t, across: bent(t, across)
    bands = [(185, 222, 2, 6), (164, 184, 4, 6), (226, 251, 3, 6), (257, 292, -3.8, -1.6), (185, 236, -18.6, -16), (240, 268, -21, -18.4), (284, 316, -9, -7), (296, 330, -30, -26.5)]
    patches = unary_union([Polygon([bent(a, c), bent(b, c), bent(b, d), bent(a, d)]) for a, b, c, d in bands]).intersection(pale)
    scuffs = [LineString([bent(-186 + q * math.cos(math.radians(d)), -28 + q * math.sin(math.radians(d))) for d in range(92, 170, 8)]).buffer(.17) for q in (30, 27.4, 24)]
    c3 = [("C3 concrete", look(STONE, (136, 128, 120), BASE), one(shape)),
          ("C3 pale concrete", look(STONE, (158, 152, 143), OVER), one(pale)),
          ("C3 worn slabs", look(STONE, (143, 132, 118), STREAK, 95), whole(patches, .05)),
          ("C3 dark streaks", look(DARK, SHADE, STREAK, 46), whole(streaks(C3_DARK, -255, 163, rnd, lane, (18, -16, 5)).intersection(long), .05)),
          ("C3 light streaks", look(STONE, LIGHT, PALE, 38), whole(streaks(C3_LIGHT, -255, 163, rnd, lane, (8, -27, 15)).intersection(long), .05)),
          ("C3 marks", look(DARK, SHADE, MARK, 70), whole(unary_union(scuffs + [LineString([bent(*q) for q in curve([(166, -5.6), (240, -5.8), (262, -7.1), (290, -9.8), (318, -13.3), (345, -17.5)])]).buffer(.13),
                                                                              LineString([bent(*q) for q in curve([(162, -19.6), (158.6, -20.4), (155.8, -22), (154, -24.6), (152.8, -28)])]).buffer(.7)]).intersection(shape), .05)),
          ("C3 sealed joint", look(DARK, TAR, MARK, 235), one(LineString([bent(-191.5, -19), bent(-168, -32.6)]).buffer(.24, cap_style="flat").difference(Polygon(BEND))))]
    # C4
    shape = Polygon(outline(s, 2)).buffer(0)
    way = Polygon([(496.5, -92), (496.5, -275), (518.6, -288), (518.6, -92)])
    brown = LineString([(507.2, -300), (507.1, -200), (506.9, -100)] + curve([(506.8, -66), (506.6, -58), (505, -48), (501.4, -40), (497, -34.5)])).buffer(.4)
    fine = unary_union([LineString(c).buffer(.08, join_style="mitre", cap_style="flat") for c in CRACKS] + [LineString([(447.9, -34.5), (447.6, -55)]).buffer(.08), LineString([(440, -40.6), (505, -40.6)]).buffer(.08)])
    c4 = [("C4 concrete", look(STONE, (134, 126, 117), BASE), one(shape)),
          ("C4 lane", look(STONE, (139, 131, 122), OVER), one(way.intersection(shape))),
          ("C4 dark streaks", look(DARK, SHADE, STREAK, 36), whole(streaks(C4_DARK, -311, -60, rnd, fine=(14, 497, 531)).intersection(shape), .05)),
          ("C4 light streaks", look(STONE, LIGHT, PALE, 34), whole(streaks(C4_LIGHT, -272, -60, rnd, fine=(10, 498, 531)).intersection(shape), .05)),
          ("C4 worn", look(DARK, SHADE, MARK, 26), whole(worn(WORN, .38).intersection(shape), .5)),
          ("C4 worn dark", look(DARK, SHADE, MARK + 1, 26), whole(worn(WORN, .72).intersection(shape), .5)),
          ("C4 centre", look(DARK, (92, 82, 60), MARK, 85), one(brown.intersection(shape))),
          ("C4 cracks", look(DARK, CRACK, MARK, 190), whole(fine.intersection(shape), .01)),
          ("C4 tar", look(DARK, TAR, MARK, 240), whole(unary_union([LineString(c).buffer(w / 2, cap_style="flat") for c, w in SEALED] + [Polygon(SPILL)]).intersection(shape), .05))]
    for name, _, p in c2 + c3 + c4:
        assert Polygon(p).is_valid, name
    return [(HEADING + 270, c2 + c4), (HEADING - TURN, c3)]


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
    for direction, part in aprons(s):
        s = insert(s, nl, TAG, group, direction, lambda p: latlon((p[0] + HALF, p[1])), part, [])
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
