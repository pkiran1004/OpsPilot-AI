param([switch]$Native)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not (Test-Path .env)) {
    $bytes = New-Object byte[] 48
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $secret = [Convert]::ToBase64String($bytes)
    (Get-Content .env.example -Raw).Replace('OPSPILOT_JWT_SECRET=', "OPSPILOT_JWT_SECRET=$secret") | Set-Content -Encoding ascii .env
}
if (-not (Select-String -Path .env -Pattern '^OPSPILOT_JWT_SECRET=.{32,}$' -Quiet)) {
    throw 'Set OPSPILOT_JWT_SECRET to a secure random value (32+ characters) in .env before continuing.'
}
if ($Native) {
    if (-not (Test-Path .venv/Scripts/python.exe)) { python -m venv .venv; if ($LASTEXITCODE) { throw 'venv failed' } }
    & .venv/Scripts/python.exe -m pip install -r requirements-dev.txt
    if ($LASTEXITCODE) { throw 'Python install failed' }
    Push-Location frontend/react-app
    try { npm ci; if ($LASTEXITCODE) { throw 'npm ci failed' }; npm run build; if ($LASTEXITCODE) { throw 'UI build failed' } } finally { Pop-Location }
    Write-Host 'Create an admin: .\.venv\Scripts\python.exe -m backend.create_admin'
    Write-Host 'Start: .\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8005'
} else {
    docker compose build --pull
    if ($LASTEXITCODE) { throw 'Compose build failed' }
    docker compose up -d --wait
    if ($LASTEXITCODE) { throw 'Compose startup failed; run docker compose logs api' }
    Write-Host 'Create an admin once: docker compose exec api python -m backend.create_admin'
    $endpoint = docker compose port api 8000
    if ($LASTEXITCODE) { throw 'Cannot determine dashboard port' }
    Write-Host "Dashboard: http://$endpoint/ui/"
}
