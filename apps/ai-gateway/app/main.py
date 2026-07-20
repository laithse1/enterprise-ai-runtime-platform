from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.api.routes_agents import router as agents_router
from app.api.routes_admin import router as admin_router
from app.api.routes_chat import router as chat_router
from app.api.routes_health import router as health_router
from app.api.routes_onyx import router as onyx_router
from app.api.routes_rag import router as rag_router
from app.core.config import get_settings
from app.core.errors import configure_error_handlers
from app.core.telemetry import configure_logging, configure_tracing


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(
        title="Enterprise AI Gateway",
        version="0.1.0",
        description="Runtime control plane for enterprise LLM access.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    configure_error_handlers(app)
    configure_tracing(app)
    app.include_router(health_router)
    app.include_router(chat_router)
    app.include_router(agents_router)
    app.include_router(rag_router)
    app.include_router(onyx_router)
    app.include_router(admin_router)
    app.mount("/metrics", make_asgi_app())
    return app


app = create_app()
