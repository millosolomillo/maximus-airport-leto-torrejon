"""FPS del simulador con lo que se este viendo ahora: solo mira, no mueve nada. Cuenta el evento Frame de SimConnect, sin los fotogramas generados.

python fps.py [SEGUNDOS 5]

Para comparar: mismo avion, misma hora y mismos puntos, antes y despues. Colocar la vista con camara.py desde otra ventana.
"""
import os, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camara

seg = float(sys.argv[1]) if len(sys.argv) > 1 else 5
s = camara.Sim()
camara.sc.SimConnect_SubscribeToSystemEvent(s.h, 77, b"Frame")
s.recv(1)
t = time.time()
r = sorted(x for x in (struct.unpack_from("<f", b, 24)[0] for k, b in s.recv(seg) if k.startswith("EVENT")) if 1 < x < 1000)
dt = time.time() - t
s.close()
print(f"{len(r) / dt:.1f} fotogramas/s; peor 5 %: {r[len(r) // 20]:.0f}" if r else "sin datos: hace falta estar en vuelo")
