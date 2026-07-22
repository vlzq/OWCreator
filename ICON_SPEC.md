# Especificación de iconos de OWCreator

## Implementación actual

OWCreator 1.0.0 usa la fuente oficial `lucide-static 1.24.0`, incrustada dentro del EXE. Los glifos principales son `pencil`, `eraser`, `paint-bucket`, `pipette`, `wand-sparkles`, `anchor`, `flip-horizontal-2`, `align-center-horizontal`, `align-center-vertical`, `image-plus`, `file-plus-2`, `folder-open`, `save`, `images`, `align-vertical-justify-end`, `undo-2`, `redo-2`, `zoom-out`, `zoom-in`, `play`, `pause`, `plus`, `copy`, `trash-2`, `grid-3x3`, `layers-2`, `palette`, `crop`, `maximize-2`, `check` y `x`.

La siguiente especificación se conserva para una posible iconografía personalizada futura.

## Entrega recomendada

- Formato de integración: PNG RGBA de 32 bits, fondo transparente y perfil sRGB.
- Tamaños: `24x24` para botones y `48x48` para pantallas con escala alta. Opcionalmente `16x16` para menús.
- Si se diseñan en vector, se puede conservar el SVG como fuente, pero deben entregarse también los PNG exportados. La aplicación incrustará los PNG dentro del EXE y no necesitará un lector SVG ni archivos externos.
- Dibujar el símbolo en blanco o gris muy claro, usando únicamente el canal alfa para la forma. OWCreator aplicará por código el color normal, activo o deshabilitado.
- Margen transparente mínimo: 2 px en la versión de 24 px. Grosor visual recomendado: 2 px.
- No incluir texto, letras de atajo, fondo, borde de botón, sombra exterior ni estado seleccionado.
- Convención: `nombre_24.png`, `nombre_48.png` y, si existe, `nombre_16.png`.

## Herramientas del lienzo

| Nombre base | Símbolo sugerido | Uso |
|---|---|---|
| `tool-pencil` | Lápiz diagonal con punta pixelada | Dibujar |
| `tool-eraser` | Goma inclinada | Borrar |
| `tool-fill` | Cubeta vertiendo una gota | Rellenar |
| `tool-eyedropper` | Cuentagotas | Tomar color |
| `tool-wand` | Varita con destellos | Selección por color |
| `tool-anchor` | Punto de mira sobre una línea de suelo | Ancla de pies |
| `tool-mirror-horizontal` | Dos triángulos separados por eje vertical | Espejo horizontal |
| `selection-center-horizontal` | Objeto entre dos flechas horizontales | Centrar selección horizontalmente |
| `selection-center-vertical` | Objeto entre dos flechas verticales | Centrar selección verticalmente |
| `reference-add` | Imagen con signo más | Agregar referencia |

## Archivo, edición y zoom

| Nombre base | Símbolo sugerido |
|---|---|
| `file-new` | Hoja con signo más |
| `file-open` | Carpeta abierta |
| `file-save` | Disquete sencillo |
| `file-import` | Imagen con flecha entrando |
| `file-export` | Imagen con flecha saliendo |
| `palette-import` | Muestrario con flecha entrando |
| `palette-export` | Muestrario con flecha saliendo |
| `align-feet` | Dos siluetas apoyadas en la misma línea |
| `edit-undo` | Flecha curva hacia la izquierda |
| `edit-redo` | Flecha curva hacia la derecha |
| `zoom-out` | Lupa con menos |
| `zoom-in` | Lupa con más |

## Frames y reproducción

| Nombre base | Símbolo sugerido |
|---|---|
| `animation-play` | Triángulo de reproducción |
| `animation-pause` | Dos barras verticales |
| `frame-add` | Fotograma con signo más |
| `frame-duplicate` | Dos fotogramas superpuestos |
| `frame-delete` | Fotograma con papelera o equis |

## Opciones de visualización y paneles

| Nombre base | Símbolo sugerido |
|---|---|
| `view-grid` | Cuadrícula 3x3 |
| `view-onion` | Dos siluetas desplazadas y semitransparentes |
| `view-transparency` | Damero |
| `view-preview` | Ojo con pequeño triángulo de reproducción |
| `view-toolbar` | Barra horizontal con tres botones |
| `view-tools` | Columna con tres herramientas |
| `view-palette` | Cuatro muestras de color |
| `view-visualization` | Ojo sobre una cuadrícula |
| `view-timeline` | Tres fotogramas en fila |

Los iconos se incrustarán como recursos del ejecutable portable. No será necesario distribuir los PNG junto al EXE final.
