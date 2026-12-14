param([switch]$Reset)
$ErrorActionPreference = 'Stop'

$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$compose = Join-Path $repo 'infrastructure\docker-compose.qa.yml'
$qaRoot = Join-Path $env:LOCALAPPDATA 'TraceBackAI\local-qa'
$envFile = Join-Path $qaRoot 'compose.env'
$project = 'traceback-local-qa'

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker CLI was not found. Start Docker Desktop and run this script again.'
}
New-Item -ItemType Directory -Force -Path $qaRoot | Out-Null

if ($Reset -and (Test-Path -LiteralPath $envFile)) {
    docker compose --project-name $project --project-directory (Join-Path $repo 'infrastructure') --env-file $envFile --file $compose down --volumes --remove-orphans
    if ($LASTEXITCODE -ne 0) { throw 'Could not remove the prior isolated QA stack.' }
    Remove-Item -LiteralPath $envFile -Force
}

if (-not (Test-Path -LiteralPath $envFile)) {
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    function New-QaSecret([int]$Bytes) {
        $buffer = New-Object byte[] $Bytes
        $rng.GetBytes($buffer)
        return [BitConverter]::ToString($buffer).Replace('-', '')
    }
    $lines = @(
        "TB_QA_DB_PASSWORD=$(New-QaSecret 32)"
        "TB_QA_OTP_PEPPER=$(New-QaSecret 32)"
        "TB_QA_TOKEN_SIGNING_KEY=$(New-QaSecret 48)"
        "TB_QA_DEVICE_DATA_KEY=$(New-QaSecret 32)"
    )
    [System.IO.File]::WriteAllLines($envFile, $lines, [System.Text.UTF8Encoding]::new($false))
    $rng.Dispose()
    $currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    & icacls.exe $envFile /inheritance:r /grant:r "$currentUser`:(R,W)" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not restrict permissions on the local QA secret file.' }
}

docker compose --project-name $project --project-directory (Join-Path $repo 'infrastructure') --env-file $envFile --file $compose up -d --build
if ($LASTEXITCODE -ne 0) { throw 'Local QA Compose stack failed to start.' }

$ready = $false
$curl = Join-Path $env:WINDIR 'System32\curl.exe'
for ($attempt = 0; $attempt -lt 40; $attempt++) {
    & $curl --fail --silent --show-error --max-time 2 'http://127.0.0.1:8102/health/ready' | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $ready) { throw 'QA API did not become ready on 127.0.0.1:8102. Inspect only the isolated project with docker compose logs api migrate db redis.' }

Write-Host 'Local QA API is ready at http://127.0.0.1:8102. Database and Redis are internal-only and temporary.'
Write-Host 'Use: adb reverse tcp:8102 tcp:8102; then install the separate QA APK.'
Write-Host 'To erase only this disposable stack and its data, run: .\scripts\start_local_qa.ps1 -Reset'
