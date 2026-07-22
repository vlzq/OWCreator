@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "main.py" %*
    exit /b 0
)

where pyw >nul 2>nul
if %errorlevel% equ 0 (
    start "" pyw -3.13 "main.py" %*
    exit /b 0
)

echo No se encontro Python 3.13 ni el entorno virtual de OWCreator.
echo Consulta BUILDING.md para preparar el proyecto.
pause
exit /b 1
