param(
    [switch]$BuildApp,
    [switch]$SkipTests,
    [switch]$KeepCompilerInstaller
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$version = "1.0.0"
$final = Join-Path $root "final"
$app = Join-Path $root "dist\OWCreator.exe"
$guide = Join-Path $root "guia\index.html"

if ($BuildApp) {
    $buildParameters = @{ PackageFinal = $true }
    if ($SkipTests) { $buildParameters.SkipTests = $true }
    & (Join-Path $root "build.ps1") @buildParameters
    if ($LASTEXITCODE -ne 0) { throw "No se pudo compilar OWCreator." }
}

if (-not (Test-Path -LiteralPath $app)) {
    throw "Falta dist\OWCreator.exe. Ejecuta build.ps1 -PackageFinal o usa -BuildApp."
}
if (-not (Test-Path -LiteralPath $guide)) {
    throw "Falta guia\index.html. El instalador incluye la guía completa."
}

$compilerCandidates = @()
$localCompiler = Join-Path $root "build-tools\Inno Setup 6\ISCC.exe"
$compilerCandidates += $localCompiler
if (${env:ProgramFiles(x86)}) {
    $compilerCandidates += Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"
}
if ($env:ProgramFiles) {
    $compilerCandidates += Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe"
}
$command = Get-Command iscc -ErrorAction SilentlyContinue
if ($command) { $compilerCandidates += $command.Source }
$compiler = $compilerCandidates |
    Where-Object { $_ -and (Test-Path -LiteralPath $_) } |
    Select-Object -First 1

if (-not $compiler) {
    $tools = Join-Path $root "build-tools"
    New-Item -ItemType Directory -Force -Path $tools | Out-Null
    $download = Join-Path $tools "innosetup-6.7.3.exe"
    $downloadUrl = "https://github.com/jrsoftware/issrc/releases/download/is-6_7_3/innosetup-6.7.3.exe"
    $expectedHash = "9C73C3BAE7ED48D44112A0F48E66742C00090BDB5BEF71D9D3C056C66E97B732"

    if (-not (Test-Path -LiteralPath $download) -or
        (Get-FileHash -Algorithm SHA256 -LiteralPath $download).Hash -ne $expectedHash) {
        Invoke-WebRequest -Uri $downloadUrl -OutFile $download
    }

    $actualHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $download).Hash
    if ($actualHash -ne $expectedHash) {
        throw "El SHA-256 del instalador de Inno Setup no coincide con la versión oficial."
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $download
    if ($signature.Status -ne "Valid" -or
        $signature.SignerCertificate.Subject -notmatch "Pyrsys B\.V\.") {
        throw "La firma digital de Inno Setup no pertenece al editor oficial."
    }

    $compilerDirectory = Split-Path -Parent $localCompiler
    $arguments = @(
        "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER",
        ('/DIR="{0}"' -f $compilerDirectory)
    )
    $installProcess = Start-Process -FilePath $download -ArgumentList $arguments `
        -WindowStyle Hidden -Wait -PassThru
    if ($installProcess.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $localCompiler)) {
        throw "No se pudo preparar el compilador de Inno Setup."
    }
    $compiler = $localCompiler

    if (-not $KeepCompilerInstaller) { Remove-Item -LiteralPath $download -Force }
}

New-Item -ItemType Directory -Force -Path $final | Out-Null
$script = Join-Path $root "installer.iss"
& $compiler "/O$final" "/FOWCreator-$version-Setup-x64" $script
if ($LASTEXITCODE -ne 0) { throw "Inno Setup no pudo compilar el instalador." }

$setup = Join-Path $final "OWCreator-$version-Setup-x64.exe"
if (-not (Test-Path -LiteralPath $setup)) {
    throw "No se generó el instalador esperado: $setup"
}

$signature = Get-AuthenticodeSignature -LiteralPath $setup
Write-Host "Instalador terminado: $setup" -ForegroundColor Green
Write-Host "Firma del instalador: $($signature.Status)" -ForegroundColor Yellow
if ($signature.Status -ne "Valid") {
    Write-Host "SmartScreen puede mostrar una advertencia porque esta versión gratuita no está firmada." -ForegroundColor Yellow
}
