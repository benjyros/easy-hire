# EasyHire ER Diagram

This document captures the agreed Phase 1 target domain model for EasyHire.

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
For the Phase 1 target model, the score belongs on `Application`, because scoring is specific to a candidate applying for a particular job posting.

## Mermaid source

The diagram source lives in `docs/er_diagram.mmd` and can be exported to PNG for final submission or review.