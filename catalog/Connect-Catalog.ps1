#Requires -Version 5.1
param(
    [ValidateSet('dev', 'main')][string]$Branch = 'dev',
    [switch]$EnableAutoSync,
    [switch]$DisableAutoSync
)

$ErrorActionPreference = 'Stop'
$taskName = 'CodexExtension Marketplace Sync'
if ($EnableAutoSync -and $DisableAutoSync) {
    throw 'Choose either EnableAutoSync or DisableAutoSync.'
}
if ($DisableAutoSync) {
    if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    }
    return
}

$codex = Get-Command codex.exe -ErrorAction SilentlyContinue
if (!$codex) { throw 'Codex CLI is required.' }
& $codex.Source plugin marketplace add 'Ba1Kerrr/CodexExtension' --ref $Branch
if ($LASTEXITCODE) { throw 'Could not connect the Codex marketplace.' }

if ($EnableAutoSync) {
    $refresh = {
        $ErrorActionPreference = 'Stop'
        $codex = Get-Command codex.exe -ErrorAction SilentlyContinue
        if ($codex) {
            $binary = $codex.Source
        } else {
            $package = Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1
            if (!$package) { exit 1 }
            $binary = Join-Path $package.InstallLocation 'app\resources\codex.exe'
            if (!(Test-Path -LiteralPath $binary)) { exit 1 }
        }
        & $binary plugin marketplace upgrade codex-extension
        exit $LASTEXITCODE
    }.ToString()
    if ($env:CODEX_HOME) {
        $homePath = $env:CODEX_HOME.Replace("'", "''")
        $refresh = '$env:CODEX_HOME = ''' + $homePath + "'" + [Environment]::NewLine + $refresh
    }
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($refresh))
    $powershell = Join-Path ([Environment]::SystemDirectory) 'WindowsPowerShell\v1.0\powershell.exe'
    $action = New-ScheduledTaskAction -Execute $powershell -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand $encoded"
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $triggers = @(
        (New-ScheduledTaskTrigger -AtLogOn -User $sid)
        (New-ScheduledTaskTrigger -Daily -At ([datetime]::Today.AddHours(9)))
    )
    $principal = New-ScheduledTaskPrincipal -UserId $sid -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $triggers -Principal $principal -Settings $settings -Force | Out-Null
}
