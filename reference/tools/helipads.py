"""Start points of both helipads, and the marking and lights of the one on C9, in LETO.xml.

The SDK asks for a <Start type="HELIPAD"> at each helipad to begin a flight there. Written like the scenery editor does, right after its helipad: the
compiler refuses it without number and designator, although the documentation calls them optional. The marking was measured on recent aerial imagery (north up, given
by the author): a broken white square, a white triangle that points to the north-east with the H, and the older triangles under it, covered in black.
They are small aprons, and the helipad gets no letter of its own (NONE). The centre line of C9 stops at the square, as in the real one.

Lights: twelve dark spots just inside the broken line, four to a side, on the same imagery. Fixed, green and seen from all around by RD 862/2009
(5.3.8.6 and 5.3.8.13): the colour is not seen on the imagery. Without boostDayLight they show at night only. It can be run again.

    python reference/tools/helipads.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from shapely.geometry import LineString, Polygon, box

from hold_lines import BEARING, latlon
from letoxml import XML_PATH
from no_entry import DARK, STONE, cut_line, node

MIDDLE, PATH = (324.7, 329.9), ("27", "28")            # metres from the centre of the runway (north-east, north-west); moved onto our centre line
SIDE, DASH, PITCH, WIDE = 13.7, 1.7, 3.0, .45          # broken square: outer side, dash, from one dash to the next, width
TRIANGLE, STROKE = 9.5, .65                            # outer side
LEGS, LEG_END, BAR, LEG = .95, 1.6, -.35, .62          # H, from the middle of the triangle: legs to each side, their end, cross bar, width
SHIFT = .1, .25                                        # middle of the triangle from the middle of the square, to the east and to the north
OLD_STROKE = .5
# black over the older marking: two triangles, one to the north and one to the west, and what shows of their H (metres east and north of the middle)
OLD = [[(-3.8, -3.8), (4.1, -3.7), (.0, 3.5), (-3.8, -3.8)], [(-3.3, .1), (3.8, 4.0), (3.8, -4.0), (-3.3, .1)],
       [(-1.0, -.1), (-1.0, -1.9)], [(1.2, -.4), (1.2, -3.4)], [(.4, 1.15), (2.3, 1.15)]]
WHITE, BLACK = (STONE, (176, 172, 165), 250), (DARK, (30, 27, 24), 205)
TAG, FIRST_GROUP = "Helipad C9", 9511
LIGHTS, LIGHTS_GROUP = 12.2, 9561                      # side of the square of lights; four to a side
# the simulator's own inset green light, for both directions (there is none for all around): model only, the light itself is LIGHT. From the table in
# https://devsupport.flightsimulator.com/t/how-are-orb-lights-created/5387 (MSFS 2020; it is also in Asobo_DefaultLibraryObjects.spb of MSFS 2024)
# 30 cd was too bright by night (author); 8 is a guess: the brightness of the runway lights of the simulator is not written in any file to be read
MODEL = "{E8514371-1DD3-4F63-BDAD-5E047FC14587}"
LIGHT = ('<Light relativePosition="0.000000 0.100000 0.000000" direction="0.000000 1.000000 0.000000" direction2="0.000000 1.000000 0.000000" type="OMNIDIRECTIONAL" '
         'fade="NO_FADE" boostDayLight="FALSE" radius="0.500000" color="0 255 90" intensity="8.000000" duration="0.000000" period="0.000000" phase="0.000000"/>')


def apart(shapes):
    """The same without overlaps or holes, so that no spot is painted twice."""
    out = []
    for g in shapes:
        for q in out:
            g = g.difference(q.buffer(.002))
        out += [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > .01]
    return out


def ring(corners, stroke):
    """Three sides of a triangle, inside its corners."""
    g = Polygon(corners)
    inner = g.buffer(-stroke, join_style="mitre", mitre_limit=9)
    a, b = list(g.exterior.coords[:3]), list(inner.exterior.coords[:-1])
    b = [min(b, key=lambda q: math.dist(p, q)) for p in a]
    return [Polygon([a[i], a[(i + 1) % 3], b[(i + 1) % 3], b[i]]) for i in range(3)]


def marking(along):
    """(name, look, priority, polygon) in metres east and north of the middle. along: bearing of the taxiway, in degrees."""
    def turned(g, bearing, shift=(0., 0.)):                                 # x along the bearing, y to its left
        c, s = math.cos(math.radians(bearing)), math.sin(math.radians(bearing))
        return Polygon([(x * s - y * c + shift[0], x * c + y * s + shift[1]) for x, y in g.exterior.coords])

    h, square = SIDE / 2, []
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        square.append(Polygon([(x * h, y * h), (x * (h - DASH), y * h), (x * (h - DASH), y * (h - WIDE)), (x * (h - WIDE), y * (h - WIDE)),
                               (x * (h - WIDE), y * (h - DASH)), (x * h, y * (h - DASH))]))
    for k in (-PITCH, 0, PITCH):
        for y in (-1, 1):
            square.append(box(k - DASH / 2, min(y * h, y * (h - WIDE)), k + DASH / 2, max(y * h, y * (h - WIDE))))
            square.append(box(min(y * h, y * (h - WIDE)), k - DASH / 2, max(y * h, y * (h - WIDE)), k + DASH / 2))
    r = TRIANGLE / math.sqrt(3)
    letter = ring([(r * math.cos(t), r * math.sin(t)) for t in (0, 2 * math.pi / 3, 4 * math.pi / 3)], STROKE)
    base = -r / 2 + STROKE - .01
    letter += [box(base, y - LEG / 2, LEG_END, y + LEG / 2) for y in (-LEGS, LEGS)] + [box(BAR - LEG / 2, -LEGS, BAR + LEG / 2, LEGS)]
    old = [LineString(q[i:i + 2]).buffer(OLD_STROKE / 2, cap_style="square") for q in OLD for i in range(len(q) - 1)]
    return ([("old marking", BLACK, 10, g) for g in apart(old)] + [("square", WHITE, 11, turned(g, along)) for g in square]
            + [("H", WHITE, 11, g) for g in apart([turned(q, BEARING, SHIFT) for q in letter])])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t*<Apron displayName="{TAG} .*?</Apron>\r?\n', "", s, flags=re.S)
    s = re.sub(r'\t*<Start [^>]*type="HELIPAD"[^>]*/>\r?\n', "", s)

    p, q = node(s, PATH[0]), node(s, PATH[1])
    size = math.dist(p, q)
    u = (q[0] - p[0]) / size, (q[1] - p[1]) / size
    d = (MIDDLE[0] - p[0]) * u[0] + (MIDDLE[1] - p[1]) * u[1]
    x0, y0 = p[0] + u[0] * d, p[1] + u[1] * d
    print(f"middle moved {math.dist((x0, y0), MIDDLE):.2f} m onto the centre line: {x0:.2f}, {y0:.2f}")
    b = math.radians(BEARING)
    shapes = marking(BEARING - math.degrees(math.atan2(u[1], u[0])))
    pattern = re.search(r'<Apron displayName="Hold line C5 stop bar"[^>]*>', s).group(0)
    body = ""
    for i, (what, (surface, colour, opacity), priority, g) in enumerate(shapes):
        head = pattern
        for key, value in (("displayName", f"{TAG} {what}"), ("groupIndex", FIRST_GROUP + i), ("surface", surface), ("priority", priority), ("opacity", opacity)):
            head = re.sub(rf'\b{key}="[^"]*"', f'{key}="{value}"', head)
        body += "\t\t\t" + head + nl + '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % colour + nl
        for e, n in g.simplify(.003).exterior.coords[:-1]:
            body += '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(x0 + n * math.cos(b) + e * math.sin(b), y0 + n * math.sin(b) - e * math.cos(b)) + nl
        body += "\t\t\t</Apron>" + nl
    assert s.count("\t\t</Aprons>") == 1
    s = s.replace("\t\t</Aprons>", body + "\t\t</Aprons>")
    s = cut_line(s, nl, TAG, (x0, y0), PATH, SIDE / 2)

    s = re.sub(rf'\t*<EdgeLights displayName="{TAG} .*?</EdgeLights>\r?\n', "", s, flags=re.S)
    s = re.sub(rf'\t*<LightPreset name="{TAG} .*?</LightPreset>\r?\n', "", s, flags=re.S)
    h, third = LIGHTS / 2, LIGHTS / 3
    spots = [(-h + k * third, h) for k in range(3)] + [(h, h - k * third) for k in range(3)]
    spots += [(-x, -y) for x, y in spots]
    row = f'\t\t\t<EdgeLights displayName="{TAG} lights" parentGroupID="1" groupIndex="{LIGHTS_GROUP}" preset="{TAG} green" snapToVertices="TRUE">{nl}'
    for x, y in spots:                                                      # x along the taxiway, y to its left
        row += '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(x0 + x * u[0] - y * u[1], y0 + x * u[1] + y * u[0]) + nl
    assert s.count("\t\t</ApronEdgeLights>") == 1
    s = s.replace("\t\t</ApronEdgeLights>", row + "\t\t\t</EdgeLights>" + nl + "\t\t</ApronEdgeLights>")
    preset = f'\t\t<LightPreset name="{TAG} green" phase="0.000000" mesh="{MODEL}">{nl}\t\t\t{LIGHT}{nl}\t\t</LightPreset>{nl}'
    end = "\t\t</LightPreset>" + nl
    at = s.rindex(end) + len(end)
    s = s[:at] + preset + s[at:]

    pads = list(re.finditer(r'\t*<Helipad [^>]*/>\r?\n', s))
    assert len(pads) == 2
    new = ""
    for i, m in enumerate(pads, 1):
        t = m.group(0)
        if 'groupIndex="330"' in t:                                         # the author's, on C9
            lat, lon = latlon(x0, y0)
            for key, value in (("type", "NONE"), ("lat", f"{lat:.14f}"), ("lon", f"{lon:.14f}"), ("length", f"{SIDE:.6f}"), ("width", f"{SIDE:.6f}")):
                t = re.sub(rf'\b{key}="[^"]*"', f'{key}="{value}"', t)
        v = {k: re.search(rf'\b{k}="([^"]*)"', t).group(1) for k in ("lat", "lon", "alt", "heading")}
        new += f'{t}\t\t<Start type="HELIPAD" number="{i}" designator="NONE" lat="{v["lat"]}" lon="{v["lon"]}" alt="{v["alt"]}" heading="{v["heading"]}"/>{nl}'
    s = s[:pads[0].start()] + new + s[pads[-1].end():]
    print(f"{len(shapes)} aprons, {len(pads)} start points, {len(spots)} lights")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
