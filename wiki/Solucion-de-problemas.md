# Solución de problemas

## Windows muestra “Editor desconocido”

La versión gratuita no está firmada. Descarga desde Releases y compara el SHA-256. No continúes si el archivo procede de otro sitio o el hash no coincide.

## El programa no abre

Prueba la edición portable extraída en una carpeta normal, no dentro del ZIP. Evita rutas protegidas y comprueba que el antivirus no haya aislado el archivo.

## Los colores se ven azules o alterados

Vuelve a importar con OWCreator 1.0.0. El lector conserva el orden RGBA del PNG y cuantiza a BGR555 únicamente al convertir la paleta. Verifica también que no estés mostrando un banco alternativo.

## La selección de recorte no coincide

Comprueba el rectángulo iluminado en el diálogo y evita aceptar mientras la imagen todavía se está ajustando. La vista previa debe mostrar exactamente la misma región.

## No aparece la línea de tiempo

Los formatos estáticos la ocultan. En uno animado, revisa **Ver > Animación y frames** o usa **Restablecer disposición**.

## Un panel no aparece

Actívalo desde **Ver**. Algunas secciones solo están disponibles para el tipo actual.

## Aseprite no se importa

Comprueba que el archivo sea `.ase` o `.aseprite` válido y no esté cifrado o dañado. OWCreator importa la paleta; no reproduce todas las funciones internas de Aseprite.

Si el problema continúa, consulta [Reportar un bug](Reportar-un-bug).
