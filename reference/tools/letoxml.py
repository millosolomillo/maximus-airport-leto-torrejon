"""Shared helpers: parse the MSFS airport XML and do local geodesy (WGS84 tangent plane)."""
import json, math, os
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
XML_PATH = os.path.join(ROOT, "PackageSources", "Scenery", "airport-leto-torrejon", "scenery", "LETO.xml")
ENAIRE_DIR = os.path.join(ROOT, "reference", "enaire")

A, F = 6378137.0, 1 / 298.257223563
E2 = F * (2 - F)


def m_per_deg(lat):
    """Metres per degree of latitude / longitude at a given latitude (WGS84)."""
    p = math.radians(lat)
    s = 1 - E2 * math.sin(p) ** 2
    m_lat = math.pi / 180 * A * (1 - E2) / s ** 1.5
    m_lon = math.pi / 180 * A * math.cos(p) / math.sqrt(s)
    return m_lat, m_lon


class Local:
    """East/North metres around an origin; accurate to cm over a few km."""

    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.mlat, self.mlon = m_per_deg(lat0)

    def en(self, lat, lon):
        return (lon - self.lon0) * self.mlon, (lat - self.lat0) * self.mlat

    def ll(self, e, n):
        return self.lat0 + n / self.mlat, self.lon0 + e / self.mlon

    def offset(self, lat, lon, heading, dist, right=0.0):
        """Move `dist` m along true `heading` and `right` m to the right of it."""
        h = math.radians(heading)
        e0, n0 = self.en(lat, lon)
        e = e0 + dist * math.sin(h) + right * math.cos(h)
        n = n0 + dist * math.cos(h) - right * math.sin(h)
        return self.ll(e, n)

    def dist(self, a, b):
        ea, na = self.en(*a)
        eb, nb = self.en(*b)
        return math.hypot(eb - ea, nb - na)

    def bearing(self, a, b):
        ea, na = self.en(*a)
        eb, nb = self.en(*b)
        return math.degrees(math.atan2(eb - ea, nb - na)) % 360

    def along_across(self, origin, heading, p):
        """(along, right-of-centreline) metres of p relative to origin/heading."""
        e0, n0 = self.en(*origin)
        e, n = self.en(*p)
        h = math.radians(heading)
        de, dn = e - e0, n - n0
        return de * math.sin(h) + dn * math.cos(h), de * math.cos(h) - dn * math.sin(h)


def fl(el, k, default=0.0):
    v = el.get(k)
    return float(v) if v is not None else default


def load_xml(path=XML_PATH):
    tree = ET.parse(path)
    return tree, tree.getroot().find("Airport")


def runway_geometry(rwy, loc):
    """Return dict with threshold ends and outline polygon of an MSFS <Runway>."""
    lat, lon, h, L, W = fl(rwy, "lat"), fl(rwy, "lon"), fl(rwy, "heading"), fl(rwy, "length"), fl(rwy, "width")
    prim = loc.offset(lat, lon, h, -L / 2)
    sec = loc.offset(lat, lon, h, L / 2)
    poly = [loc.offset(lat, lon, h, s * L / 2, r * W / 2) for s, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pads = []
    for bp in list(rwy.findall("BlastPad")) + list(rwy.findall("Overrun")):
        ln = fl(bp, "length")
        w = fl(bp, "width", W) or W
        if bp.get("end") == "PRIMARY":
            a, b = -L / 2 - ln, -L / 2
        else:
            a, b = L / 2, L / 2 + ln
        pads.append((bp.tag, bp.get("end"), [loc.offset(lat, lon, h, s, r * w / 2) for s, r in ((a, -1), (b, -1), (b, 1), (a, 1))]))
    return dict(center=(lat, lon), heading=h, length=L, width=W, primary=prim, secondary=sec, outline=poly, pads=pads)


def load_enaire(name):
    with open(os.path.join(ENAIRE_DIR, name)) as fh:
        return json.load(fh)


def enaire_thresholds():
    out = {}
    for f in load_enaire("thresholds.geojson")["features"]:
        lon, lat = f["geometry"]["coordinates"]
        out[f["properties"]["RWY_DIR_DESIGNATOR"]] = (lat, lon, f["properties"])
    return out
