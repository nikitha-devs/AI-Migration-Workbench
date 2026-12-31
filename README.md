# AI-Assisted Financial GL Data Migration & Reconciliation Workbench

A full-stack Python application for validating, mapping, and reconciling General Ledger (GL) data during migrations between accounting systems.

The application combines deterministic financial validation and reconciliation with locally generated AI-assisted account mapping suggestions. Users review and approve mappings before they are saved.

**Project Status:** Functional local MVP. Production hardening, multi-user data isolation, and deployment are pending.

**GitHub:** https://github.com/nikitha-devs/AI-Migration-Workbench

---

## 1. Problem Statement

Financial data migration between accounting systems can introduce:

- Missing journal entries and document references.
- Duplicate transaction lines.
- Invalid dates and financial amounts.
- Unbalanced journals.
- Debit and credit mismatches.
- Incorrect source-to-target account mappings.
- Differences between legacy and target financial records.
- Inconsistent CSV structures.

Manually identifying these issues can be time-consuming and error-prone.

This project provides a structured workflow for validating migration files, mapping accounts, comparing financial records, and storing reconciliation results for review.

## 2. Implemented Features

### 2.1 Reconciliation Run Management

- Create reconciliation runs.
- Open existing runs through the application.
- Associate uploaded SOURCE and TARGET files with individual runs.
- Associate validation findings and reconciliation results with runs.
- Persist run information in PostgreSQL.
- Retrieve saved files, validation information, and reconciliation results.

### 2.2 CSV File Upload

- Upload one SOURCE and one TARGET CSV file per run.
- Check uploaded file extensions.
- Enforce a 10 MB file size limit.
- Reject empty uploaded files.
- Store uploaded file metadata in PostgreSQL.
- Store uploaded CSV files in local backend storage.
- Prevent duplicate uploads of the same file type within a run.

### 2.3 Deterministic CSV Validation

- Validate required CSV columns.
- Detect missing required values.
- Validate dates using the `YYYY-MM-DD` format.
- Validate numeric and finite financial amounts.
- Detect negative amounts.
- Detect zero-value transaction lines.
- Detect transaction lines containing both debit and credit amounts.
- Check journal-level debit and credit balances.
- Detect exact duplicate transaction lines.
- Report unexpected columns as warnings.
- Save validation findings in PostgreSQL.
- Prevent reconciliation when SOURCE or TARGET validation fails.

### 2.4 Account Mapping

- Display SOURCE and TARGET account information.
- Support manual source-to-target account mapping.
- Generate local AI-assisted account mapping suggestions.
- Display suggestions for human review.
- Allow users to select and approve mappings.
- Save confirmed account mappings in PostgreSQL.
- Use confirmed account mappings during account-level reconciliation.
- Validate selected target accounts against uploaded TARGET account information.

AI suggestions are recommendations only. They are not automatically approved or saved. Human confirmation is required before a mapping is used for reconciliation.

### 2.5 Local AI Integration

- Integrate the backend with Ollama.
- Use the local Qwen2.5 3B model for account mapping suggestions.
- Generate structured account mapping suggestions.
- Validate suggested account identifiers against uploaded account data.
- Return suggestions to the frontend for review.
- Keep AI suggestion generation separate from saving confirmed mappings.

The application uses AI to assist with account mapping, not to independently make financial reconciliation decisions.

### 2.6 Financial Reconciliation

- Group SOURCE and TARGET transactions using document references.
- Compare document-level debit and credit totals.
- Identify documents missing from either system.
- Detect financial amount differences.
- Compare source and target account-level debit and credit totals using confirmed account mappings.
- Support multiple SOURCE accounts mapping to a TARGET account.
- Flag duplicate transaction lines for review.
- Require review for posting-date or currency mismatches.
- Store reconciliation results in PostgreSQL.
- Retrieve saved reconciliation results.
- Prevent repeated reconciliation execution for a completed run.
- Preserve reconciliation results after browser refresh.

All financial calculations use Python's `Decimal` rather than binary floating-point arithmetic.

### 2.7 Authentication

- Implement user registration and login APIs.
- Hash and verify user passwords.
- Generate and validate JWT access tokens.
- Provide an authenticated-user endpoint.
- Protect workspace API routes using bearer-token authentication.
- Include a user database model and authentication migration.
- Provide a frontend registration and login interface.
- Store the browser access token in session storage.

**Important limitation:** Authentication is implemented, but all authenticated users currently share a common workspace. Reconciliation runs and related resources are not isolated by individual user. User ownership and resource-level authorization checks remain outstanding.

### 2.8 React Dashboard

- Create and open reconciliation runs.
- Upload SOURCE and TARGET CSV files.
- Display validation summaries and findings.
- Display source and target account information.
- Generate and review AI-assisted account mapping suggestions.
- Save manually confirmed mappings.
- Display document-level reconciliation results.
- Display account-level debit and credit comparisons.
- Display completed reconciliation summaries.
- Restore saved application information after browser refresh.

---

## 3. Technology Stack

| Layer | Technologies |
|---|---|
| Programming language | Python |
| Backend framework | FastAPI |
| Data validation | Pydantic |
| Frontend | React |
| Frontend tooling | Vite |
| Frontend language | JavaScript |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Database driver | pg8000 |
| Local AI runtime | Ollama |
| AI model | Qwen2.5 3B |
| Password hashing | pwdlib |
| Authentication | JWT / PyJWT |
| Backend testing | pytest |
| API testing | FastAPI TestClient |
| Frontend linting | Oxlint |
| Version control | Git and GitHub |

---

## 4. Application Architecture

```text
                     React Frontend
                           |
                       HTTP / JSON
                           |
                     FastAPI Backend
                           |
          +----------------+----------------+
          |                |                |
       Run APIs         Auth APIs       Mapping APIs
          |                |                |
          +----------------+----------------+
                           |
                  Application Services
                           |
          +----------------+----------------+
          |                |                |
    CSV Validation   AI Account Mapping  Reconciliation
          |                |                |
          |              Ollama
          |            Qwen2.5 3B
          |                |
          +----------------+----------------+
                           |
                     SQLAlchemy ORM
                           |
                       PostgreSQL
                           |
                 Persisted Application Data

                    Uploaded CSV Files
                     Local File Storage
```

The frontend communicates with FastAPI through HTTP requests. Backend services perform validation, account mapping and reconciliation. SQLAlchemy manages database operations, while PostgreSQL stores application records and results.

Ollama runs locally and provides account mapping suggestions to the backend.

---

## 5. Main Application Workflow

1. Register or log in.
2. Create or open a reconciliation run.
3. Upload the legacy SOURCE and target TARGET CSV files.
4. Validate both uploaded files.
5. Review source and target account information.
6. Generate AI-assisted account mapping suggestions.
7. Manually review and approve the appropriate mappings.
8. Save confirmed account mappings.
9. Execute financial reconciliation.
10. Review document-level and account-level comparisons.
11. Store and retrieve reconciliation results.

The demonstrated reconciliation process requires valid SOURCE and TARGET files and confirmed mappings for the SOURCE accounts.

---

## 6. API Endpoints

Base URL:

`http://127.0.0.1:8000`

### Health and Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Application health check |
| POST | `/api/v1/auth/register` | Register a user |
| POST | `/api/v1/auth/login` | Authenticate a user |
| GET | `/api/v1/auth/me` | Retrieve authenticated user information |

### Reconciliation and File Management

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/reconciliation-runs` | Create a reconciliation run |
| POST | `/api/v1/reconciliation-runs/{run_id}/files` | Upload a SOURCE or TARGET CSV |
| GET | `/api/v1/reconciliation-runs/{run_id}/files` | Retrieve uploaded file information |
| POST | `/api/v1/reconciliation-runs/{run_id}/validate` | Validate uploaded files |
| GET | `/api/v1/reconciliation-runs/{run_id}/validation` | Retrieve validation report |
| GET | `/api/v1/reconciliation-runs/{run_id}/validation-results` | Retrieve saved validation findings |
| POST | `/api/v1/reconciliation-runs/{run_id}/reconcile` | Execute reconciliation |
| GET | `/api/v1/reconciliation-runs/{run_id}/results` | Retrieve saved reconciliation results |

### Account Mapping

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/reconciliation-runs/{run_id}/account-mappings` | Retrieve account mappings |
| POST | `/api/v1/reconciliation-runs/{run_id}/account-mapping-suggestions` | Generate AI suggestions |
| PUT | `/api/v1/reconciliation-runs/{run_id}/account-mappings` | Save confirmed account mappings |

The complete API schema is available through FastAPI Swagger documentation at:

`http://127.0.0.1:8000/docs`

Workspace API routes require bearer-token authentication. Resource ownership checks between individual users are not implemented.

---

## 7. Application Screenshots

The following screenshots demonstrate the local MVP workflow using synthetic financial data.

### 7.1 Reconciliation Workspace

![Reconciliation dashboard](docs/screenshots/01-dashboard.png)

### 7.2 AI-Assisted Account Mapping Suggestions

![AI account mapping suggestions](docs/screenshots/02-ai-mapping-suggestions.png)

### 7.3 Human-Confirmed Account Mappings

![Confirmed account mappings](docs/screenshots/03-confirmed-mappings.png)

### 7.4 Account-Level Comparisons

![Account-level comparisons](docs/screenshots/04-account-comparisons.png)

### 7.5 Reconciliation Results

![Document-level reconciliation results](docs/screenshots/05-reconciliation-results.png)

---

## 8. Database Design

The application uses PostgreSQL with SQLAlchemy and Alembic migrations.

Seven core database tables:

| Table | Purpose |
|---|---|
| `users` | User account and hashed password information |
| `reconciliation_runs` | Reconciliation run information |
| `uploaded_files` | Uploaded CSV metadata and storage path |
| `column_mappings` | CSV column mapping information |
| `account_mappings` | Confirmed source-to-target account mappings |
| `validation_results` | CSV validation findings |
| `reconciliation_results` | Financial reconciliation results |

A database uniqueness constraint ensures that a reconciliation run cannot store multiple results for the same document reference.

**Known limitation:** The reconciliation run model does not currently associate runs with individual users through a user ownership field.

---

## 9. Local Setup

### Prerequisites

- Python
- PostgreSQL
- Node.js and npm
- Ollama
- Qwen2.5 3B model

### Backend Setup

From PowerShell:

```powershell
cd backend

py -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Create a local `.env` file using `.env.example` as the template.

Configure the database connection and JWT settings. Use a private JWT secret of at least 32 characters for local execution. Never publish the actual secret.

Apply database migrations:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Start the backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Local AI Setup

Ensure Ollama is installed and running.

Pull the model:

```powershell
ollama pull qwen2.5:3b
```

The application uses these defaults:

- Ollama URL: `http://127.0.0.1:11434`
- Model: `qwen2.5:3b`

### Frontend Setup

Open another PowerShell terminal:

```powershell
cd frontend

npm.cmd install

npm.cmd run dev
```

The frontend development server uses Vite.

---

## 10. Testing and Verification

Latest local verification:

| Verification | Result |
|---|---|
| Backend automated test suite | 49 passed |
| Backend failed tests | 0 |
| Frontend Oxlint | 0 warnings, 0 errors |
| Vite production build | Passed |
| CSV validation | Clean and edge-case files tested |
| AI account mapping | Local suggestion workflow tested |
| Account-level comparison | Four sample comparisons passed |
| End-to-end reconciliation | Two sample documents passed |
| Saved results | Successfully displayed in the application |

### Demonstrated Sample Reconciliation

The demonstrated local sample run included:

| Check | Result |
|---|---:|
| SOURCE CSV rows | 4 |
| TARGET CSV rows | 4 |
| SOURCE validation errors | 0 |
| TARGET validation errors | 0 |
| SOURCE validation warnings | 0 |
| TARGET validation warnings | 0 |
| Documents reconciled | 2 |
| Documents passed | 2 |
| Documents failed | 0 |
| Documents needing review | 0 |
| Account-level comparisons | 4 passed |
| Debit differences | ₹0 |
| Credit differences | ₹0 |

The application displayed a successful reconciliation message and saved the results.

These results are from local development testing with synthetic data. They do not establish production-scale reliability.

**Testing limitation:** Existing workflow tests use an authentication dependency override to focus on business logic. Dedicated tests cover authentication behaviour separately. The 49 passing tests do not establish cross-user data isolation.

---

## 11. Design Decisions

- General Ledger migration is the initial domain.
- SOURCE and TARGET CSV files are the supported input format.
- Python `Decimal` is used for financial calculations.
- Deterministic validation and reconciliation take priority over AI suggestions.
- AI assists with account mapping but does not independently approve financial decisions.
- Human approval is required before account mappings are saved.
- Confirmed mappings are validated against uploaded TARGET accounts.
- Financial records are not automatically corrected or deleted.
- Automatic foreign-exchange conversion is excluded.
- Synthetic financial data is used for demonstrations.
- Reconciliation outcomes require human review.

---

## 12. Known Limitations

### Authentication and Security

- JWT-based authentication is implemented.
- All authenticated users currently share a common workspace.
- Reconciliation runs and related resources are not isolated by user.
- User ownership and resource-level authorization checks are not implemented.
- The frontend stores the access token in session storage; production token-storage security requires review.
- Authentication and authorization have not undergone an independent security audit.

### Financial Reconciliation

- Complex one-to-many and many-to-one journal transformations are not fully automated.
- Mixed-currency comparisons require manual review.
- Automatic currency conversion is not implemented.
- Direct ERP integrations are not implemented.
- Broader real-world financial migration scenarios require additional testing.

### AI Account Mapping

- AI mapping accuracy has not been evaluated against a ground-truth benchmark.
- Suggestion accuracy and incorrect mapping rates have not been formally measured.
- Model suggestions require human review.

### File and Database Infrastructure

- Uploaded CSV files use local backend storage.
- File extension and size checks are implemented, but production-grade file security has not been established.
- Production-grade persistent file storage is not configured.
- Database backup and recovery procedures have not been established.

### Deployment and Operations

- Production deployment has not been completed.
- CORS currently permits local development frontend origins.
- Production CORS and HTTPS configuration have not been established.
- Production secret management, logging and monitoring have not been established.
- Real customer workflows have not been validated.

---

## 13. Future Improvements

1. Implement user-level data ownership and authorization.
2. Add cross-user resource-isolation tests.
3. Expand testing for complex financial migration scenarios.
4. Build a manually verified AI account mapping benchmark.
5. Measure AI mapping accuracy and incorrect suggestion rates.
6. Introduce secure persistent file storage.
7. Establish database backup and recovery procedures.
8. Configure production CORS, HTTPS and secret management.
9. Add production logging and monitoring.
10. Explore ERP integration and more complex journal transformations.

---

## 14. Repository Structure

```text
AI-Migration-Workbench/
│
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies.py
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
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── docs/
│   └── screenshots/
│       ├── 01-dashboard.png
│       ├── 02-ai-mapping-suggestions.png
│       ├── 03-confirmed-mappings.png
│       ├── 04-account-comparisons.png
│       └── 05-reconciliation-results.png
│
├── sample_data/
├── .gitignore
├── README.md
└── PROGRESS.md
```

---

## 15. Important Note

This is a portfolio MVP and learning project, not a production accounting system.

It uses synthetic financial data and has not been independently security-audited or validated for real-world financial processing.

The application demonstrates financial validation, AI-assisted account mapping and reconciliation workflows. Reconciliation outcomes and account mapping decisions require appropriate human review.