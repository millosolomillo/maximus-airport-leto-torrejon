"""Lleva las texturas de blender/textures (normales OpenGL) a ModelLib/texture (DirectX), con su .png.xml.

python texturas.py REPO LETO_Objeto [fina]

fina: los mapas de detalle de color se compilan en calidad alta (el doble de peso). Sin ello, los tonos suaves de un suelo grande salen con motas naranjas y verdosas.
"""
import glob, os, sys
import numpy as np
from PIL import Image

repo, name = sys.argv[1:3]
fina = "fina" in sys.argv[3:]
SLOT = {"ALBD": "MTL_BITMAP_DECAL0", "COMP": "MTL_BITMAP_METAL_ROUGH_AO", "NORM": "MTL_BITMAP_NORMAL", "EMIS": "MTL_BITMAP_EMISSIVE"}
DETAIL = {"ALBD": "MTL_BITMAP_DETAILDIFFUSE", "NORM": "MTL_BITMAP_DETAILNORMAL"}     # mapas de detalle: LETO_Objeto_Detalle_*
dst = os.path.join(repo, "PackageSources", "ModelLib", "texture")
os.makedirs(dst, exist_ok=True)
files = sorted(glob.glob(os.path.join(repo, "blender", "textures", name + "_*.png")))
assert files, "no hay texturas de " + name
for f in files:
    base = os.path.basename(f)
    kind = base[:-4].rsplit("_", 1)[1]
    a = np.array(Image.open(f).convert("RGBA" if kind == "ALBD" and "A" in Image.open(f).getbands() else "RGB"))
    assert kind in SLOT, "sufijo desconocido: " + base
    assert all(s & (s - 1) == 0 for s in a.shape[:2]), f"{base}: {a.shape[1]}x{a.shape[0]} no es potencia de dos"
    if kind == "NORM":
        a[..., 1] = 255 - a[..., 1]
    Image.fromarray(a).save(os.path.join(dst, base))
    extra = "<ForceNoAlpha>true</ForceNoAlpha>" if kind == "COMP" else '<UserFlags Type="_DEFAULT">+QUALITYHIGH</UserFlags>' if fina and base.endswith("_Detalle_ALBD.png") else ""
    slot = DETAIL[kind] if "_Detalle_" in base else SLOT[kind]
    with open(os.path.join(dst, base + ".xml"), "w", newline="\n") as x:
        x.write(f"<BitmapConfiguration><BitmapSlot>{slot}</BitmapSlot>{extra}</BitmapConfiguration>")
    print(base, a.shape[1], "x", a.shape[0])
