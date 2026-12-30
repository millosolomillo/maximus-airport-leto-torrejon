"""Medidas y sitios de los ocho puestos de combustible. De aqui leen el modelo, los renders y el script de colocacion.
Ejes de reference/tools/runway.py: a = a lo largo de la pista, x = de traves (positivo hacia el noroeste). Metros.
[M] medido en la imagen aerea o en la foto, [D] deducido, [I] inventado."""
PASO = 4.1                                  # [M] separacion entre depositos
LARGO = {3: 14.0, 4: 18.0}                  # [M] recinto segun los depositos que hay por lado
FONDO = 9.0                                 # [M]
MURO, ALTO = .35, .5                        # [M] grueso y alto del murete (alto por la sombra, +-0,15)
BOMBA0, FILTRO = 2.8, 2.0                   # [M] primera bomba desde el canto, y del eje de la bomba al del filtro
FILAS = (2.0, -1.9)                         # [M] las dos filas, desde el centro del recinto. Con 3 depositos, la segunda es un deposito tumbado y tubos: [M] en 2, [D] en 3
LOSA = (18.5, 9.0, 1.4)                     # [M] losa vacia y sus esquinas cortadas
TAPA_D, TAPA_H = 1.65, .55                  # [M] diametro y alto (por la sombra)
POSTE_H, POSTE_D = 4.1, .11                 # [M] alto por la foto y por la sombra; [D] diametro
CUELLO_H, CUELLO_V = 3.05, .6               # [M] alto y vuelo del tubo en cuello de cisne
XC = -246.5                                 # [M] eje de todos los recintos

RECINTO = {1: (4, -1471.0), 2: (3, -1237.0), 3: (3, -970.2), 8: (4, 66.0)}        # puesto: depositos por lado, a del centro
VACIA = {4: -698.8, 5: -470.8, 6: -285.2, 7: -112.0}
B, G = "Tapa_Blanca", "Tapa_Gris"
TAPAS = {                                   # puesto: (lado de la pista, lado de la plataforma): a y color. G = sin pintar
    1: ([(-1477.5, G), (-1473.4, G), (-1469.3, G), (-1464.7, G)], [(-1477.1, G), (-1472.6, G), (-1468.7, G), (-1464.4, G)]),
    2: ([(-1241.7, B), (-1237.5, B), (-1233.3, B)], [(-1241, B), (-1237, B), (-1233, B)]),
    3: ([(-974.7, G), (-970.5, G), (-966.4, G)], [(-974.4, G), (-970.3, G), (-966.3, B)]),
    4: ([(-705.5, G), (-701.4, G), (-697.5, G), (-692.7, G)], [(-705.6, G), (-701.8, G), (-697.5, G), (-693.2, G)]),
    5: ([(-477.6, G), (-473.4, G), (-468.9, G), (-465.3, G)], [(-477.3, G), (-473.4, G), (-469.4, B), (-465.2, B)]),
    6: ([(-291.6, G), (-287.7, G), (-283.4, G), (-279.4, G)], [(-291.5, B), (-287.6, B), (-283.6, B), (-279.3, B)]),
    7: ([(-119.3, G), (-115.0, G), (-110.8, G), (-106.5, G)], [(-119, G), (-115, G), (-110.5, B), (-106.5, B)]),
    8: ([], [(59.4, B), (63.4, B)])}
TAPA_X = (-223.1, -270.1)
POSTE_X = (-226.8, -266.5)                  # [M] en 1 y 2; [D] en 3 y 8
POSTES = (1, 2, 3, 8)
CUELLOS = {2: (-1242.0, -1237.7, -1233.4)}  # [M] lado de la plataforma por la foto; [D] lado de la pista por la imagen aerea
CUELLO_X = (-241.4, -251.6)
CASETA = {1: -1451.7, 2: -1220.0, 3: -953.1, 4: -680.2, 5: -452.0, 6: -266.1, 7: -93.4, 8: 85.0}     # ya colocadas: solo para situarse


def sitios():
    """(modelo, puesto, a, x, giro en grados) de todo lo que se coloca."""
    for p, (n, a) in RECINTO.items(): yield f"Equipos_{n}", p, a, XC, 0
    for p, a in VACIA.items(): yield "Losa", p, a, XC, 0
    for p, lados in TAPAS.items():
        for lado, xt, xp in zip(lados, TAPA_X, POSTE_X):
            for a, color in lado:
                yield color, p, a, xt, 0
                if p in POSTES: yield "Poste", p, a + .5, xp, 0
    for p, L in CUELLOS.items():
        for a in L:
            for x, giro in zip(CUELLO_X, (180, 0)): yield "Cuello", p, a, x, giro
