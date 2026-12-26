import tempfile
from pathlib import Path

from fastapi import APIRouter, File, UploadFile

from app.api.dependencies import IngestionServiceDep
from app.api.schemas import DocumentResponse

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    service: IngestionServiceDep,
    file: UploadFile = File(...),
) -> DocumentResponse:
    """Ingest a PDF: extract text, chunk, embed and store it."""
    # Keep only the base name so a crafted filename cannot escape the temp dir.
    filename = Path(file.filename or "document.pdf").name

    with tempfile.TemporaryDirectory() as tmp_dir:
        path = Path(tmp_dir) / filename
        path.write_bytes(file.file.read())
        document = service.ingest(path)

    return DocumentResponse(
        id=str(document.id),
        title=document.title,
        source=document.source,
        content_type=document.content_type.value,
    )
