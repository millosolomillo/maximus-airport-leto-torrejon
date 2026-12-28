"""Build the module that parks F-18s under some of the fighter shelters and takes one away when the user is on its stand.

The aircraft are the Spanish F-18 of the IVAO MTL, called by its title: nothing of the MTL is in the package, and whoever does not
have it installed sees the shelters empty. The stands are read from LETO.xml; run it again if they move. Source: fighter_aircraft.cpp.
It needs the WASM tools of the MSFS 2024 SDK.

    python reference/tools/fighter_aircraft.py [--xml PATH] [--sdk PATH]
"""
import argparse
import os
import subprocess
import tempfile

from fighter_shelters import ORIGIN, shelters
from letoxml import XML_PATH, Local, load_xml

TITLE = "F18 AME"
STANDS = [2, 5, 34, 38, 42, 46]                                  # those with a power unit beside them (fighter_equipment.py)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "PackageSources", "Modules", "leto-fighters.wasm")


def table(path):
    """rows of STANDS for the module"""
    loc = Local(*ORIGIN)
    combat = [p for p in load_xml(path)[1].iter("TaxiwayParking") if p.get("type") == "RAMP_MIL_COMBAT"]
    rows = ""
    for number, lat, lon, _, _ in shelters(path):
        if number in STANDS:                                     # other aprons repeat the numbers: the one under the shelter
            away, p = min(((loc.dist((lat, lon), (float(p.get("lat")), float(p.get("lon")))), p) for p in combat), key=lambda d: d[0])
            assert away < 4 and int(p.get("number")) == number, number
            rows += '{ "%s", %s, %s, %s }, // %d\n' % (TITLE, p.get("lat"), p.get("lon"), p.get("heading"), number)
    return rows


def build(rows, sdk, source="fighter_aircraft", out=OUT):
    """compile source.cpp, which includes rows as source.inc"""
    wasm = os.path.join(sdk, "WASM")
    root = os.path.join(wasm, "wasi-sysroot")
    include, lib = os.path.join(root, "include"), os.path.join(root, "lib", "wasm32-wasi")
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, source + ".inc"), "w", encoding="utf-8") as f:
            f.write(rows)
        obj = os.path.join(tmp, "fighters.o")
        subprocess.run([os.path.join(wasm, "llvm", "bin", "clang-cl.exe"), "-c", "--target=wasm32-unknown-wasi", "/clang:--sysroot=" + root,
                        "/clang:-O2", "/clang:-mbulk-memory", "/clang:-fvisibility=hidden", "/clang:-ffunction-sections", "/clang:-fdata-sections",
                        "/GS-", "/clang:-fno-stack-protector", "/clang:-fwritable-strings", "/clang:-fstack-size-section", "/clang:-fno-exceptions",
                        "/clang:-fms-extensions", "-W3", "-Wno-unused-command-line-argument",
                        "-D_MSFS_WASM=1", "-D__wasi__", "-D_LIBCPP_NO_EXCEPTIONS", "-D_USE_MATH_DEFINES",
                        "-I", os.path.join(wasm, "include"), "-I", os.path.join(sdk, "SimConnect SDK", "include"),
                        "/clang:-isystem" + os.path.join(include, "c++", "v1"), "/clang:-isystem" + os.path.join(include, "wasm32-wasi"),
                        "/clang:-isystem" + include, "-I", tmp, os.path.join(HERE, source + ".cpp"), "-o", obj], check=True)
        exports = ("malloc free __wasm_call_ctors mallinfo mchunkit_begin mchunkit_next get_pages_state mark_decommit_pages "
                   "GetSimConnectVersion GetExtensionVersion GetExtensionVersionBuffer").split()
        os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run([os.path.join(wasm, "llvm", "bin", "wasm-ld.exe"), "--no-entry", "--stack-guard-page", "--allow-undefined", "--export-dynamic",
                        "--export-table",
                        *(a for e in exports for a in ("--export", e)), "--gc-sections", "-O3", "--strip-debug", "-L", lib, obj, "-lc++", "-lc++abi",
                        "-lc", os.path.join(lib, "libclang_rt.builtins-wasm32.a"), "-lc", os.path.join(wasm, "WasmVersions", "MSFS_WasmVersions.a"),
                        "-o", out], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--xml", default=XML_PATH)
    p.add_argument("--sdk", default=r"C:\MSFS 2024 SDK")
    a = p.parse_args()
    build(table(a.xml), a.sdk)
    print(f"{len(STANDS)} aircraft, {os.path.getsize(OUT)} bytes in {os.path.normpath(OUT)}")


if __name__ == "__main__":
    main()
