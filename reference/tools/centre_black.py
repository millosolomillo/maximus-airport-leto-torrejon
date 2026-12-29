"""Yellow centre lines with a faded black border at both sides, in LETO.xml.

On a ground photo the centre line of C5 is yellow with a worn black border at both sides; from above such a line looks dark. Nothing in the simulator gives that: the centre line of
the taxi network has no border, the border of its painted lines does not show on this kind of line, and it rounds the bends of the network in its own way, so that a strip under
it comes out at one side. So here both are drawn on the same curve: the centre line of the paths is switched off, a painted line forced through every point takes its place, and a
dark see-through apron, wider, lies under it. The lines through the stands go with them, from lane to lane. The network does not change. CLAEX, whose lines were painted already,
only gets the apron, and its lines are forced through their points too.

Only yellow, as on recent aerial imagery: C9 and the SAER, C2 and C8 between their holding positions and the runway, all lines on the runway and the south-west stretch of C6. No line at all through the stands of the first row of shelters. The black stops at plates, NO ENTRY signs, stop bars and the black ground of the holding positions.

It takes the place of the old dark middle lines of C4 and C3. Run it after the other tools; it can be run again: what it wrote before is replaced.

    python reference/tools/centre_black.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from letoxml import XML_PATH
from old_area import DARK, each, look
from runway import HALF, HEADING, latlon
from saer import clean, insert

TAG, FIRST_GROUP, FIRST_LINE, OFF = "Centre black", 12001, 12101, "Centre line painted apart"
YELLOW_TAG = "Centre yellow"
WIDE = .5                                                          # the line of the simulator is about .2 m wide, measured on a capture
TINT, OPACITY, PRIORITY = (50, 47, 44), 205, 1000000018            # faded: the ground shows through
OLD = "TWY C2-C4 C4 centre", "TWY C3 exit middle line"
# places in metres (a along the runway from its centre, x across): a0, x0, a1, x1. In the first ones the simulator goes on drawing the line; on the runway only the black stops
KEPT = [(-1420, -92, -1300, 89.5),                                  # C2 and C8 up to their holding positions
        (-2700, -345, -1866, -316.5)]                               # C6, south-west
RUNWAY = -2700, -32, 2100, 32
JOIN = [("436", "325")]                                             # a gap in the line of C5 before the hangars, closed
# the line behind the shelters is straight on recent aerial imagery, and two lanes fork into it; in the network it breaks at both. Its x, its ends and the nodes left out
REAR, REAR_ENDS, REAR_OUT = -602, ("994", "855"), {"995", "595", "594", "596", "593", "592", "589", "590", "591", "598", "597", "599", "856"}
# how lanes run into the line across them, on the same imagery: last node, where the lane ends (None: at the node), node it does not go on to, where the line is, metres to where each
# branch meets it, metres to where its first direction points, and whether the line runs along the runway
FORKS = [("494", None, None, REAR, (-8, 8), 4.4, True), ("465", None, None, REAR, (-8, 8), 4.4, True),                     # shelters, south-east end
         ("992", -336, "991", -326, (-13, 13), 4, True), ("853", -336, "852", -326, (-14,), 1, True),                      # and north-west end
         ("636", 502, "634", 494, (-7, 10), 1, False),                                                                   # way out of the last lane, east
         ("82", -492, "80", -478.4, (16,), 2, True), ("87", -492, "85", -479.5, (-16, 16), 3, True)]                       # main apron, south
NO_LINES = 243, -592, 324, -340                                     # shelters of the first row: no lines painted through their stands, only traces of old ones
MARKS = r"Hold line|No entry|NO ENTRY|Helipad .* square|stop bar"
CELL = 420, -334                                                    # aprons are cut at each stretch of the runway this long, and at this x
JOINED = 3, 48                                                      # and join, by a line 6 mm wide, parts closer than this: taxiways, and platforms, where the line is over concrete
BEND, MERGE, ONLY = 50, 75, 110                                     # a line goes on through a node if it turns less than this; a branch runs into the other line if it turns less than
                                                                    # this; where there is no other way on, it goes on up to this
STEP = 2.5                                                          # degrees between points of a curve


def places(s):
    (la0, lo0), h = latlon((HALF, 0)), math.radians(HEADING)

    def metres(la, lo):
        e, n = (float(lo) - lo0) * 84771.9, (float(la) - la0) * 111044.2
        return e * math.sin(h) + n * math.cos(h), n * math.sin(h) - e * math.cos(h)
    return metres


def attributes(tag):
    return dict(re.findall(r'(\w+)="([^"]*)"', tag))


def turn(p, q, r):
    u, v = (q[0] - p[0], q[1] - p[1]), (r[0] - q[0], r[1] - q[1])
    return abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))


def soft(points, open_end=(False, False)):
    """The line with its corners rounded, much as the simulator does: each one from up to the middle of a side to up to the middle of the next. With an open end the first
    or last side is only there to run into: the line ends where the curve meets it."""
    out, last = [points[0]], len(points) - 1
    for k in range(1, last):
        p, q, r = points[k - 1:k + 2]
        a, b, angle = math.dist(p, q), math.dist(q, r), turn(p, q, r)
        a, b = min(a / 2, b), min(b / 2, a)
        if angle < .3:
            out.append(q)
            continue
        first = q[0] + (p[0] - q[0]) * a / math.dist(p, q), q[1] + (p[1] - q[1]) * a / math.dist(p, q)
        end = q[0] + (r[0] - q[0]) * b / math.dist(q, r), q[1] + (r[1] - q[1]) * b / math.dist(q, r)
        if k == 1 and open_end[0]:
            out = []
        n = max(2, math.ceil(angle / STEP))
        curve = [tuple((1 - t) ** 2 * first[i] + 2 * t * (1 - t) * q[i] + t * t * end[i] for i in (0, 1)) for t in (j / n for j in range(n + 1))]
        out += curve
        if k == last - 1 and open_end[1]:
            return tidy(out)
    return tidy(out + [points[-1]])


def tidy(points):
    out = [points[0]]
    for p in points[1:]:
        if math.dist(p, out[-1]) > .05:
            out.append(p)
    return out


def chains(paths, at):
    """Lines through the nodes, longest first; the ends that meet another line go on into it."""
    links = {}
    for k, (p, q) in enumerate(paths):
        links.setdefault(p, []).append((k, q))
        links.setdefault(q, []).append((k, p))
    done, out = set(), []
    for k, (p, q) in sorted(enumerate(paths), key=lambda e: -math.dist(at[e[1][0]], at[e[1][1]])):
        if k in done:
            continue
        done.add(k)
        line = [p, q]
        for _ in range(2):
            while True:
                on = [(turn(at[line[-2]], at[line[-1]], at[r]), j, r) for j, r in links[line[-1]] if j not in done and r not in line]
                if not on or min(on)[0] > (BEND if len(links[line[-1]]) > 2 else ONLY):
                    break
                _, j, r = min(on)
                done.add(j)
                line.append(r)
            line.reverse()
        out.append(line)
    curves, ends = [], []
    for line in out:
        points, opened, goals = [at[p] for p in line], [], []
        for _ in range(2):
            points.reverse()
            line.reverse()
            on = [(turn(points[-2], points[-1], at[r]), r) for _, r in links[line[-1]] if r != line[-2]]
            opened.append(bool(on) and .3 < min(on)[0] < MERGE)
            goals.append(at[min(on)[1]] if on and min(on)[0] < MERGE else None)
            if opened[-1]:
                points.append(at[min(on)[1]])
                line.append(min(on)[1])
        curves.append(soft(points, tuple(opened)))
        ends.append(goals)
    lines = [LineString(c) for c in curves]
    for k, (curve, goals) in enumerate(zip(curves, ends)):              # where the other line has a curve of its own there, on along the side until it is met
        others = unary_union(lines[:k] + lines[k + 1:])
        for at_end, goal in enumerate(goals):
            tip = curve[-at_end]
            if goal and others.distance(Point(tip)) > .01:
                way = LineString([tip, goal])
                on = next((q for q in (way.interpolate(d / 20) for d in range(1, int(way.length * 20) + 1)) if others.distance(q) < .01), None)
                if on:
                    curve.insert(len(curve) if at_end else 0, (on.x, on.y))
    return curves


def marks(s, metres):
    out = []
    for head, body in re.findall(r"<Apron ([^>]*)>(.*?)</Apron\s*>", s, re.S):
        h = attributes(head)
        if re.search(MARKS, h.get("displayName", "")) or h.get("groupIndex") == "334" or h["priority"] == "1000000017":        # the last two: black grounds of C1 and C63
            out.append(Polygon([metres(*v) for v in re.findall(r'<Vertex lat="([-\d.]+)" lon="([-\d.]+)"', body)]).buffer(0).buffer(.05))
    return out


def unpainted(paths, at):
    """The paths without those from the stands in NO_LINES to the lanes at both sides."""
    a0, x0, a1, x1 = NO_LINES
    links = {}
    for q in paths:
        for n in q:
            links.setdefault(n, []).append(q)
    ends, out = [n for n in links if n.startswith("stand ") and a0 < at[n][0] < a1 and x0 < at[n][1] < x1], set()
    while ends:
        n = ends.pop()
        for q in links[n]:
            if q not in out:
                out.add(q)
                ends += [m for m in q if m != n and len(links[m]) < 3]
    return [q for q in paths if q not in out]


def repaint(s, metres):
    """Switches off the centre lines that get a border. Gives the text and the curves that take their place."""
    c9 = [n["index"] for n in map(attributes, re.findall(r"<TaxiName [^>]*>", s)) if n["name"] == "C9"]
    at = {p["index"]: metres(p["lat"], p["lon"]) for p in map(attributes, re.findall(r"<TaxiwayPoint [^>]*>", s))}
    at.update({"stand " + p["index"]: metres(p["lat"], p["lon"]) for p in map(attributes, re.findall(r"<TaxiwayParking [^>]*>", s))})
    zones, chosen = [box(*z) for z in KEPT], []

    def switch(kind):
        def one(m):
            p = attributes(m[0])
            start, end = p["start"], p["end"] if kind == "TAXI" else "stand " + p["end"]
            joined = (start, end) in JOIN
            if p["type"] != kind or (p.get("centerLine") != "TRUE" and not joined) or p.get("name") in c9 or at[start] == at[end]:
                return m[0]
            if kind == "PARKING" and not any(start in q for q in chosen):
                return m[0]
            side = LineString([at[start], at[end]])
            if side.length < .01 or any(z.covers(side) for z in zones):
                return m[0]
            chosen.append((start, end))
            if joined:
                return m[0]
            assert "displayName" not in p, p
            return m[0].replace("<TaxiwayPath ", f'<TaxiwayPath displayName="{OFF}" ').replace('centerLine="TRUE"', 'centerLine="FALSE"')
        return one

    for kind in ("TAXI", "PARKING"):
        s = re.sub(r"<TaxiwayPath [^>]*>", switch(kind), s)
    s = re.sub(r'<PaintedLine displayName="CLAEX taxi line[^>]*>', lambda m: m[0].replace('trueAngle="NONE"', 'trueAngle="ALL_POINTS"'), s)
    chosen = [q for q in unpainted(chosen, at) if not REAR_OUT & set(q)] + [REAR_ENDS]
    for end in REAR_ENDS:
        at[end] = at[end][0], REAR
    for node, x, cut, _, _, _, along in FORKS:
        if cut:
            assert any(set(q) == {node, cut} for q in chosen), node
            chosen = [q for q in chosen if set(q) != {node, cut}] + [(node, "end " + node)]
            p, q = at[node], at[cut]
            t = (x - p[along]) / (q[along] - p[along])
            at["end " + node] = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    curves = chains(chosen, at)
    lines = unary_union([LineString(c) for c in curves])
    for node, _, cut, line, reaches, lean, along in FORKS:
        turned = lambda p: tuple(p) if along else tuple(p)[::-1]
        a, x = turned(at["end " + node if cut else node])
        for reach in reaches:
            end = a + reach
            on = nearest_points(lines.intersection(LineString([turned((end, line - 1.5)), turned((end, line + 1.5))])), Point(turned((end, line))))[0]
            on = turned((on.x, on.y))[1]
            curves.append([turned((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip((a, x), (a + math.copysign(lean, reach), on), (end, on))) for t in (k / 16 for k in range(17))])
    return s, curves


def black(s, metres, curves):
    lines = [LineString(c) for c in curves]
    for name, body in re.findall(r'<PaintedLine [^>]*displayName="(CLAEX taxi line)[^>]*>(.*?)</PaintedLine\s*>', s, re.S):
        lines.append(LineString([metres(*v) for v in re.findall(r'<Vertex lat="([-\d.]+)" lon="([-\d.]+)"', body)]))
    bare = [box(*z) for z in KEPT + [RUNWAY]] + marks(s, metres)
    ink = unary_union([line.buffer(WIDE / 2, cap_style="round", quad_segs=2) for line in lines]).difference(unary_union(bare)).simplify(.008)
    a0, _, a1, _ = ink.bounds
    out = []
    for k in range(math.floor(a0 / CELL[0]), math.ceil(a1 / CELL[0])):
        for low, high, gap in ((-1000, CELL[1], JOINED[1]), (CELL[1], 1000, JOINED[0])):
            part = ink.intersection(box(k * CELL[0], low, (k + 1) * CELL[0], high))
            part = unary_union([p for p in getattr(part, "geoms", [part]) if p.area > .3])
            if part.area > .3:
                out += each("", look(DARK, TINT, PRIORITY, OPACITY), list(getattr(part, "geoms", [part])), gap)
    return ink, [(f"{k}", style, points) for k, (_, style, points) in enumerate(out, 1)]


def restore(s):
    s = clean(clean(s, TAG), YELLOW_TAG)
    return re.sub(rf'<TaxiwayPath displayName="{OFF}" [^>]*>', lambda m: m[0].replace(f' displayName="{OFF}"', "").replace('centerLine="FALSE"', 'centerLine="TRUE"'), s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = restore(s)
    for name in OLD:
        s = re.sub(r'\t*<Apron displayName="%s"(?:(?!</Apron).)*</Apron\s*>\r?\n' % name, "", s, flags=re.S)
    metres = places(s)
    s, curves = repaint(s, metres)
    lines = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    ink, flat = black(s, metres, curves)
    place = lambda p: latlon((p[0] + HALF, p[1]))
    s = insert(s, nl, TAG, FIRST_GROUP, HEADING, place, flat, [])
    text = []
    for k, curve in enumerate(curves):
        text.append(f'\t\t\t<PaintedLine displayName="{YELLOW_TAG} {k + 1}" parentGroupID="1" groupIndex="{FIRST_LINE + k}" type="DEFAULT" outlineType="NO_OUTLINE" trueAngle="ALL_POINTS">')
        text += ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % place(p) for p in curve] + ["\t\t\t</PaintedLine>"]
    lines = lines.rstrip(" \t") + "".join(t + nl for t in text) + "\t\t"
    s = s[:s.index("<PaintedElements>")] + lines + s[s.index("</PaintedElements>"):]
    print(f"{len(curves)} lines, {sum(map(len, curves))} points; {len(flat)} aprons, {ink.area / WIDE:.0f} m of black, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
