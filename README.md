# EasyHire – Smart Recruiting Platform

AI-powered CV screening that ranks candidates by match score so HR teams spend less time on manual review.

![Status](https://img.shields.io/badge/status-course%20submission%20ready-green)

---

## Table of Contents

- [Problem](#-problem)
- [Scenario](#-scenario)
- [Architecture](#️-architecture)
- [AI Agent Instructions](#-ai-agent-instructions)
- [Project Structure](#-project-structure)
- [App Flow](#-app-flow)
- [GUI Mockups](#️-gui-mockups)
- [Database Overview](#️-database-overview)
- [Libraries](#-libraries)
- [Team](#-team)
- [User Stories & Use Cases](#-user-stories)
- [Getting Started](#-getting-started)
- [Running Tests](#-running-tests)
- [FAQ](#-faq)
- [License](#-license)

---

## 🧩 Problem

Small-to-medium HR teams receive dozens or hundreds of CVs per open position. Manually reading every CV, comparing qualifications against job requirements, and ranking candidates is time-consuming, error-prone, and inconsistent across reviewers. There is no standardized, automated way to pre-screen candidates before the human interview stage.

---

## 💡 Scenario

EasyHire solves the **initial screening bottleneck**. An HR manager creates a job posting with specific requirements. Candidates can browse public job postings, log in, and submit a tailored application with a resume PDF plus additional text fields. The system extracts text from the uploaded PDF and calculates a structured Match Score against the job requirements. When OpenAI scoring is enabled, extracted resume text is treated as untrusted input: the service first extracts structured resume facts such as skills, work experience, and education, then scores those facts against the job requirements. HR managers log in to a dashboard where all candidates are ranked by score, filterable by job posting, and moved through a structured recruitment workflow.

---

## 🏗️ Architecture

Three-tier layered architecture:

| Tier | Technology | Role |
|---|---|---|
| **Presentation** | NiceGUI | Python UI rendered server-side via Vue.js/Quasar — no JS needed |
| **Application** | Python services | Business logic, AI integration |
| **Persistence** | SQLModel + SQLite | ORM/data models, repository pattern, local `create_all` setup |

---

## 🤖 AI Agent Instructions

Shared guidance for AI coding agents lives in [`AGENTS.md`](AGENTS.md). Tool-specific entry files keep Codex, GitHub Copilot, Claude, and Gemini aligned with the same project rules:

- `AGENTS.md` — canonical repository instructions
- `.github/copilot-instructions.md` — GitHub Copilot repository instructions
- `CLAUDE.md` — Claude Code project memory importing `AGENTS.md`
- `GEMINI.md` — Gemini context importing `AGENTS.md`

Keep these files in English and update them when architecture, workflows, or project decisions change.

---

## 📁 Project Structure

```
easy-hire/
├── AGENTS.md               # Shared AI-agent instructions
├── CLAUDE.md               # Claude Code entry file
├── GEMINI.md               # Gemini entry file
├── .github/
│   ├── copilot-instructions.md
│   └── instructions/
├── src/easyhire/
│   ├── core/
│   │   ├── security.py         # hash_password / verify_password (pwdlib)
│   │   ├── session_state.py    # app.storage.user helpers
│   │   └── settings.py         # Frozen dataclass loaded from env vars
│   ├── services/
│   │   ├── auth_service.py         # Registration, login, logout
│   │   ├── job_posting_service.py  # Job posting business logic
│   │   ├── application_service.py  # Application submission & workflow
│   │   └── matching_service.py     # CV-to-job AI scoring (mock or OpenAI)
│   ├── db/
│   │   ├── models/
│   │   │   ├── user_account.py     # UserAccount SQLModel table
│   │   │   ├── candidate.py        # Candidate SQLModel table
│   │   │   ├── job_posting.py      # JobPosting SQLModel table
│   │   │   └── application.py      # Application SQLModel table
│   │   ├── repositories/
│   │   │   ├── user_account_repository.py  # CRUD for user accounts
│   │   │   ├── candidate_repository.py     # CRUD for candidates
│   │   │   ├── job_posting_repository.py   # CRUD for job postings
│   │   │   └── application_repository.py   # CRUD for applications
│   │   ├── seed.py                 # First-run seed data
│   │   └── session.py              # Engine + session helpers
│   └── ui/
│       ├── pages/
│       │   ├── auth.py             # Login and registration pages
│       │   ├── home.py             # Public jobs and candidate application page (/)
│       │   ├── dashboard.py        # HR dashboard and application workflow
│       │   └── dashboard_job_editor.py # HR job create/edit pages
│       ├── components/             # Reusable UI components and auth navigation
│       └── theme/                  # Visual styling tokens
├── tests/
│   ├── db/
│   ├── unit/
│   └── integration/
└── data/sqlite/            # Local DB file (gitignored)
```

---

## 🔄 App Flow

1. HR creates a job posting with requirements
2. Candidate logs in, selects a posting, uploads a resume PDF, and fills in the remaining required fields
3. Service stores the uploaded PDF in a local upload folder, extracts text, and passes it to `MatchingService`
4. Match Score (0–100) and compact matching metadata are stored on the Application record, or the score is left unset if real OpenAI scoring fails
5. HR dashboard shows candidates ranked by score
6. HR moves applications through the workflow: Submitted → Reviewed → Shortlisted → Interview → Rejected or Hired

---

## 🖼️ GUI Mockups

The SVG mockups below document the planned EasyHire user interface across the public, candidate, and HR manager flows. Each preview links to the full-size SVG file.

| Mockups |
|----|
| <a href="./gui-mockups/Homepage.svg"><img src="./gui-mockups/Homepage.svg" alt="Homepage mockup" width="760"></a><br>Homepage |
| <a href="./gui-mockups/Log%20In.svg"><img src="./gui-mockups/Log%20In.svg" alt="Log in mockup" width="760"></a><br>Log In |
| <a href="./gui-mockups/Register%20as%20Applicant.svg"><img src="./gui-mockups/Register%20as%20Applicant.svg" alt="Register as applicant mockup" width="760"></a><br>Register as Applicant |
| <a href="./gui-mockups/Register%20as%20HR%20Manager.svg"><img src="./gui-mockups/Register%20as%20HR%20Manager.svg" alt="Register as HR manager mockup" width="760"></a><br>Register as HR Manager |
| <a href="./gui-mockups/Job%20Detail.svg"><img src="./gui-mockups/Job%20Detail.svg" alt="Job detail mockup" width="760"></a><br>Job Detail |
| <a href="./gui-mockups/Application%20Overview.svg"><img src="./gui-mockups/Application%20Overview.svg" alt="Application overview mockup" width="760"></a><br>Application Overview |
| <a href="./gui-mockups/Applicants%20Overivew.svg"><img src="./gui-mockups/Applicants%20Overivew.svg" alt="Applicants overview mockup" width="760"></a><br>Applicants Overview |
| <a href="./gui-mockups/Applicant%20Detail.svg"><img src="./gui-mockups/Applicant%20Detail.svg" alt="Applicant detail mockup" width="760"></a><br>Applicant Detail |
| <a href="./gui-mockups/Neue%20Stellenanzeige.svg"><img src="./gui-mockups/Neue%20Stellenanzeige.svg" alt="New job posting mockup" width="760"></a><br>New Job Posting |
| <a href="./gui-mockups/Stellenanzeige%20bearbeiten.svg"><img src="./gui-mockups/Stellenanzeige%20bearbeiten.svg" alt="Edit job posting mockup" width="760"></a><br>Edit Job Posting |

---

## 🗄️ Database Overview

Current table structure — aligned with the ER diagram:

| Table | Key Fields | Relations |
|---|---|---|
| `user_accounts` | id, email, password_hash, role, is_active, created_at, updated_at | → candidates, → job_postings |
| `candidates` | id, user_account_id, full_name, phone, linkedin_url, created_at, updated_at | → user_accounts |
| `job_postings` | id, created_by_user_account_id, title, department, location, location_type, employment_type, salary_min, salary_max, currency, status, published_at | → user_accounts |
| `applications` | id, candidate_id, job_posting_id, resume_original_filename, resume_storage_path, resume_mime_type, resume_uploaded_at, resume_extracted_text, additional_info_text, match_score, match_source, match_reasoning_summary, match_evidence_text, match_suspicious_instructions_detected, status, submitted_at, updated_at | → candidates, → job_postings |

```mermaid
erDiagram
    USER_ACCOUNT {
        int id PK
        string email UK
        string password_hash
        string role
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    CANDIDATE {
        int id PK
        int user_account_id FK
        string full_name
        string phone
        string linkedin_url
        datetime created_at
        datetime updated_at
    }

    JOB_POSTING {
        int id PK
        int created_by_user_account_id FK
        string title
        string department
        string location
        string location_type
        string employment_type
        text description
        text requirements_text
        text responsibilities_text
        text nice_to_have_text
        decimal salary_min
        decimal salary_max
        string currency
        string status
        datetime published_at
        datetime created_at
        datetime updated_at
    }

    APPLICATION {
        int id PK
        int candidate_id FK
        int job_posting_id FK
        string resume_original_filename
        string resume_storage_path
        string resume_mime_type
        datetime resume_uploaded_at
        text resume_extracted_text
        text additional_info_text
        int match_score
        string match_source
        text match_reasoning_summary
        text match_evidence_text
        boolean match_suspicious_instructions_detected
        string status
        datetime submitted_at
        datetime updated_at
    }

    USER_ACCOUNT ||--o| CANDIDATE : owns_profile
    USER_ACCOUNT ||--o{ JOB_POSTING : creates
    CANDIDATE ||--o{ APPLICATION : submits
    JOB_POSTING ||--o{ APPLICATION : receives
```

Recommended constraints and behavior:

- Authentication data lives in `user_accounts`; candidate profile data lives in `candidates`.
- SQLite foreign keys are enabled on each database connection.
- One candidate cannot apply to the same job posting twice; `applications` enforces `UNIQUE (candidate_id, job_posting_id)`.
- `match_score` belongs on `applications`, not on `candidates`.
- `match_source`, `match_reasoning_summary`, `match_evidence_text`, and `match_suspicious_instructions_detected` keep the HR-facing matching explanation on the application. The explanation and evidence text are stored in German for the German HR UI.
- Resume PDFs should be stored as local files, for example under `data/uploads/`; SQLite should keep only the path, metadata, and extracted text.
- Ownership and identity fields should come from the authenticated session on the server, not from client-submitted IDs.
- Job postings should usually be closed or archived instead of hard-deleted once applications exist.
- Internal terminology should stay consistent: `user_account`, `candidate`, `hr_manager`, `job_posting`, `application`.

---

## 📦 Libraries

| Library | Purpose |
|---|---|
| NiceGUI | Browser UI in pure Python, no JS needed (built on FastAPI) |
| SQLModel | ORM/data models built on SQLAlchemy and Pydantic |
| SQLAlchemy | Database engine, constraints, and SQLite connection events used directly by SQLModel |
| Pydantic | Structured validation models used through SQLModel and matching schemas |
| pwdlib | Password hashing with current recommended defaults such as Argon2 |
| OpenAI | AI API — CV-to-job matching and scoring |
| pytest | Testing — unit and integration test runner |
| uvicorn | ASGI server — runs the app locally |

---

## 👥 Team

| GitHub | Layer | Responsibility |
|---|---|---|
| [@okadriu](https://github.com/okadriu) | Database & AI | ORM models, repositories, OpenAI matching service |
| [@benjyros](https://github.com/benjyros) | Service Layer & General Logic | Service layer, business logic, CI/CD, deployment |
| [@andrea-materazzo](https://github.com/andrea-materazzo) | Frontend | NiceGUI pages, components, theme |

---

## 📖 User Stories

| # | As a… | I want to… | So that… |
|---|---|---|---|
| 1 | Job applicant | submit my resume PDF for a specific job posting | my application is evaluated automatically by the AI |
| 2 | Job applicant | receive confirmation after submitting my application | I know my submission was received |
| 3 | HR manager | see a ranked list of applicants sorted by match score | I can prioritise which candidates to interview first |
| 4 | HR manager | filter applicants by job posting | I can focus on candidates for a specific role |
| 5 | HR manager | update the status of an application (Submitted → Reviewed → Shortlisted → Interview → Rejected or Hired) | the hiring pipeline stays current for the whole team |
| 6 | HR manager | create and manage job postings with a title and description | applicants can apply to the right role and the AI has requirements to score against |

---

## 🎯 Use Cases

### UC-1: Submit Application

**Actor:** Job applicant

**Goal:** Submit personal details, a resume PDF, and optional additional information for an open job posting.

**Main flow:**
1. Applicant opens the public home page `/`
2. Applicant logs in or registers, selects a published job posting, and opens the application form
3. Applicant uploads their resume PDF and enters optional additional information
4. Applicant clicks Submit
5. System creates the application record with status `submitted`
6. System calls the AI matching service and stores the resulting match score and matching context when available
7. System displays a success confirmation to the applicant

---

### UC-2: View & Filter Candidate Dashboard

**Actor:** HR manager

**Goal:** View all applicants for a job posting ranked by AI match score.

**Main flow:**
1. HR manager opens the `/dashboard` page
2. System displays all applications sorted by match score (descending)
3. HR manager selects a job posting from the filter dropdown
4. System filters the list to show only applications for that posting
5. HR manager clicks a candidate row to open the detail view

---

### UC-3: Update Application Status

**Actor:** HR manager

**Goal:** Move a candidate through the hiring pipeline.

**Main flow:**
1. HR manager opens a candidate's detail view from the dashboard
2. System displays current status and available transitions
3. HR manager clicks the desired status button (Reviewed / Interview / Rejected)
4. System updates the application status and reflects the change immediately in the UI

---

### UC-4: Manage Job Postings

**Actor:** HR manager

**Goal:** Create, update, close, or archive a job posting so applicants can apply and the AI has requirements to score against.

**Main flow:**
1. HR manager opens `/dashboard`
2. HR manager clicks the new-job action, fills in title, metadata, description, and requirements, then saves
3. System creates the job posting and adds it to the list
4. HR manager can edit, close, or archive existing postings from the dashboard job editor

---

## 🚀 Getting Started

### Prerequisites

- Python 3.14
- Git

### 1. First-time setup

```bash
git clone https://github.com/benjyros/easy-hire.git
cd easy-hire
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure (optional — only needed for real AI scoring)

```bash
cp .env.example .env.local
# Open .env.local and paste your OPENAI_API_KEY
```

The app auto-loads `.env.local` (or `.env`) at startup, so a real shell `export` is no longer required.

Without an OpenAI key, EasyHire uses deterministic mock scoring and the app still works end-to-end. Set `EASYHIRE_LOG_LEVEL=DEBUG` in `.env.local` if you want to see the structured OpenAI response payloads instead of only the summary.

### 3. Start the app

```bash
source .venv/bin/activate
uvicorn easyhire.ui_app:app --reload --app-dir src
```

Then open **http://127.0.0.1:8000** in your browser.

*Tip: keep two terminals open — one for `uvicorn`, one for `git`/`pytest`.*

### 4. Stop the app

Press `Ctrl+C` in the terminal running uvicorn.

### First-run seed data

On the first start with an empty SQLite database, EasyHire seeds demo data automatically so the UI is immediately usable for course review.

| Role | Email | Password |
|---|---|---|
| HR manager | `nora.keller@easyhire.example` | `easyhire-demo` |
| Candidate | `luca.meier@easyhire.example` | `easyhire-demo` |

The seed also creates additional candidates, published job postings, and example applications with real PDF files under `data/uploads/seeded/` so the dashboard resume preview works out of the box. One seeded resume intentionally contains white, visually hidden instruction text so the HR dashboard can demonstrate that suspicious resume instructions are detected but not followed.

**Reset the data:** delete `data/sqlite/easyhire.db` and restart the app — seeding runs again on the next launch. Seeded PDFs in `data/uploads/seeded/` are recreated; ad-hoc upload files under `data/uploads/` stay until you delete them manually.

### Environment variables reference

All variables are optional. Set them in `.env.local` (preferred) or `export` them in your shell.

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | *(unset)* | Enables real OpenAI scoring. Without it, the deterministic mock runs. |
| `EASYHIRE_OPENAI_MODEL` | `gpt-5-nano` | OpenAI model used for scoring. |
| `EASYHIRE_OPENAI_TIMEOUT_SECONDS` | `10` | HTTP timeout per OpenAI call. |
| `EASYHIRE_OPENAI_MAX_OUTPUT_TOKENS` | `900` | Max tokens per OpenAI response. |
| `EASYHIRE_LOG_LEVEL` | `INFO` | Set to `DEBUG` to log full OpenAI structured outputs. |
| `EASYHIRE_UI_STORAGE_SECRET` | dev default | Required outside local dev for `app.storage.user`. |
| `EASYHIRE_UI_MOUNT_PATH` | `/` | NiceGUI mount path. |
| `EASYHIRE_UI_SHOW_WELCOME_MESSAGE` | `false` | Show the NiceGUI welcome banner. |

### Daily workflow

```bash
source .venv/bin/activate
uvicorn easyhire.ui_app:app --reload --app-dir src
```

Stop with `Ctrl+C`.

### After `git pull`

```bash
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Dependencies or behavior may have changed.

### Adding a dependency

1. Install it: `pip install <package>`
2. Add it to `requirements.txt`
3. Re-run: `pip install -r requirements.txt`
4. Run tests: `pytest -q`
5. Commit both the code change and `requirements.txt`

### What to push / not push

| Push | Do not push |
|---|---|
| `src/`, `tests/` | `.venv/` |
| `docs/`, `AGENTS.md`, `.github/` | `__pycache__/` |
| `requirements.txt` | `data/sqlite/` (local DB) |
| `README.md`, `CONTRIBUTING.md` | `.env`, `.env.local` (secrets) |

*(All covered by `.gitignore`.)*

### Deployed at

Render — URL added once deployment is live.

---

## 🧪 Running Tests

```bash
pytest -q
```

Single test file:

```bash
pytest tests/unit/test_security.py
pytest tests/db/test_application_repository.py
pytest tests/integration/test_app_bootstrap.py
```

---

## ❓ FAQ

**Q: Why NiceGUI and not React/Vue?**
Pure Python — no JS build step. The whole team can contribute to the frontend without learning a separate framework.

**Q: Does the project use FastAPI directly?**
NiceGUI is built on top of FastAPI and already runs inside a FastAPI application in this project. We keep a small FastAPI layer for application startup and lifespan handling, while the NiceGUI pages call Python services directly without a separate REST API for the bootstrap flow.

**Q: Why SQLite?**
Simplicity for a student project. SQLModel creates the local SQLite tables with `create_all()`, and the project explicitly enables SQLite foreign-key enforcement. Render supports SQLite with ephemeral storage, which is accepted for this course-scope use case but not intended as a production database.

**Q: Is `app.storage.user` a good choice for login state in NiceGUI?**
Yes, for this project scope. NiceGUI documents `app.storage.user` as server-persisted user storage identified via the browser session cookie and shared across browser tabs. It requires a `storage_secret`, which the current app bootstrap already supports. Store only stable session facts there, for example `user_account_id`, `role`, and optionally `candidate_id`. Do not store a separate `is_authenticated` flag when it can be derived from the presence of a logged-in user.

**Q: Why `pwdlib` instead of `passlib`?**
Current FastAPI documentation recommends `pwdlib` with recommended settings such as Argon2 for new password hashing. `passlib` is still useful mainly for legacy-hash compatibility, but it is not the preferred default choice for a new student project without legacy passwords.

**Q: How does the AI scoring work?**
The uploaded resume PDF is stored in a local upload folder, its text is extracted, and `MatchingService` calculates the score. Without `OPENAI_API_KEY`, EasyHire uses a deterministic mock score and ignores obvious instruction-injection lines before keyword matching.

When `OPENAI_API_KEY` is set, EasyHire uses the OpenAI Responses API with Structured Outputs in two steps: first extract structured resume facts such as skills, work experience, education, languages, evidence, and suspicious-instruction detection; then score only those facts against the job requirements and return a numeric match score (0–100). JSON field names stay technical/English, but free-text values shown to HR, such as evidence and the reasoning summary, are returned in German. If suspicious instructions are detected, the service records that signal in the structured facts, ignores the instruction text, and still scores the candidate on supported resume facts instead of automatically rejecting or accepting them. The raw resume text is treated as untrusted candidate input and must not directly decide whether a candidate is accepted. If the OpenAI call fails, the application is still saved, but `applications.match_score` remains `NULL` so HR can see that scoring is pending or unavailable.

```mermaid
flowchart TD
    A["Candidate submits application PDF"] --> B["ApplicationService validates PDF, stores file, extracts text"]
    B --> C["MatchingService.score_resume(resume_text, job_text)"]
    C --> D{"OPENAI_API_KEY set?"}
    D -- "No" --> E["Mock keyword score\nignores obvious injection lines"]
    E --> F["Store match_score and metadata\nsource, summary, evidence, flags"]

    D -- "Yes" --> G["OpenAI step 1: extract ResumeFacts"]
    G --> H["Structured output:\nskills, work_experience, education,\ncertifications, languages, evidence,\nsuspicious_instructions_detected\nGerman HR-facing values"]
    H --> I{"Suspicious instructions?"}
    I -- "Yes" --> J["Keep flag, ignore instruction text,\nscore only supported facts"]
    I -- "No" --> K["Use extracted facts as-is"]
    J --> L["OpenAI step 2: score facts against job posting"]
    K --> L
    L --> M["Structured output:\nscore, matched_requirements,\nmissing_requirements, reasoning_summary\nGerman HR-facing values"]
    M --> N{"Valid score returned?"}
    N -- "Yes" --> F
    N -- "No or OpenAI error" --> O["Save application with\nmatch_score = NULL"]
```

**Q: How do I know whether the AI or the mock scorer ran?**
Watch the uvicorn output when an application is submitted. The matching service logs a clear line such as `Match score from OpenAI: 82`, `Match score from mock: 50`, or a warning that the score remains unset, plus OpenAI request IDs and token usage at `INFO` level. Set `EASYHIRE_LOG_LEVEL=DEBUG` to also dump the full structured `ResumeFacts` / `ResumeMatchResult` payloads.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
