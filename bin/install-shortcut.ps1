[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $root 'bin\start-nightingale.ps1'
$icon = Join-Path $root 'bin\identityv.ico'
$desktop = [Environment]::GetFolderPath('Desktop')
$shortcut = Join-Path $desktop '夜莺档案.lnk'

if (-not (Test-Path $launcher)) {
    throw "Launcher not found: $launcher"
}

$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($shortcut)
$link.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$link.Arguments = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $launcher + '"'
$link.WorkingDirectory = $root
$link.IconLocation = $icon + ',0'
$link.Description = '启动夜莺档案：FastAPI 后端 8000 + Vite 前端 5173'
$link.WindowStyle = 1
$link.Save()

Write-Host ('Shortcut created: ' + $shortcut)
