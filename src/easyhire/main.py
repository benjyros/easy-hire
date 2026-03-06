from fastapi import FastAPI

from easyhire.api.routes.health import router as health_router
from easyhire.core.settings import load_settings


def create_app(enable_ui: bool = False) -> FastAPI:
    """Create FastAPI app with optional NiceGUI integration."""
    settings = load_settings()

    app = FastAPI(title=settings.app_title, version=settings.app_version)
    app.include_router(health_router, prefix="/api")

    if enable_ui:
        from nicegui import ui

        from easyhire.ui.pages.home import register_home_page

        register_home_page()
        ui.run_with(
            app,
            mount_path=settings.ui_mount_path,
            storage_secret=settings.ui_storage_secret,
            show_welcome_message=settings.ui_show_welcome_message,
        )

    return app


app = create_app(enable_ui=False)
