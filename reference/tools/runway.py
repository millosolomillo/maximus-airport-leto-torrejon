"""Paint the marks of runway 04-22 in LETO.xml by hand, as on recent imagery (reference/runway_marks.json).

The simulator paints runway marks to the FAA standard (aiming points about 300 m from the threshold), cannot write "04D" and
does not know a threshold in the middle of the runway. So all its marks except the edge lines are switched off and drawn here
as small aprons, with the 04D threshold, the arresting cables and the dark patches of erased marks. "precision" must be off
too: it paints touchdown zone and aiming points by itself. It also makes the last edge lights yellow, so those turn white.
The runway keeps its length, ends and other lights.
The automatic blast pads are removed: beyond the thresholds the ground photo shows the old runway.
The simulator scatters dark repair patches over the runway, marks included, that imagery does not show: switched off with
RunwayPatchOpacity. Its cracks have their own setting and stay.

Aprons normally go under a runway; the priorities above 1000000000 are what the editor writes for "Force Draw Above Runways".
The wear (concrete, tones, rubber, joints) comes from runway_wear.py. It can be run again: what it wrote before is replaced.

    python reference/tools/runway.py [--xml PATH] [--write]
"""
import argparse
import json
import math
import os
import re

from letoxml import ROOT, XML_PATH, Local
from runway_wear import wear
from saer import clean, insert

TAG = "RWY"
FIRST_GROUP = 5800
CENTRE, HEADING, HALF = (40.49674601491930, -3.44587428999611), 43.38000106811523, 1829
MARKS = os.path.join(ROOT, "reference", "runway_marks.json")
OFF = ["fixedDistance", "alternateFixedDistance", "touchdown", "alternateTouchdown", "dashes",
       "threshold", "alternateThreshold", "ident", "precision", "alternatePrecision"]

ABOVE = 1000000000
LOOKS = {"slab": ("5F176ECE", 17.010002, (150, 146, 134), ABOVE + 9),
         "worn": ("27C94335", 18.01, (74, 72, 76), ABOVE + 10),
         "ghost": ("5F176ECE", 17.010002, (132, 129, 129), ABOVE + 10),
         "outline": ("27C94335", 18.01, (62, 58, 48), ABOVE + 11),
         "faded": ("27C94335", 18.01, (112, 110, 98), ABOVE + 11),
         "erased": ("27C94335", 18.01, (28, 28, 32), ABOVE + 11),
         "white": ("5F176ECE", 17.010002, (218, 217, 210), ABOVE + 12),
         "pale": ("5F176ECE", 17.010002, (184, 182, 176), ABOVE + 12),
         "old white": ("5F176ECE", 17.010002, (204, 198, 188), ABOVE + 12, 170, 0),
         "net": ("27C94335", 18.01, (92, 86, 78), ABOVE + 11, 50, 0),
         "rope": ("27C94335", 18.01, (34, 30, 26), ABOVE + 14, 225, 0),
         "chevron": ("5F176ECE", 17.010002, (228, 216, 122), ABOVE + 12),
         "yellow": ("5F176ECE", 17.010002, (232, 214, 70), ABOVE + 13),
         "cable": ("5F176ECE", 17.010002, (24, 24, 24), ABOVE + 14)}


def latlon(p):
    loc = Local(*CENTRE)
    return loc.offset(*CENTRE, HEADING, p[0] - HALF, -p[1])


def rect(s0, s1, t0, t1):
    return [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]


def cable(at, c):
    """An arresting cable: two white lines with the cable between them, yellow discs and a slab on each side of the runway."""
    d, w, h, r = c["line offset"], c["line width"] / 2, c["half length"], c["disc radius"]
    half, a, b = c["slab"]
    out = [("cable slab", "slab", rect(at - half, at + half, a, b)), ("cable slab", "slab", rect(at - half, at + half, -b, -a))]
    out += [("cable line", "white", rect(at + g * d - w, at + g * d + w, -h, h)) for g in (-1, 1)]
    out += [("cable disc", "yellow", [(at + r * math.cos(math.radians(15 * k)), t + r * math.sin(math.radians(15 * k)))
                                      for k in range(24)]) for t in c["discs"]]
    return out + [("cable", "cable", rect(at - c["cable width"] / 2, at + c["cable width"] / 2, -b, b))]


def aprons():
    """[(name, look, points)]"""
    with open(MARKS, encoding="utf-8") as fh:
        d = json.load(fh)
    flat = [(m["name"], m["look"], [tuple(p) for p in m["points"]]) for m in d["marks"]]
    for at in d["cables"]["drawn"]:
        flat += cable(at, d["cables"])
    return wear() + [(name, LOOKS[look], pts) for name, look, pts in flat]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(r"[ \t]*<BlastPad [^>]*/>\r?\n", "", clean(s, TAG))
    marks = re.findall(r"<Markings [^>]*/>", s)
    assert len(marks) == 1
    new = marks[0]
    for k in OFF:
        new, n = re.subn(rf'\b{k}="\w+"', f'{k}="FALSE"', new)
        assert n == 1
    s = s.replace(marks[0], new)
    flat = aprons()
    s = insert(s, nl, TAG, FIRST_GROUP, HEADING, latlon, flat, [])
    s = re.sub(r"(?:[ \t]*\r?\n){2,}([ \t]*</PaintedElements>)", lambda m: nl + m[1], s)        # insert() adds an empty line each time
    s = re.sub(r'(displayName="RWY old runway hard"[^>]*)drawSurface="TRUE" drawDetail="TRUE"', r'\1drawSurface="FALSE" drawDetail="FALSE"', s)
    s, n = re.subn(r"<AirportArchetype\s*/>|<AirportArchetype>.*?</AirportArchetype>",
                   nl.join(["<AirportArchetype>", '\t\t\t<ParamOverride name="RunwayPatchOpacity" value="0.0"/>', "\t\t</AirportArchetype>"]), s, flags=re.S)
    assert n == 1
    print(f"{len(flat)} aprons, groups {FIRST_GROUP}-{FIRST_GROUP + len(flat) - 1}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
