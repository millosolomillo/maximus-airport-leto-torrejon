# Hangar del CLAEX (`LETO_CLAEX`)

30-12-2026. El hangar grande de la plataforma PE7: 182,88 x 47 m, cerrado, con sus 36 hojas de puerta, las cinco pantallas de hormigón de cada extremo y los anejos de ladrillo. **Exportado, revisado en Blender, compilado sin errores en una copia aparte y visto en el simulador el 30-12-2026, de día y de noche. Las correcciones de esa visita se han visto en una segunda. Sin colocar en el `LETO.xml` del proyecto.**

Es el hangar que Eduardo Torroja proyectó para el INTA en 1942. Las oficinas del CLAEX son otro edificio.

## Fuentes

- Planos y fotos del archivo Torroja, en CEHOPU (expediente ETM-275): solo mirados.
- Vista aérea reciente y OpenStreetMap para el sitio; ENAIRE para el borde de la PE7; terreno del IGN (CC BY 4.0).
- Fotos de prensa de 2016 en adelante, del interior: solo miradas.

## De dónde sale cada dato

**Medido en los planos**: largo 182,88 m, fondo 47,00 m, hueco de puerta de 9 m y cumbrera a 11,30 m de las puertas.

**Medido en el simulador**: el terreno en 174 puntos. Al pie de las puertas va de 601,43 a 601,71 m y sube a 602,5 m en el muro de atrás. El origen queda a 601,67 m.

**Deducido**
- Alero a 9,6 m (± 0,3) y cumbrera a 18,3 m (± 0,6): la vista aérea no confirma esta última.
- Sitio y giro: ajuste sobre la vista aérea, error medio de 0,7 m y máximo de 1,3 m. La línea de puertas queda a 0,6 m del borde de la PE7 según ENAIRE.
- Anejos: 6,3 m a los lados y 6 m detrás (± 1), 4,4 m de alto (± 0,7).
- Entrantes y salientes del muro, pantallas de los extremos, 36 hojas y cristalera de dos filas: contados y medidos sobre fotos.
- Media cubierta algo más nueva y tres zonas más oscuras: se ven en la vista aérea.
- Puertas en color crema, de chapa de nervio vertical fino (42 nervios por hoja), sin tiradores a la vista: así salen en fotos de 2026 hechas en la plataforma, que solo se miran. Corregidas el 30-12-2026; antes eran grises. Vistas en el simulador el 30-12-2026: bien.

**Inventado**: ventanas y puertas de los anejos y del muro trasero, los cuatro focos del alero, la acera de 0,8 m, el tipo y el alto de la valla, tono exacto de ladrillo y hormigón.

## Niveles y texturas

| Nivel | Triángulos | Vértices | `minSize` | Cambia a |
|---|---|---|---|---|
| 0 | 12.248 | 24.185 | 60 | 423 m |
| 1 | 2.176 | 3.881 | 25 | 1.015 m |
| 2 | 1.080 | 2.027 | 8 | 3.172 m |
| 3 | 180 | 356 | 0 | |

Clase «edificio cerrado». El salto mayor es de 1,2 píxeles. Texturas: 68 millones de píxeles. Colisión: la nave, los anejos y las pantallas.

- `revisar.py` y `niveles.py`: todo bien. `rayos.py`: ninguna cara del revés en los cuatro niveles.
- `hangar_claex.py`, probado sobre una copia de `LETO.xml`: añade un objeto, se puede repetir y `validate.py` da 0 errores.

## Alrededores

Los escribe `hangar_claex_entorno.py`: 22 suelos (`groupIndex` 33000 a 33021; tramo reservado, 33000 a 33099) y 78 piezas. No toca la PE7 ni sus líneas: empieza en su borde y queda por debajo en prioridad.

- **Medido** en la ortofoto de 2009 y en imagen reciente (1 m, más o menos): el paso de hormigón junto a la esquina, la explanada y la calle de la derecha, y el arranque de las dos calles que salen de la PE7.
- **Deducido**: que las dos líneas rectas que se ven sean vallas (78 m a la izquierda y 54 m detrás), y el bordillo, por el borde claro.
- **Inventado**: acera, tipo de valla y sus 2 m de alto, rodadas y parches, y el final gastado de las calles a unos 40 m de la PE7.
- La acera va dentro de `LETO_CLAEX` y sigue el terreno medido. El bordillo y la valla son piezas cortas que se apoyan una a una.
- **Fuera**: un poste detrás del hangar que se ve en la imagen, sin saber si es de luz o de cable, y los pinos que lo rodean.

| Modelo | Veces | Triángulos por nivel | `minSize` |
|---|---|---|---|
| `LETO_CLAEX_Bordillo` (2 m) | 52 | 20 / 12 | 6 / 0 |
| `LETO_CLAEX_Valla` (6 m) | 22 | 159 / 48 / 16 | 20 / 6 / 0 |
| `LETO_CLAEX_Valla_Fin` | 4 | 70 / 43 / 14 | 20 / 6 / 0 |

La malla de alambre es `LETO_VOR_Malla`, la de las demás vallas de la base: hace falta que esté en el paquete. `rayos.py` marca sus caras como del revés porque son dos en el mismo plano, a propósito.

**Compilado sin errores en la copia, sin ver en el simulador.**

## Colocarlo

```
python reference/tools/hangar_claex.py --write
python reference/tools/hangar_claex_entorno.py --write
```

`claex.py` es otra cosa: las líneas de la PE7. No se toca.

## Visto en el simulador

Dos visitas el 30-12-2026, de día y de noche.

- **Sitio**: rumbo y encuentro con la PE7, bien. Ningún edificio ni árbol del simulador dentro de la huella.
- **Correcciones de la primera visita, comprobadas**: la rampa de hormigón tapa la franja de tierra, el umbral ya no se entierra, y la chapa, el acero y el tejado han quedado bien de tono y grano.
- **Niveles**: mirado desde 400, 450, 1.080, 2.900, 3.300 y 4.200 m. Misma silueta y colores, y no desaparece. Son vistas fijas, no un alejamiento seguido.
- **FPS**: 54 mirando al hangar y 56 desde el mismo punto mirando al lado contrario. No hay medida en el mismo punto sin el hangar.
- **Colisión**: a unos 13-15 nudos el avión se para en seco en dos puertas y en las pantallas del extremo derecho. En una pasada de control sin nada delante, sigue.

## Por mejorar

- **Focos de noche**: en la segunda visita la fachada quedaba negra del todo y la luz cortaba en seco en el suelo. Corregido en el modelo (haz de 160°, 20° hacia fuera, intensidad 12000) y compilado, **sin ver en el simulador**.
- En las puertas y el tejado se ven aguas (muaré) a media distancia, por el nervio tan fino. Leve.

## Sin comprobar

- Colisión del muro trasero, los anejos y las pantallas del extremo izquierdo.
- FPS de antes y después, en el mismo punto.
- Alrededores: si la acera, el bordillo y las vallas apoyan bien, el tono de las calles y si asoman árboles o edificios del simulador al este de la zona despejada.
- Las dos carpas blancas que hay hoy en la PE7 caen sobre una línea pintada: no se ponen sin hablarlo con el autor.
