$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$adbPath = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
Push-Location $projectRoot
try {
    docker compose -f infrastructure/docker-compose.yml up -d api
    if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop, then retry.' }
    & $adbPath reverse tcp:8001 tcp:8001
    if ($LASTEXITCODE -ne 0) { throw 'Connect one USB-debugging phone and authorize this computer.' }
    Write-Output 'USB API connection restored. Use the debug APK built with -PtracebackApiBaseUrl=http://127.0.0.1:8001/.'
} finally { Pop-Location }
