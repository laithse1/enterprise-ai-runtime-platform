from pydantic import BaseModel, Field


class Usage(BaseModel):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)


class ChatCompletionResponse(BaseModel):
    request_id: str
    tenant_id: str
    model: str
    provider: str
    output_text: str
    usage: Usage
    latency_ms: int = Field(ge=0)


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str | None = None


class ErrorResponse(BaseModel):
    detail: ErrorDetail
