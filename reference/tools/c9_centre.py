"""Move the centre line of taxiway C9 onto the painted one, from the SAER apron to its last bend, in LETO.xml.

C9 was a single straight line 1.7 m to one side: 6.1 m from one edge line and 9.5 m from the other. The painted line was fitted on
recent aerial imagery every 30 m and round the bend, and corrected by the 0.3 m between that imagery and our edge lines, which are
where they should be. The simulator draws the line on the taxi paths, so only the nodes move. Node 26 is the holding point,
89 m from the runway, where the author had it and where it is painted. It can be run again.

    python reference/tools/c9_centre.py [--xml PATH] [--write]
"""
import argparse
import re

from letoxml import XML_PATH

NODES = {                                          # index: latitude, longitude; from the SAER apron (28) to C8
    "28": (40.50076529, -3.44985099),
    "27": (40.50101219, -3.44320635),
    "448": (40.50101206, -3.44319297),
    "451": (40.50101052, -3.44312873),
    "453": (40.50100021, -3.44307986),
    "452": (40.50098047, -3.44304214),
    "450": (40.50095542, -3.44300372),
    "449": (40.50094846, -3.44299389),
    "26": (40.50061392, -3.44252582),
    "332": (40.50032698, -3.44212485),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    for i, (lat, lon) in NODES.items():
        s, k = re.subn(rf'(<TaxiwayPoint [^>]*\bindex="{i}" [^>]*lat=")[^"]*(" lon=")[^"]*"', rf'\g<1>{lat:.14f}\g<2>{lon:.14f}"', s)
        assert k == 1, i
    print(f"{len(NODES)} nodes")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
