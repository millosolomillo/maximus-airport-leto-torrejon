"""Holding position lines of C8 (entry to INTA and CLAEX) and C3 on a black ground, in LETO.xml.

Same recipe as the author's lines at both runway ends (C1 and C63): a black apron 2.35 m wide with HOLD_SHORT_BACKWARD over it, and the
node of the taxi network as HOLD_SHORT_NO_DRAW, so that the simulator does not draw its own line. Place, length and bearing measured on
recent aerial imagery, where only these two and the author's have the black ground. It can be run again.

    python reference/tools/hold_lines.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from letoxml import XML_PATH
from twy_lights import KX, KY

RUNWAY, BEARING = (40.4967460149193, -3.44587428999611), 43.38000106811523   # centre of the runway
LINES = [("C8", "5", (-1357.0, 89.45), 180.0, 22.4, 9401),       # name, node, middle in metres from the centre of the runway (to the
         ("C3", "100", (-847.1, -100.7), -60.0, 22.4, 9402)]     # north-east, to the north-west), direction with the runway on its left, length
WIDTH = 2.35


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
    for name, node, (x, y), direction, length, group in LINES:
        d = math.radians(direction)
        at = lambda u, v: '\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % latlon(x + u * math.cos(d) - v * math.sin(d), y + u * math.sin(d) + v * math.cos(d))
        h, w = length / 2, WIDTH / 2
        head = pattern.replace('displayName="Apron (copy)"', f'displayName="Hold line {name} ground"').replace('groupIndex="334"', f'groupIndex="{group}"')
        aprons += nl.join(["\t\t\t" + head, '\t\t\t\t<Coloration red="4" green="4" blue="4" alpha="255" override="TRUE"/>',
                           at(-h, -w), at(h, -w), at(h, w), at(-h, w), "\t\t\t</Apron>", ""])
        lines += nl.join([f'\t\t\t<PaintedLine displayName="Hold line {name}" parentGroupID="1" groupIndex="{group + 10}" type="HOLD_SHORT_BACKWARD" '
                          'outlineType="NO_OUTLINE" trueAngle="NONE">', at(-h, 0), at(h, 0), "\t\t\t</PaintedLine>", ""])
        s, k = re.subn(rf'(<TaxiwayPoint [^>]*\bindex="{node}" type=")HOLD_SHORT(?:_NO_DRAW)?"', r'\g<1>HOLD_SHORT_NO_DRAW"', s)
        assert k == 1, node
    assert s.count("\t\t</Aprons>") == s.count("\t\t</PaintedElements>") == 1
    s = s.replace("\t\t</Aprons>", aprons + "\t\t</Aprons>").replace("\t\t</PaintedElements>", lines + "\t\t</PaintedElements>")
    print(f"{len(LINES)} hold lines")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
