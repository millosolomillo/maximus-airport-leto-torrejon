#!/usr/bin/env python3
"""Write the taxiway edge lights of LETO.xml along the edge of the pavement drawn in the scenery itself.

Usage:  python reference/tools/twy_lights.py [--xml PATH] [--write]      (needs shapely)

The AIP only says "TWY lights: edge only"; no source publishes the position of each light. Where their bases can be seen
on aerial imagery (C6 and C8, reference/twy_light_bases.json) the lights go there, and the rest of those two taxiways
keeps the same spacing and distance to the edge. Everywhere else they go 1 m outside the
pavement of the scenery (its aprons, which include the shoulders, and its drawn taxi paths), at most 60 m apart on
straights and 30 m on curves. ENAIRE polygons only tell which stretches of that edge belong to a taxiway; lights are
left out where the pavement opens to the runway, to an apron or to another taxiway. Each line is an <EdgeLights snapToVertices="TRUE">: one light
per vertex, so the (transparent) taxiway paths keep their widths. --write also switches off the edge lights of the
taxi paths, which would be doubled.
"""
import argparse, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from letoxml import XML_PATH, Local, fl, load_enaire, load_xml, runway_geometry
from shapely import transform
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import linemerge, nearest_points, substring, unary_union

LAT0, LON0, KX, KY = 40.49, -3.445, 84640.0, 111040.0
STRAIGHT, CURVE, OUT = 60.0, 30.0, 1.0
BASES = os.path.join(os.path.dirname(__file__), "..", "twy_light_bases.json")
SPACING = {"C6": 58.5, "C8": 31.0}     # measured on imagery
DEPTH = {"C6": -4.3, "C8": 0.3}         # measured distance to the edge of the scenery pavement (negative = inside)
C6_SOUTH = 40.4823                      # south of here the C6 lights stand nearer the taxiway: metres from the ENAIRE edge
SOUTH_NW, SOUTH_SE = 1.6, 4.9
NEAR = 8.0             # scenery edge taken as taxiway edge up to this far from the official taxiway (m)
CLEAR = 5.0            # drop lights closer than this to a taxi path centreline: an aircraft crosses the edge there (m)
FIRST_GROUP = 3001     # groupIndex of the first line


def to_m(c):
    return (c - [LON0, LAT0]) * [KX, KY]


def layer(name, keep=lambda p: True):
    feats = load_enaire(name + ".geojson")
    feats = feats["features"] if isinstance(feats, dict) else feats
    return unary_union([transform(shape(f["geometry"]), to_m).buffer(0.3) for f in feats if keep(f["properties"])])


def light_points(line, straight=STRAIGHT):
    """Points along a line: ends, corners, even steps on straights, closer ones on curves."""
    c = list(line.simplify(0.5).coords)
    runs, cur = [], [c[0]]
    for a, b in zip(c, c[1:]):
        if math.dist(a, b) >= 35:
            if len(cur) > 1:
                runs.append((cur, min(CURVE, straight)))
            runs.append(([a, b], straight))
            cur = [b]
        else:
            cur.append(b)
    if len(cur) > 1:
        runs.append((cur, min(CURVE, straight)))
    pts = []
    for coords, step in runs:
        ln = LineString(coords)
        n = max(1, math.ceil(ln.length / step - 0.05))
        pts += [ln.interpolate(i / n, normalized=True) for i in range(n + 1)]
    out = []
    for p in pts:
        if not out or p.distance(out[-1]) > 7:
            out.append(p)
    return out


def scenery_pavement(apt, points):
    xy = lambda lat, lon: ((lon - LON0) * KX, (lat - LAT0) * KY)
    parts = [Polygon([xy(fl(v, "lat"), fl(v, "lon")) for v in a.findall("Vertex")]).buffer(0)
             for a in apt.iter("Apron") if a.get("drawSurface") != "FALSE" and len(a.findall("Vertex")) > 2
             and not (a.get("displayName") or "").startswith(("Old platform", "C81 hangar pad"))]     # the lights stay along the taxiways
    for t in apt.findall("TaxiwayPath"):
        a, b = points.get(t.get("start")), points.get(t.get("end"))
        if t.get("type") == "TAXI" and t.get("drawSurface") == "TRUE" and a and b and a != b:
            parts.append(LineString([a, b]).buffer(fl(t, "width") / 2, cap_style="flat"))
    loc = Local(fl(apt, "lat"), fl(apt, "lon"))
    for rwy in apt.findall("Runway"):
        g = runway_geometry(rwy, loc)
        parts += [Polygon([xy(*p) for p in o]) for o in [g["outline"]] + [q for _, _, q in g["pads"]]]
    solid = unary_union(parts).buffer(1.5).buffer(-1.5)          # closes the seams between aprons
    solid = getattr(solid, "geoms", [solid])
    return unary_union([Polygon(q.exterior, [h for h in q.interiors if Polygon(h).area > 400]) for q in solid])


def light_lines(apt):
    stub = layer("taxiway_elements", lambda p: p["DESIGNATOR"] == "STUB")            # imagery shows no lights there
    twy = layer("taxiway_elements", lambda p: p["DESIGNATOR"] != "STUB")            # taxiways with their shoulders
    apron, rwy = layer("apron_elements"), layer("runway_elements")
    pt = {p.get("index"): ((fl(p, "lon") - LON0) * KX, (fl(p, "lat") - LAT0) * KY) for p in apt.findall("TaxiwayPoint")}
    pk = {p.get("index"): ((fl(p, "lon") - LON0) * KX, (fl(p, "lat") - LAT0) * KY) for p in apt.findall("TaxiwayParking")}
    pavement = scenery_pavement(apt, pt)
    zones = {k: layer("taxiway_elements", lambda p: p["DESIGNATOR"] == k) for k in SPACING}
    zones[""] = layer("taxiway_elements", lambda p: p["DESIGNATOR"] not in SPACING)
    with open(BASES) as fh:
        seen = json.load(fh)
    bases = {k: [Point((lo - LON0) * KX, (la - LAT0) * KY) for la, lo in seen[k]] for k in SPACING}
    c6 = layer("taxiway_elements", lambda p: p["DESIGNATOR"] == "C6" and p["TYPE"] == "NORMAL")
    edge = pavement.buffer(OUT).boundary
    edge = edge.intersection(twy.buffer(NEAR)).difference(rwy.buffer(9)).difference(apron.buffer(5).difference(twy.buffer(3)))
    edge = edge.difference(stub.buffer(NEAR))
    edge = linemerge(edge) if edge.geom_type == "MultiLineString" else edge
    paths = []
    for t in apt.findall("TaxiwayPath"):
        a, b = pt.get(t.get("start")), (pk if t.get("type") == "PARKING" else pt).get(t.get("end"))
        if a and b and a != b:
            paths.append(LineString([a, b]))
    paths = unary_union(paths)
    lines, dropped = [], []
    for ln in getattr(edge, "geoms", [edge]):
        if ln.length < 10:
            continue
        run = []
        for p in [q for part, k in by_taxiway(ln, zones) for q in place(part, k, bases.get(k, []), pavement, c6)]:
            if paths.distance(p) < CLEAR:
                dropped.append(p)
                if len(run) > 1:
                    lines.append(run)
                run = []
            else:
                run.append(p)
        if len(run) > 1:
            lines.append(run)
    lines.sort(key=lambda r: (r[0].y, r[0].x))
    real = {b for v in bases.values() for b in v}
    seen, clean = [], []                                         # lines that meet: keep one light of each close pair
    for r in lines:
        keep = []
        for p in r:                                              # a base that was seen wins over a computed light
            if p in real and keep and keep[-1] in real and p.distance(keep[-1]) < 6:
                continue                                         # the same base seen on two images
            if all(p.distance(q) >= 6 for q in seen) and (p in real or all(p.distance(q) >= 10 for q in keep[-1:])):
                if p in real and keep and keep[-1] not in real and p.distance(keep[-1]) < 10:
                    keep.pop()
                keep.append(p)
        r = keep
        if len(r) > 2 and r[0].distance(r[-1]) < 6:              # closed loop: do not repeat its first light
            r.pop()
        seen += r
        if len(r) > 1:
            clean.append(r)
    lines = clean
    return lines, dropped, paths


def by_taxiway(line, zones):
    """Cut a line into stretches along C6, along C8 and along the rest."""
    n = max(1, round(line.length / 3))
    tags = []
    for i in range(n):
        p = line.interpolate((i + .5) / n, normalized=True)
        tags.append(min(zones, key=lambda k: zones[k].distance(p)))
    cuts = [0] + [i for i in range(1, n) if tags[i] != tags[i - 1]] + [n]
    parts = []
    for a, b in zip(cuts, cuts[1:]):
        if parts and ((b - a) * line.length / n < 15 or parts[-1][2] == tags[a]):
            parts[-1][1] = b                                     # too short to matter: joins the stretch before it
        else:
            parts.append([a, b, tags[a]])
    return [(substring(line, a / n, b / n, normalized=True), t) for a, b, t in parts]


def place(line, name, bases, pavement, c6=None):
    """Lights of one stretch: the bases that were seen, and even steps where none was."""
    step = SPACING.get(name, STRAIGHT)
    seen = sorted((line.project(b), i) for i, b in enumerate(bases) if line.distance(b) < (13 if b.y / KY + LAT0 < C6_SOUTH else 9))
    seen = [(s, bases[i]) for s, i in seen]
    depth = DEPTH.get(name, OUT)
    ground = pavement.boundary

    def at(p, d):                                                # p moved to distance d from the edge of the pavement
        e = nearest_points(ground, p)[0]
        k = p.distance(e) * (-1 if pavement.contains(p) else 1)
        return p if abs(k) < .05 else Point(e.x + (p.x - e.x) * d / k, e.y + (p.y - e.y) * d / k)

    def fill(a, b):
        if b - a < 8:
            return []
        out = []
        for p in light_points(substring(line, a, b), step):
            if name == "C6" and p.y / KY + LAT0 < C6_SOUTH:
                e = nearest_points(c6.boundary, p)[0]
                k = c6.distance(p)
                if 2 < k < 17:                                   # beside the taxiway, not round the holding bay
                    d = SOUTH_NW if p.x - e.x < 0 else SOUTH_SE
                    p = Point(e.x + (p.x - e.x) * d / k, e.y + (p.y - e.y) * d / k)
                out.append(p)
            else:
                out.append(at(p, depth))
        return out

    if not seen:
        return fill(0, line.length)
    if depth > 0:                                                # they stand on the grass there, not on the pavement
        seen = [(s, at(b, depth) if b.within(pavement) else b) for s, b in seen]
    pts = [p for p in fill(0, seen[0][0]) if p.distance(seen[0][1]) > step * .5]
    for (s, b), nxt in zip(seen, seen[1:] + [None]):
        out = b.distance(pavement)
        pts.append(at(b, OUT) if out > OUT else b)               # never further than OUT from the pavement
        if nxt is None:
            pts += [p for p in fill(s, line.length) if p.distance(b) > step * .5]
        elif nxt[0] - s > step * 1.4:
            pts += [p for p in fill(s, nxt[0]) if min(p.distance(b), p.distance(nxt[1])) > step * .4]
    return pts


def latlon(p):
    return p.y / KY + LAT0, p.x / KX + LON0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    _, apt = load_xml(a.xml)
    lines, dropped, paths = light_lines(apt)
    n = sum(map(len, lines))
    gaps = [p.distance(q) for r in lines for p, q in zip(r, r[1:])]
    print(f"{len(lines)} lines, {n} lights, gaps {min(gaps):.0f}-{max(gaps):.0f} m, "
          f"closest to a taxi path {min(paths.distance(p) for r in lines for p in r):.1f} m, {len(dropped)} left out")
    if not a.write:
        return
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    body = ["\t\t<ApronEdgeLights>"]
    for i, r in enumerate(lines):
        body.append(f'\t\t\t<EdgeLights displayName="TWY edge {i + 1}" parentGroupID="1" groupIndex="{FIRST_GROUP + i}" snapToVertices="TRUE">')
        body += ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(p) for p in r]
        body.append("\t\t\t</EdgeLights>")
    body.append("\t\t</ApronEdgeLights>")
    s, k = re.subn(r"\t\t<ApronEdgeLights/>|\t\t<ApronEdgeLights>.*?</ApronEdgeLights>", lambda m: nl.join(body), s, flags=re.S)
    assert k == 1, "ApronEdgeLights element not found"
    s, off = re.subn(r' (?:left|right)EdgeLighted="TRUE"', "", s)
    with open(a.xml, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)
    print(f"written; {off} edge-light flags of taxi paths switched off")


if __name__ == "__main__":
    main()
