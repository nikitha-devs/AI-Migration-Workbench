
# Financial GL Data Migration & Reconciliation Workbench

A Python full-stack portfolio project for validating and reconciling General Ledger (GL) data during migrations between accounting systems.

The application provides a deterministic workflow for uploading source and target CSV files, identifying data-quality issues, comparing financial document totals, and storing reconciliation results for review.

**Current Status:** Functional local MVP. Production hardening and deployment are pending.

## Problem Statement

Financial data migrations can introduce:

- Missing journal entries and document references.
- Duplicate transaction lines.
- Debit and credit mismatches.
- Invalid dates and financial amounts.
- Unbalanced journals.
- Differences between source and target records.
- Inconsistent CSV structures.

Manually identifying these issues can be time-consuming and error-prone.

This project provides a structured workflow to detect, validate, compare, and report migration discrepancies.

## Implemented Features

### 1. Reconciliation Run Management

- Create reconciliation runs.
- Associate uploaded files and results with a run.
- Store run information in PostgreSQL.
- Restore saved run information through the application.

### 2. CSV File Upload

- Upload one SOURCE and one TARGET CSV file per run.
- Store uploaded file metadata in PostgreSQL.
- Enforce CSV file type restrictions.
- Enforce a 10 MB file size limit.
- Preserve uploaded files in local backend storage.
- Prevent duplicate uploads of the same file type for a run.

### 3. Deterministic CSV Validation

- Validate required CSV columns.
- Detect missing required values.
- Validate YYYY-MM-DD date format.
- Validate numeric financial amounts.
- Detect negative and invalid amounts.
- Detect zero-value and double-sided transaction lines.
- Check journal debit and credit balances.
- Detect exact duplicate transaction lines.
- Report unexpected columns as warnings.
- Save validation findings in PostgreSQL.

### 4. Financial Reconciliation

- Group source and target transactions by document reference.
- Compare total debit and credit amounts.
- Identify documents missing from either system.
- Detect financial amount differences.
- Require review for date or currency mismatches.
- Flag documents containing duplicate transaction lines for review.
- Store reconciliation results in PostgreSQL.
- Prevent duplicate reconciliation execution for a run.

### 5. React Dashboard

- Create and open reconciliation runs.
- Upload SOURCE and TARGET files.
- Display validation results and findings.
- Execute reconciliation.
- Display reconciliation summaries and individual results.
- Restore saved files, validation information, and results after refreshing the browser.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL 18.6 |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Database Driver | pg8000 |
| Frontend | React 19, Vite, JavaScript |
| Testing | pytest, FastAPI TestClient |
| Frontend Quality | Vite build, Oxlint |
| Version Control | Git, GitHub |

## Architecture

```text
                  React Frontend
                  (Vite + React)
                        |
                        | HTTP / JSON / CSV
                        |
                  FastAPI Backend
                        |
          +-------------+-------------+
          |             |             |
     Run Management  CSV Validation  Reconciliation
          |             |             |
          +-------------+-------------+
                        |
                 SQLAlchemy ORM
                        |
                   PostgreSQL
                        |
             Persisted Run Information,
             Validation Findings and Results

Uploaded CSV Files:
FastAPI Local Upload Storage
```

## API Endpoints

Base URL:

`http://127.0.0.1:8000`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/reconciliation-runs` | Create a run |
| POST | `/api/v1/reconciliation-runs/{run_id}/files` | Upload CSV |
| GET | `/api/v1/reconciliation-runs/{run_id}/files` | Retrieve uploaded files |
| POST | `/api/v1/reconciliation-runs/{run_id}/validate` | Validate uploaded files |
| GET | `/api/v1/reconciliation-runs/{run_id}/validation` | Retrieve validation report |
| GET | `/api/v1/reconciliation-runs/{run_id}/validation-results` | Retrieve saved findings |
| POST | `/api/v1/reconciliation-runs/{run_id}/reconcile` | Execute reconciliation |
| GET | `/api/v1/reconciliation-runs/{run_id}/results` | Retrieve saved results |

## Database Design

The application uses six PostgreSQL tables.

| Table | Purpose |
|---|---|
| `reconciliation_runs` | Reconciliation run information |
| `uploaded_files` | Uploaded CSV metadata |
| `column_mappings` | Column mapping data |
| `account_mappings` | Account mapping data |
| `validation_results` | CSV validation findings |
| `reconciliation_results` | Reconciliation results |

Alembic manages database schema migrations.

## Testing and Verification

The following checks have been completed locally:

| Verification | Result |
|---|---|
| Backend automated test suite | 30 passed, 0 failed, 0 warnings |
| API error-handling tests | 404, 400, 409, 413 and 422 responses tested |
| Invalid CSV reconciliation | Correctly rejected |
| Validation findings persistence | Passed |
| Frontend production build | Passed |
| Frontend Oxlint | 0 warnings, 0 errors |
| Clean CSV validation | SOURCE and TARGET valid |
| Clean reconciliation | 2 documents passed |
| Edge-case validation | 6 errors and 1 warning detected |
| Browser refresh and saved run restoration | Passed |

Clean sample reconciliation:

- Total documents: 2
- PASS: 2
- FAIL: 0
- NEEDS_REVIEW: 0

All verification results represent local development testing, not production deployment testing.

## Repository Structure

```text
AI-Migration-Workbench/
│
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       └── endpoints/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── test/
│   ├── uploads/
│   ├── alembic.ini
│   └── .env.example
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── docs/
├── sample_data/
├── .gitignore
├── README.md
└── PROGRESS.md
```

## Design Decisions

- General Ledger journal entries are the initial focus.
- SOURCE and TARGET CSV files are the input format.
- Python `Decimal` is used for financial calculations.
- Deterministic validation takes priority over AI suggestions.
- Financial records are not automatically corrected or deleted.
- No automatic currency conversion is performed.
- Synthetic financial data is used.
- Human review remains essential for exceptions.
- Reconciliation results use document-reference-based uniqueness within each run.

## Known Limitations

- AI-assisted account mapping is planned but not implemented.
- Manual account mapping workflow is not yet integrated into the application.
- Current reconciliation is document-reference based, not a complete account-level mapping engine.
- One-to-many and many-to-one journal transformations are not automatically supported.
- Mixed-currency comparisons require review.
- Automatic exchange-rate conversion is excluded.
- Direct ERP integrations are outside the current MVP scope.
- Uploaded files use local backend storage.
- Authentication and production-grade authorization are not implemented.
- Production CORS configuration is pending.
- Production deployment has not been completed.

## Future Improvements

1. Complete the manual account mapping workflow.
2. Implement AI-assisted account mapping suggestions with human approval.
3. Add account-level reconciliation.
4. Support one-to-many and many-to-one journal transformations.
5. Introduce persistent uploaded-file storage.
6. Implement production authentication and authorization.
7. Configure environment-based production CORS.
8. Add continuous integration and broader automated integration testing.
9. Deploy the backend, frontend, and PostgreSQL database.

## Important Note

This is a portfolio and learning project, not a production accounting system.

It uses synthetic financial data and should not be used to process real financial records. Reconciliation results require appropriate human review.
