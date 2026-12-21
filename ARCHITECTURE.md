# System Architecture & Technical Design — HirePulse Job Portal

This document explains the complete workflow, architecture, applications, database schema, full-stack communication flow, and key files/classes/functions **before** diving into the code.

---

## 1. Complete Project Workflow

The **Job Portal and Application Management System** connects three user roles through a secure, role-based web workflow:

```text
                       ┌──────────────────────────┐
                       │   Visitor / Public User  │
                       │  Browse, Search & Filter │
                       └────────────┬─────────────┘
                                    │ Register / Login
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
     ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐
     │   Job Seeker    │   │    Recruiter    │   │      Admin      │
     └────────┬────────┘   └────────┬────────┘   └────────┬────────┘
              │                     │                     │
  1. Complete Profile      1. Create Company Profile   1. Manage Users
  2. Upload PDF Resume     2. Post / Edit / Close Jobs 2. Moderate Jobs
  3. Search & Filter Jobs  3. View Job Applicants      3. Monitor Applications
  4. Apply with Resume     4. Preview/Download PDF     4. Django Admin Panel
  5. Track Status History  5. Update Status & Notes       (/admin/)
              │                     │
              └──────────► Application ◄──────────┘
                   Status Flow:
                   Pending → Reviewed → Shortlisted → Interview → Hired
                                                    ↘ Rejected
                   (Candidate may also Withdraw while open)
```

### End-to-End Application Lifecycle
1. **Recruiter onboarding**: Registers as `recruiter`, logs in, fills out their `CompanyProfile`, and publishes a `Job` posting.
2. **Job Seeker onboarding**: Registers as `job_seeker`, logs in, updates their `JobSeekerProfile`, and uploads a validated PDF resume.
3. **Discovery**: Job seekers search and filter active, non-expired jobs by keyword, location, category, job type, experience level, and minimum salary.
4. **Submission**: Job seeker applies to a job (using their profile PDF resume or uploading a tailored PDF resume) and optionally writes a cover letter. A database `UniqueConstraint` prevents duplicate applications.
5. **Review & Decision**: Recruiter views applicants, previews/downloads resumes through an authorization-checked endpoint, adds internal notes, and updates the application status. Every status change is recorded in `ApplicationStatusHistory`.
6. **Tracking**: Job seeker monitors real-time status badges and timeline history from their dashboard and can withdraw open applications.
7. **Administration**: Admin oversees all users (activate/deactivate/delete), job listings (activate/pause/delete), and applications via both the custom Admin Management Dashboard and Django's built-in `/admin/` panel.

---

## 2. Project Architecture (Django MVT Pattern)

Django follows the **Model–View–Template (MVT)** architecture:

```text
Browser (HTML / CSS / Vanilla JS)
        │  HTTP Request (GET / POST / multipart/form-data / AJAX fetch)
        ▼
URL Dispatcher (config/urls.py → app/urls.py)
        │
        ▼
Views (Business Logic + Role Decorators + Form Validation)
        │                  │
        ▼                  ▼
Forms (Validation)    Models / Django ORM (accounts, jobs, applications)
                           │
                           ▼
                    MySQL 8 Database (via PyMySQL)
                    + Local Media Storage (/media/resumes/)
        │
        ▼
Templates (Django HTML Templates + Static CSS/JS)
        │  HTTP Response (HTML / JSON / PDF FileResponse)
        ▼
Browser Renders UI / Downloads PDF
```

---

## 3. Django Applications and Their Purpose

| Package / App | Responsibility |
| --- | --- |
| `config/` | Central project settings (`settings.py`), MySQL configuration (loaded from `.env`), PyMySQL compatibility hook (`__init__.py`), root URL routing (`urls.py`), WSGI/ASGI entrypoints, and optional isolated `test_settings.py` for running automated unit tests without altering MySQL settings. |
| `accounts/` | Custom `User` model with roles (`job_seeker`, `recruiter`, `admin`), authentication (register, login via username or email, logout), `JobSeekerProfile` & `CompanyProfile`, strict PDF resume validator, role-based access decorators, and custom Admin management views. |
| `jobs/` | Job `Category` and `Job` models, public home page, multi-filter search & pagination, job detail view, recruiter dashboard, and full Job CRUD (create, read, update, delete, pause/reopen). Includes the `seed_data` management command. |
| `applications/` | `Application` and `ApplicationStatusHistory` models, job seeker dashboard, apply/withdraw workflows, recruiter applicant management, AJAX-friendly status update API, and secure resume preview/download view. |

---

## 4. Database Tables and Relationships

```text
accounts_user (1) ─────────── (1) accounts_jobseekerprofile
      │
      │ (1) ───────────────── (1) accounts_companyprofile
      │                                     │
      │ (1) posts                           │ (1) owns
      ▼                                     ▼
  jobs_job (N) ◄────────────────────────────┘
      │         (N) belongs to (1) jobs_category
      │
      │ (1) receives
      ▼
applications_application (N) ◄──── (1) accounts_user (applicant)
      │  UNIQUE (job_id, applicant_id)
      │
      │ (1) logs
      ▼
applications_applicationstatushistory (N) ──── (N) accounts_user (changed_by)
```

### Table Summary
- **`accounts_user`**: Stores authentication data, unique `email`, `role`, `phone`, `is_active`, `is_staff`, `is_superuser`, `created_at`.
- **`accounts_jobseekerprofile`**: One-to-one with `User`. Stores `headline`, `bio`, `skills`, `location`, `experience_years`, `education`, `portfolio_url`, `resume` (PDF file path), `updated_at`.
- **`accounts_companyprofile`**: One-to-one with `User`. Stores `company_name`, `industry`, `website`, `location`, `size`, `description`, `updated_at`.
- **`jobs_category`**: Stores job categories (`name`, `slug`, `description`).
- **`jobs_job`**: Links `recruiter` (`User`) and `company` (`CompanyProfile`) and `category` (`Category`). Stores `title`, `slug`, `location`, `job_type`, `experience_level`, `salary_min`, `salary_max`, `description`, `requirements`, `skills_required`, `deadline`, `is_active`, timestamps.
- **`applications_application`**: Junction table between `Job` and `User` (`applicant`) with a unique constraint preventing duplicate applications. Stores `resume` (PDF path), `cover_letter`, `status`, `recruiter_notes`, `applied_at`, `updated_at`.
- **`applications_applicationstatushistory`**: Audit log storing `application`, `old_status`, `new_status`, `changed_by`, `note`, `changed_at`.

---

## 5. How Frontend, Backend, and Database Communicate

1. **Standard Page Request (e.g., Search Jobs)**:
   - User submits the HTML `<form method="get">` search bar.
   - Browser sends `GET /jobs/?q=python&location=remote&job_type=full_time`.
   - `jobs.urls` routes to `jobs.views.job_list`.
   - `job_list` validates inputs with `JobSearchForm`, builds a filtered Django ORM `QuerySet` (`Job.objects.filter(...).select_related('company', 'category')`), and Django compiles it into parameterized SQL sent to MySQL (protecting against SQL injection).
   - MySQL returns rows; Django paginates them, renders `templates/jobs/job_list.html` with context, and sends HTML back.
2. **Form Submission with File Upload (e.g., Upload PDF Resume / Apply)**:
   - HTML form uses `enctype="multipart/form-data"` and `{% csrf_token %}`.
   - Client-side JavaScript (`static/js/main.js`) gives instant preview and checks file extension/size.
   - Django validates the CSRF token, runs `validate_pdf_file()` (checking `.pdf` extension, `%PDF` magic bytes, and 5 MB limit), saves the PDF into `media/resumes/YYYY/MM/`, and stores the relative path in MySQL.
3. **AJAX Status Update (Recruiter Pipeline)**:
   - Changing a candidate's status dropdown triggers `fetch()` with the `X-CSRFToken` header and `X-Requested-With: XMLHttpRequest`.
   - `update_application_status` verifies the recruiter owns the job, updates MySQL inside a transaction, inserts an `ApplicationStatusHistory` row, and responds with JSON so the badge updates immediately without losing scroll position. (If JS is disabled, the standard HTML form submission works identically via redirect.)
4. **Secure PDF Resume Download**:
   - Browser requests `/applications/<id>/resume/` (or `?preview=1`).
   - Django checks that `request.user` is the **applicant**, the **recruiter who owns the job**, or an **admin**. Unauthorized users receive HTTP 403.
   - Django streams the file safely via `FileResponse` with `Content-Type: application/pdf` and sanitized `Content-Disposition`.

---

## 6. Purpose of Important Files, Classes, Methods & Functions

### `config/`
- `config/__init__.py`: Calls `pymysql.install_as_MySQLdb()` so Django uses pure-Python PyMySQL for MySQL 8 without requiring C compilation on Windows.
- `config/settings.py`: Loads `.env`, configures MySQL (`django.db.backends.mysql`), custom user model, static/media paths, templates, messages, and upload limits.
- `config/urls.py`: Connects root URLs to `jobs`, `accounts`, `applications`, and `/admin/`.

### `accounts/`
- `accounts/validators.py`:
  - `validate_pdf_file(uploaded_file)`: Validates `.pdf` extension, 5 MB max size, and `%PDF-` magic header bytes to prevent disguised executable uploads.
- `accounts/decorators.py`:
  - `role_required(*roles)`: Custom decorator enforcing login and role authorization across views.
- `accounts/models.py`:
  - `User`: Custom `AbstractUser` with `email`, `role`, `phone`, and role helper properties (`is_job_seeker`, `is_recruiter`, `is_admin_user`).
  - `JobSeekerProfile`: Stores candidate details, PDF resume, and `completion_percentage` property.
  - `CompanyProfile`: Stores employer details and `initials` property for clean avatar badges.
- `accounts/signals.py`:
  - `create_user_profile`: Automatically creates `JobSeekerProfile` or `CompanyProfile` when a new `User` is saved.
- `accounts/forms.py`:
  - `JobSeekerRegistrationForm`, `RecruiterRegistrationForm`: Role-assigned signup forms with email uniqueness checks.
  - `LoginForm`: Supports signing in with either username or email.
  - `JobSeekerProfileForm`, `CompanyProfileForm`: Profile update forms with validation.
- `accounts/views.py`:
  - Auth views, `dashboard_redirect`, profile edit views, and full Admin management views (`admin_dashboard`, `admin_users_list`, `admin_toggle_user_active`, `admin_delete_user`, `admin_jobs_list`, `admin_toggle_job_status`, `admin_applications_list`).

### `jobs/`
- `jobs/models.py`:
  - `Category`: Job category taxonomy with auto-slug generation.
  - `Job`: Complete job listing with `is_expired`, `salary_display`, `skills_list`, and `applicant_count` helpers.
- `jobs/forms.py`:
  - `JobForm`: Validates salary range (`salary_min <= salary_max`) and future deadlines.
  - `JobSearchForm`: Captures multi-field filter and sort parameters.
- `jobs/views.py`:
  - `home`, `job_list`, `job_detail`: Public discovery views.
  - `recruiter_dashboard`, `recruiter_jobs`, `job_create`, `job_update`, `job_delete`, `job_toggle_active`: Ownership-checked recruiter CRUD views.
- `jobs/management/commands/seed_data.py`: Populates realistic sample data (admin, recruiter, job seeker, categories, jobs, PDF resume, and applications) for quick local testing.

### `applications/`
- `applications/models.py`:
  - `Application`: Core application record with unique `(job, applicant)` constraint and `STATUS_CHOICES`.
  - `ApplicationStatusHistory`: Tracks every status transition with actor, timestamp, and optional note.
- `applications/forms.py`:
  - `ApplicationCreateForm`: Handles optional tailored PDF upload (falling back to profile resume) and cover letter.
  - `ApplicationStatusUpdateForm`: Recruiter status/notes update form.
- `applications/views.py`:
  - `job_seeker_dashboard`, `apply_for_job`, `my_applications`, `withdraw_application`: Candidate workflow.
  - `recruiter_applicants`, `update_application_status`: Recruiter workflow with transaction-safe history logging and JSON/redirect response support.
  - `application_detail`, `download_resume`: Shared authorized inspection & PDF download/preview endpoints.

### Frontend (`templates/`, `static/`)
- `templates/base.html`: Responsive shell layout with role-aware navigation, flash messages, and footer.
- `static/css/style.css`: Design system using CSS variables, responsive grids, status badges, cards, tables, modals, and timeline components.
- `static/js/main.js`: Mobile nav toggle, alert dismissal, password visibility toggle, PDF drag-and-drop preview & validation, delete confirmation modal, character counters, and AJAX status updates.
