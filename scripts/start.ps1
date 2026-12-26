# Build the image and start the app container on http://localhost:8000
$ErrorActionPreference = "Continue"

Set-Location (Join-Path $PSScriptRoot "..")
$Name = "pm-mvp"
$Port = 8000

docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker is not running. Start Docker Desktop and try again."
    exit 1
}

New-Item -ItemType Directory -Force -Path data | Out-Null
docker rm -f $Name *> $null
docker build -t $Name .
if ($LASTEXITCODE -ne 0) { Write-Error "docker build failed"; exit 1 }

$DataPath = (Resolve-Path data).Path
$EnvArgs = @()
if (Test-Path .env) { $EnvArgs = @("--env-file", ".env") }
docker run -d --name $Name -p "${Port}:8000" -v "${DataPath}:/app/data" @EnvArgs $Name | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Error "docker run failed"; exit 1 }

for ($i = 0; $i -lt 30; $i++) {
    try {
        Invoke-RestMethod -Uri "http://localhost:$Port/api/hello" -TimeoutSec 2 | Out-Null
        Write-Host "Running at http://localhost:$Port"
        exit 0
    } catch {
        Start-Sleep -Seconds 1
    }
}

Write-Host "Server did not become healthy. Logs:"
docker logs $Name
exit 1
