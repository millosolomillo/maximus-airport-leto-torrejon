"""Ground of the taxiways north of the runway in LETO.xml: C9 (SAER) and C8, C81, PE7 and the INTA platforms. Lanes, patches, kerbs, joints, streaks and stains.

Measured by eye on recent aerial imagery. The outlines are those of the aprons already in the file: only their colour changes, all to the same beige, and the west side of the end
of C9, that went up to 4 m over the grass, with the step where its south shoulder ends. The rest goes on top of them and below plates, signs and painted lines. It can be run again: what it wrote before is replaced.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). Along a taxiway: d from the start of its middle line, s to its right.

    python reference/tools/north_ground.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

from c6 import outline
from letoxml import XML_PATH
from main_apron import whole
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert
from taxiways_c2_c4 import SHADE, LIGHT, curve, streaks

TAG, FIRST_GROUP = "North ground", 11801
TONE, STREAK, JOINT = 1, 2, 3
SLABS = "BAD86A97", 51.010002
JOINTS = (52, 47, 42)

# aprons of the file: surface, tint
ASPHALT_C9 = (117, 113, 107)
LOOKS = {1563: (STONE, ASPHALT_C9), 4020: (STONE, ASPHALT_C9), 3101: (STONE, ASPHALT_C9), 3102: (STONE, ASPHALT_C9), 3103: (STONE, ASPHALT_C9), 5001: (STONE, ASPHALT_C9),
         1561: (STONE, (115, 109, 100)), 4021: (STONE, (115, 109, 100)), 4022: (STONE, (117, 111, 102)), 4023: (STONE, (115, 109, 100)),
         1560: (SLABS, (139, 134, 122)), 1564: (SLABS, (140, 135, 123)), 1562: (SLABS, (144, 139, 127)), 331: (SLABS, (135, 129, 117)), 4024: (SLABS, (130, 124, 113)),
         4027: (DARK, (84, 85, 86))}
# end of C9, by the runway: its west side as it is, the rest as it was
C9_END = [(475.7, 162.2), (488, 148.2), (489.8, 144), (490.4, 139), (492.4, 117.6), (493.4, 96), (494, 84), (493.6, 74.4), (492.2, 67.2), (489.2, 60), (484.4, 52.8), (477.2, 45.6), (467.6, 39),
          (455.6, 34.8), (454.7, 32.6), (455.8, 30.3), (457.7, 29.7), (549.5, 29.6), (550.8, 30), (551.9, 30.9), (552.5, 32.9), (551.4, 34.9), (543.1, 39.3), (538.8, 42.2), (534.9, 45.4), (528, 52.6),
          (522.4, 61.1), (518.3, 70.4), (516.9, 75.2), (516.6, 142.4), (514.5, 150), (512, 154.4), (509, 158.1), (495.9, 170.8)]

# south shoulder of C9: the same without the step it had at its end
C9_SHOULDER = [(72.9, 556.5), (72.9, 556.7), (73.6, 557.1), (73.7, 557.1), (453.9, 189.4), (468.2, 172.5), (468.3, 172.4), (467.9, 171.8), (467.2, 172.6), (453.8, 187), (450.6, 189.7),
               (74, 551.6), (74, 551.8), (74.3, 552.3), (74.5, 552.9), (74.6, 553.5), (74.5, 554.1), (74.2, 555.2)]

# middle lines, and on C9 the place d = START + t for t metres along its straight
C9_WAY = [(507.2, 29), (507.2, 60), (507.2, 90), (507.2, 116), (507, 140.4), (506.4, 150), (503.6, 158.4), (495.2, 166.4), (484, 177), (292.8, 360), (76.1, 567.6), (60, 583)]
C81_WAY = [(-1368, 369), (-1395, 370), (-1495, 395), (-1570, 414.5), (-1645, 435), (-1682.5, 447), (-1701.5, 461.5), (-1722.6, 500), (-1740.6, 530.8), (-1765.8, 574), (-1787.4, 611), (-1798, 620.5),
           (-1810.8, 624.5), (-1826, 623)]
BRANCH_WAY = [(-1610, 436), (-1596.8, 465.8), (-1589, 492), (-1577, 534), (-1568, 569), (-1559.4, 598)]
STRAIGHT = 10, (494.9, 166.3)

# C9. Lanes and patches: from, to (t), sides (s), tint
C9_TONES = [(-60, 113.5, 0, 7.4, (105, 102, 98)), (-34, 47, 7.4, 13, (112, 109, 104)), (47, 210, -13, -.2, (123, 118, 109)), (113.5, 210, 0, 7.4, (111, 107, 102)), (210, 271, -7.6, 7.4, (105, 102, 98)),
            (250, 271, 7.4, 13, (109, 106, 101)), (205, 271, -13, -7.6, (111, 108, 102)), (300, 400, -3.2, 3, (112, 109, 104)), (452, 545, -2.6, 2.8, (113, 109, 103))]
SLAB, ROAD, OPEN = (91.2, 116.1), (436, 442.6), [(27, 36.5), (80, 116.4), (433, 449.5)]             # x: pale concrete by the holding position, perimeter road, where there is no kerb
KERB, SAER_KERB = .75, (564.8, 565.6)                                          # wide; and the one that separates it from the SAER (x)
C9_DARK = [(-10.4, .5), (-6.4, .6), (-4.4, 1.1), (-2.2, .5), (1.6, 1.2), (3.6, .6), (5.6, .8), (9.4, .5)]
C9_LIGHT = [(-8.6, .8), (-3.4, .6), (2.6, .5), (8.2, .7), (10.8, .6)]
C9_ACROSS = [(47, -12.2, -.2), (113.5, 0, 5.6), (210, -7.6, -.2), (271, -12.2, 12.2), (438.5, -7, 0), (571, -12, -8)]                                  # joints across: t, from and to (s)
C9_JOINTS = [[(478.5, 37), (536, 37)], [(533.6, 42), (530, 31.2)], [(477.8, 39.6), (478.4, 31)], [(513.4, 88.8), (514.2, 37)]]
C9_STAINS = [(69, -1.8, .3), (70.3, -1.9, .35), (73.3, -1.9, .5), (71.8, -3.7, .4), (71.4, -5.7, .5), (74, -.8, .25)]                                          # t, s, radius
C9_TRACKS = [[(238.5, .5), (236.5, -4.6), (234.6, -8.7), (233.4, -12.2)], [(255, -3.8), (256.4, -6.8), (258.4, -9.8), (260.4, -12.3)]]

MOUTH = curve([(499, 91), (499, 75), (497, 65), (494, 56), (486, 45), (475, 36), (466, 31.5)]) + curve([(541, 33), (533, 39), (524, 50), (518, 60), (515, 70), (514, 91)])       # darker, between its edge lines

# C81 and its branch
C81_DARK = [(-6.2, .6), (-3.4, .9), (-1, .5), (2.2, .9), (4.8, .6), (7, .5)]
C81_LIGHT = [(-4.9, 1), (-2.2, .7), (.6, .9), (3.6, .8), (6, .7)]
C81_TONES = [([(-1556, 398), (-1536, 392.5), (-1536, 412.5), (-1556, 418)], (125, 119, 109)), ([(-1535.8, 392), (-1497, 382), (-1497, 402), (-1535.8, 412.5)], (109, 104, 96)),
             ([(-1749.6, 525.4), (-1732.5, 534.8), (-1730.2, 531.7), (-1747.8, 521.4)], (132, 126, 115)), ([(-1599, 497.7), (-1578, 491), (-1579, 486), (-1599, 491.8)], (132, 126, 115))]
BARS = [[(-1395.2, 354), (-1395.2, 380)], [(-1749.6, 525.4), (-1732.5, 534.8)], [(-1747.8, 521.4), (-1730.2, 531.7)], [(-1599, 497.7), (-1578, 491)], [(-1599, 491.8), (-1579, 486)]]

# C8: lanes from side to side (a), and joint across
C8_DARK, C8_LIGHT = [(-1371.8, -1367.4), (-1354.4, -1350.2)], [(-1361.6, -1356.2), (-1349, -1346.8)]
C8_JOINT = 100.4

# PE7, read on a view of 17 cm a point
VIEW = -1400, 535, .17
PE7_DARK = [[(80, 255), (590, 265), (590, 300), (480, 300), (480, 420), (258, 405), (258, 300), (80, 290)], [(530, 405), (840, 408), (840, 445), (600, 455), (530, 440)], [(80, 578), (420, 585), (420, 645), (80, 638)],
            [(835, 235), (1155, 240), (1155, 310), (835, 305)], [(450, 515), (620, 518), (620, 560), (450, 556)], [(1110, 130), (1155, 90), (1157, 372), (1136, 372)]]
PE7_BAND = [(80, 435), (480, 442), (530, 480), (80, 470)]
PE7_LIGHT = [[(85, 110), (1150, 125), (1150, 160), (85, 145)], [(545, 575), (620, 578), (600, 700), (545, 690)], [(700, 312), (830, 314), (820, 370), (740, 370)], [(186, 168), (216, 168), (210, 252), (184, 252)],
             [(182, 484), (212, 484), (208, 574), (180, 574)]]
PE7_STAINS = [(412, 227, 3), (560, 231, 4), (490, 228, 3), (497, 228, 2), (263, 222, 4), (692, 594, 5), (792, 589, 5), (851, 592, 6), (840, 413, 3), (963, 437, 3), (250, 582, 3), (272, 582, 3)]
PE7_LINE = [(88, 80), (1152, 97)]                                              # pale line in front of the hangar
PE7_RINGS = [(145, 220, 52), (145, 220, 32), (142, 357, 51), (142, 357, 30), (140, 490, 50), (140, 490, 26)]             # old marks, almost gone
PE7_WHEEL = 140, 490, 50
PE7_SHAPES = [[(115, 640), (167, 688), (127, 745), (75, 690)], [(86, 703), (113, 668), (125, 719)], [(133, 346), (155, 346), (155, 364), (133, 364)]]

# platform of the INTA hangar and west one
PAD_JOINTS = [[(-1582.4, 603.2), (-1535, 590.5)], [(-1534, 686.2), (-1558.8, 597.7)]]
WEST_JOINTS = [[(-1859.3, 602.8), (-1845.4, 598.7)], [(-1856.2, 607.3), (-1849, 594.7)], [(-1848, 642.5), (-1849.2, 636.5)]]
WEST_DARK = [[(-1845, 642), (-1833, 638.5), (-1834, 634), (-1846, 637.5)]]


class Way:
    """The middle line of a taxiway, to place things along it."""

    def __init__(self, points):
        self.line = LineString(curve(list(LineString(points).segmentize(20).coords), 8))      # points far apart would make it swing

    def at(self, d, s):
        p, q = self.line.interpolate(max(0, d - .6)), self.line.interpolate(d + .6)
        u, v, size = q.x - p.x, q.y - p.y, math.hypot(q.x - p.x, q.y - p.y)
        m = self.line.interpolate(d)
        return m.x + v / size * s, m.y - u / size * s

    def band(self, d0, d1, s0, s1, step=3):
        n = max(1, math.ceil((d1 - d0) / step))
        ds = [d0 + (d1 - d0) * k / n for k in range(n + 1)]
        return Polygon([self.at(d, s0) for d in ds] + [self.at(d, s1) for d in ds[::-1]]).buffer(0)

    def streaks(self, places, d0, d1, rnd, fine):
        """Those of streaks(), thrown straight and then laid along the taxiway, with its bends."""
        flat = streaks(places, d0, d1, rnd, lambda d, s: (d, s), fine)
        out = Polygon()
        for g in getattr(flat, "geoms", [flat]):                                 # two that touch in a bend would close a hole
            g = Polygon([self.at(*c) for c in g.segmentize(3).exterior.coords]).buffer(0)
            out = out.union(g.difference(out.buffer(.12)))
        return out


def seen(points):
    return [(VIEW[0] + VIEW[2] * p, VIEW[1] - VIEW[2] * q) for p, q in points]


def thin(line, wide=.12):
    return LineString(line).buffer(wide / 2, cap_style="flat")


def apron_text(s, group):
    return re.search(r'<Apron [^>]*groupIndex="%d" .*?</Apron\s*>' % group, s, re.S)[0]


def repaint(s):
    """Colour of the aprons of the file, and the end of C9 with its west side in its place."""
    for group, ((surface, tiling), rgb) in LOOKS.items():
        old = apron_text(s, group)
        head, rest = old[:old.index(">") + 1], old[old.index(">") + 1:]
        guid = re.search(r'surface="(\{%s[^"]*)"' % surface, s)[1]
        head = re.sub(r' surface="[^"]*"', f' surface="{guid}"', head)
        head = re.sub(r' tiling="[^"]*"', f' tiling="{tiling:.6f}"', head)
        paint = '<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % rgb
        if "<Coloration" in rest:
            rest = re.sub(r"<Coloration [^>]*/>", paint, rest)
        else:
            space = re.match(r"\s*", rest)[0]
            rest = space + paint + rest
        s = s.replace(old, head + rest)
    for group, points in ((1563, C9_END), (3102, C9_SHOULDER)):
        old = apron_text(s, group)
        vertex = re.search(r'[ \t]*<Vertex [^>]*/>\r?\n', old)[0]
        new = "".join(re.sub(r'lat="[^"]*" lon="[^"]*"', 'lat="%.14f" lon="%.14f"' % latlon((a + HALF, x)), vertex) for a, x in points)
        first, last = old.index(vertex), old.index("\n", old.rindex("<Vertex")) + 1
        s = s.replace(old, old[:first] + new + old[last:])
    return s


def saer_pad(s):
    """The concrete of the SAER and its plates, that nothing here may cover."""
    pads, plates = [], []
    for text in re.findall(r"<Apron .*?</Apron\s*>", s, re.S):
        head = text[:text.index(">")]
        if 'groupIndex="10"' in head or 'displayName="SAER concrete"' in head:
            pads.append(text)
        elif re.search(r'displayName="(SAER|CLAEX) plate border"', head):
            plates.append(text)
    shape = lambda t: Polygon(outline(re.sub(r'groupIndex="\d+"', 'groupIndex="0"', t, count=1), 0)).buffer(0)
    return unary_union([shape(t) for t in pads]), unary_union([shape(t) for t in plates]).buffer(.05)


def c9(s, rnd, pad, plates):
    way = Way(C9_WAY)
    start = way.line.project(Point(STRAIGHT[1])) - STRAIGHT[0]
    shape = unary_union([Polygon(outline(s, g)).buffer(.03) for g in (1563, 4020, 3101, 3102, 3103, 5001)]).difference(pad).buffer(.2).buffer(-.25)
    shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
    slab = box(480, SLAB[0], 530, SLAB[1]).intersection(shape.buffer(-.1))
    road = box(0, ROAD[0], 400, ROAD[1]).intersection(shape)
    kerb = shape.difference(shape.buffer(-KERB)).difference(unary_union([box(-100, lo, 700, hi) for lo, hi in OPEN] + [pad.buffer(3)]))
    border = box(45, SAER_KERB[0], 107, SAER_KERB[1]).intersection(unary_union([shape, pad.intersection(box(45, 560, 90, 570))])).difference(plates)
    beyond = shape.intersection(box(0, SAER_KERB[1], 200, 600)).difference(plates)
    inner = shape.buffer(-KERB).difference(unary_union([slab, road, plates, box(0, SAER_KERB[0], 200, 600)]))
    tones = {}
    for t0, t1, s0, s1, rgb in C9_TONES:
        tones.setdefault(rgb, []).append(way.band(start + t0, start + t1, s0, s1).difference(box(400, 0, 600, SLAB[1])))
    end = start + 575
    joints = [thin([way.at(start + t, s0), way.at(start + t, s1)], .16) for t, s0, s1 in C9_ACROSS] + [thin(line) for line in C9_JOINTS]
    middle = substring(way.line, 2, end).buffer(.07, cap_style="flat").difference(slab)
    tracks = [thin(curve([way.at(start + t + move, side) for t, side in line]), .22) for line in C9_TRACKS for move in (0, 1.7)]
    lanes = lambda places, fine: way.streaks(places, 4, end, rnd, fine)
    return [*[(f"C9 lane {k + 1}", look(STONE, rgb, TONE), whole(unary_union(p).intersection(inner), .5)) for k, (rgb, p) in enumerate(tones.items())],
            ("C9 mouth", look(DARK, (62, 62, 63), TONE, 36), one(Polygon(MOUTH).intersection(inner))),
            ("C9 slab", look(STONE, (150, 143, 132), TONE), one(slab)),
            ("C9 slab joint", look(DARK, JOINTS, JOINT, 50), one(thin([(507.2, 91.2), (507.2, 116.1)], .1))),
            ("C9 kerb", look(STONE, (152, 145, 134), TONE), whole(kerb.difference(beyond.buffer(.02)).union(border), .1)),
            ("C9 SAER side", look(STONE, (123, 123, 123), TONE), one(beyond)),
            ("C9 road", look(DARK, (78, 80, 82), TONE), one(road)),
            ("C9 road sides", look(STONE, (140, 134, 124), JOINT), whole(unary_union([box(0, x - .12, 400, x + .12) for x in (ROAD[0] + .2, ROAD[1] - .2)]).intersection(road), .1)),
            ("C9 dark streaks", look(DARK, SHADE, STREAK, 24), whole(lanes(C9_DARK, (18, -11, 11)).intersection(inner), .05)),
            ("C9 light streaks", look(STONE, LIGHT, STREAK, 22), whole(lanes(C9_LIGHT, (8, -11, 11)).intersection(inner), .05)),
            ("C9 joints", look(DARK, JOINTS, JOINT, 120), whole(unary_union(joints + [middle]).intersection(shape).difference(unary_union([road, plates, beyond, border])), .02)),
            ("C9 tyre tracks", look(DARK, JOINTS, STREAK, 85), whole(unary_union(tracks).intersection(shape), .02)),
            ("C9 stains", look(DARK, (44, 40, 37), JOINT, 130), one(unary_union([Point(way.at(start + t, side)).buffer(r, 3) for t, side, r in C9_STAINS])))]


def c81(s, rnd, c8):
    main = unary_union([Polygon(outline(s, g)).buffer(.03) for g in (1561, 4021, 4023)]).difference(unary_union([c8, Polygon(outline(s, 1562)).buffer(0)]))
    main = max(getattr(main, "geoms", [main]), key=lambda g: g.area).buffer(-.2)
    branch = Polygon(outline(s, 4022)).buffer(0).difference(Polygon(outline(s, 331)).buffer(0))
    branch = max(getattr(branch, "geoms", [branch]), key=lambda g: g.area).buffer(-.2)
    a, b = Way(C81_WAY), Way(BRANCH_WAY)
    lanes = lambda places, fine: unary_union([a.streaks(places, 0, a.line.length, rnd, fine).intersection(main),
                                              b.streaks(places, 0, b.line.length, rnd, fine).intersection(branch.difference(main.buffer(.3)))])
    both = main.union(branch)
    tones = {}
    for points, rgb in C81_TONES:
        tones.setdefault(rgb, []).append(Polygon(points))
    return [*[(f"C81 patch {k + 1}", look(STONE, rgb, TONE), one(unary_union(p).intersection(both))) for k, (rgb, p) in enumerate(tones.items())],
            ("C81 dark streaks", look(DARK, SHADE, STREAK, 26), whole(lanes(C81_DARK, (14, -8, 8)), .05)),
            ("C81 light streaks", look(STONE, LIGHT, STREAK, 30), whole(lanes(C81_LIGHT, (6, -8, 8)), .05)),
            ("C81 bars", look(DARK, JOINTS, JOINT, 190), one(unary_union([thin(line, .28) for line in BARS]).intersection(both)))]


def c8_pe7(s, rnd, plates):
    c8, asphalt = Polygon(outline(s, 1560)).buffer(0), Polygon(outline(s, 4027)).buffer(0)
    pe7 = Polygon(outline(s, 1564)).buffer(0)
    concrete = c8.difference(asphalt.buffer(.02)).difference(pe7).buffer(-.05)
    lanes = lambda sides: unary_union([box(lo, 60, hi, 381) for lo, hi in sides]).intersection(concrete)
    inside = pe7.buffer(-.1).difference(plates)
    at = lambda shapes: whole(unary_union([Polygon(seen(p)).buffer(0) for p in shapes]).intersection(inside), .5)
    side = VIEW[2]
    stains = [Point(seen([(p, q)])[0]).buffer(r * side, 2) for p, q, r in PE7_STAINS]
    # every ring is left open by a hair, and the spokes do not reach them: a closed one would need a slit
    opened = lambda ring: ring.buffer(.13).difference(ring.interpolate(.4).buffer(.2))
    rings = [opened(Point(seen([(p, q)])[0]).buffer(r * side, 12).exterior) for p, q, r in PE7_RINGS] + [opened(Polygon(seen(p)).exterior) for p in PE7_SHAPES]
    p, q, r = PE7_WHEEL
    spokes = [thin(seen([(p + k * math.cos(math.radians(turn)), q + k * math.sin(math.radians(turn))) for k in (r * .56, r * .95)]), .25) for turn in range(0, 360, 30)]
    return [("C8 dark lanes", look(DARK, SHADE, TONE, 26), whole(lanes(C8_DARK), .5)),
            ("C8 light lanes", look(STONE, (172, 162, 148), TONE, 70), whole(lanes(C8_LIGHT), .5)),
            ("C8 dark streaks", look(DARK, SHADE, STREAK, 22), whole(streaks([(-1368.6, .6), (-1364, .5), (-1355.4, .4), (-1351.8, .8)], 60, 381, rnd, fine=(10, -1370, -1347)).intersection(concrete), .05)),
            ("C8 asphalt streaks", look(DARK, (60, 60, 61), STREAK, 60), whole(streaks([], 34, 60, rnd, fine=(18, -1371, -1346)).intersection(asphalt.buffer(-.1)), .05)),
            ("C8 joint", look(DARK, JOINTS, JOINT, 120), one(box(-1372, C8_JOINT - .08, -1346, C8_JOINT + .08).intersection(concrete))),
            ("PE7 dark patches", look(DARK, SHADE, TONE, 24), at(PE7_DARK)),
            ("PE7 band", look(DARK, SHADE, TONE, 44), at([PE7_BAND])),
            ("PE7 light patches", look(STONE, (176, 166, 151), TONE, 75), at(PE7_LIGHT)),
            ("PE7 stains", look(DARK, (44, 40, 37), JOINT, 120), one(unary_union(stains).intersection(inside))),
            ("PE7 old marks", look(STONE, (184, 176, 162), STREAK, 110), whole(unary_union([thin(seen(PE7_LINE), .35)] + rings + spokes).intersection(inside), .01))]


def pads(s):
    inta, west = Polygon(outline(s, 331)).buffer(-.1), Polygon(outline(s, 1562)).buffer(-.05)
    return [("INTA platform joints", look(DARK, JOINTS, JOINT, 125), one(unary_union([thin(line, .18) for line in PAD_JOINTS]).intersection(inta))),
            ("West platform patch", look(DARK, SHADE, TONE, 28), one(unary_union([Polygon(p) for p in WEST_DARK]).intersection(west))),
            ("West platform joints", look(DARK, JOINTS, JOINT, 105), one(unary_union([thin(line, .16) for line in WEST_JOINTS]).intersection(west)))]


def aprons(s):
    """By zone: direction of its grain and its aprons."""
    rnd = random.Random(9)
    pad, plates = saer_pad(s)
    c8 = unary_union([Polygon(outline(s, g)).buffer(.03) for g in (1560, 1564, 4027)])
    parts = [(HEADING + 270 - 46.7, c9(s, rnd, pad, plates)), (HEADING + 270 - 75, c81(s, rnd, c8)), (HEADING + 270, c8_pe7(s, rnd, plates) + pads(s))]
    for _, part in parts:
        for name, _, p in part:
            assert Polygon(p).is_valid, name
    return parts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = repaint(clean(s, TAG))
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
