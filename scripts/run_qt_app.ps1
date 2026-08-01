$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Virtual environment not found. Create .venv and install the qt and ble extras."
}

$env:PYTHONPATH = Join-Path $projectRoot "src"
& $python -m heart_rate_presence.ui_qt.application

