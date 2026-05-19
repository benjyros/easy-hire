from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from sqlmodel import Session, select

from easyhire.core.security import hash_password
from easyhire.db.models import Application, Candidate, JobPosting, UserAccount
from easyhire.db.models.application import (
    APPLICATION_STATUS_INTERVIEW,
    APPLICATION_STATUS_REJECTED,
    APPLICATION_STATUS_REVIEWED,
    APPLICATION_STATUS_SHORTLISTED,
    APPLICATION_STATUS_SUBMITTED,
)
from easyhire.db.models.job_posting import (
    EMPLOYMENT_FULL_TIME,
    JOB_LOCATION_HYBRID,
    JOB_LOCATION_ON_SITE,
    JOB_STATUS_DRAFT,
    JOB_STATUS_PUBLISHED,
)
from easyhire.db.models.user_account import (
    ROLE_CANDIDATE,
    ROLE_HR_MANAGER,
    normalize_user_account_email,
)

DEMO_PASSWORD = "easyhire-demo"
DEMO_HR_EMAIL = "nora.keller@easyhire.example"
DEMO_CANDIDATE_EMAIL = "luca.meier@easyhire.example"
DEMO_UPLOAD_DIR = Path("data/uploads/seeded")

_DEMO_CANDIDATES = (
    {
        "email": DEMO_CANDIDATE_EMAIL,
        "full_name": "Luca Meier",
        "phone": "+41 79 555 01 01",
        "linkedin_url": "https://www.linkedin.com/in/luca-meier-demo",
    },
    {
        "email": "amina.keller@easyhire.example",
        "full_name": "Amina Keller",
        "phone": "+41 78 555 01 02",
        "linkedin_url": "https://www.linkedin.com/in/amina-keller-demo",
    },
    {
        "email": "noah.schmid@easyhire.example",
        "full_name": "Noah Schmid",
        "phone": "+41 79 555 01 03",
        "linkedin_url": "https://www.linkedin.com/in/noah-schmid-demo",
    },
    {
        "email": "sofia.rossi@easyhire.example",
        "full_name": "Sofia Rossi",
        "phone": "+41 76 555 01 04",
        "linkedin_url": "https://www.linkedin.com/in/sofia-rossi-demo",
    },
    {
        "email": "levin.baumann@easyhire.example",
        "full_name": "Levin Baumann",
        "phone": "+41 78 555 01 05",
        "linkedin_url": "https://www.linkedin.com/in/levin-baumann-demo",
    },
    {
        "email": "mia.frei@easyhire.example",
        "full_name": "Mia Frei",
        "phone": "+41 79 555 01 06",
        "linkedin_url": "https://www.linkedin.com/in/mia-frei-demo",
    },
)

_DEMO_JOB_POSTINGS = (
    {
        "title": "Junior Informatiker/in Application Development",
        "department": "Engineering",
        "location": "Zurich, ZH",
        "location_type": JOB_LOCATION_HYBRID,
        "employment_type": EMPLOYMENT_FULL_TIME,
        "status": JOB_STATUS_PUBLISHED,
        "published_days_ago": 14,
        "description": (
            "Build internal recruiting tools in Python, improve SQLModel data flows, "
            "and collaborate closely with HR and product teams in Zurich."
        ),
        "requirements_text": (
            "Python, SQL, object-oriented programming, clean code, and clear communication."
        ),
        "responsibilities_text": (
            "Develop new product features, review code, and support reliable local deployments."
        ),
        "nice_to_have_text": "NiceGUI, FastAPI, SQLite, and CI basics.",
        "salary_min": Decimal("85000.00"),
        "salary_max": Decimal("98000.00"),
    },
    {
        "title": "Data Analyst",
        "department": "Analytics",
        "location": "Bern, BE",
        "location_type": JOB_LOCATION_HYBRID,
        "employment_type": EMPLOYMENT_FULL_TIME,
        "status": JOB_STATUS_PUBLISHED,
        "published_days_ago": 11,
        "description": (
            "Analyze funnel metrics, prepare dashboard insights, and support data-driven hiring decisions."
        ),
        "requirements_text": "SQL, Python, dashboards, business analysis, and stakeholder communication.",
        "responsibilities_text": "Build reports, validate data quality, and explain trends to HR managers.",
        "nice_to_have_text": "Experience with recruiting metrics and lightweight automation.",
        "salary_min": Decimal("80000.00"),
        "salary_max": Decimal("95000.00"),
    },
    {
        "title": "ICT Support Specialist",
        "department": "IT Operations",
        "location": "Basel, BS",
        "location_type": JOB_LOCATION_ON_SITE,
        "employment_type": EMPLOYMENT_FULL_TIME,
        "status": JOB_STATUS_PUBLISHED,
        "published_days_ago": 8,
        "description": (
            "Support workplace devices, user accounts, and office IT operations for a growing Swiss team."
        ),
        "requirements_text": (
            "Windows and macOS support, identity management, ticket handling, and customer focus."
        ),
        "responsibilities_text": "Resolve incidents, prepare hardware, and maintain access for new joiners.",
        "nice_to_have_text": "Knowledge of Microsoft 365 and onboarding workflows.",
        "salary_min": Decimal("72000.00"),
        "salary_max": Decimal("86000.00"),
    },
    {
        "title": "Frontend Developer",
        "department": "Product & UX",
        "location": "Lausanne, VD",
        "location_type": JOB_LOCATION_HYBRID,
        "employment_type": EMPLOYMENT_FULL_TIME,
        "status": JOB_STATUS_DRAFT,
        "published_days_ago": None,
        "description": (
            "Design and implement polished candidate-facing flows with accessible, modern UI patterns."
        ),
        "requirements_text": "Frontend architecture, UX thinking, CSS, and collaborative product delivery.",
        "responsibilities_text": "Refine application flows, improve visual quality, and partner with design.",
        "nice_to_have_text": "NiceGUI or Vue-based experience.",
        "salary_min": Decimal("90000.00"),
        "salary_max": Decimal("105000.00"),
    },
)

_DEMO_APPLICATIONS = (
    {
        "candidate_email": "amina.keller@easyhire.example",
        "job_title": "Junior Informatiker/in Application Development",
        "filename": "amina-keller-application-development.pdf",
        "match_score": 94,
        "status": APPLICATION_STATUS_SHORTLISTED,
        "submitted_days_ago": 2,
        "resume_lines": (
            "Amina Keller",
            "Zurich, Switzerland",
            "Skills: Python, SQLModel, FastAPI, testing",
            "Experience: 3 years building internal tools and HR workflows",
            "Education: BSc in Computer Science, FHNW",
        ),
        "additional_info_text": "Available within one month and open to hybrid work in Zurich.",
    },
    {
        "candidate_email": "noah.schmid@easyhire.example",
        "job_title": "Junior Informatiker/in Application Development",
        "filename": "noah-schmid-application-development.pdf",
        "match_score": 87,
        "status": APPLICATION_STATUS_REVIEWED,
        "submitted_days_ago": 3,
        "resume_lines": (
            "Noah Schmid",
            "Winterthur, Switzerland",
            "Skills: Python, SQLite, REST APIs, CI",
            "Experience: apprenticeship and junior backend work in a Swiss SME",
            "Education: Informatiker EFZ, application development",
        ),
        "additional_info_text": "Interested in backend-heavy roles with close product collaboration.",
    },
    {
        "candidate_email": "sofia.rossi@easyhire.example",
        "job_title": "Data Analyst",
        "filename": "sofia-rossi-data-analyst.pdf",
        "match_score": 82,
        "status": APPLICATION_STATUS_INTERVIEW,
        "submitted_days_ago": 4,
        "resume_lines": (
            "Sofia Rossi",
            "Bern, Switzerland",
            "Skills: SQL, Python, Power BI, stakeholder communication",
            "Experience: analytics and reporting for operations and HR teams",
            "Education: MSc in Business Analytics",
        ),
        "additional_info_text": "Can start in six weeks and prefers Bern or hybrid work.",
    },
    {
        "candidate_email": "levin.baumann@easyhire.example",
        "job_title": "ICT Support Specialist",
        "filename": "levin-baumann-ict-support.pdf",
        "match_score": 74,
        "status": APPLICATION_STATUS_SUBMITTED,
        "submitted_days_ago": 5,
        "resume_lines": (
            "Levin Baumann",
            "Basel, Switzerland",
            "Skills: device setup, Microsoft 365, identity management, user support",
            "Experience: 4 years in IT support across mixed Windows and macOS environments",
            "Education: ICT Support vocational training",
        ),
        "additional_info_text": "Happy to work fully on site in Basel.",
    },
    {
        "candidate_email": "mia.frei@easyhire.example",
        "job_title": "Data Analyst",
        "filename": "mia-frei-data-analyst.pdf",
        "match_score": 68,
        "status": APPLICATION_STATUS_REJECTED,
        "submitted_days_ago": 6,
        "resume_lines": (
            "Mia Frei",
            "Lucerne, Switzerland",
            "Skills: Excel, SQL, dashboards, process improvement",
            "Experience: business operations reporting and KPI monitoring",
            "Education: BSc in Business Information Technology",
        ),
        "additional_info_text": "Open to junior analytics roles with mentoring.",
    },
)


def seed_demo_data_if_empty(session: Session) -> bool:
    existing_account_id = session.exec(select(UserAccount.id).limit(1)).first()
    if existing_account_id is not None:
        return False

    seed_demo_data(session)
    return True


def seed_demo_data(session: Session) -> None:
    DEMO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    hr_account = _get_or_create_user(
        session,
        email=DEMO_HR_EMAIL,
        role=ROLE_HR_MANAGER,
    )
    assert hr_account.id is not None

    candidates_by_email: dict[str, Candidate] = {}
    for candidate_data in _DEMO_CANDIDATES:
        candidate = _get_or_create_candidate(session, **candidate_data)
        candidates_by_email[candidate_data["email"]] = candidate

    postings_by_title: dict[str, JobPosting] = {}
    for posting_data in _DEMO_JOB_POSTINGS:
        posting = _get_or_create_posting(
            session,
            created_by_user_account_id=hr_account.id,
            **posting_data,
        )
        postings_by_title[posting_data["title"]] = posting

    for application_data in _DEMO_APPLICATIONS:
        candidate = candidates_by_email[application_data["candidate_email"]]
        posting = postings_by_title[application_data["job_title"]]
        _get_or_create_application(
            session,
            candidate=candidate,
            posting=posting,
            filename=application_data["filename"],
            match_score=application_data["match_score"],
            status=application_data["status"],
            submitted_days_ago=application_data["submitted_days_ago"],
            resume_lines=application_data["resume_lines"],
            additional_info_text=application_data["additional_info_text"],
        )


def clear_demo_data(session: Session) -> None:
    demo_candidate_ids: list[int] = []
    demo_user_ids: list[int] = []
    for email in _demo_candidate_emails():
        user = session.exec(
            select(UserAccount).where(UserAccount.email == normalize_user_account_email(email))
        ).first()
        if user is None:
            continue
        if user.id is not None:
            demo_user_ids.append(user.id)
        candidate = session.exec(
            select(Candidate).where(Candidate.user_account_id == user.id)
        ).first()
        if candidate is not None and candidate.id is not None:
            demo_candidate_ids.append(candidate.id)

    demo_posting_ids: list[int] = []
    for title in _demo_job_titles():
        posting = session.exec(select(JobPosting).where(JobPosting.title == title)).first()
        if posting is not None and posting.id is not None:
            demo_posting_ids.append(posting.id)

    demo_prefix = f"{DEMO_UPLOAD_DIR.as_posix()}/"
    for application in session.exec(select(Application)).all():
        if (
            application.candidate_id in demo_candidate_ids
            or application.job_posting_id in demo_posting_ids
            or application.resume_storage_path.startswith(demo_prefix)
        ):
            session.delete(application)

    for candidate_id in demo_candidate_ids:
        candidate = session.get(Candidate, candidate_id)
        if candidate is not None:
            session.delete(candidate)

    for posting_id in demo_posting_ids:
        posting = session.get(JobPosting, posting_id)
        if posting is not None:
            session.delete(posting)

    hr_user = session.exec(
        select(UserAccount).where(UserAccount.email == normalize_user_account_email(DEMO_HR_EMAIL))
    ).first()
    if hr_user is not None:
        session.delete(hr_user)

    for user_id in demo_user_ids:
        user = session.get(UserAccount, user_id)
        if user is not None:
            session.delete(user)

    session.commit()

    if DEMO_UPLOAD_DIR.exists():
        for pdf_path in DEMO_UPLOAD_DIR.glob("*.pdf"):
            pdf_path.unlink(missing_ok=True)


def _get_or_create_user(session: Session, *, email: str, role: str) -> UserAccount:
    normalized_email = normalize_user_account_email(email)
    user = session.exec(select(UserAccount).where(UserAccount.email == normalized_email)).first()
    if user is None:
        user = UserAccount(
            email=normalized_email,
            password_hash=hash_password(DEMO_PASSWORD),
            role=role,
            is_active=True,
        )
    else:
        user.password_hash = hash_password(DEMO_PASSWORD)
        user.role = role
        user.is_active = True

    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def _get_or_create_candidate(
    session: Session,
    *,
    email: str,
    full_name: str,
    phone: str,
    linkedin_url: str,
) -> Candidate:
    user = _get_or_create_user(session, email=email, role=ROLE_CANDIDATE)
    assert user.id is not None

    candidate = session.exec(
        select(Candidate).where(Candidate.user_account_id == user.id)
    ).first()
    if candidate is None:
        candidate = Candidate(
            user_account_id=user.id,
            full_name=full_name,
            phone=phone,
            linkedin_url=linkedin_url,
        )
    else:
        candidate.full_name = full_name
        candidate.phone = phone
        candidate.linkedin_url = linkedin_url

    session.add(candidate)
    session.commit()
    session.refresh(candidate)
    return candidate


def _get_or_create_posting(
    session: Session,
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
    responsibilities_text: str,
    nice_to_have_text: str,
    salary_min: Decimal,
    salary_max: Decimal,
) -> JobPosting:
    posting = session.exec(select(JobPosting).where(JobPosting.title == title)).first()

    published_at = None
    if status == JOB_STATUS_PUBLISHED and published_days_ago is not None:
        published_at = datetime.now(timezone.utc) - timedelta(days=published_days_ago)

    if posting is None:
        posting = JobPosting(
            created_by_user_account_id=created_by_user_account_id,
            title=title,
            department=department,
            location=location,
            location_type=location_type,
            employment_type=employment_type,
            description=description,
            requirements_text=requirements_text,
            responsibilities_text=responsibilities_text,
            nice_to_have_text=nice_to_have_text,
            salary_min=salary_min,
            salary_max=salary_max,
            currency="CHF",
            status=status,
            published_at=published_at,
        )
    else:
        posting.created_by_user_account_id = created_by_user_account_id
        posting.department = department
        posting.location = location
        posting.location_type = location_type
        posting.employment_type = employment_type
        posting.description = description
        posting.requirements_text = requirements_text
        posting.responsibilities_text = responsibilities_text
        posting.nice_to_have_text = nice_to_have_text
        posting.salary_min = salary_min
        posting.salary_max = salary_max
        posting.currency = "CHF"
        posting.status = status
        posting.published_at = published_at

    session.add(posting)
    session.commit()
    session.refresh(posting)
    return posting


def _get_or_create_application(
    session: Session,
    *,
    candidate: Candidate,
    posting: JobPosting,
    filename: str,
    match_score: int,
    status: str,
    submitted_days_ago: int,
    resume_lines: tuple[str, ...],
    additional_info_text: str,
) -> Application:
    assert candidate.id is not None
    assert posting.id is not None

    application = session.exec(
        select(Application)
        .where(Application.candidate_id == candidate.id)
        .where(Application.job_posting_id == posting.id)
    ).first()

    submitted_at = datetime.now(timezone.utc) - timedelta(days=submitted_days_ago)
    resume_path = DEMO_UPLOAD_DIR / filename
    _write_demo_resume_pdf(resume_path, resume_lines)
    resume_storage_path = resume_path.as_posix()
    resume_extracted_text = "\n".join(resume_lines)

    if application is None:
        application = Application(
            candidate_id=candidate.id,
            job_posting_id=posting.id,
            resume_original_filename=filename,
            resume_storage_path=resume_storage_path,
            resume_mime_type="application/pdf",
            resume_uploaded_at=submitted_at,
            resume_extracted_text=resume_extracted_text,
            additional_info_text=additional_info_text,
            match_score=match_score,
            status=status,
            submitted_at=submitted_at,
            updated_at=submitted_at,
        )
    else:
        application.resume_original_filename = filename
        application.resume_storage_path = resume_storage_path
        application.resume_mime_type = "application/pdf"
        application.resume_uploaded_at = submitted_at
        application.resume_extracted_text = resume_extracted_text
        application.additional_info_text = additional_info_text
        application.match_score = match_score
        application.status = status
        application.submitted_at = submitted_at
        application.updated_at = submitted_at

    session.add(application)
    session.commit()
    session.refresh(application)
    return application


def _write_demo_resume_pdf(path: Path, lines: tuple[str, ...]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_build_simple_pdf(lines))


def _build_simple_pdf(lines: tuple[str, ...]) -> bytes:
    safe_lines = [line for line in lines if line]
    content_parts = ["BT", "/F1 12 Tf", "72 760 Td"]
    for index, line in enumerate(safe_lines):
        if index > 0:
            content_parts.append("0 -18 Td")
        content_parts.append(f"({_escape_pdf_text(line)}) Tj")
    content_parts.append("ET")
    stream = "\n".join(content_parts).encode("latin-1", "replace")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        ),
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(pdf)


def _escape_pdf_text(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def _demo_candidate_emails() -> tuple[str, ...]:
    return tuple(candidate["email"] for candidate in _DEMO_CANDIDATES)


def _demo_job_titles() -> tuple[str, ...]:
    return tuple(posting["title"] for posting in _DEMO_JOB_POSTINGS)
