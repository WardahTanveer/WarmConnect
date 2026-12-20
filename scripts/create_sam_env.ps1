
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $projectRoot ".env"
$outputPath = Join-Path $PSScriptRoot "env.local.json"

if (-not (Test-Path $envPath)) {
    throw ".env not found. Run scripts/create_env.ps1 first."
}

$envValues = @{}

Get-Content $envPath | ForEach-Object {
    if ($_ -match '^([^#=]+)=(.*)$') {
        $envValues[$matches[1]] = $matches[2]
    }
}

$required = @(
    "WARMCONNECT_JWT_SECRET",
    "WARMCONNECT_OTP_SECRET",
    "REDIS_URL",
    "DYNAMODB_ENDPOINT"
)

foreach ($name in $required) {
    if (-not $envValues[$name]) {
        throw "Missing required environment variable: $name"
    }
}

if ($envValues["WARMCONNECT_OTP_SECRET"].Length -lt 32) {
    throw "WARMCONNECT_OTP_SECRET must contain at least 32 characters."
}

$functionEnv = @{
    DYNAMODB_ENDPOINT = $envValues["DYNAMODB_ENDPOINT"] -replace 'localhost|127\.0\.0\.1', 'host.docker.internal'
    REDIS_URL = $envValues["REDIS_URL"] -replace 'localhost|127\.0\.0\.1', 'host.docker.internal'
    WARMCONNECT_JWT_SECRET = $envValues["WARMCONNECT_JWT_SECRET"]
    WARMCONNECT_OTP_SECRET = $envValues["WARMCONNECT_OTP_SECRET"]
}

$samEnv = @{
    AuthFunction = $functionEnv
    ShelterRequestsFunction = $functionEnv
    InventoryFunction = $functionEnv
    AllocationsFunction = $functionEnv
    VolunteerFunction = $functionEnv
    DeliveriesFunction = $functionEnv
    ReportsFunction = $functionEnv
    AdminFunction = $functionEnv
}

$json = $samEnv | ConvertTo-Json -Depth 5

[System.IO.File]::WriteAllText(
    $outputPath,
    $json,
    [System.Text.UTF8Encoding]::new($false)
)

Write-Host "SAM environment file generated." -ForegroundColor Green
Write-Host "Secrets were read from .env and were not printed."
