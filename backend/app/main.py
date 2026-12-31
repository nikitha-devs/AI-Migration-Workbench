from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.dependencies import get_current_user
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.account_mappings import (
    router as account_mappings_router,
)
from app.api.v1.endpoints.csv_validation import router as csv_validation_router
from app.api.v1.endpoints.reconciliation import router as reconciliation_router
from app.api.v1.endpoints.reconciliation_runs import (
    router as reconciliation_runs_router,
)
from app.api.v1.endpoints.uploaded_files import router as uploaded_files_router


app = FastAPI(title="AI Migration Workbench", version="1.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def get_health():
    return {"status": "ok"}


# Authentication endpoints remain public for registration and login.
app.include_router(auth_router, prefix="/api/v1")

# All workspace endpoints require a valid bearer token.
protected_dependencies = [Depends(get_current_user)]
app.include_router(
    reconciliation_runs_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    uploaded_files_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    csv_validation_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    reconciliation_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    account_mappings_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
