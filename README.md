# EasyHire – Smart Recruiting Platform

> Quick start for the team: see [SETUP.md](SETUP.md).

<!-- TODO: Replace with an actual screenshot once the UI is implemented -->
<!-- ![UI Showcase](docs/ui-images/ui_showcase.png) -->

EasyHire is a browser-based web application for HR departments that streamlines the candidate screening process. Applicants submit their personal details and upload a CV. An integrated AI service automatically analyzes the CV text, compares it against posted job requirements, and calculates a **Match Score**. HR managers use a dashboard to view, filter, and shortlist candidates based on these AI-generated scores — drastically reducing manual screening time.

> **Project status (March 2026):** Phase 1 — Planning & Contracts. The architecture, data contracts, and interfaces are being defined. Implementation has not yet begun.

---

## 📝 Application Requirements

---

### Problem

Small-to-medium HR teams receive dozens or hundreds of CVs per open position. Manually reading every CV, comparing qualifications against job requirements, and ranking candidates is time-consuming, error-prone, and inconsistent across reviewers. There is no standardized, automated way to pre-screen applicants before the human interview stage.

---

### Scenario

EasyHire solves the **initial screening bottleneck**. A recruiter creates a job posting with specific requirements. Applicants submit their information through a public-facing form and upload their CV. The system extracts the CV content, sends it to an AI service alongside the job requirements, and receives a structured Match Score. HR managers then log in to a dashboard where all applicants are ranked by score, filterable by job posting, and can be moved through a simple pipeline (e.g., "New → Reviewed → Interview → Rejected").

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
