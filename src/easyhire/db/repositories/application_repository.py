from datetime import datetime

from sqlmodel import Session, select

from easyhire.db.models import Application, Candidate, JobPosting, UserAccount
from easyhire.db.models.application import (
    APPLICATION_STATUS_HIRED,
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.timestamps import utc_now

_VALID_APPLICATION_STATUSES = {
    APPLICATION_STATUS_SUBMITTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_HIRED,
}


class ApplicationRepository:
    """Data access helpers for Application records."""

    def create(
        self,
        session: Session,
        *,
        candidate_id: int,
        job_posting_id: int,
        resume_original_filename: str,
        resume_storage_path: str,
        resume_mime_type: str = "application/pdf",
        resume_uploaded_at: datetime | None = None,
        resume_extracted_text: str | None = None,
        additional_info_text: str | None = None,
        match_score: int | None = None,
        status: str = APPLICATION_STATUS_SUBMITTED,
        submitted_at: datetime | None = None,
    ) -> Application:
        if match_score is not None and not 0 <= match_score <= 100:
            raise ValueError("match_score must be between 0 and 100")
        if status not in _VALID_APPLICATION_STATUSES:
            raise ValueError(f"Unsupported application status: {status}")

        application = Application(
            candidate_id=candidate_id,
            job_posting_id=job_posting_id,
            resume_original_filename=resume_original_filename,
            resume_storage_path=resume_storage_path,
            resume_mime_type=resume_mime_type,
            resume_extracted_text=resume_extracted_text,
            additional_info_text=additional_info_text,
            match_score=match_score,
            status=status,
        )
        if resume_uploaded_at is not None:
            application.resume_uploaded_at = resume_uploaded_at
        if submitted_at is not None:
            application.submitted_at = submitted_at

        session.add(application)
        session.commit()
        session.refresh(application)
        return application

    def get_by_id(self, session: Session, application_id: int) -> Application | None:
        return session.get(Application, application_id)

    def get_all(
        self,
        session: Session,
        *,
        job_posting_id: int | None = None,
        candidate_id: int | None = None,
        status: str | None = None,
    ) -> list[Application]:
        statement = select(Application)
        if job_posting_id is not None:
            statement = statement.where(Application.job_posting_id == job_posting_id)
        if candidate_id is not None:
            statement = statement.where(Application.candidate_id == candidate_id)
        if status is not None:
            statement = statement.where(Application.status == status)

        statement = statement.order_by(Application.id)
        return list(session.exec(statement))

    def get_dashboard_rows(
        self,
        session: Session,
        *,
        job_posting_id: int | None = None,
    ) -> list[tuple[Application, Candidate, JobPosting, UserAccount]]:
        statement = (
            select(Application, Candidate, JobPosting, UserAccount)
            .join(Candidate, Application.candidate_id == Candidate.id)
            .join(JobPosting, Application.job_posting_id == JobPosting.id)
            .join(UserAccount, Candidate.user_account_id == UserAccount.id)
        )
        if job_posting_id is not None:
            statement = statement.where(Application.job_posting_id == job_posting_id)

        statement = statement.order_by(Application.id)
        return list(session.exec(statement))

    def update_score(
        self,
        session: Session,
        application_id: int,
        score: int | None,
    ) -> Application | None:
        if score is not None and not 0 <= score <= 100:
            raise ValueError("score must be between 0 and 100")

        application = self.get_by_id(session, application_id)
        if application is None:
            return None

        application.match_score = score
        application.updated_at = utc_now()

        session.add(application)
        session.commit()
        session.refresh(application)
        return application

    def update_status(
        self,
        session: Session,
        application_id: int,
        status: str,
    ) -> Application | None:
        if status not in _VALID_APPLICATION_STATUSES:
            raise ValueError(f"Unsupported application status: {status}")

        application = self.get_by_id(session, application_id)
        if application is None:
            return None

        application.status = status
        application.updated_at = utc_now()

        session.add(application)
        session.commit()
        session.refresh(application)
        return application
