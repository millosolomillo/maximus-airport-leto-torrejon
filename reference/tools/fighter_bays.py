"""Make the taxi lines of the five fighter bays of the holding bay of runway 22 reach the hold line square, with round curves, in LETO.xml.

The hold points of the bays and the long diagonals stay where their author put them. Between them each line goes straight down from the
hold point and then along an arc that touches the diagonal; beyond the hold line it leaves straight too and turns onto the line beside the
runway. The points that were there are used, and more are added between them. The first bay is seen in the imagery to go like that.
To be run once: it stops if the points have been added already.

    python reference/tools/fighter_bays.py [--xml PATH] [--write]
"""
import argparse, math, re

from letoxml import XML_PATH
from runway import HALF, latlon

# hold point; points of the curve before it, from the hold point down; far end of the diagonal; points of the curve beyond it
BAYS = [("386", ("387", "376", "349"), "358", ("375", "412", "374")), ("390", ("389", "388", "373"), "354", ("411", "391", "364")),
        ("396", ("416", "395", "393", "20"), "355", ("394", "413", "365")), ("399", ("398", "417", "372", "397"), "381", ("414", "400", "366")),
        ("405", ("368", "423", "369", "403"), "370", ("408", "415", "404"))]
MAIN = "103", "350"                         # the way to the runway: its hold point goes in line with the point before it


def frame(lat, lon):
    """Metres from the middle of the runway, along it and to its north-west: what latlon() does, the other way."""
    (la, lo), (la1, lo1), (la2, lo2) = latlon((HALF, 0)), latlon((HALF + 1000, 0)), latlon((HALF, 1000))
    a, b, c, d = la1 - la, la2 - la, lo1 - lo, lo2 - lo
    y, x, size = lat - la, lon - lo, a * d - b * c
    return (y * d - b * x) / size * 1000, (a * x - y * c) / size * 1000


def ways(at):
    """The points of each curve, one by one: name of the point, or None if it is new, and its place."""
    out = []
    for hold, down, far, up in BAYS:
        a0, x0 = at[hold]
        f, e = at[far], at[down[-1]]
        slope = (e[1] - f[1]) / (e[0] - f[0])
        corner = a0, f[1] + slope * (a0 - f[0])
        reach, turn = math.dist(e, corner), math.pi / 2 - math.atan(slope)
        r, n = reach / math.tan(turn / 2), 2 * (len(down) - 1)
        arc = [(None if k % 2 else down[k // 2], (a0 - r + r * math.cos(turn * k / n), corner[1] + reach - r * math.sin(turn * k / n))) for k in range(n + 1)]
        out.append([(hold, at[hold]), (None, (a0, arc[0][1][1] + min(3, (x0 - arc[0][1][1]) / 2)))] + arc)
        (_, x1), (a2, x2) = at[up[0]], at[up[-1]]
        out.append([(hold, at[hold])] + [(None if k % 2 else up[k // 2], (a2 + (a0 - a2) * math.cos(math.pi * k / 8), x1 + (x2 - x1) * math.sin(math.pi * k / 8))) for k in range(5)])
    return out


def places(s):
    """Where each point of the taxiways is."""
    return {m[1]: frame(float(m[2]), float(m[3])) for m in re.finditer(r'<TaxiwayPoint [^>]*\bindex="(\d+)"[^>]*\blat="([^"]*)" lon="([^"]*)"', s)}


def lay(s, nl, chains, moved=None):
    """The lines through those places: points that have a name are moved there, and the new ones split the paths between them."""
    at, moved = places(s), dict(moved or {})
    index = max(int(i) for i in re.findall(r'<Taxiway(?:Point|Parking) [^>]*\bindex="(\d+)"', s))            # points and stands share the numbers
    used = {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)}
    numbers = (g for g in range(1 + max(int(g) for g in re.findall(r'<Taxiway(?:Point|Path|Parking) [^>]*groupIndex="(\d+)"', s)), 10 ** 6) if g not in used)
    fresh = []
    for way in chains:
        names = []
        for name, place in way:
            if name is None:
                index += 1
                name = str(index)
                lat, lon = latlon((HALF + place[0], place[1]))
                fresh.append(f'\t\t<TaxiwayPoint parentGroupID="1" groupIndex="{next(numbers)}" index="{name}" type="NORMAL" orientation="FORWARD" lat="{lat:.14f}" lon="{lon:.14f}"/>{nl}')
            elif math.dist(place, at[name]) > .001:
                moved[name] = place
            names.append(name)
        old = [n for (n, _) in way if n]                                                     # each path between two old points becomes a chain
        for p, q in zip(old, old[1:]):
            chain = names[names.index(p):names.index(q) + 1]
            found = [m for m in re.finditer(r'\t*<TaxiwayPath [^>]*start="(\d+)" end="(\d+)"[^>]*?(?:/>|>(?:(?!<TaxiwayPath).)*?</TaxiwayPath>)\r?\n', s, re.S) if {m[1], m[2]} == {p, q}]
            if len(found) != 1:
                raise SystemExit(f"no single path between points {p} and {q}: done already?")
            m = found[0]
            chain = chain if m[1] == p else chain[::-1]
            pieces = [m[0].replace(f'start="{m[1]}"', f'start="{b}"').replace(f'end="{m[2]}"', f'end="{c}"') for b, c in zip(chain, chain[1:])]
            pieces = pieces[:1] + [re.sub(r'groupIndex="\d+"', f'groupIndex="{next(numbers)}"', t) for t in pieces[1:]]
            s = s[:m.start()] + "".join(pieces) + s[m.end():]
    for name, place in moved.items():
        lat, lon = latlon((HALF + place[0], place[1]))
        s, n = re.subn(r'(<TaxiwayPoint [^>]*\bindex="%s"[^>]*\blat=")[^"]*(" lon=")[^"]*"' % name, lambda m: f'{m[1]}{lat:.14f}{m[2]}{lon:.14f}"', s)
        assert n == 1, name
    last = list(re.finditer(r"\t*<TaxiwayPoint [^>]*/>\r?\n", s))[-1].end()
    s = s[:last] + "".join(fresh) + s[last:]
    return s, moved, fresh, at


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    at = places(s)
    s, moved, fresh, at = lay(s, nl, ways(at), {MAIN[0]: (at[MAIN[1]][0] + .05, at[MAIN[0]][1])})
    print(f"{len(moved)} points moved, at most {max(math.dist(p, at[n]) for n, p in moved.items()):.1f} m; {len(fresh)} added")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
