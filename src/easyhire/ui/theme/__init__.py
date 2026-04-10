from functools import lru_cache
from pathlib import Path

from nicegui import ui

_FONT_LINKS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
"""


@lru_cache(maxsize=1)
def _load_styles() -> str:
	return Path(__file__).with_name("styles.css").read_text(encoding="utf-8")


def apply_theme() -> None:
	"""Apply EasyHire fonts, tokens, and base styles to the current page."""

	ui.add_head_html(_FONT_LINKS)
	ui.add_css(_load_styles())


__all__ = ["apply_theme"]
