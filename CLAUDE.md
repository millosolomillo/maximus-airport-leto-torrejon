# Normas de trabajo: LETO para MSFS 2024

Claude lee este archivo al empezar cada sesión. Vale para todas las personas que trabajan en el escenario y para sus Claude.
Si algo de aquí choca con lo que pide la persona con la que trabajas, manda la persona, pero avísale.

## Lo primero

1. **No inventar.** Cada dato se marca como medido, deducido o inventado. Si no se sabe, se dice.
2. **Enseñar antes de cambiar.** El trazado, las líneas, los puestos, las luces y lo ya colocado no se tocan sin un sí del autor del aeropuerto. Si un objeto no cuadra, se mueve el objeto.
3. **Primero la referencia real.** Fotos del objeto, AIP o documentación del fabricante antes de modelar. Si ya hay un objeto del simulador que sea ese mismo, se usa.
4. **Realismo sin complicarse.** Mejor pocas piezas bien hechas que muchas dudosas. Pocas vueltas y resultados que se puedan ver.
5. **Decir lo que falta.** Lo que no se ha visto en el simulador se anota como "sin comprobar".

## Material permitido

- Solo material propio, del simulador (llamado por su nombre, sin copiarlo) o con licencia que permita usarlo. El escenario es CC BY-NC-SA 4.0 y no se vende.
- **Google, Esri, fotos de otras personas y folletos: solo se miran.** No van al repositorio, ni al paquete, ni a una textura.
- Nada depende de complementos de terceros. No se copian archivos de otros paquetes ni del SDK.
- El repositorio es público: nada de datos personales, correos, claves ni rutas privadas.
- Datos aeronáuticos: AIP España y ENAIRE. Marcas y luces según OACI, no FAA.

## Modelos 3D

**Forma**
- Medidas reales en metros. Nada flota: cada tubo, cable o foco llega a la pieza que lo sujeta.
- Biseles en lo que se ve de cerca y espesor en chapas y marcos.
- Se revisa por detrás, por debajo y por dentro: sin caras del revés, huecos ni caras que parpadeen.

**Texturas**
- `ALBD` (color), `COMP` (oclusión, rugosidad y metal) y `NORM` (normales, en DirectX dentro de `PackageSources`). `EMIS` si brilla.
- Lados en potencia de dos: 4096 solo en lo principal, 2048 normal, 1024 en piezas pequeñas. Se comparten entre objetos parecidos.
- Como guía, 300 píxeles por metro en lo que se ve de cerca. Se admite menos en lo que queda lejos.
- Desgaste con motivo: suciedad abajo, chorretones donde cae agua. Relieve suave, porque el simulador lo exagera.

**Niveles de detalle y FPS**
- Cuatro niveles en objetos con detalle; en piezas sencillas bastan dos. Cada nivel baja mucho respecto al anterior sin que cambie la silueta.
- El último lleva `minSize="0"` si no debe desaparecer. Los triángulos por nivel se apuntan en la nota.
- Cuanto más se repite un objeto, más ligeros sus niveles lejanos.

**Luces**
- Toda luz sale de una lámpara modelada. Se encienden solas de noche y solo las necesarias alumbran de verdad.
- Las que deban verse de lejos van en un objeto aparte (`LETO_<Objeto>_Luces`): el simulador las apaga cuando su objeto se ve pequeño.

**Suelo y colisión**
- La base entra entre 30 y 60 cm en el terreno. En objetos largos se mide la pendiente.
- Colisión simple, solo donde chocaría un avión. Se comprueba el hueco con puestos, líneas de rodaje y objetos vecinos.

## Archivos

- Modelo `LETO_<Objeto>`, niveles `LETO_<Objeto>_LOD00.gltf`, texturas `LETO_<Objeto>_<Parte>_ALBD.png`. Fuente editable en `blender/`, con rutas relativas.
- GUID propio en cada modelo; no cambia al volver a exportar.
- **Las posiciones se escriben con un script** de `reference/tools`, que se pueda repetir y solo toque lo suyo. Nunca a mano en `LETO.xml`.
- Un solo grupo `modelLib` en `PackageDefinitions`. Con dos, el escenario carga roto.
- Cada objeto lleva `reference/nota-<objeto>.md`: qué es, fuentes, medido / deducido / inventado, triángulos por nivel y qué queda sin comprobar.

## Ramas

- `msfs2024` es la rama común: solo entra lo terminado y aprobado. `master` guarda la versión de MSFS 2020 y no se toca.
- Una rama por objeto o por persona, con nombre claro. Nadie sube a la rama de otra persona ni une ramas sin permiso.
- En una rama de objeto, `LETO.xml` no se sube hasta el momento de integrar, para no pisarse.
- Antes de subir, bajar lo último. Nunca `push --force` en una rama compartida.
- Cada commit, una sola cosa, con un mensaje que diga qué cambia.

## Compilar y probar

- Antes de compilar: `python reference/tools/validate.py`, con 0 errores, y copia de seguridad de `LETO.xml`.
- **Compilar solo el paquete que toca.** Nunca "Build All" ni "Clean All": borra la foto del terreno ya compilada.
- Si `LETO.xml` se ha cambiado por fuera, cerrar el proyecto **sin guardar** y volver a abrirlo.
- Preguntar antes de compilar, abrir o cerrar el simulador, o tocar `Community`.

## Antes de dar algo por bueno

- [ ] Comparado con las fotos reales, a la misma distancia.
- [ ] Visto en el simulador por todos los lados, de cerca y alejándose, y de noche si lleva luz.
- [ ] Apoya bien y no estorba a aviones, líneas ni objetos vecinos.
- [ ] `validate.py` da 0 errores y el paquete compila.
- [ ] Nota escrita, con lo que queda sin comprobar.
- [ ] Visto bueno del autor del aeropuerto. Solo entonces pasa a `msfs2024`.

Más detalle de fuentes, herramientas y trabajo pendiente: `reference/README.md`.
