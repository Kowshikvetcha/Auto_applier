# Auto-Apply Job Agent — User Guide

Welcome to the Auto-Apply Job Agent! This user guide walks you through signing up, configuring settings, customizing onboarding profiles, and reviewing automated job applications.

---

## 1. Sign Up & Authentication

### Creating an Account
1. Open the web interface (default local address: `http://localhost:3000`).
2. Go to the **Sign Up** tab on the login screen.
3. Enter your email address and choose a strong password.
4. Enter an authorized **Invite Code** (as configured by the system administrator, e.g., `invite-dev-001`).
5. Click **Create Account**.

---

## 2. The 6-Step Onboarding Wizard

Upon your first login, you will be guided through a 6-step setup wizard to configure your profile. You can stop and resume onboarding at any time; progress is automatically saved.

### Step 1: Resume Parsing
- Upload your base resume (PDF or DOCX).
- The system automatically extracts the text and uses an LLM to parse it into structured profiles (Name, Contact Details, Work Experience, Education, and Skills).

### Step 2: Profile Adjustment
- Review the parsed details. You can edit lists of skills, modify work histories, rewrite description bullets, or correct dates to ensure accuracy.

### Step 3: Job Targets & Preferences
- Define target parameters:
  - **Target Job Titles**: Add title chips (e.g. `Software Engineer`, `Frontend Developer`).
  - **Excluded Job Titles**: Add titles to skip (e.g. `Manager`, `Intern`).
  - **Locations**: Specify target locations (e.g. `London`, `New York`).
  - **Remote Toggle**: Check if you only want to apply to remote positions.

### Step 4: Sourcing Boards
- Add the specific companies you want to monitor by inputting their names. The system attempts to resolve their boards to ATS systems like Greenhouse or Lever.
- Enable **Broad Search** if you want the agent to search general indexes like Adzuna using your job targets.

### Step 5: Standard Screening Q&As
- Provide answers to common application screening questions (e.g., Work Authorization status, visa sponsorship requirements, salary expectations, notice period, relocation preferences, and EEO demographic options). These answers are used to fill application forms automatically.

### Step 6: Submission Mode
- Select your operational mode:
  - **Review Mode (Recommended)**: The system finds jobs, matches them, tailors your profile, and queues them for your review. No applications are submitted without your explicit approval.
  - **Auto Mode**: The system automatically submits tailored applications for jobs that pass hard filters and meet the minimum match score.

---

## 3. Submission Modes & Safety

### Auto Mode vs. Review Mode

| Feature | Auto Mode | Review Mode |
|---|---|---|
| **Sourcing & Matching** | Runs automatically on your cron schedule. | Runs automatically on your cron schedule. |
| **Resume Tailoring** | Runs automatically using the configured LLM. | Runs automatically using the configured LLM. |
| **Anti-Fabrication Check** | Structural validations are enforced. | Structural validations are enforced. |
| **API & Lever Boards** | Automatically submits the application. | Staged in the Needs Review queue. |
| **Greenhouse Boards** | Submits automatically using browser automation. | Staged in the Needs Review queue. |
| **Aggregator Boards (Adzuna)**| Queued for review (`MANUAL_ONLY` safety). | Queued for review (`MANUAL_ONLY` safety). |

### The `MANUAL_ONLY` Safety Filter
To prevent account flags or policy violations, listings sourced from general job search aggregators (like Adzuna) are structurally blocked from automatic submission. Even if you are in **Auto Mode**, applications for these jobs are placed in your manual review queue.

---

## 4. Manual Review Workflow

If applications require review (because you are in Review Mode, a validation check failed, or a board is marked `MANUAL_ONLY`):

1. Go to the **Jobs** tab or the **Applications** dashboard.
2. Select an application in the **Needs Review** state.
3. Review details across four tabs:
   - **Description**: The original listing requirements.
   - **Tailored Resume**: A preview of the resume edited by the LLM (or a download link for the custom PDF).
   - **Cover Letter**: The generated cover letter.
   - **Answers**: Tailored responses to screening questions.
4. Action paths:
   - **Approve & Submit**: Submits the application immediately.
   - **Skip**: Skips the listing. The job is marked as skipped to prevent duplicate imports.

---

## 5. Background Scheduling & Digests

### Cron Schedules
- In **Settings**, you can schedule how often the background agent checks for jobs (e.g. Every 6 hours, Daily, or Weekdays only).
- The scheduler runs in the background, executing the sourcing and application pipeline on your configured schedule.

### Weekly Digests & Alerts
If enabled in settings:
- You will receive email alerts when applications require manual review or if a pipeline run encounters an error.
- Every Sunday at 9:00 AM, the system emails a weekly digest summarizing the number of applications submitted on your behalf.
