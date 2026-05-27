import logging
import os
import base64
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response

from easyhire.core.settings import load_settings
from easyhire.db.seed import seed_demo_data_if_empty
from easyhire.db.session import create_db_and_tables, get_session

_HEALTH_CHECK_PATH = "/api/health"
_BASIC_AUTH_REALM = 'Basic realm="EasyHire"'
_logger = logging.getLogger(__name__)


def _load_env_file() -> None:
    """Populate ``os.environ`` from ``.env.local`` (preferred) or ``.env``.

    Existing environment variables win, so a shell ``export`` still overrides
    the file. Without this, ``OPENAI_API_KEY`` in ``.env.local`` is invisible
    to the app when launched with plain ``uvicorn``.
    """
    for filename in (".env.local", ".env"):
        path = Path(filename)
        if not path.exists():
            continue
        for raw_line in path.read_text().splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
        _logger.info("Loaded environment variables from %s", filename)
        return


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize application resources on startup."""
    create_db_and_tables()
    with get_session() as session:
        seed_demo_data_if_empty(session)
    yield


def create_app() -> FastAPI:
    """Create the NiceGUI/FastAPI application."""
    _load_env_file()
    logging.getLogger("easyhire").setLevel(
        os.getenv("EASYHIRE_LOG_LEVEL", "INFO").upper()
    )
    settings = load_settings()

    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        lifespan=lifespan,
    )

    @app.get(_HEALTH_CHECK_PATH, include_in_schema=False)
    def health() -> dict[str, str]:
        return {"status": "ok"}

    if settings.basic_auth_user and settings.basic_auth_password:
        expected_user = settings.basic_auth_user
        expected_password = settings.basic_auth_password

        @app.middleware("http")
        async def basic_auth_gate(request: Request, call_next):
            if request.url.path == _HEALTH_CHECK_PATH:
                return await call_next(request)

            header = request.headers.get("authorization", "")
            if header.startswith("Basic "):
                try:
                    decoded = base64.b64decode(header[6:], validate=True).decode()
                except (ValueError, UnicodeDecodeError):
                    decoded = ""
                user, separator, password = decoded.partition(":")
                if (
                    separator
                    and secrets.compare_digest(user, expected_user)
                    and secrets.compare_digest(password, expected_password)
                ):
                    return await call_next(request)

            return Response(
                status_code=401,
                headers={"WWW-Authenticate": _BASIC_AUTH_REALM},
            )

    from nicegui import ui

    from easyhire.ui.pages.auth import register_auth_pages
    from easyhire.ui.pages.dashboard import register_dashboard_page
    from easyhire.ui.pages.home import register_home_page

    register_auth_pages()
    register_dashboard_page()
    register_home_page()

    ui.run_with(
        app,
        mount_path=settings.ui_mount_path,
        storage_secret=settings.ui_storage_secret,
        show_welcome_message=settings.ui_show_welcome_message,
    )

    return app


app = create_app()
