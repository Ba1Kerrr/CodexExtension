#Requires -Version 7.0
param(
    [switch]$PrepareOnly,
    [switch]$SkipNavicat
)

$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) {
    & py -3.13 -m venv (Join-Path $PSScriptRoot '.venv')
    if ($LASTEXITCODE) { throw 'Creating the venv failed. Install Python 3.13 with py install 3.13.' }
}
& $python -X utf8 -m pip --disable-pip-version-check install -q -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE) { throw 'Installing Python dependencies failed.' }
$configure = @(Join-Path $PSScriptRoot 'configure.py')
if (!$PrepareOnly) { $configure += @('--register', '--shortcuts') }
& $python @configure
if ($LASTEXITCODE) { throw 'Preparing local MCP configuration failed.' }
if (!$SkipNavicat) {
    & (Join-Path $PSScriptRoot 'Import-Navicat.ps1')
}
if ($PrepareOnly) { return }

$pythonw = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
$launcher = Join-Path $PSScriptRoot 'launcher.py'
Start-Process -FilePath $pythonw -ArgumentList ('"' + $launcher + '" --stay') -WindowStyle Hidden
