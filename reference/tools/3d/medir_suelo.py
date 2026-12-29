"""Altura del terreno del simulador en muchos puntos a la vez: pone coches pequenos del juego en el suelo, lee GROUND ALTITUDE de cada uno y los quita. No mueve el avion.
python medir_suelo.py puntos.json salida.json   puntos: [[lat, lon], ...]; salida: [[lat, lon, metros], ...]
Con el simulador en vuelo cerca de la zona. Si dice que faltan puntos, repetir: solo mide los que faltan."""
import ctypes as C, json, math, os, struct, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import camara
s = camara.Sim(); sc = camara.sc
class Ini(C.Structure): _pack_ = 1; _fields_ = [("v", C.c_double * 6), ("suelo", C.c_uint32), ("vel", C.c_uint32)]
sc.SimConnect_AICreateSimulatedObject.argtypes = [C.c_void_p, C.c_char_p, Ini, C.c_uint32]
for n, u in (("GROUND ALTITUDE", "meters"), ("PLANE LATITUDE", "degrees"), ("PLANE LONGITUDE", "degrees")): sc.SimConnect_AddToDataDefinition(s.h, 9, n.encode(), u.encode(), camara.DT["SIMCONNECT_DATATYPE_FLOAT64"], C.c_float(0), 0xffffffff)
P = json.load(open(sys.argv[1])); out = json.load(open(sys.argv[2])) if os.path.exists(sys.argv[2]) else []; ya = {tuple(p[:2]) for p in out}; P = [p for p in P if tuple(p) not in ya]; t0 = time.time()
for g in range(0, len(P), 40):
    if time.time() - t0 > 80: break
    L = P[g:g + 40]; oid = {}; z = {}
    for i, (u, v) in enumerate(L): sc.SimConnect_AICreateSimulatedObject(s.h, b"Microsoft_MiniCar_01", Ini((u, v, 609 / .3048, 0, 0, 0), 1, 0), 100000 + g + i)
    fin = time.time() + 6
    while len(oid) < len(L) and time.time() < fin:
        for k, b in s.recv(.3):
            if k == "ASSIGNED_OBJECT_ID": r, o = struct.unpack_from("<2I", b, 12); oid[o] = r - 100000 - g
    s.recv(1.2)
    for o, i in oid.items(): sc.SimConnect_RequestDataOnSimObject(s.h, 200000 + g + i, 9, o, 1, 0, 0, 0, 0)
    fin = time.time() + 3
    while len(z) < len(oid) and time.time() < fin:
        for k, b in s.recv(.3):
            if k == "SIMOBJECT_DATA": i = struct.unpack_from("<I", b, 12)[0] - 200000 - g; z[i] = struct.unpack_from("<3d", b, 40)
    for o in oid: sc.SimConnect_AIRemoveObject(s.h, o, 300000)
    for i, (h, la, lo) in z.items(): out.append([*L[i], round(h, 3)])
    json.dump(out, open(sys.argv[2], "w"))
print("medidos", len(out), "faltan", len(P) + len(ya) - len(out), "%.0f s" % (time.time() - t0)); s.recv(.3); s.close()
