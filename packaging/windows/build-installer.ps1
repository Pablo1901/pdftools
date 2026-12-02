<#
.SYNOPSIS
    Builds the PDF Tools Windows installer (PDFTools-Setup-<version>.exe).

.DESCRIPTION
    Installs the runtime and build dependencies, freezes the app with
    PyInstaller, then compiles packaging\windows\PDFTools.iss with Inno Setup.
    Run it from anywhere; paths are resolved from the repository.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File packaging\windows\build-installer.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File packaging\windows\build-installer.ps1 -Python "C:\Python312\python.exe"
#>
[CmdletBinding()]
param(
    [string]$Python = ""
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
if (-not $version) {
    throw "Could not read pdftools.__version__."
}

& $pythonExe @pythonArgs -m PyInstaller --noconfirm --clean packaging\PDFTools.spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE."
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
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup failed with exit code $LASTEXITCODE."
}

$installer = Join-Path $repo "dist\PDFTools-Setup-$version.exe"
if (-not (Test-Path $installer)) {
    throw "The installer was not written to $installer."
}
Write-Host ""
Write-Host "Installer ready: $installer"
