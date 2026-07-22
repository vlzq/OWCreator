# Compilar OWCreator

## Requisitos de Windows

- Windows 11 x64.
- Python 3.13 x64.
- Visual Studio Build Tools 2022 o posterior, usado para analizar dependencias de Qt.
- Carga de trabajo **Desarrollo de escritorio con C++**. El Windows SDK es recomendable; si no está instalado, Nuitka selecciona automáticamente un toolchain compatible.
- Conexión a Internet la primera vez que se instalan las dependencias.

Comprueba Python con:

```powershell
py -3.13 --version
```

## Preparar el entorno

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Las versiones están fijadas en `requirements.txt` para que el resultado sea reproducible.

## Ejecutar y probar

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe main.py --self-test
```

## Crear el EXE

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -PackageFinal
```

El script instala las versiones fijadas, ejecuta las pruebas, llama a `pyside6-deploy`/Nuitka y prepara el EXE único, el ZIP portable, la guía y el ZIP de código fuente.

## Crear el instalador

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build-installer.ps1
```

Si Inno Setup 6.7.3 no está instalado, el script descarga el instalador oficial, verifica su SHA-256 y su firma digital y lo prepara dentro de `build-tools`, carpeta excluida de Git.

## Crear el Release completo

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build-release.ps1
```

Además de compilar, este proceso:

1. Descarga y verifica las fuentes exactas de Qt Base y PySide6/Shiboken6.
2. Genera el paquete de fuentes correspondientes de LGPL.
3. Construye el instalador.
4. Prueba el código y el ejecutable portable.
5. Instala el programa en una carpeta aislada y ejecuta su autoprueba.
6. Ejecuta el desinstalador.
7. Rechaza artefactos que todavía contengan “Beta” en su nombre.
8. Genera `CHECKSUMS-SHA256.txt` e `INVENTARIO.txt`.

## Recompilar con Qt/PySide modificados

El Release contiene `OWCreator-1.0.0-Fuentes-Correspondientes.zip`, con las fuentes oficiales de Qt Base 6.10.3 y PySide6/Shiboken6 6.10.3.

Para utilizar cambios propios, compila Qt Base, compila PySide6 contra esa instalación, instala los wheels resultantes dentro de `.venv` y ejecuta `build.ps1`. El código completo de OWCreator y los scripts de compilación están disponibles, y no existe ninguna restricción para la ingeniería inversa necesaria para depurar modificaciones de las bibliotecas LGPL.

## Linux

La aplicación no depende directamente de Win32, pero esta versión solo publica binarios probados para Windows. En Linux se puede ejecutar el código instalando Python 3.13 y PySide6 6.10.3; el ejecutable debe compilarse nativamente en ese sistema.
