#!/usr/bin/env python3
"""Write the taxiway edge lights of LETO.xml along the edge of the pavement drawn in the scenery itself.

Usage:  python reference/tools/twy_lights.py [--xml PATH] [--write]      (needs shapely)

The AIP only says "TWY lights: edge only"; no source publishes the position of each light. Lights go 1 m outside the
pavement of the scenery (its aprons, which include the shoulders, and its drawn taxi paths), at most 60 m apart on
straights and 20 m on curves. ENAIRE polygons only tell which stretches of that edge belong to a taxiway; lights are
left out where the pavement opens to the runway, to an apron or to another taxiway. Each line is an <EdgeLights snapToVertices="TRUE">: one light
per vertex, so the (transparent) taxiway paths keep their widths. --write also switches off the edge lights of the
taxi paths, which would be doubled.
"""
import argparse, math, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from letoxml import XML_PATH, Local, fl, load_enaire, load_xml, runway_geometry
from shapely import transform
from shapely.geometry import LineString, Polygon, shape
from shapely.ops import linemerge, unary_union

LAT0, LON0, KX, KY = 40.49, -3.445, 84640.0, 111040.0
STRAIGHT, CURVE, OUT = 60.0, 20.0, 1.0
NEAR = 8.0             # scenery edge taken as taxiway edge up to this far from the official taxiway (m)
CLEAR = 5.0            # drop lights closer than this to a taxi path centreline: an aircraft crosses the edge there (m)
FIRST_GROUP = 3001     # groupIndex of the first line


def to_m(c):
    return (c - [LON0, LAT0]) * [KX, KY]


def layer(name, keep=lambda p: True):
    feats = load_enaire(name + ".geojson")
    feats = feats["features"] if isinstance(feats, dict) else feats
    return unary_union([transform(shape(f["geometry"]), to_m).buffer(0.3) for f in feats if keep(f["properties"])])


def light_points(line):
    """Points along a line: ends, corners, even steps on straights, closer ones on curves."""
    c = list(line.simplify(0.5).coords)
    runs, cur = [], [c[0]]
    for a, b in zip(c, c[1:]):
        if math.dist(a, b) >= 35:
            if len(cur) > 1:
                runs.append((cur, CURVE))
            runs.append(([a, b], STRAIGHT))
            cur = [b]
        else:
            cur.append(b)
    if len(cur) > 1:
        runs.append((cur, CURVE))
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
             for a in apt.iter("Apron") if a.get("drawSurface") != "FALSE" and len(a.findall("Vertex")) > 2]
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
    twy = layer("taxiway_elements")                              # taxiways with their shoulders
    apron, rwy = layer("apron_elements"), layer("runway_elements")
    pt = {p.get("index"): ((fl(p, "lon") - LON0) * KX, (fl(p, "lat") - LAT0) * KY) for p in apt.findall("TaxiwayPoint")}
    pk = {p.get("index"): ((fl(p, "lon") - LON0) * KX, (fl(p, "lat") - LAT0) * KY) for p in apt.findall("TaxiwayParking")}
    edge = scenery_pavement(apt, pt).buffer(OUT).boundary
    edge = edge.intersection(twy.buffer(NEAR)).difference(rwy.buffer(9)).difference(apron.buffer(5).difference(twy.buffer(3)))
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
        for p in light_points(ln):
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
    seen, clean = [], []                                         # lines that meet: keep one light of each close pair
    for r in lines:
        r = [p for p in r if all(p.distance(q) >= 6 for q in seen)]
        if len(r) > 2 and r[0].distance(r[-1]) < 6:              # closed loop: do not repeat its first light
            r.pop()
        seen += r
        if len(r) > 1:
            clean.append(r)
    lines = clean
    return lines, dropped, paths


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
