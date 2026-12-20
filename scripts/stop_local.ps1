
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

Write-Host "Stopping WarmConnect local services..." -ForegroundColor Cyan

docker compose stop

if ($LASTEXITCODE -ne 0) {
    throw "Could not stop local services."
}

Write-Host "Redis and DynamoDB stopped." -ForegroundColor Green
Write-Host "Persistent DynamoDB data has been preserved." -ForegroundColor Gray
