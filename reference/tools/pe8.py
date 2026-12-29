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
# the old pavement to the south-west (`old_area.py`) looks yellower, and in the imagery there is no cut between them: the tone turns into it step by step
# in its first stretch, which has no marks. Factors of that tone, and how far it has turned west of each place
WEST = (.962, .992, .925)
TURN = [(-2735, .12), (-2755, .26), (-2775, .4), (-2796, .54), (-2809, .67), (-2821, .8), (-2833, .93)]
OLD, OLD_END = 9904, -2844.9                                        # its apron, and the trench where that stretch ends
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
# the same for that stretch of the old pavement: x from -299 to -340, a from -2850
OLD_TONE = [
            "66600",
            "55551",
            "44556",
            "55555",
            "55523",
            "55523",
            "00023",
            "22223",
            "22223",
            "22333",
            "33334",
            "33334",
            "44444",
            "33333",
            "44445",
            "44444",
            "44444",
            "55554",
            "55455",
            "44456",
            "44455",
            "55666",
            "55656",
            "44455",
            "55555",
            "44445",
            "55676",
            "55566",
            "55565",
            "33444",
            "55557",
            "77699",
            "66689",
            "66689",
            "66679",
            "66788",
            "77899",
            "44666",
            "55677",
            "66677",
            "66777",
]
# dark seams between lanes: from a, to a, x, and how dark in the imagery
SEAMS = [
          (-2648, -2634, -214.5, 3.8), (-2678, -2656, -214.6, 3.7), (-2598, -2584, -215.1, 4.5), (-2714, -2694, -215.8, 8.2), (-2694, -2666, -216.0, 5.8),
          (-2628, -2616, -217.0, 3.1), (-2786, -2771, -217.3, 6.5), (-2611, -2576, -217.9, 5.6), (-2646, -2628, -218.2, 3.7), (-2654, -2638, -220.5, 2.9),
          (-2794, -2778, -221.3, 5), (-2748, -2736, -222.4, 4.6), (-2648, -2554, -222.7, 6.6), (-2708, -2691, -222.9, 5.6), (-2691, -2676, -223.2, 5.3),
          (-2611, -2564, -225.6, 5.5), (-2698, -2616, -225.9, 5.3), (-2701, -2681, -230.7, 3.9), (-2656, -2584, -230.8, 6.1), (-2584, -2536, -230.9, 5.2),
          (-2661, -2646, -232.5, 3.5), (-2591, -2578, -233.7, 3.2), (-2701, -2686, -233.8, 3), (-2641, -2628, -234.8, 4.3), (-2751, -2738, -235.8, 4.5),
          (-2648, -2618, -237.6, 4.2), (-2664, -2648, -237.8, 4.4), (-2551, -2534, -239.0, 3.3), (-2678, -2661, -239.1, 4.1), (-2766, -2751, -239.2, 4.1),
          (-2656, -2644, -239.5, 3.2), (-2698, -2686, -239.6, 2.9), (-2548, -2521, -243.0, 3.5), (-2591, -2574, -243.1, 3), (-2678, -2651, -245.5, 3.7),
          (-2748, -2731, -245.8, 3.3), (-2731, -2714, -245.9, 3.4), (-2614, -2591, -250.6, 4.6), (-2761, -2746, -250.7, 4.6), (-2666, -2644, -250.9, 5),
          (-2568, -2554, -250.9, 4.5), (-2588, -2574, -251.0, 3.8), (-2611, -2524, -258.6, 5.7), (-2658, -2624, -258.7, 5.8), (-2726, -2714, -259.0, 2.8),
          (-2661, -2644, -260.0, 3.2), (-2668, -2651, -261.9, 3.4), (-2701, -2681, -262.0, 4.4), (-2621, -2608, -262.0, 2.8), (-2581, -2568, -262.0, 3.1),
          (-2568, -2548, -262.0, 3.5), (-2756, -2744, -262.2, 3.7), (-2696, -2681, -266.6, 5.7), (-2591, -2574, -266.8, 3.8), (-2566, -2548, -266.8, 3.7),
          (-2618, -2598, -266.9, 3.9), (-2684, -2661, -267.7, 3.9), (-2636, -2618, -267.7, 5.1), (-2721, -2708, -268.5, 3.3), (-2614, -2594, -268.7, 3.6),
          (-2594, -2581, -269.4, 4.4), (-2684, -2666, -273.8, 3.7), (-2604, -2576, -275.0, 5), (-2688, -2674, -278.9, 7.1), (-2634, -2616, -278.9, 3.5),
          (-2668, -2651, -279.0, 3.9), (-2606, -2561, -279.0, 3.4), (-2696, -2668, -282.8, 4.7), (-2656, -2631, -282.8, 4.1), (-2596, -2558, -282.9, 6.8),
          (-2726, -2708, -283.1, 2.9), (-2678, -2658, -285.8, 3.5), (-2594, -2566, -286.8, 5.6), (-2624, -2608, -286.9, 4.6), (-2656, -2644, -287.0, 4.4),
          (-2541, -2521, -290.5, 2.8), (-2786, -2768, -290.6, 5.2), (-2728, -2701, -290.6, 2.9), (-2696, -2681, -290.6, 3.5), (-2604, -2586, -290.6, 5.3),
          (-2641, -2611, -290.7, 3.9), (-2556, -2541, -290.7, 5.5), (-2761, -2738, -290.8, 3.4), (-2578, -2561, -290.9, 4.2), (-2636, -2624, -292.1, 5.1),
          (-2616, -2601, -293.5, 3), (-2771, -2751, -293.9, 4.2), (-2704, -2681, -294.0, 5), (-2514, -2501, -294.0, 3.5), (-2614, -2601, -295.1, 4.5),
          (-2744, -2716, -295.4, 3.6), (-2621, -2598, -297.6, 4), (-2574, -2561, -297.7, 3.1), (-2781, -2744, -298.8, 4.9), (-2651, -2626, -298.8, 5.1),
          (-2604, -2586, -298.8, 3.3), (-2548, -2501, -298.9, 5), (-2714, -2701, -299.3, 3.1), (-2698, -2681, -301.8, 4.3), (-2666, -2654, -302.0, 4.9),
          (-2536, -2508, -302.5, 5.9), (-2606, -2588, -302.7, 3.5), (-2788, -2736, -302.8, 3.7), (-2561, -2541, -302.9, 3.3), (-2676, -2658, -305.0, 3),
          (-2626, -2611, -305.0, 2.8), (-2556, -2541, -305.0, 5.6), (-2536, -2518, -305.1, 4.6), (-2791, -2776, -305.2, 5.3), (-2726, -2706, -305.2, 3.2),
          (-2788, -2776, -307.2, 3.7), (-2566, -2501, -307.2, 7), (-2666, -2654, -307.3, 2.9), (-2756, -2736, -312.1, 3.4), (-2531, -2518, -312.1, 3.5),
          (-2731, -2718, -312.2, 3), (-2796, -2781, -312.3, 3.2), (-2714, -2661, -312.3, 3.3), (-2628, -2576, -312.3, 4.1), (-2564, -2551, -312.4, 4.5),
          (-2551, -2534, -312.4, 3.2), (-2676, -2638, -314.9, 3.2), (-2534, -2508, -314.9, 4.3), (-2561, -2546, -315.1, 3), (-2524, -2501, -315.6, 4.4),
          (-2526, -2514, -316.5, 5.2), (-2738, -2716, -317.1, 4), (-2676, -2648, -317.1, 5.4), (-2641, -2616, -317.1, 3.4), (-2606, -2566, -317.2, 4.1),
          (-2561, -2501, -317.2, 6.2), (-2741, -2728, -318.4, 3), (-2518, -2506, -318.5, 3.9), (-2704, -2671, -321.5, 2.9), (-2516, -2501, -321.5, 3.7),
          (-2796, -2781, -321.6, 2.7), (-2776, -2758, -321.6, 2.7), (-2754, -2728, -321.6, 3.1), (-2651, -2521, -321.7, 5.2), (-2518, -2501, -324.6, 3.7),
          (-2516, -2501, -327.0, 5.5),]
OLD_SEAMS = [(-2841, -2796, -324.4, 6.5), (-2846, -2816, -328.7, 9.7), (-2838, -2796, -322.0, 5.9), (-2838, -2811, -305.8, 8.4), (-2838, -2804, -312.3, 5.8), (-2816, -2796, -328.6, 9.8), (-2808, -2796, -336.5, 13.2), (-2846, -2834, -331.3, 12.9), (-2831, -2818, -301.3, 9.6), (-2824, -2801, -329.7, 5.1), (-2846, -2834, -325.9, 8.0), (-2836, -2808, -310.5, 3.4), (-2824, -2808, -336.7, 5.7), (-2828, -2814, -307.3, 5.6), (-2836, -2816, -315.9, 3.5), (-2846, -2836, -339.1, 6.0), (-2808, -2796, -334.7, 4.1), (-2808, -2796, -338.7, 2.7)]
# an older one across the taxiway, from the pavement to the south-west
SLANT = [(-2847, -326.4), (-2830, -325), (-2815, -323), (-2804, -321.2), (-2790, -319.3), (-2775, -318), (-2764, -317.5)]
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


def toned(shape):
    """The shape cut where the tone turns, with how far the turn has gone in each piece."""
    ends = [-2400] + [a for a, _ in TURN] + [-2900]
    for (east, west), turn in zip(zip(ends, ends[1:]), [0] + [t for _, t in TURN]):
        piece = shape.intersection(box(west, -400, east, -100))
        if piece.area > 5:
            yield piece, tuple(1 - (1 - w) * turn for w in WEST)


def tinted(rgb, by, turn):
    return tuple(min(255, round(c * by * t)) for c, t in zip(rgb, turn))


def lanes(table, west, top):
    """Where the platform is at least as pale as each step: the measured tones, smooth along the lanes and nearly sharp across them."""
    rng = np.random.default_rng(8)
    tone = np.array([[int(c) for c in row] for row in table], float)
    a, x = np.arange(west - 9, west + 12 * tone.shape[1] + 9, 1.5), np.arange(top - len(tone) - 3, top + 3, .25)          # a little beyond, so that it does not close inside
    along, down = np.clip((a - west - 6) / 12, 0, tone.shape[1] - 1.001), np.clip(np.round(top - .5 - x), 0, len(tone) - 1).astype(int)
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


STEPS = (1.9, 3, 4.1, 5.2, 6.3)                              # each a 2.5 % paler than the one below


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
    lane = box(-2796, SOUTH, -2497.2, -302.6).difference(Polygon(outline(s, C6)).buffer(0))
    shape = unary_union([Polygon(outline(s, PLATFORM)).buffer(0), lane]).difference(Polygon(outline(s, C6)).buffer(0)).buffer(.02).buffer(-.02)
    inner = Polygon(curve(EDGE)).buffer(0).intersection(shape)
    lane = one(lane.intersection(shape))
    lane = Polygon(lane) if isinstance(lane, list) else lane
    out = [("rim", look(STONE, RIM, -1), one(shape))]
    stretch = Polygon(outline(s, OLD)).buffer(0).intersection(box(OLD_END, -345, -2795.9, -295)).difference(shape.buffer(.01))
    stretch = max(getattr(stretch, "geoms", [stretch]), key=lambda g: g.area)
    parts = (("lanes", inner, INNER, 0), ("C6", lane, LANE, 0), ("old stretch", stretch, LANE, 1))
    for name, zone, rgb, _ in parts:
        out += [(name, look(STONE, tinted(rgb, .93, turn), 0), one(piece)) for piece, turn in toned(zone)]
    for k, solids in enumerate(zip(lanes(TONE, -2790, -214), lanes(OLD_TONE, -2850, -299))):
        for name, zone, rgb, which in parts:
            for part, turn in toned(solids[which].intersection(zone)):
                pieces = [g for g in getattr(part, "geoms", [part]) if g.geom_type == "Polygon" and g.area > 5]
                if pieces:
                    out.append((name, look(STONE, tinted(rgb, .952 + .025 * k, turn), 1 + k), one(unary_union(pieces))))
    field = unary_union([inner, lane, stretch])
    for least, most, opacity in ((0, 4.5, 42), (4.5, 99, 78)):
        thin = []
        for a, b, x, dark in SEAMS + OLD_SEAMS:
            if least <= dark < most:                                # neither their line nor their width is exact
                n = max(2, round((b - a) / 6))
                at = [a + (b - a) * k / n for k in range(n + 1)]
                middle, half = [x + rnd.uniform(-.06, .06) for _ in at], [rnd.uniform(.07, .16) for _ in at]
                thin.append(Polygon([(q, m - h) for q, m, h in zip(at, middle, half)] + [(q, m + h) for q, m, h in zip(at, middle, half)][::-1]))
        out.append(("seams", look(DARK, (62, 55, 48), 7, opacity), one(unary_union(thin).intersection(field))))
    out.append(("old seam", look(DARK, (62, 55, 48), 8, 70), one(LineString(curve(SLANT)).buffer(.12, cap_style="flat"))))
    out.append(("pale joint", look(STONE, shade(LANE, 1.14), 8, 110), one(box(-2787.1, SOUTH, -2786.9, -302.6))))
    out.append(("pale square", look(STONE, shade(INNER, 1.09), 7, 200), one(box(SQUARE[0], SQUARE[2], SQUARE[1], SQUARE[3]))))
    pale = shade(INNER, 1.24)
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
    out.append(("asphalt corner", look(DARK, GREY, -4), [(-2796, -341.5), (-2780, -341.5), (-2780, -333), (-2796, -333)]))      # it was rounded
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
