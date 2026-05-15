"""Seed local SQLite data for manually testing the HR dashboard.

This is temporary development data only. It writes real rows to the local
database so /dashboard still renders through the normal service layer.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

from sqlmodel import select

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from easyhire.core.security import hash_password  # noqa: E402
from easyhire.db.models import Application, Candidate, JobPosting, UserAccount  # noqa: E402
from easyhire.db.models.application import (  # noqa: E402
    APPLICATION_STATUS_HIRED,
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import (  # noqa: E402
    EMPLOYMENT_CONTRACT,
    EMPLOYMENT_FULL_TIME,
    JOB_LOCATION_HYBRID,
    JOB_LOCATION_ON_SITE,
    JOB_LOCATION_REMOTE,
    JOB_STATUS_DRAFT,
    JOB_STATUS_PUBLISHED,
)
from easyhire.db.models.user_account import ROLE_CANDIDATE, ROLE_HR_MANAGER  # noqa: E402
from easyhire.db.session import create_db_and_tables, get_session  # noqa: E402

DEMO_HR_EMAIL = "hr.demo@easyhire.local"
DEMO_PASSWORD = "demo-password"
DEMO_STORAGE_PREFIX = "data/uploads/demo-dashboard"
DEMO_CANDIDATES = [
    ("amina.keller@easyhire.local", "Amina Keller"),
    ("noah.meier@easyhire.local", "Noah Meier"),
    ("sofia.rossi@easyhire.local", "Sofia Rossi"),
    ("leo.baumann@easyhire.local", "Leo Baumann"),
    ("mara.stein@easyhire.local", "Mara Stein"),
    ("elias.meyer@easyhire.local", "Elias Meyer"),
]
DEMO_JOB_TITLES = [
    "Senior Frontend Developer",
    "Product Manager",
    "UI/UX Designer",
    "Data Analyst",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--clear",
        action="store_true",
        help="remove the temporary dashboard demo records from local SQLite",
    )
    args = parser.parse_args()

    create_db_and_tables()

    with get_session() as session:
        if args.clear:
            _clear_demo_data(session)
            print("Removed EasyHire dashboard demo data.")
            return

        hr_account = _get_or_create_user(
            session,
            email=DEMO_HR_EMAIL,
            role=ROLE_HR_MANAGER,
        )
        assert hr_account.id is not None

        postings = [
            _get_or_create_posting(
                session,
                created_by_user_account_id=hr_account.id,
                title="Senior Frontend Developer",
                department="Engineering",
                location="Zurich, ZH",
                location_type=JOB_LOCATION_HYBRID,
                employment_type=EMPLOYMENT_FULL_TIME,
                status=JOB_STATUS_PUBLISHED,
                published_days_ago=13,
                description="Build polished candidate-facing interfaces for EasyHire.",
                requirements_text="Python NiceGUI frontend testing accessibility",
            ),
            _get_or_create_posting(
                session,
                created_by_user_account_id=hr_account.id,
                title="Product Manager",
                department="Product",
                location="Geneva, GE",
                location_type=JOB_LOCATION_ON_SITE,
                employment_type=EMPLOYMENT_FULL_TIME,
                status=JOB_STATUS_PUBLISHED,
                published_days_ago=11,
                description="Shape recruiting workflows with HR stakeholders.",
                requirements_text="Product discovery roadmap analytics stakeholder management",
            ),
            _get_or_create_posting(
                session,
                created_by_user_account_id=hr_account.id,
                title="UI/UX Designer",
                department="Design",
                location="Remote",
                location_type=JOB_LOCATION_REMOTE,
                employment_type=EMPLOYMENT_FULL_TIME,
                status=JOB_STATUS_PUBLISHED,
                published_days_ago=9,
                description="Design simple applicant and HR manager experiences.",
                requirements_text="Figma prototyping UX research design systems",
            ),
            _get_or_create_posting(
                session,
                created_by_user_account_id=hr_account.id,
                title="Data Analyst",
                department="Analytics",
                location="Bern, BE",
                location_type=JOB_LOCATION_HYBRID,
                employment_type=EMPLOYMENT_CONTRACT,
                status=JOB_STATUS_DRAFT,
                published_days_ago=None,
                description="Analyze recruiting funnel and matching quality data.",
                requirements_text="SQL Python reporting data visualization",
            ),
        ]

        candidates = [
            _get_or_create_candidate(session, email=email, full_name=full_name)
            for email, full_name in DEMO_CANDIDATES
        ]

        application_specs = [
            (
                candidates[0],
                postings[0],
                "amina-keller.pdf",
                94,
                APPLICATION_STATUS_SHORTLISTED,
                1,
            ),
            (
                candidates[1],
                postings[0],
                "noah-meier.pdf",
                86,
                APPLICATION_STATUS_REVIEWED,
                2,
            ),
            (
                candidates[2],
                postings[1],
                "sofia-rossi.pdf",
                78,
                APPLICATION_STATUS_INTERVIEW,
                3,
            ),
            (
                candidates[3],
                postings[2],
                "leo-baumann.pdf",
                67,
                APPLICATION_STATUS_SUBMITTED,
                4,
            ),
            (
                candidates[4],
                postings[1],
                "mara-stein.pdf",
                51,
                APPLICATION_STATUS_REJECTED,
                5,
            ),
            (
                candidates[5],
                postings[2],
                "elias-meyer.pdf",
                89,
                APPLICATION_STATUS_HIRED,
                6,
            ),
        ]
        for candidate, posting, filename, score, status, days_ago in application_specs:
            _get_or_create_application(
                session,
                candidate=candidate,
                posting=posting,
                filename=filename,
                match_score=score,
                status=status,
                submitted_days_ago=days_ago,
            )

    print("Seeded EasyHire dashboard demo data.")
    print(f"HR login: {DEMO_HR_EMAIL}")
    print(f"Password: {DEMO_PASSWORD}")
    print("Open: http://127.0.0.1:8001/dashboard")


def _get_or_create_user(session, *, email: str, role: str) -> UserAccount:
    user = session.exec(select(UserAccount).where(UserAccount.email == email)).first()
    if user is not None:
        user.role = role
        user.password_hash = hash_password(DEMO_PASSWORD)
        user.is_active = True
        session.add(user)
        session.commit()
        session.refresh(user)
        return user

    user = UserAccount(
        email=email,
        password_hash=hash_password(DEMO_PASSWORD),
        role=role,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    assert user.id is not None
    return user


def _get_or_create_candidate(session, *, email: str, full_name: str) -> Candidate:
    user = _get_or_create_user(session, email=email, role=ROLE_CANDIDATE)
    candidate = session.exec(
        select(Candidate).where(Candidate.user_account_id == user.id)
    ).first()
    if candidate is not None:
        return candidate

    candidate = Candidate(user_account_id=user.id, full_name=full_name)
    session.add(candidate)
    session.commit()
    session.refresh(candidate)
    assert candidate.id is not None
    return candidate


def _get_or_create_posting(
    session,
    *,
    created_by_user_account_id: int,
    title: str,
    department: str,
    location: str,
    location_type: str,
    employment_type: str,
    status: str,
    published_days_ago: int | None,
    description: str,
    requirements_text: str,
) -> JobPosting:
    posting = session.exec(select(JobPosting).where(JobPosting.title == title)).first()
    if posting is not None:
        return posting

    published_at = None
    if status == JOB_STATUS_PUBLISHED and published_days_ago is not None:
        published_at = datetime.now(timezone.utc) - timedelta(days=published_days_ago)

    posting = JobPosting(
        created_by_user_account_id=created_by_user_account_id,
        title=title,
        department=department,
        location=location,
        location_type=location_type,
        employment_type=employment_type,
        description=description,
        requirements_text=requirements_text,
        status=status,
        published_at=published_at,
        currency="CHF",
    )
    session.add(posting)
    session.commit()
    session.refresh(posting)
    assert posting.id is not None
    return posting


def _get_or_create_application(
    session,
    *,
    candidate: Candidate,
    posting: JobPosting,
    filename: str,
    match_score: int,
    status: str,
    submitted_days_ago: int,
) -> Application:
    assert candidate.id is not None
    assert posting.id is not None
    application = session.exec(
        select(Application)
        .where(Application.candidate_id == candidate.id)
        .where(Application.job_posting_id == posting.id)
    ).first()
    if application is not None:
        return application

    submitted_at = datetime.now(timezone.utc) - timedelta(days=submitted_days_ago)
    application = Application(
        candidate_id=candidate.id,
        job_posting_id=posting.id,
        resume_original_filename=filename,
        resume_storage_path=f"{DEMO_STORAGE_PREFIX}-{candidate.id}-{posting.id}.pdf",
        resume_mime_type="application/pdf",
        resume_uploaded_at=submitted_at,
        resume_extracted_text="Demo resume text for dashboard UI testing.",
        additional_info_text="Temporary demo application for dashboard UI testing.",
        match_score=match_score,
        status=status,
        submitted_at=submitted_at,
        updated_at=submitted_at,
    )
    session.add(application)
    session.commit()
    session.refresh(application)
    return application


def _clear_demo_data(session) -> None:
    applications = session.exec(
        select(Application).where(
            Application.resume_storage_path.like(f"{DEMO_STORAGE_PREFIX}%")
        )
    ).all()
    for application in applications:
        session.delete(application)

    for title in DEMO_JOB_TITLES:
        posting = session.exec(
            select(JobPosting).where(JobPosting.title == title)
        ).first()
        if posting is not None:
            session.delete(posting)

    for email, _ in DEMO_CANDIDATES:
        user = session.exec(select(UserAccount).where(UserAccount.email == email)).first()
        if user is None:
            continue
        candidate = session.exec(
            select(Candidate).where(Candidate.user_account_id == user.id)
        ).first()
        if candidate is not None:
            session.delete(candidate)
        session.delete(user)

    hr_user = session.exec(
        select(UserAccount).where(UserAccount.email == DEMO_HR_EMAIL)
    ).first()
    if hr_user is not None:
        session.delete(hr_user)

    session.commit()


if __name__ == "__main__":
    main()
