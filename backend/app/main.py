"""FastAPI application entrypoint for Personal Document Intelligence (PDI)."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.core.config import Settings, get_settings
from app.routes import documents, health

WEB_INDEX_PATH = Path(__file__).resolve().parent / "web" / "index.html"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure local storage directories exist on startup."""
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Local-first Personal Document Intelligence API.",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router)
    application.include_router(documents.router)

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def root_ui() -> HTMLResponse:
        return HTMLResponse(content=WEB_INDEX_PATH.read_text(encoding="utf-8"))

    @application.get("/api/v1/info", tags=["health"])
    def api_info(cfg: Settings = Depends(get_settings)) -> dict[str, str]:
        return {
            "service": cfg.app_name,
            "version": cfg.app_version,
            "status": "ok",
            "docs": "/docs",
            "health": "/health",
        }

    return application


app = create_app()
