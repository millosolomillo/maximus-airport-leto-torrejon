# Estudio de los niveles de detalle (30-12-2026)

De aquí salen las normas de `reference/estandar-lods.md`. Se repite cuando se quiera con `python reference/tools/3d/niveles.py .`

## Cómo se ha medido

- Los 312 modelos de `PackageSources/ModelLib`, sobre los `.gltf` exportados de la rama `msfs2024` (a073b14).
- **Tamaño del cambio**: el mayor entre el `minSize` escrito y el que imponen los vértices, con la tabla del SDK para calidad Alta.
- **Salto**: cuánto se separa la superficie de un nivel de la del siguiente (percentil 99), en píxeles de una pantalla de 1440 de alto en el momento del cambio.
- Es un cálculo. No se ha mirado cada cambio en el simulador, y no tiene en cuenta que un edificio tape lo que lleva dentro.

## Qué sale

- 271 modelos tienen dos niveles o más; los otros 41 son césped, suelo proyectado y luces, y no los necesitan.
- **La mitad de los 743 cambios de nivel salta menos de 1 píxel.** En 67 modelos hay alguno de más de 7.
- Se usan 107 combinaciones distintas de `minSize`, muchas en objetos parecidos. Con la tabla común, los edificios de cuatro niveles que ya hay se quedan en 1,3 píxeles de mediana en su peor cambio, y nueve de cada diez, por debajo de 4.
- En **11 modelos de la parcela de motores** el `minSize` escrito no se cumple: tienen demasiados vértices y el simulador cambia antes.
- Hay unos 35 modelos con algún nivel que conserva más del 85 % de los vértices del anterior: ese nivel casi no ahorra.
- **81 modelos llevan un último `minSize` mayor que 0** para que desaparezcan de lejos (vallas, bordillos, plantas). Según el SDK, ese valor se ignora y se siguen dibujando. Falta comprobarlo en el simulador.

| Zona | Modelos | Con algún salto de más de 7 píxeles | Los que más saltan |
|---|---|---|---|
| Carpas, generador, QRA, torres de luz, postes, ILS, TACAN, VOR | 24 | 0 | |
| 43 Grupo | 9 | 1 | árbol |
| SAER | 14 | 8 | hierba y matas, los tres helicópteros, árboles |
| QRA norte | 2 | 1 | equipo |
| Torre y su entorno | 4 | 4 | entorno, calle, torre, edificio |
| Hangares de motores | 59 | 3 | las dos escenas de interior, palés |
| Naves | 76 | 13 | proyector, bordillos, jardín, pasto |
| Ala 45 | 111 | 31 | armario, bordillos, armazón, pérgola |
| Aviones expuestos | 4 | 4 | el segundo cambio de los cuatro |
| PAR e INTA | 8 | 2 | caseta de ladrillo, torre |

La marquesina de la torre no pasa de 7.

## Por qué saltan

1. **Algo grande desaparece.** `LETO_QRA_Norte_Equipo` reúne todo el equipo de dos naves en un modelo de 51 m, y en los niveles lejanos faltan equipos enteros. En los bordillos y en el entorno de la torre pasa igual.
2. **El cambio llega demasiado pronto** para lo que se quita: armario, pérgola, contenedores y casetas del Ala 45, a 20 o 60 m.
3. **Falta un nivel intermedio** en aviones y helicópteros, entre el segundo y el tercero.
4. **Plantas**: cambian a unos 50 m y cada nivel se parece poco al anterior.

## Cuánto se dibuja desde cada sitio

Triángulos de nuestros modelos, sin plantas del juego, terreno ni aviones, mirando en todas direcciones:

| Desde | Miles de triángulos | Lo que más pesa |
|---|---|---|
| Hangar de pruebas 1 | 1.480 | bancos y escenas de motor |
| Carpas de los cazas | 1.350 | las propias carpas |
| Torre | 1.070 | pasto de las naves, parque y bancos de motores |
| SAER | 940 | hangar, helicópteros, pasto |
| Ala 45 | 700 | pasto, torres de luz |
| 43 Grupo | 640 | pasto, entorno |
| QRA norte | 600 | el propio QRA |
| Cabecera 22 | 370 | pasto, matas del SAER |

- **Las matas de pasto cuentan desde cualquier punto**: 2.730 puestos con un último nivel de 40 triángulos suman unos 100.000. Con dos planos cruzados, de dos caras simples cada uno, serían 8 en vez de 40.
- Se dibujan entre 5.000 y 6.000 piezas (un objeto por cada material), sin contar lo que agrupe el simulador.

## Otras cosas vistas de paso

- `revisar.py` da «todo bien» en 285 de los 312. Los otros 27 (motores, QRA norte y tres del 43 Grupo) tienen triángulos degenerados, y en seis casos un nivel no baja respecto al anterior.
- Los hangares del SAER, del 43 Grupo, del QRA norte y de motores llevan entre 210 y 280 millones de píxeles de textura; el QRA, 101.

## Por dónde empezar

Cuando toque trabajar en cada zona, cada arreglo en su rama `modif/`:

1. `LETO_QRA_Norte_Equipo`: separarlo por equipos.
2. Entorno, calle y torre: que el nivel lejano conserve lo que recorta la silueta.
3. Último nivel de las matas y del pasto, por lo que se repite.
4. Aviones y helicópteros: un nivel más.
5. Bordillos y mobiliario del Ala 45 y de las naves.
6. Triángulos degenerados y niveles que no bajan, en la siguiente exportación.
