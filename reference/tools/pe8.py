"""Give the oval platform PE8, at the south-west end of C6, the look it has now in LETO.xml: warm colour, the lanes it was laid in, a greyer rim, and
the tyre marks of the aeroplanes that turn on it.

Read on recent aerial imagery, used only as a reference. The colours are relative to those of C6 beside it (`c6.py`), as seen in the simulator. The
outline is the one of the apron already in the file, which stays below. TURNS are tyre marks seen there; the faint ones between them are filling, always
the same.

Metres: a along the runway from its centre (positive to the north-east), x across (positive to the north-west). It can be run again, after `c6.py`: what
it wrote before is replaced.

    python reference/tools/pe8.py [--xml PATH] [--write]
"""
import argparse
import math
import random
import re

import numpy as np
from contourpy import contour_generator
from scipy.interpolate import splev, splprep
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union

from c6 import GREY, LAMP, LANE, TAR, outline
from holding_bay import shared
from letoxml import XML_PATH
from old_area import DARK, STONE, look, one
from runway import HALF, HEADING, latlon
from saer import clean, insert
from taxiways_c2_c4 import curve

TAG, FIRST_GROUP = "PE8", 11301
PLATFORM, C6 = 1553, 12                                             # group indices of the aprons with its shape and with the one of C6
INNER, RIM = (133, 123, 113), (127, 118, 112)
# where the lanes begin, inside the greyer rim
EDGE = [(-2786.5, -302.6), (-2786.5, -289), (-2782.5, -273.5), (-2777, -256.5), (-2770.5, -245.5), (-2757.5, -233.5), (-2746.5, -224.5), (-2731.5, -219.5), (-2712, -215),
        (-2600, -214.5), (-2576.5, -215.5), (-2561.5, -218.5), (-2550.5, -221.5), (-2536.5, -230.5), (-2521.5, -242.5), (-2511.5, -257.5), (-2507.5, -266.5), (-2504.5, -279.5), (-2502.5, -296.5), (-2502.5, -302.6)]
AXIS, AXIS_X = [(1011, -2439.8), (1012, -2559.8), (1013, -2649.1)], -318.0       # points of the centre line, level with the last one of the author
SOUTH = -328.3                                                      # where the concrete of C6 meets its asphalt
# lightness, 0 the darkest and 9 the palest, of each metre across from x = -214 to -328 and each 12 m along from a = -2790
TONE = [
        "0000235422211133234300333",
        "0000324112332344346300444",
        "0000333222343334545310444",
        "0001334354454444455400000",
        "0002345454555667767520000",
        "0003265555555677777630000",
        "0003165554445777777530000",
        "0003265665345777777730000",
        "0003354444333444445440000",
        "3003343222322232334432000",
        "3003343333322233334433000",
        "3003333322222332344333000",
        "2023454444445546677763000",
        "4033343353456656777773000",
        "4033332453456656777773000",
        "3034443454456667777773000",
        "0034543344444555666563000",
        "0033433333342334444454000",
        "0043433333122224443454000",
        "0043433332233233454444111",
        "0035544443333334455444222",
        "0033324443233324343345333",
        "0033333443233334333345333",
        "0244344443212233333344333",
        "0345565434344334444455444",
        "0324444222223333445335333",
        "0334444222222233445446444",
        "0334444333333334545446444",
        "0345555445444444555446444",
        "0234555444334344433444333",
        "0344455432234343444445333",
        "0344445432223233455445333",
        "0466564544443434566556555",
        "0367664433344544456555555",
        "0367774433445544456655555",
        "0467675434455545556656555",
        "0355554554444444556657666",
        "0235443443443445555555666",
        "1334343455455446566665666",
        "2434344446455555666766666",
        "2455555556666676777877777",
        "2455565656667777898898888",
        "3455556656667777888898888",
        "3444455656677777877998888",
        "3444444455655566545766777",
        "2444444444455455455666666",
        "2344445444454555665576666",
        "2443444445454555665577666",
        "3444445465665567666677777",
        "3556565576675767767677777",
        "3456566566675767767687777",
        "3456566576775666777687777",
        "3445556554555656756576777",
        "3434554543333343444466666",
        "3335443444434333334556666",
        "3345555445545554334556666",
        "3345454544445445555566666",
        "3345544433444435655566666",
        "3344544444444345655566666",
        "3445544544445445655566666",
        "3445554555555444545566666",
        "3455554555555344445556666",
        "4555554455445444555556666",
        "5555554555545544555556666",
        "4445545643444444544556666",
        "3445535544434455444455666",
        "3445534545544446544455666",
        "3555655455545546655455666",
        "3556644533533445433456666",
        "2445443432333353233446666",
        "2444444533343453444556666",
        "2445445532244363555666666",
        "3445545534445445544566777",
        "4445544423223453533476777",
        "4445534432234444634466777",
        "5545644453344666544666777",
        "3445543433433444433456777",
        "1434443423323333423346777",
        "3445433223232323354456777",
        "3545544333344534455556777",
        "3556655453455545555567777",
        "4557444431342443445567777",
        "4566544432332343434457777",
        "4577544442233342333467777",
        "4455543432232343334446777",
        "4455433311233334533346666",
        "5565443323334544533457777",
        "6666544423344545543456888",
        "5444444443344434434444444",
        "5455444444444444444545555",
        "5554444434444454445555555",
        "5544443334344455444554666",
        "5444343233454544444455666",
        "4445332233344545544434444",
        "4444332333344555555445555",
        "4443332333344544554445555",
        "4444332234344445544445555",
        "5544433344444444544555555",
        "4444433334344434444445555",
        "4554444455444444555555666",
        "4444433334444444455555555",
        "4444333334434444445455666",
        "5544455444444455555556666",
        "5354444443344455545555666",
        "4554444444554555555555666",
        "5555555545555555555556666",
        "5555555554555555555556666",
        "4454445444454444444444555",
        "5555555555555555555566555",
        "5555455555555555555556555",
        "5555555555555555555556555",
        "5555555555555555555556666",
        "5555555555555555455555555",
        "5565565555555665455555777",
]
# dark seams between lanes: from a, to a, x
SEAMS = [(-2656, -2572, -258.6), (-2672, -2575, -267.4), (-2688, -2668, -278.9), (-2598, -2575, -282.9), (-2720, -2622, -299), (-2590, -2575, -290.9), (-2700, -2683, -258.8)]
TURNS = [
    [(-2675, -243.8), (-2684.5, -247), (-2690, -250.5), (-2695, -255), (-2699, -260), (-2701.5, -265), (-2702.5, -271)], [(-2687, -257), (-2692, -260), (-2697, -263.5), (-2700, -268)],
    [(-2664, -242), (-2672, -242.3), (-2677, -244)], [(-2638, -260), (-2642, -255.5), (-2646, -250.8), (-2651, -248), (-2656, -246.3), (-2661, -246), (-2666, -247.5), (-2670, -250)],
    [(-2654, -250), (-2659, -248.8), (-2664, -249.8), (-2669, -251.5)], [(-2710, -266.5), (-2716, -268.5), (-2720, -272.5), (-2721, -278), (-2720, -284), (-2715.5, -289)],
    [(-2715, -266.3), (-2720, -268.5), (-2722.5, -273.5), (-2723.3, -279), (-2721.5, -285), (-2718, -290)], [(-2680, -265.5), (-2686, -268.5), (-2690.5, -272.5), (-2692.7, -278), (-2692.5, -283), (-2691, -288), (-2689.5, -291)],
    [(-2679.5, -266.5), (-2685.5, -269.8), (-2689.5, -274), (-2691.6, -279), (-2691.3, -284), (-2688.5, -290)], [(-2690, -266.5), (-2694, -272), (-2695, -278), (-2695.5, -284), (-2696.2, -290), (-2696, -295), (-2694, -300), (-2692, -303)],
    [(-2699, -279), (-2698.5, -286), (-2697.7, -292), (-2696.2, -297), (-2693.5, -301.5)], [(-2704.5, -279), (-2704, -286), (-2703.5, -292), (-2702.5, -297), (-2700, -302)],
    [(-2703, -287), (-2702.2, -293), (-2701, -298), (-2698.5, -302)], [(-2702, -281), (-2701.6, -288), (-2700.3, -294), (-2698.5, -299)], [(-2703, -271), (-2706.5, -274.5), (-2710, -278.5)], [(-2705, -270.5), (-2709, -275), (-2714, -278)],
    [(-2688, -294.5), (-2685.5, -297), (-2683, -299.3)], [(-2686, -294.3), (-2683, -297), (-2679, -300.5)], [(-2650, -255), (-2655, -258), (-2659, -263), (-2661.5, -269), (-2662, -275), (-2661.5, -281), (-2660, -286.5), (-2657, -292), (-2654.5, -298)],
    [(-2648.5, -262), (-2652.5, -266), (-2655.5, -271.5), (-2656.2, -277), (-2656, -283)], [(-2646, -263.5), (-2650, -267), (-2653.5, -272), (-2655, -278), (-2654.5, -283)], [(-2659.3, -287.5), (-2656.3, -292.5), (-2654, -297.5)],
    [(-2671, -252), (-2676, -254.5), (-2682, -258.5)], [(-2670, -283), (-2669.8, -287), (-2668.6, -292), (-2666, -297)], [(-2663, -288), (-2662.5, -294), (-2661, -299)],
    [(-2628, -262.5), (-2634, -265.5), (-2637, -269), (-2637.8, -275), (-2637.5, -281), (-2635, -286), (-2633, -290)], [(-2628, -266), (-2633.5, -268), (-2636.5, -272), (-2637.2, -279), (-2637.4, -284), (-2636, -291)],
    [(-2620, -284.5), (-2616, -281), (-2611, -279.8), (-2606, -281), (-2603, -284), (-2602.5, -288), (-2604.5, -292), (-2608.5, -295.5), (-2613, -297.2), (-2617, -295.5), (-2620, -291)],
    [(-2620, -282.5), (-2616, -279.8), (-2611, -279), (-2606, -280), (-2602.5, -283), (-2601, -287), (-2602.5, -291.5), (-2606.5, -295.3), (-2612, -297.8)], [(-2605.5, -266), (-2609, -269.5), (-2611, -275)],
    [(-2602.5, -269.5), (-2607, -266), (-2612, -264), (-2615, -263)], [(-2590, -267), (-2592.5, -270), (-2593.7, -275), (-2594, -280)], [(-2618, -266), (-2619.5, -270), (-2620, -275)], [(-2578, -245.8), (-2584, -246.5), (-2589, -249), (-2593, -252.5)],
    [(-2612, -233), (-2616, -234.5), (-2619, -237.5)], [(-2612, -235), (-2616, -237), (-2620, -238.3)], [(-2603, -236), (-2607, -237), (-2611, -238.6)], [(-2620, -237.5), (-2625, -235.5), (-2630, -234), (-2635, -233.3)],
    [(-2625.5, -240.5), (-2627.3, -243), (-2627.3, -246)], [(-2640, -286), (-2645, -288.5), (-2649, -291.5), (-2652, -295)], [(-2644, -287), (-2647, -291), (-2650, -295)], [(-2647, -293), (-2644.5, -297), (-2643, -300)],
    [(-2636, -294), (-2633, -297), (-2631.5, -299)], [(-2600.5, -297.5), (-2598, -295), (-2596, -294)], [(-2596, -294.5), (-2594.5, -298), (-2593, -300.5)], [(-2621, -289), (-2618.5, -293), (-2615, -297)]]
# three pale round spots in a row, 83 m apart, and a pale square: seen, but not what they are
SPOTS, SQUARE = [(-2715.3, -255.3), (-2631.5, -255.3), (-2549.9, -255.3)], (-2667.5, -2663.5, -230.5, -226.5)
SEALS, LAMPS = [-332, -336.9], [(a, -332) for a in (-2513.2, -2573.5, -2633.7, -2694.2, -2754.5)]        # joints and light bases of the asphalt south of it


def shade(rgb, by):
    return tuple(min(255, round(c * by)) for c in rgb)


def lanes():
    """Where the platform is at least as pale as each step: the measured tones, smooth along the lanes and nearly sharp across them."""
    rng = np.random.default_rng(8)
    tone = np.array([[int(c) for c in row] for row in TONE], float)
    a, x = np.arange(-2790, -2490, 1.5), np.arange(-328, -213.9, .25)
    along, down = np.clip((a + 2784) / 12, 0, tone.shape[1] - 1.001), np.clip(np.round(-214.5 - x), 0, len(tone) - 1).astype(int)
    k = along.astype(int)
    z = tone[down][:, k] * (1 - along + k) + tone[down][:, k + 1] * (along - k)
    waves = gaussian_filter(rng.standard_normal(z.shape), (1.6, 7))
    z = gaussian_filter(z, (1.7, 3)) + waves / waves.std() * .3
    z[[0, -1], :] = z[:, [0, -1]] = -9
    for least in STEPS:
        solid = None
        for g in sorted((Polygon(q).simplify(.12).buffer(0) for q in contour_generator(a, x, z).lines(least) if len(q) > 5), key=lambda g: -g.area):
            if g.area > 5:
                solid = g if solid is None else solid.symmetric_difference(g)
        yield solid


STEPS = (1.8, 2.7, 3.6, 4.5, 5.4, 6.3)                              # each a 2 % paler than the one below


def rubbed(paths, wide, rgb, opacity, name, area):
    """Tyre marks as wide at their ends as in the middle, where they only fade: the same mark four times, each a little shorter than the last."""
    out = []
    for n in range(4):
        marks = []
        for q, w in zip(paths, wide):
            way = LineString(q)
            cut = min(.8 * n, way.length * .09 * n)
            marks.append(substring(way, cut, way.length - cut).buffer(w / 2, cap_style="flat"))
        out += [(name, look(STONE, rgb, 9 + n, opacity), one(g)) for g in (unary_union(group).intersection(area) for group in shared(marks)) if not g.is_empty]
    return out


def rounded(points):
    """A truly round way as near as possible to the points read: the arc of a circle through three, or one smooth curve near more of them."""
    if len(points) == 3:
        (ax, ay), (bx, by), (cx, cy) = points
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) > 1:
            u = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
            v = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
            r, start, end = math.hypot(ax - u, ay - v), math.atan2(ay - v, ax - u), math.atan2(cy - v, cx - u)
            turn = (end - start + math.pi) % (2 * math.pi) - math.pi
            n = max(6, round(abs(turn) * r / .7))
            return [(u + r * math.cos(start + turn * k / n), v + r * math.sin(start + turn * k / n)) for k in range(n + 1)]
    knots, _ = splprep(np.array(points, float).T, k=min(3, len(points) - 1), s=len(points) * .4 ** 2)
    return list(zip(*(c.tolist() for c in splev(np.linspace(0, 1, max(8, round(LineString(points).length / .7))), knots))))


def filling(rnd, ways):
    """Faint marks parallel to those seen, as the other wheels leave them, each on its own piece of the turn."""
    out = []
    for q in ways:
        way = LineString(q)
        for _ in range(4 if way.length > 14 else 2 if way.length > 8 else 1):
            side = way.offset_curve(rnd.choice((-1, 1)) * rnd.uniform(.7, 3.6), quad_segs=16)
            if side.geom_type == "LineString" and side.length > 4:
                part = rnd.uniform(.55, 1)
                first = rnd.uniform(0, 1 - part)
                out.append(list(substring(side, first, first + part, normalized=True).coords))
    return out


def straighten(s):
    """The centre line of C6 goes on straight into the platform: the points added there were 3.7 m to the north-west of the author's line."""
    for index, a in AXIS:
        s, n = re.subn(r'(<TaxiwayPoint [^>]*\bindex="%d"[^>]*?) lat="[^"]*" lon="[^"]*"' % index, lambda m: m[1] + ' lat="%.14f" lon="%.14f"' % latlon((a + HALF, AXIS_X)), s)
        assert n == 1, index
    return s


def aprons(s):
    rnd = random.Random(8)
    lane = box(-2787, SOUTH, -2497.2, -302.6).difference(Polygon(outline(s, C6)).buffer(0))
    shape = unary_union([Polygon(outline(s, PLATFORM)).buffer(0), lane]).difference(Polygon(outline(s, C6)).buffer(0)).buffer(.02).buffer(-.02)
    inner = Polygon(curve(EDGE)).buffer(0).intersection(shape)
    lane = one(lane.intersection(shape))
    lane = Polygon(lane) if isinstance(lane, list) else lane
    out = [("rim", look(STONE, RIM, -1), one(shape))]
    parts = (("lanes", inner, INNER), ("C6", lane, LANE))
    for name, zone, rgb in parts:
        out.append((name, look(STONE, shade(rgb, .93), 0), one(zone)))
    for k, solid in enumerate(lanes()):
        for name, zone, rgb in parts:
            pieces = sorted((g for g in getattr(solid.intersection(zone), "geoms", [solid.intersection(zone)]) if g.geom_type == "Polygon" and g.area > 5), key=lambda g: g.centroid.x)
            half = [[]]
            for g in pieces:                                        # shared out, so that no apron has too many points
                if sum(len(q.exterior.coords) + sum(len(r.coords) for r in q.interiors) for q in half[-1]) > 1200:
                    half.append([])
                half[-1].append(g)
            out += [(name, look(STONE, shade(rgb, .95 + .02 * k), 1 + k), one(unary_union(group))) for group in half if group]
    out.append(("seams", look(DARK, (70, 62, 55), 7, 22), one(unary_union([box(a, x - .17, b, x + .17) for a, b, x in SEAMS]))))
    out.append(("pale square", look(STONE, shade(INNER, 1.09), 7, 200), one(box(SQUARE[0], SQUARE[2], SQUARE[1], SQUARE[3]))))
    pale = shade(INNER, 1.24)
    field = inner.union(lane)
    seen = [rounded(q) for q in TURNS]
    ways = filling(rnd, seen)
    out += rubbed(ways, [rnd.uniform(.3, .55) for _ in ways], pale, 11, "faint wheel marks", field)
    out += rubbed(seen, [.5] * len(seen), pale, 27, "wheel marks", field)
    out.append(("spots", look(STONE, (176, 170, 158), 13), one(unary_union([Point(p).buffer(.5, quad_segs=4) for p in SPOTS]))))
    def wavy(x):
        at = [-2795.5 + 9 * k for k in range(44 if x > -334 else 45)]
        middle, half = [x + rnd.uniform(-.05, .05) for _ in at], [rnd.uniform(.14, .2) for _ in at]
        return Polygon([(a, m - h) for a, m, h in zip(at, middle, half)] + [(a, m + h) for a, m, h in zip(at, middle, half)][::-1])
    # C6 as far as C1: it was 3 to 4 m short on one side and 1.3 on the other, and its edge lines were off the concrete
    for strip in (box(-2497.2, SOUTH, -1812, -322), box(-2496.5, -309, -1951, -305.6)):
        out.append(("C6 edge", look(STONE, LANE, 2), one(strip.difference(Polygon(outline(s, C6)).buffer(0)))))
    out.append(("asphalt corner", look(DARK, GREY, -4), [(-2796, -341.5), (-2780, -341.5), (-2780, -334), (-2796, -334)]))      # it was rounded
    out += [("tar", look(DARK, TAR, -1, 245), one(wavy(x))) for x in SEALS]
    out.append(("lamp bases", look(STONE, LAMP, 0), one(unary_union([box(a - .97, x - .97, a + .97, x + .97) for a, x in LAMPS]))))
    for name, style, p in out:
        assert Polygon(p).is_valid, name
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.xml, encoding="utf-8", newline="") as fh:
        s = fh.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = clean(s, TAG + r"(?! \(ENAIRE)")                          # not the apron of the outline
    s = straighten(s)
    flat = aprons(s)
    marks = s[s.index("<PaintedElements>"):s.index("</PaintedElements>")]
    s = insert(s, nl, TAG, FIRST_GROUP, HEADING, lambda p: latlon((p[0] + HALF, p[1])), flat, [])
    s = s[:s.index("<PaintedElements>")] + marks + s[s.index("</PaintedElements>"):]                      # insert() adds an empty line there
    print(f"{len(flat)} aprons, {sum(len(p) for _, _, p in flat)} points, at most {max(len(p) for _, _, p in flat)}")
    if a.write:
        with open(a.xml, "w", encoding="utf-8", newline="") as fh:
            fh.write(s)
        print("written")


if __name__ == "__main__":
    main()
