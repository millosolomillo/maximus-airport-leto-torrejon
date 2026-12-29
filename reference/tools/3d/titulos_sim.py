"""Lista los objetos (titulos) que conoce el simulador abierto, por tipo.   python titulos_sim.py salida.txt"""
import ctypes as C, struct, sys
import camara as K
T = K.enum("SIMCONNECT_SIMOBJECT_TYPE"); s = K.Sim(); s.recv(1); out = []
for n, v in T.items():
    if n.endswith(("_USER", "_ALL", "_INVALID", "_HAZARD", "AIRCRAFT", "HELICOPTER", "BALLOON", "AVATAR", "CURRENT")): continue
    K.sc.SimConnect_EnumerateSimObjectsAndLiveries(s.h, 900 + v, v); vistos = 0; total = None
    for k, raw in s.recv(5, None):
        if "ENUMERATE_SIMOBJECT" in k:
            rid, num, ent, tot = struct.unpack_from("<4I", raw, 12); paso = 512
            for i in range(num):
                z = raw[28 + i * paso:28 + (i + 1) * paso]; out.append(f"{n[26:]}\t{z[:256].split(bytes(1))[0].decode('utf8', 'replace')}\t{z[256:512].split(bytes(1))[0].decode('utf8', 'replace')}")
            vistos += num
    print(n, vistos)
s.close(); open(sys.argv[1], "w", encoding="utf-8").write("\n".join(sorted(set(out)))); print(len(set(out)))
