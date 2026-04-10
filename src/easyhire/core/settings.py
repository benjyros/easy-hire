import os
from dataclasses import dataclass

_TRUE_VALUES = {"1", "true", "yes", "on"}
_FALSE_VALUES = {"0", "false", "no", "off"}


@dataclass(frozen=True)
class AppSettings:
    app_title: str
    app_version: str
    ui_mount_path: str
    ui_storage_secret: str
    ui_show_welcome_message: bool


def _read_bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default

    normalized = value.strip().lower()
    if normalized in _TRUE_VALUES:
        return True
    if normalized in _FALSE_VALUES:
        return False

    raise ValueError(
        f"Environment variable '{name}' must be one of "
        f"{sorted(_TRUE_VALUES | _FALSE_VALUES)}, got '{value}'."
    )


def load_settings() -> AppSettings:
    app_title = os.getenv("EASYHIRE_APP_TITLE", "EasyHire").strip() or "EasyHire"
    app_version = os.getenv("EASYHIRE_APP_VERSION", "0.1.0").strip() or "0.1.0"
    ui_mount_path = os.getenv("EASYHIRE_UI_MOUNT_PATH", "/").strip() or "/"
    ui_storage_secret = (
        os.getenv("EASYHIRE_UI_STORAGE_SECRET", "easyhire-dev-storage-secret").strip()
        or "easyhire-dev-storage-secret"
    )
    ui_show_welcome_message = _read_bool_env(
        "EASYHIRE_UI_SHOW_WELCOME_MESSAGE",
        default=False,
    )

    if not ui_mount_path.startswith("/"):
        raise ValueError(
            "Environment variable 'EASYHIRE_UI_MOUNT_PATH' must start with '/'."
        )
    if ui_mount_path != "/" and ui_mount_path.endswith("/"):
        ui_mount_path = ui_mount_path.rstrip("/")

    return AppSettings(
        app_title=app_title,
        app_version=app_version,
        ui_mount_path=ui_mount_path,
        ui_storage_secret=ui_storage_secret,
        ui_show_welcome_message=ui_show_welcome_message,
    )
