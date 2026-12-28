"""Give the holding bay of runway 22 its present look in LETO.xml: the pale concrete of C63 all the way, with the tone of each slab, the
grey shoulders and the marks of the tyres all over it. The lines are not touched, and nothing that looks
like another line goes beside them.

The outlines are those of the aprons already in the file (356 and 359), which stay underneath; the edge of 359 along the grass island is
made round, as in the imagery. The same concrete goes over the end of the runway, with its joints; marks and size of the runway stay. Tones and the larger tyre marks are read on
recent aerial imagery; the small ones, with more of them where the imagery has more, and the shape of the streaks are at random.
It can be run again, after taxiways_east.py: what it wrote before is replaced.

    python reference/tools/holding_bay.py [--xml PATH] [--write]
"""
import argparse, math, random, re

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from c6 import outline
from letoxml import XML_PATH
from main_apron import whole
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert
from taxiways_c2_c4 import LIGHT, SHADE, curve, streaks
from taxiways_east import CONCRETE, WEATHERED, scuffs, threads, tyre

TAG, FIRST_GROUP = "TWY bay 22", 11201
FLOOR = 1000000003                          # the aprons underneath are at 1000000001 and 1000000002
BLACK_GROUND = 333                          # of the hold line: it goes above all this
SHIFT = -2.5, .7                            # from the imagery to the file, in this part
# tone of the slabs, 0 to 6 from pale to dark: strips of 8 m along the bay from its south-east edge up, in stretches of 10 m from a = 1742
TONES = ["3333333344444434444554554545455", "2122222222222122233334454455444", "0000111121211122333344455444555", "0000001112211122233334455554555",
         "1111001111212222333334456665545", " 222100111211232333445556655555", "    110112322222333455566555555", "    110123222222333445666655555",
         "    110122111111333455565555555", "    110111111122444556666666665", "    111111234444444444444444444"]
BAY = 146, 140, 130                         # its concrete, where it is cleanest
# end of the runway, over the author's slabs (356): inside the edge lines, that the simulator paints, and under the marks and the rubber
RUNWAY_END = 1680.6, 1829.6, 29.1, (142, 136, 126)
ACROSS = [1682.9 + 5.02 * k for k in range(30)]                                     # its joints, measured from a = 1698 to 1764 and followed to the ends
ALONG = [-28.4, -23.5, -18.7, -13.8, -8.7, -3.6, 1.5, 6.5, 11.6, 16.7, 21.3, 26]    # faint: seen at -23.5, -18.7, -13.8, 16.7 and 21.3; the others are filling
# edge of the grass island between C63 and the runway, as seen in the imagery and brought to the file: from the runway side round to C63
ISLAND = [(1743, -34.3), (1748.5, -34.9), (1754.5, -36.1), (1760.5, -38.8), (1765.5, -41.8), (1769.5, -45.1), (1773, -48.8), (1776, -53.3), (1778, -58.3), (1779.5, -65.3), (1780.2, -72.3),
          (1780.2, -79.3), (1779.5, -87.3), (1778, -94.3), (1775.5, -100.8), (1772, -105.8), (1767.5, -109.3), (1761.5, -111.8), (1753, -114.5)]
# the larger tyre marks, as seen in the imagery
WHEELS = [[(1987, -84), (1994, -90), (1997, -98), (1996, -103), (1990, -106)], [(1970, -129), (1979, -132), (1985, -139), (1984, -147), (1976, -156)], [(1941, -146), (1950, -143.5), (1957, -146), (1962, -154), (1960, -163)],
          [(2025, -84), (2036, -94), (2042, -109), (2038, -125), (2025, -140), (2005, -151), (1980, -156.5)], [(1941, -102), (1955, -103), (1965, -109), (1969, -117), (1966, -125)], [(2037, -141), (2043, -148), (2046, -156), (2042, -163)],
          [(2020, -92), (2027, -100), (2028.5, -111)], [(1921, -109), (1930, -107), (1937, -112)], [(1797, -76), (1795.5, -92), (1796, -104), (1790, -117), (1776, -129)], [(1800, -76), (1800.5, -98), (1797, -113), (1787, -127), (1772, -134)],
          [(1793, -78), (1791, -94), (1791, -106), (1784, -117), (1770, -127)]]
SMALL = [((1905, -118), 26, 30, (8, 30), 62), ((1945, -120), 28, 32, (8, 30), 74), ((1985, -120), 28, 34, (8, 28), 80), ((2022, -118), 26, 34, (8, 28), 80), ((1965, -135), 24, 30, (6, 20), 74), ((2025, -138), 18, 26, (6, 20), 74),
         ((1865, -120), 28, 24, (10, 32), 50), ((1822, -110), 26, 22, (12, 34), 50), ((1800, -70), 16, 16, (14, 36), 50), ((1775, -140), 18, 16, (16, 40), 44)]
VEIL = [((1760, -142), 20, 9), ((1800, -80), 22, 9), ((1810, -120), 28, 12), ((1860, -120), 32, 15), ((1905, -120), 32, 20), ((1945, -120), 32, 22), ((1985, -120), 32, 22), ((2022, -120), 28, 22)]
DIRTY = [((1930, -122), 32, 20, (10, 34)), ((2000, -122), 34, 22, (8, 30)), ((1850, -122), 32, 14, (12, 36)), ((1795, -110), 24, 12, (18, 44))]


def round_island(s):
    """The author's apron 359 with that edge, instead of the straight pieces it had between the corner with C63 and the one by the runway."""
    old = re.search(r'(<Apron [^>]*groupIndex="359".*?>\s*?\n)(.*?)([ \t]*</Apron\s*>)', s, re.S)
    lines = re.findall(r"[^\n]*<Vertex [^\n]*\n", old[2])
    first, last = (min(range(len(lines)), key=lambda k: math.dist(outline(s, 359)[k], p)) for p in ((1716.2, -125.9), (1680.5, -31.5)))
    assert "".join(lines) == old[2] and first < last
    like = next(t for t in lines if "spline" not in t)
    fresh = [re.sub(r'lat="[^"]*" lon="[^"]*"', 'lat="%.14f" lon="%.14f"' % latlon((HALF + a, x)), like) for a, x in curve(ISLAND, 3)[::-1]]
    return s[:old.start(2)] + "".join(lines[:first + 1] + fresh + lines[last:]) + s[old.end(2):]


def shared(shapes, most=1750):
    """The threads in groups of so many points: an apron with more of them is hard on the simulator."""
    groups, size = [[]], 0
    for g in (g.simplify(.012) for g in shapes):
        if g.geom_type != "Polygon" or g.is_empty:
            continue
        if size > most:
            groups, size = groups + [[]], 0
        groups[-1].append(g)
        size += len(g.exterior.coords) + 3
    return groups


def smears(rnd, count, middle, spread, size):
    """Wide soft marks that end in a point, along turns at random."""
    out = []
    for q in scuffs(rnd, count, middle, spread, size):
        way, wide = LineString(q), rnd.uniform(.35, 1.1)
        n = max(5, round(way.length / 2.2))
        left, right = [], []
        for k in range(n + 1):
            a, b = way.interpolate(way.length * k / n - .1), way.interpolate(way.length * k / n + .1)
            long = math.dist(a.coords[0], b.coords[0]) or 1
            ux, uy, half = (b.x - a.x) / long, (b.y - a.y) / long, wide / 2 * max(0, math.sin(math.pi * k / n)) ** .6 * rnd.uniform(.75, 1.2) + .01
            left.append((a.x - uy * half, a.y + ux * half))
            right.append((a.x + uy * half, a.y - ux * half))
        out.append(Polygon(left + right[::-1]).buffer(0))
    return out


def aprons(s):
    rnd = random.Random(22)
    bay_side = box(1600, -200, 2100, -29.6)
    moved = lambda q: [(a + SHIFT[0], x + SHIFT[1]) for a, x in q]
    bay = Polygon(outline(s, 356)).buffer(0).intersection(bay_side)
    side = Polygon(outline(s, 359)).buffer(0).union(bay).intersection(bay_side).difference(bay.buffer(-.02))
    biggest = lambda g: max(getattr(g, "geoms", [g]), key=lambda p: p.area)
    out = [("shoulder", look(STONE, CONCRETE, 0), one(biggest(side))), ("concrete", look(STONE, BAY, 1), one(biggest(bay)))]
    for level, least in enumerate((2, 3, 4, 5)):
        cells = [box(1742 + 10 * k, -162.8 + 8 * r, 1752 + 10 * k, -154.8 + 8 * r) for r, row in enumerate(TONES) for k, t in enumerate(row) if t != " " and int(t) >= least]
        # opaque: the simulator shows a thin veil of a darker colour at about half its strength
        left = .9333 ** (level + 1)
        out.append((f"slabs {least}", look(STONE, tuple(round(c * left + d * (1 - left)) for c, d in zip(BAY, SHADE)), 2 + level), whole(unary_union(cells).intersection(bay), 1)))
    fringe = bay.difference(bay.buffer(-3.4)).intersection(unary_union([box(1700, -140, 1800, -45), box(1700, -170, 1760, -155)]))
    out.append(("weathered sides", look(STONE, WEATHERED, 6, 120), whole(fringe, .3)))
    out.append(("patch", look(DARK, SHADE, 6, 34), one(box(*moved([(1851, -158)])[0], *moved([(1856, -108)])[0]))))
    put = lambda t, x: (t, x)
    out.append(("dark streaks", look(DARK, SHADE, 7, 40), whole(streaks([(-151, .7), (-84.5, .7), (-86.3, .4)], 1700, 2046, rnd, put, (14, -152, -84)).intersection(bay), .05)))
    out.append(("light streaks", look(STONE, LIGHT, 7, 34), whole(streaks([(-156.6, .8), (-145, .6)], 1706, 2040, rnd, put, (6, -150, -98)).intersection(bay), .05)))
    marks = [g for q in WHEELS[:8] for off in (-1.1, 1.1) for g in tyre(rnd, list(LineString(curve(moved(q))).parallel_offset(abs(off), "left" if off > 0 else "right").coords), .4, 9, .9)]
    turn = [g for q in WHEELS[8:] for g in tyre(rnd, curve(moved(q)), .6, 9, .85)]
    for n, part in enumerate(shared(marks) + shared(turn)):
        out.append(("wheel marks", look(STONE, (196, 186, 168), 8 + n % 2, 84), threads(part, bay)))
    # small marks all over: middle, how far from it, how many, radius of the turns, strength
    for n, (middle, spread, count, size, strong) in enumerate(SMALL):
        out += [("small wheel marks", look(STONE, (190, 180, 162), 9 + n % 3, strong), threads(part, bay)) for part in shared([g for q in scuffs(rnd, count, middle, spread, size) for g in tyre(rnd, q, .3, 4, .7)])]
    for n, (middle, spread, count, size) in enumerate(DIRTY):
        out += [("dirty wheel marks", look(DARK, SHADE, 8 + n % 2, 44), threads(part, bay)) for part in shared([g for q in scuffs(rnd, count, middle, spread, size) for g in tyre(rnd, q, .5, 5, .75)])]
    for n in range(6):                                                                                          # the veil of old marks, all over
        veil = [g for middle, spread, count in VEIL for g in smears(rnd, count, middle, spread, (9, 42))]
        rnd.shuffle(veil)
        dark = n % 3 == 2
        out += [("dark veil of marks" if dark else "veil of marks", look(DARK, SHADE, 5, 13) if dark else look(STONE, LIGHT, 5 + n % 3, 30), threads(part, bay)) for part in shared(veil)]
    a0, a1, half, rgb = RUNWAY_END
    out += [("runway end concrete", look(STONE, rgb, 1), [(a0, -half), (a1, -half), (a1, half), (a0, half)]),
            ("runway end joints", look(DARK, SHADE, 2, 42), one([box(a - .06, -half, a + .06, half) for a in ACROSS if a0 < a < a1])),
            ("runway end long joints", look(DARK, SHADE, 3, 22), one([box(a0, x - .05, a1, x + .05) for x in ALONG]))]
    for name, _, p in out:
        assert Polygon(p).is_valid, name
    return [(name, (*style[:3], style[3] + FLOOR, *style[4:]), p) for name, style, p in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = clean(s, TAG)
    s, found = re.subn(r'(<Apron [^>]*groupIndex="%d"[^>]*priority=")\d+' % BLACK_GROUND, r"\g<1>%d" % (FLOOR + 14), s)
    assert found == 1
    s = round_island(s)
    marks = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    flat = aprons(s)
    s = insert(s, nl, TAG, FIRST_GROUP, HEADING, lambda p: latlon((p[0] + HALF, p[1])), flat, [])
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
