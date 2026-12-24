
from fastapi import FastAPI

from app.api.v1.endpoints.reconciliation_runs import router as reconciliation_runs_router


app = FastAPI(
    title="AI Migration Workbench",
    version="1.0.0",
)


@app.get("/health")
def get_health():
    return {
        "status": "ok"
    }


app.include_router(
    reconciliation_runs_router,
    prefix="/api/v1",
)
