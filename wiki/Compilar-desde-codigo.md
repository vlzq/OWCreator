# Compilar desde el código

OWCreator requiere Python 3.13 x64. Para generar el EXE de Windows, instala además Visual Studio Build Tools con **Desarrollo de escritorio con C++**.

```powershell
git clone https://github.com/vlzq/OWCreator.git
cd OWCreator
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest
powershell -ExecutionPolicy Bypass -File .\build.ps1 -PackageFinal
```

El proceso completo de publicación se ejecuta con:

```powershell
powershell -ExecutionPolicy Bypass -File .\build-release.ps1
```

Consulta `BUILDING.md` para el instalador, los artefactos, las pruebas automáticas y la recompilación con una versión modificada de Qt/PySide.
