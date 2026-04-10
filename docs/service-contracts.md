# Service Contracts

NiceGUI pages call service classes directly — there is no HTTP layer between the UI and the business logic. This document defines the method signatures and data shapes each service exposes.

All input and output types are Pydantic schemas defined in `src/easyhire/api/schemas/` (see `docs/dto-contracts.md`).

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

---

## ApplicationService

**Location:** `src/easyhire/services/application_service.py`

| Method | Input | Returns | Description |
|---|---|---|---|
| `submit(data)` | `ApplicationCreate` | `ApplicationRead` | Create application, trigger score calculation, return result |
| `get(id)` | `int` | `ApplicationRead` | Get a single application by ID. Raises `NotFoundError` if missing |
| `list(job_posting_id, sort_by, order)` | see below | `list[ApplicationRead]` | Return applications with optional filtering and sorting |
| `update_status(id, data)` | `int`, `ApplicationStatusUpdate` | `ApplicationRead` | Update pipeline status. Raises `NotFoundError` if missing |

### Signatures

```python
def submit(self, data: ApplicationCreate) -> ApplicationRead: ...
def get(self, id: int) -> ApplicationRead: ...
def list(
    self,
    job_posting_id: int | None = None,
    sort_by: str = "match_score",
    order: str = "desc",
) -> list[ApplicationRead]: ...
def update_status(self, id: int, data: ApplicationStatusUpdate) -> ApplicationRead: ...
```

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
| `score_cv(cv_text, job_description)` | `str`, `str` | `int` | Send CV and job description to AI, return match score (0–100) |

### Signature

```python
def score_cv(self, cv_text: str, job_description: str) -> int: ...
```

### Notes

- Initially returns a mock/random score (no real API key needed)
- Later can call the OpenAI Chat API and parse the response
- Always returns an integer in range `0–100`
- Called by `ApplicationService.submit()` — not called directly from UI

---

## Error handling

Services raise Python exceptions that the UI layer catches and displays as user-facing messages:

| Exception | When raised |
|---|---|
| `NotFoundError` | Record with given ID does not exist |
| `ValidationError` | Input data fails Pydantic validation (raised before service logic runs) |
