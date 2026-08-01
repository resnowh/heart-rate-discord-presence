[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $VenvPython)) {
    throw "Project virtual environment not found. Run: python -m venv .venv"
}

Set-Location -LiteralPath $ProjectRoot
& $VenvPython -m pytest
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

& $VenvPython -m ruff check .
exit $LASTEXITCODE
