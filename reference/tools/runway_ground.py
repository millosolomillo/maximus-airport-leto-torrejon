"""Tried and dropped (it left a high step along the runway edges; the file is kept without it): a terrain rectangle under runway 04-22 with the profile the runway already has (AIP AD 2.12.1).

The simulator does not follow the profile of the runway itself: measured on a recorded roll, up to 1.8 m above the AIP. Other authors
get it with a rectangle of priority 11 over the runway and the falloff of the runway at 1 m
(https://devsupport.flightsimulator.com/t/big-step-in-the-middle-of-runway/16641).
The first point (latitude, longitude) is ratio 0: seen in a public project where two sloped rectangles only join that way.
Also gives the two runway starts the altitude of the profile where they are (that of 04 had the one of 22).

    python runway_ground.py --write     put it (run it again after changing anything)
    python runway_ground.py --remove    take it away, falloff of the runway included
"""
import math, re, sys
import letoxml, runway
from letoxml import Local

NAME, GROUP = "Ground - runway 04-22", 9571
SURFACE = "{47D48287-3ADE-4FC5-8BEC-B6B36901E612}"                           # the one the editor writes when there is none
HALF, WIDTH, FALLOFF, PRIORITY = 1829, 80.0, 100.0, 11                         # metres; runway 60 m wide plus shoulders


def main():
    s = open(letoxml.XML_PATH, newline="", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = re.sub(rf'\t<Rectangle displayName="{NAME}".*?</Rectangle>\r?\n', "", s, flags=re.S)
    a = s.index("<Runway "); b = s.index("</Runway>", a)
    r = re.sub(r'^<Runway [^>]*>', lambda m: re.sub(r' falloff="[^"]*"', "", m[0]), s[a:b])
    points = re.findall(r"<RunwayDeformation [^>]*/>", r)
    profile = sorted((float(re.search(r'ratio="([^"]+)"', p)[1]), float(re.search(r'alt="([^"]+)"', p)[1])) for p in points)
    assert profile[0][0] == 0 and profile[-1][0] == 1 and profile[0][1] < profile[-1][1], "the profile goes up from 04 to 22"

    def height(along):
        t = (along + HALF) / (2 * HALF)
        for (t0, z0), (t1, z1) in zip(profile, profile[1:]):
            if t <= t1:
                return z0 + (z1 - z0) * (t - t0) / (t1 - t0)

    def start(m):
        lat, lon = (float(re.search(rf'{k}="([^"]+)"', m[0])[1]) for k in ("lat", "lon"))
        e, n = Local(*runway.CENTRE).en(lat, lon)
        h = math.radians(runway.HEADING)
        return re.sub(r'\balt="[^"]*"', f'alt="{height(n * math.cos(h) + e * math.sin(h)):.2f}"', m[0])

    r = re.sub(r"<RunwayStart [^>]*/>", start, r)
    if "--remove" not in sys.argv:
        r = r.replace(' surface="', ' falloff="1.000000" surface="', 1)
        (la0, lo0), (la1, lo1) = runway.latlon((0, 0)), runway.latlon((2 * HALF, 0))
        box = (f'\t<Rectangle displayName="{NAME}" groupIndex="{GROUP}" width="{WIDTH:.6f}" falloff="{FALLOFF:.6f}" surface="{SURFACE}" priority="{PRIORITY}" precision="TRUE" '
               f'forceElevation="FALSE" latitude="{la0:.14f}" longitude="{lo0:.14f}" altitude="{profile[0][1]:.6f}" '
               f'latitude2="{la1:.14f}" longitude2="{lo1:.14f}" altitude2="{profile[-1][1]:.6f}">{nl}'
               + "".join(f"\t\t{p}{nl}" for p in points) + f"\t</Rectangle>{nl}")
    s = s[:a] + r + s[b:]
    if "--remove" not in sys.argv:
        i = s.index("\t<Airport ")
        s = s[:i] + box + s[i:]
    open(letoxml.XML_PATH, "w", newline="", encoding="utf-8").write(s)
    print("written")


if __name__ == "__main__":
    main()
