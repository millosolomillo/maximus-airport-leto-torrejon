#!/usr/bin/env python3
"""Write the taxiway edge lights of LETO.xml from the official ENAIRE pavement polygons.

Usage:  python reference/tools/twy_lights.py [--xml PATH] [--write]      (needs shapely)

The AIP only says "TWY lights: edge only"; no source publishes the position of each light. Lights go 1 m outside the
edge of the taxiway pavement, at most 60 m apart on straights and 20 m on curves, and are left out where the pavement
opens to the runway, to an apron or to another taxiway. Each line is an <EdgeLights snapToVertices="TRUE">: one light
per vertex, so the (transparent) taxiway paths keep their widths. --write also switches off the edge lights of the
taxi paths, which would be doubled.
"""
import argparse, math, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from letoxml import XML_PATH, fl, load_enaire, load_xml
from shapely import transform
from shapely.geometry import LineString, Point, shape
from shapely.ops import linemerge, unary_union

LAT0, LON0, KX, KY = 40.49, -3.445, 84640.0, 111040.0
STRAIGHT, CURVE, OUT = 60.0, 20.0, 1.0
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


def light_lines(apt):
    twy = layer("taxiway_elements", lambda p: p["TYPE"] == "NORMAL")
    apron, rwy = layer("apron_elements"), layer("runway_elements")
    paved = unary_union([twy, apron.buffer(1), rwy.buffer(1)]).buffer(2).buffer(-2)
    edge = paved.buffer(OUT).boundary.intersection(twy.buffer(OUT + 1.5)).difference(rwy.buffer(7)).difference(apron.buffer(5))
    edge = linemerge(edge) if edge.geom_type == "MultiLineString" else edge
    pt = {p.get("index"): ((fl(p, "lon") - LON0) * KX, (fl(p, "lat") - LAT0) * KY) for p in apt.findall("TaxiwayPoint")}
    pk = {p.get("index"): ((fl(p, "lon") - LON0) * KX, (fl(p, "lat") - LAT0) * KY) for p in apt.findall("TaxiwayParking")}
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
