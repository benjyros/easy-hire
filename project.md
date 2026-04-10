# Project: Smart Recruiting Platform ("EasyHire")
 
## 1. Vision & Overview
A browser-based web application for HR departments. Candidates can browse open positions, log in, and submit applications with a resume PDF and additional form data. The uploaded PDF is stored locally, an AI service extracts text from it, compares that text against job requirements, and calculates a "Match Score". HR managers use a dashboard to manage job postings and review candidates based on this AI-generated score.
 
## 2. Tech Stack
* **Frontend:** NiceGUI (Python-based UI rendered in the browser)
* **Logic:** Python Service Classes — NiceGUI pages call these directly server-side (no HTTP layer between UI and services)
* **Database:** SQLite with SQLModel (built on SQLAlchemy and Pydantic)
* **Authentication state:** NiceGUI `app.storage.user` with `storage_secret`
* **Password hashing:** `pwdlib` with recommended defaults
* **AI Integration:** OpenAI API (or local LLM prompt engineering)
* **Hosting:** Render (Web Service using SQLite; ephemeral storage upon restart is accepted)
 
---
 
## 3. Workflow & Phases
 
### Phase 1: Planning & Contracts (Team Collaborative)
Before any implementation begins, the team defines the system boundaries to allow independent coding:
* **UI/UX:** Define wireframes and Use Cases for the Frontend.
* **Data Contracts:** Define how the data packages look when they are sent between the Database, the Backend, and the Frontend.
* **Interfaces:** Define the exact function names, inputs, and outputs for the service layer.
* **Database:** Design the ER-Diagram and define the database entities.
 
### Phase 2: Independent Implementation (Role-Based)
Using the defined contracts, each team member implements their layer independently using Mock Data (dummy data).
 
#### 👤 Oltian (@okadriu): Database & Data Layer
**Responsibility:** Data persistence, database modeling, and data integrity.
* **Tasks:**
  * Set up the SQLite database engine using SQLModel.
  * Write the table/data models that map Python objects to database tables.
  * Implement CRUD operations (Create, Read, Update, Delete) so the rest of the system can interact with the database.
  * *Independence:* Test database operations locally using basic Python scripts to insert and retrieve dummy data.
 
#### 👤 Benjamin (@benjyros) + Oltian (@okadriu): Business Logic & AI
**Responsibility:** System intelligence, AI integration, and the service layer. Benjamin owns general logic; Oltian owns AI/CV matching.
* **Tasks:**
  * Implement the service layer (called directly by NiceGUI pages — no HTTP).
  * Build the core business logic that stores uploaded resume PDFs locally, extracts text, communicates with the AI, and calculates the Match Score.
  * *Independence:* Temporarily use a Python List (Mock DB) and random score generation to test the logic without waiting for the real database to be finished.
 
#### 👤 Andrea (@andrea-materazzo): Frontend & User Interface
**Responsibility:** User Experience (UX), visual presentation, and user interaction.
* **Tasks:**
  * Build the browser-based UI using NiceGUI, including input forms for candidates and the data dashboard for HR managers.
  * Ensure the UI state and components handle user inputs correctly.
  * *Independence:* Populate the UI tables and test interactions using hardcoded Sample Data (dummy candidates) without waiting for the backend logic to be completed.
 
### Phase 3: Project Integration
The team connects the independently developed layers:
* Andrea replaces UI mock data with direct calls to Benjamin's service layer.
* Benjamin replaces the Mock DB lists with direct calls to Oltian's database operations.
* The real AI API calls are activated and tested end-to-end.
 
### Phase 4: Testing, QA & Deployment
* Write and execute automated tests for the core logic to ensure stability.
* Deploy the application as a Web Service on Render (using SQLite).
* Finalize the Markdown documentation (README, used libraries, project management details).
* Prepare for the final presentation and the individual Code-Walkthroughs.

---

> **Note on FastAPI:** NiceGUI is built on FastAPI and brings it in as a dependency automatically. Because NiceGUI renders server-side and calls Python service functions directly, a separate FastAPI REST layer is largely redundant. We may add dedicated endpoints for specific cases (e.g. health check, future integrations), but this is not yet fully defined. **Pending confirmation with the course instructors** — the guidelines list FastAPI as a requirement, and our position is that NiceGUI already satisfies this since it runs on top of FastAPI.