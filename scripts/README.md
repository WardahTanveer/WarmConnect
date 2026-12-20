
# WarmConnect Scripts

PowerShell scripts for local development, environment setup, and database management.

## Prerequisites

- Python and project virtual environment
- Project dependencies installed
- Docker Desktop with Docker Compose
- AWS SAM CLI

Redis and DynamoDB Local are started automatically through Docker Compose. No separate installation is required.

## Initial setup

Run these commands from the project root:

```powershell
.\scripts\create_env.ps1
```

This generates `.env` with local secrets and service configuration.

The SAM environment file is generated automatically whenever the local environment starts. You can also generate it manually:

```powershell
.\scripts\create_sam_env.ps1
```

## Start local development

```powershell
.\scripts\start_local.ps1
```

The script:

1. Checks the required tools and configuration.
2. Generates the SAM environment file.
3. Starts Redis and DynamoDB Local through Docker Compose.
4. Waits for both services to become ready.
5. Launches the SAM local API.

The API is available at:

`http://127.0.0.1:3000`

## Stop local development

Stop the SAM API using Ctrl+C, then run:

```powershell
.\scripts\stop_local.ps1
```

This stops Redis and DynamoDB Local without deleting their containers or persistent database data.

## Database persistence

DynamoDB Local stores its data in:

`infrastructure/database/data`

The data persists across container restarts.

Database table creation and seed data management remain handled by the existing Python modules:

- `backend/database/schema/tables.py`
- `backend/database/seed/seed_data.py`

## Secrets and local configuration

- `.env` contains local credentials and service configuration.
- `scripts/env.local.json` contains SAM-specific environment variables.
- Neither file should be committed to Git.
- Each developer should generate their own secrets.
