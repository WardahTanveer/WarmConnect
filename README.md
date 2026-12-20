# WarmConnect

### Need-First Winter Relief & Resource Coordination Platform

WarmConnect is a winter-relief coordination platform that connects verified assistance needs with available resources and coordinates their delivery to the people who need them.

The platform brings reporters, shelters, collection centres, volunteers and administrators together through a unified workflow—from reporting a need and allocating resources to coordinating deliveries and confirming receipt.

## Team Members

- [Abida Argawan](https://github.com/aby-TT) — @aby-TT
- [Mohd Aaqib](https://github.com/aamirkid1) — @aamirkid1
- [Wardah Tanveer](https://github.com/WardahTanveer) — @WardahTanveer

## Core Workflow

1. **Report a need:** Reporters submit assistance reports describing winter-relief requirements.
2. **Verify and approve:** Administrators review reports and approve eligible requests.
3. **Create shelter requests:** Shelters convert approved reports into resource requests or create requests independently.
4. **Manage and allocate inventory:** Collection centres maintain inventory and allocate available resources against shelter demand.
5. **Coordinate deliveries:** Collection centres group compatible allocations into deliveries, which volunteers can claim and transport.
6. **Track deliveries:** Relevant users can view delivery details, allocation information, source and destination details, and live location when available.
7. **Confirm receipt:** Shelters generate one-time confirmation OTPs, which assigned volunteers submit to complete delivery confirmation.

## Application Roles

| Role | Main responsibilities |
|---|---|
| Reporter | Submit and manage assistance reports |
| Shelter | Manage shelter requests and confirm receipt of deliveries |
| Collection Centre | Manage inventory, match requests and coordinate deliveries |
| Volunteer | Claim deliveries, manage delivery progress and submit receipt OTPs |
| Admin | Review reports, manage users and monitor platform activity |

## Key Features

- Role-based registration, authentication and authorization.
- JWT-based authentication and account activation controls.
- Assistance report submission and administrative approval.
- Shelter request creation and approved-report conversion.
- Collection centre inventory management.
- Inventory matching and allocation with quantity tracking.
- Delivery creation and allocation-to-delivery mapping.
- Volunteer delivery claiming, release, pickup and transit workflows.
- Live volunteer location updates.
- Shared delivery details with role-based access.
- Redis-backed, one-time OTP receipt confirmation.
- Atomic database operations for critical allocation, inventory and delivery updates.

## Technology Stack

### Frontend
- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui

### Backend
- Python
- AWS Lambda
- Amazon API Gateway
- Amazon DynamoDB

### Infrastructure and Supporting Services
- AWS SAM
- Amazon Cognito (infrastructure integration)
- Amazon EventBridge
- Amazon S3 (optional)
- Docker Compose
- DynamoDB Local
- Redis

## Project Structure

```text
WarmConnect/
├── frontend/          # Next.js application
├── backend/           # Python backend and Lambda functions
├── infrastructure/    # AWS SAM templates and local database data
├── scripts/           # Local development and setup scripts
├── docs/              # Project documentation
├── docker-compose.yml # Local Redis and DynamoDB services
├── requirements.txt   # Python dependencies
└── run_all_tests.py   # Centralized backend test runner
```

## Local Development Setup

### Prerequisites

- Python and pip
- Node.js and npm
- Docker Desktop with Docker Compose
- AWS SAM CLI
- AWS CLI

### 1. Clone the repository

```powershell
git clone https://github.com/WardahTanveer/WarmConnect.git
cd WarmConnect
```

### 2. Install backend dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure the local environment

Generate the local environment file and development secrets:

```powershell
.\scripts\create_env.ps1
```

The setup generates the root `.env` file. SAM-specific environment variables are generated automatically when the local development environment starts.

### 4. Start local infrastructure and the backend API

```powershell
.\scripts\start_local.ps1
```

The startup script prepares the SAM environment, starts Redis and DynamoDB Local, checks service readiness, builds the Lambda functions and launches the local API.

The local API is available at:

`http://127.0.0.1:3001`

### 5. Initialize the database

In a separate terminal, reset the local database if required:

```powershell
python -m backend.database.reset_database
```

Confirm the destructive operation when prompted, then seed application data:

```powershell
python -m backend.database.seed.seed_data
```

Admin account creation is handled separately.

**Warning:** Database reset deletes the existing application tables and their data. Only run it when a fresh database is intended.

### 6. Start the frontend

From the frontend directory:

```powershell
cd frontend
npm install
npm run dev
```

Use the frontend development URL printed by Next.js.

### 7. Stop local infrastructure

Stop the SAM API using `Ctrl+C` in its terminal, then run:

```powershell
.\scripts\stop_local.ps1
```

This stops the local Redis and DynamoDB services while preserving their persistent data.

## Backend Testing

A centralized test runner executes the registered backend test suites:

```powershell
python run_all_tests.py
```

The latest recorded verification on **20 December 2026**:

- Test modules executed: 9
- Test modules passed: 9
- Test modules failed: 0

All nine registered backend test modules passed.

Run the test suite after backend modifications to check for regressions.

## Project Documentation

Detailed development and handover information is maintained separately.

Refer to the `docs/` directory for:

- Database schema and relationships.
- Seed data and database setup.
- Backend implementation details.
- API and infrastructure configuration.
- Environment variables and local development scripts.
- Testing information and development handover notes.

## Current Project Status

<ins>Core application development and frontend integration completed.</ins>

- [x] Database schema and seed structure
- [x] Authentication and role-based authorization
- [x] Reporter workflows
- [x] Shelter request management
- [x] Collection centre inventory and allocation workflows
- [x] Volunteer delivery workflows
- [x] Delivery tracking and role-based delivery visibility
- [x] OTP-based delivery receipt confirmation
- [x] Frontend integration across application roles
- [x] Backend test suite verification

The platform supports the complete assistance-to-delivery workflow, including confirmation of receipt by the destination shelter.

Further work may include deployment configuration, production hardening, additional testing and future feature enhancements.

---

*WarmConnect — Connecting winter-relief needs with the resources and people ready to help.*