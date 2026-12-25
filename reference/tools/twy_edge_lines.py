"""Paint the yellow edge lines of the taxiways in LETO.xml.

The lines come from reference/twy_edge_lines.json, measured on recent aerial imagery. C5, C61, C81 and the round stands
have none; between C3 and C4 no imagery was available and the line follows ENAIRE's pavement edge at the distance measured
at both ends. The edge lines that C9 and C63 had on their taxi paths are switched off, since these replace them.
C8 keeps its own. It can be run again: the lines it wrote before are replaced.

    python reference/tools/twy_edge_lines.py [--xml PATH] [--write]
"""
import argparse, json, os, re

from letoxml import XML_PATH, load_xml

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "twy_edge_lines.json")
TAG = "TWY edge line"
FIRST_GROUP = 3301
REPLACED = ("C9", "C63")       # taxiways whose painted path edges are replaced


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(DATA) as fh:
        lines = json.load(fh)["lines"]
    _, apt = load_xml(a.xml)
    names = {t.get("index") for t in apt.findall("TaxiName") if t.get("name") in REPLACED}
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(r'\t*<PaintedLine displayName="%s.*?</PaintedLine\s*>\r?\n' % TAG, "", s, flags=re.S)
    used = {int(g) for g in re.findall(r'groupIndex="(\d+)"', s)}
    if used & set(range(FIRST_GROUP, FIRST_GROUP + len(lines))):
        raise SystemExit("group indices already in use")
    body = []
    for i, (name, pts) in enumerate(lines.items()):
        body.append(f'\t\t\t<PaintedLine displayName="{TAG} {name}" parentGroupID="1" groupIndex="{FIRST_GROUP + i}" '
                    'type="EDGE_LINE_SOLID" outlineType="NO_OUTLINE" trueAngle="NONE">')
        body += ['\t\t\t\t<Vertex lat="%.14f" lon="%.14f"/>' % tuple(p) for p in pts]
        body.append("\t\t\t</PaintedLine>")
    off = 0

    def plain(m):
        nonlocal off
        if re.search(r' name="(\d+)"', m[0]) and re.search(r' name="(\d+)"', m[0])[1] in names and "Edge=" in m[0]:
            off += 1
            return re.sub(r'\s(left|right)Edge="[^"]*"', "", m[0])
        return m[0]

    s = re.sub(r"<TaxiwayPath [^>]*>", plain, s)
    at = s.index("</PaintedElements>")
    at = s.rindex("\n", 0, at) + 1
    s = s[:at] + nl.join(body) + nl + s[at:]
    print(f"{len(lines)} lines, {sum(map(len, lines.values()))} vertices; {off} taxi paths without their old edge lines")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
