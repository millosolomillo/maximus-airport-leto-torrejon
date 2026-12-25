"""Complete the taxiways of LETO.xml: missing shoulders, missing or wrong taxi paths, transparent paths.

The pavement of the taxiways is drawn with <Apron> objects and the taxi paths are transparent. This script adds the
shoulders that had no apron, 1 m under the existing pavement so there is no seam. Where recent aerial imagery shows a
width other than ENAIRE's, the measured width is used: SHOULDERS gives it in metres from the ENAIRE taxiway edge.
Run once, then run twy_lights.py: the lights follow the new edge of the pavement.

The simulator turns an apron texture anticlockwise: joints along a street of bearing B need heading = 360 - B (measured
on a screenshot of C62, C61, C4 and C5). The aprons first taken from ENAIRE had heading = B, so they are corrected here.

    python reference/tools/taxiways.py [--xml PATH] [--write]
"""
import argparse, math, re

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

from letoxml import XML_PATH, fl, load_xml
from twy_lights import KX, KY, LAT0, LON0, layer

TAG = "TWY shoulder"
FIRST_GROUP = 3101
OVERLAP = 1.0
GAP = 3.0
# surface, tiling, heading, rgb (None = no tint): all of them already used next to each place


def along(bearing):
    return math.radians(360 - bearing)


GREY = {k: ("{8361", 36.01, along(b), (135, 135, 135)) for k, b in {"C62": 43.3, "C7": 87.5, "C63": 34.5, "C61": 133.3}.items()}
SLAB = ("{1451", 20.01, 5.532694, None)
C9 = ("{5F17", 17.010002, along(87.2), (123, 123, 123))
C9_BEND = ("{5F17", 17.010002, along(133), (123, 123, 123))
C2 = ("{5F17", 18.0, 5.515241, (155, 155, 155))
C4 = ("{8361", 32.01, 5.515241, (132, 132, 132))
C5 = ("{76E7", 42.0, 1.605703, (116, 116, 116))
C6 = ("{BAD8", 51.010002, 3.944444, (139, 139, 128))
# name, surface, from, to (points near the taxiway edge), widths at even steps between both
SHOULDERS = [
    ("C62 NW", GREY["C62"], (40.50035, -3.43860), (40.50500, -3.43300), [10.6]),
    ("C62 SE", GREY["C62"], (40.50025, -3.43836), (40.50520, -3.43205), [11.7]),
    ("C7 N", GREY["C7"], (40.50585, -3.43470), (40.50595, -3.43225), [9.2]),
    ("C7 S", GREY["C7"], (40.50555, -3.43480), (40.50562, -3.43290), [9.2]),
    ("C63 NW", GREY["C63"], (40.50610, -3.43185), (40.50710, -3.43100), [10.2]),
    ("C63 SE", GREY["C63"], (40.50605, -3.43130), (40.50690, -3.43062), [11.5]),
    ("C9 N", C9, (40.50078, -3.45030), (40.50112, -3.44320), [8.3, 8.8, 9.8]),
    ("C9 N bend", C9_BEND, (40.50112, -3.44320), (40.50062, -3.44205), [9.8, 3.6, 3.6, 3.6, 3.6]),
    ("C9 S", C9, (40.50056, -3.45000), (40.50085, -3.44360), [2.9, 2.2, 1.4]),
    ("C6 S NW", SLAB, (40.48205, -3.45945), (40.47928, -3.46262), [10.8]),
    ("C6 S SE", SLAB, (40.48200, -3.45895), (40.47975, -3.46160), [9.5]),
    ("C6 S SE end", SLAB, (40.47900, -3.46245), (40.47653, -3.46562), [14.7]),
]
# ENAIRE polygons that the scenery lacks: name, surface, layer type, designators, lat/lon box, extra metres
OFFICIAL = [
    ("C7", GREY["C7"], "SHOULDER", ("C7",), (40.4999, -3.4396, 40.5071, -3.4290), 0),
    ("C63", GREY["C63"], "SHOULDER", ("C63",), (40.4999, -3.4396, 40.5071, -3.4290), 0),
    ("C62", GREY["C62"], "SHOULDER", ("C62",), (40.4999, -3.4396, 40.5071, -3.4290), 0),
    ("C61 E", GREY["C61"], "SHOULDER", ("C6", "C61"), (40.4966, -3.4386, 40.4982, -3.4368), 1.5),
    ("C2 corner", C2, "SHOULDER", ("C2", "C6"), (40.48555, -3.45495, 40.48606, -3.45465), 0),
    ("C5 N", C5, "NORMAL", ("C5",), (40.4995, -3.4418, 40.5007, -3.4360), 0),
    ("C6 S strip", C6, "NORMAL", ("C6",), (40.4785, -3.4635, 40.4827, -3.4580), 0),
    ("C6 S end", SLAB, "SHOULDER", ("C6",), (40.4755, -3.4680, 40.47925, -3.4628), 0),
]

# pavement read directly from imagery
TRACED = [("C4 corner", C4, [(40.498234, -3.439649), (40.498185, -3.439609), (40.498133, -3.439584),
                               (40.498071, -3.439581), (40.498009, -3.439602), (40.497960, -3.439625),
                               (40.497952, -3.439440), (40.498143, -3.439520), (40.498228, -3.439633)])]

# bearing of the joints in the aprons taken from ENAIRE; C9 and C81 are cut at their bend: (point, bearings each side)
BEARING = {"C62 (ENAIRE)": 43.3, "C7 (ENAIRE)": 87.5, "C63 (ENAIRE)": 34.5, "C8 (ENAIRE)": 133.4, "C6 (ENAIRE)": 43.3,
           "PE7 (ENAIRE)": 43.3, "PE8 (ENAIRE)": 43.3, "APN-S (ENAIRE)": 43.3, "C81-APN (ENAIRE)": 151}
BENDS = {"C9 (ENAIRE)": ((40.50098, -3.44335), 87.2, 133), "C81 (ENAIRE)": ((40.48848, -3.46362), 105, 60)}

# north-east stub, traced on imagery: ENAIRE's outline had a step at the neck of the round stand and a wrong plane stand.
# The end next to the apron keeps the first 9 and the last 2 vertices of the old outline.
STUB_MAIN = [(40.498401, -3.433841), (40.498506, -3.433708), (40.498600, -3.433597), (40.498675, -3.433511),
             (40.498746, -3.433412), (40.498819, -3.433313), (40.498890, -3.433215), (40.498937, -3.433166),
             (40.499003, -3.433104), (40.499059, -3.433072), (40.499115, -3.433062), (40.499190, -3.433062),
             (40.499265, -3.433062), (40.499340, -3.433055), (40.499406, -3.433030), (40.499475, -3.432986),
             (40.499532, -3.432931), (40.499580, -3.432857), (40.499618, -3.432759), (40.499640, -3.432660),
             (40.499646, -3.432561), (40.499638, -3.432463), (40.499614, -3.432364), (40.499577, -3.432285),
             (40.499528, -3.432216), (40.499472, -3.432155), (40.499406, -3.432105), (40.499340, -3.432076),
             (40.499275, -3.432068), (40.499200, -3.432073), (40.499125, -3.432098), (40.499059, -3.432137),
             (40.499007, -3.432192), (40.498960, -3.432261), (40.498924, -3.432327), (40.498900, -3.432413),
             (40.498888, -3.432512), (40.498885, -3.432611), (40.498883, -3.432709), (40.498868, -3.432783),
             (40.498843, -3.432857), (40.498812, -3.432919), (40.498772, -3.432981), (40.498725, -3.433037),
             (40.498690, -3.433084), (40.498446, -3.433412), (40.498407, -3.433461), (40.498350, -3.433518),
             (40.498230, -3.433671), (40.498140, -3.433794), (40.498056, -3.433905)]
STUB_ARM = [(40.498690, -3.433084), (40.498688, -3.432759), (40.498692, -3.432561), (40.498697, -3.432438),
            (40.498714, -3.432339), (40.498740, -3.432280), (40.498647, -3.432192), (40.498587, -3.432123),
            (40.498542, -3.432189), (40.498519, -3.432142), (40.498489, -3.432081), (40.498478, -3.432007),
            (40.498482, -3.431933), (40.498504, -3.431866), (40.498538, -3.431827), (40.498431, -3.431684),
            (40.498373, -3.431735), (40.498332, -3.431822), (40.498311, -3.431933), (40.498309, -3.432031),
            (40.498320, -3.432105), (40.498350, -3.432216), (40.498393, -3.432339), (40.498437, -3.432463),
            (40.498472, -3.432574), (40.498487, -3.432665), (40.498489, -3.432857), (40.498483, -3.433178),
            (40.498480, -3.433326), (40.498446, -3.433412)]
STUB_PAD = [(40.498740, -3.432280), (40.498787, -3.432295), (40.498843, -3.432315), (40.498947, -3.432216),
            (40.499091, -3.432019), (40.499063, -3.431957), (40.499063, -3.431859), (40.499078, -3.431802),
            (40.498984, -3.431681), (40.498956, -3.431691), (40.498872, -3.431691), (40.498830, -3.431642),
            (40.498755, -3.431711), (40.498675, -3.431834), (40.498587, -3.431945), (40.498594, -3.431982),
            (40.498633, -3.432051), (40.498587, -3.432123), (40.498647, -3.432192)]


def to_xy(lat, lon):
    return (lon - LON0) * KX, (lat - LAT0) * KY


def latlon(p):
    return p[1] / KY + LAT0, p[0] / KX + LON0


def strip(rings, a, b, widths):
    """Band from OVERLAP inside to `widths` outside the taxiway edge between a and b."""
    p, q = Point(to_xy(*a)), Point(to_xy(*b))
    r = min(rings, key=lambda g: g.distance(p) + g.distance(q))
    s, t = sorted((r.project(p), r.project(q)))
    line = substring(r, s, t)
    if t - s > r.length / 2:                                     # the short way round crosses the start of the ring
        line = LineString(list(substring(r, t, r.length).coords) + list(substring(r, 0, s).coords)[1:])
    if Point(line.coords[0]).distance(p) > Point(line.coords[-1]).distance(p):
        line = LineString(line.coords[::-1])
    n = max(8, int(line.length / 3))
    at = np.linspace(0, line.length, n)
    mid = np.array([line.interpolate(v).coords[0] for v in at])
    d = np.array([np.subtract(line.interpolate(min(line.length, v + 3)).coords[0],
                              line.interpolate(max(0, v - 3)).coords[0]) for v in at])
    d /= np.linalg.norm(d, axis=1)[:, None]
    nv = np.stack([d[:, 1], -d[:, 0]], 1)
    body = Polygon(r)
    if body.contains(Point(mid[n // 2] + 2 * nv[n // 2])):
        nv = -nv
    w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(widths)), widths) if len(widths) > 1 else np.full(n, widths[0])
    return Polygon(np.concatenate([mid - nv * OVERLAP, (mid + nv * w[:, None])[::-1]])).buffer(0)


def polygons(g):
    return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and not q.is_empty]


def new_aprons(apt):
    old = [Polygon([to_xy(fl(v, "lat"), fl(v, "lon")) for v in a.findall("Vertex")]).buffer(0)
           for a in apt.iter("Apron") if len(a.findall("Vertex")) > 2]
    paved = unary_union(old).buffer(.05)
    runway = layer("runway_elements")
    twy = layer("taxiway_elements", lambda p: p["TYPE"] == "NORMAL").buffer(.05)
    rings = [q.exterior for q in polygons(twy)]
    rings += [r for q in polygons(twy) for r in q.interiors]
    wanted = {}

    def want(key, surf, g):
        wanted.setdefault(key, [surf, []])[1].append(g)

    for name, surf, a, b, w in SHOULDERS:
        want("C6 S" if surf is SLAB else "C9 bend" if surf is C9_BEND else name.split(" ")[0], surf, strip(rings, a, b, w))
    for name, surf, kind, des, (la0, lo0, la1, lo1), extra in OFFICIAL:
        g = layer("taxiway_elements", lambda p: p["DESIGNATOR"] in des and p["TYPE"] == kind)
        g = g.intersection(box(*to_xy(la0, lo0), *to_xy(la1, lo1))).buffer(extra)
        want("C6 S" if name == "C6 S end" else name, surf, g)
    for name, surf, pts in TRACED:
        want(name, surf, Polygon([to_xy(*p) for p in pts]).buffer(0))
    new, done = {}, paved.union(runway)
    for name, (surf, parts) in sorted(wanted.items(), key=lambda kv: kv[0] in ("C7", "C63", "C62")):
        new[name] = unary_union(parts).difference(done)
        done = done.union(new[name])
    # close the narrow gaps left between two pieces of pavement, and round the inner corners
    for q in polygons(done.buffer(GAP).buffer(-GAP).difference(done.buffer(.02))):
        near = max(new, key=lambda k: new[k].intersection(q.buffer(.3)).area)
        if new[near].intersection(q.buffer(.3)).area > .2:
            new[near] = unary_union([new[near], q.buffer(.05)])
    out, under = [], paved
    for i, (name, g) in enumerate(new.items()):
        g = g.difference(under).buffer(-.3, join_style=2).buffer(.3, join_style=2)
        for q in polygons(g):
            if q.area < 12:
                continue
            full = q.buffer(OVERLAP, join_style=2, mitre_limit=2).intersection(q.union(under)).buffer(0)  # tuck it under
            full = max(polygons(full), key=lambda x: x.area)
            full = Polygon(full.exterior, [h for h in full.interiors if Polygon(h).area > 1])
            full = max(polygons(full.buffer(.1).buffer(-.2).buffer(.1).simplify(.05).buffer(0)), key=lambda x: x.area)
            out += [(name, wanted[name][0], -4 - i, c) for c in no_holes(full)]
        under = under.union(g)
    return out


def no_holes(g):
    """<Apron> has no holes: cut the polygon through each of them."""
    if not g.interiors:
        return [g]
    c = Polygon(g.interiors[0]).centroid
    x0, y0, x1, y1 = g.bounds
    halves = [g.intersection(box(x0 - 1, y0 - 1, c.x + .2, y1 + 1)), g.intersection(box(c.x - .2, y0 - 1, x1 + 1, y1 + 1))]
    return [k for h in halves for q in polygons(h) if q.area > 5 for k in no_holes(q)]


def centred(points, pavement):
    """Move hand-placed points to the middle of the pavement, across their own direction."""
    P = [np.array(to_xy(*p)) for p in points]
    out = []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        cut = LineString([p - n * 25, p + n * 25]).intersection(pavement)
        cut = [c for c in getattr(cut, "geoms", [cut]) if c.length > 5 and c.distance(Point(p)) < 6]
        out.append(cut[0].interpolate(.5, normalized=True).coords[0] if cut and cut[0].length < 40 else tuple(p))
    return out


def routes(apt):
    """New nodes and paths: [(points in metres, name index, width, start node, end node, painted)], moved nodes."""
    ap = {}
    for a in apt.iter("Apron"):
        ap.setdefault(a.get("displayName"), []).append(
            Polygon([to_xy(fl(v, "lat"), fl(v, "lon")) for v in a.findall("Vertex")]).buffer(0))
    node = {p.get("index"): to_xy(fl(p, "lat"), fl(p, "lon")) for p in apt.findall("TaxiwayPoint")}
    c6 = layer("taxiway_elements", lambda p: p["DESIGNATOR"] == "C6" and p["TYPE"] == "NORMAL")
    stub = unary_union(ap["STUB (ENAIRE)"])
    # middle of the asphalt on imagery: the C81 apron, taken from ENAIRE, is wider than the real taxiway
    west = [to_xy(*p) for p in ((40.488476, -3.463513), (40.488501, -3.463748), (40.488564, -3.464037),
                                 (40.488655, -3.464471), (40.488743, -3.464905), (40.488812, -3.465231),
                                 (40.488845, -3.465484), (40.488832, -3.465665), (40.488771, -3.465791),
                                 (40.488688, -3.465853))]
    south = centred([(40.47880, -3.46290), (40.47800, -3.46385), (40.47740, -3.46455)], c6)
    # the stub is straight from the apron to the round stand
    s = centred([(40.49752, -3.43490), (40.49790, -3.43440), (40.49835, -3.43380), (40.49862, -3.43340)], stub)
    s += [to_xy(40.49888, -3.43302), to_xy(40.49926, -3.43257)]
    moved = {"426": west[0], "427": to_xy(40.48846, -3.46607)}
    # 634 stopped 5 m short of the lane behind the shelters: bring it onto the lane 800-817
    a, b, p, q = (np.array(node[k]) for k in ("636", "634", "800", "817"))
    u, v = b - a, q - p
    t = ((p[0] - a[0]) * v[1] - (p[1] - a[1]) * v[0]) / (u[0] * v[1] - u[1] * v[0])
    moved["634"] = tuple(a + u * t)
    join = [to_xy(40.49680, -3.43577), to_xy(40.49648, -3.43622), to_xy(40.49630, -3.43652)]
    return dict(west=west[1:], south=south, stub=s, join=join, moved=moved)



def stub_shapes(old):
    """Strip with the round stand, arm and plane stand; the later ones reach a little under the earlier ones."""
    main = Polygon(old[:9] + [to_xy(*p) for p in STUB_MAIN] + old[-2:]).buffer(0)
    arm = Polygon([to_xy(*p) for p in STUB_ARM]).buffer(0)
    pad = Polygon([to_xy(*p) for p in STUB_PAD]).buffer(0)
    pad = pad.union(pad.buffer(OVERLAP).intersection(arm))
    arm = arm.union(arm.buffer(OVERLAP).intersection(main))
    return main, max(polygons(arm), key=lambda g: g.area), max(polygons(pad), key=lambda g: g.area)


def turn_textures(s, nl):
    """Align the joints of the aprons taken from ENAIRE; cut C9 and C81 at their bend so each leg has its own."""
    group = max(int(g) for g in re.findall(r'groupIndex="(\d+)"', s)) + 1000

    def head(block, bearing):
        return re.sub(r'(<Apron [^>]*heading=")[^"]*', lambda m: "%s%.6f" % (m[1], along(bearing)), block, count=1)

    def shape(block, g):
        lead, tail = re.match(r"(.*?)(?:\t*<Vertex [^>]*/>\r?\n)+(.*)", block, re.S).groups()
        return lead + "".join('\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(v) + nl for v in g.exterior.coords[:-1]) + tail

    def fix(m):
        nonlocal group
        name = m[1]
        if name.startswith("STUB"):
            old = [to_xy(float(a), float(b)) for a, b in re.findall(r'<Vertex lat="([^"]*)" lon="([^"]*)"', m[0])]
            main, arm, pad = stub_shapes(old)
            if 'priority="-2"' in m[0]:
                return shape(head(m[0], 43.4), main)
            extra = m[0].replace('"STUB (ENAIRE)"', '"STUB plane stand"').replace('priority="-3"', 'priority="-4"')
            extra, group = re.sub(r'groupIndex="\d+"', f'groupIndex="{group}"', extra, count=1), group + 1
            return shape(head(m[0], 89), arm) + shape(head(extra, 43.4), pad)
        if name in BEARING:
            return head(m[0], BEARING[name])
        if name not in BENDS:
            return m[0]
        at, west, east = BENDS[name]
        g = Polygon([to_xy(float(a), float(b)) for a, b in re.findall(r'<Vertex lat="([^"]*)" lon="([^"]*)"', m[0])]).buffer(0)
        x, y = to_xy(*at)
        a = math.radians((west + east) / 2)                      # the cut runs across the mean direction
        d, n = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
        c, far = np.array([x, y]), 3000
        half = Polygon([c - n * far - d * .3, c + n * far - d * .3, c + n * far + d * far, c - n * far + d * far])
        sides = [(east, g.intersection(half)), (west, g.difference(half.buffer(-.6)))]
        out = []
        for i, (bearing, q) in enumerate(sides):
            for q in polygons(q):
                if q.area < 5:
                    continue
                b = head(m[0], bearing)
                if out:
                    b, group = re.sub(r'groupIndex="\d+"', f'groupIndex="{group}"', b, count=1), group + 1
                out.append(shape(b, q))
        return "".join(out)

    return re.sub(r'\t\t\t<Apron displayName="([^"]*\(ENAIRE\))".*?</Apron>\r?\n', fix, s, flags=re.S)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    _, apt = load_xml(a.xml)
    if any((e.get("displayName") or "").startswith(TAG) for e in apt.iter("Apron")):
        raise SystemExit("already applied")
    guid = {e.get("surface")[:5]: e.get("surface") for e in apt.iter("Apron")}
    aprons, r = new_aprons(apt), routes(apt)
    for name, _, _, g in aprons:
        print(f"{name:12} {g.area:7.0f} m2 {len(g.exterior.coords):4} vertices")
    drawn = sum(t.get("drawSurface") == "TRUE" for t in apt.findall("TaxiwayPath"))
    print(f"{len(aprons)} aprons, {sum(g.area for *_, g in aprons):.0f} m2; {drawn} drawn paths")
    if not a.write:
        return

    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    group = FIRST_GROUP
    body = []
    for name, (surf, til, head, rgb), prio, g in aprons:
        body.append(f'\t\t\t<Apron displayName="{TAG} {name}" parentGroupID="1" groupIndex="{group}" surface="{guid[surf]}" '
                    f'drawSurface="TRUE" drawDetail="TRUE" localUV="FALSE" stretchUV="FALSE" flipUV="FALSE" priority="{prio}" '
                    f'tiling="{til:.6f}" heading="{head:.6f}" falloff="0.000000" opacity="255" groundMerging="FALSE" '
                    f'excludeVegetationAround="TRUE" excludeVegetationInside="TRUE" isRectangle="FALSE">')
        if rgb:
            body.append('\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % rgb)
        body += ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(c) for c in g.exterior.coords[:-1]]
        body.append("\t\t\t</Apron>")
        group += 1
    s = turn_textures(s, nl)
    s, k = re.subn(r"\t\t</Aprons>", lambda m: nl.join(body) + nl + m[0], s)
    assert k == 1

    free = max(int(p.get("index")) for p in apt.findall("TaxiwayPoint")) + 1
    points, paths = [], []

    def point(xy):
        nonlocal free, group
        points.append(f'\t\t<TaxiwayPoint parentGroupID="1" groupIndex="{group}" index="{free}" type="NORMAL" '
                      'orientation="FORWARD" lat="%.14f" lon="%.14f"/>' % latlon(xy))
        free, group = free + 1, group + 1
        return str(free - 1)

    def path(p, q, name, width, painted=True):
        nonlocal group
        paths.append(f'\t\t<TaxiwayPath parentGroupID="1" groupIndex="{group}" type="TAXI" '
                     f'surface="{{052FEFB1-11E3-4951-B5C4-D93CE253FD9E}}" centerLine="{"TRUE" if painted else "FALSE"}" '
                     f'start="{p}" end="{q}" width="{width:.6f}" weightLimit="0" name="{name}" drawSurface="FALSE" '
                     f'drawDetail="TRUE" groundMerging="FALSE" excludeVegetationAround="TRUE" excludeVegetationInside="TRUE"/>')
        group += 1

    def chain(first, pts, last, name, width, painted=True):
        for xy in pts:
            n = point(xy)
            path(first, n, name, width, painted)
            first = n
        if last:
            path(first, last, name, width, painted)
        return first

    for i, xy in r["moved"].items():
        s, k = re.subn(rf'(<TaxiwayPoint [^>]*index="{i}" [^>]*lat=")[^"]*(" lon=")[^"]*"',
                       lambda m: "%s%.14f%s%.14f\"" % (m[1], latlon(xy)[0], m[2], latlon(xy)[1]), s)
        assert k == 1, i
    # C81 west: 426 is now the bend; the old straight path 426-427 becomes the way along the asphalt
    s, k = re.subn(r'\t\t<TaxiwayPath [^>]*type="TAXI"[^>]*start="426" end="427"[^>]*/>\r?\n', "", s)
    assert k == 1
    chain("426", r["west"], "427", 12, 18)
    chain("21", r["south"], None, 6, 24)
    n = chain("855", r["join"][::-1], None, 0, 20, painted=False)
    chain(n, r["stub"], None, 0, 20, painted=False)               # no line painted on imagery
    # the lane 800-817 now passes through 634
    m = re.search(r'\t\t<TaxiwayPath [^>]*start="800" end="817"[^>]*/>\r?\n', s)
    g1 = re.search(r'groupIndex="(\d+)"', m[0])[1]
    s = s.replace(m[0], m[0].replace('end="817"', 'end="634"')
                  + m[0].replace('start="800"', 'start="634"').replace(f'groupIndex="{g1}"', f'groupIndex="{group}"'))
    group += 1

    # 456-455 stays drawn: the scenery has no pavement under it yet (north zone, still to be done)
    s, off = re.subn(r'<TaxiwayPath [^>]*drawSurface="TRUE"[^>]*/>',
                     lambda m: m[0] if 'start="456" end="455"' in m[0] else
                     m[0].replace('drawSurface="TRUE"', 'drawSurface="FALSE"'), s)
    off -= 1
    last = s.rindex("<TaxiwayPoint ")
    cut = s.index(nl, last) + len(nl)
    s = s[:cut] + nl.join(points) + nl + s[cut:]
    last = s.rindex("<TaxiwayPath ")
    cut = s.index(nl, last) + len(nl)
    s = s[:cut] + nl.join(paths) + nl + s[cut:]
    with open(a.xml, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)
    print(f"written: {len(aprons)} aprons, {len(points)} nodes, {len(paths) + 1} paths added, {len(r['moved'])} nodes moved, {off} paths made transparent")


if __name__ == "__main__":
    main()
