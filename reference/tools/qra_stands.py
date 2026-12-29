"""Put a combat stand in each bay of the two alert hangars (QRA) in LETO.xml, joined to the taxi network, to start or park there.

NE_PARKING 1 and 2 are the bays of the northern hangar, south and north; E_PARKING 1 and 2 those of the old one, north and south.
The author's points and paths stay as they are. In the northern hangar his path ends at the middle pillar, so two new ones leave it where the
painted lines do and follow them into the bays. In the old one his paths already go through the bays: each stand is on one of them and is joined
to its two ends. Of the two in the north bay only the outer one is used: an F-18 on the other one touches the arch.
The paths draw nothing. It can be run again: what it wrote before is replaced.

    python reference/tools/qra_stands.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from qra_north import FRONT, KX, KY, latlon

FIRST_GROUP, GROUPS = 23200, 100
SURFACE = "{052FEFB1-11E3-4951-B5C4-D93CE253FD9E}"       # as the author's taxi paths
RADIUS = 11                                              # as the other fighter stands
ENTRY = "1085"                                           # the author's point of C7 before the platform
FORK = (-.1, 62.1)                                       # in the frame of qra_north.py, like the rest
WAY = [(4.1, 53.5), (7.7, 48.6), (11, 44.9), (13.4, 41.1), (14.6, 36.6), (14.9, 30.7), (14.8, 22.4)]
STAND = (14.9, .5)
OLD = [("447", "616", 17.6), ("443", "626", 18.1)]       # points in front of and behind each bay of the old hangar, metres from the first to the stand


def insert(s, nl):
    ours = "|".join(str(FIRST_GROUP + i) for i in range(GROUPS))
    s = re.sub(rf'\t*<Taxiway(?:Point|Parking|Path) [^>]*groupIndex="(?:{ours})"[^>]*/>\r?\n', "", s)
    if re.search(rf'groupIndex="(?:{ours})"', s):
        raise SystemExit("group indices already in use")
    at = {m[1]: (float(m[2]), float(m[3])) for m in re.finditer(r'<TaxiwayPoint [^>]*\bindex="(\d+)"[^>]*\blat="([^"]*)" lon="([^"]*)"', s)}
    free = 1 + max(int(i) for i in re.findall(r'<Taxiway(?:Point|Parking) [^>]*\bindex="(\d+)"', s))         # points and stands share the numbers
    out = {"TaxiwayPoint": [], "TaxiwayParking": [], "TaxiwayPath": []}

    def add(tag, text):
        out[tag].append(f'\t\t<{tag} parentGroupID="1" groupIndex="{FIRST_GROUP + sum(map(len, out.values()))}" {text}/>')

    def point(place):
        nonlocal free
        add("TaxiwayPoint", f'index="{free}" type="NORMAL" orientation="FORWARD" lat="%.14f" lon="%.14f"' % place)
        free += 1
        return str(free - 1)

    def path(kind, start, end, width):
        add("TaxiwayPath", f'type="{kind}" surface="{SURFACE}" centerLine="FALSE" start="{start}" end="{end}" width="{width:.6f}" '
            'weightLimit="0" name="0" drawSurface="FALSE" drawDetail="FALSE" groundMerging="FALSE" '
            'excludeVegetationAround="TRUE" excludeVegetationInside="TRUE"')

    def stand(name, number, place, heading, points):
        nonlocal free
        add("TaxiwayParking", f'index="{free}" type="RAMP_MIL_COMBAT" lat="%.14f" lon="%.14f" ' % place
            + f'heading="{heading:.6f}" radius="{RADIUS:.6f}" name="{name}" number="{number}" suffix="NONE" numberMarking="FALSE" '
            'has3DMesh="FALSE" drawDirt="FALSE" touchdown="FALSE" centralZone="FALSE" helicopterStand="FALSE" alignmentLine="FALSE" '
            'collocatedWithTLOF="FALSE" numberBiasX="0.000000" numberBiasZ="0.000000" numberHeading="0.000000"')
        for p in points:
            path("PARKING", p, free, 2 * RADIUS)
        free += 1

    fork = point(latlon(*FORK))
    path("TAXI", ENTRY, fork, 15)
    for number, side in ((1, -1), (2, 1)):
        before = fork
        for x, y in WAY:
            after = point(latlon(side * x, y))
            path("TAXI", before, after, 15)
            before = after
        stand("NE_PARKING", number, latlon(side * STAND[0], STAND[1]), FRONT, [before])
    for number, (front, back, metres) in enumerate(OLD, 1):
        (la, lo), (lb, lp) = at[front], at[back]
        n, e = (la - lb) * KY, (lo - lp) * KX
        k = metres / math.hypot(n, e)
        stand("E_PARKING", number, (la + (lb - la) * k, lo + (lp - lo) * k), math.degrees(math.atan2(e, n)) % 360, [front, back])
    for tag, new in out.items():
        i = s.index(nl, s.rindex(f"<{tag} ")) + len(nl)
        s = s[:i] + nl.join(new) + nl + s[i:]
    return s, ", ".join(f"{len(v)} {k}" for k, v in out.items())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    s, summary = insert(s, "\r\n" if "\r\n" in s else "\n")
    print(summary)
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
