# Entrega: zona del Ala 45, al suroeste de la torre

29-12-2026. 111 modelos (`LETO_Ala45_*`) y 235 objetos colocados: ocho hangares, naves, oficinas, la terminal, el monolito, marquesinas, paneles, vallas, tubería, farolas y bordillos. Aparte, 1705 dibujos de suelo, 240 árboles y las matas del juego, y 98 coches del juego, solo de día.

**Compila sin errores y está visto en el simulador, de día y de noche**, montado con las ramas de Marco (hasta `56e50d3`) y de Diego. Sin comprobar con los cambios posteriores de Marco, más allá de que los scripts funcionan sobre su `LETO.xml` y `validate.py` da 0 errores.

La zona es la que hay entre la plataforma y la carretera sur, unos 910 x 290 m. **No está confirmado que todos los edificios sean del Ala 45**; los números son solo para distinguirlos.

## Cómo integrarlo

**Ya integrado en `msfs2024`**: `python reference/tools/objetos_3d.py --write` lo vuelve a colocar todo. Lo que sigue queda como referencia.  Hacen falta el grupo `modelLib` de `PackageDefinitions` (uno solo) y el grupo `modules`, que trae `3d-modeling`, para los coches. Después:

```
python reference/tools/ala45.py --write
python reference/tools/ala45_suelo.py --write
python reference/tools/ala45_verde.py --write
python reference/tools/validate.py
```

Necesita la parcela del museo (`nota-naves.md`), que está en esta misma rama: usa sus texturas y los modelos `LETO_Naves_Trastero`, `_Poste_Red`, `_Pasto` y `_Boj`. También usa texturas del VOR (vallas) y de las torres de luz.

Para `reference/README.md`:

| Script | Qué hace |
|---|---|
| `tools/ala45.py` | Coloca los edificios y objetos de la zona del Ala 45 (`--write`; se puede repetir). |
| `tools/ala45_suelo.py` | Pinta su suelo a partir de `ala45_suelo.txt` (`--write`; se puede repetir). |
| `tools/ala45_verde.py` | Pone césped, árboles y matas a partir de `ala45_verde.txt` (`--write`; se puede repetir). |
| `tools/ala45_coches.py` | Compila `PackageSources/Modules/leto-ala45-coches.wasm`: coches de día, ninguno de noche. No toca `LETO.xml`. |
| `tools/ala45_marco.py` | Cambia nueve piezas del autor. Aplicado. |

## Para Marco: nueve piezas suyas que cambian

Las pidió el modelador de esta zona al verla en el simulador. **Están aplicadas en `LETO.xml`** desde la integración en `msfs2024`; falta que el autor las mire. Las pone `python reference/tools/ala45_marco.py --write`, después de los otros. En la versión de prueba sí estaban puestas.

1. Salida oeste a la plataforma: había hormigón claro en medio del asfalto. Pasa a asfalto, del ancho de la calle.
2. Salida entre los edificios 15 y 16: mismo asfalto que la calle que llega.
3. Salida entre el 16 y el hangar 17: se corta donde empieza la explanada y toma su tono.
4. Paso entre los hangares 17 y 18: el gris, menos marcado.
5. El mismo paso: la banda clara, menos marcada.
6. El mismo paso: rectángulo limpio hasta la explanada.
7. Calle 202: 1,4 m al oeste, donde está en la vista aérea.
8. Su STOP, con ella.
9. «Ground - Ala 45 building»: el terreno bajo la terminal quedaba 1,5 m alto y corto por el sur. Con las alturas nuevas, medido en el simulador, sale entre 599,45 y 600,06 m, a ras de lo que hay alrededor.

**Sin la número 9, la terminal queda medio enterrada en el bulto**: bordillos, plantas y edificio están medidos con ella puesta. Si se vuelve a ejecutar `ala45_ground.py`, hay que repetir `ala45_marco.py`.

`cleared` cubre la fila de hangares y la zona `Ala 45`. Si salen edificios o árboles de MSFS en la parte de atrás, este rectángulo la cubre entera: 40.480940,-3.450195 ; 40.487111,-3.442613 ; 40.488406,-3.444417 ; 40.482235,-3.451999.

## Medido, deducido e inventado

**Medido**
- Plantas: OpenStreetMap y ortofoto de 2009, ±1 m; lo posterior, vista aérea reciente, ±2 m. Alturas: láser del IGN, ±1 m.
- Terreno: medido en el simulador. Calles, aparcamientos y aceras: vista aérea, ±1 m.
- Sitio de los árboles: láser del IGN. Vallas, tubería, postes y farolas: vista aérea, por su sombra.

**Deducido**
- Fachadas a la plataforma de los hangares 1, 2, 6 a 8 y 17 a 19, y de las naves 3 y 5: de vídeos y fotos de prensa, solo mirados, por perspectiva (±0,7 m en los hangares).
- Altura de farolas y vallas, especie de los árboles y qué árboles siguen en pie.
- Que la entrada de la terminal está donde llegan sus accesos de hormigón. El edificio 12 tiene un trozo claro y un camino estrecho, que se han hecho de hormigón.

**Inventado**
- Todas las fachadas sin foto, incluida la terminal: no se ha encontrado ninguna publicada. Interiores que se ven por las ventanas: decorado, no reflejan nada real.
- Puertas, número de hojas de los portones, bajantes, aparatos de aire y bocas de incendio.
- El monolito: forma, piedra y texto. La escarapela está dibujada desde cero.
- Contenedores, material, armazones, barreras, bancos, mesas, cubos y señales. En la foto de 2009 hay un bulto rojizo donde está el contenedor granate.
- Los tres climatizadores junto al hangar 2, jardineras, juntas y desgaste del suelo, y modelo y color de los coches.
- **La nave 3 es simétrica a propósito**: en la foto, la puerta clara está a un lado; se centró porque lo pidió el modelador. Igual los hastiales del 6, 7 y 8.

**Existe y no se ha puesto a propósito:** una máquina con cuatro bultos y dos postes en el césped de detrás de la terminal, y una cubierta blanca en su aparcamiento.

## Luces

Focos de los hangares, torretas, farolas, apliques, terminal y monolito se encienden solos de noche. Alumbran de verdad las torretas, las farolas, el acceso trasero de la terminal, los focos del monolito, los brazos y la puerta de la nave 3 y la puerta de la nave 5; el resto solo brilla. Las balizas rojas de los castilletes del hangar 1 lucen.

## Plantas

Todos los árboles son del juego, llamados por su nombre: 240. Además, 381 matas de hierba, 113 bojes y 25 artemisas. En el césped que da a la plataforma no hay matas sueltas, por decisión del modelador.

## FPS

Antes de la última tanda de cambios, con las dos parcelas puestas: de 55 a 58 a ras de suelo y 65 desde el aire. Con la versión final y un A330 complejo: de 40 a 44 rodando y 46 desde el aire; mirando al lado contrario, 42, así que no parece que limite la zona. Las dos medidas no son comparables.

## Modelos

El nombre lleva delante `LETO_Ala45_`. Lo colocado suma 169.073 triángulos en el nivel más alto, sin contar lo reutilizado de la parcela del museo.

| Modelo | Veces | Triángulos por nivel | `minSize` |
|---|---|---|---|
| `Acopio_1` | 1 | 568 / 184 / 120 / 88 | 40 / 16 / 5 / 0 |
| `Acopio_2` | 3 | 834 / 350 / 122 / 106 | 40 / 16 / 5 / 0 |
| `Acopio_3` | 4 | 1364 / 468 / 180 / 140 | 40 / 16 / 5 / 0 |
| `Acopio_4` | 6 | 662 / 246 / 78 / 70 | 40 / 16 / 5 / 0 |
| `Armario` | 5 | 140 / 56 / 36 | 20 / 8 / 2 |
| `Armazon` | 1 | 224 / 168 / 104 / 88 | 40 / 16 / 5 / 0 |
| `Banco` | 3 | 114 / 66 / 62 | 20 / 8 / 2 |
| `Barreras` | 2 | 214 / 118 / 70 | 35 / 12 / 0 |
| `Cancela` | 1 | 178 / 138 / 34 | 35 / 14 / 0 |
| `Cancela_2` | 1 | 92 / 72 / 32 | 25 / 10 / 0 |
| `Caseta` | 2 | 858 / 492 / 130 / 102 | 40 / 16 / 5 / 0 |
| `Caseta_Azul` | 1 | 824 / 520 / 174 / 150 | 50 / 20 / 6 / 0 |
| `Caseta_Azul_2` | 1 | 208 / 184 / 134 / 118 | 50 / 20 / 6 / 0 |
| `Cerca` | 1 | 232 / 144 / 14 | 45 / 18 / 0 |
| `Clima_6` | 1 | 564 / 240 / 112 / 40 | 50 / 20 / 6 / 0 |
| `Contenedor_Azul` | 1 | 156 / 110 / 22 | 40 / 16 / 0 |
| `Contenedor_Blanco` | 4 | 156 / 110 / 22 | 40 / 16 / 0 |
| `Contenedor_Celeste` | 1 | 156 / 110 / 22 | 40 / 16 / 0 |
| `Contenedor_Granate` | 2 | 156 / 110 / 22 | 40 / 16 / 0 |
| `Cuarto` | 1 | 2130 / 1448 / 636 / 364 | 60 / 25 / 8 / 0 |
| `Cuarto_19` | 1 | 2216 / 1141 / 438 / 342 | 50 / 20 / 6 / 0 |
| `Cuba` | 2 | 212 / 52 / 36 | 35 / 14 / 5 |
| `Cubos` | 2 | 546 / 130 / 98 / 20 | 40 / 16 / 5 / 0 |
| `Edificio_10` | 2 | 2084 / 1242 / 230 / 154 | 60 / 25 / 8 / 0 |
| `Edificio_11` | 1 | 2680 / 1570 / 378 / 256 | 60 / 25 / 8 / 0 |
| `Edificio_13` | 1 | 7852 / 4098 / 1292 / 872 | 80 / 35 / 12 / 0 |
| `Edificio_15` | 1 | 4132 / 2004 / 480 / 382 | 70 / 30 / 10 / 0 |
| `Edificio_16` | 1 | 7128 / 3910 / 1238 / 920 | 80 / 35 / 12 / 0 |
| `Edificio_20` | 1 | 1620 / 984 / 370 / 260 | 60 / 25 / 8 / 0 |
| `Edificio_21` | 1 | 1108 / 610 / 154 / 128 | 60 / 25 / 8 / 0 |
| `Edificio_22` | 1 | 2192 / 1466 / 540 / 424 | 70 / 30 / 10 / 0 |
| `Edificio_23` | 1 | 1344 / 798 / 178 / 132 | 60 / 25 / 8 / 0 |
| `Edificio_3` | 1 | 3566 / 1820 / 380 / 274 | 70 / 30 / 10 / 0 |
| `Edificio_4` | 1 | 1142 / 606 / 122 / 90 | 60 / 25 / 8 / 0 |
| `Edificio_5` | 1 | 3694 / 1960 / 402 / 280 | 70 / 30 / 10 / 0 |
| `Edificio_9` | 1 | 1368 / 754 / 172 / 144 | 60 / 25 / 8 / 0 |
| `Equipos_2` | 1 | 554 / 266 / 62 / 40 | 40 / 16 / 5 / 0 |
| `Farola` | 62 | 208 / 106 / 48 / 36 | 35 / 14 / 5 / 1 |
| `Hangar_1` | 1 | 7998 / 5006 / 1426 / 634 | 90 / 40 / 14 / 0 |
| `Hangar_17` | 1 | 3282 / 1724 / 418 / 246 | 90 / 40 / 14 / 0 |
| `Hangar_18` | 1 | 3264 / 1802 / 410 / 262 | 90 / 40 / 14 / 0 |
| `Hangar_19` | 1 | 3232 / 1764 / 346 / 230 | 90 / 40 / 14 / 0 |
| `Hangar_2` | 1 | 3774 / 2034 / 424 / 276 | 90 / 40 / 14 / 0 |
| `Hangar_6` | 1 | 3576 / 1900 / 452 / 268 | 90 / 40 / 14 / 0 |
| `Hangar_7` | 2 | 3572 / 1896 / 448 / 264 | 90 / 40 / 14 / 0 |
| `Jardinera` | 9 | 28 / 20 | 30 / 0 |
| `Jaula` | 1 | 386 / 218 / 72 | 25 / 10 / 2 |
| `Marquesinas_A` | 1 | 1324 / 1108 / 504 / 144 | 60 / 25 / 8 / 0 |
| `Marquesinas_B` | 1 | 3282 / 2742 / 1236 / 336 | 60 / 25 / 8 / 0 |
| `Marquesinas_C` | 1 | 906 / 762 / 356 / 116 | 60 / 25 / 8 / 0 |
| `Marquesinas_D` | 1 | 446 / 374 / 172 / 52 | 60 / 25 / 8 / 0 |
| `Mesa` | 10 | 162 / 126 / 46 | 25 / 10 / 4 |
| `Monolito` | 1 | 1305 / 701 / 164 / 132 | 45 / 20 / 6 / 0 |
| `Paneles` | 1 | 2896 / 2064 / 560 / 144 | 60 / 25 / 8 / 0 |
| `Pergola` | 1 | 632 / 358 / 172 / 152 | 50 / 22 / 8 / 0 |
| `Senal_Stop` | 15 | 102 / 34 / 28 | 20 / 8 / 2 |
| `Torreta` | 2 | 2656 / 1584 / 422 / 30 | 35 / 14 / 5 / 0 |
| `Bordillo_1` a `_11` | 1 cada uno | 13954 / 11396 / 7134 en total | 120 / 60 / 25 |
| `Cable_1` a `_6` | 1 cada uno | 2952 / 1748 / 852 en total | 12 / 6 / 3 |
| `Cesped_1` a `_10` | 1 cada uno | 1997 en total | 0 |
| `Murete_1` a `_2` | 1 cada uno | 830 / 702 / 488 / 428 en total | 30 / 10 / 4 / 0 |
| `Tuberia_1` a `_8` | 1 cada uno | 12308 / 8566 / 5966 / 4098 en total | 50 / 20 / 8 / 0 |
| `Valla_1` a `_17` | 1 cada uno | 6308 / 5512 / 2464 en total | 45 / 18 / 4 |

## Qué falta

- Verlo con los últimos cambios de Marco puestos.
- Mirar de cerca en el simulador las puertas y los climatizadores del patio entre los hangares 1 y 2.
- El visto bueno de Marco a sus nueve piezas.
- La puerta doble trasera del edificio 16 da a la hierba, sin acera.
