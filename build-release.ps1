param(
    [switch]$SkipCompile
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$version = "1.0.0"
$final = Join-Path $root "final"
$testRoot = Join-Path $root "build\release-test"
$python = Join-Path $root ".venv-build\Scripts\python.exe"

if (-not $SkipCompile) {
    if (Test-Path -LiteralPath $final) {
        $resolvedFinal = (Resolve-Path -LiteralPath $final).Path
        if (-not $resolvedFinal.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "La carpeta final no está dentro del proyecto."
        }
        Get-ChildItem -LiteralPath $resolvedFinal -Force | Remove-Item -Recurse -Force
    }
    & (Join-Path $root "build.ps1") -PackageFinal
    if ($LASTEXITCODE -ne 0) { throw "Falló la compilación principal." }
    & (Join-Path $root "scripts\prepare_corresponding_sources.ps1")
    if ($LASTEXITCODE -ne 0) { throw "Falló el paquete de fuentes correspondientes." }
    & (Join-Path $root "build-installer.ps1")
    if ($LASTEXITCODE -ne 0) { throw "Falló la compilación del instalador." }
}

& $python -m pytest
if ($LASTEXITCODE -ne 0) { throw "Las pruebas de Python fallaron." }
& $python (Join-Path $root "main.py") --self-test
if ($LASTEXITCODE -ne 0) { throw "La autoprueba desde el código falló." }

$portableExe = Join-Path $final "OWCreator-$version-Windows-x64.exe"
$setup = Join-Path $final "OWCreator-$version-Setup-x64.exe"
foreach ($required in @($portableExe, $setup)) {
    if (-not (Test-Path -LiteralPath $required)) { throw "Falta el artefacto $required" }
}

$portableProcess = Start-Process -FilePath $portableExe -ArgumentList "--self-test" -Wait -PassThru
if ($portableProcess.ExitCode -ne 0) { throw "La autoprueba del EXE portable falló." }

if (Test-Path -LiteralPath $testRoot) { Remove-Item -LiteralPath $testRoot -Recurse -Force }
New-Item -ItemType Directory -Force -Path $testRoot | Out-Null
$installDir = Join-Path $testRoot "installed"
$installArguments = @(
    "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER",
    ('/DIR="{0}"' -f $installDir)
)
$installProcess = Start-Process -FilePath $setup -ArgumentList $installArguments -WindowStyle Hidden -Wait -PassThru
if ($installProcess.ExitCode -ne 0) { throw "La instalación silenciosa falló." }

$installedExe = Join-Path $installDir "OWCreator.exe"
$uninstaller = Join-Path $installDir "unins000.exe"
foreach ($required in @($installedExe, $uninstaller, (Join-Path $installDir "licenses\LGPL-3.0.txt"))) {
    if (-not (Test-Path -LiteralPath $required)) { throw "La instalación no contiene $required" }
}
$installedProcess = Start-Process -FilePath $installedExe -ArgumentList "--self-test" -Wait -PassThru
if ($installedProcess.ExitCode -ne 0) { throw "La autoprueba del programa instalado falló." }

$uninstallProcess = Start-Process -FilePath $uninstaller `
    -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" `
    -WindowStyle Hidden -Wait -PassThru
if ($uninstallProcess.ExitCode -ne 0) { throw "La desinstalación silenciosa falló." }

$oldNamed = Get-ChildItem -LiteralPath $final -Recurse -File |
    Where-Object { $_.Name -match "(?i)beta|0\.13\.2" }
if ($oldNamed) {
    throw "La carpeta final conserva nombres de la Beta: $($oldNamed.Name -join ', ')"
}

$releaseFiles = Get-ChildItem -LiteralPath $final -File |
    Where-Object { $_.Name -notin @("CHECKSUMS-SHA256.txt", "INVENTARIO.txt") } |
    Sort-Object Name
$checksumLines = foreach ($file in $releaseFiles) {
    $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    "$hash  $($file.Name)"
}
Set-Content -LiteralPath (Join-Path $final "CHECKSUMS-SHA256.txt") -Value $checksumLines -Encoding utf8

$inventoryLines = @(
    "OWCreator $version - Inventario de publicación",
    "Generado: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss K')",
    "",
    "Archivo`tBytes`tSHA-256"
)
foreach ($file in $releaseFiles) {
    $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    $inventoryLines += "$($file.Name)`t$($file.Length)`t$hash"
}
Set-Content -LiteralPath (Join-Path $final "INVENTARIO.txt") -Value $inventoryLines -Encoding utf8

Write-Host "Release local verificado en $final" -ForegroundColor Green
