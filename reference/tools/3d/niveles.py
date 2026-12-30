"""Comprueba los niveles de detalle con las normas de reference/estandar-lods.md.

python niveles.py REPO LETO_Objeto [LETO_Otro ...]    un informe por modelo
python niveles.py REPO                                todos, una linea cada uno, primero los peores (medio minuto)

Por cada cambio de nivel dice a que tamano ocurre de verdad, a que distancia y cuantos pixeles salta.
- El tamano que manda es el mayor entre el minSize escrito y el que imponen los vertices (tabla del SDK, calidad Alta).
- El salto es lo que se separa un nivel del siguiente (percentil 99 de su superficie) en una pantalla de 1440 de alto.
- Las distancias suponen un campo de vision vertical de 45 grados.
Es un calculo: no sustituye a mirarlo en el simulador. No escribe nada. Necesita numpy y scipy.
"""
import glob, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial import cKDTree

KIND = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
SIZE = {"SCALAR": 1, "VEC3": 3}
VERTICES = [0, 1000, 2500, 5000, 30000, 60000, 150000, 250000, 500000, 1e6, 2e6]
MINIMO = [0, 0, 1, 2, 12, 24, 60, 100, 141.4, 199.7, 282.2]
ALTO, CAMPO = 1440, 2 * np.tan(np.radians(22.5))
BIEN, MAL = 2, 7                                       # 2 es el objetivo; el QRA, que esta aprobado, llega a 6


def matriz(n):
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    m = np.eye(4)
    if "rotation" in n:
        x, y, z, w = n["rotation"]
        m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    m[:3, :3] = m[:3, :3] * np.array(n.get("scale", [1, 1, 1]))
    m[:3, 3] = n.get("translation", [0, 0, 0])
    return m


def leer(path):
    """triangulos en metros, vertices, piezas de dibujo y materiales de un nivel, sin la colision"""
    g = json.load(open(path, encoding="utf-8"))
    blob = open(path[:-5] + ".bin", "rb").read()
    tris, vertices, mats = [], {}, []

    def datos(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t, k = np.dtype(KIND[a["componentType"]]), SIZE[a["type"]]
        o, paso = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 0)
        if paso in (0, t.itemsize * k):
            return np.frombuffer(blob, t, a["count"] * k, o).reshape(-1, k)
        return np.stack([np.frombuffer(blob, t, k, o + j * paso) for j in range(a["count"])])

    def nodo(i, m):
        n = g["nodes"][i]
        m = m @ matriz(n)
        if "mesh" in n and not n.get("name", "").startswith("COL"):
            for p in g["meshes"][n["mesh"]]["primitives"]:
                k = p["attributes"]["POSITION"]
                v = datos(k).astype(float) @ m[:3, :3].T + m[:3, 3]
                vertices[k] = len(v)
                mats.append(p.get("material"))
                tris.append(v[datos(p["indices"]).reshape(-1, 3)])
        for c in n.get("children", ()):
            nodo(c, m)

    for i in g["scenes"][g.get("scene", 0)]["nodes"]:
        nodo(i, np.eye(4))
    return np.concatenate(tris), sum(vertices.values()), len(mats), len(set(mats))


def muestra(t, cuantos, azar):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a = np.linalg.norm(n, axis=1)
    ok = a > 1e-12
    t, n, a = t[ok], n[ok] / a[ok, None], a[ok]
    i = azar.choice(len(t), cuantos, p=a / a.sum())
    u, v = azar.random((2, cuantos))
    fuera = u + v > 1
    u[fuera], v[fuera] = 1 - u[fuera], 1 - v[fuera]
    return t[i, 0] + u[:, None] * (t[i, 1] - t[i, 0]) + v[:, None] * (t[i, 2] - t[i, 0]), n[i], a.sum() / 2


def separacion(a, b):
    """metros que se aparta la superficie del nivel a de la del nivel b"""
    azar = np.random.default_rng(1)
    p, _, _ = muestra(a, 12000, azar)
    q, n, area = muestra(b, 150000, azar)
    d, i = cKDTree(q).query(p, k=6)
    plano = np.abs(((p[:, None] - q[i]) * n[i]).sum(-1))
    cerca = np.where(d < 4 * (area / len(q)) ** .5, plano, np.inf).min(1)
    return float(np.percentile(np.where(np.isinf(cerca), d.min(1), cerca), 99))


def revisar(carpeta):
    name = os.path.basename(carpeta)
    xml = open(os.path.join(carpeta, name + ".xml"), encoding="utf-8").read()
    lods = [(float(s), f) for s, f in re.findall(r'<LOD minSize="([\d.]+)" ModelFile="([^"]+)"', xml)]
    datos = [leer(os.path.join(carpeta, f)) for _, f in lods]
    p = datos[0][0].reshape(-1, 3)
    d = float(np.linalg.norm(p.max(0) - p.min(0)))
    lineas, avisos, fallos, peor = [], [], [], 0
    if len(lods) > 7:
        fallos.append(f"{len(lods)} niveles: el simulador admite 7")
    for k, ((escrito, _), (t, v, piezas, mats)) in enumerate(zip(lods, datos)):
        texto = f"  LOD{k:02d}: {len(t)} triangulos, {v} vertices, {mats} materiales en {piezas} piezas, minSize {escrito:g}"
        if k == len(lods) - 1:
            if k and escrito:
                avisos.append(f"LOD{k:02d}: el SDK fuerza el ultimo minSize a 0,1; {escrito:g} no lo hace desaparecer")
            lineas.append(texto)
            break
        pide = float(np.interp(v, VERTICES, MINIMO))
        real = max(escrito, pide, 1 if k == len(lods) - 2 else 0)
        salto = separacion(t, datos[k + 1][0])
        px = salto / d * real / 100 * ALTO
        peor = max(peor, px)
        lineas.append(f"{texto} (manda {real:.3g}); cambia a {d / CAMPO * 100 / real:.0f} m y salta {px:.1f} px ({salto * 100:.0f} cm)")
        if pide > 1.3 * max(escrito, 1):
            avisos.append(f"LOD{k:02d}: sus vertices piden minSize {pide:.3g}; el {escrito:g} escrito no se cumple")
        if datos[k + 1][1] > .6 * v:
            avisos.append(f"LOD{k + 1:02d}: conserva el {100 * datos[k + 1][1] / v:.0f} % de los vertices del anterior")
        if px > BIEN:
            tope = 100 * BIEN / ALTO * d / salto
            (fallos if px > MAL else avisos).append(f"LOD{k:02d}: salta {px:.1f} px; para {BIEN} px, minSize {tope:.2g} o un nivel siguiente mas fiel")
    return name, d, lineas, avisos, fallos, peor, "/".join(f"{x[1] / 1000:.1f}" for x in datos)


if __name__ == "__main__":
    lib = os.path.join(sys.argv[1], "PackageSources", "ModelLib")
    pedidos = sys.argv[2:]
    carpetas = [os.path.join(lib, n) for n in pedidos] or sorted(filter(os.path.isdir, glob.glob(os.path.join(lib, "LETO_*"))))
    with ProcessPoolExecutor(min(6, len(carpetas))) as ex:
        todo = list(ex.map(revisar, carpetas))
    if pedidos:
        for name, d, lineas, avisos, fallos, _, _ in todo:
            print(f"{name}: esfera de {d:.1f} m", *lineas, *("  aviso: " + a for a in avisos), *("  MAL: " + f for f in fallos), sep="\n")
    else:
        for name, d, _, avisos, fallos, peor, miles in sorted(todo, key=lambda x: -x[5]):
            print(f"{'MAL  ' if fallos else 'aviso' if avisos else 'bien '} {name}: {d:.0f} m, miles de vertices {miles}, peor salto {peor:.1f} px")
    malos = sum(bool(x[4]) for x in todo)
    print(f"{malos} de {len(todo)} modelos con algun salto de mas de {MAL} px o demasiados niveles" if malos else "todo bien")
    sys.exit(bool(malos))
