# Entrega: torres y postes de luz

28-12-2026. Son 20 puntos de luz: las 15 torres y el poste bajo de la plataforma principal (PE1-PE6, los 16 que da el AIP) y los 4 postes del hangar del fondo de la C7.

## Cómo integrarlo

`LETO.xml` no va incluido. Hacen falta dos cosas:

1. **El grupo `modelLib` en `PackageDefinitions/maximus-airport-leto-torrejon.xml`.** Es el mismo que ya tiene la rama `3d-modeling`: si esa rama se integra antes, no hay que añadir nada. Solo puede haber uno.

   ```xml
   <AssetGroup Name="modelLib">
   	<Type Version="0">ModelLib</Type>
   	<Flags>
   		<FSXCompatibility>false</FSXCompatibility>
   	</Flags>
   	<AssetDir>PackageSources\ModelLib\</AssetDir>
   	<OutputDir>Scenery\airport-leto-torrejon\modelLib\</OutputDir>
   </AssetGroup>
   ```

2. **Los tres scripts, sobre la versión actual de `LETO.xml`.** Se pueden repetir: solo sustituyen lo que lleva su etiqueta.

   ```
   python reference/tools/torre_luz.py --write
   python reference/tools/poste_focos.py --write
   python reference/tools/postes_qra.py --write
   python reference/tools/validate.py
   ```

Para `reference/README.md`:

| Script | Qué hace |
|---|---|
| `tools/torre_luz.py` | Coloca las 15 torres de la plataforma principal y el objeto con sus luces (`--write`; se puede repetir). |
| `tools/poste_focos.py` | Coloca el poste bajo de la PE4 (`--write`; se puede repetir). Su luz la pone `torre_luz.py`. |
| `tools/postes_qra.py` | Coloca los 4 postes del hangar del fondo de la C7 y el objeto con sus luces (`--write`; se puede repetir). |

## Modelos

| Modelo | Unidades | Triángulos por nivel | `minSize` |
|---|---|---|---|
| `LETO_Torre_Luz_30` | 15 | 35132 / 5952 / 1444 / 483 | 45 / 15 / 4 / 0 |
| `LETO_Poste_Focos` | 1 | 11578 / 2070 / 450 / 206 | 50 / 18 / 4 / 0 |
| `LETO_Poste_QRA_Simple` | 3 | 5256 / 1032 / 210 / 110 | 50 / 18 / 4 / 0 |
| `LETO_Poste_QRA_Doble` | 1 | 8426 / 1504 / 310 / 158 | 50 / 18 / 4 / 0 |
| `LETO_Torre_Luz_Conjunto` | 1 | 192, solo luces (31) | 0 |
| `LETO_Poste_QRA_Luces` | 1 | 48, solo luces (5) | 0 |

**Las luces van en objetos aparte a propósito.** El simulador deja de dibujar lo que se ve muy pequeño, y con cada torre se apagaban sus luces a unos 3 km. Las alturas de las luces van dentro de esos objetos: **si se mueve un poste o cambia el terreno, hay que rehacerlos** (avisar a quien los modeló).

## De dónde sale cada dato

Coordenadas y rumbos, en los scripts.

**Torres de la plataforma**
- Posición: medida por el pie de la sombra en la ortofoto de 2009 de la Comunidad de Madrid (CC BY 4.0), ±1 m. La 14 y la 15 no estaban en 2009: deducidas de una imagen actual, ±2 m.
- Altura: 30 m en todas, por decisión de quien modela. En ocho la da el láser del IGN (MDSn, CC BY 4.0). Las 6 a 9 parecen medir unos 37 m; la 13, la 14 y la 15 se estiman por la sombra.
- Forma de la corona: deducida de una foto de Wikimedia Commons de 2014 (CC BY-SA 2.0), solo mirada.

**Poste bajo**
- Todo deducido de la imagen aérea actual, solo mirada: posición ±2 m, altura unos 11 m (±2), cuatro focos.

**Postes del hangar del fondo de la C7** (encargo de Marco)
- Posición deducida de la imagen de 2009 y de las actuales, ±0,5 m.
- Altura deducida por la sombra, ±1 m: 8,3 m el del sureste y 6,5 m los otros tres.
- Focos: dos en el del sureste y uno en los demás. En el del suroeste no se distingue el foco: supuesto.
- Armario eléctrico a media altura: se ve su sombra.

**Inventado en todos**
- Pie: base de hormigón, placa, tornillos, refuerzos, puerta y señal de riesgo eléctrico.
- Forma exacta de los focos y soportes, cables de los focos y, en los del hangar, el tubo que sube del armario a los focos.
- En los del hangar, el aspecto del armario y hacia dónde alumbran.
- Color e intensidad de las luces: 400000 por luz en las torres (dos por torre), 100000 en el poste bajo y 30000 por foco en los del hangar. Están muy por encima de los 3500-6000 de las carpas y el QRA porque alumbran desde más alto y más lejos. En las torres se ajustó a ojo comparando con vídeos nocturnos de la base.

La alimentación y la toma de tierra no se ven: se suponen enterradas y por dentro del poste.

Se ha decidido mantener los modelos propios: no se ha mirado si el simulador trae un poste parecido.

Todas las texturas son propias. Ninguna imagen de Google, Esri ni otra ortofoto está en los archivos.

## Qué se ha comprobado

Visto en el simulador, con un paquete de prueba aparte que solo lleva estos objetos:
- De día, de cerca: apoyan bien el poste bajo, los 4 del hangar y la torre 5. Las torres 1 a 12 se vieron bien apoyadas en una versión anterior; de la 8 a la 13 se movieron después entre 2 y 4 m, y los pies de la 13, la 14 y la 15 no se han mirado.
- De noche: iluminan la plataforma principal y la del hangar.
- De lejos: las luces de la terminal se ven a 12 km de altura y las del hangar a 6 km.
- Sin salto visible entre niveles, mirado en el poste doble entre 12 y 280 m.
- Colisión, rodando contra ellos a unos 12 nudos con una avioneta y la detección de choques desactivada: la torre 5 y el poste bajo la paran, igual que el búnker QRA. **Los 4 postes del hangar no la paraban** en esa prueba: se notaba la base, pero atravesaba el poste y el armario. Después se les ha puesto una caja de colisión más ancha (60 x 64 cm hasta 2,5 m de alto), **todavía sin probar en el simulador**.

Sin el simulador:
- `validate.py`: 0 errores sobre el `LETO.xml` del commit `c48914f`.
- El paquete de prueba compila sin errores.
- Los stands más cercanos quedan a más de 50 m y el borde de las calles, a más de 33 m. El objeto más cercano es un bordillo del aparcamiento de la torre de control (rama `3d-modeling`), a 4,5 m de la torre 6.

## Qué falta

- Compilar el escenario completo con estos objetos dentro.
- Compilar y probar en el simulador la colisión nueva de los 4 postes del hangar. El paquete de prueba compilado lleva la anterior.
- Compararlos al lado del búnker QRA y las carpas.
- Una foto desde el suelo de los postes del hangar permitiría corregir los focos y el armario.
