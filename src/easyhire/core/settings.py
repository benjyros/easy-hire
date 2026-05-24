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
    openai_api_key: str | None
    openai_model: str
    openai_timeout_seconds: float
    openai_max_output_tokens: int
    basic_auth_user: str | None
    basic_auth_password: str | None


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


def _read_optional_str_env(name: str) -> str | None:
    value = os.getenv(name)
    if value is None:
        return None

    normalized = value.strip()
    return normalized or None


def _read_positive_float_env(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None:
        return default

    try:
        parsed = float(value)
    except ValueError as exc:
        raise ValueError(
            f"Environment variable '{name}' must be a positive number."
        ) from exc

    if parsed <= 0:
        raise ValueError(f"Environment variable '{name}' must be greater than 0.")
    return parsed


def _read_positive_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default

    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(
            f"Environment variable '{name}' must be a positive integer."
        ) from exc

    if parsed <= 0:
        raise ValueError(f"Environment variable '{name}' must be greater than 0.")
    return parsed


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
    openai_api_key = _read_optional_str_env("OPENAI_API_KEY")
    openai_model = (
        os.getenv("EASYHIRE_OPENAI_MODEL", "gpt-5-nano").strip() or "gpt-5-nano"
    )
    openai_timeout_seconds = _read_positive_float_env(
        "EASYHIRE_OPENAI_TIMEOUT_SECONDS",
        default=10.0,
    )
    openai_max_output_tokens = _read_positive_int_env(
        "EASYHIRE_OPENAI_MAX_OUTPUT_TOKENS",
        default=900,
    )
    basic_auth_user = _read_optional_str_env("EASYHIRE_BASIC_AUTH_USER")
    basic_auth_password = _read_optional_str_env("EASYHIRE_BASIC_AUTH_PASSWORD")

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
        openai_api_key=openai_api_key,
        openai_model=openai_model,
        openai_timeout_seconds=openai_timeout_seconds,
        openai_max_output_tokens=openai_max_output_tokens,
        basic_auth_user=basic_auth_user,
        basic_auth_password=basic_auth_password,
    )
