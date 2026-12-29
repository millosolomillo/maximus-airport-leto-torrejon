"""Make the line from C3 onto the runway go where it is painted now, in LETO.xml: one round curve that ends beside the centre line.

It was made of straight pieces of 50 to 75 m and ran up to 3 m to the south-east of the real one. Its points are moved and more are added between them.
Read on recent aerial imagery, measured from the centre line of the runway. To be run once: it stops if the points have been added already.

    python reference/tools/c3_line.py [--xml PATH] [--write]
"""
import argparse
import math

import numpy as np

from c3_exit import MIDDLE
from fighter_bays import lay, places
from letoxml import XML_PATH
from taxiways_c2_c4 import bent

# points of the line there were, with the number of new ones after each
POINTS = [("48", 2), ("49", 2), ("50", 1), ("310", 1), ("51", 0)]
# the line on the runway: along it and across, in metres
RUNWAY = [(-700.6, -28.7), (-685, -23.7), (-675.6, -20.9), (-666.3, -18.7), (-650.6, -14.7), (-641.3, -12.75), (-628.8, -9.95), (-614.6, -7.6), (-600.7, -5.85), (-585.7, -4.05), (-576.4, -3.1),
          (-565.7, -2.2), (-557, -1.55), (-550.7, -1.2)]
LAST = "311", -1.1                                                   # from there on it goes along the centre line, as before


def way(at):
    """A smooth line through what was read, cut in even pieces: name of the point, or None if it is new, and its place."""
    start = at[POINTS[0][0]][0]
    seen = np.array([bent(*p) for p in MIDDLE] + RUNWAY)
    side = np.poly1d(np.polyfit(seen[:, 0] / 100, seen[:, 1], 5, w=np.where(seen[:, 0] > -720, 1.5, 1)))
    print("furthest from what was read: %.2f m" % max(abs(side(a / 100) - x) for a, x in seen))
    a = np.linspace(start, RUNWAY[-1][0], 2000)
    line = np.column_stack([a, side(a / 100)])
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    names = [n for name, more in POINTS for n in (name, *[None] * more)]
    out = [(n, (float(np.interp(d, far, line[:, 0])), float(np.interp(d, far, line[:, 1])))) for n, d in zip(names, np.linspace(0, far[-1], len(names)))]
    return out + [(LAST[0], (at[LAST[0]][0], LAST[1]))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    s, moved, fresh, at = lay(s, "\r\n" if "\r\n" in s else "\n", [way(places(s))])
    print("; ".join(f"{n} {math.dist(p, at[n]):.1f} m" for n, p in moved.items()), f"moved; {len(fresh)} points added")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
