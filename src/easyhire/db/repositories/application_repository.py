from datetime import datetime
from typing import NamedTuple

from sqlalchemy import func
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


class ApplicationDashboardRecord(NamedTuple):
    """Columns needed for the HR dashboard table."""

    id: int
    candidate_id: int
    candidate_name: str | None
    candidate_email: str | None
    candidate_phone: str | None
    candidate_linkedin_url: str | None
    job_posting_id: int
    job_posting_title: str | None
    resume_original_filename: str
    resume_uploaded_at: datetime
    match_score: int | None
    status: str
    submitted_at: datetime
    updated_at: datetime


class ApplicationDashboardDetailRecord(NamedTuple):
    """Columns needed for one HR dashboard detail view."""

    id: int
    candidate_id: int
    candidate_name: str | None
    candidate_email: str | None
    candidate_phone: str | None
    candidate_linkedin_url: str | None
    job_posting_id: int
    job_posting_title: str | None
    resume_original_filename: str
    resume_uploaded_at: datetime
    additional_info_text: str | None
    match_score: int | None
    status: str
    submitted_at: datetime
    updated_at: datetime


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
    ) -> list[ApplicationDashboardRecord]:
        """Return lightweight HR dashboard rows.

        Related candidate, job posting, or account rows can be missing because
        SQLite foreign-key restrictions are not enabled in the current project
        setup. The outer joins keep the application visible so the service can
        render fallback labels instead of silently hiding hiring activity.
        """
        statement = (
            select(
                Application.id,
                Application.candidate_id,
                Candidate.full_name,
                UserAccount.email,
                Candidate.phone,
                Candidate.linkedin_url,
                Application.job_posting_id,
                JobPosting.title,
                Application.resume_original_filename,
                Application.resume_uploaded_at,
                Application.match_score,
                Application.status,
                Application.submitted_at,
                Application.updated_at,
            )
            .outerjoin(Candidate, Application.candidate_id == Candidate.id)
            .outerjoin(JobPosting, Application.job_posting_id == JobPosting.id)
            .outerjoin(UserAccount, Candidate.user_account_id == UserAccount.id)
        )
        if job_posting_id is not None:
            statement = statement.where(Application.job_posting_id == job_posting_id)

        statement = statement.order_by(Application.id)
        return [ApplicationDashboardRecord(*row) for row in session.exec(statement)]

    def get_dashboard_row_detail(
        self,
        session: Session,
        application_id: int,
    ) -> ApplicationDashboardDetailRecord | None:
        """Return one HR dashboard detail row, including candidate free text."""
        statement = (
            select(
                Application.id,
                Application.candidate_id,
                Candidate.full_name,
                UserAccount.email,
                Candidate.phone,
                Candidate.linkedin_url,
                Application.job_posting_id,
                JobPosting.title,
                Application.resume_original_filename,
                Application.resume_uploaded_at,
                Application.additional_info_text,
                Application.match_score,
                Application.status,
                Application.submitted_at,
                Application.updated_at,
            )
            .outerjoin(Candidate, Application.candidate_id == Candidate.id)
            .outerjoin(JobPosting, Application.job_posting_id == JobPosting.id)
            .outerjoin(UserAccount, Candidate.user_account_id == UserAccount.id)
            .where(Application.id == application_id)
        )
        row = session.exec(statement).first()
        if row is None:
            return None
        return ApplicationDashboardDetailRecord(*row)

    def get_dashboard_status_counts(self, session: Session) -> dict[str, int]:
        """Return SQL-level application counts grouped by workflow status."""
        statement = select(Application.status, func.count(Application.id)).group_by(
            Application.status,
        )
        return {status: int(count) for status, count in session.exec(statement)}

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
