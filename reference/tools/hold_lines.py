"""Holding position lines of C8 (entry to INTA and CLAEX) and C3 on a black ground, and the painted stop bar of C5, in LETO.xml.

Same recipe as the author's lines at both runway ends (C1 and C63): HOLD_SHORT_BACKWARD over a black apron 2.35 m wide, and the node of the taxi network as HOLD_SHORT_NO_DRAW, so that the simulator does not draw its own line. Place, length
and bearing were measured on recent aerial imagery. The bar of C5 is white, from side to side: ENAIRE gives it as a stop bar. Its red lights are not included. It can be run again.

    python reference/tools/hold_lines.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from twy_lights import KX, KY

RUNWAY, BEARING = (40.4967460149193, -3.44587428999611), 43.38000106811523   # centre of the runway
# name, node, middle in metres from the centre of the runway (to the north-east, to the north-west), direction that leaves the runway on the
# left, length, group
LINES = [("C8", "5", (-1357.31, 89.45), 180.0, 24.15, 9401),
         ("C3", "100", (-847.04, -100.8), -60.0, 22.3, 9402)]
BAR = ("C5", (609.1, -146.1), 43.8, 24.8, 0.9, 9404)              # name, middle, direction, length, width, group
WIDTH = 2.35
TRIM = 0.86          # the simulator draws the line this much shorter at each end (measured in it); the author's own lines are longer too


def latlon(along, across):
    b = math.radians(BEARING)
    return (RUNWAY[0] + (along * math.cos(b) + across * math.sin(b)) / KY, RUNWAY[1] + (along * math.sin(b) - across * math.cos(b)) / KX)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(r'\t*<(Apron|PaintedLine) displayName="Hold line [^>]*>.*?</\1>\r?\n', "", s, flags=re.S)
    pattern = re.search(r'<Apron [^>]*groupIndex="334" [^>]*>', s)[0]        # the author's black apron at C1
    aprons = lines = ""

    def apron(name, group, tint, priority, surface, corners):
        head = pattern.replace('displayName="Apron (copy)"', f'displayName="Hold line {name}"').replace('groupIndex="334"', f'groupIndex="{group}"')
        head = re.sub(r'priority="[^"]*"', f'priority="{priority}"', re.sub(r'surface="[^"]*"', f'surface="{surface}"', head))
        colour = '\t\t\t\t<Coloration red="%d" green="%d" blue="%d" alpha="255" override="TRUE"/>' % tint
        return nl.join(["\t\t\t" + head, colour, *corners, "\t\t\t</Apron>", ""])

    def frame(x, y, direction):
        d = math.radians(direction)
        return lambda u, v: '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(x + u * math.cos(d) - v * math.sin(d), y + u * math.sin(d) + v * math.cos(d))

    for name, node, middle, direction, length, group in LINES:
        at, h, w = frame(*middle, direction), length / 2, WIDTH / 2
        aprons += apron(f"{name} ground", group, (4, 4, 4), 1000000003, "{D624D61F-0A37-4CDC-9602-6711E326D4D4}", [at(-h, -w), at(h, -w), at(h, w), at(-h, w)])
        lines += nl.join([f'\t\t\t<PaintedLine displayName="Hold line {name}" parentGroupID="1" groupIndex="{group + 10}" type="HOLD_SHORT_BACKWARD" '
                          'outlineType="NO_OUTLINE" trueAngle="NONE">', at(-h - TRIM, 0), at(h + TRIM, 0), "\t\t\t</PaintedLine>", ""])
        s, k = re.subn(rf'(<TaxiwayPoint [^>]*\bindex="{node}" type=")HOLD_SHORT(?:_NO_DRAW)?"', r'\g<1>HOLD_SHORT_NO_DRAW"', s)
        assert k == 1, node
    name, middle, direction, length, width, group = BAR
    at, h, w = frame(*middle, direction), length / 2, width / 2
    aprons += apron(f"{name} stop bar", group, (218, 217, 210), 10, "{5F176ECE-1D3C-4F09-90E6-767E651D5FDA}", [at(-h, -w), at(h, -w), at(h, w), at(-h, w)])
    assert s.count("\t\t</Aprons>") == s.count("\t\t</PaintedElements>") == 1
    s = s.replace("\t\t</Aprons>", aprons + "\t\t</Aprons>").replace("\t\t</PaintedElements>", lines + "\t\t</PaintedElements>")
    print(f"{len(LINES)} hold lines and a stop bar")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
