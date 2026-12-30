
from fastapi import FastAPI

from app.api.v1.endpoints.reconciliation_runs import (
    router as reconciliation_runs_router,
)
from app.api.v1.endpoints.uploaded_files import (
    router as uploaded_files_router,
)
from app.api.v1.endpoints.csv_validation import (
    router as csv_validation_router,
)
from app.api.v1.endpoints.reconciliation import (
    router as reconciliation_router,
)
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="AI Migration Workbench",
    version="1.0.0",
)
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


app.include_router(
    reconciliation_runs_router,
    prefix="/api/v1",
)

app.include_router(
    uploaded_files_router,
    prefix="/api/v1",
)

app.include_router(
    csv_validation_router,
    prefix="/api/v1",
)

app.include_router(
    reconciliation_router,
    prefix="/api/v1",
)
