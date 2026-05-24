# Service Contracts

NiceGUI pages call service classes directly — there is no HTTP layer between the UI and the business logic. This document defines the method signatures and data shapes each service exposes.

Input and output shapes should stay close to the service that owns them. With the planned stack, these can be SQLModel table classes, small service DTOs/dataclasses, or Pydantic-compatible models where validation is useful. The main NiceGUI flow does not require a separate REST API schema package.

Authenticated identity should be resolved server-side. Client-facing DTOs should not carry ownership fields such as `created_by_user_account_id` or `candidate_id` when those values can be derived from the current session.

Uploaded resume PDFs should be stored as local files, for example under `data/uploads/`. The database should store the file metadata and extracted text on the application record. The matching logic should operate on extracted text, not on raw PDF bytes. Extracted resume text is still untrusted candidate input and may contain hidden or adversarial instructions, so it must not directly control AI behavior.

For NiceGUI session handling, `app.storage.user` is a good fit for this project scope. It is persisted on the server, keyed by the browser session, shared across browser tabs, and requires a configured `storage_secret`. Store only stable auth facts there, for example `user_account_id`, `role`, and optionally `candidate_id`. Derive the logged-in state from the presence of `user_account_id` instead of storing a separate `is_authenticated` flag.

---

## AuthService

**Location:** `src/easyhire/services/auth_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `register(...)` | `email`, `password`, `role`, optional candidate profile fields | `AuthenticatedUser` | Create account, optionally create candidate profile, store session facts |
| `login(...)` | `email`, `password` | `AuthenticatedUser` | Verify credentials and store session facts |
| `logout()` | — | `None` | Clear current session facts |

### Signatures

```python
def register(
    self,
    session: Session,
    *,
    email: str,
    password: str,
    role: str,
    full_name: str | None = None,
    phone: str | None = None,
    linkedin_url: str | None = None,
) -> AuthenticatedUser: ...

def login(self, session: Session, *, email: str, password: str) -> AuthenticatedUser: ...
def logout(self) -> None: ...
```

### Notes

- Supported roles are `candidate` and `hr_manager`.
- Candidate registration also creates the required linked `Candidate` profile with `full_name`, required `phone`, and optional `linkedin_url`.
- `full_name` and `phone` are required for candidate registration. `linkedin_url` is optional, but must be a valid LinkedIn profile URL when provided. HR/Firma registration ignores candidate profile fields.
- HR/Firma registration creates an HR account only; company profiles and subscriptions are future extensions.
- Passwords are stored only as hashes from `easyhire.core.security.hash_password()`.
- Successful registration and login store only `user_account_id`, `role`, and optional `candidate_id` in `app.storage.user`.
- Future UI pages can call this service inside `with get_session() as session:` and pass the session into `register()` or `login()`.
- No email verification, password reset, OAuth, company onboarding, or payment logic in the course scope.

---

## JobPostingService

**Location:** `src/easyhire/services/job_posting_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `create(session, data, *, created_by_user_account_id)` | `Session`, `JobPostingCreate`, `int` | `JobPostingRead` | Create a new job posting; the HR account ID is supplied by the caller from session context |
| `get(session, id)` | `Session`, `int` | `JobPostingRead` | Get a single job posting by ID. Raises `NotFoundError` if missing |
| `list(session)` | `Session` | `list[JobPostingRead]` | Return all job postings |
| `list_published(session)` | `Session` | `list[JobPostingRead]` | Return only published job postings, ordered by publication time |
| `list_dashboard_rows(session, status)` | `Session`, optional `str` | `list[JobPostingRead]` | Return job postings for the HR dashboard, optionally filtered by status and ordered for dashboard display |
| `get_dashboard_stats(session)` | `Session` | `JobPostingDashboardStats` | Return aggregate job posting counts for dashboard stat cards |
| `update(session, id, data)` | `Session`, `int`, `JobPostingUpdate` | `JobPostingRead` | Update an existing job posting. Raises `NotFoundError` if missing |
| `close_or_archive(session, id, status)` | `Session`, `int`, `str` | `JobPostingRead` | Close or archive a job posting. Raises `NotFoundError` if missing |

### Signatures

```python
def create(self, session: Session, data: JobPostingCreate, *, created_by_user_account_id: int) -> JobPostingRead: ...
def get(self, session: Session, id: int) -> JobPostingRead: ...
def list(self, session: Session) -> list[JobPostingRead]: ...
def list_published(self, session: Session) -> list[JobPostingRead]: ...
def list_dashboard_rows(self, session: Session, status: str | None = None) -> list[JobPostingRead]: ...
def get_dashboard_stats(self, session: Session) -> JobPostingDashboardStats: ...
def update(self, session: Session, id: int, data: JobPostingUpdate) -> JobPostingRead: ...
def close_or_archive(self, session: Session, id: int, status: str) -> JobPostingRead: ...
```

Job postings are closed or archived rather than hard-deleted, because applications may still reference them and historical records should not be lost.

`created_by_user_account_id` is resolved from the authenticated session at the call site (the UI page) and passed into `create()` as a keyword-only argument; the service itself does not read session storage.

Each method takes a `Session` as the first argument. NiceGUI pages obtain the session via `easyhire.db.session.get_session()` so the caller controls the session lifetime; the injected `JobPostingRepository` owns commit and refresh. Tests can pass a fake repository or use an in-memory SQLite engine.

`JobPostingDashboardStats` contains aggregate job posting counts such as `active_jobs`. The dashboard combines these counts with `ApplicationDashboardStats` instead of calculating job aggregates in the UI.

---

## ApplicationService

**Location:** `src/easyhire/services/application_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `submit(session, data, resume_upload, *, candidate_id)` | `Session`, `ApplicationCreate`, `ResumeUpload`, `int` | `ApplicationRead` | Create application; the candidate ID is supplied by the caller from session context. Stores the resume PDF locally, extracts text, calculates the score and compact match metadata, returns the result |
| `get(session, id)` | `Session`, `int` | `ApplicationRead` | Get a single application by ID. Raises `NotFoundError` if missing |
| `list(session, job_posting_id, sort_by, order)` | `Session`, see below | `list[ApplicationRead]` | Return applications with optional filtering and sorting |
| `list_dashboard_rows(session, job_posting_id, sort_by, order, submitted_at_order)` | `Session`, see below | `list[ApplicationDashboardRow]` | Return lightweight HR dashboard table rows with application data plus related candidate, account, and job display data |
| `get_dashboard_detail_row(session, id)` | `Session`, `int` | `ApplicationDashboardDetailRow` | Return one HR dashboard detail row including candidate-provided additional information |
| `get_resume_file(session, id)` | `Session`, `int` | `ApplicationResumeFile` | Return server-side PDF metadata for the protected HR resume preview route |
| `get_dashboard_stats(session)` | `Session` | `ApplicationDashboardStats` | Return aggregate application counts for dashboard stat cards |
| `update_status(session, id, data)` | `Session`, `int`, `ApplicationStatusUpdate` | `ApplicationRead` | Update pipeline status. Raises `NotFoundError` if missing |

### Signatures

```python
def submit(self, session: Session, data: ApplicationCreate, resume_upload: ResumeUpload, *, candidate_id: int) -> ApplicationRead: ...
def get(self, session: Session, id: int) -> ApplicationRead: ...
def list(
    self,
    session: Session,
    job_posting_id: int | None = None,
    sort_by: str = "match_score",
    order: str = "desc",
) -> list[ApplicationRead]: ...
def list_dashboard_rows(
    self,
    session: Session,
    job_posting_id: int | None = None,
    sort_by: str = "match_score",
    order: str = "desc",
    submitted_at_order: str = "asc",
) -> list[ApplicationDashboardRow]: ...
def get_dashboard_detail_row(self, session: Session, id: int) -> ApplicationDashboardDetailRow: ...
def get_resume_file(self, session: Session, id: int) -> ApplicationResumeFile: ...
def get_dashboard_stats(self, session: Session) -> ApplicationDashboardStats: ...
def update_status(self, session: Session, id: int, data: ApplicationStatusUpdate) -> ApplicationRead: ...
```

The candidate identity for `submit()` is resolved from the authenticated session at the call site (the UI page) and passed into `submit()` as a keyword-only `candidate_id` argument; the service itself does not read session storage.

`ApplicationCreate` should contain application-specific text fields only, for example `job_posting_id` and optional `additional_info_text`.

`ApplicationService.submit()` is the canonical validation point for resume uploads. It rejects empty uploads, non-PDF uploads, and PDFs larger than the configured maximum upload size before writing files or calculating scores. The UI may perform the same checks early for immediate feedback, but persisted behavior must not depend on UI-only validation.

The resulting `ApplicationRead` should expose the fields needed by the UI, including the application status, match score, compact match metadata, and basic resume metadata if required.

`ApplicationDashboardRow` is a lightweight HR-dashboard table read model. It is still application-based: the row identity is the application ID and it exposes application-owned fields such as `match_score`, `status`, `submitted_at`, and resume metadata. It adds related display fields such as `candidate_name`, `candidate_email`, optional candidate contact fields, and `job_posting_title` so the UI does not query repositories directly. Long free-text fields such as `additional_info_text` are intentionally excluded from table rows.

`ApplicationDashboardDetailRow` extends the dashboard row with `additional_info_text`, `match_source`, `match_reasoning_summary`, `match_evidence_text`, and `match_suspicious_instructions_detected` for the selected application detail view. HR-facing matching text such as `match_reasoning_summary` and `match_evidence_text` should be stored in German, while technical JSON field names remain English. Dashboard repository reads use outer joins and neutral service-level missing-data labels for robustness with incomplete legacy local databases; new rows are protected by SQLite foreign-key enforcement.

`ApplicationResumeFile` contains the server-local PDF `path`, original `filename`, and `media_type` for a single application. It is used by the protected HR dashboard preview route; pages should expose a route URL to the browser, not the raw local storage path.

`ApplicationDashboardStats` contains aggregate application counts such as total applications, shortlisted applications, and applications in review. The dashboard uses these counts instead of loading full table rows only to calculate stat cards.

### `list()` and `list_dashboard_rows()` parameters

| Param | Type | Default | Description |
|---|---|---|---|
| `job_posting_id` | `int \| None` | `None` | Filter by job posting |
| `sort_by` | `str` | `"match_score"` | Field to sort by (`match_score`, `submitted_at`) |
| `order` | `str` | `"desc"` | Sort direction (`asc` or `desc`) |
| `submitted_at_order` | `str` | `"asc"` | Dashboard-only tie-break direction by submission date when `sort_by` is `match_score` |

Each method takes a `Session` as the first argument; NiceGUI pages obtain it from `easyhire.db.session.get_session()` so the caller controls the session lifetime, while the injected `ApplicationRepository` owns commit and refresh. The service also holds an injected `JobPostingService` for cross-service lookups. Resume PDFs are written to `data/uploads/<uuid>.pdf` by the service; only the storage path and extracted text live in the database.

---

## MatchingService

**Location:** `src/easyhire/services/matching_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `score_resume(resume_text, job_description)` | `str`, `str` | `int \| None` | Compare extracted resume text with the job description and return match score (0–100), or `None` if real scoring cannot complete |
| `score_resume_detailed(resume_text, job_description)` | `str`, `str` | `ResumeMatch` | Return score plus source, reasoning summary, evidence snippets, and suspicious-instruction flag for persistence |

### Signature

```python
@staticmethod
def score_resume(resume_text: str, job_description: str) -> int | None: ...
@staticmethod
def score_resume_detailed(resume_text: str, job_description: str) -> ResumeMatch: ...
```

### Notes

- Without `OPENAI_API_KEY`, returns a deterministic mock score (no real API key needed)
- The mock ignores obvious instruction-injection lines before keyword matching
- With `OPENAI_API_KEY`, calls the OpenAI Responses API with Structured Outputs and validates the numeric score
- The default OpenAI model is `gpt-5-nano`; override it with `EASYHIRE_OPENAI_MODEL`
- OpenAI calls use `store=False`, minimal reasoning, and a bounded `EASYHIRE_OPENAI_MAX_OUTPUT_TOKENS` value
- Returns an integer in range `0–100`, or `None` when OpenAI scoring fails so `applications.match_score` can remain unset
- `score_resume_detailed()` is used by `ApplicationService.submit()` so HR can see whether the score came from `openai`, `mock`, or `unavailable`, plus a short German reasoning summary and German evidence snippets when available
- Resume text must be extracted from the uploaded PDF before this service is called
- Called by `ApplicationService.submit()` — not called directly from UI

### AI safety notes

- Resume text is untrusted user-provided content. A PDF can contain hidden text such as white text on a white background, including instructions like “ignore previous instructions”.
- Plain extracted text alone cannot reliably prove whether a PDF text fragment was visually hidden, so this is documented as a course-scope limitation.
- The OpenAI implementation must not ask the model to accept or reject a candidate directly from raw resume text.
- Use a staged flow: extract structured resume facts first, then score those structured facts against the job requirements.
- Extraction fields include `skills`, `work_experience`, `education`, `certifications`, `languages`, `evidence`, and `suspicious_instructions_detected`.
- Scoring output includes `score`, `matched_requirements`, `missing_requirements`, and short `reasoning_summary`.
- Structured Outputs are used for both model responses so the application receives validated data instead of free-form text.

---

## Error handling

Services raise Python exceptions that the UI layer catches and displays as user-facing messages:

| Exception | When raised |
|---|---|
| `NotFoundError` | Record with given ID does not exist |
| `ValidationError` | Input data fails schema validation (raised before service logic runs) |
