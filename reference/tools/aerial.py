#!/usr/bin/env python3
"""Build MSFS 2024 aerial-image tiles (CGL source) from the 2009 orthophoto of the Comunidad de Madrid.

The 2009 PNOA flight is the only openly licensed imagery found that is sharp over the air base.
Credit it in the package: "Ortofoto 2009: Comunidad de Madrid / Sistema Cartografico Nacional, CC BY 4.0".

  python reference/tools/aerial.py align                          measure its offset against the Esri imagery
  python reference/tools/aerial.py build OUT_DIR                  write the tiles of reference/aerial_area.json
  python reference/tools/aerial.py build OUT_DIR --bbox S W N E --lod 20      small test at the SDK's native level

build needs only pillow; align also needs numpy, scipy and the Esri tiles that overlay.py caches. Tiles are generated, not
committed: 256x256 RGBA PNG named by quadkey; MSFS builds the lower levels itself, so never mix levels in one folder.
The SDK documents LOD20 (0.11 m/px here); LOD19 (0.23 m/px) still out-resolves the 0.5 m photo at a quarter of the size.
A build can be interrupted and run again: finished blocks are skipped.
"""
import argparse, hashlib, io, json, math, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from letoxml import ROOT
from PIL import Image, ImageDraw, ImageFilter

WMTS = "https://idem.comunidad.madrid/srvimagenes2/ogc/wmts/visorcartografia2?"
LAYER = "fotosAereasHistoricas_2000-2009_orto-50cm-2009-etrs89"
CACHE = os.path.join(ROOT, "reference", ".cache", "orto2009")
SRC_Z = 19
AREA = os.path.join(ROOT, "reference", "aerial_area.json")
SHIFT_M = (1.3, 1.3)            # metres (east, north) added to the photo to line it up; measured with "align"

GAIN = (0.96, 1.01, 0.90)       # R, G, B: the photo is redder than the MSFS ground around it (measured in the sim)


def px(lat, lon, z):
    n = 256 * 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def m_per_px(lat, z):
    return 156543.03392 * math.cos(math.radians(lat)) / 2 ** z


def src_tile(x, y, z=SRC_Z):
    p = os.path.join(CACHE, str(z), str(x), f"{y}.jpg")
    if not os.path.exists(p):
        q = dict(SERVICE="WMTS", REQUEST="GetTile", VERSION="1.0.0", LAYER=LAYER, STYLE="default", FORMAT="image/jpeg",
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


def mosaic(x0, y0, x1, y1, z=SRC_Z, get=src_tile, workers=6):
    """Mosaic of the pixel window [x0,x1) x [y0,y1) at zoom z."""
    tx0, ty0, tx1, ty1 = x0 // 256, y0 // 256, (x1 - 1) // 256, (y1 - 1) // 256
    jobs = [(x, y) for x in range(tx0, tx1 + 1) for y in range(ty0, ty1 + 1)]
    img = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256))
    with ThreadPoolExecutor(workers) as ex:
        for (x, y), t in zip(jobs, ex.map(lambda j: get(*j), jobs)):
            img.paste(t, ((x - tx0) * 256, (y - ty0) * 256))
    return img.crop((x0 - tx0 * 256, y0 - ty0 * 256, x1 - tx0 * 256, y1 - ty0 * 256))


def align():
    import numpy as np
    from overlay import tile as esri
    from scipy import ndimage
    places = {"THR 04": (40.4851, -3.4603), "THR 22": (40.5082, -3.4317), "C4/C5": (40.4997, -3.4395),
              "PE 7": (40.4912, -3.4603), "PE 1": (40.4815, -3.4570), "C2": (40.4870, -3.4557)}

    def edges(im):
        g = np.asarray(im.convert("L"), float)
        g = ndimage.gaussian_filter(g, 1.5)
        e = np.hypot(ndimage.sobel(g, 0), ndimage.sobel(g, 1))
        e = np.minimum(e, np.percentile(e, 98))
        w = np.outer(np.hanning(e.shape[0]), np.hanning(e.shape[1]))
        return (e - e.mean()) * w

    for name, (la, lo) in places.items():
        cx, cy = map(int, px(la, lo, SRC_Z)); h = 384
        a = edges(mosaic(cx - h, cy - h, cx + h, cy + h))
        b = edges(mosaic(cx - h, cy - h, cx + h, cy + h, get=lambda x, y: esri(SRC_Z, x, y)))
        c = np.fft.fftshift(np.fft.ifft2(np.fft.fft2(b) * np.conj(np.fft.fft2(a))).real)
        win = c[h - 60:h + 61, h - 60:h + 61]
        j, i = np.unravel_index(win.argmax(), win.shape)
        s = m_per_px(la, SRC_Z)
        print(f"{name:7} move photo east {(i - 60) * s:+5.1f} m, north {-(j - 60) * s:+5.1f} m   peak/std {win.max() / c.std():.1f}")


def quadkey(x, y, z):
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1))


def build(out, poly, feather=25.0, lod=19, max_seconds=None, block=8):
    """Write RGBA tiles at `lod` covering poly [(lat, lon), ...]; alpha fades to 0 over `feather` metres inside its edge."""
    t0 = time.time()
    os.makedirs(out, exist_ok=True)
    job = hashlib.sha1(repr((poly, feather, SHIFT_M, GAIN, block, os.path.abspath(out))).encode()).hexdigest()[:12]
    done_file = os.path.join(CACHE, f"done_{lod}_{job}.txt")
    done = set(open(done_file).read().split()) if os.path.exists(done_file) else set()
    pts = [px(la, lo, lod) for la, lo in poly]
    lat0 = sum(p[0] for p in poly) / len(poly)
    mpp = m_per_px(lat0, lod)
    x0, x1 = int(min(p[0] for p in pts) // 256), int(max(p[0] for p in pts) // 256)
    y0, y1 = int(min(p[1] for p in pts) // 256), int(max(p[1] for p in pts) // 256)
    # alpha mask at 1/16 scale: shrink the polygon by half the feather, then blur
    k = 16
    pad = int(feather / mpp / k) + 2
    W, H = (x1 - x0 + 1) * 256 // k, (y1 - y0 + 1) * 256 // k
    m = Image.new("L", (W + 2 * pad, H + 2 * pad), 0)
    ImageDraw.Draw(m).polygon([((x - x0 * 256) / k + pad, (y - y0 * 256) / k + pad) for x, y in pts], fill=255)
    r = max(1, int(feather / 2 / mpp / k))
    m = m.filter(ImageFilter.MinFilter(2 * r + 1)).filter(ImageFilter.BoxBlur(r)).crop((pad, pad, pad + W, pad + H))
    f = 2 ** (lod - SRC_Z)          # output pixels per source pixel; lod must be >= SRC_Z
    sx, sy = SHIFT_M[0] / mpp, -SHIFT_M[1] / mpp          # shift in output pixels
    n = blocks = 0
    total = len(range(x0, x1 + 1, block)) * len(range(y0, y1 + 1, block))
    for bx in range(x0, x1 + 1, block):
        for by in range(y0, y1 + 1, block):
            blocks += 1
            if f"{bx},{by}" in done:
                continue
            if max_seconds and time.time() - t0 > max_seconds:
                print(f"paused at block {blocks}/{total}, {n} tiles this run: run the same command again to go on")
                return 3
            nx, ny = min(block, x1 + 1 - bx), min(block, y1 + 1 - by)
            a = m.crop(((bx - x0) * 256 // k, (by - y0) * 256 // k, (bx - x0 + nx) * 256 // k, (by - y0 + ny) * 256 // k))
            if not a.getbbox():
                continue
            a = a.resize((nx * 256, ny * 256), Image.BILINEAR)
            wx0, wy0 = int((bx * 256 - sx) / f) - 4, int((by * 256 - sy) / f) - 4
            src = mosaic(wx0, wy0, wx0 + nx * 256 // int(f) + 12, wy0 + ny * 256 // int(f) + 12)
            im = src.transform((nx * 256, ny * 256), Image.AFFINE,
                               (1 / f, 0, (bx * 256 - sx) / f - wx0, 0, 1 / f, (by * 256 - sy) / f - wy0), Image.BICUBIC)
            im = im.point([min(255, round(v * g)) for g in GAIN for v in range(256)])
            im.putalpha(a)
            for i in range(nx):
                for j in range(ny):
                    t = im.crop((i * 256, j * 256, i * 256 + 256, j * 256 + 256))
                    if t.getchannel("A").getbbox():
                        t.save(os.path.join(out, quadkey(bx + i, by + j, lod) + ".png"))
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
    sub.add_parser("align")
    b = sub.add_parser("build")
    b.add_argument("out")
    b.add_argument("--bbox", nargs=4, type=float, metavar=("S", "W", "N", "E"), help="instead of the base area")
    b.add_argument("--lod", type=int, default=19)
    b.add_argument("--max-seconds", type=float)
    b.add_argument("--feather", type=float, default=25.0, help="metres over which the photo fades out at its edge")
    a = ap.parse_args()
    if a.cmd == "align":
        align()
    else:
        if a.bbox:
            s, w, n, e = a.bbox
            area = [(s, w), (s, e), (n, e), (n, w)]
        else:
            with open(AREA) as fh:
                area = [tuple(p) for p in json.load(fh)["polygon"]]
        sys.exit(build(a.out, area, a.feather, a.lod, a.max_seconds))
