import base64
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from easyhire.core.settings import load_settings
from easyhire.db.seed import seed_demo_data_if_empty
from easyhire.db.session import create_db_and_tables, get_session

_HEALTH_CHECK_PATH = "/api/health"
_BASIC_AUTH_REALM = 'Basic realm="EasyHire"'


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize application resources on startup."""
    create_db_and_tables()
    with get_session() as session:
        seed_demo_data_if_empty(session)
    yield


def create_app() -> FastAPI:
    """Create the NiceGUI/FastAPI application."""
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
