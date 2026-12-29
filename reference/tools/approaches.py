"""Write the airport's own instrument approaches, from the AIP charts AD 2-LETO IAC.

Done: ILS Z, ILS Y, LOC Z, LOC Y, VOR and TACAN RWY 22 (IAC 1 to 5 and 10), VOR A and VOR B (IAC 8 and 9), HI-ILS,
HI-LOC and HI-TACAN RWY 22 (IAC 11 to 13). To do: LOC A and B, which use the localizers of Barajas.

From the charts: points, courses, altitudes, missed approach, holding and the 185 kt limit of its turn. DUKKE is a designated point
(ENR 4.4), but the simulator does not find it as an en-route waypoint, so it is written too; the other points have no published name.
Every published bearing and distance (TABLE) is checked against the coordinates before writing.

NOT published, worked out here:
- the leg types (CF, FD, VI, HM...), read from the chart and the same the usual databases use for these approaches;
- the names of the unnamed points: the usual ones in navigation databases (ARINC 424), so that any FMS or chart shows the same. D132J is
  radial 132 and 10 NM (J is the tenth letter), D044S is radial 044 and 19 NM, D044R is 18 NM; CF is the point on the final course,
  FF, FD and FT the one where the final starts (ILS and LOC, VOR and TACAN), ML, MD and MT the missed approach point, and 21LOC, 47VOR
  and 27TAC the step-down point, by its distance;
- the position of D132J, D044S and the step-down points, from their radial and distance (the ILS DME reads from THR 22);
- CF22Y, on ILS Y and LOC Y: the charts have no intermediate fix and databases add one on the final course; here, 2 NM before the FAP;
- "2600 ft or 1.8 DME VTZ, whichever first" (ILS Z, LOC Z) can not be coded: the leg ends at 1.8 DME VTZ, at or above 2600 ft;
- "turn left as soon as possible" (VOR): straight on to 2430 ft, 400 ft over the aerodrome, and then left. The minimum is 2460, so at once;
- the altitude at the missed approach point: that of the descent path, which crosses THR 22 at 50 ft. It is not the minimum;
- the angle of the TACAN: 3.24 and not the published 5.3 % (3.03), which would pass 39 ft below the 2700 ft of its step-down point;
- the holding at the initial fix (D044R, ASBIN and TOBEK) is left out: coded as a leg, the FMS would always fly it;
- VOR A and VOR B have no runway: they are circling only. D144J and D155O (their IF), FD012 and FD009 (their FAF) are the usual names;
- VOR A: 2.2 and 3.6 DME PDT are where the turn to R-324 PDT starts. The chart gives 5000 ft up to 2.2 DME; from TOBEK to 3.6 DME it
  gives none and the 5000 ft of its holding are kept;
- VOR A and VOR B, altitude at VTZ (missed approach point): 3480 ft, the highest circling minimum (category D). The charts give no slope;
- VOR A and VOR B, missed approach: the 185 kt are for the turn, but the only leg there is goes on to DUKKE.
- HI-ILS, HI-LOC and HI-TACAN: TJZ33 (their IAF, 32.9 DME), D044X (24 DME) and D044T (20 DME) have no published name. The charts give no
  IF either: D044T is used. FL200 is written as 20000 ft. Their missed approach, "turn left as soon as possible without passing 2.5 DME
  TJZ", is coded like that of the VOR: straight on to 2430 ft, reached before that distance;
MSFS has no HI approaches: they get suffix H, and the HI-TACAN is a VOR like the TACAN.
MSFS has no TACAN approach type: it is a VOR with suffix T, on TJZ. The VOR one is VORDME, because the chart requires DME.

theta is the radial of the station: LETO's are set to 1 W and RBO to 0 (DUKKE is 131.83 true from it, published as R-132). It can be run again: its points and approaches are replaced.

    python reference/tools/approaches.py [--xml PATH] [--write]
"""
import argparse
import math
import re

from pyproj import Geod

from letoxml import XML_PATH

GEOD = Geod(ellps="WGS84")
NM = 1852.0
STATION_VAR = {"RBO": 0.0, "PDT": 0.0, "SSY": 0.0}  # west; 1 for the airport's own and BRA: what the printed radials give
AIRPORT_MAGVAR = "359.066667"


def dms(s):
    """402832.17N -> degrees."""
    i = s.index(".")
    v = float(s[i - 2:-1]) / 3600 + int(s[i - 4:i - 2]) / 60 + int(s[:i - 4])
    return -v if s[-1] in "SW" else v


def at(lat, lon):
    return dms(lat), dms(lon)


# recommended aids: ENAIRE (VTZ, TJZ, LOC) and ENR 4.1 (RBO, PDT, BRA, SSY)
AIDS = {
    "VTZ": ("VOR", at("402832.17N", "0032819.32W")),
    "TJZ": ("VOR", at("402956.0192N", "0032643.7571W")),
    "RBO": ("VOR", at("405113.9N", "0031447.9W")),
    "PDT": ("VOR", at("401510.5N", "0032052.9W")),
    "BRA": ("VOR", at("402808.9N", "0033327.1W")),
    "SSY": ("VOR", at("403247.1N", "0033430.7W")),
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
    "ML22": at("403106.3N", "0032508.5W"),         # IAC 3 and 4: MAPT
    "FD22": at("403405.9N", "0032125.7W"),         # IAC 5: FAF
    "MD22": at("403109.5N", "0032507.5W"),         # IAC 5: MAPT
    "47VOR": from_aid("VTZ", 43.36, 4.7),          # IAC 5: SDF, 4.7 DME VTZ
    "FT22": at("403402.2N", "0032135.9W"),         # IAC 10: FAF
    "MT22": at("403109.1N", "0032512.4W"),         # IAC 10: MAPT
    "27TAC": from_aid("TJZ", 43.63, 2.7),          # IAC 10: SDF, 2.7 DME TJZ
    "ASBIN": at("401518.3N", "0031034.8W"),        # IAC 8 and 9: IAF
    "TOBEK": at("401146.7N", "0032528.0W"),        # IAC 8 and 9: IAF
    "D144J": at("401957.0N", "0032529.7W"),        # IAC 8: IF
    "FD012": at("402405.0N", "0032930.2W"),        # IAC 8: FAF
    "D155O": at("401932.8N", "0032625.8W"),        # IAC 9: IF
    "FD009": at("402403.9N", "0032910.9W"),        # IAC 9: FAF
    "TJZ33": at("403928.2N", "0024525.8W"),        # IAC 11 to 13: IAF
    "D044X": from_aid("TJZ", 43.63, 24.0),         # IAC 11 to 13: R-044 TJZ, 24.0 DME; it is on R-118 RBO too
    "D044T": from_aid("TJZ", 43.63, 20.0),         # IAC 11 to 13: 20.0 DME TJZ
}
POINTS["CF22Y"] = from_aid("ITJA", 43.37, GEOD.inv(AIDS["ITJA"][1][1], AIDS["ITJA"][1][0], *POINTS["FF22Y"][::-1])[2] / NM + 2.0)
# stations and thresholds
OTHERS = {
    "TJZ": AIDS["TJZ"], "VTZ": AIDS["VTZ"], "PDT": AIDS["PDT"],
    "RW22": ("RUNWAY", at("403031.3907N", "0032551.774W")),
}


def from_loc(nm):
    """Point of the final course, by its DME ILS distance (it reads from THR 22)."""
    (lat, lon), (tla, tlo) = AIDS["ITJA"][1], OTHERS["RW22"][1]
    return from_aid("ITJA", 43.37, GEOD.inv(lon, lat, tlo, tla)[2] / NM + nm)


POINTS["21LOC"] = from_loc(2.1)                    # IAC 3 and 4: SDF, 2.1 DME ILS

# true bearing and distance printed in the tables of the charts: they must agree with the coordinates
TABLE = [
    ("DUKKE", "RBO", 131.83, 21.00), ("DUKKE", "VTZ", 71.41, 27.37), ("DUKKE", "TJZ", 73.51, 25.79),
    ("CF22", "VTZ", 43.36, 14.00), ("CF22", "ITJA", 43.37, None), ("FF22Z", "ITJA", 43.37, None), ("FF22Y", "ITJA", 43.37, None),
    ("ML22", "ITJA", 43.37, None), ("D044R", "TJZ", 43.63, 18.00),
    ("FD22", "VTZ", 43.36, 7.65), ("MD22", "VTZ", 43.36, 3.55), ("FT22", "TJZ", 43.63, 5.67), ("MT22", "TJZ", 43.63, 1.68),
    ("TJZ33", "TJZ", 72.93, 32.88),
    ("ASBIN", "PDT", 89.00, 7.88), ("TOBEK", "PDT", 226.00, 4.89),
    ("D144J", "BRA", 143.38, 10.20), ("FD012", "BRA", 143.38, 5.06), ("FD012", "VTZ", 191.46, 4.54),
    ("D155O", "SSY", 154.95, 14.60), ("FD009", "SSY", 154.95, 9.62), ("FD009", "VTZ", 188.36, 4.52),
]
ILS_DME = {"CF22": 11.27, "FF22Z": 4.80, "FF22Y": 4.80, "ML22": 0.80}      # printed DME ILS distances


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
        a.append(f'verticalAngle="{angle:.2f}"')
    a += [f'{f}="TRUE"' for f in flags]
    return " ".join(a) + "/>"


def between(a, b):
    return dist(place(a), place(b))


THR22 = 2081                                       # 2026 ft + RDH 55 ft
GLIDE = 357.0                                      # 3.0 degrees down
SLOPE = 3.03                                       # 5.3 %: LOC and VOR
SLOPE_TACAN = 3.24                                 # the least that keeps 2700 ft at its step-down point


def path(ident, slope):
    """Altitude of the descent path over a point: 50 ft over THR 22."""
    return 2026 + 50 + between(ident, "RW22") * NM / 0.3048 * math.tan(math.radians(slope))


def loc_final(cf, cf_alt, ff):
    return [
        leg("IF", cf, by="ITJA", alt=cf_alt, flags=("isIF",)),
        leg("CF", ff, by="ITJA", course=224, nm=between(cf, ff), alt=3600, flags=("isFAF",)),
        leg("CF", "21LOC", by="ITJA", course=224, nm=between(ff, "21LOC"), alt=2700, angle=360 - SLOPE, flags=("isStepdown",)),
        leg("CF", "ML22", over=True, by="ITJA", course=224, nm=between("21LOC", "ML22"), alt=round(path("ML22", SLOPE)), how="A",
            angle=360 - SLOPE, flags=("isMAP",))]


def from_dukke(by):
    return [
        leg("IF", "DUKKE", alt=6000, flags=("isIAF",)),
        leg("CF", "D132J", over=True, by="RBO", course=312, nm=between("DUKKE", "D132J"), alt=6000),
        leg("CF", "D044S", by="VTZ", course=224, nm=between("D132J", "D044S"), alt=6000),
        leg("CF", "CF22", by=by, course=224, nm=between("D044S", "CF22"), alt=5000)]


def missed_vtz(*first):
    return [
        *first,
        leg("VI", turn="L", course=42, speed=185),
        leg("CF", "DUKKE", by="VTZ", course=72, nm=27.4, alt=6000, how="A"),
        leg("HM", "DUKKE", turn="R", course=312, nm=5.0, alt=6000)]


def missed_tjz(start):
    return [
        leg("CF", "TJZ", over=True, by="TJZ", course=224, nm=between(start, "TJZ"), alt=2600),
        leg("VI", turn="L", course=44, speed=185),
        leg("CF", "DUKKE", by="TJZ", course=74, nm=25.8, alt=6000, how="A"),
        leg("HM", "DUKKE", turn="R", course=312, nm=5.0, alt=6000)]


D044R = leg("IF", "D044R", by="TJZ", alt=4600, flags=("isIAF",))
TO_CF22Y = leg("CF", "CF22Y", by="ITJA", course=224, nm=between("D044R", "CF22Y"), alt=3600)

TACAN_FINAL = [
    leg("CF", "27TAC", by="TJZ", course=224, nm=between("FT22", "27TAC"), alt=2700, angle=360 - SLOPE_TACAN, flags=("isStepdown",)),
    leg("CF", "MT22", over=True, by="TJZ", course=224, nm=between("27TAC", "MT22"), alt=round(path("MT22", SLOPE_TACAN)), how="A",
        angle=360 - SLOPE_TACAN, flags=("isMAP",))]
HI = dict(
    suffix="H", iaf="TJZ33", iaf_alt=20000,
    transition=[
        leg("IF", "TJZ33", by="TJZ", alt=20000, flags=("isIAF",)),
        leg("CF", "D044X", by="RBO", course=298, nm=between("TJZ33", "D044X")),
        leg("CF", "D044T", by="TJZ", course=224, nm=4.0, alt=5500)],
    missed=[
        leg("CA", course=224, alt=2430),
        leg("VI", turn="L", course=44, speed=185),
        leg("CF", "DUKKE", by="TJZ", course=74, nm=25.8, alt=6000, how="A"),
        leg("HM", "DUKKE", turn="R", course=312, nm=5.0, alt=6000)])


def vor_circling(by, inbound, start, faf, course):
    """Final and missed approach of VOR A and VOR B: they only change in the IF, the FAF and their courses."""
    return dict(
        type="VOR", runway=None, faf=faf, faf_alt=3500, heading=course,
        final=[
            leg("IF", start, by=by, alt=4000, flags=("isIF",)),
            leg("CF", faf, by=by, course=inbound, nm=between(start, faf), alt=3500, flags=("isFAF",)),
            leg("CF", "VTZ", over=True, by="VTZ", course=course, nm=between(faf, "VTZ"), alt=3480, how="A", flags=("isMAP",))],
        missed=[
            leg("CF", "DUKKE", turn="R", by="VTZ", course=72, nm=between("VTZ", "DUKKE"), alt=6000, how="A", speed=185),
            leg("HM", "DUKKE", turn="R", course=312, nm=5.0, alt=6000)])


APPROACHES = [
    dict(name="ILS Z RWY 22", type="ILS", suffix="Z", faf="FF22Z", iaf="DUKKE", iaf_alt=6000,
         transition=from_dukke("ITJA"),
         final=[
             leg("IF", "CF22", by="ITJA", alt=5000, flags=("isIF",)),
             leg("CF", "FF22Z", by="ITJA", course=224, nm=between("CF22", "FF22Z"), alt=3600, angle=GLIDE, flags=("isFAF",)),
             leg("CF", "RW22", over=True, by="ITJA", course=224, nm=between("FF22Z", "RW22"), alt=THR22, how="A", angle=GLIDE, flags=("isMAP",))],
         missed=missed_vtz(leg("FD", "RW22", by="VTZ", course=224, nm=1.8, alt=2600))),
    dict(name="ILS Y RWY 22", type="ILS", suffix="Y", faf="FF22Y", iaf="D044R", iaf_alt=4600,
         transition=[D044R, TO_CF22Y],
         final=[
             leg("IF", "CF22Y", by="ITJA", alt=3600, flags=("isIF",)),
             leg("CF", "FF22Y", by="ITJA", course=224, nm=between("CF22Y", "FF22Y"), alt=3600, angle=GLIDE, flags=("isFAF",)),
             leg("CF", "RW22", over=True, by="ITJA", course=224, nm=between("FF22Y", "RW22"), alt=THR22, how="A", angle=GLIDE, flags=("isMAP",))],
         missed=missed_tjz("RW22")),
    dict(name="LOC Z RWY 22", type="LOCALIZER", suffix="Z", faf="FF22Z", iaf="DUKKE", iaf_alt=6000,
         transition=from_dukke("ITJA"), final=loc_final("CF22", 5000, "FF22Z"),
         missed=missed_vtz(leg("FD", "ML22", by="VTZ", course=224, nm=1.8, alt=2600))),
    dict(name="LOC Y RWY 22", type="LOCALIZER", suffix="Y", faf="FF22Y", iaf="D044R", iaf_alt=4600,
         transition=[D044R, TO_CF22Y], final=loc_final("CF22Y", 3600, "FF22Y"), missed=missed_tjz("ML22")),
    dict(name="VOR RWY 22", type="VORDME", suffix="", faf="FD22", iaf="DUKKE", iaf_alt=6000,
         transition=from_dukke("VTZ"),
         final=[
             leg("IF", "CF22", by="VTZ", alt=5000, flags=("isIF",)),
             leg("CF", "FD22", by="VTZ", course=224, nm=between("CF22", "FD22"), alt=3600, flags=("isFAF",)),
             leg("CF", "47VOR", by="VTZ", course=224, nm=between("FD22", "47VOR"), alt=2700, angle=360 - SLOPE, flags=("isStepdown",)),
             leg("CF", "MD22", over=True, by="VTZ", course=224, nm=between("47VOR", "MD22"), alt=round(path("MD22", SLOPE)), how="A",
                 angle=360 - SLOPE, flags=("isMAP",))],
         missed=missed_vtz(leg("CA", course=224, alt=2430))),
    dict(name="TACAN RWY 22", type="VOR", suffix="T", faf="FT22", iaf="D044R", iaf_alt=4600,
         transition=[D044R, leg("CF", "FT22", by="TJZ", course=224, nm=between("D044R", "FT22"), alt=3600)],
         final=[
             leg("IF", "FT22", by="TJZ", alt=3600, flags=("isIF", "isFAF")),
             *TACAN_FINAL],
         missed=missed_tjz("MT22")),
    dict(name="VOR A", suffix="A", **vor_circling("BRA", 324, "D144J", "FD012", 12),
         transitions=[
             ("ASBIN", 6000, [
                 leg("IF", "ASBIN", by="PDT", alt=6000, flags=("isIAF",)),
                 leg("FD", "ASBIN", by="PDT", course=269, nm=2.2, alt=5000),
                 leg("CF", "PDT", by="PDT", course=269, nm=2.2),
                 leg("CF", "D144J", by="PDT", course=324, nm=between("PDT", "D144J"), alt=4000)]),
             ("TOBEK", 5000, [
                 leg("IF", "TOBEK", by="PDT", alt=5000, flags=("isIAF",)),
                 leg("FD", "TOBEK", by="PDT", course=46, nm=3.6, alt=5000),
                 leg("CF", "D144J", by="PDT", course=324, nm=between("PDT", "D144J"), alt=4000)])]),
    dict(name="VOR B", suffix="B", **vor_circling("SSY", 335, "D155O", "FD009", 9),
         transitions=[
             ("ASBIN", 6000, [
                 leg("IF", "ASBIN", by="PDT", alt=6000, flags=("isIAF",)),
                 leg("CF", "PDT", over=True, by="PDT", course=269, nm=between("ASBIN", "PDT"), alt=5000),
                 leg("CF", "D155O", by="SSY", course=335, nm=between("PDT", "D155O"), alt=4000)]),
             ("TOBEK", 5000, [
                 leg("IF", "TOBEK", by="PDT", alt=5000, flags=("isIAF",)),
                 leg("CF", "D155O", by="SSY", course=335, nm=between("TOBEK", "D155O"), alt=4000)])]),
    dict(name="HI-ILS RWY 22", type="ILS", faf="FF22Z", **HI,
         final=[
             leg("IF", "D044T", by="ITJA", alt=5500, flags=("isIF",)),
             leg("CF", "FF22Z", by="ITJA", course=224, nm=between("D044T", "FF22Z"), alt=3600, angle=GLIDE, flags=("isFAF",)),
             leg("CF", "RW22", over=True, by="ITJA", course=224, nm=between("FF22Z", "RW22"), alt=THR22, how="A", angle=GLIDE, flags=("isMAP",))]),
    dict(name="HI-LOC RWY 22", type="LOCALIZER", faf="FF22Z", **HI, final=loc_final("D044T", 5500, "FF22Z")),
    dict(name="HI-TACAN RWY 22", type="VOR", faf="FT22", **HI,
         final=[
             leg("IF", "D044T", by="TJZ", alt=5500, flags=("isIF",)),
             leg("CF", "FT22", by="TJZ", course=224, nm=between("D044T", "FT22"), alt=3600, flags=("isFAF",)),
             *TACAN_FINAL]),
]


def check():
    """The printed bearings and distances against the coordinates, and the descent path against the step-down altitudes."""
    for ident, name, bearing, nm in TABLE:
        p, q = AIDS[name][1], place(ident)
        az, _, m = GEOD.inv(p[1], p[0], q[1], q[0])
        print(f"{ident:6s} {name:5s} {az % 360:7.2f} ({bearing:.2f})  {m / NM:6.2f} ({nm if nm else '-'})")
        # MD22: the AIP itself does not agree (IAC 5): its coordinates are 74 m off the printed radial and distance. The coordinates are
        # kept, as databases do.
        off, far = (0.45, 0.04) if ident == "MD22" else (0.03, 0.02)
        assert abs(az % 360 - bearing) < off and (nm is None or abs(m / NM - nm) < far), ident
    for ident, nm in ILS_DME.items():
        d = between(ident, "RW22")
        print(f"{ident:6s} DME ILS {d:5.2f} ({nm:.2f})")
        assert abs(d - nm) < 0.06, ident
    for ident, slope in (("21LOC", SLOPE), ("47VOR", SLOPE), ("27TAC", SLOPE), ("27TAC", SLOPE_TACAN)):
        print(f"{ident:6s} path at {slope}: {path(ident, slope):.0f} ft (2700 or above)")
    assert min(path("21LOC", SLOPE), path("47VOR", SLOPE), path("27TAC", SLOPE_TACAN)) >= 2700


def approach(d):
    runway = "" if d.get("runway", 22) is None else 'runway="22" '
    suffix = f'suffix="{d["suffix"]}" ' if d["suffix"] else ""
    out = [f'\t\t<Approach type="{d["type"]}" {runway}{suffix}{fix(d["faf"])} altitude="{d.get("faf_alt", 3600)}F" '
           f'heading="{d.get("heading", 224):.1f}" missedAltitude="6000F">']
    for tag, legs in (("ApproachLegs", d["final"]), ("MissedApproachLegs", d["missed"])):
        out += [f"\t\t\t<{tag}>"] + ["\t\t\t\t" + x for x in legs] + [f"\t\t\t</{tag}>"]
    for iaf, alt, legs in d.get("transitions") or [(d["iaf"], d["iaf_alt"], d["transition"])]:
        out += [f'\t\t\t<Transition transitionType="FULL" {fix(iaf)} altitude="{alt}F" name="{iaf}">', "\t\t\t\t<TransitionLegs>"]
        out += ["\t\t\t\t\t" + x for x in legs]
        out += ["\t\t\t\t</TransitionLegs>", "\t\t\t</Transition>"]
    return out + ["\t\t</Approach>"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    check()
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
