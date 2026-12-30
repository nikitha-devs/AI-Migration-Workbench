from enum import Enum
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.reconciliation_run import ReconciliationRun
from app.models.uploaded_file import UploadedFile
from app.schemas.uploaded_file import UploadedFileResponse


router = APIRouter(
    prefix="/reconciliation-runs",
    tags=["Uploaded Files"],
)


class FileType(str, Enum):
    SOURCE = "SOURCE"
    TARGET = "TARGET"


MAX_FILE_SIZE = 10 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024

UPLOAD_DIR = Path(__file__).resolve().parents[4] / "uploads"


@router.post(
    "/{run_id}/files",
    response_model=UploadedFileResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_csv_file(
    run_id: int,
    file_type: FileType = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    run = db.get(ReconciliationRun, run_id)

    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found.",
        )

    if not file.filename or Path(file.filename).suffix.lower() != ".csv":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV files are allowed.",
        )

    existing_file = db.scalar(
        select(UploadedFile).where(
            UploadedFile.run_id == run_id,
            UploadedFile.file_type == file_type.value,
        )
    )

    if existing_file:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A {file_type.value} file has already been uploaded.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    unique_filename = f"{uuid4().hex}.csv"
    stored_path = UPLOAD_DIR / unique_filename

    file_size = 0

    try:
        with stored_path.open("wb") as destination:
            while True:
                chunk = file.file.read(CHUNK_SIZE)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="CSV file cannot exceed 10 MB.",
                    )

                destination.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded CSV file is empty.",
            )

        uploaded_file = UploadedFile(
            run_id=run_id,
            file_type=file_type.value,
            original_filename=file.filename,
            stored_path=str(stored_path),
            file_size_bytes=file_size,
        )

        db.add(uploaded_file)
        db.commit()
        db.refresh(uploaded_file)

        return uploaded_file

    except IntegrityError:
        db.rollback()
        stored_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A file of this type already exists for this run.",
        )

    except HTTPException:
        db.rollback()
        stored_path.unlink(missing_ok=True)
        raise

    except SQLAlchemyError:
        db.rollback()
        stored_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save uploaded file information.",
        )

    finally:
        file.file.close()


@router.get(
    "/{run_id}/files",
    response_model=list[UploadedFileResponse],
    status_code=status.HTTP_200_OK,
)
def get_uploaded_files(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = db.get(ReconciliationRun, run_id)

    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found.",
        )

    uploaded_files = db.scalars(
        select(UploadedFile)
        .where(UploadedFile.run_id == run_id)
        .order_by(UploadedFile.file_type)
    ).all()

    return uploaded_files