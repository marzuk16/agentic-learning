import tempfile
from pathlib import Path

from fastapi import APIRouter, File, UploadFile

from app.api.dependencies import IngestionServiceDep
from app.api.dto.responses import DocumentResponse
from app.common.constants import Routes, Tags
from app.common.constants.http import DEFAULT_UPLOAD_FILENAME
from app.common.responses import ApiResponse, ok

router = APIRouter(tags=[Tags.DOCUMENTS])


@router.post(Routes.DOCUMENTS_UPLOAD)
def upload_document(
    service: IngestionServiceDep,
    file: UploadFile = File(...),
) -> ApiResponse[DocumentResponse]:
    """Ingest a PDF: extract text, chunk, embed and store it."""
    # Keep only the base name so a crafted filename cannot escape the temp dir.
    filename = Path(file.filename or DEFAULT_UPLOAD_FILENAME).name

    with tempfile.TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / filename
        path.write_bytes(file.file.read())
        document = service.ingest(path)

    return ok(
        DocumentResponse(
            id=str(document.id),
            title=document.title,
            source=document.source,
            content_type=document.content_type,
        )
    )
