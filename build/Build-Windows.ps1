#Requires -Version 7.0
param(
    [ValidatePattern('^\d+\.\d+\.\d+$')][string]$Version = '0.1.0',
    [string]$Python = 'python',
    [string]$Compiler
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$plugin = Join-Path $root 'plugins\windows-host-mcp'
$output = Join-Path $root 'dist'
if (!$Compiler) { $Compiler = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source }
if (!$Compiler) {
    $Compiler = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe") |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (!$Compiler) { throw 'Inno Setup 6 compiler (ISCC.exe) is required.' }
$pythonVersion = & $Python -c 'import platform,sys; assert sys.version_info[:2] == (3,13) and platform.machine().lower() == "amd64"; print(platform.python_version())'
if ($LASTEXITCODE) { throw 'Python 3.13 x64 is required.' }

$tempRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$stage = [IO.Directory]::CreateTempSubdirectory('codex-extension-').FullName
try {
    $archive = Join-Path $stage 'python.zip'
    $runtime = Join-Path $stage 'runtime'
    Invoke-WebRequest "https://www.python.org/ftp/python/$pythonVersion/python-$pythonVersion-embed-amd64.zip" -OutFile $archive
    Expand-Archive -Path $archive -DestinationPath $runtime
    Add-Content -LiteralPath (Join-Path $runtime 'python313._pth') -Encoding ascii -Value @('..\..', 'Lib\site-packages', 'import site')
    & $Python -X utf8 -m pip --disable-pip-version-check install --only-binary=:all: --quiet --target (Join-Path $runtime 'Lib\site-packages') -r (Join-Path $plugin 'requirements.txt')
    if ($LASTEXITCODE) { throw 'Installing build dependencies failed.' }
    & (Join-Path $runtime 'python.exe') -c 'import dotenv,mcp,uvicorn,psutil,win32api,win32ts,psycopg,pymysql,pyodbc,oracledb,pymongo,redis'
    if ($LASTEXITCODE) { throw 'Bundled Python dependency check failed.' }
    New-Item -ItemType Directory -Force -Path $output | Out-Null
    & $Compiler "/DVersion=$Version" "/DPluginDir=$plugin" "/DRuntimeDir=$runtime" "/O$output" (Join-Path $PSScriptRoot 'WindowsHostMCP.iss')
    if ($LASTEXITCODE) { throw 'Compiling Windows installer failed.' }
} finally {
    $resolved = (Resolve-Path -LiteralPath $stage).ProviderPath
    if ([IO.Path]::GetDirectoryName($resolved) -eq $tempRoot.TrimEnd('\') -and
        (Split-Path -Leaf $resolved) -like 'codex-extension-*') {
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
