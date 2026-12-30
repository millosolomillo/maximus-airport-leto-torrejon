# Niveles de detalle comunes (LOD) — LETO

Los mismos niveles para todos, para que la base cambie de detalle igual en todas las zonas y nadie tenga que decidirlo cada vez.
Salen de medir los 312 modelos del escenario y de la documentación del SDK de MSFS 2024. Los números del estudio están en `reference/estudio-lods.md`.

## Cómo elige el nivel el simulador

- **`minSize` es un tamaño en pantalla, no una distancia**: lo que ocupa la esfera que envuelve el objeto, en tanto por ciento del alto de la pantalla.
- **También cuentan los vértices.** En calidad Alta, cada nivel necesita como mínimo este tamaño, y **manda el mayor de los dos**:

| Vértices del nivel | 2.500 | 5.000 | 30.000 | 60.000 | 150.000 | 250.000 |
|---|---|---|---|---|---|---|
| Tamaño mínimo | 1 % | 2 % | 12 % | 24 % | 60 % | 100 % |

- Regla rápida: **un 1 % por cada 2.500 vértices**. Escribir un `minSize` más bajo no sirve de nada si al nivel le sobran vértices.
- Son vértices exportados, no triángulos: cada canto vivo y cada corte de la textura los repite.
- El penúltimo nivel lleva 1 o más. El último lo fuerza el SDK a 0,1 %, así que se escribe `0`: **un valor más alto no hace desaparecer el objeto** (según la documentación; sin comprobar en el simulador).
- Siete niveles como máximo.
- Distancia del cambio, en metros: `120 × esfera / minSize`. Una nave de 70 m con `minSize` 45 cambia a unos 190 m.

## Tabla común

La esfera es la diagonal del objeto. Los vértices son el máximo de cada nivel; si se puede con menos, mejor.

| Clase | Ejemplos | Niveles | `minSize` | Vértices por nivel, como mucho |
|---|---|---|---|---|
| **Edificio principal**: abierto o visto de cerca | QRA, hangares del SAER y del 43 Grupo | 5 | 150 / 45 / 14 / 3 / 0 | 230.000 / 110.000 / 35.000 / 7.000 / 1.000 |
| **Edificio cerrado** | oficinas, naves, torre | 4 | 60 / 25 / 8 / 0 | 50.000 / 20.000 / 6.000 / 600 |
| **Estructura repetida**, de 15 a 35 m | carpas, torres de luz | 4 | 50 / 20 / 5 / 0 | 50.000 / 10.000 / 2.000 / 150 |
| **Equipo o vehículo**, de 2 a 10 m | generador, casetas, climatizadores | 4 | 40 / 14 / 3 / 0 | 50.000 si es único y 15.000 si se repite / 12.000 / 4.000 / 300 |
| **Aeronave expuesta** | aviones y helicópteros propios | 5 | 90 / 40 / 15 / 4 / 0 | 75.000 / 35.000 / 15.000 / 5.000 / 1.000 |
| **Mobiliario**, menos de 10 m | farolas, señales, bancos | 3 | 20 / 6 / 0 | 3.000 / 1.000 / 100 |
| **Planta propia** | hierba y matas | 3 | 20 / 6 / 0 | 800 / 250 / 25 |
| **Largo y bajo** | vallas, bordillos, tuberías | 3 | según la regla de abajo | 20.000 / 5.000 / 1.000 |
| **Suelo proyectado y luces aparte** | césped, bordes, `_Luces` | 1 | 0 | los justos |

La fila de aeronaves es una propuesta sin probar: con cuatro niveles, siete de las ocho que hay dan un salto visible en el segundo cambio.

## Qué se puede quitar en cada cambio

**Lo que cambia no debe pasar de 2 píxeles** en una pantalla de 1440. En centímetros: `14 × esfera / minSize`, con la esfera en metros.

| Objeto | Se quita lo que mida menos de |
|---|---|
| Edificio de 70 m, `150 / 45 / 14 / 3` | 6 cm / 22 cm / 70 cm / 3,3 m |
| Edificio de 40 m, `60 / 25 / 8` | 9 cm / 22 cm / 70 cm |
| Carpa de 28 m, `50 / 20 / 5` | 8 cm / 20 cm / 78 cm |
| Equipo de 4 m, `40 / 14 / 3` | 1,4 cm / 4 cm / 19 cm |
| Farola o banco de 4 m, `20 / 6` | 3 cm / 9 cm |

- **De 0 a 1**: fuera tornillos, bisagras, manillas y segundos biseles. Los tubos bajan de lados.
- **De 1 a 2**: fuera biseles, cables y piezas pequeñas. El interior se queda en paredes, suelo y lo grande.
- **De 2 a 3**: volúmenes, huecos y lo que recorta el cielo. Lo pequeño pasa a la textura.
- **Último**: silueta y color, unos 150 triángulos si se puede, un material y sin transparencias.

## Reglas

- **Cada nivel, la mitad de vértices que el anterior o menos.** Lo normal es quedarse en un 30 o 40 %. Un nivel que casi no baja sobra.
- **Lo grande no desaparece nunca.** Un equipo entero, un mástil o un bordillo que falta en el nivel siguiente se ve desaparecer: se simplifica, no se quita.
- **Si los vértices obligan a cambiar antes de lo que permite la regla de los 2 píxeles**, se mete un nivel intermedio o se aligera ese nivel. No se arregla bajando el `minSize`.
- **Un modelo, una cosa.** Varios equipos sueltos repartidos en 50 m en un mismo modelo comparten una esfera enorme y se dibujan todos con detalle a la vez.
- **Lo largo se parte** en trozos de 150 m como mucho. Su esfera es grande, pero su detalle es pequeño: el `minSize` sale de la fórmula, no del tamaño.
- **Lo que se repite mucho** se mira por el último nivel, que es el que se dibuja casi siempre: 40 triángulos en 2.700 matas son 108.000.
- Las luces y la colisión van en todos los niveles; `exportar.py` ya lo hace así.
- El `minSize` escrito es el que se cumple de verdad. Si los vértices piden más, se escribe ese.
- Se ajusta con el simulador en calidad **Alta**, que es la neutra.

## Comprobarlo

```
python reference/tools/3d/niveles.py . LETO_<Objeto>
python reference/tools/3d/niveles.py .
```

La primera da el informe de un modelo: vértices, tamaño que manda, distancia y píxeles de cada salto. La segunda repasa todos en menos de un minuto.
- Hasta 2 píxeles, bien. Hasta 7 se admite: el QRA, que está aprobado, tiene uno de 6. Más de 7 se corrige.
- Una pieza metida en un edificio puede salir peor de lo que se ve, porque de lejos la tapan las paredes. Se anota y se mira en el simulador.
- Es un cálculo. Al final se comprueba alejándose con la cámara.

Salirse de la tabla es posible si hay un motivo; se apunta en la nota del objeto. Lo que ya está hecho se ajusta cuando toque trabajar en ello, en su rama `modif/`.

Documentación: [LOD Selection System](https://docs.flightsimulator.com/msfs2024/retail/models-and-textures/modeling/lods/lod-selection-system/), [LOD Technical Information](https://docs.flightsimulator.com/msfs2024/retail/models-and-textures/modeling/lods/lod-technical-information/) y [Scenery LODs](https://docs.flightsimulator.com/msfs2024/retail/models-and-textures/modeling/landscape/scenery-lods/).
