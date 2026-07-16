from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.response_models import Usage


AgentKind = Literal["systems_architect", "principal_engineer", "code_reviewer", "debugger", "incident_commander"]


class DeveloperAgentRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    model: str = Field(min_length=1)
    agent: AgentKind
    task: str = Field(min_length=1, max_length=12000)
    context: str = Field(default="", max_length=20000)
    constraints: list[str] = Field(default_factory=list, max_length=12)
    temperature: float = Field(default=0.15, ge=0.0, le=1.0)
    max_tokens: int = Field(default=1200, ge=256, le=8192)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DeveloperAgentResponse(BaseModel):
    request_id: str
    tenant_id: str
    model: str
    provider: str
    agent: AgentKind
    title: str
    output_text: str
    sections: dict[str, str]
    recommended_tests: list[str]
    risk_controls: list[str]
    usage: Usage
    latency_ms: int = Field(ge=0)
