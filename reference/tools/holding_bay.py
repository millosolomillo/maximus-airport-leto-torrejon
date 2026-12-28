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

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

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
DASHES = 1.8          # metres from one dash of a hold line to the next, as the simulator paints them
HOLD_LINE, BLACK_GROUND = 358, 333                          # of the hold line: it goes above all this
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


# dirt round the corner of the grass island: how much darker than the clean concrete (3.5 % each step), in squares of 2 m, from a = 1745 on and
# from x = -30 down, as measured on the imagery. Out of the concrete, the numbers are of the margin and the grass and are not used
DIRT = ["333334343776765454432332221001", "223333333667764444211221001000", "999993343334557865432222211100", "999999963434437996432211100000", "999999999444344478754323121110",
        "999999999994433444554311100000", "999999999999934434454432211110", "999999999999994434455533211010", "999999999999996444456543321110", "999999999999999455365633321000",
        "999999999999999945399775432110", "968999999999999944399976432010", "999999999999999944334876543110", "999999999999999994444866443110", "999999999999999994444775543220",
        "999999999999999995453775542110", "999999999999999995554877653111", "999999999999999995554797643211", "999999999999999998553676643210", "999999999999999999553898543111",
        "999999999999999999543887755221", "999999999999999999344797654221", "999999999999999999444887643221", "999999999999999999444788533111", "999999999999999999443698554221",
        "999999999999999999543797654221", "999999999999999999443576654221", "999999999999999999343576553210", "999999999999999997443586543221", "999999999999999996443787432110",
        "999999999999999994343576554444", "999999999999999994444685421000", "999999999999999995444694321110", "999989999999999965444773331000", "997799999999999944456753311100",
        "999999999999999844568753301100", "999999999999999554377543211000", "999999999999994444356422111000", "999999999999963345475422111000", "999999999999533456774421110000",
        "999999999964434346632210100000", "999999855444433356221110100001", "999543444454327573322111110001", "654553343444437743222110000000", "544455444666555332110000000010",
        "444444655777544221100000000000", "438767867865443221000000000000", "367677765655432211100100000000", "454676555444322111100100010000", "544444443322211000000000100000",
        "644554443331110000000002011001", "544443322100000000000000000000", "445432211000000000001000001111", "211100000000000000110000000000", "111110000000002220000000011111"]
STAINS = [((1773.6, -38.4, 1778.6, -34.6), .7), ((1783.9, -53.9, 1788.6, -50.4), .67), ((1787.4, -82, 1791, -78.8), .67), ((1763.9, -34.1, 1772, -29.6), .81)]     # patches
# tyre marks seen there, one by one
TURNS = [[(1794.2, -55.2), (1792.3, -56.6), (1791, -58.6), (1790.5, -60.6), (1790.6, -62.5), (1791.3, -64), (1792.6, -65.6), (1794.3, -66.9), (1796.4, -67.7)],
         [(1796, -55.3), (1793.8, -56.4), (1792.3, -58.2), (1791.8, -60.3), (1792.2, -62.5), (1793.3, -64.4), (1794.8, -65.7)], [(1791.8, -55), (1790.3, -57.3), (1789.8, -60), (1790, -63), (1790.8, -66)],
         [(1788.6, -66.4), (1789.8, -68), (1791, -70.5), (1791.7, -73.5), (1791.9, -77), (1791.8, -80)], [(1792.4, -74.5), (1793, -77), (1793.3, -79.2)],
         [(1799.6, -73.7), (1797.2, -74.9), (1795.2, -76.7), (1793.5, -79.5), (1792.5, -82.3), (1791.9, -85.5), (1791.7, -90)], [(1797, -78.3), (1795.8, -80.5), (1794.9, -83), (1794.4, -86), (1794, -90)],
         [(1799.7, -80), (1799.5, -83.5), (1798.9, -86.5), (1798.4, -90)], [(1792.5, -96), (1791.8, -99), (1790.5, -102), (1788.8, -105)], [(1773.2, -35.5), (1774.8, -37), (1776.8, -38.6)],
         [(1777, -35.6), (1779, -36.8), (1781.2, -38.2), (1783.2, -39.4)], [(1777.5, -40), (1780, -40.7), (1782.2, -41.7), (1783.8, -43)], [(1791.5, -42), (1793.5, -44.5), (1795, -47), (1796.2, -50), (1797, -53)],
         [(1795.4, -43), (1796.5, -46.5), (1798, -50), (1799.3, -54), (1800, -58.5)]]
SWEEP = [(1766, -31), (1778, -34), (1787, -41), (1792, -50), (1794, -62), (1794, -76), (1792, -90), (1788, -102), (1780, -112), (1768, -119)]          # the way most of them go


def shade(rgb, light):
    """That colour with so much of its light, a little warmer the darker it is, as the dirt in the imagery."""
    return tuple(round(c * light * (1 + k * (1 - light))) for c, k in zip(rgb, (.12, -.02, -.1)))


def dirt(bay):
    """The dirt round the corner: many small opaque steps from clean to dark, patches, and wide soft tyre marks along the turn."""
    rnd = random.Random(2222)
    rough = [[rnd.gauss(0, .45) for _ in range(16)] for _ in range(30)]                              # slow waves, so that the steps do not look drawn with a ruler
    whole_square = bay.buffer(-1)                                                                     # squares half on the margin are not used
    known = {(i, j): int(DIRT[i][j]) for i in range(55) for j in range(30) if whole_square.contains(Point(1746 + 2 * j, -31 - 2 * i))}

    def amount(a, x):
        c, q = (a - 1746) / 2, (-31 - x) / 2
        total = weight = 0
        for i in range(round(q) - 3, round(q) + 4):
            for j in range(round(c) - 3, round(c) + 4):
                if (i, j) in known:
                    w = math.exp(-((q - i) ** 2 / 2 + (c - j) ** 2 / 1.1))
                    total, weight = total + w * known[i, j], weight + w
        u, v = (a - 1745) / 4, (-30 - x) / 4
        i, j, u, v = int(v), int(u), u % 1, v % 1
        wave = (rough[i][j] * (1 - u) + rough[i][j + 1] * u) * (1 - v) + (rough[i + 1][j] * (1 - u) + rough[i + 1][j + 1] * u) * v
        fade = min(1, max(0, (a - 1747) / 24)) if x < -100 else 1                                   # towards C63 it dies away: no straight end
        return (total / weight * 1.08 + wave) * fade if weight > 1e-6 else 0

    size, out = .5, []
    square = lambda i, j: box(1745 + size * i, -30 - size * (j + 1), 1745 + size * (i + 1), -30 - size * j)
    spots = {(i, j): amount(1745 + size * (i + .5), -30 - size * (j + .5)) for i in range(120) for j in range(220)}
    for level in range(8):
        least = .7 + .9 * level
        shape = unary_union([square(*k) for k, v in spots.items() if v >= least]).buffer(1.2).buffer(-2.4).buffer(1.2).simplify(.08).buffer(0).intersection(bay)
        out.append((f"dirt {level + 1}", look(STONE, shade(BAY, 1 - .035 * (least + .3)), 2 + level), one([g for g in getattr(shape, "geoms", [shape]) if g.area > 14])))
    for corners, light in STAINS:
        out.append(("dirt patch", look(STONE, shade(BAY, light), 10), one(box(*corners).intersection(bay))))
    way = LineString(curve(SWEEP))

    def beside(p, q, side):
        gap = p.distance(q) or 1
        return p.x - (q.y - p.y) / gap * side, p.y + (q.x - p.x) / gap * side

    def along(count, spread):
        """Ways of tyres side by side with the sweep, each on its own piece of it."""
        ways = []
        for _ in range(count):
            long, off, drift = rnd.uniform(16, 48), rnd.gauss(0, spread), rnd.uniform(-3, 3)
            first = rnd.uniform(0, max(1, way.length - long))
            ways.append(curve([beside(way.interpolate(first + long * k / 8 - .1), way.interpolate(first + long * k / 8 + .1), off + drift * k / 8) for k in range(9)]))
        return ways

    def turning(count):
        """Ways of tyres that leave the sweep in a tighter turn, to one side or the other."""
        ways = []
        for _ in range(count):
            at = rnd.uniform(4, way.length - 4)
            p, q = way.interpolate(at), way.interpolate(at + .2)
            (x, y), head = beside(p, q, rnd.gauss(0, 3)), math.atan2(q.y - p.y, q.x - p.x) + rnd.uniform(-.35, .35) + math.pi * (rnd.random() < .5)
            radius, side, path = rnd.uniform(5, 15), rnd.choice((-1, 1)), []
            for _ in range(round(radius * rnd.uniform(1, 2.2))):
                path.append((x, y))
                x, y, head = x + math.cos(head), y + math.sin(head), head + side / radius
            ways.append(path)
        return ways

    for n in range(2):
        ways = along(22, 3.3) + turning(10)
        out += rubbed(ways, [rnd.uniform(.3, .8) for _ in ways], SHADE, 17, "dirt dark wheel marks", bay)
    ways = along(9, 3.6) + turning(12)
    out += rubbed(ways, [rnd.uniform(.25, .45) for _ in ways], LIGHT, 17, "dirt pale wheel marks", bay)
    return out + rubbed([curve(q) for q in TURNS], [.4] * len(TURNS), LIGHT, 32, "dirt pale wheel marks", bay)


def fit_ground(s):
    """The black ground of the hold line, as long as what the simulator paints of it: whole dashes and gaps, ending in a dash, in the middle
    of the line (it fits both captures of this line and the ground the author made for the one of runway 04)."""
    line = re.search(r'<PaintedLine [^>]*groupIndex="%d".*?</PaintedLine\s*>' % HOLD_LINE, s, re.S)[0]
    base, unit = latlon((HALF, 0)), [[(b - c) / 1000 for b, c in zip(latlon(p), latlon((HALF, 0)))] for p in ((HALF + 1000, 0), (HALF, 1000))]
    size = unit[0][0] * unit[1][1] - unit[1][0] * unit[0][1]
    ends = [((float(la) - base[0]) * unit[1][1] - (float(lo) - base[1]) * unit[1][0]) / size for la, lo in re.findall(r'<Vertex lat="([^"]*)" lon="([^"]*)"', line)]
    long = max(ends) - min(ends)
    trim = (long - (math.floor(long / DASHES - .5) + .5) * DASHES) / 2
    ends = [min(ends) + trim, max(ends) - trim]
    ground = re.search(r'<Apron [^>]*groupIndex="%d".*?</Apron\s*>' % BLACK_GROUND, s, re.S)
    corners = iter(outline(s, BLACK_GROUND))

    def moved(m):
        a, x = next(corners)
        end = min(ends, key=lambda e: abs(e - a))
        return m[0] if abs(end - a) < .02 else 'lat="%.14f" lon="%.14f"' % latlon((HALF + end, x))

    return s[:ground.start()] + re.sub(r'lat="[^"]*" lon="[^"]*"', moved, ground[0]) + s[ground.end():]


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


def taper(rnd, path, wide):
    """A soft mark along the path, evenly wide, with round ends."""
    way = LineString(path)
    waves = [rnd.uniform(.8, 1.15) for _ in range(max(5, round(way.length / 2.2)) + 1)]
    n = max(8, round(way.length / 1.1))
    left, right = [], []
    for k in range(n + 1):
        at = way.length * k / n
        a, b = way.interpolate(at - .1), way.interpolate(at + .1)
        long, f = math.dist(a.coords[0], b.coords[0]) or 1, k / n * (len(waves) - 1)
        i = min(int(f), len(waves) - 2)
        end = max(0, min(1, at / wide, (way.length - at) / wide))
        half = wide / 2 * (waves[i] * (1 - f + i) + waves[i + 1] * (f - i)) * math.sqrt(1 - (1 - end) ** 2) + .02
        ux, uy = (b.x - a.x) / long, (b.y - a.y) / long
        left.append((a.x - uy * half, a.y + ux * half))
        right.append((a.x + uy * half, a.y - ux * half))
    return Polygon(left + right[::-1]).buffer(0)


def rubbed(paths, wide, rgb, opacity, name, area):
    """Tyre marks that die away at both ends: the same mark three times, each shorter and narrower than the last. `wide` says how wide each one is."""
    out = []
    for n, (cut, part) in enumerate(((0, 1), (.09, .86), (.2, .7))):
        shapes = [substring(LineString(q), cut, 1 - cut, normalized=True).buffer(w * part / 2, quad_segs=3) for q, w in zip(paths, wide)]
        style = look(DARK if rgb == SHADE else STONE, rgb, 11 + n, opacity)
        out += [(name, style, threads(group, area)) for group in shared(shapes)]
    return out


def smears(rnd, count, middle, spread, size):
    """Wide soft marks that end in a point, along turns at random."""
    out = []
    for q in scuffs(rnd, count, middle, spread, size):
        out.append(taper(rnd, q, rnd.uniform(.35, 1.1)))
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
    fringe = bay.difference(bay.buffer(-3.4)).intersection(unary_union([box(1700, -140, 1745, -45), box(1700, -170, 1760, -155)]))
    out.append(("weathered sides", look(STONE, WEATHERED, 6, 120), whole(fringe, .3)))
    out.append(("patch", look(DARK, SHADE, 6, 34), one(box(*moved([(1851, -158)])[0], *moved([(1856, -108)])[0]))))
    put = lambda t, x: (t, x)
    out.append(("dark streaks", look(DARK, SHADE, 7, 40), whole(streaks([(-151, .7), (-84.5, .7), (-86.3, .4)], 1700, 2046, rnd, put, (14, -152, -84)).intersection(bay), .05)))
    out.append(("light streaks", look(STONE, LIGHT, 7, 34), whole(streaks([(-156.6, .8), (-145, .6)], 1706, 2040, rnd, put, (6, -150, -98)).intersection(bay), .05)))
    marks = [g for q in WHEELS[:8] for off in (-1.1, 1.1) for g in tyre(rnd, list(LineString(curve(moved(q))).parallel_offset(abs(off), "left" if off > 0 else "right").coords), .4, 9, .9)]
    for q in WHEELS[8:]:                                            # thrown as before and not used, so that the marks that come next stay where they were
        tyre(rnd, curve(moved(q)), .6, 9, .85)
    out += [("wheel marks", look(STONE, (196, 186, 168), 8, 84), threads(part, bay)) for part in shared(marks)]
    # those by the corner, seen from the cockpit, looked like white splinters when made of threads
    out += rubbed([curve(moved(q)) for q in WHEELS[8:]], [.5] * 3, LIGHT, 24, "soft wheel marks", bay)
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
    out += dirt(bay)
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
    s = fit_ground(round_island(s))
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
