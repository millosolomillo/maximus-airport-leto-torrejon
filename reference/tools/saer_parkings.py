"""Make the painted stands of the SAER apron (PE9) real parkings in LETO.xml, joined to C9 by taxi paths.

N_PARKING 1 to 8 are the helicopter stands and 9 to 11 the aeroplane ones, as numbered on the plates. Aeroplanes come in
along the painted loop and leave forwards, so their parkings have a path on each side, as the author's have.
The paths draw nothing: saer.py paints the lines. It can be run again: what it wrote before is replaced.

    python reference/tools/saer_parkings.py [--xml PATH] [--write]
"""
import argparse
import re

from letoxml import XML_PATH
from saer import BEARING, COLUMNS, PLANES, ROWS, latlon

FIRST_GROUP, GROUPS = 5400, 200
ENTRY = "28"                                             # the author's last node of C9, at the edge of the apron
SURFACE = "{052FEFB1-11E3-4951-B5C4-D93CE253FD9E}"       # as the author's taxi paths
HELICOPTER = ("HELICOPTER", 9)                           # type, radius
AEROPLANE = ("RAMP_MIL_CARGO", 14)
PLANE_AT, PLANE_HEADING = (32, 38.2), 13.0               # in the first loop; as the aeroplane seen on imagery
MIDDLE, WEST = 123.3, 67.0                               # the two taxi lines along the stands


def network():
    """Nodes {name: point}, taxi paths [(a, b)], parkings [(number, look, point, heading, nodes)] in the frame of saer.py."""
    node = {"join": (139.5, 18.9), "turn": (127, 28.8), "middle": (MIDDLE, 35.5), "south": (84, 20.9), "bend": (71.3, 26.3)}
    taxi = [("in", "join"), ("join", "turn"), ("turn", "middle"), ("join", "south"), ("south", "bend")]
    parkings = []

    before = "middle"
    for k, t in enumerate(ROWS):
        name = f"row{k}"
        node[name] = (MIDDLE, t)
        taxi.append((before, name))
        before = name
        for (_, _, centre, _), first, way in zip(COLUMNS, (1, 5), (180, 0)):
            parkings.append((first + k, HELICOPTER, (centre, t), (BEARING + way) % 360, [name]))

    west = {35.3}
    for k, up in enumerate(PLANES):
        t, leave = 20.9 + up, 42.3 + up
        west |= {t, leave}
        node |= {f"stop{k}": (31.8, t), f"loop{k}": (26.6, 32 + up), f"exit{k}": (45, leave)}
        taxi += [(f"w{t:.1f}", f"stop{k}"), (f"stop{k}", f"loop{k}"), (f"exit{k}", f"w{leave:.1f}")]
        parkings.append((9 + k, AEROPLANE, (PLANE_AT[0], PLANE_AT[1] + up), PLANE_HEADING, [f"loop{k}", f"exit{k}"]))
    west = sorted(west)
    node |= {f"w{t:.1f}": (WEST, t) for t in west}
    taxi += [(f"w{a:.1f}", f"w{b:.1f}") for a, b in zip(west, west[1:])] + [("bend", "w35.3"), ("south", "w20.9")]
    return node, taxi, sorted(parkings)


def insert(s, nl, first, entry, name, place, node, taxi, parkings):
    """Write these nodes, paths and parkings into the text of LETO.xml, replacing those of the same groups.

    `entry` is the existing node called "in"; `place` gives the latitude and longitude of a point. Returns the text and a summary."""
    ours = "|".join(str(first + i) for i in range(GROUPS))
    s = re.sub(rf'\t*<Taxiway(Point|Parking|Path) [^>]*groupIndex="({ours})"[^>]*/>\r?\n', "", s)
    if re.search(rf'groupIndex="({ours})"', s):
        raise SystemExit("group indices already in use")
    assert re.search(rf'<TaxiwayPoint [^>]*\bindex="{entry}"', s)
    free = 1 + max(int(i) for i in re.findall(r'<Taxiway(?:Point|Parking) [^>]*\bindex="(\d+)"', s))
    group = first

    def add(tag, text):
        nonlocal group
        out[tag].append(f'\t\t<{tag} parentGroupID="1" groupIndex="{group}" {text}/>')
        group += 1

    def path(kind, start, end, width):
        add("TaxiwayPath", f'type="{kind}" surface="{SURFACE}" centerLine="FALSE" start="{start}" end="{end}" width="{width:.6f}" '
            'weightLimit="0" name="0" drawSurface="FALSE" drawDetail="FALSE" groundMerging="FALSE" '
            'excludeVegetationAround="TRUE" excludeVegetationInside="TRUE"')

    out = {"TaxiwayPoint": [], "TaxiwayParking": [], "TaxiwayPath": []}
    index = {"in": entry}
    for key, p in node.items():
        index[key] = str(free)
        add("TaxiwayPoint", f'index="{free}" type="NORMAL" orientation="FORWARD" lat="%.14f" lon="%.14f"' % place(p))
        free += 1
    for p, q in taxi:
        path("TAXI", index[p], index[q], 15)
    for number, (kind, radius), p, heading, nodes in parkings:
        add("TaxiwayParking", f'index="{free}" type="{kind}" lat="%.14f" lon="%.14f" ' % place(p)
            + f'heading="{heading:.6f}" radius="{radius:.6f}" name="{name}" number="{number}" suffix="NONE" numberMarking="FALSE" '
            'has3DMesh="FALSE" drawDirt="FALSE" touchdown="FALSE" centralZone="FALSE" helicopterStand="FALSE" alignmentLine="FALSE" '
            'collocatedWithTLOF="FALSE" numberBiasX="0.000000" numberBiasZ="0.000000" numberHeading="0.000000"')
        for n in nodes:
            path("PARKING", index[n], free, 2 * radius)
        free += 1
    assert group <= first + GROUPS
    for tag, new in out.items():
        at = s.index(nl, s.rindex(f"<{tag} ")) + len(nl)
        s = s[:at] + nl.join(new) + nl + s[at:]
    return s, ", ".join(f"{len(v)} {k}" for k, v in out.items())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s, summary = insert(s, nl, FIRST_GROUP, ENTRY, "N_PARKING", latlon, *network())
    print(summary)
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
