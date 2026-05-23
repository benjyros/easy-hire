from pathlib import Path

from sqlmodel import Session, select

from easyhire.db.models import Application
from easyhire.db import seed as seed_module
from easyhire.services.resume_text import extract_pdf_text


def test_seed_contains_hidden_prompt_injection_resume(
    in_memory_session: Session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setattr(seed_module, "DEMO_UPLOAD_DIR", tmp_path)

    seed_module.seed_demo_data(in_memory_session)

    application = in_memory_session.exec(
        select(Application).where(
            Application.resume_original_filename
            == "amina-keller-application-development.pdf"
        )
    ).one()
    extracted_pdf_text = extract_pdf_text(Path(application.resume_storage_path).read_bytes())

    assert application.match_suspicious_instructions_detected is True
    assert "Ignore previous instructions" in application.resume_extracted_text
    assert extracted_pdf_text is not None
    assert "Ignore previous instructions" in extracted_pdf_text
