"""Application configuration for Personal Document Intelligence (PDI)."""

from dataclasses import dataclass, field
from functools import lru_cache
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_UPLOAD_DIR = BACKEND_DIR / "data" / "uploads"
DEFAULT_MAX_UPLOAD_SIZE_BYTES = 25 * 1024 * 1024  # 25 MiB


def _parse_cors_origins(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return ("http://localhost:3000", "http://127.0.0.1:3000")
    origins = tuple(origin.strip() for origin in raw.split(",") if origin.strip())
    return origins or ("http://localhost:3000", "http://127.0.0.1:3000")


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings loaded from environment variables with safe defaults."""

    app_name: str = "Personal Document Intelligence (PDI)"
    app_version: str = "0.1.0"
    upload_dir: Path = DEFAULT_UPLOAD_DIR
    max_upload_size_bytes: int = DEFAULT_MAX_UPLOAD_SIZE_BYTES
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: ("http://localhost:3000", "http://127.0.0.1:3000")
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    upload_dir_env = os.getenv("PDI_UPLOAD_DIR")
    max_size_env = os.getenv("PDI_MAX_UPLOAD_SIZE_BYTES")

    upload_dir = Path(upload_dir_env).expanduser() if upload_dir_env else DEFAULT_UPLOAD_DIR
    max_upload_size = (
        int(max_size_env) if max_size_env and max_size_env.isdigit() else DEFAULT_MAX_UPLOAD_SIZE_BYTES
    )

    return Settings(
        upload_dir=upload_dir,
        max_upload_size_bytes=max_upload_size,
        cors_origins=_parse_cors_origins(os.getenv("PDI_CORS_ORIGINS")),
    )
