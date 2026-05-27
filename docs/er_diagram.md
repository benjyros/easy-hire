# EasyHire ER Diagram

This document captures the planned target domain model for EasyHire.

## Scope

- `UserAccount` stores authentication and authorization concerns.
- `Candidate` stores the candidate profile that belongs to one candidate account.
- `JobPosting` stores the role definition, searchable metadata, and publication state.
- `Application` links one candidate to one job posting and stores the application state, candidate-specific text inputs, resume metadata, and AI score.

## Core design decisions

- The schema stays in 3NF for the transactional core.
- Authentication is included in the planned model, but it is kept separate from the recruiting domain data.
- `UserAccount` and `Candidate` are intentionally separate. Login data, password handling, and roles do not belong in the candidate profile table.
- `Application` is the join entity and owns job-specific data such as `match_score`, match explanation metadata, `additional_info_text`, resume metadata, and recruitment workflow status.
- Uploaded resume files should not be stored as BLOBs inside SQLite. Store the actual PDF in a local folder such as `data/uploads/` and keep only the metadata and extracted text in the database. Because these files contain PII, the uploads directory must be excluded from version control.
- For the current project scope, each application has exactly one resume PDF, so a separate document table is unnecessary complexity. This local-filesystem approach is an accepted course-scope limitation, but on Render it uses ephemeral storage, so uploaded files may be lost on restart or redeploy unless the app is later moved to persistent disk or object storage.
- `resume_extracted_text` is derived data from the uploaded PDF and is stored directly on `applications` for matching and auditability. It is still untrusted candidate input; when OpenAI scoring is enabled, the matching service extracts structured resume facts from it before scoring.
- `match_score` stays nullable until scoring has completed. `match_source`, `match_reasoning_summary`, `match_evidence_text`, and `match_suspicious_instructions_detected` store compact HR-facing matching context when available.
- `JobPosting` includes search and publishing metadata needed for the public listing and HR dashboard.
- Ownership fields such as `candidate_id` and `created_by_user_account_id` should be derived from the authenticated session on the server, not trusted from client input.
- No separate `companies` or `organizations` table is needed for the current course scope. That should only be introduced if multi-company tenancy becomes a real requirement.

## Final planned tables

### `user_accounts`

| Column | Type | Rules | Purpose |
| --- | --- | --- | --- |
| `id` | integer | PK | Stable account identifier |
| `email` | string | UNIQUE, NOT NULL, validated email format | Login identity |
| `password_hash` | string | NOT NULL | Password storage |
| `role` | string | NOT NULL, constrained | `candidate` or `hr_manager` |
| `is_active` | boolean | NOT NULL, default true | Account enable/disable flag |
| `created_at` | datetime | NOT NULL | Audit timestamp |
| `updated_at` | datetime | NOT NULL | Audit timestamp |

### `candidates`

| Column | Type | Rules | Purpose |
| --- | --- | --- | --- |
| `id` | integer | PK | Candidate identifier |
| `user_account_id` | integer | FK, UNIQUE, NOT NULL | Links one candidate account to one candidate profile |
| `full_name` | string | NOT NULL | Applicant display name |
| `phone` | string | NULL | Optional contact number |
| `linkedin_url` | string | NULL | Optional professional profile URL |
| `created_at` | datetime | NOT NULL | Audit timestamp |
| `updated_at` | datetime | NOT NULL | Audit timestamp |

### `job_postings`

| Column | Type | Rules | Purpose |
| --- | --- | --- | --- |
| `id` | integer | PK | Job posting identifier |
| `created_by_user_account_id` | integer | FK, NOT NULL | HR account that created the posting |
| `title` | string | NOT NULL | Posting title |
| `department` | string | NOT NULL | Search/filter category |
| `location` | string | NOT NULL | Search/filter category |
| `location_type` | string | NOT NULL, constrained | Example values: `remote`, `hybrid`, `on_site` |
| `employment_type` | string | NOT NULL, constrained | Example values: `full_time`, `part_time`, `contract` |
| `description` | text | NOT NULL | Main posting text |
| `requirements_text` | text | NOT NULL | Required qualifications |
| `responsibilities_text` | text | NULL | Responsibilities block |
| `nice_to_have_text` | text | NULL | Optional qualifications |
| `salary_min` | decimal | NULL, CHECK >= 0 | Lower salary bound |
| `salary_max` | decimal | NULL, CHECK >= salary_min | Upper salary bound |
| `currency` | string | NULL | ISO currency code such as `CHF` |
| `status` | string | NOT NULL, constrained | `draft`, `published`, `closed`, `archived` |
| `published_at` | datetime | NULL | Set when published |
| `created_at` | datetime | NOT NULL | Audit timestamp |
| `updated_at` | datetime | NOT NULL | Audit timestamp |

### `applications`

| Column | Type | Rules | Purpose |
| --- | --- | --- | --- |
| `id` | integer | PK | Application identifier |
| `candidate_id` | integer | FK, NOT NULL | Candidate profile |
| `job_posting_id` | integer | FK, NOT NULL | Target job posting |
| `resume_original_filename` | string | NOT NULL | Original filename shown to users |
| `resume_storage_path` | string | NOT NULL | Relative local file path such as `data/uploads/<uuid>.pdf` |
| `resume_mime_type` | string | NOT NULL | Expected to be `application/pdf` |
| `resume_uploaded_at` | datetime | NOT NULL | Upload timestamp |
| `resume_extracted_text` | text | NULL | Text extracted from the PDF for matching |
| `additional_info_text` | text | NULL | Optional free-text information entered by the candidate |
| `match_score` | integer | NULL, CHECK 0..100 | AI score once available |
| `match_source` | string | NULL, constrained | `openai`, `mock`, or `unavailable` |
| `match_reasoning_summary` | text | NULL | Short German HR-facing explanation returned by the matching flow |
| `match_evidence_text` | text | NULL | Short German resume evidence snippets used for matching |
| `match_suspicious_instructions_detected` | boolean | NOT NULL, default false | Whether prompt-injection-like resume text was detected |
| `status` | string | NOT NULL, constrained | `submitted`, `reviewed`, `shortlisted`, `interview`, `rejected`, `hired` |
| `submitted_at` | datetime | NOT NULL | Submission timestamp |
| `updated_at` | datetime | NOT NULL | Audit timestamp |

## Relationships

- One `UserAccount` can own one `Candidate` profile.
- One `UserAccount` can create many `JobPosting` records.
- One `Candidate` can submit many `Application` records.
- One `JobPosting` can receive many `Application` records.
- Each `Application` belongs to exactly one `Candidate` and one `JobPosting`.
- Each `Application` stores exactly one uploaded resume for the current project scope.

## Recommended database constraints

- `user_accounts.email` should be `UNIQUE NOT NULL`.
- `candidates.user_account_id` should be `UNIQUE NOT NULL`.
- `applications` should enforce `UNIQUE (candidate_id, job_posting_id)` to prevent duplicate applications for the same position.
- `applications.match_score` should use a `CHECK` constraint to stay within `0` to `100` and remain nullable before scoring.
- `applications.match_source` should be constrained to `openai`, `mock`, or `unavailable` when present.
- `applications.status` should be constrained to the allowed workflow values.
- `job_postings.status` should be constrained to the allowed publication states.
- `user_accounts.role` should be constrained to the supported roles.
- `user_accounts.email` should be syntactically validated in the model/repository layer because SQLite has no native RFC-compliant email column type.
- `applications.resume_storage_path` should be unique if stored as a reusable relative path.
- `salary_min` and `salary_max` should be non-negative, and `salary_max` should not be lower than `salary_min`.

Because Alembic migrations are intentionally out of scope for this course project, local SQLite files should be deleted and recreated when new schema constraints or indexes are introduced.

## Recommended indexes

- Index every foreign key.
- Add a unique index on `user_accounts.email`.
- Add an index on `applications(job_posting_id, status)` for the HR dashboard.
- Add an index on `applications(job_posting_id, match_score)` for ranking candidates by score.
- Add an index on `applications(candidate_id, submitted_at)` for the candidate overview page.
- Add an index on `job_postings(status, published_at)` for public job listings.
- Only add extra listing indexes for `department` or `location` once query patterns justify them.

## Recommended delete strategy

- Prefer `RESTRICT` from `candidates` to `user_accounts` and from `applications` to `candidates` and `job_postings` so historical records are not deleted accidentally.
- Prefer closing or archiving job postings over hard deletes.
- If privacy requirements arise later, anonymize candidate data explicitly instead of cascading deletions through application history.

## Important modeling notes

- The current SQLModel classes under `src/easyhire/db/models/` are the project schema for the course submission.
- `match_score` belongs on `Application`, not on `Candidate`, because scoring is specific to one candidate applying to one job posting.
- Resume PDFs should be stored as local files referenced from `applications`, not as raw binary inside SQLite.
- If the project later needs multiple documents per application, the resume fields can be extracted into a dedicated `application_documents` table as a later refactor.

## Mermaid source

The diagram source lives in `docs/er_diagram.mmd` and can be exported to PNG for review or submission.
