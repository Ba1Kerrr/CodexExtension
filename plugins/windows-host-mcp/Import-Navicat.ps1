param([string]$Destination = (Join-Path $PSScriptRoot 'connections.json'))

$ErrorActionPreference = 'Stop'
$groups = [ordered]@{
    Navicat = 'mysql'
    NavicatMARIADB = 'mariadb'
    NavicatPG = 'postgresql'
    NavicatSQLite = 'sqlite'
    NavicatMSSQL = 'mssql'
    NavicatOra = 'oracle'
    NavicatMONGODB = 'mongodb'
    NavicatREDIS = 'redis'
}
$base = 'HKCU:\Software\PremiumSoft'
$result = if (Test-Path -LiteralPath $Destination) {
    Get-Content -LiteralPath $Destination -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable
} else { [ordered]@{} }
$count = 0
foreach ($group in $groups.Keys) {
    $servers = Join-Path (Join-Path $base $group) 'Servers'
    if (!(Test-Path -LiteralPath $servers)) { continue }
    foreach ($key in Get-ChildItem -LiteralPath $servers) {
        $engine = $groups[$group]
        $name = "navicat/$engine/$($key.PSChildName)"
        if ($result.Contains($name)) { continue }
        $profile = [ordered]@{ engine = $engine; enabled = $false }
        $fields = [ordered]@{
            Host = 'host'
            Port = 'port'
            InitialDatabase = 'database'
            UserName = 'username'
        }
        if ($engine -eq 'sqlite') { $fields = @{ DatabaseFile = 'path' } }
        if ($engine -eq 'oracle') { $fields.ServiceName = 'database' }
        foreach ($field in $fields.Keys) {
            $value = $key.GetValue($field)
            if ($null -ne $value -and "$value" -ne '') { $profile[$fields[$field]] = $value }
        }
        if ($engine -ne 'sqlite' -and $profile.username) {
            $hash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData(
                [Text.Encoding]::UTF8.GetBytes($name))).Substring(0, 12)
            $profile.password_env = "HOST_MCP_NAVICAT_${hash}_PASSWORD"
        }
        $result[$name] = $profile
        $count++
    }
}
if ($count -gt 0) {
    $temp = "$Destination.$([guid]::NewGuid().ToString('N')).tmp"
    try {
        $result | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $temp -Encoding utf8NoBOM
        [IO.File]::Move($temp, $Destination, $true)
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
    }
}
Write-Output "Imported profiles: $count"
