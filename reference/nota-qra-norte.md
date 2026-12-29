# QRA norte y puestos de los dos QRA

29-12-2026. `LETO_QRA_Norte` (el hangar de hormigón de dos naves al final de la C7) y `LETO_QRA_Norte_Equipo` (lo que hay dentro y alrededor). Sus postes de luz son otro modelo.

## Integración

- `python reference/tools/qra_north.py --write`: el hangar, su equipo y dos grupos remolcados. Se puede repetir.
- `python reference/tools/qra_stands.py --write`: un puesto de combate por nave en los dos QRA (NE_PARKING 1 y 2, E_PARKING 1 y 2), unidos a la red del autor sin moverla. Se puede repetir.

## Medido, deducido e inventado

- Medido o publicado: planta y rumbo (ENAIRE), alto de 7 a 8 m (IGN), separación entre naves (líneas pintadas), pendiente del suelo en el simulador, que va dentro del modelo.
- Sacado de vídeos y fotos publicados, solo mirados: sección, fachada, muro interior, fondo, focos y equipos.
- Deducido: la boca de cada nave (unos 18-19 m) y el pilar central (unos 11-12 m).
- Inventado: el muro trasero del pilar, las fachadas de los anexos y el mástil de la cubierta. La nave norte se ha hecho igual que la sur, que es una suposición.

## Modelo

| Triángulos por nivel | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| `LETO_QRA_Norte` | 153566 | 25628 | 3767 | 520 | 252 |
| `LETO_QRA_Norte_Equipo` | 69543 | 24788 | 9902 | 936 | – |

## Estado

Compila. Visto en el simulador el 29-12-2026: la posición es buena. Después se rehicieron texturas, focos y cantos.

Sin comprobar: ese último acabado, los cuatro puestos, la colisión con un avión y los FPS. El punto de rodaje 23 del autor cae dentro del pilar central; no se ha movido.
