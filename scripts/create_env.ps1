
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $projectRoot ".env"

Write-Host "WarmConnect environment setup" -ForegroundColor Cyan

$existingValues = @{}

if (Test-Path $envPath) {
    Get-Content $envPath | ForEach-Object {
        if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
            $existingValues[$matches[1]] = $matches[2]
        }
    }
}

function New-SecureSecret {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()

    try {
        $rng.GetBytes($bytes)
        return [Convert]::ToBase64String($bytes)
    }
    finally {
        $rng.Dispose()
    }
}

$jwtSecret = $existingValues["WARMCONNECT_JWT_SECRET"]
if (-not $jwtSecret) {
    $jwtSecret = New-SecureSecret
}

$otpSecret = $existingValues["WARMCONNECT_OTP_SECRET"]
if (-not $otpSecret) {
    $otpSecret = New-SecureSecret
}

$redisUrl = $existingValues["REDIS_URL"]
if (-not $redisUrl) {
    $redisUrl = "redis://localhost:6379/0"
}

$dynamodbEndpoint = $existingValues["DYNAMODB_ENDPOINT"]
if (-not $dynamodbEndpoint) {
    $dynamodbEndpoint = "http://localhost:8000"
}

@"
WARMCONNECT_JWT_SECRET=$jwtSecret
WARMCONNECT_OTP_SECRET=$otpSecret
REDIS_URL=$redisUrl
DYNAMODB_ENDPOINT=$dynamodbEndpoint
"@ | Set-Content -Path $envPath -Encoding utf8

Write-Host ".env created successfully." -ForegroundColor Green
Write-Host "Existing secrets were preserved where available."
