"""Compila PackageSources/Modules/leto-naves-coches.wasm: los vehiculos aparcados de la parcela del museo del Ala 12.

Son vehiculos del juego base, llamados por su titulo; el modulo los pone de dia y los retira de noche, porque encienden los faros solos.
Los sitios estan en naves_coches.txt y el programa en naves_coches.cpp. LETO.xml no se toca. Necesita las herramientas WASM del SDK de MSFS 2024
y que PackageDefinitions tenga el grupo "modules" (lo trae 3d-modeling). El modo de compilar es el de fighter_aircraft.py.

    python reference/tools/naves_coches.py [--sdk PATH]
"""
import argparse, math, os, subprocess, tempfile

LAT0, LON0, RUMBO, M_LAT, M_LON = 40.49074, -3.43825, 43.2, 111040.0, 84870.0
AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "..", "..", "PackageSources", "Modules", "leto-naves-coches.wasm")


def ll(u, v):
    s, c = math.sin(math.radians(RUMBO)), math.cos(math.radians(RUMBO))
    return LAT0 + (u * c + v * s) / M_LAT, LON0 + (u * s - v * c) / M_LON


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sdk", default=r"C:\MSFS 2024 SDK")
    p.add_argument("--salida", default=SALIDA)
    a = p.parse_args()
    with open(os.path.join(AQUI, "naves_coches.txt"), encoding="utf-8") as fh:
        filas = [r.rstrip("\n").split("|") for r in fh if r[0] != "#"]
    wasm = os.path.join(a.sdk, "WASM"); raiz = os.path.join(wasm, "wasi-sysroot"); bib = os.path.join(raiz, "lib", "wasm32-wasi"); inc = os.path.join(raiz, "include")
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "naves_coches.inc"), "w", encoding="utf-8") as fh:
            for t, u, v, h in filas:
                fh.write('{ "%s", %.9f, %.9f, %.2f },\n' % (t, *ll(float(u), float(v)), float(h)))
        obj = os.path.join(tmp, "coches.o")
        subprocess.run([os.path.join(wasm, "llvm", "bin", "clang-cl.exe"), "-c", "--target=wasm32-unknown-wasi", "/clang:--sysroot=" + raiz,
                        "/clang:-O2", "/clang:-mbulk-memory", "/clang:-fvisibility=hidden", "/clang:-ffunction-sections", "/clang:-fdata-sections",
                        "/GS-", "/clang:-fno-stack-protector", "/clang:-fwritable-strings", "/clang:-fstack-size-section", "/clang:-fno-exceptions",
                        "/clang:-fms-extensions", "-W3", "-Wno-unused-command-line-argument",
                        "-D_MSFS_WASM=1", "-D__wasi__", "-D_LIBCPP_NO_EXCEPTIONS", "-D_USE_MATH_DEFINES",
                        "-I", os.path.join(wasm, "include"), "-I", os.path.join(a.sdk, "SimConnect SDK", "include"),
                        "/clang:-isystem" + os.path.join(inc, "c++", "v1"), "/clang:-isystem" + os.path.join(inc, "wasm32-wasi"),
                        "/clang:-isystem" + inc, "-I", tmp, os.path.join(AQUI, "naves_coches.cpp"), "-o", obj], check=True)
        exporta = ("malloc free __wasm_call_ctors mallinfo mchunkit_begin mchunkit_next get_pages_state mark_decommit_pages "
                   "GetSimConnectVersion GetExtensionVersion GetExtensionVersionBuffer").split()
        os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)
        subprocess.run([os.path.join(wasm, "llvm", "bin", "wasm-ld.exe"), "--no-entry", "--stack-guard-page", "--allow-undefined", "--export-dynamic",
                        "--export-table", *(x for e in exporta for x in ("--export", e)), "--gc-sections", "-O3", "--strip-debug", "-L", bib, obj,
                        "-lc++", "-lc++abi", "-lc", os.path.join(bib, "libclang_rt.builtins-wasm32.a"), "-lc",
                        os.path.join(wasm, "WasmVersions", "MSFS_WasmVersions.a"), "-o", a.salida], check=True)
    print(f"{len(filas)} vehiculos, {os.path.getsize(a.salida)} bytes en {os.path.normpath(a.salida)}")


if __name__ == "__main__":
    main()
