"""Quita de los .blend la ruta de la carpeta personal que Blender guarda dentro. Pasarlo antes de cada subida: el repositorio es publico.

blender -b --factory-startup --python sin_ruta.py -- ARCHIVO.blend ...      (con el Python de Blender, que trae zstandard)
"""
import re, sys, zstandard as z

RUTA = rb"[A-Za-z]:[\\/]+Users[\\/][^\x00]*"
for f in sys.argv[sys.argv.index("--") + 1:]:
    d = open(f, "rb").read()
    junto = d[:7] == b"BLENDER"                                      # sin comprimir
    if not junto:
        d = z.ZstdDecompressor().stream_reader(d, read_across_frames=True).read()
    n, k = re.subn(RUTA, lambda m: b"//" + b"\0" * (len(m[0]) - 2), d)          # mismo largo: el archivo no se descoloca
    assert len(n) == len(d) and n[:7] == b"BLENDER", f
    if k:
        open(f, "wb").write(n if junto else z.ZstdCompressor(level=10).compress(n))
    print("LIMPIO" if k else "YA ESTABA", f, k, "rutas")
