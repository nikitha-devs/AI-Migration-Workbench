
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UploadedFileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    file_id: int
    run_id: int
    file_type: str
    original_filename: str
    file_size_bytes: int
    uploaded_at: datetime
