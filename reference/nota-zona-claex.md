# Zona al este del hangar del CLAEX

30-12-2026. Primera tanda: sede del CLAEX, C-101 en su pedestal, edificios junto a la plataforma, calles, aparcamiento, marquesinas y las dos carpas de la PE7. **Exportado, revisado en Blender y compilado sin errores en una copia aparte. Vista en el simulador; las correcciones, compiladas y sin ver.**

## Que se entrega
- `PackageSources/ModelLib/LETO_CLAEX_Sede`, `_Linea`, `_Roja`, `_Roja_Chica`, `_Bajo`, `_Garaje`, `_Cuarto`, `_Modulo`, `_Garita` y `LETO_Avion_C101`, con sus texturas
- `blender/leto_claex_zona.blend` y `blender/leto_avion_c101.blend`
- `reference/tools/zona_claex.py`: 201 suelos (`groupIndex` 33100 a 33300; tramo reservado, 33100 a 33399) y 250 objetos, 2 de ellos las carpas. Va despues de `hangar_claex_entorno.py`

Se usan sin tocarlos `LETO_Marquesina` (torre) y `LETO_Caseta_Caza_2` (carpas de los cazas).

## Datos y de donde salen
- **Medido** en la ortofoto de 2009 y en imagen reciente, que solo se miran: plantas, calles, aparcamiento, marquesinas, cubierta de la sede y sitio y rumbo del C-101 (1 m; rumbo, 3 grados).
- **Deducido**: alturas, por el desplazamiento entre las dos imagenes y las sombras (1 m); la sede, 11 m. Plazas de 2,5 m. Alto del pedestal (3,6 m), 10 grados de morro arriba y 12 de alabeo del C-101, por la foto.
- **Visto en foto** de prensa: entrada de la sede (piedra, bandas de vidrio, marquesina, columnas y rotulos) y costado derecho del C-101 XE.25-04 «54-99».
- **Publicado**: largo y envergadura del C-101.
- **Inventado**: las fachadas de la sede sin foto y todas las de los demas edificios, sobrias; el costado izquierdo y la parte de arriba del C-101 y su cabina; parches y rodadas; las dos luces de la entrada.
- Los tres objetos de la explanada de exposicion no se distinguen: se ha hecho el suelo, no los objetos.

## Triangulos por nivel
| Modelo | Niveles | `minSize` |
|---|---|---|
| `LETO_CLAEX_Sede` | 6510 / 1689 / 548 / 358 | 60/25/8/0 |
| `LETO_CLAEX_Linea` | 1712 / 176 / 114 / 38 | 60/25/8/0 |
| `LETO_CLAEX_Roja` | 1288 / 112 / 100 / 34 | 60/25/8/0 |
| `LETO_CLAEX_Bajo` | 1388 / 104 / 22 / 10 | 60/25/8/0 |
| `LETO_CLAEX_Roja_Chica` | 208 / 28 / 10 | 40/8/0 |
| `LETO_CLAEX_Garaje` | 96 / 24 / 10 | 40/10/0 |
| `LETO_CLAEX_Cuarto` | 108 / 24 / 10 | 36/6/0 |
| `LETO_CLAEX_Modulo` | 308 / 32 / 22 | 40/10/0 |
| `LETO_CLAEX_Garita` | 400 / 52 / 30 | 36/10/0 |
| `LETO_Avion_C101` | 5042 / 1162 / 378 / 216 | 40/15/4/0 |

## Por decidir con el autor del aeropuerto
- **Carpas**: cada una queda encima de una linea amarilla pintada en la PE7. La linea no se toca. Visto bueno dado el 30-12-2026: el script las pone siempre; `--sin-carpas` las quita.
- **Zona sin edificios del simulador** (`reference/no_trees.json`): hay que ampliarla hacia el este, o los edificios automaticos atravesaran los nuevos.

## Falta
- Ver en el simulador: apoyo en el terreno (sobre todo la sede, de 80 m, y las patas de las carpas), tono de las calles, saltos de nivel, luces de la entrada, brillo de los vidrios y FPS antes y despues. El terreno de esta zona no esta medido en el simulador.
- `LETO_CLAEX_Sede` salta 5,5 px en su ultimo cambio, a 1,8 km, porque desaparece la marquesina de la entrada.
- Segunda tanda: naves rojas gemelas, nave blanca, grupo turquesa, casas naranjas y casa roja. Tercera: pinos, vallas y coches.

## Visto en el simulador el 30-12-2026
Bien: sitio y tamano de todo, apoyo de las carpas, puertas crema y focos del hangar, C-101, tono de los edificios, y ningun edificio automatico atravesando los nuevos. FPS con la zona a la vista: 53 a 59 (peor 5 %: 44 a 50); no hay medida de antes en los mismos puntos.

Terreno medido, 90 puntos: sede, de 602,10 (suroeste) a 602,78 m, con 602,59 en el centro; pie del C-101, 603,31 m, con 16 cm de cuesta en el circulo.

Corregido despues; compilado sin errores el 30-12-2026, sin ver todavia:
1. Las rodadas del asfalto cruzan las calles: girar la textura segun cada calle.
2. Entrada de la sede: el escalon queda a unos 50 cm del suelo; bajar plataforma, puertas y columnas 0,4 m.
3. Cristales de la sede: reflejo con ondas y una hoja mas oscura que se repite en cada modulo.
4. Circulo de grava del C-101: el terreno tapa un trozo por el este; subirlo.
5. Bordillo este del aparcamiento, en escalones: inclinar cada pieza segun el terreno medido.
6. Quitar el bordillo entre la calle norte y la explanada de la sede: separa dos firmes.
7. Remate de la calle al noreste del hangar: se nota un rectangulo de hormigon semitransparente sobre la hierba.
8. Luces de la entrada de la sede: flojas; de 500 a unas 2500.

Del autor: arboles del simulador sueltos en el campo de delante de la sede y al este del aparcamiento (`no_trees.json`).

Pedido ademas:
- **C-101**: cupula nueva, un solo arco, con arco delantero inclinado, montante ancho y antirreflejos en el morro, sobre la foto de prensa. La cabina va tapada, sin asientos.
- **Luz de noche en la sede**, tenue: vestibulo, escalera y tres salas enteras encendidas (`LETO_CLAEX_Ventana_LED`, brillo 110), dos luces en la entrada (2000) y seis focos de pared (2500). Que salas y donde van los focos es inventado.
- **Coches**: 16 del juego base (`claex_coches.py`, modulo `leto-claex-coches.wasm`), de dia y con el avion a menos de 2,5 km. De noche se retiran. Los sitios son inventados.

Para comparar los FPS, sin coches y con la primera version: 55,8 / 58,9 / 53,0 / 53,8 en las camaras (s, t, z) (-1040, 560, 16), (-1150, 545, 28), (-1240, 522, 2,5) y (-1284, 500, 3).
Sin comprobar: que los bordillos se inclinen bien con `snapToNormal`, la union entre trozos de calle y que los coches no toquen los postes de las marquesinas.
