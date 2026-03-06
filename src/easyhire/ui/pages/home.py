from nicegui import ui


def register_home_page() -> None:
    """Register a minimal NiceGUI home page."""

    @ui.page("/")
    def home_page() -> None:
        with ui.column().classes("items-start gap-2 p-6"):
            ui.label("EasyHire Starter").classes("text-2xl font-bold")
            ui.label("Minimal NiceGUI page is active.")
            ui.link("API health", "/api/health")
