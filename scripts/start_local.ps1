$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

Write-Host "Starting WarmConnect local environment..." -ForegroundColor Cyan

# Check prerequisites
foreach ($command in @("docker", "sam", "aws")) {
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) {
        throw "$command was not found."
    }
}

if (-not (Test-Path ".env")) {
    throw ".env not found. Run scripts/create_env.ps1 first."
}

if (-not (Test-Path "infrastructure/template.local.yaml")) {
    throw "Local SAM template was not found."
}

# Generate the SAM environment file from the latest .env
Write-Host "Generating SAM environment file..."
& "$PSScriptRoot/create_sam_env.ps1"

if (-not (Test-Path "scripts/env.local.json")) {
    throw "SAM environment file generation failed."
}

# Start Redis and DynamoDB
Write-Host "Starting Redis and DynamoDB..." -ForegroundColor Cyan

docker compose up -d

if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose could not start the services."
}

# Wait for Redis
Write-Host "Waiting for Redis..."
$redisReady = $false

for ($i = 0; $i -lt 30; $i++) {
    docker exec warmconnect-redis redis-cli ping 2>$null | Out-Null

    if ($LASTEXITCODE -eq 0) {
        $redisReady = $true
        break
    }

    Start-Sleep -Seconds 2
}

if (-not $redisReady) {
    throw "Redis did not become ready."
}

Write-Host "Redis is ready." -ForegroundColor Green

# Wait for DynamoDB Local
Write-Host "Waiting for DynamoDB Local..."
$dynamodbReady = $false

# Save existing AWS credentials
$previousAccessKey = $env:AWS_ACCESS_KEY_ID
$previousSecretKey = $env:AWS_SECRET_ACCESS_KEY
$previousSessionToken = $env:AWS_SESSION_TOKEN

try {
    # DynamoDB Local does not require real AWS credentials.
    # Use temporary dummy credentials for the local readiness check.
    $env:AWS_ACCESS_KEY_ID = "local"
    $env:AWS_SECRET_ACCESS_KEY = "local"
    Remove-Item Env:AWS_SESSION_TOKEN -ErrorAction SilentlyContinue

    for ($i = 0; $i -lt 30; $i++) {
        aws dynamodb list-tables `
            --endpoint-url http://localhost:8000 `
            --region ap-south-1 `
            --no-cli-pager 2>$null | Out-Null

        if ($LASTEXITCODE -eq 0) {
            $dynamodbReady = $true
            break
        }

        Start-Sleep -Seconds 2
    }

    if (-not $dynamodbReady) {
        throw "DynamoDB Local did not become ready. Check Docker logs."
    }
}
finally {
    # Restore original AWS credentials
    if ($null -eq $previousAccessKey) {
        Remove-Item Env:AWS_ACCESS_KEY_ID -ErrorAction SilentlyContinue
    }
    else {
        $env:AWS_ACCESS_KEY_ID = $previousAccessKey
    }

    if ($null -eq $previousSecretKey) {
        Remove-Item Env:AWS_SECRET_ACCESS_KEY -ErrorAction SilentlyContinue
    }
    else {
        $env:AWS_SECRET_ACCESS_KEY = $previousSecretKey
    }

    if ($null -eq $previousSessionToken) {
        Remove-Item Env:AWS_SESSION_TOKEN -ErrorAction SilentlyContinue
    }
    else {
        $env:AWS_SESSION_TOKEN = $previousSessionToken
    }
}

Write-Host "DynamoDB Local is ready." -ForegroundColor Green

# Build SAM functions
Write-Host ""
Write-Host "Building WarmConnect Lambda functions..." -ForegroundColor Cyan

sam build --template-file infrastructure/template.local.yaml

if ($LASTEXITCODE -ne 0) {
    throw "SAM build failed. API startup cancelled."
}

Write-Host "SAM build completed." -ForegroundColor Green

# Launch SAM using the built template
Write-Host ""
Write-Host "All local services are ready." -ForegroundColor Green
Write-Host "Starting WarmConnect API..." -ForegroundColor Cyan

sam local start-api `
    --template-file .aws-sam/build/template.yaml `
    --env-vars scripts/env.local.json `
    --port 3001 `
    --region ap-south-1