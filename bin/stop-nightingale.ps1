[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$ports = @(8000, 5173)
$stopped = @()

foreach ($port in $ports) {
    $connections = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    foreach ($connection in $connections) {
        $process = Get-CimInstance Win32_Process -Filter ("ProcessId=" + $connection.OwningProcess) -ErrorAction SilentlyContinue
        if (-not $process) { continue }
        $command = [string]$process.CommandLine
        if ($command -match 'uvicorn' -or $command -match 'vite') {
            Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
            $stopped += ("port " + $port + " -> pid " + $process.ProcessId)
        }
    }
}

if ($stopped.Count -eq 0) {
    Write-Host 'Nightingale Archive is not running.'
}
else {
    Write-Host ('Stopped: ' + ($stopped -join '; '))
}
