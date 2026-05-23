from easyhire.db.models.application import (
    MATCH_SOURCE_MOCK,
    MATCH_SOURCE_OPENAI,
    MATCH_SOURCE_UNAVAILABLE,
)
from easyhire.ui.pages.dashboard_applicant_detail import _match_source_label


def test_match_source_label_maps_persisted_values() -> None:
    assert _match_source_label(MATCH_SOURCE_OPENAI) == "OpenAI"
    assert _match_source_label(MATCH_SOURCE_MOCK) == "Mock-Scoring"
    assert _match_source_label(MATCH_SOURCE_UNAVAILABLE) == "Nicht verfügbar"
    assert _match_source_label(None) == "Nicht erfasst"
