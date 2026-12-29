"""Barrido de colision: como choque.py, en varias pasadas cortas a distinto lado del objeto. Pone el avion a unos metros de un objeto, lo echa a rodar hacia el y mira si se para. Al acabar lo devuelve a su sitio.
python choque_barrido.py ESTE NORTE RUMBO DISTANCIA NUDOS LADO_MIN LADO_MAX PASO     ESTE y NORTE, ejes de las torres; RUMBO, hacia donde rueda; LADO, metros a la derecha (pasada de control)
"""
import ctypes as C, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camara
LAT0, LON0, MN, ME, FT = 40.485553340645886, -3.4488958658198423, 111040., 84870., .3048
e, n, rumbo, dist, kt, l0, l1, paso = map(float, sys.argv[1:9])
s = camara.Sim(); sc = camara.sc; avisos = []; recv = s.recv
def oye(seg, until=None):                                                 # guarda los avisos (choque) que lleguen entre lectura y lectura
    r = recv(seg, until); avisos.extend(k for k, _ in r if k.startswith("EVENT")); return r
s.recv = oye
class Ini(C.Structure):
    _pack_ = 1
    _fields_ = [("v", C.c_double * 6), ("suelo", C.c_uint32), ("vel", C.c_uint32)]
sc.SimConnect_AddToDataDefinition(s.h, 6, b"Initial Position", None, camara.DT["SIMCONNECT_DATATYPE_INITPOSITION"], C.c_float(0), 0xffffffff)
sc.SimConnect_AddToDataDefinition(s.h, 7, b"VELOCITY BODY Z", b"feet per second", camara.DT["SIMCONNECT_DATATYPE_FLOAT64"], C.c_float(0), 0xffffffff)
sc.SimConnect_MapClientEventToSimEvent(s.h, 2, b"PARKING_BRAKE_SET"); sc.SimConnect_SubscribeToSystemEvent(s.h, 50, b"Crashed")
def pon(la, lo, alt, r):
    i = Ini((la, lo, alt / FT, 0, 0, r), 1, 0); sc.SimConnect_SetDataOnSimObject(s.h, 6, 0, 0, 0, C.sizeof(i), C.byref(i))
freno = lambda v: sc.SimConnect_TransmitClientEvent(s.h, 0, 2, v, 1, 16)
V = [("PLANE LATITUDE", "degrees"), ("PLANE LONGITUDE", "degrees"), ("PLANE ALTITUDE", "meters"), ("PLANE HEADING DEGREES TRUE", "degrees"), ("GROUND ALTITUDE", "meters"), ("SIM ON GROUND", "bool"),
     ("VELOCITY BODY Z", "knots"), ("BRAKE PARKING POSITION", "bool"), ("PLANE PITCH DEGREES", "degrees"), ("PLANE BANK DEGREES", "degrees")]
casa = s.vars(V); assert casa[5] == 1 and abs(casa[6]) < 1, "el avion no esta parado en el suelo"
g = math.radians(rumbo); u, d = (math.sin(g), math.cos(g)), (math.cos(g), -math.sin(g))      # hacia delante y hacia la derecha, en este y norte
try:
    lado = l0
    while lado <= l1 + 1e-6:
        a, b = e - u[0] * dist + d[0] * lado, n - u[1] * dist + d[1] * lado
        freno(1); pon(LAT0 + b / MN, LON0 + a / ME, casa[2] + 30, rumbo); s.recv(float(os.environ.get("ESPERA", 2))); freno(0); s.recv(.4)
        v = C.c_double(kt / .592484); sc.SimConnect_SetDataOnSimObject(s.h, 7, 0, 0, 0, 8, C.byref(v)); t0 = time.time(); antes = kt; golpe = ""; lp = None
        while time.time() - t0 < 2 * dist / (kt * .5144) + .5:
            r = s.vars(V); p = ((r[1] - LON0) * ME - e, (r[0] - LAT0) * MN - n); av, la = p[0] * u[0] + p[1] * u[1], p[0] * d[0] + p[1] * d[1]
            if lp is None and av > -1: lp = la
            if antes - r[6] > 2 and time.time() - t0 > .3: golpe = f"GOLPE en avance {av:.1f} m, de {antes:.1f} a {r[6]:.1f} kt"; break
            antes = r[6]; s.recv(.04)
        print(f"lado {lado:5.1f} (al pasar {lp if lp is None else round(lp, 1)}): {golpe or 'pasa'}; final {av:.1f} m, {r[6]:.1f} kt, rumbo {r[3]:.0f}, sobre el suelo {r[2] - r[4]:.2f}", flush=True); lado += paso
finally:
    freno(1); pon(casa[0], casa[1], casa[2], casa[3]); s.recv(3); freno(1 if casa[7] else 0); s.recv(.5); z = s.vars(V)
    print("avisos:", avisos, "| devuelto a", round(math.hypot((z[0] - casa[0]) * MN, (z[1] - casa[1]) * ME), 2), "m, rumbo", round(z[3], 1), "freno", z[7]); s.close()
