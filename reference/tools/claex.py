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

END = (-1348.7, 506.2)                                           # where the centreline of C8 stops
WEST = [(-1353.5, 526), (-1356, 534), (-1356.9, 541), (-1356.6, 575), (-1356.4, 595)]
NORTH = [(-1355.9, 606), (-1354.8, 609), (-1353.2, 612), (-1350.7, 614.7), (-1346.5, 616), (-1340, 616), (-1310, 615.4),
         (-1290, 614.8), (-1250, 613.8), (-1230, 613.4), (-1215, 613.3), (-1209.5, 612.6), (-1206, 610.8), (-1203.7, 607.8),
         (-1202.6, 604.5), (-1202.3, 600), (-1202.8, 573), (-1204, 535), (-1204.3, 526.5), (-1205.5, 522.5), (-1208, 519.3),
         (-1211, 517.4), (-1215, 516.6), (-1220, 516.7)]
MIDDLE = [(-1345, 567), (-1320, 566.1), (-1300, 565.4), (-1287, 565), (-1271, 564.6), (-1253, 564.2)]
SOUTH = [(-1334, 519.2), (-1318, 518.8), (-1290, 518), (-1250, 517.2), (-1220, 516.7)]
# loop in the north-west corner
CORNER = [(-1355.4, 599.5), (-1353.5, 602.9), (-1350, 605), (-1345, 605.6), (-1340, 605.4), (-1336, 604.3), (-1332, 601.2),
          (-1326.5, 594), (-1322.5, 587.5), (-1320.8, 581.5), (-1322, 577.5), (-1325, 574.5), (-1329.5, 572.3), (-1336, 569.7),
          (-1340.5, 567.8), (-1344, 567), (-1345, 567)]
# lines across the apron, by two points of each: south row and north row
LOWER = [((-1320.8, 558.5), (-1321.6, 526.5)), ((-1298.4, 558.5), (-1298.9, 526.5)), ((-1280.6, 558.5), (-1281.2, 526.5)),
         ((-1262.8, 558.5), (-1263.1, 526.5)), ((-1244.4, 558.5), (-1245.2, 526.5))]
UPPER = [((-1287.9, 605.5), (-1288.6, 575)), ((-1270.3, 605.5), (-1270.8, 575)), ((-1252.1, 605.5), (-1253.3, 575))]
LAST = ((-1223.1, 600), (-1225.2, 528))                          # the one that crosses both rows
PLATES = [(-1349.85, 505.2, 1.5, 3), (-1355.2, 553.7, 1.7, 3)]                 # each with a 1, read when coming in

FIRST_PARKING_GROUP = 5700
FIGHTER = ("RAMP_MIL_COMBAT", 11)                                # type and radius, as the author's
STANDS = [(-1288.2, 594), (-1252.5, 594)]


def network():
    """Nodes, taxi paths and parkings, as in saer_parkings.py, along the painted lines."""
    node = {"a": (-1353.5, 526), "b": (-1356.9, 541), "c": (-1356.5, 556), "d": (-1349.5, 566.5), "m0": (-1296.5, 565.3), "m1": (-1261.5, 564.4),
            "bend0": (-1291.4, 566.8), "bend1": (-1256.2, 566.4), "up0": (-1288.7, 573), "up1": (-1253.4, 573), "out0": (-1287.9, 605.5), "out1": (-1252.1, 605.5),
            "turn0": (-1290.5, 611.5), "turn1": (-1254.8, 611), "n0": (-1296, 615), "n1": (-1261, 614.1),
            "nw": (-1346.5, 616), "corner": (-1354.6, 609.5), "west": (-1356.4, 595)}
    chains = ["in a b c d m0 m1", "m0 bend0 up0", "m1 bend1 up1", "out0 turn0 n0 nw corner west c", "out1 turn1 n1 n0"]
    taxi = [pair for c in chains for pair in zip(c.split(), c.split()[1:])]
    return node, taxi, [(k + 1, FIGHTER, p, (NORTH_B - 90) % 360, [f"up{k}", f"out{k}"]) for k, p in enumerate(STANDS)]


def bend(a, b, c, d):
    """Curve from a to d that leaves towards b and arrives from c, with a point about every metre."""
    n = max(4, round(math.dist(a, b) + math.dist(b, c) + math.dist(c, d)))
    k = np.linspace(0, 1, n + 1)[:, None]
    q = (1 - k) ** 3 * np.array(a) + 3 * k * (1 - k) ** 2 * np.array(b) + 3 * k ** 2 * (1 - k) * np.array(c) + k ** 3 * np.array(d)
    return [tuple(p) for p in q]


def lines():
    """Paths of the lines in use. A branch starts and ends on the very line it joins, and in its direction."""
    def across(line, t):                                         # point of a line across the apron
        (s0, t0), (s1, t1) = line
        return s0 + (s1 - s0) * (t - t0) / (t1 - t0), t

    def on(line, s):                                             # point of a taxi line along the apron
        return s, float(np.interp(s, *zip(*line)))

    along_north = [p for p in NORTH if -1346 < p[0] < -1214 and p[1] > 610]
    west = lambda t: (float(np.interp(t, *zip(*[(b, a) for a, b in WEST[2:]]))), t)
    first = smooth(WEST + NORTH, 1.2)
    # C8 splits in two
    out = [bend(END, (END[0], 512), (-1351.7, 520.6), WEST[0])[:-1] + first,
           bend(END, (END[0], 514), (-1343.5, 519.2), SOUTH[0])[:-1] + SOUTH,
           bend(west(556), west(562.5), (-1353, 567.2), MIDDLE[0])[:-1] + MIDDLE,
           smooth([west(586), west(594)] + CORNER, 1.2)]

    def turn(line, t, taxi, way, reach=9):                       # from a line across the apron at t to a taxi line, to either side
        end = across(line, t)[0]
        return bend(across(line, t), across(line, t + (on(taxi, end)[1] - t) * .6),
                    on(taxi, end + way * reach * .45), on(taxi, end + way * reach))

    # the turns seen on imagery at the middle taxi line: left (-1) and right (1) of each line
    for line, top in zip(LOWER, ((-1, 1), (1,), (-1, 1), (-1, 1), (-1,))):
        out.append(turn(line, 557, MIDDLE, top[0])[::-1] + turn(line, 528, SOUTH, -1, 10))
        out += [turn(line, 557, MIDDLE, way) for way in top[1:]] + [turn(line, 528, SOUTH, 1, 10)]
    for line, low in zip(UPPER, ((-1, 1), (-1, 1), (-1,))):
        out.append(turn(line, 604, along_north, -1, 8.5)[::-1] + turn(line, 573, MIDDLE, low[0]))
        out += [turn(line, 573, MIDDLE, way) for way in low[1:]]
    out.append(turn(LAST, 602, along_north, -1)[::-1] + turn(LAST, 528, SOUTH, -1, 10))
    return [("taxi line", TAXI, p) for p in out]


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
