"""Lee y coloca la camara de MSFS 2024 por SimConnect. Con el simulador abierto y en vuelo.

python camara.py                      posicion de la camara y del avion, y altura del suelo
python camara.py LAT LON SUELO SEGUNDOS ESTE,NORTE,ALTO,ALTO_OBJETIVO[,ZOOM] ...
    mira a LAT LON desde ESTE y NORTE metros; una vista por argumento, SEGUNDOS cada una; al acabar devuelve la camara
python camara.py hora 21              pone la hora UTC del vuelo en curso
"""
import ctypes as C
import math
import re
import struct
import sys
import time

SDK = r"C:\MSFS 2024 SDK\SimConnect SDK"
sc = C.WinDLL(SDK + r"\lib\SimConnect.dll")
text = open(SDK + r"\include\SimConnect.h", encoding="utf-8", errors="replace").read()


def enum(name):
    body = re.search(r"SIMCONNECT_ENUM\s+" + name + r"\s*(?::\s*\w+)?\s*(?://[^\n]*)?\s*\{(.*?)\}\s*;", text, re.S).group(1)
    body = re.sub(r"//[^\n]*|/\*.*?\*/", "", body, flags=re.S)
    out, n = {}, 0
    for item in filter(None, (x.strip() for x in body.split(","))):
        k, _, v = item.partition("=")
        n = int(v, 0) if v.strip() else n
        out[k.strip()] = n
        n += 1
    return out


ID = {v: k.replace("SIMCONNECT_RECV_ID_", "") for k, v in enum("SIMCONNECT_RECV_ID").items()}
DT = enum("SIMCONNECT_DATATYPE")
EXC = {v: k for k, v in enum("SIMCONNECT_EXCEPTION").items()}


class Cam(C.Structure):
    _pack_ = 1
    _fields_ = [("pos", C.c_double * 3), ("pref", C.c_uint32), ("pobj", C.c_uint32), ("target", C.c_double * 3), ("pbh", C.c_float * 3),
                ("rref", C.c_uint32), ("robj", C.c_uint32), ("fov", C.c_double)]


class Sim:
    def __init__(self):
        self.h = C.c_void_p()
        r = sc.SimConnect_Open(C.byref(self.h), b"leto-camara", None, 0, None, 0)
        if r:
            sys.exit(f"no se pudo conectar con el simulador: {r & 0xffffffff:#x}")

    def recv(self, seconds, until=None):
        """Lista de (tipo, bytes) recibidos."""
        got, end = [], time.time() + seconds
        p, n = C.c_void_p(), C.c_uint32()
        while time.time() < end:
            if sc.SimConnect_GetNextDispatch(self.h, C.byref(p), C.byref(n)):
                time.sleep(.01)
                continue
            raw = C.string_at(p, n.value)
            kind = ID.get(struct.unpack_from("<I", raw, 8)[0], "?")
            if kind == "EXCEPTION":
                print("  aviso del simulador:", EXC.get(struct.unpack_from("<I", raw, 12)[0]))
            got.append((kind, raw))
            if kind == until:
                break
        return got

    def vars(self, names):
        d = int(time.time() * 1000) % 1000000 + 10
        for n, unit in names:
            sc.SimConnect_AddToDataDefinition(self.h, d, n.encode(), unit.encode(), DT["SIMCONNECT_DATATYPE_FLOAT64"], C.c_float(0), 0xffffffff)
        sc.SimConnect_RequestDataOnSimObject(self.h, d, d, 0, 1, 0, 0, 0, 0)
        for kind, raw in self.recv(3, "SIMOBJECT_DATA"):
            if kind == "SIMOBJECT_DATA":
                return struct.unpack_from(f"<{len(names)}d", raw, 40)

    def cabina(self):
        """Pasa a la vista de cabina: con la camara de dron puesta, CameraSet no hace nada."""
        if self.vars([("CAMERA STATE", "enum")])[0] != 2:
            sc.SimConnect_AddToDataDefinition(self.h, 5, b"CAMERA STATE", b"enum", DT["SIMCONNECT_DATATYPE_FLOAT64"], C.c_float(0), 0xffffffff)
            sc.SimConnect_SetDataOnSimObject(self.h, 5, 0, 0, 0, 8, C.byref(C.c_double(2)))
            self.recv(2)

    def acquire(self):
        self.cabina()
        sc.SimConnect_CameraAcquire(self.h, b"leto-camara")
        return self.recv(1, "CAMERA_STATUS")

    def get(self, ref):
        sc.SimConnect_CameraGet(self.h, ref)
        for kind, raw in self.recv(2, "CAMERA_DATA"):
            if kind == "CAMERA_DATA":
                return Cam.from_buffer_copy(raw, 12)

    def look(self, lat, lon, ground, e, n, up, target_up, zoom=1.0):
        m = 111040.0, 111320 * math.cos(math.radians(lat)) * 1.0022          # metros por grado en Torrejon
        c = Cam((lat + n / m[0], lon + e / m[1], ground + up), 2, 0, (lat, lon, ground + target_up), (0, 0, 0), 2, 0, .86 / zoom)
        sc.SimConnect_CameraSet(self.h, c, 1 | 4 | 8)

    def close(self):
        sc.SimConnect_Close(self.h)


def show(c):
    print("  pos", list(c.pos), "ref", c.pref, c.pobj, "| pbh", [round(x, 4) for x in c.pbh], "ref", c.rref, "| fov", c.fov, "| objetivo", list(c.target))


if __name__ == "__main__":
    s = Sim()
    if sys.argv[1:2] == ["hora"]:
        sc.SimConnect_MapClientEventToSimEvent(s.h, 1, b"ZULU_HOURS_SET")
        sc.SimConnect_TransmitClientEvent(s.h, 0, 1, int(sys.argv[2]), 1, 16)
        s.recv(1)
        print("hora UTC:", s.vars([("ZULU TIME", "hours")]))
        s.close()
        sys.exit()
    if len(sys.argv) > 1:
        lat, lon, ground, hold = map(float, sys.argv[1:5])
        s.acquire()
        for v in sys.argv[5:]:
            s.look(lat, lon, ground, *map(float, v.split(",")))
            s.recv(.5)
            show(s.get(2))
            s.recv(hold - .5)
        sc.SimConnect_CameraRelease(s.h, b"")
        s.recv(.3)
        s.close()
        sys.exit()
    print("avion lat, lon, alt m, suelo m, rumbo:", s.vars([("PLANE LATITUDE", "degrees"), ("PLANE LONGITUDE", "degrees"), ("PLANE ALTITUDE", "meters"),
                                                           ("GROUND ALTITUDE", "meters"), ("PLANE HEADING DEGREES TRUE", "degrees")]))
    print("adquirir:", [(k, r[12:].hex()) for k, r in s.acquire()])
    for ref, n in ((1, "SIMOBJECT"), (2, "WORLD")):
        c = s.get(ref)
        print(n)
        if c:
            show(c)
    sc.SimConnect_CameraRelease(s.h, b"")
    s.recv(.3)
    s.close()
