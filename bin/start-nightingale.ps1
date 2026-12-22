[CmdletBinding()]
param(
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
$logs = Join-Path $root 'work\logs'
$siteUrl = 'http://127.0.0.1:5205/'

New-Item -ItemType Directory -Force -Path $logs | Out-Null

function Test-Port {
    param([int]$Port)
    $client = New-Object Net.Sockets.TcpClient
    try {
        $client.Connect('127.0.0.1', $Port)
        return $true
    }
    catch {
        return $false
    }
    finally {
        $client.Dispose()
    }
}

function Wait-Http {
    param([string]$Url, [int]$TimeoutSeconds)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
            if ($response.StatusCode -ge 200) {
                return $true
            }
        }
        catch {
            # Service is still starting.
        }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Show-Error {
    param([string]$Message)
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show(
        $Message,
        'Nightingale Archive',
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Warning
    ) | Out-Null
}

$startedBackend = $false
$startedFrontend = $false

if (-not (Test-Port 8206)) {
    $python = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $python) {
        $python = 'D:\Program Files\Python310\python.exe'
    }
    Start-Process -FilePath $python `
        -ArgumentList '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8206' `
        -WorkingDirectory $backend `
        -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs 'backend.out.log') `
        -RedirectStandardError (Join-Path $logs 'backend.err.log')
    $startedBackend = $true
}

if (-not (Test-Port 5205)) {
    Start-Process -FilePath 'cmd.exe' `
        -ArgumentList '/c', 'npm run dev -- --host 127.0.0.1' `
        -WorkingDirectory $frontend `
        -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs 'frontend.out.log') `
        -RedirectStandardError (Join-Path $logs 'frontend.err.log')
    $startedFrontend = $true
}

$backendReady = Wait-Http -Url 'http://127.0.0.1:8206/api/health' -TimeoutSeconds 90
$frontendReady = Wait-Http -Url $siteUrl -TimeoutSeconds 90

if (-not $backendReady -or -not $frontendReady) {
    $failed = @()
    if (-not $backendReady) { $failed += 'backend (port 8206)' }
    if (-not $frontendReady) { $failed += 'frontend (port 5205)' }
    Show-Error ("Could not start: " + ($failed -join ', ') + ".`n`nSee logs:`n" + $logs)
    exit 1
}

if (-not $NoBrowser) {
    $edge = $null
    foreach ($c in @(
        (Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'),
        (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe'),
        (Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\Application\msedge.exe')
    )) { if ($c -and (Test-Path -LiteralPath $c)) { $edge = $c; break } }
    if ($edge) { Start-Process -FilePath $edge -ArgumentList @($siteUrl) } else { Start-Process $siteUrl }
}

if ($startedBackend -or $startedFrontend) {
    Write-Host ("Nightingale Archive is running at " + $siteUrl)
}
