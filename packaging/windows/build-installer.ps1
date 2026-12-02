<#
.SYNOPSIS
    Builds the PDF Tools Windows installer (PDFTools-Setup-<version>.exe).

.DESCRIPTION
    Installs the runtime and build dependencies, freezes the app with
    PyInstaller, checks the bundle, starts the frozen app offscreen with a PDF,
    then compiles packaging\windows\PDFTools.iss with Inno Setup. This is the
    same path the Windows CI workflow runs.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File packaging\windows\build-installer.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File packaging\windows\build-installer.ps1 -Python "C:\Python312\python.exe"

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File packaging\windows\build-installer.ps1 -SkipSmokeTest
#>
[CmdletBinding()]
param(
    [string]$Python = "",
    [switch]$SkipSmokeTest
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repo

if ($Python) {
    $pythonExe = $Python
    $pythonArgs = @()
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonExe = "py"
    $pythonArgs = @("-3.12")
} else {
    $pythonExe = "python"
    $pythonArgs = @()
}

Write-Host "Using Python:" (& $pythonExe @pythonArgs -c "import sys; print(sys.executable)")
& $pythonExe @pythonArgs -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip could not upgrade itself." }
& $pythonExe @pythonArgs -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "pip could not install requirements-build.txt." }

$version = (& $pythonExe @pythonArgs -c "import pdftools; print(pdftools.__version__)").Trim()
if (-not $version) { throw "Could not read pdftools.__version__." }
Write-Host "Building PDF Tools $version"

& $pythonExe @pythonArgs -m PyInstaller --noconfirm --clean packaging\PDFTools.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE." }

$bundle = Join-Path $repo "dist\PDF Tools"
$exe = Join-Path $bundle "PDF Tools.exe"
$internal = Join-Path $bundle "_internal"
if (-not (Test-Path $exe)) { throw "PyInstaller did not write $exe." }

$required = @(
    "pdftools\ui\qml\main.qml",
    "pdftools\assets\fonts\Inter.ttf",
    "docx\templates\default.docx",
    "pptx\templates\default.pptx"
)
foreach ($relative in $required) {
    if (-not (Test-Path (Join-Path $internal $relative))) {
        throw "The frozen app is missing $relative."
    }
}

$qmlDirs = @(
    "PySide6\Qt\qml\QtQuick\Controls\FluentWinUI3",
    "PySide6\qml\QtQuick\Controls\FluentWinUI3"
) | Where-Object { Test-Path (Join-Path $internal $_) }
if (-not $qmlDirs) { throw "The Qt Quick Controls modules were not bundled." }

if (-not $SkipSmokeTest) {
    $pdf = Join-Path $repo "smoke.pdf"
    & $pythonExe @pythonArgs -c "import pymupdf; d = pymupdf.open(); p = d.new_page(width=595, height=842); p.insert_text((72, 96), 'PDF Tools smoke test', fontsize=20); d.save('smoke.pdf')"
    if ($LASTEXITCODE -ne 0) { throw "Could not write the smoke-test PDF." }

    $previousPlatform = $env:QT_QPA_PLATFORM
    $previousBackend = $env:QT_QUICK_BACKEND
    $env:QT_QPA_PLATFORM = "offscreen"
    $env:QT_QUICK_BACKEND = "software"
    try {
        $process = Start-Process -FilePath $exe -ArgumentList "`"$pdf`"" -PassThru
        Start-Sleep -Seconds 12
        if ($process.HasExited) {
            throw "The frozen app exited during startup with code $($process.ExitCode)."
        }
        Stop-Process -Id $process.Id -Force
        Write-Host "The frozen app started, opened a PDF and kept its event loop alive."
    } finally {
        $env:QT_QPA_PLATFORM = $previousPlatform
        $env:QT_QUICK_BACKEND = $previousBackend
        Remove-Item $pdf -ErrorAction SilentlyContinue
    }
}

$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) {
    $command = Get-Command iscc -ErrorAction SilentlyContinue
    if ($command) { $iscc = $command.Source }
}
if (-not (Test-Path $iscc)) {
    throw "Inno Setup 6 was not found. Install it with: winget install -e --id JRSoftware.InnoSetup"
}

& $iscc "/DAppVersion=$version" "packaging\windows\PDFTools.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed with exit code $LASTEXITCODE." }

$installer = Join-Path $repo "dist\PDFTools-Setup-$version.exe"
if (-not (Test-Path $installer)) { throw "The installer was not written to $installer." }
Write-Host ""
Write-Host "Installer ready: $installer"
