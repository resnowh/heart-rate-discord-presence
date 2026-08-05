[CmdletBinding()]
param(
    [switch]$Clean,
    [switch]$Release
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$BuildName = if ($Release) { "HeartRateDiscordPresence" } else { "HeartRateDiscordPresence-Qt-Test" }

if (-not (Test-Path -LiteralPath $VenvPython)) {
    throw "Project virtual environment not found. Run: python -m venv .venv"
}

Set-Location -LiteralPath $ProjectRoot

if ($Release) {
    & $VenvPython "scripts\validate_release_identity.py"
    if ($LASTEXITCODE -ne 0) {
        throw "Formal release requires a bundled official Discord Application ID."
    }
}

$PythonBasePrefix = (& $VenvPython -c "import sys; print(sys.base_prefix)").Trim()
if ($LASTEXITCODE -ne 0 -or -not $PythonBasePrefix) {
    throw "Could not determine the Python base prefix."
}
$RuntimeBin = Join-Path $PythonBasePrefix "Library\bin"
$RuntimeDllNames = @(
    "liblzma.dll",
    "LIBBZ2.dll",
    "libmpdec-4.dll",
    "libcrypto-3-x64.dll",
    "libexpat.dll",
    "libssl-3-x64.dll",
    "ffi.dll"
)

$Arguments = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--onedir",
    "--windowed",
    "--name", $BuildName,
    "--paths", "src",
    "--collect-submodules", "pypresence",
    "--collect-all", "bleak",
    "--add-data", "src\heart_rate_presence\locales;heart_rate_presence\locales",
    "src\heart_rate_presence\ui_qt\application.py"
)

foreach ($DllName in $RuntimeDllNames) {
    $DllPath = Join-Path $RuntimeBin $DllName
    if (-not (Test-Path -LiteralPath $DllPath)) {
        throw "Required Python runtime DLL was not found: $DllPath"
    }
    $Arguments += @("--add-binary", "$DllPath;.")
}

if ($Clean) {
    $Arguments = @("-m", "PyInstaller", "--clean") + $Arguments[2..($Arguments.Length - 1)]
}

& $VenvPython @Arguments
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$OutputDirectory = Join-Path $ProjectRoot "dist\$BuildName"
$Executable = Join-Path $OutputDirectory "$BuildName.exe"
if (-not (Test-Path -LiteralPath $Executable)) {
    throw "PyInstaller completed but the expected executable was not found: $Executable"
}

$Files = Get-ChildItem -LiteralPath $OutputDirectory -Recurse -File
$TotalBytes = ($Files | Measure-Object -Property Length -Sum).Sum
$ExecutableFile = Get-Item -LiteralPath $Executable
$RequiredFiles = @(
    "$BuildName.exe",
    "_internal\PySide6\plugins\platforms\qwindows.dll",
    "_internal\heart_rate_presence\locales\zh-CN.json",
    "_internal\heart_rate_presence\locales\en.json",
    "_internal\heart_rate_presence\locales\ja.json"
)
$RequiredFiles += $RuntimeDllNames | ForEach-Object { "_internal\$_" }
foreach ($RelativePath in $RequiredFiles) {
    $RequiredPath = Join-Path $OutputDirectory $RelativePath
    if (-not (Test-Path -LiteralPath $RequiredPath)) {
        throw "Required packaged file was not found: $RequiredPath"
    }
}

Write-Host ("Build complete: {0}" -f $OutputDirectory)
Write-Host ("Executable: {0} ({1:N0} bytes)" -f $ExecutableFile.FullName, $ExecutableFile.Length)
Write-Host ("Package: {0:N0} files, {1:N0} bytes" -f $Files.Count, $TotalBytes)
