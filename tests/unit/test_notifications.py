from easyhire.ui.components import notifications


def test_notify_uses_brand_defaults(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_notify(message: str, **kwargs):
        captured["message"] = message
        captured["kwargs"] = kwargs
        return object()

    monkeypatch.setattr(notifications.ui, "notify", fake_notify)

    notifications.notify(
        "Saved candidate",
        kind="positive",
        caption="Candidate record persisted.",
    )

    assert captured["message"] == "Saved candidate"
    assert captured["kwargs"] == {
        "position": "bottom-right",
        "close_button": False,
        "timeout": 3.5,
        "multi_line": True,
        "icon": "task_alt",
        "textColor": "foreground",
        "classes": "toast toast-positive",
        "caption": "Candidate record persisted.",
        "progress": True,
        "group": False,
    }


def test_notify_allows_variant_without_caption(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_notify(message: str, **kwargs):
        captured["message"] = message
        captured["kwargs"] = kwargs
        return object()

    monkeypatch.setattr(notifications.ui, "notify", fake_notify)

    notifications.notify("Session cleared", kind="warning")

    assert captured["message"] == "Session cleared"
    assert captured["kwargs"]["icon"] == "warning"
    assert captured["kwargs"]["textColor"] == "foreground"
    assert captured["kwargs"]["classes"] == "toast toast-warning"
    assert captured["kwargs"]["multi_line"] is False
