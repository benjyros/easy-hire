from contextlib import asynccontextmanager

from fastapi import FastAPI

from easyhire.core.settings import load_settings
from easyhire.db.session import create_db_and_tables


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize application resources on startup."""
    create_db_and_tables()
    yield


def create_app() -> FastAPI:
    """Create the NiceGUI/FastAPI application."""
    settings = load_settings()

    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        lifespan=lifespan,
    )

    from nicegui import ui

    from easyhire.ui.pages.auth import register_auth_pages
    from easyhire.ui.pages.dashboard import register_dashboard_page
    from easyhire.ui.pages.home import register_home_page
    from easyhire.ui.pages.job_postings import register_job_postings_page

    register_auth_pages()
    register_dashboard_page()
    register_home_page()
    register_job_postings_page()

    ui.run_with(
        app,
        mount_path=settings.ui_mount_path,
        storage_secret=settings.ui_storage_secret,
        show_welcome_message=settings.ui_show_welcome_message,
    )

    return app


app = create_app()
