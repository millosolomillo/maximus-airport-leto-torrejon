"""Give taxiway C6 the look it has now in LETO.xml: colour of its concrete and joints, and asphalt shoulders with their faded repairs.

Read on recent aerial imagery, used only as a reference. The colours are relative to those of the main apron beside it, as seen in the simulator.
The outlines are the ones of the aprons already in the file (`CONCRETE`, `SHOULDERS`), which stay below. The edge of the repairs is uneven at
random, always the same; their place, size and tone are read one by one.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). It can be run again: what it
wrote before is replaced.

    python reference/tools/c6.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

import numpy as np
from contourpy import contour_generator
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from letoxml import XML_PATH
from main_apron import SLAB, whole
from old_area import DARK, STONE, TAXIWAY, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert

TAG, FIRST_GROUP = "TWY C6", 10801
CONCRETE = 12                                                       # group index of the apron with the shape of C6
SHOULDERS = {1547: 2, 1088: 2, 1: 2, 3104: -5, 3105: -5, 3106: -5, 3107: -5, 3109: -5, 4026: -5}        # its asphalt, and the priority to be above it
CORNER = 3127                                                       # asphalt of the corner with C4
# asphalt of the corner with C3, that follows the edge line up to there: 1 ended in a straight cut
BEND = [(-1125, -283), (-1129.6, -288.5), (-1130.1, -293), (-1129.9, -296.4), (-1129.7, -297.6), (-1113, -298.5), (-1114.2, -297), (-1114.2, -291)]
LANE, GREY, REPAIR, TAR, LAMP = TAXIWAY, (122, 117, 118), (80, 74, 80), (40, 34, 34), (166, 163, 155)
PAD = [(-2397.5, -328.3), (-2359.5, -328.3), (-2359.5, -341.5), (-2397.5, -341.5)]                      # old concrete, warmer
TRENCH = [(-1281.7, -313.3), (-1277.7, -313.3), (-1277.7, -339.5), (-1281.7, -339.5)]
# joints of the asphalt, sealed with tar: x, from a, to a
SEALS = [(-297, -2464, -1951), (-301.3, -2497, -1951), (-332, -2346, -1805), (-335.7, -2346, -2110), (-337, -1948, -1805),
         (-297.6, -1845, -1764), (-301.8, -1845, -1762), (-302.6, -1760, -1424), (-307.3, -1760, -1424), (-304.5, -1322, -1228), (-308.6, -1322, -1250),
         (-301.4, -1112, 408), (-305.2, -1112, 408), (-308.7, -1100, 408), (-299.2, 419, 448), (-304, 419, 455), (-308, 419, 455)]
# repairs: from a, to a, from x, to x. Dark ones, and those that the sun has bleached
DARK_REPAIRS = [(-1822, -1815, -303, -293), (-1766, -1760, -311, -293), (-1438, -1422.5, -307.5, -298), (-1324, -1303, -301, -293.5), (-1261, -1226, -313.5, -306.5),
                (-1131, -1119.5, -303, -282), (-1095.5, -1091.5, -310.5, -303), (449, 452.5, -305, -295),
                (-606.2, -595.2, -301.1, -298.1), (-602.2, -592.7, -305.6, -301.1), (-609.7, -589.7, -309.1, -305.8), (-609.2, -591.7, -312.8, -309.1), (-594.2, -588.2, -305.6, -302.6), (-590.2, -586.2, -309.1, -303.1),
                (-398, -375, -312, -305.3), (-273, -256, -303.5, -297.7), (-268, -257, -312, -302),
                (-208, -100, -305, -301.6), (-13, 0, -312, -297.6), (287, 394, -311.8, -308.7), (391, 409, -312, -305.4), (408, 418, -312.4, -297.6), (-866.2, -853.7, -301.6, -298.1), (-863.7, -853.2, -309.1, -301.6), (-873.2, -852.7, -311.1, -309.1), (-863.2, -855.7, -312.9, -310.6),
                (-1962, -1952.5, -341, -328.5), (-2272, -2259, -335.5, -332), (-2350, -2347.6, -335, -328.3)]
OLD_REPAIRS = [(-1848, -1843.5, -297, -292), (-1778, -1774, -302, -295), (-1641, -1633, -312, -302), (-1608, -1596, -310.5, -304), (-1512, -1490, -308, -303), (-1273, -1259, -312, -298),
               (-1252, -1237, -303, -297.5), (-1124, -1100, -313.3, -304.5), (-1120, -1114, -303.5, -290), (-1108, -1096, -304, -299), (452, 464, -313, -303), (463, 479, -314, -287), (476, 489, -308, -271), (486, 496, -298, -263), (-1029, -1025, -312.4, -297.4), (-1024, -981, -301.5, -297.4), (-960, -950, -311, -303), (-935, -905, -305, -301.6),
               (-925, -895, -309.5, -307), (-840, -832, -307.5, -304.5), (-809, -793, -307, -304.6), (-790, -786, -305, -302), (-776, -772, -300.7, -298), (-772, -750, -305, -301.6),
               (-757, -749, -301, -298), (-630.7, -621.2, -305.6, -302.1), (-615.7, -611.7, -309.6, -306.1), (-586.2, -577.2, -309.1, -307.1), (-562.2, -525.2, -309.1, -305.9), (-556.7, -550.2, -305.6, -302.6), (-882.2, -864.2, -309.1, -305.6), (-875.2, -870.2, -305.1, -302.6), (-853.2, -840.2, -309.1, -305.6), (-848.2, -844.2, -305.1, -303.6),
               (-528, -517, -311.5, -307.6),
               (-460, -452, -308.5, -304.6), (-322, -308, -310, -305.5), (-256, -243, -303.5, -301.6), (-216, -206, -309, -305.5), (-137, -126, -309, -305.5), (-44, -28, -304.6, -303),
               (-29, -26, -303, -298), (-18, -10, -310, -304), (0, 5, -309, -303), (10, 20, -304.6, -302), (20, 48, -305, -302), (32, 52, -308.5, -306), (71, 82, -305, -302),
               (112, 127, -305, -301.6), (169, 182, -305, -301.6), (186, 191, -308.6, -307), (231, 250, -305, -301.8), (292, 298, -309, -302), (304, 311, -305, -301.6),
               (376, 392, -309, -306.5), (388, 393, -300.6, -298), (419, 450, -305.2, -302.8), (-2258, -2228, -335.4, -332.3), (-2275, -2271, -331, -328.3), (-2128, -2122, -297, -292.6),
               (-2402, -2345, -296.6, -292.4), (-2045, -2020, -301.2, -297.2), (-1813, -1810, -340, -336.5)]
# dark repairs of the concrete, with square edges
PATCHES = [(-1725, -1704, -324.5, -317.5), (-1704, -1697.5, -323.5, -320.8), (-1726, -1720, -330.5, -325.8), (-1691, -1689, -325, -317.5), (-1683, -1673.5, -325, -319), (-1673.5, -1651, -321, -319.6),
           (-1668, -1666.4, -325, -321), (-1660, -1658.4, -325, -321)]
# concrete bases of the edge lights
LAMPS = ([(-366 + 58.45 * k, -301.7) for k in range(-12, 15) if k != 14] + [(270, -301.7), (453, -301)] + [(a, -301.7) for a in (-1781, -1770, -1759, -1747, -1689, -1652, -1631, -1573, -1515, -1457, -1437)]
         + [(a, -301.3) for a in (-2452.2, -2418.6, -2410.7, -2400.2, -2389.5, -2379, -2368.2, -2357.6, -2346.9, -2319.2, -2303.6, -2271, -2210.5, -2150, -2089.7, -2029.3, -1969.2)]
         + [(a, -331.6) for a in (-2452.2, -2418.5, -2304, -2271, -2210.5, -2150, -2089.7, -2029.3, -1969.2, -1908.8, -1848.3, -1821)] + [(-1303, -301.7), (-1273, -301.7), (-1248, -302)])
# slabs across, 1.4 x 2.8 m, just before and after the junctions (bases of signs, it seems), and which of the square ones are pits, with a dark hole
SLABS = [(-2421.2, -301.3), (-2335.9, -301.5), (-2422, -332.2), (-2337, -331.8), (-1826.5, -332)]
PITS = [(-2418.6, -301.3), (-2319.2, -301.3), (-2418.5, -331.6), (-1821, -331.6)]
# concrete beside the asphalt of the north-west edge that is not there: asphalt up to the lane
GAP = box(-2496.5, -307.5, -1951, -302.5)


def outline(s, group):
    """Corners of an apron of the file, in metres."""
    text = re.search(r'<Apron [^>]*groupIndex="%d".*?</Apron\s*>' % group, s, re.S)[0]
    (la0, lo0), h = latlon((HALF, 0)), math.radians(HEADING)
    out = []
    for la, lo in re.findall(r'<Vertex lat="([-\d.]+)" lon="([-\d.]+)"', text):
        e, n = (float(lo) - lo0) * 84771.9, (float(la) - la0) * 111044.2
        out.append((e * math.sin(h) + n * math.cos(h), n * math.sin(h) - e * math.cos(h)))
    return out


def edge_lights(s):
    """Places of the edge lights of the file, in metres."""
    (la0, lo0), h = latlon((HALF, 0)), math.radians(HEADING)
    out = []
    for block in re.findall(r"<ApronEdgeLights.*?</ApronEdgeLights\s*>", s, re.S):
        for la, lo in re.findall(r'<Vertex lat="([-\d.]+)" lon="([-\d.]+)"', block):
            e, n = (float(lo) - lo0) * 84771.9, (float(la) - la0) * 111044.2
            out.append((e * math.sin(h) + n * math.cos(h), n * math.sin(h) - e * math.cos(h)))
    return out


def groups(name, style, parts, inside, count):
    parts = sorted((q for p in parts for g in [p.intersection(inside)] for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > .1), key=lambda p: p.bounds[0])
    out = []
    size = np.cumsum([0] + [len(q.exterior.coords) + sum(len(r.coords) for r in q.interiors) for q in parts])        # shared out by points
    for k in range(count):
        g = unary_union([q for q, before in zip(parts, size) if k <= before * count / size[-1] < k + 1])
        if g.is_empty:
            continue
        if "repairs" in name:                                       # a slit 8 mm wide opens every bare spot, since an apron cannot have holes
            tops = [max(r.coords, key=lambda c: c[1]) for q in getattr(g, "geoms", [g]) for r in q.interiors]
            g = g.difference(unary_union([box(a - .004, x - .03, a + .004, x + 60) for a, x in tops]))
        out.append((name, style, whole(g, .05)))
    return out


def stained(seed, dark=DARK_REPAIRS, old=OLD_REPAIRS):
    """The repairs, as the ground where the tar passes each of three thicknesses. It was spread by hand and has worn off unevenly."""
    rng, cell = np.random.default_rng(seed), .16
    out = [[], [], []]
    boxes = [(b, .95) for b in dark] + [(b, .6) for b in old]
    near = unary_union([box(b[0] - 2, b[2] - 1.5, b[1] + 2, b[3] + 1.5) for b, _ in boxes])
    for part in near.geoms:                                         # each group of repairs on its own
        a0, x0, a1, x1 = part.bounds
        n, m = int((a1 - a0) / cell) + 1, int((x1 - x0) / cell) + 1
        a, x = a0 + cell * np.arange(n), x0 + cell * np.arange(m)
        noise = lambda size: (lambda g: g / g.std())(gaussian_filter(rng.standard_normal((m, n)), size / cell, mode="nearest"))
        thick = np.zeros((m, n))
        for (b0, b1, y0, y1), strength in sorted(boxes, key=lambda b: b[1]):
            thick[np.ix_((x > y0) & (x < y1), (a > b0) & (a < b1))] = strength
        # the corners are round and the edges soft, and they wander
        thick = gaussian_filter(np.maximum(thick, 0), .5 / cell)
        rows, cols = np.mgrid[0:m, 0:n]
        thick = map_coordinates(thick, [rows + (noise(1.2) * .34 + noise(.4) * .16) / cell, cols + (noise(1.4) * .8 + noise(.4) * .25) / cell], order=1)
        seam = np.zeros(m)
        for y, s0, s1 in SEALS:                                     # more of it by the joints
            if s0 < a1 and s1 > a0:
                seam = np.maximum(seam, np.exp(-((x - y) / .45) ** 2))
        thick = thick * (1 + .22 * seam[:, None] + .24 * noise(.9) + .18 * noise(.34))
        thick[[0, -1], :] = thick[:, [0, -1]] = 0
        for level, limit in enumerate((.24, .5, .82)):
            rings = [Polygon([(a0 + cell * q[0], x0 + cell * q[1]) for q in line]) for line in contour_generator(z=thick).lines(limit) if len(line) > 5]
            solid = None
            for g in sorted((r.simplify(.07).buffer(0) for r in rings if r.area > .35), key=lambda g: -g.area):
                solid = g if solid is None else solid.symmetric_difference(g)              # a ring in another is a bare spot
            if solid is not None:
                out[level] += [g for g in getattr(solid, "geoms", [solid]) if g.geom_type == "Polygon" and g.area > .35]
    return out


def aprons(s):
    rnd = random.Random(6)
    lane = Polygon(outline(s, CONCRETE))
    out = [("concrete", look(STONE, LANE, 2), outline(s, CONCRETE)), ("pad", look(STONE, (149, 139, 122), 2), PAD), ("trench", look(STONE, (158, 153, 143), 4), TRENCH)]
    black = {level: [] for level in set(SHOULDERS.values())}
    for group, level in SHOULDERS.items():
        p = outline(s, group)
        if level > 0:                                               # the concrete goes over the edge of the asphalt
            p = Polygon(p).buffer(0)
            if group == 1:
                p = p.union(Polygon(BEND)).buffer(.01).buffer(-.01)
            p = one(p.union(p.buffer(.4).intersection(lane.buffer(.4))).difference(lane))        # and no slit is left between them
        out.append(("asphalt", look(DARK, GREY, level), p))
        black[level].append(Polygon(p))
    corner = one(Polygon(outline(s, CORNER)).buffer(0).difference(unary_union(black[2] + [lane])))
    out.append(("asphalt", look(DARK, GREY, 2), corner))
    black[2].append(Polygon(corner))

    def wavy(x, a0, a1):
        """A sealed joint: it is poured by hand, so neither its line nor its width is exact."""
        n = max(2, round((a1 - a0) / 9))
        at = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
        middle, half = [x + rnd.uniform(-.05, .05) for _ in at], [rnd.uniform(.14, .2) for _ in at]
        return Polygon([(a, m - h) for a, m, h in zip(at, middle, half)] + [(a, m + h) for a, m, h in zip(at, middle, half)][::-1])

    lights = edge_lights(s)
    lamps = [min(lights, key=lambda q: abs(q[0] - a) + abs(q[1] - x)) for a, x in LAMPS]
    lamps = [q if abs(q[0] - a) < 5 and abs(q[1] - x) < 2.5 else (a, x) for q, (a, x) in zip(lamps, LAMPS)]           # with its light in the middle
    seals = [wavy(*q) for q in SEALS]
    seals.append(lane.buffer(.27).intersection(box(-1734, -315, 466, -311)).difference(lane))                  # where the asphalt meets the concrete
    gap = one(GAP.difference(unary_union(black[-5] + [lane])).buffer(-.02).buffer(.03))
    out.append(("asphalt", look(DARK, GREY, -5), gap))
    black[-5].append(Polygon(gap))
    stains = stained(6)
    for level, parts in black.items():
        zone = unary_union(parts).difference(lane).intersection(box(-2496, -400, 600, -200))              # further west they go under PE8
        n = 5 if level > 0 else 2
        for k, (part, opacity) in enumerate(zip(stains, (70, 105, 120))):              # one over another: they are not equally dark, nor is their edge sharp
            out += groups("repairs %d" % (k + 1), look(DARK, REPAIR, level + 1 + k, opacity), part, zone, (6, 9, 8)[k] if level > 0 else 2)
        out += groups("tar", look(DARK, TAR, level + 4 if level > 0 else -1, 245), seals, zone, 3)
        out += groups("lamp bases", look(STONE, LAMP, level + 5 if level > 0 else 0), [box(a - .97, x - .97, a + .97, x + .97) for a, x in lamps] + [box(a - .7, x - 1.4, a + .7, x + 1.4) for a, x in SLABS], zone, 2)
        out += groups("pits", look(DARK, (52, 47, 44), level + 6 if level > 0 else 1), [box(a - .36, x - .36, a + .36, x + .36) for a, x in PITS], zone, 1)
    out += groups("patches", look(DARK, (100, 96, 102), 4), [box(a, x, b, y) for a, b, x, y in PATCHES], lane, 1)
    # joints of the concrete, as dark as they are in the imagery, and a slab every 7.62 m at the north-east end
    for name, opacity, lines in (("joints along", 175, [(x, -412, 505) for x in (-319.3, -320.3, -324.1, -328, -328.9)]),
                                 ("faint joints", 105, [(-325.9, -1600, 505), (-335.6, -1560, 505), (-331.8, -412, 505)])):
        out += groups(name, look(DARK, (36, 31, 26), 4, opacity), [box(a, x - .065, b, x + .065) for x, a, b in lines], lane, 1)
    across = [box(3 + SLAB * k - .05, -331.8, 3 + SLAB * k + .05, -319.3) for k in range(-54, 66)]
    out += groups("joints across", look(DARK, (36, 31, 26), 5, 145), across, lane, 1)
    for name, style, p in out:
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
    flat = aprons(s)
    marks = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    s = insert(s, nl, TAG, FIRST_GROUP, HEADING, lambda p: latlon((p[0] + HALF, p[1])), flat, [])
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
