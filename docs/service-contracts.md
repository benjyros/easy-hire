# Service Contracts

NiceGUI pages call service classes directly — there is no HTTP layer between the UI and the business logic. This document defines the method signatures and data shapes each service exposes.

All input and output types are data models defined in `src/easyhire/api/schemas/` (see `docs/dto-contracts.md`). With the planned stack, these should be Pydantic-compatible models and can be implemented with SQLModel or separate DTO classes where appropriate.

Authenticated identity should be resolved server-side. Client-facing DTOs should not carry ownership fields such as `created_by_user_account_id` or `candidate_id` when those values can be derived from the current session.

Uploaded resume PDFs should be stored as local files, for example under `data/uploads/`. The database should store the file metadata and extracted text on the application record. The matching logic should operate on extracted text, not on raw PDF bytes.

For NiceGUI session handling, `app.storage.user` is a good fit for this project scope. It is persisted on the server, keyed by the browser session, shared across browser tabs, and requires a configured `storage_secret`. Store only stable auth facts there, for example `user_account_id`, `role`, and optionally `candidate_id`. Derive the logged-in state from the presence of `user_account_id` instead of storing a separate `is_authenticated` flag.

---

## JobPostingService

**Location:** `src/easyhire/services/job_posting_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `create(data)` | `JobPostingCreate` | `JobPostingRead` | Create a new job posting |
| `get(id)` | `int` | `JobPostingRead` | Get a single job posting by ID. Raises `NotFoundError` if missing |
| `list()` | — | `list[JobPostingRead]` | Return all job postings |
| `update(id, data)` | `int`, `JobPostingUpdate` | `JobPostingRead` | Update an existing job posting. Raises `NotFoundError` if missing |
| `delete(id)` | `int` | `None` | Delete a job posting. Raises `NotFoundError` if missing |

### Signatures

```python
def create(self, data: JobPostingCreate) -> JobPostingRead: ...
def get(self, id: int) -> JobPostingRead: ...
def list(self) -> list[JobPostingRead]: ...
def update(self, id: int, data: JobPostingUpdate) -> JobPostingRead: ...
def delete(self, id: int) -> None: ...
```

`created_by_user_account_id` should be derived from the authenticated HR account, not passed from the UI.

---

## ApplicationService

**Location:** `src/easyhire/services/application_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `submit(data, resume_upload)` | `ApplicationCreate`, `ResumeUpload` | `ApplicationRead` | Create application, store the uploaded resume PDF locally, extract text, calculate the score, return result |
| `get(id)` | `int` | `ApplicationRead` | Get a single application by ID. Raises `NotFoundError` if missing |
| `list(job_posting_id, sort_by, order)` | see below | `list[ApplicationRead]` | Return applications with optional filtering and sorting |
| `update_status(id, data)` | `int`, `ApplicationStatusUpdate` | `ApplicationRead` | Update pipeline status. Raises `NotFoundError` if missing |

### Signatures

```python
def submit(self, data: ApplicationCreate, resume_upload: ResumeUpload) -> ApplicationRead: ...
def get(self, id: int) -> ApplicationRead: ...
def list(
    self,
    job_posting_id: int | None = None,
    sort_by: str = "match_score",
    order: str = "desc",
) -> list[ApplicationRead]: ...
def update_status(self, id: int, data: ApplicationStatusUpdate) -> ApplicationRead: ...
```

The candidate identity for `submit()` should be derived from the authenticated candidate account, not trusted from client input.

`ApplicationCreate` should contain application-specific text fields only, for example `job_posting_id` and optional `additional_info_text`.

The resulting `ApplicationRead` should expose the fields needed by the UI, including the application status, match score, and basic resume metadata if required.

### `list()` parameters

| Param | Type | Default | Description |
|---|---|---|---|
| `job_posting_id` | `int \| None` | `None` | Filter by job posting |
| `sort_by` | `str` | `"match_score"` | Field to sort by (`match_score`, `created_at`) |
| `order` | `str` | `"desc"` | Sort direction (`asc` or `desc`) |

---

## MatchingService

**Location:** `src/easyhire/services/matching_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `score_resume(resume_text, job_description)` | `str`, `str` | `int` | Send extracted resume text and job description to AI, return match score (0–100) |

### Signature

```python
def score_resume(self, resume_text: str, job_description: str) -> int: ...
```

### Notes

- Initially returns a mock/random score (no real API key needed)
- Later can call the OpenAI Chat API and parse the response
- Always returns an integer in range `0–100`
- Resume text must be extracted from the uploaded PDF before this service is called
- Called by `ApplicationService.submit()` — not called directly from UI

---

## Error handling

Services raise Python exceptions that the UI layer catches and displays as user-facing messages:

| Exception | When raised |
|---|---|
| `NotFoundError` | Record with given ID does not exist |
| `ValidationError` | Input data fails schema validation (raised before service logic runs) |
