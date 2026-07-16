from fastapi import APIRouter, Depends, status

from app.models.schemas import DocumentIngestRequest, DocumentIngestResponse
from app.services.rag_service import RagService, get_rag_service

router = APIRouter(prefix="/v1/rag", tags=["documents"])


@router.post("/documents", response_model=DocumentIngestResponse, status_code=status.HTTP_201_CREATED)
async def ingest_document(
    payload: DocumentIngestRequest,
    rag_service: RagService = Depends(get_rag_service),
) -> DocumentIngestResponse:
    return rag_service.ingest_document(payload)
