[CmdletBinding()]
param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $VenvPython)) {
    throw "Project virtual environment not found. Run: python -m venv .venv"
}

Set-Location -LiteralPath $ProjectRoot

$Arguments = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--onefile",
    "--windowed",
    "--name", "HeartRateDiscordPresence",
    "--paths", "src",
    "--collect-submodules", "pypresence",
    "--collect-data", "heart_rate_presence.locales",
    "src\heart_rate_presence\__main__.py"
)

if ($Clean) {
    $Arguments = @("-m", "PyInstaller", "--clean") + $Arguments[2..($Arguments.Length - 1)]
}

& $VenvPython @Arguments
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$Executable = Join-Path $ProjectRoot "dist\HeartRateDiscordPresence.exe"
if (-not (Test-Path -LiteralPath $Executable)) {
    throw "PyInstaller completed but the expected executable was not found: $Executable"
}

$File = Get-Item -LiteralPath $Executable
Write-Host ("Build complete: {0} ({1:N0} bytes)" -f $File.FullName, $File.Length)
