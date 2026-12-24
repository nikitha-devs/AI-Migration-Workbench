# AI-Assisted Data Migration & Reconciliation Workbench

## Overview

AI-Assisted Data Migration & Reconciliation Workbench is a Python Full-Stack project designed to help accountants identify data-quality issues and discrepancies when migrating General Ledger (GL) journal entries between accounting systems.

The application aims to process source and target CSV files, validate financial records, map accounts, compare journal entries and generate reconciliation reports.

The project follows a deterministic validation approach, with AI-assisted mapping suggestions and human review planned as additional capabilities.

## Problem Statement

Financial data migrations between accounting systems can introduce several problems:

- Missing or duplicate journal entries.
- Debit and credit mismatches.
- Incorrect account mappings.
- Invalid dates and financial amounts.
- Differences between source and target records.
- Inconsistent CSV column structures.

Identifying these problems manually can be time-consuming and error-prone.

This project aims to provide a structured workflow for detecting, validating and reporting migration discrepancies.

## Project Scope

The initial version focuses on General Ledger journal entries using synthetic financial datasets.

Key design decisions:

- Source and target CSV files are used for migration comparison.
- Python `Decimal` is used for financial calculations.
- Account mappings require manual confirmation.
- Deterministic validation takes priority over AI suggestions.
- Multiple currencies are supported without automatic currency conversion.
- Financial records are never automatically corrected or deleted.
- An accountant remains the final reviewer.

## Planned Features

- Upload source and target CSV files.
- Map different CSV column names into a common schema.
- Validate journal entries using deterministic rules.
- Perform document-level and account-level reconciliation.
- Identify missing records, duplicate entries and discrepancies.
- Generate reconciliation reports.
- Provide AI-assisted account mapping suggestions with human review.

## Technology Stack

**Backend**
- Python
- FastAPI
- Pydantic
- SQLAlchemy

**Database**
- PostgreSQL 18.6
- pg8000

**Database Migrations**
- Alembic

**Frontend**
- React
- Vite
- JavaScript

**Testing**
- pytest
- FastAPI TestClient

## Current Project Status

**Current Phase: Backend Development**

### Completed

- Initial project structure and Git repository setup.
- FastAPI application initialization.
- Health check endpoint (`GET /health`).
- Pydantic application configuration.
- PostgreSQL database configuration and connection.
- SQLAlchemy database engine and session management.
- Six SQLAlchemy database models.
- Alembic configuration and initial migration.
- Six application tables created and verified in PostgreSQL.
- Database insert and retrieval testing.
- Automated tests for configuration, database operations and health endpoint.

### In Progress

- Reconciliation run creation API.
- API route registration and HTTP verification.
- Backend API development.
- CSV upload and processing workflow.

### Planned

- Deterministic financial validation.
- Manual account mapping workflow.
- Source and target journal entry reconciliation.
- AI-assisted account mapping suggestions.
- Reconciliation report generation.
- React frontend development.
- End-to-end testing and deployment.

**Testing note:** The last recorded full backend test run passed 6 tests. A new full test run is pending after the latest API changes.

## Database Design

The initial PostgreSQL database contains six application tables:

| Table | Purpose |
|---|---|
| `reconciliation_runs` | Stores reconciliation run information. |
| `uploaded_files` | Stores source and target CSV file metadata. |
| `column_mappings` | Stores CSV-to-standard-field mappings. |
| `account_mappings` | Stores manual account mappings. |
| `validation_results` | Stores detected data-quality issues. |
| `reconciliation_results` | Stores source and target comparison results. |

Alembic manages database schema migrations.

## Repository Structure

```text
AI-Migration-Workbench/
│
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── main.py
│   ├── test/
│   ├── alembic.ini
│   └── .env.example
│
├── frontend/
├── docs/
├── sample_data/
├── .gitignore
├── README.md
└── PROGRESS.md
```

The frontend and additional documentation are reserved for future implementation.

## Known Limitations

- One-to-many and many-to-one journal transformations are not automatically supported.
- Mixed-currency journal entries require manual review.
- Automatic exchange-rate conversion is excluded.
- Direct ERP integrations are outside the initial MVP scope.
- AI-assisted functionality is not yet implemented.

## Important Note

This is a portfolio and learning project currently under development. It uses synthetic financial data and is not intended to replace professional accounting review or production ERP migration controls.