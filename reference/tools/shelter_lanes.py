"""Moves the two outer taxi lanes of the shelters to their real place in LETO.xml. They were 3 to 5 m too far to the north-east, measured on recent aerial imagery; the two in the middle are right.

Only nodes of the taxi network move. The curve of each entry slides along its own straight, so it keeps its shape and its heading into the shelter; parkings stay where they are.
It can be run again: a lane already in its place does not move.

    python reference/tools/shelter_lanes.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from runway import HALF, HEADING, latlon

# metres along the runway from its centre: place of the lane, and its nodes from the main taxiway on
LANES = [(242.4, "991 992 872 881 906 915 932 949 966 982 993"), (494.0, "852 853 724 749 758 783 800 634 817 834 851 854")]
CORNERS = [("994", "993"), ("855", "854")]                          # node at the far corner, that moves like this one


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    (la0, lo0), h = latlon((HALF, 0)), math.radians(HEADING)
    tags = lambda kind: [dict(re.findall(r'(\w+)="([^"]*)"', m)) for m in re.findall(rf"<{kind} [^>]*>", s)]
    at, links, stands = {}, {}, {}
    for p in tags("TaxiwayPoint"):
        e, n = (float(p["lon"]) - lo0) * 84771.9, (float(p["lat"]) - la0) * 111044.2
        at[p["index"]] = e * math.sin(h) + n * math.cos(h), n * math.sin(h) - e * math.cos(h)
    for p in tags("TaxiwayPath"):
        if p["type"] == "PARKING":
            stands[p["start"]] = p["end"]
        else:
            links.setdefault(p["start"], []).append(p["end"])
            links.setdefault(p["end"], []).append(p["start"])
    move = {}
    for place, nodes in LANES:
        nodes = nodes.split()
        for node in nodes:
            back = place - at[node][0]
            entry = [node]                                          # from the lane to the node of the parking
            while entry[-1] not in stands:
                on = [q for q in links[entry[-1]] if q not in nodes and q not in entry]
                if len(on) != 1 or len(entry) > 20 or (len(entry) == 1 and len(links[node]) != 3):
                    entry = [node]
                    break
                entry.append(on[0])
            if len(entry) > 4:
                (a0, x0), (a1, x1) = at[entry[-2]], at[entry[-1]]
                shift = back, back * (x1 - x0) / (a1 - a0)
                move.update({q: shift for q in entry[:-1]})
            else:
                move[node] = back, 0
            print(node, "%.2f %.2f" % move[node], len(entry) - 1)
    for corner, node in CORNERS:
        move[corner] = move[node]
    for node, (da, dx) in move.items():
        if math.hypot(da, dx) < .02:
            continue
        lat, lon = latlon((at[node][0] + da + HALF, at[node][1] + dx))
        s, n = re.subn(r'(<TaxiwayPoint [^>]*\bindex="%s"[^>]*\blat=")[^"]*(" lon=")[^"]*"' % node, lambda m: f'{m[1]}{lat:.14f}{m[2]}{lon:.14f}"', s)
        assert n == 1, node
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
