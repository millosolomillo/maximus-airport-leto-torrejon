# Suelo del suroeste

Los campos entre la pista vieja y la calle de rodaje, la isla junto a la plataforma, y las franjas norte y sur. Primera fase; 70 hectáreas. La primera versión se vio en el simulador el 30-12-2026: forma bien, color demasiado rojizo. **La segunda, con el color corregido, está sin ver.**

## Qué es

| Malla | Qué | Tipo de suelo |
|---|---|---|
| `LETO_SO_Labrado_*` | tierra arada, 43 ha | `DIRT` |
| `LETO_SO_Maleza_*` | hierba seca y matas en lindes y bordes, 22 ha | `GRASS` |
| `LETO_SO_Senda_*` | sendas y las dos motas de tierra, 5 ha | `DIRT` |
| `LETO_SO_Losa_*`, `LETO_SO_Negro_*` | tres losas pequeñas y una tira de asfalto | `CONCRETE`, `ASPHALT` |

101 mallas proyectadas, 5051 triángulos, un solo nivel. Van por debajo del pavimento del autor, que no se toca.

- **Texturas**: `LETO_SO_Suelo_Detalle`, el mapa de color (4096, 4 píxeles por metro); `LETO_SO_Labrado` (2048, baldosa de 8 m) y `LETO_SO_Tierra` (1024, baldosa de 4 m). La maleza usa `LETO_Naves_Hierba`; las losas y la tira, `LETO_JP_Firme` y `LETO_JP_Asfalto`: **esta rama sale de `feat/depositos-combustible` y necesita sus texturas**. Unos 32 millones de píxeles nuevos.
- Las baldosas no llevan manchas grandes: con ellas se veía la cuadrícula desde el aire. La variación va en el mapa.

## Cómo se hace

```
python blender/leto_suroeste/suelo.py .            mapa, texturas y mallas
python reference/tools/3d/texturas.py . LETO_SO
python blender/leto_suroeste/campos.py .           lo mismo para los campos exteriores
python reference/tools/suroeste.py --write         lo coloca; --remove lo quita
python reference/tools/suroeste_monticulos.py --write     el relieve de los dos montículos; --remove lo quita
```

`suelo_datos.py` tiene las medidas; `suelo_tonos.txt`, el tono de cada celda de 5 m; `suelo_borde.wkt`, lo que deja libre el pavimento del autor. Los `campos_*` son sus iguales para los campos exteriores. Grupos: suelo desde 25001, contornos sin relieve fino desde 25301, montículos desde 25401 y campos exteriores desde 26001.

## Campos exteriores

Labrados del norte, matorral, suelo de la planta solar y extremo de la pista vieja: 1,84 km², 209 mallas y 3.424 triángulos, un nivel. Un solo mapa de 4096 a 2,4 píxeles por metro, pensado para verse desde el aire; de cerca pone el grano la baldosa. Los paneles solares irán en 3D; ahora solo está su explanada.

Segunda versión, sin ver en el simulador:
- El tono de cada celda de 5 m se ha vuelto a leer con más detalle. Los árboles y sus sombras se quitan de la lectura, para que no queden manchas negras en el suelo.
- El arado lleva sus vetas, rodadas de tractor y cabeceras. Las manchas se funden a lo largo del surco y las parcelas acaban redondeadas.
- Lo que verdea, los caminos (cada uno con lo que se marca) y la franja de rastrojo están calcados.

## Montículos

- **Medido** en el simulador, con el avión posado en 129 puntos: ya venían en el terreno, con 6 a 6,6 m de alto y los cantos redondeados. En el IGN (malla de 2 m) miden unos 7 m.
- **Medido**: en el llano, el simulador sigue al IGN con 6 a 9 cm de error más una pendiente suave.
- **Medido**: el `Heightmap` va en altura sobre el elipsoide, no sobre el mar. La primera versión no lo tenía en cuenta y dejó un foso de 45 m. La diferencia aquí es de 51,81 m (EGM96 y EGM2008).
- **Medido**, con 93 puntos del terreno sin tocar y 35 del foso: el aeropuerto aplasta el relieve, y no igual en todas partes: un 2 % en el extremo oeste y un 28 % en el este. Las alturas de `suroeste_monticulos.txt` van aumentadas punto a punto para compensarlo.
- **Medido**: en `Heightmap`, los datos van por filas del lado 1 al 2 y de izquierda a derecha.
- Los seis `Rectangle` no llegan a la plataforma ni a la calle de rodaje.
- Pintura: pie y arista salen del relieve; el color, de la imagen. Las costuras, los paños removidos, la banda clara al pie, las líneas de matas y el hilo de tierra junto a la plataforma están calcados de la imagen, con medio metro de error; los del montículo sur son menos porque la imagen se ve peor.
- **Medido** en el simulador, con 56 puntos en cuatro perfiles, ya con el relieve corregido: de 6,3 a 7,5 m de alto y cima plana, y el del norte cae en su sitio con 0,2 m de error. El talud acaba 2 o 3 m más afuera que el pie dibujado en la primera versión: la tierra llega ahora hasta la línea de matas y se deshace en 3 o 4 m, sin corte recto.

## De dónde sale cada cosa

- **Medido** sobre la imagen aérea reciente, 1 a 2 m: parcelas, lindes, sendas, motas, losas y los corros sin arar. El tono de cada celda, leído en la misma imagen. El encaje se comprobó con el borde del pavimento.
- **Deducido**: el paso de los colores de la imagen al simulador, con la calle de rodaje como referencia. En dos capturas desde el aire de la primera versión el azul salía un 13 % alto, y eso dejaba la tierra rosada y la maleza morada: se baja en el mapa (`TOQUE`, en `suelo.py`), y las vetas llevan menos contraste.
- **Deducido**: franja norte, de 2170 a 2630 m al suroeste del centro de la pista; la imagen buena no cargó y se repite lo de los lados.
- **Inventado**: el dibujo fino, es decir, surcos, terrones, matas sueltas y piedras.

## Sin comprobar

- El color corregido y los FPS en el simulador.
- Los campos exteriores: color de la segunda versión y borde con el terreno del simulador.
- Si `DIRT` y `GRASS` se portan bien al rodar.

## Pendiente

- Casetas, árboles del borde de la pista vieja y postes de luz de la calle.
- Paneles de la planta solar en 3D.
- Árboles: el simulador no pone los del extremo suroeste. Hay que identificarlos uno a uno. La altura del suelo en 65 de esos sitios ya está medida, en `blender/leto_suroeste/arboles_alturas.txt`.
- El suelo bajo el bosquete: en la imagen solo se ven las copas, así que será deducido. Ahora lleva una mancha provisional.
