# Suelo del suroeste

Los campos entre la pista vieja y la calle de rodaje, la isla junto a la plataforma, y las franjas norte y sur. Primera fase; 70 hectáreas. La primera versión se vio en el simulador el 30-12-2026: forma bien, color demasiado rojizo. **La segunda, con el color corregido, está sin ver.**

## Qué es

| Malla | Qué | Tipo de suelo |
|---|---|---|
| `LETO_SO_Labrado_*` | tierra arada, 43 ha | `DIRT` |
| `LETO_SO_Maleza_*` | hierba seca y matas en lindes y bordes, 22 ha | `GRASS` |
| `LETO_SO_Senda_*` | sendas y las dos motas de tierra, 5 ha | `DIRT` |
| `LETO_SO_Losa_*`, `LETO_SO_Negro_*` | tres losas pequeñas y una tira de asfalto | `CONCRETE`, `ASPHALT` |

101 mallas proyectadas, 3205 triángulos, un solo nivel. Van por debajo del pavimento del autor, que no se toca.

- **Texturas**: `LETO_SO_Suelo_Detalle`, el mapa de color (4096, 4 píxeles por metro); `LETO_SO_Labrado` (2048, baldosa de 8 m) y `LETO_SO_Tierra` (1024, baldosa de 4 m). La maleza usa `LETO_Naves_Hierba`; las losas y la tira, `LETO_JP_Firme` y `LETO_JP_Asfalto`: **esta rama sale de `feat/depositos-combustible` y necesita sus texturas**. Unos 32 millones de píxeles nuevos.
- Las baldosas no llevan manchas grandes: con ellas se veía la cuadrícula desde el aire. La variación va en el mapa.

## Cómo se hace

```
python blender/leto_suroeste/suelo.py .            mapa, texturas y mallas
python reference/tools/3d/texturas.py . LETO_SO
python reference/tools/suroeste.py --write         lo coloca; --remove lo quita
```

`suelo_datos.py` tiene las medidas; `suelo_tonos.txt`, el tono de cada celda de 5 m; `suelo_borde.wkt`, lo que deja libre el pavimento del autor. Grupos: suelo desde 25001 y contornos sin relieve fino desde 25301.

## De dónde sale cada cosa

- **Medido** sobre la imagen aérea reciente, 1 a 2 m: parcelas, lindes, sendas, motas, losas y los corros sin arar. El tono de cada celda, leído en la misma imagen. El encaje se comprobó con el borde del pavimento.
- **Medido** en el modelo del terreno del IGN (malla de 5 m): las motas miden unos 6 o 7 m de alto.
- **Deducido**: el paso de los colores de la imagen al simulador, con la calle de rodaje como referencia. En dos capturas desde el aire de la primera versión el azul salía un 13 % alto, y eso dejaba la tierra rosada y la maleza morada: se baja en el mapa (`TOQUE`, en `suelo.py`), y las vetas llevan menos contraste.
- **Deducido**: franja norte, de 2170 a 2630 m al suroeste del centro de la pista; la imagen buena no cargó y se repite lo de los lados.
- **Inventado**: el dibujo fino, es decir, surcos, terrones, matas sueltas y piedras.

## Sin comprobar

- El color corregido y los FPS en el simulador.
- **Si el terreno del simulador trae las motas.** Si no, hay que modelarlas.
- Si `DIRT` y `GRASS` se portan bien al rodar.

## Pendiente

- Casetas, árboles del borde de la pista vieja y postes de luz de la calle.
- Segunda fase: campos grandes del norte, matorral, extremo suroeste y planta solar.
