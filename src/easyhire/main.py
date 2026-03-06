from fastapi import FastAPI

from easyhire.api.routes.health import router as health_router


def create_app(enable_ui: bool = False) -> FastAPI:
    """Create FastAPI app with optional NiceGUI integration."""

    app = FastAPI(title="EasyHire", version="0.1.0")
    app.include_router(health_router, prefix="/api")

    if enable_ui:
        from nicegui import ui

        from easyhire.ui.pages.home import register_home_page

        register_home_page()
        ui.run_with(app, mount_path="/")

    return app


app = create_app(enable_ui=False)
