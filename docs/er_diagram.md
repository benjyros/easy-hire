# EasyHire ER Diagram

This document captures the agreed target domain model for EasyHire.

## Scope

- `Candidate` stores applicant identity data.
- `JobPosting` stores the role description HR wants to fill.
- `Application` links one candidate to one job posting and stores CV text, match score, and pipeline status.

## Relationships

- One `Candidate` can have many `Application` records.
- One `JobPosting` can have many `Application` records.
- Each `Application` belongs to exactly one `Candidate` and one `JobPosting`.

## Important modeling note

The current bootstrap model in `src/easyhire/db/models/candidate.py` still contains a provisional `match_score` field.
For the target model, the score belongs on `Application`, because scoring is specific to a candidate applying for a particular job posting.

## Authentication boundary

This diagram models the recruiting domain only: candidates, job postings, and applications.
Authentication and session management are intentionally excluded for now so the core data model stays stable even if the login approach changes.

If the team later decides to implement authentication, it can be added as a separate user model without invalidating the relationships shown here.

## Mermaid source

The diagram source lives in `docs/er_diagram.mmd` and can be exported to PNG for final submission or review.