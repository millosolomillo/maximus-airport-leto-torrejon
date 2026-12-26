"""Define the airport's own radio aids: DVOR/DME VTZ and TACAN TJZ (the ILS/DME ITJA is written by runway_aids.py).

They are the ones of AIP AD 2.19. Position: ENAIRE's unrounded coordinates (enaire/navaids.geojson), which ENR 4.1 refers to.
Elevation, frequency and channel: AIP AD 2.19. MSFS takes a TACAN by its paired VHF frequency: channel 72X is 112.50 MHz.

magvar is the declination the station is set to, 1 W in AD 2.19 (positive is west), not today's local one (0.62 E in ENAIRE's data,
1 E in ENR 4.1): DUKKE bears 71.3 true from VTZ and 73.4 from TJZ, and the charts publish it as R-072 VTZ and R-074 TJZ.

ESTIMATED: the range is not published. It is the longest distance used on the LETO charts, rounded up to the next 5 NM:
41.5 DME VTZ (SID 1 and 2) and 66.0 DME TJZ (VAC 2). MSFS has 40 NM for both.

It can be run again: its stations are replaced.

    python reference/tools/navaids.py [--xml PATH] [--write]
"""
import argparse
import json
import os
import re

from letoxml import XML_PATH

STATIONS = {
    "VTZ": dict(alt=660, frequency="115.10", range="45N", nav="TRUE", dmeOnly="FALSE", tacan="FALSE"),
    "TJZ": dict(alt=600, frequency="112.50", range="70N", nav="FALSE", dmeOnly="TRUE", tacan="TRUE"),
}


def station(ident, lat, lon, nl):
    d = STATIONS[ident]
    where = f'lat="{lat:.10f}" lon="{lon:.10f}" alt="{d["alt"]:.1f}"'
    return nl.join([
        f'\t<Vor {where} type="HIGH" frequency="{d["frequency"]}" magvar="1.0" range="{d["range"]}" region="LE" ident="{ident}" '
        f'name="TORREJON" nav="{d["nav"]}" dmeOnly="{d["dmeOnly"]}" dme="TRUE" tacan="{d["tacan"]}">',
        f'\t\t<Dme {where} range="{d["range"]}"/>', "\t</Vor>", ""])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(os.path.join(os.path.dirname(__file__), "..", "enaire", "navaids.geojson"), encoding="utf-8") as fh:
        places = {f["properties"]["IDENT_TXT"]: f["geometry"]["coordinates"][:2] for f in json.load(fh)["features"]}
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t<Vor [^>]*ident="(?:{"|".join(STATIONS)})".*?</Vor>\r?\n', "", s, flags=re.S)
    body = "".join(station(i, places[i][1], places[i][0], nl) for i in STATIONS)
    print(body)
    if a.write:
        assert s.count("</SceneryObject>")
        i = s.rindex("</SceneryObject>") + len("</SceneryObject>" + nl)
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s[:i] + body + s[i:])


if __name__ == "__main__":
    main()
