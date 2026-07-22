param()

$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$version = "1.0.0"
$cache = Join-Path $root "build-tools\corresponding-sources"
$stage = Join-Path $root "build\release\OWCreator-$version-Fuentes-Correspondientes"
$final = Join-Path $root "final"

$sources = @(
    @{
        Name = "pyside-setup-everywhere-src-6.10.3.tar.xz"
        Url = "https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.3-src/pyside-setup-everywhere-src-6.10.3.tar.xz"
        Hash = "2C7462FE0CECB5B8AC0A3D92014B8D0B88BD4D9F8646709DAB5286D9416F45BC"
    },
    @{
        Name = "qtbase-everywhere-src-6.10.3.tar.xz"
        Url = "https://download.qt.io/official_releases/qt/6.10/6.10.3/submodules/qtbase-everywhere-src-6.10.3.tar.xz"
        Hash = "383DC907816338F0CBA72088A524C07458DFC69CE684CA9132FCC4FE91C24B0B"
    }
)

New-Item -ItemType Directory -Force -Path $cache, $final | Out-Null
if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
New-Item -ItemType Directory -Force -Path $stage | Out-Null

foreach ($source in $sources) {
    $download = Join-Path $cache $source.Name
    if (-not (Test-Path -LiteralPath $download) -or
        (Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne $source.Hash) {
        Write-Host "Descargando $($source.Name)..." -ForegroundColor Cyan
        Invoke-WebRequest -Uri $source.Url -OutFile $download -UseBasicParsing
    }
    $actualHash = (Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash
    if ($actualHash -ne $source.Hash) {
        throw "El SHA-256 de $($source.Name) no coincide con la publicación oficial de Qt."
    }
    Copy-Item -LiteralPath $download -Destination $stage -Force
}

$readme = @"
FUENTES CORRESPONDIENTES DE OWCREATOR $version
=============================================

Este paquete acompaña a OWCreator para Windows x64 y contiene las fuentes
oficiales exactas de los componentes LGPL distribuidos con la aplicación:

- PySide6 y Shiboken6 6.10.3: pyside-setup-everywhere-src-6.10.3.tar.xz
- Qt Base 6.10.3: qtbase-everywhere-src-6.10.3.tar.xz

OWCreator usa Qt Core, Qt Gui y Qt Widgets mediante PySide6. Las bibliotecas
no fueron modificadas. Qt Base también contiene las fuentes y avisos de los
componentes de terceros incorporados por esos módulos.

Para usar una versión modificada:

1. Compila Qt Base 6.10.3 siguiendo sus instrucciones oficiales.
2. Compila PySide6/Shiboken6 6.10.3 contra esa instalación de Qt.
3. Instala los wheels resultantes en un entorno virtual de Python 3.13 x64.
4. Ejecuta build.ps1 desde el código fuente de OWCreator.

La aplicación se distribuye con su código Python completo y scripts de
compilación, por lo que puede volver a generarse con bibliotecas modificadas.
No se impone ninguna restricción a la ingeniería inversa necesaria para
depurar esas modificaciones.

Fuentes oficiales:
https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.3-src/
https://download.qt.io/official_releases/qt/6.10/6.10.3/submodules/
"@
Set-Content -LiteralPath (Join-Path $stage "README.txt") -Value $readme -Encoding utf8
Copy-Item -LiteralPath (Join-Path $root "licenses\LGPL-3.0.txt") -Destination $stage -Force
Copy-Item -LiteralPath (Join-Path $root "licenses\GPL-3.0.txt") -Destination $stage -Force

$hashLines = Get-ChildItem -LiteralPath $stage -File |
    Where-Object { $_.Name -ne "CHECKSUMS-SHA256.txt" } |
    Sort-Object Name |
    ForEach-Object {
        $hash = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        "$hash  $($_.Name)"
    }
Set-Content -LiteralPath (Join-Path $stage "CHECKSUMS-SHA256.txt") -Value $hashLines -Encoding utf8

$zip = Join-Path $final "OWCreator-$version-Fuentes-Correspondientes.zip"
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
& tar.exe -a -c -f $zip -C (Split-Path -Parent $stage) (Split-Path -Leaf $stage)
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el paquete de fuentes correspondientes." }

Write-Host "Fuentes correspondientes preparadas: $zip" -ForegroundColor Green
