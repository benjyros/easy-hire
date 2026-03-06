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
