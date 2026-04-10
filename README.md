# EasyHire – Smart Recruiting Platform

AI-powered CV screening that ranks applicants by match score so HR teams spend less time on manual review.

![Status](https://img.shields.io/badge/status-Phase%201%20–%20Planning%20%26%20Contracts-blue)

<!-- TODO: Replace with an actual screenshot once the UI is implemented -->
<!-- ![UI Showcase](docs/ui-images/ui_showcase.png) -->

---

## Table of Contents

- [Problem](#-problem)
- [Scenario](#-scenario)
- [Architecture](#️-architecture)
- [Project Structure](#-project-structure)
- [App Flow](#-app-flow)
- [Database Overview](#️-database-overview)
- [Libraries](#-libraries)
- [Team](#-team)
- [User Stories](#-user-stories)
- [Getting Started](#-getting-started)
- [Running Tests](#-running-tests)
- [FAQ](#-faq)
- [License](#-license)

---

## 🧩 Problem

Small-to-medium HR teams receive dozens or hundreds of CVs per open position. Manually reading every CV, comparing qualifications against job requirements, and ranking candidates is time-consuming, error-prone, and inconsistent across reviewers. There is no standardized, automated way to pre-screen applicants before the human interview stage.

---

## 💡 Scenario

EasyHire solves the **initial screening bottleneck**. A recruiter creates a job posting with specific requirements. Applicants submit their information through a public-facing form and paste their CV text. The system sends the CV content to an AI service alongside the job requirements and receives a structured Match Score. HR managers then log in to a dashboard where all applicants are ranked by score, filterable by job posting, and can be moved through a simple pipeline (New → Reviewed → Interview → Rejected).

---

## 🏗️ Architecture

Three-tier layered architecture:

| Tier | Technology | Role |
|---|---|---|
| **Presentation** | NiceGUI | Python UI rendered server-side via Vue.js/Quasar — no JS needed |
| **Application** | Python services | Business logic, AI integration |
| **Persistence** | SQLAlchemy 2.0 + SQLite | ORM models, repository pattern, Alembic migrations |

---

## 📁 Project Structure

```
easy-hire/
├── src/easyhire/
│   ├── core/               # Config & settings
│   ├── api/
│   │   ├── routes/         # API route handlers
│   │   ├── schemas/        # Pydantic request/response models
│   │   └── dependencies/   # Dependency injection
│   ├── services/           # Business logic & AI integration
│   ├── db/
│   │   ├── models/         # SQLAlchemy ORM models
│   │   └── repositories/   # CRUD data access layer
│   └── ui/
│       ├── pages/          # NiceGUI page definitions
│       ├── components/     # Reusable UI components
│       └── theme/          # Visual styling
├── tests/
│   ├── unit/
│   └── integration/
├── alembic/versions/       # DB migration files
└── data/sqlite/            # Local DB file (gitignored)
```

---

## 🔄 App Flow

1. HR creates a job posting with requirements
2. Applicant submits name, email, selects a posting, and pastes their CV text
3. Service sends the CV + job description to OpenAI
4. Match Score (0–100) is stored on the Application record
5. HR dashboard shows applicants ranked by score
6. HR moves candidates through the pipeline: New → Reviewed → Interview → Rejected

---

## 🗄️ Database Overview

Planned table structure — finalised in Phase 1 ER diagram:

| Table | Key Fields | Relations |
|---|---|---|
| `candidates` | id, full_name, email | — |
| `job_postings` | id, title, description, created_at | — |
| `applications` | id, candidate_id, job_posting_id, cv_text, match_score, status, created_at | → candidates, → job_postings |

---

## 📦 Libraries

| Library | Purpose |
|---|---|
| NiceGUI | Browser UI in pure Python, no JS needed (built on FastAPI) |
| SQLAlchemy 2.0 | ORM — Python classes mapped to DB tables |
| Alembic | DB migrations — schema version control |
| OpenAI | AI API — CV-to-job matching and scoring |
| pytest | Testing — unit and integration test runner |
| uvicorn | ASGI server — runs the app locally |

---

## 👥 Team

| GitHub | Layer | Responsibility |
|---|---|---|
| [@okadriu](https://github.com/okadriu) | Database & AI | ORM models, repositories, migrations, OpenAI matching service |
| [@benjyros](https://github.com/benjyros) | API & General Logic | Service layer, business logic, CI/CD, deployment |
| [@andrea-materazzo](https://github.com/andrea-materazzo) | Frontend | NiceGUI pages, components, theme |

---

## 📖 User Stories

> Coming in Phase 1 — issue #11

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Git

### First-time setup

```bash
git clone https://github.com/benjyros/easy-hire.git
cd easy-hire
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Run locally

API only:

```bash
uvicorn easyhire.main:app --reload --app-dir src
```

API + NiceGUI frontend:

```bash
uvicorn easyhire.ui_app:app --reload --app-dir src
```

Optional environment variables:

```bash
export EASYHIRE_UI_MOUNT_PATH="/"
export EASYHIRE_UI_STORAGE_SECRET="replace-me-in-production"
export EASYHIRE_UI_SHOW_WELCOME_MESSAGE="false"
```

### Daily workflow

```bash
source .venv/bin/activate
uvicorn easyhire.ui_app:app --reload --app-dir src
```

### After `git pull`

```bash
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

Someone may have updated dependencies or changed behavior.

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
| `alembic/versions/` | `__pycache__/` |
| `requirements.txt` | `data/sqlite/` (local DB) |
| `README.md`, `CONTRIBUTING.md` | `.env` (secrets) |

*(All covered by `.gitignore`.)*

### Deployed at

Render — URL added in Phase 4.

---

## 🧪 Running Tests

```bash
pytest -q
```

Single test file:

```bash
pytest tests/unit/test_candidate_model.py
pytest tests/integration/test_app_bootstrap.py
```

---

## ❓ FAQ

**Q: Why NiceGUI and not React/Vue?**
Pure Python — no JS build step. The whole team can contribute to the frontend without learning a separate framework.

**Q: Does the project use FastAPI directly?**
NiceGUI is built on top of FastAPI and brings it in as a dependency automatically. Since NiceGUI handles server-side rendering and calls Python logic directly, adding a separate FastAPI REST layer on top would be redundant for most use cases — the UI can call service functions without going through HTTP. We may introduce dedicated FastAPI endpoints for specific cases (e.g. the health check), but this is not yet fully defined and is being confirmed with the course instructors.

> **Note (pending instructor confirmation):** The course guidelines list FastAPI as a requirement. Our position is that NiceGUI already satisfies this requirement since it is built on FastAPI. This will be clarified with the instructors before Phase 2 begins.

**Q: Why SQLite?**
Simplicity for a student project. Render supports it with ephemeral storage, which is accepted for this use case.

**Q: How does the AI scoring work?**
CV text and the job description are sent to the OpenAI Chat API. The response is parsed to extract a numeric match score (0–100).

---

## 📖 User Stories

| # | As a… | I want to… | So that… |
|---|---|---|---|
| 1 | Job applicant | submit my CV text for a specific job posting | my application is evaluated automatically by the AI |
| 2 | Job applicant | receive confirmation after submitting my application | I know my submission was received |
| 3 | HR manager | see a ranked list of applicants sorted by match score | I can prioritise which candidates to interview first |
| 4 | HR manager | filter applicants by job posting | I can focus on candidates for a specific role |
| 5 | HR manager | update the status of an application (New → Reviewed → Interview → Rejected) | the hiring pipeline stays current for the whole team |
| 6 | HR manager | create and manage job postings with a title and description | applicants can apply to the right role and the AI has requirements to score against |

---

## 🎯 Use Cases

### UC-1: Submit Application

**Actor:** Job applicant

**Goal:** Submit personal details and CV text for an open job posting.

**Main flow:**
1. Applicant opens the `/apply` page
2. Applicant fills in full name, email, selects a job posting from the dropdown
3. Applicant pastes their CV text into the text area
4. Applicant clicks Submit
5. System creates the application record with status `new`
6. System calls the AI matching service and stores the resulting match score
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

**Goal:** Create, update, or delete a job posting so applicants can apply and the AI has requirements to score against.

**Main flow:**
1. HR manager opens the `/job-postings` page
2. HR manager clicks "New Posting", fills in title and description, clicks Save
3. System creates the job posting and adds it to the list
4. HR manager can edit or delete any existing posting from the same page

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
