from fastapi import APIRouter, Depends

from app.models.schemas import RagQueryRequest, RagQueryResponse
from app.services.rag_service import RagService, get_rag_service

router = APIRouter(prefix="/v1/rag", tags=["query"])


@router.post("/query", response_model=RagQueryResponse)
async def query(
    payload: RagQueryRequest,
    rag_service: RagService = Depends(get_rag_service),
) -> RagQueryResponse:
    return rag_service.query(payload)
