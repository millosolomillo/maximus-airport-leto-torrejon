#!/usr/bin/env python3
"""Build MSFS 2024 aerial-image tiles (CGL source) from open orthophotos of the Comunidad de Madrid.

MSFS shows a blurred box of Bing imagery around LETO. Inside it we use the 2025 orthophoto (25 cm), and where
that one is censored (air base, golf course, radio station) the 2009 one (50 cm), the only open imagery found that
is sharp there. Areas are in reference/aerial_area.json. Credit in the package: "Ortofotos 2025 y 2009: Comunidad de
Madrid / Sistema Cartografico Nacional, CC BY 4.0".

  python reference/tools/aerial.py align [--photo 2025]          measure a photo's offset against the Esri imagery
  python reference/tools/aerial.py build OUT_DIR [--lod 18]      write the tiles
  python reference/tools/aerial.py build OUT_DIR --bbox S W N E  only a piece, for tests

build needs only pillow; align also needs numpy, scipy and the Esri tiles that overlay.py caches. Tiles are generated,
not committed: 256x256 RGBA PNG named by quadkey; MSFS builds the lower levels itself, so never mix levels in one
folder. Ground size of a pixel here: LOD18 0.45 m, LOD19 0.23 m, LOD20 0.11 m.
A build can be interrupted and run again: finished blocks are skipped.
"""
import argparse, hashlib, io, json, math, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from letoxml import ROOT
from PIL import Image, ImageChops, ImageDraw, ImageFilter

WMTS = "https://idem.comunidad.madrid/srvimagenes2/ogc/wmts/visorcartografia2?"
CACHE = os.path.join(ROOT, "reference", ".cache")
MAX_SRC_Z = 19
AREA = os.path.join(ROOT, "reference", "aerial_area.json")
# shift: metres (east, north) added to the photo to line it up, measured with "align".
# colour: (scale, offset) for R, G, B; 2025 is matched to the tones of 2009 in a ring around the base, where both are
# sharp. The tone map below is then applied to both.
# How much darker (R, G, B) Bing is than our photo over the same ground, measured in the simulator just outside each
# edge of the blurred box; it eases into TONE_CENTRE over TONE_RAMP metres.
BOX = (40.46367, -3.48267, 40.51380, -3.40576)          # S, W, N, E of the blurred Bing imagery
TONE_EDGE = {"W": (0.77, 0.76, 0.75), "E": (0.93, 0.86, 0.86), "N": (0.835, 0.845, 0.885), "S": (0.91, 0.86, 0.85)}
TONE_CENTRE = (0.90, 0.86, 0.87)
TONE_RAMP = 1000.0
PHOTOS = {
    "2009": dict(layer="fotosAereasHistoricas_2000-2009_orto-50cm-2009-etrs89", shift=(1.3, 1.3),
                 colour=((0.96, 0), (1.01, 0), (0.90, 0))),
    "2025": dict(layer="fotosAereas_2025-CT-25cm-ov-mos-rgb", shift=(0.0, 0.0),
                 colour=((1.341, -99.6), (1.349, -89.8), (1.249, -81.4))),
}


def px(lat, lon, z):
    n = 256 * 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def m_per_px(lat, z):
    return 156543.03392 * math.cos(math.radians(lat)) / 2 ** z


def src_tile(x, y, z=MAX_SRC_Z, photo="2009"):
    p = os.path.join(CACHE, "orto" + photo, str(z), str(x), f"{y}.jpg")
    if not os.path.exists(p):
        q = dict(SERVICE="WMTS", REQUEST="GetTile", VERSION="1.0.0", LAYER=PHOTOS[photo]["layer"], STYLE="default", FORMAT="image/jpeg",
                 TILEMATRIXSET="EPSG3857", TILEMATRIX=z, TILEROW=y, TILECOL=x)
        for attempt in range(4):
            try:
                data = urllib.request.urlopen(WMTS + urllib.parse.urlencode(q), timeout=20).read()
                Image.open(io.BytesIO(data)).verify()
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(1 + attempt)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".part", "wb") as fh:
            fh.write(data)
        os.replace(p + ".part", p)
    return Image.open(p).convert("RGB")


def mosaic(x0, y0, x1, y1, z=MAX_SRC_Z, get=src_tile, workers=6):
    """Mosaic of the pixel window [x0,x1) x [y0,y1) at zoom z."""
    tx0, ty0, tx1, ty1 = x0 // 256, y0 // 256, (x1 - 1) // 256, (y1 - 1) // 256
    jobs = [(x, y) for x in range(tx0, tx1 + 1) for y in range(ty0, ty1 + 1)]
    img = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    with ThreadPoolExecutor(workers) as ex:
        for (x, y), t in zip(jobs, ex.map(lambda j: get(*j), jobs)):
            img.paste(t, ((x - tx0) * 256, (y - ty0) * 256))
    return img.crop((x0 - tx0 * 256, y0 - ty0 * 256, x1 - tx0 * 256, y1 - ty0 * 256))


def align(photo):
    import numpy as np
    from overlay import tile as esri
    from scipy import ndimage
    places = {"THR 04": (40.4851, -3.4603), "THR 22": (40.5082, -3.4317), "C4/C5": (40.4997, -3.4395),
              "PE 7": (40.4912, -3.4603), "PE 1": (40.4815, -3.4570), "C2": (40.4870, -3.4557)}
    if photo == "2025":         # it is censored over the base: use places around it
        places = {"NW": (40.5072, -3.4795), "N": (40.5085, -3.4600), "NE": (40.5115, -3.4110), "E": (40.4925, -3.4085),
                  "SE": (40.4700, -3.4130), "S": (40.4740, -3.4390), "SW": (40.4690, -3.4700), "W": (40.4950, -3.4830)}

    def edges(im):
        g = np.asarray(im.convert("L"), float)
        g = ndimage.gaussian_filter(g, 1.5)
        e = np.hypot(ndimage.sobel(g, 0), ndimage.sobel(g, 1))
        e = np.minimum(e, np.percentile(e, 98))
        w = np.outer(np.hanning(e.shape[0]), np.hanning(e.shape[1]))
        return (e - e.mean()) * w

    for name, (la, lo) in places.items():
        cx, cy = map(int, px(la, lo, MAX_SRC_Z)); h = 384
        a = edges(mosaic(cx - h, cy - h, cx + h, cy + h, get=lambda x, y: src_tile(x, y, photo=photo)))
        b = edges(mosaic(cx - h, cy - h, cx + h, cy + h, get=lambda x, y: esri(MAX_SRC_Z, x, y)))
        c = np.fft.fftshift(np.fft.ifft2(np.fft.fft2(b) * np.conj(np.fft.fft2(a))).real)
        win = c[h - 60:h + 61, h - 60:h + 61]
        j, i = np.unravel_index(win.argmax(), win.shape)
        s = m_per_px(la, MAX_SRC_Z)
        print(f"{name:7} move photo east {(i - 60) * s:+5.1f} m, north {-(j - 60) * s:+5.1f} m   peak/std {win.max() / c.std():.1f}")


def quadkey(x, y, z):
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1))


def photo_block(photo, x0, y0, w, h, lod):
    """w x h output pixels from (x0, y0) at `lod`, shifted and colour-matched."""
    z = min(lod, MAX_SRC_Z)
    f = 2 ** (lod - z)                                       # output pixels per source pixel
    mpp = m_per_px(40.49, lod)
    cfg = PHOTOS[photo]
    fx, fy = (x0 - cfg["shift"][0] / mpp) / f, (y0 + cfg["shift"][1] / mpp) / f
    wx, wy = int(fx) - 4, int(fy) - 4
    src = mosaic(wx, wy, wx + w // f + 12, wy + h // f + 12, z, lambda x, y: src_tile(x, y, z, photo))
    im = src.transform((w, h), Image.AFFINE, (1 / f, 0, fx - wx, 0, 1 / f, fy - wy), Image.BICUBIC)
    return im.point([max(0, min(255, round(v * k + o))) for k, o in cfg["colour"] for v in range(256)])


def soft_mask(poly, feather, lod, x0, y0, W, H, k=16):
    """Coverage of poly over W x H tiles from tile (x0, y0) at 1/k scale, fading over `feather` metres inside its edge."""
    mpp = m_per_px(40.49, lod) * k
    pad = int(feather / mpp) + 3
    m = Image.new("L", (W * 256 // k + 2 * pad, H * 256 // k + 2 * pad), 0)
    pts = [((x - x0 * 256) / k + pad, (y - y0 * 256) / k + pad) for x, y in (px(la, lo, lod) for la, lo in poly)]
    ImageDraw.Draw(m).polygon(pts, fill=255)
    r = max(1, round(feather / 2 / mpp))
    m = m.filter(ImageFilter.MinFilter(2 * r + 1)).filter(ImageFilter.BoxBlur(r))
    return m.crop((pad, pad, pad + W * 256 // k, pad + H * 256 // k))


def tone_map(lod, x0, y0, W, H, n=4):
    """RGB multiplier (255 = 1.0) over W x H tiles from tile (x0, y0), n samples per tile side."""
    mpp = m_per_px(40.49, lod)
    s, w, no, e = BOX
    (wx, ny), (ex, sy) = px(no, w, lod), px(s, e, lod)
    data = []
    for j in range(H * n):
        y = (y0 + (j + .5) / n) * 256
        for i in range(W * n):
            x = (x0 + (i + .5) / n) * 256
            k = {}
            for edge, dist in (("W", x - wx), ("E", ex - x), ("N", y - ny), ("S", sy - y)):
                t = max(0.0, 1 - max(0.0, dist) * mpp / TONE_RAMP)
                k[edge] = t * t * (3 - 2 * t)
            tot = sum(k.values())
            f = 1 / tot if tot > 1 else 1.0
            data.append(tuple(round(255 * (c + sum(k[q] * f * (TONE_EDGE[q][b] - c) for q in k)))
                              for b, c in enumerate(TONE_CENTRE)))
    im = Image.new("RGB", (W * n, H * n))
    im.putdata(data)
    return im


def build(out, area, old, feather=100.0, lod=18, max_seconds=None, block=8, k=16):
    t0 = time.time()
    os.makedirs(out, exist_ok=True)
    job = hashlib.sha1(repr((area, old, feather, lod, block, PHOTOS, BOX, TONE_EDGE, TONE_CENTRE, TONE_RAMP, os.path.abspath(out))).encode()).hexdigest()[:12]
    done_file = os.path.join(CACHE, f"done_{job}.txt")
    done = set(open(done_file).read().split()) if os.path.exists(done_file) else set()
    pts = [px(la, lo, lod) for la, lo in area]
    x0, x1 = int(min(p[0] for p in pts) // 256), int(max(p[0] for p in pts) // 256)
    y0, y1 = int(min(p[1] for p in pts) // 256), int(max(p[1] for p in pts) // 256)
    W, H = x1 - x0 + 1, y1 - y0 + 1
    alpha = soft_mask(area, feather, lod, x0, y0, W, H, k)
    tone = tone_map(lod, x0, y0, W, H)
    use09 = soft_mask(old, 25.0, lod, x0, y0, W, H, k)
    total = len(range(0, W, block)) * len(range(0, H, block))
    n = seen = 0
    for bx in range(0, W, block):
        for by in range(0, H, block):
            seen += 1
            if f"{bx},{by}" in done:
                continue
            if max_seconds and time.time() - t0 > max_seconds:
                print(f"paused at block {seen}/{total}, {n} tiles this run: run the same command again to go on")
                return 3
            nx, ny = min(block, W - bx), min(block, H - by)
            win = tuple(v * 256 // k for v in (bx, by, bx + nx, by + ny))
            size, org = (nx * 256, ny * 256), ((x0 + bx) * 256, (y0 + by) * 256)
            a, m = alpha.crop(win), use09.crop(win)
            if a.getbbox():
                lo, hi = m.getextrema()
                im = photo_block("2009" if hi else "2025", *org, *size, lod)
                if hi and lo < 255:
                    im = Image.composite(im, photo_block("2025", *org, *size, lod), m.resize(size, Image.BILINEAR))
                box = tuple(v * 4 for v in (bx, by, bx + nx, by + ny))
                im = ImageChops.multiply(im, tone.resize(size, Image.BILINEAR, box))
                im.putalpha(a.resize(size, Image.BILINEAR))
                for i in range(nx):
                    for j in range(ny):
                        t = im.crop((i * 256, j * 256, i * 256 + 256, j * 256 + 256))
                        if t.getchannel("A").getbbox():
                            t.save(os.path.join(out, quadkey(x0 + bx + i, y0 + by + j, lod) + ".png"))
                            n += 1
            os.makedirs(CACHE, exist_ok=True)
            with open(done_file, "a") as fh:
                fh.write(f"{bx},{by}\n")
    files = [e for e in os.scandir(out) if e.name.endswith(".png")]
    print(f"complete: {len(files)} tiles, {sum(e.stat().st_size for e in files) / 1e6:.0f} MB in {out}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    al = sub.add_parser("align")
    al.add_argument("--photo", choices=PHOTOS, default="2009")
    b = sub.add_parser("build")
    b.add_argument("out")
    b.add_argument("--bbox", nargs=4, type=float, metavar=("S", "W", "N", "E"), help="instead of the whole area")
    b.add_argument("--lod", type=int, default=18)
    b.add_argument("--max-seconds", type=float)
    b.add_argument("--feather", type=float, default=100.0, help="metres over which the photo fades into Bing")
    a = ap.parse_args()
    if a.cmd == "align":
        align(a.photo)
    else:
        with open(AREA) as fh:
            cfg = json.load(fh)
        area = cfg["area"]
        if a.bbox:
            s, w, n, e = a.bbox
            area = [(s, w), (s, e), (n, e), (n, w)]
        sys.exit(build(a.out, area, cfg["photo2009"], a.feather, a.lod, a.max_seconds))
