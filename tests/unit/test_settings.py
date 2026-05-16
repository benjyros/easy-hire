import pytest

from easyhire.core.settings import load_settings


def test_load_settings_reads_openai_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "  test-key  ")
    monkeypatch.setenv("EASYHIRE_OPENAI_MODEL", "  gpt-5-mini  ")
    monkeypatch.setenv("EASYHIRE_OPENAI_TIMEOUT_SECONDS", "12.5")
    monkeypatch.setenv("EASYHIRE_OPENAI_MAX_OUTPUT_TOKENS", "900")

    settings = load_settings()

    assert settings.openai_api_key == "test-key"
    assert settings.openai_model == "gpt-5-mini"
    assert settings.openai_timeout_seconds == 12.5
    assert settings.openai_max_output_tokens == 900


def test_load_settings_defaults_to_low_cost_openai_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("EASYHIRE_OPENAI_MODEL", raising=False)

    settings = load_settings()

    assert settings.openai_api_key is None
    assert settings.openai_model == "gpt-5-nano"


def test_load_settings_rejects_invalid_openai_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EASYHIRE_OPENAI_MAX_OUTPUT_TOKENS", "0")

    with pytest.raises(ValueError, match="EASYHIRE_OPENAI_MAX_OUTPUT_TOKENS"):
        load_settings()
