"""Paint the yellow taxi lines in use on the CLAEX apron (PE7) in LETO.xml and the plates beside them, and add two parkings.

Measured on recent aerial imagery, in metres along the runway bearing from NORTH_O and to the left of it. The imagery also shows
pale lines about 2 m from these, circles, a wheel and a triangle: old markings that were removed, not painted here. The number 1
on the plates is the author's reading; a third plate, right of the way in, was removed too. The first path of the apron no longer paints its own centreline.
The parkings (NW_PARKING 1 and 2) are on the first and third lines of the north row, the first where imagery shows an aeroplane:
in from the middle taxi line, out forwards along the northern one. Their taxi paths draw nothing.
It can be run again: what it wrote before is replaced. Run it after saer.py and saer_parkings.py.

    python reference/tools/claex.py [--xml PATH] [--write]
"""
import argparse
import math
import re

import numpy as np

from letoxml import XML_PATH
from saer import BLACK, TAXI, YELLOW, box, clean, grown, insert, smooth, text
from saer_parkings import insert as insert_parkings
from taxiways import NORTH_B, NORTH_O
from twy_lights import KX, KY, LAT0, LON0

TAG = "CLAEX"
FIRST_GROUP = 5601
OLD_PATH = ("0", "1")                                            # taxi path that painted a line up the middle of the apron

IN = [(-1348.7, 506.2), (-1348.1, 510)]                          # the end of C8
WEST = [(-1350.6, 518.5), (-1353.5, 526), (-1356, 534), (-1356.9, 541)]
SOUTH = [(-1318, 518.8), (-1290, 518), (-1250, 517.2), (-1215, 516.6)]
NORTH = [(-1355.9, 606), (-1354.8, 609), (-1353.2, 612), (-1350.7, 614.7), (-1346.5, 616), (-1340, 616), (-1310, 615.4),
         (-1290, 614.8), (-1250, 613.8), (-1230, 613.4), (-1215, 613.3), (-1209.5, 612.6), (-1206, 610.8), (-1203.7, 607.8),
         (-1202.6, 604.5), (-1202.3, 600), (-1202.8, 573), (-1204, 535), (-1204.3, 526.5), (-1205.5, 522.5), (-1208, 519.3),
         (-1211, 517.4), (-1215, 516.6), (-1220, 516.7)]
MIDDLE = [(-1356.7, 553), (-1356.3, 558.5), (-1355, 562), (-1352.7, 564.9), (-1349.5, 566.6), (-1345, 567), (-1320, 566.1), (-1300, 565.4),
          (-1287, 565), (-1271, 564.6), (-1252, 564.2), (-1248.7, 563.5), (-1246.2, 561.6), (-1244.8, 558.7), (-1244.4, 555)]
# loop in the north-west corner
CORNER = [(-1356.4, 594), (-1355.4, 599.5), (-1353.5, 602.9), (-1350, 605), (-1345, 605.6), (-1340, 605.4), (-1336, 604.3), (-1332, 601.2),
          (-1326.5, 594), (-1322.5, 587.5), (-1320.8, 581.5), (-1322, 577.5), (-1325, 574.5), (-1329.5, 572.3), (-1336, 570), (-1342, 567.7),
          (-1347, 567)]
# south row: top and bottom of each line up from the southern taxi line
COLUMNS = [(-1320.8, -1321.6), (-1298.4, -1298.9), (-1280.6, -1281.2), (-1262.8, -1263.1), (-1244.4, -1245.2)]
# north row: from the northern taxi line down to the middle one, and on to the two nearest lines of the south row
UPPER = [(-1295.5, 615, -1287.9, -1288.6), (-1279, 614.5, -1270.3, -1270.8), (-1260.5, 614.1, -1252.1, -1253.3)]
LAST = [(-1231, 613.4), (-1227.3, 612.2), (-1224.7, 609.3), (-1223.3, 605.3), (-1223.1, 600), (-1224.1, 571), (-1224.9, 535),
        (-1225.3, 526.5), (-1227, 522.4), (-1230, 519.2), (-1233.5, 517.4), (-1239, 516.9)]
PLATES = [(-1349.85, 505.2, 1.5, 3), (-1355.2, 553.7, 1.7, 3)]                 # each with a 1, read when coming in

FIRST_PARKING_GROUP = 5700
FIGHTER = ("RAMP_MIL_COMBAT", 11)                                # type and radius, as the author's
STANDS = [(-1288.2, 594), (-1252.5, 594)]


def network():
    """Nodes, taxi paths and parkings, as in saer_parkings.py, along the painted lines."""
    node = {"a": (-1353.5, 526), "b": (-1356.9, 541), "c": (-1356.5, 556), "d": (-1349.5, 566.5), "m0": (-1294, 565.3), "m1": (-1258.5, 564.4),
            "up0": (-1288.7, 573.5), "up1": (-1253.4, 573.5), "out0": (-1287.9, 605.5), "out1": (-1252.1, 605.5),
            "turn0": (-1290.5, 611.5), "turn1": (-1254.8, 611), "n0": (-1296, 615), "n1": (-1261, 614.1),
            "nw": (-1346.5, 616), "corner": (-1354.6, 609.5), "west": (-1356.4, 595)}
    chains = ["in a b c d m0 m1", "m0 up0", "m1 up1", "out0 turn0 n0 nw corner west c", "out1 turn1 n1 n0"]
    taxi = [pair for c in chains for pair in zip(c.split(), c.split()[1:])]
    return node, taxi, [(k + 1, FIGHTER, p, (NORTH_B - 90) % 360, [f"up{k}", f"out{k}"]) for k, p in enumerate(STANDS)]


def lines():
    """Paths of the lines in use."""
    out = [IN + WEST + [(-1356.6, 575), (-1356.4, 595)] + NORTH,
           IN + [(-1346.8, 512.8), (-1344.3, 515.9), (-1341, 518), (-1336.5, 519), (-1330, 519.2)] + SOUTH,
           MIDDLE + [(-1245, 530), (-1245.2, 526.5)], CORNER, LAST]
    south = lambda s: (s, 519.2 if s < -1337 else float(np.interp(s, *zip((-1330, 519.2), *SOUTH))))
    for top, low in COLUMNS:
        out.append([(top, 558.5), (low, 526.5)])
        for way in (-1, 1):
            out.append([(low, 530), (low, 526.5), (low + way * 1.7, 523.3), (low + way * 4.3, 520.3), south(low + way * 7.5), south(low + way * 11)])
    out.append([(-1330, 566.5), (-1325.5, 565.7), (-1322.4, 563.4), (-1321, 560.5), (-1320.8, 556)])
    for k, (s, t, top, low) in enumerate(UPPER):
        out.append([(s - 4, t + .1), (s, t), (s + 4, 612.6), (s + 6.3, 609.8), (top, 605.5), (top, 600), (low, 575)])
        for (end, _), way in ((COLUMNS[k + 1], -1), (COLUMNS[k + 2], 1)):
            out.append([(low, 578), (low, 573.5), (low + way * 1.3, 570), ((low + end) / 2, 565.7), (end - way * 1.2, 561.5), (end, 557.5), (end, 554)])
    return [("taxi line", TAXI, smooth(p, 1.2)) for p in out]


def latlon(p):
    a = math.radians(NORTH_B)
    x = (NORTH_O[1] - LON0) * KX + p[0] * math.sin(a) - p[1] * math.cos(a)
    y = (NORTH_O[0] - LAT0) * KY + p[0] * math.cos(a) + p[1] * math.sin(a)
    return LAT0 + y / KY, LON0 + x / KX


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s, n = re.subn(r'<TaxiwayPath [^>]*start="%s" end="%s"[^>]*>' % OLD_PATH, lambda m: m[0].replace('centerLine="TRUE"', 'centerLine="FALSE"'), s)
    assert n == 1
    flat = [("plate border", BLACK, grown(box(*p), .3)) for p in PLATES] + [("plate", YELLOW, box(*p)) for p in PLATES]
    flat += [("number", BLACK[:3] + (5,), q) for p in PLATES for q in text("1", p[:2], (0, 1), 1.9)]
    painted = lines()
    s = insert(clean(s, TAG), nl, TAG, FIRST_GROUP, NORTH_B, latlon, flat, painted)
    s, summary = insert_parkings(s, nl, FIRST_PARKING_GROUP, OLD_PATH[0], "NW_PARKING", latlon, *network())
    print(f"{len(flat)} aprons, {len(painted)} lines, {summary}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
