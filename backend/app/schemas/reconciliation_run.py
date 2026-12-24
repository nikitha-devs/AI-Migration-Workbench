
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReconciliationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    run_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
