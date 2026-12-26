"""Write the airport's own instrument approaches, from the AIP charts AD 2-LETO IAC (for now ILS Z and ILS Y RWY 22).

From the charts: points, courses, altitudes, missed approach, holding and the 185 kt limit of its turn. DUKKE is a designated point
(ENR 4.4), but the simulator does not find it as an en-route waypoint, so it is written too; the other points have no published name.

NOT published, worked out here:
- the leg types (CF, FD, VI, HM...), read from the chart and the same MSFS uses for these two approaches;
- the names of the unnamed points: the usual ones in navigation databases (ARINC 424), so that any FMS or chart shows the same. D132J is
  radial 132 and 10 NM (J is the tenth letter), D044S is radial 044 and 19 NM, D044R is 18 NM; CF is the point on the final course and
  FF the one where the final starts;
- the position of D132J and D044S, from their radial and distance;
- CF22Y, on the ILS Y: the chart has no intermediate fix and databases add one on the final course; here, 2 NM before the FAP;
- "2600 ft or 1.8 DME VTZ, whichever first" (ILS Z) can not be coded: the leg ends at 1.8 DME VTZ, at or above 2600 ft;
- the holding at the initial fix of ILS Y is left out: coded as a leg, the FMS would always fly it.

theta is the radial of the station: LETO's are set to 1 W and RBO to 0 (DUKKE is 131.83 true from it, published as R-132). It can be run again: its points and approaches are replaced.

    python reference/tools/approaches.py [--xml PATH] [--write]
"""
import argparse
import re

from pyproj import Geod

from letoxml import XML_PATH

GEOD = Geod(ellps="WGS84")
NM = 1852.0
STATION_VAR = {"RBO": 0.0}                         # west; 1 for the airport's own
AIRPORT_MAGVAR = "359.066667"


def dms(s):
    """402832.17N -> degrees."""
    i = s.index(".")
    v = float(s[i - 2:-1]) / 3600 + int(s[i - 4:i - 2]) / 60 + int(s[:i - 4])
    return -v if s[-1] in "SW" else v


def at(lat, lon):
    return dms(lat), dms(lon)


# recommended aids: ENAIRE (VTZ, TJZ, LOC) and ENR 4.1 (RBO)
AIDS = {
    "VTZ": ("VOR", at("402832.17N", "0032819.32W")),
    "TJZ": ("VOR", at("402956.0192N", "0032643.7571W")),
    "RBO": ("VOR", at("405113.9N", "0031447.9W")),
    "ITJA": ("LOCALIZER", at("402843.1356N", "0032805.758W")),
}


def from_aid(aid, true_bearing, nm):
    (lat, lon) = AIDS[aid][1]
    lo, la, _ = GEOD.fwd(lon, lat, true_bearing, nm * NM)
    return la, lo


# own points (they are written)
POINTS = {
    "DUKKE": at("403711.2N", "0025415.0W"),        # IAC 1 and 2: IAF and missed approach
    "D132J": from_aid("RBO", 131.83, 10.0),        # IAC 1: R-132 RBO, 10.0 DME
    "D044S": from_aid("VTZ", 43.36, 19.0),         # IAC 1: R-044 VTZ, 19.0 DME
    "CF22": at("403842.6N", "0031541.6W"),        # IAC 1: IF
    "FF22Z": at("403358.6N", "0032134.9W"),        # IAC 1: FAP
    "D044R": at("404257.1N", "0031023.8W"),        # IAC 2: IAF
    "FF22Y": at("403358.5N", "0032134.8W"),        # IAC 2: FAP
}
POINTS["CF22Y"] = from_aid("ITJA", 43.37, GEOD.inv(AIDS["ITJA"][1][1], AIDS["ITJA"][1][0], *POINTS["FF22Y"][::-1])[2] / NM + 2.0)
# stations and thresholds
OTHERS = {
    "TJZ": AIDS["TJZ"],
    "RW22": ("RUNWAY", at("403031.3907N", "0032551.774W")),
}


def place(ident):
    return POINTS[ident] if ident in POINTS else OTHERS[ident][1]


def fix(ident):
    kind = "TERMINAL_WAYPOINT" if ident in POINTS else OTHERS[ident][0]
    return f'fixType="{kind}" fixRegion="LE" fixIdent="{ident}"'


def dist(a, b):
    return GEOD.inv(a[1], a[0], b[1], b[0])[2] / NM


def aid(name, ident):
    kind, p = AIDS[name]
    q = place(ident)
    az, _, m = GEOD.inv(p[1], p[0], q[1], q[0])
    if m < 1:
        az = -STATION_VAR.get(name, 1.0)
    return (f'recommendedType="{kind}" recommendedRegion="LE" recommendedIdent="{name}" '
            f'theta="{(az + STATION_VAR.get(name, 1.0)) % 360:.1f}" rho="{m / NM:.1f}N"')


def leg(kind, ident=None, *, over=False, turn=None, by=None, course=None, nm=None, alt=None, how="+", angle=None, speed=None, flags=()):
    a = [f'<Leg type="{kind}"']
    if ident:
        a.append(fix(ident))
    if kind in ("CF", "TF"):
        a.append(f'flyOver="{"TRUE" if over else "FALSE"}"')
    if turn:
        a.append(f'turnDirection="{turn}"')
    if by:
        a.append(aid(by, ident))
    if course is not None:
        a.append(f'magneticCourse="{course:.1f}"')
    if nm is not None:
        a.append(f'distance="{nm:.1f}N"')
    if alt:
        a.append(f'altitudeDescriptor="{how}" altitude1="{alt}F"')
    if speed:
        a.append(f'speedLimit="{speed}" speedLimitDescriptor="-"')
    if angle:
        a.append(f'verticalAngle="{angle:.1f}"')
    a += [f'{f}="TRUE"' for f in flags]
    return " ".join(a) + "/>"


def between(a, b):
    return dist(place(a), place(b))


THR22 = 2081                                       # 2026 ft + RDH 55 ft
GLIDE = 357.0                                      # 3.0 degrees down

APPROACHES = [
    dict(name="ILS Z RWY 22", type="ILS", suffix="Z", faf="FF22Z", faf_alt=3600, iaf="DUKKE", iaf_alt=6000,
         transition=[
             leg("IF", "DUKKE", alt=6000, flags=("isIAF",)),
             leg("CF", "D132J", over=True, by="RBO", course=312, nm=between("DUKKE", "D132J"), alt=6000),
             leg("CF", "D044S", by="VTZ", course=224, nm=between("D132J", "D044S"), alt=6000),
             leg("CF", "CF22", by="ITJA", course=224, nm=between("D044S", "CF22"), alt=5000)],
         final=[
             leg("IF", "CF22", by="ITJA", alt=5000, flags=("isIF",)),
             leg("CF", "FF22Z", by="ITJA", course=224, nm=between("CF22", "FF22Z"), alt=3600, angle=GLIDE, flags=("isFAF",)),
             leg("CF", "RW22", over=True, by="ITJA", course=224, nm=between("FF22Z", "RW22"), alt=THR22, how="A", angle=GLIDE, flags=("isMAP",))],
         missed=[
             leg("FD", "RW22", by="VTZ", course=224, nm=1.8, alt=2600),
             leg("VI", turn="L", course=42, speed=185),
             leg("CF", "DUKKE", by="VTZ", course=72, nm=27.4, alt=6000, how="A"),
             leg("HM", "DUKKE", turn="R", course=312, nm=5.0, alt=6000)]),
    dict(name="ILS Y RWY 22", type="ILS", suffix="Y", faf="FF22Y", faf_alt=3600, iaf="D044R", iaf_alt=4600,
         transition=[leg("IF", "D044R", by="TJZ", alt=4600, flags=("isIAF",)),
                     leg("CF", "CF22Y", by="ITJA", course=224, nm=between("D044R", "CF22Y"), alt=3600)],
         final=[
             leg("IF", "CF22Y", by="ITJA", alt=3600, flags=("isIF",)),
             leg("CF", "FF22Y", by="ITJA", course=224, nm=between("CF22Y", "FF22Y"), alt=3600, angle=GLIDE, flags=("isFAF",)),
             leg("CF", "RW22", over=True, by="ITJA", course=224, nm=between("FF22Y", "RW22"), alt=THR22, how="A", angle=GLIDE, flags=("isMAP",))],
         missed=[
             leg("CF", "TJZ", over=True, by="TJZ", course=224, nm=between("RW22", "TJZ"), alt=2600),
             leg("VI", turn="L", course=44, speed=185),
             leg("CF", "DUKKE", by="TJZ", course=74, nm=25.8, alt=6000, how="A"),
             leg("HM", "DUKKE", turn="R", course=312, nm=5.0, alt=6000)]),
]


def approach(d):
    out = [f'\t\t<Approach type="{d["type"]}" runway="22" suffix="{d["suffix"]}" {fix(d["faf"])} altitude="{d["faf_alt"]}F" heading="224.0" missedAltitude="6000F">']
    for tag, legs in (("ApproachLegs", d["final"]), ("MissedApproachLegs", d["missed"])):
        out += [f"\t\t\t<{tag}>"] + ["\t\t\t\t" + x for x in legs] + [f"\t\t\t</{tag}>"]
    out += [f'\t\t\t<Transition transitionType="FULL" {fix(d["iaf"])} altitude="{d["iaf_alt"]}F" name="{d["iaf"]}">', "\t\t\t\t<TransitionLegs>"]
    out += ["\t\t\t\t\t" + x for x in d["transition"]]
    return out + ["\t\t\t\t</TransitionLegs>", "\t\t\t</Transition>", "\t\t</Approach>"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    lines = [f'\t\t<Waypoint lat="{p[0]:.8f}" lon="{p[1]:.8f}" magvar="{AIRPORT_MAGVAR}" waypointType="NAMED" waypointRegion="LE" waypointIdent="{n}"/>'
             for n, p in POINTS.items()]
    for d in APPROACHES:
        lines += approach(d)
    print("\n".join(lines))
    if a.write:
        with open(a.xml, encoding="utf-8", newline="") as fh:
            s = fh.read()
        nl = "\r\n" if "\r\n" in s else "\n"
        s = re.sub(r"\t\t<Waypoint [^>]*/>\r?\n", "", s)          # all the airport's points are written here
        s = re.sub(r"\t\t<Approach .*?</Approach>\r?\n", "", s, flags=re.S)
        assert s.count("\t\t<DeleteAirport ") == 1
        i = s.index("\t\t<DeleteAirport ")
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s[:i] + nl.join(lines) + nl + s[i:])


if __name__ == "__main__":
    main()
