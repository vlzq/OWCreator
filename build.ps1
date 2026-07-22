param(
    [switch]$SkipTests,
    [switch]$PackageFinal
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$version = "1.0.0"
$venv = Join-Path $root ".venv-build"
$python = Join-Path $venv "Scripts\python.exe"

function Copy-PublicDocuments([string]$Destination) {
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    foreach ($file in @(
        "README.md", "LICENSE", "COPYING.WTFPL", "DISTRIBUTION_NOTICE.txt",
        "THIRD_PARTY_NOTICES.txt", "BUNDLED_COMPONENTS.txt", "SOURCE_OFFER.txt",
        "TRADEMARK_NOTICE.txt"
    )) {
        Copy-Item -LiteralPath (Join-Path $root $file) -Destination $Destination -Force
    }
    Copy-Item -LiteralPath (Join-Path $root "licenses") -Destination $Destination -Recurse -Force
    Copy-Item -LiteralPath (Join-Path $root "guia") -Destination $Destination -Recurse -Force
}

if (-not (Test-Path -LiteralPath $python)) {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        & $launcher.Source -3.13 -m venv $venv
    }
    if (-not (Test-Path -LiteralPath $python)) {
        $candidates = @(
            (Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"),
            (Join-Path $env:ProgramFiles "Python313\python.exe")
        )
        $systemPython = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (-not $systemPython) {
            throw "Se necesita Python 3.13 de 64 bits para compilar OWCreator."
        }
        & $systemPython -m venv $venv
    }
}

$buildVersion = & $python -c "import struct, sys; print('%d.%d:%d' % (sys.version_info.major, sys.version_info.minor, struct.calcsize('P') * 8))"
if ($buildVersion -ne "3.13:64") {
    throw "El entorno de compilación debe usar Python 3.13 de 64 bits; se encontró $buildVersion."
}

& $python -m pip install --disable-pip-version-check -r (Join-Path $root "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias de compilación." }

if (-not $SkipTests) {
    & $python -m pytest
    if ($LASTEXITCODE -ne 0) { throw "Las pruebas fallaron; no se generará el ejecutable." }
    & $python (Join-Path $root "main.py") --self-test
    if ($LASTEXITCODE -ne 0) { throw "La autoprueba de compatibilidad falló." }
}

$deploy = Join-Path $venv "Scripts\pyside6-deploy.exe"
$deployTemplate = Join-Path $root "pysidedeploy.spec"
$deployLocal = Join-Path $root "pysidedeploy.local.spec"
$expectedOutputs = @(
    (Join-Path $root "OWCreator.exe"),
    (Join-Path $root "deployment\main.exe")
)
foreach ($expectedOutput in $expectedOutputs) {
    if (Test-Path -LiteralPath $expectedOutput) {
        Remove-Item -LiteralPath $expectedOutput -Force
    }
}
$visualStudioRoot = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio"
if (Test-Path -LiteralPath $visualStudioRoot) {
    $dumpbin = Get-ChildItem -LiteralPath $visualStudioRoot -Recurse -Filter "dumpbin.exe" -File -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match "Hostx64\\x64\\dumpbin\.exe$" } |
        Sort-Object FullName -Descending |
        Select-Object -First 1
    if ($dumpbin) {
        $env:PATH = "$($dumpbin.DirectoryName);$env:PATH"
    }
}
Copy-Item -LiteralPath $deployTemplate -Destination $deployLocal -Force
try {
    & $deploy -c $deployLocal --force --name "OWCreator" --keep-deployment-files
    if ($LASTEXITCODE -ne 0) { throw "pyside6-deploy no pudo compilar OWCreator." }
} finally {
    if (Test-Path -LiteralPath $deployLocal) { Remove-Item -LiteralPath $deployLocal -Force }
}

$compiled = $expectedOutputs | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $compiled) { throw "El empaquetador no generó el ejecutable esperado." }

$dist = Join-Path $root "dist"
New-Item -ItemType Directory -Force -Path $dist | Out-Null
$portable = Join-Path $dist "OWCreator.exe"
$versioned = Join-Path $dist "OWCreator-$version-Windows-x64.exe"
Copy-Item -LiteralPath $compiled -Destination $portable -Force
Copy-Item -LiteralPath $compiled -Destination $versioned -Force

$distDocuments = Join-Path $dist "documentacion"
if (Test-Path -LiteralPath $distDocuments) {
    Remove-Item -LiteralPath $distDocuments -Recurse -Force
}
Copy-PublicDocuments $distDocuments

if ($PackageFinal) {
    $final = Join-Path $root "final"
    New-Item -ItemType Directory -Force -Path $final | Out-Null
    $finalExe = Join-Path $final "OWCreator-$version-Windows-x64.exe"
    Copy-Item -LiteralPath $versioned -Destination $finalExe -Force

    $portableStage = Join-Path $root "build\release\OWCreator-Portable-x64"
    if (Test-Path -LiteralPath $portableStage) {
        Remove-Item -LiteralPath $portableStage -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $portableStage | Out-Null
    Copy-Item -LiteralPath $portable -Destination (Join-Path $portableStage "OWCreator.exe") -Force
    Copy-PublicDocuments $portableStage

    $portableZip = Join-Path $final "OWCreator-$version-Portable-x64.zip"
    if (Test-Path -LiteralPath $portableZip) { Remove-Item -LiteralPath $portableZip -Force }
    & tar.exe -a -c -f $portableZip -C (Split-Path -Parent $portableStage) (Split-Path -Leaf $portableStage)
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el ZIP portable." }

    $sourceStage = Join-Path $root "build\release\OWCreator-$version-Codigo-Fuente"
    if (Test-Path -LiteralPath $sourceStage) {
        Remove-Item -LiteralPath $sourceStage -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $sourceStage | Out-Null
    foreach ($directory in @(".github", "guia", "licenses", "owcreator", "scripts", "tests", "third_party", "wiki")) {
        $sourceDirectory = Join-Path $root $directory
        if (Test-Path -LiteralPath $sourceDirectory) {
            Copy-Item -LiteralPath $sourceDirectory -Destination $sourceStage -Recurse -Force
        }
    }
    foreach ($file in @(
        ".gitattributes", ".gitignore", "Abrir-OWCreator.bat", "BUILDING.md", "CHANGELOG.md",
        "CONTRIBUTING.md", "SECURITY.md", "README.md", "RELEASE_NOTES.md",
        "LICENSE", "COPYING.WTFPL", "DISTRIBUTION_NOTICE.txt",
        "THIRD_PARTY_NOTICES.txt", "BUNDLED_COMPONENTS.txt", "SOURCE_OFFER.txt",
        "TRADEMARK_NOTICE.txt", "build.ps1", "build-installer.ps1",
        "build-release.ps1", "installer.iss", "icon.ico", "icono.png", "logo.png",
        "ICON_SPEC.md", "main.py", "pyproject.toml", "pysidedeploy.spec", "requirements.txt"
    )) {
        $sourceFile = Join-Path $root $file
        if (Test-Path -LiteralPath $sourceFile) {
            Copy-Item -LiteralPath $sourceFile -Destination $sourceStage -Force
        }
    }
    Get-ChildItem -LiteralPath $sourceStage -Recurse -Directory -Filter "__pycache__" |
        Remove-Item -Recurse -Force
    Get-ChildItem -LiteralPath $sourceStage -Recurse -File -Filter "*.pyc" |
        Remove-Item -Force

    $sourceZip = Join-Path $final "OWCreator-$version-Codigo-Fuente.zip"
    if (Test-Path -LiteralPath $sourceZip) { Remove-Item -LiteralPath $sourceZip -Force }
    & tar.exe -a -c -f $sourceZip -C (Split-Path -Parent $sourceStage) (Split-Path -Leaf $sourceStage)
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el ZIP del código fuente." }

    $guideZip = Join-Path $final "OWCreator-$version-Guia-HTML.zip"
    if (Test-Path -LiteralPath $guideZip) { Remove-Item -LiteralPath $guideZip -Force }
    & tar.exe -a -c -f $guideZip -C $root "guia"
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el ZIP de la guía." }
}

Write-Host "Compilación terminada: $portable" -ForegroundColor Green
