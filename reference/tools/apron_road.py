"""Paint the road for vehicles along the south edge of the main apron in LETO.xml, 2.9 km: lines, give way and stop marks, chequers.

Everything was measured on recent aerial imagery and moved to where the ground photo has it: 0.4 m for most of the road, up to 3 m at the
north-east end, where the imagery itself is displaced. The lanes are 5 m wide; the traffic keeps to the right. Only what is seen there is drawn.
The lines of the simulator are not used here: its dashes are several metres long and these are 0.6 m, one every 1.15 m. All of it is worn.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). Marks that look the same are one
shape, joined by lines 6 mm wide that run under the painted lines. It can be run again: what it wrote before is replaced.

    python reference/tools/apron_road.py [--xml PATH] [--write]
"""
import argparse

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import no_entry
from letoxml import XML_PATH
from old_area import DARK, STONE, each, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert

TAG, FIRST_GROUP = "Service road", 10401
LINE, DASH, MARK = 11, 12, 13                                       # above the pavement, that has priority 0 and leaves 1 to 10 for its wear
WEST, EAST = -2093, 852.5
RED_LINE, EDGE, CENTRE, SOUTH = -628.85, -629.5, -634.5, -639.2     # apron safety line, edge of the road, centre line and dashed edge
STEP, LONG = 1.15, .6                                               # dashes
WHITE, CREAM = (192, 186, 172), (196, 189, 166)
THIN = .003                                                         # half the width of a joining line

# dashed edge: where aircraft or vehicles cross it
CROSSED = [(-1910, -1872), (-1830, -1817), (-1766, -1746), (-1692, -1673), (-1622, -1561.5), (-1536, -1433), (-1404, -1368), (-1322, -1290), (-1243, -1219.5), (-1182, -1156),
           (-1126, -1096.5), (-1056, -1038), (-1003, -990), (-968, -956), (-927, -911), (-878, -652), (-620, -600), (-564, -530), (-486, -415), (-378, -338),
           (-267, -198), (-179, -150), (-125, -108), (-96, -22), (162, 262), (298.4, 337.8), (373.5, 419), (484.6, 590), (655.5, 691.3), (712.3, 733.2), (831.3, 849)]
# give way: the line, in the north lane (traffic to the south-west) and in the south one (traffic to the north-east); the triangle comes before it
YIELD_N = (-1870.6, -1430.1, -1368.9, -1219, -1155.7, -1094.5, -655.9, -238.3, -149, 228.9, 261.8, 337.8, 582.2, 683.1)
YIELD_S = (-1522.3, -1403.8, -1245, -1182.7, -1133.3, -680, -266.5, -178.8, 162.1, 246, 298.4, 375.4, 484.7, 655.7)
LONE = [(412.2, 1)]                                                 # a triangle without its line
STOP_N, STOP_S = (-1582.8, -439.1), (-1621.4, -485.3)
# on the roads that arrive from the base: stop line (from, to, x), middle of the word, and the line between lanes when it is seen
SIDE = [((-1760.4, -1748.6, -640.4), (-1757.5, -642.7), -1760.3), ((-1822.8, -1817.3, -639.9), (-1820.9, -642.8), -1822.6),
        ((-1683.6, -1674, -640.5), (-1681.4, -644.2), -1683.6), ((-1536.7, -1529.4, -640), (-1535.3, -642.1), None),
        ((-1310.8, -1301.3, -647.6), (-1308.9, -654.4), -1310.6), (None, (-920, -649.1), -921.7), ((-614, -600.1, -648.3), (-611.5, -651.4), None),
        ((-40.9, -25.3, -646.1), (-39.1, -651.8), None), ((723.9, 733.2, -639.5), (725.5, -642.3), None)]
SIDE_END = -668                                                     # how far to the base these lines are followed
DISCS = [(-1487.5, -636.5), (-954.1, -632.2), (-893.5, -637), (-560.5, -636.7), (-331.1, -631.7), (-86.4, -631.4), (364.6, -631.6), (617.4, -631.8), (806.6, -631.7)]
CHEQUERS = [(-1967.6, -1963.1), (-1715.6, -1708.4), (-1608.2, -1603.2), (-1450.7, -1446.1), (-1352.2, -1343.6), (-1258.6, -1254.6), (-1099.2, -1094.2),
            (-922.2, -917.2), (-812.6, -808.2), (-718.6, -709.6), (-546.4, -541.6), (222.8, 229), (465, 471.2)]
BARS = [(-2085.4, -2081, x) for x in (-630.3, -631.1, -632.1)]


def comb(x, wide, ranges, most=330):
    """Dashes along x, as one shape: each group hangs from a line 6 mm wide."""
    out = []
    for a, b in ranges:
        count = round((b - a - LONG) / STEP) + 1
        for first in range(0, count, most):
            starts = [a + STEP * k for k in range(first, min(first + most, count))]
            low, high = x - wide / 2, x + wide / 2
            pts = [(starts[0], low), (starts[-1] + LONG, low)]
            for s in reversed(starts):
                pts += [(s + LONG, high), (s, high)]
                if s != starts[0]:
                    pts += [(s, low + 2 * THIN), (s - STEP + LONG, low + 2 * THIN)]
            out.append(pts)
    return out


def hung(parts, x):
    """Marks joined to a line 6 mm wide that runs along x."""
    parts = [Polygon(p) if isinstance(p, list) else p for p in parts]
    spine = [box(min(p.bounds[0] for p in parts), x - THIN, max(p.bounds[2] for p in parts), x + THIN)]
    for p in parts:
        for q in getattr(p, "geoms", [p]):
            c = min(q.exterior.coords, key=lambda v: abs(v[1] - x))                 # from its nearest corner, so that it does not cross the mark
            middle = min(max(c[0], q.bounds[0] + THIN), q.bounds[2] - THIN)
            spine.append(LineString([(middle, c[1] + (.03 if c[1] > x else -.03)), (middle, x)]).buffer(THIN, cap_style="flat"))
    return one(unary_union(parts + spine))


def triangle(a, x, way):
    """Give way: base next to its line, the tip towards the traffic that arrives."""
    big = Polygon([(a, x - .78), (a, x + .78), (a + 2.5 * way, x)])
    return big.difference(big.buffer(-.24, join_style="mitre"))


def word(a, x, ux, uy, size=.62):
    """STOP with its top towards (ux, uy)."""
    return [Polygon([(a + (p * uy + q * ux) * size, x + (-p * ux + q * uy) * size) for p, q in s]) for s in no_entry.letters("STOP")]


def halves(parts, x, count):
    parts = sorted(parts, key=lambda p: p.bounds[0])
    return [hung(parts[len(parts) * k // count:len(parts) * (k + 1) // count], x) for k in range(count)]


def aprons():
    out = [("red line", look(STONE, (166, 104, 91), LINE, 195), [(WEST, RED_LINE - .15), (EAST, RED_LINE - .15), (EAST, RED_LINE + .15), (WEST, RED_LINE + .15)]),
           ("edge line", look(STONE, WHITE, LINE, 225), [(WEST, EDGE - .16), (EAST, EDGE - .16), (EAST, EDGE + .16), (WEST, EDGE + .16)])]
    out += [("centre line", look(STONE, WHITE, LINE, 245), p) for p in comb(CENTRE, .2, [(WEST, EAST)])]
    crossed = [box(a, SOUTH - .2, b, SOUTH + .2) for a, b in CROSSED]
    out += [("dashed edge", look(STONE, WHITE, LINE, 150), p) for p in halves(crossed, SOUTH, 2)]
    dashes = [Polygon(p) for p in comb(SOUTH, .38, CROSSED)]
    out += [("dashed edge black", look(DARK, (36, 32, 28), DASH, 215), p) for p in halves(dashes, SOUTH - .19 + THIN, 5)]
    give = {EDGE: [triangle(a + 2.4, -632.1, 1) for a in YIELD_N] + [triangle(a, -632.1, w) for a, w in LONE],
            SOUTH: [triangle(a - 2.4, -636.9, -1) for a in YIELD_S]}
    give[EDGE] += [box(a - .25, x - .25, a + .25, x + .25) for a in YIELD_N for x in (-630.2, -631.4, -632.6, -633.8)]
    give[SOUTH] += [box(a - .25, x - .25, a + .25, x + .25) for a in YIELD_S for x in (-635.2, -636.4, -637.6, -638.7)]
    for x, parts in give.items():
        out += [("give way", look(STONE, CREAM, MARK, 245), p) for p in halves(parts, x, 2)]
    for a in STOP_N:
        out.append(("stop", look(STONE, CREAM, MARK, 240), one([box(a - .25, CENTRE + .15, a + .25, EDGE - .2)] + word(a + 2.9, -632.1, -1, 0))))
    for a in STOP_S:
        out.append(("stop", look(STONE, CREAM, MARK, 240), one([box(a - .25, SOUTH + .25, a + .25, CENTRE - .15)] + word(a - 2.9, -636.9, 1, 0))))
    for bar, (a, x), middle in SIDE:
        parts = word(a, x, 0, 1)
        if bar:
            parts.append(box(bar[0], bar[2] - .3, bar[1], bar[2] + .3))
        if middle:
            parts.append(box(middle - .08, SIDE_END, middle + .08, bar[2] if bar else -646.6))
        out.append(("side stop", look(STONE, (196, 192, 180), MARK, 245), one(parts)))
    out += [("disc", look(STONE, (164, 154, 112), MARK, 130), p) for p in [hung([Point(a, x).buffer(.7, 5) for a, x in DISCS], CENTRE)]]
    light, dark = [], []
    for a, b in CHEQUERS:
        cells = max(2, round((b - a) / .73))
        size = (b - a) / cells
        for k in range(cells):
            for row in (0, 1):
                cell = box(a + size * k, -628.55 + 1.95 * row, a + size * (k + 1), -626.6 + 1.95 * row)
                (light if (k + row) % 2 else dark).append(cell.buffer(-.01, join_style="mitre"))
    for name, tint, opacity, parts in (("chequer light", (176, 159, 147), 215, light), ("chequer dark", (124, 94, 85), 165, dark)):
        out += [(name, look(STONE, tint, LINE, opacity), p) for p in halves(parts, RED_LINE + .1, 2)]
    out += each("bars", look(STONE, WHITE, MARK, 240), [box(a, x - .16, b, x + .16) for a, b, x in BARS])
    for name, _, p in out:
        assert Polygon(p).is_valid, name
    drawn = sum(Polygon(p).area for name, _, p in out if name == "give way")
    assert drawn > .98 * sum(q.area for parts in give.values() for q in parts), "a mark was lost when joining them"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    flat = aprons()
    marks = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    s = insert(clean(s, TAG), nl, TAG, FIRST_GROUP, HEADING, lambda p: latlon((p[0] + HALF, p[1])), flat, [])
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
