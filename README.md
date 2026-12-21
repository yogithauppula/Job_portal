# HirePulse — Job Portal and Application Management System

A complete, fully functional **Python Full Stack Web Application** built with:
- **Backend:** Python & Django
- **Database:** MySQL 8 (connected via PyMySQL + `cryptography`)
- **Frontend:** Responsive HTML5, CSS3, and Vanilla JavaScript
- **File Handling:** Secure PDF Resume upload, validation (`%PDF-` magic-byte header + `.pdf` extension + 5 MB limit), inline preview, and authorized download.

For a full explanation of the project workflow, MVT architecture, database schema, relationships, and files/classes/functions, see [ARCHITECTURE.md](ARCHITECTURE.md).

---

## Folder Structure

```text
job_portal/
├── manage.py
├── requirements.txt
├── database_setup.sql
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
├── README.md
├── config/
│   ├── __init__.py          # PyMySQL compatibility hook for Django MySQL backend
│   ├── settings.py          # MySQL 8 database config, auth, media/static settings
│   ├── test_settings.py     # Isolated SQLite settings strictly for quick offline tests
│   ├── urls.py              # Root URL routing
│   ├── wsgi.py
│   └── asgi.py
├── accounts/
│   ├── models.py            # Custom User (roles), JobSeekerProfile, CompanyProfile
│   ├── validators.py        # Strict PDF resume validator
│   ├── decorators.py        # Role-based access control decorators
│   ├── signals.py           # Auto-creates profile on signup
│   ├── forms.py             # Auth & profile forms
│   ├── views.py             # Auth, profile editing, custom Admin Panel views
│   ├── urls.py
│   └── admin.py
├── jobs/
│   ├── models.py            # Category & Job models
│   ├── forms.py             # Job CRUD form & search/filter form
│   ├── views.py             # Home, job list/filter/paginate, detail, recruiter CRUD
│   ├── urls.py
│   ├── admin.py
│   └── management/commands/seed_data.py
├── applications/
│   ├── models.py            # Application & ApplicationStatusHistory
│   ├── forms.py             # Apply form & status update form
│   ├── views.py             # Dashboards, apply, withdraw, AJAX status, PDF download
│   ├── urls.py
│   ├── admin.py
│   └── tests.py             # Full end-to-end automated test suite
├── templates/
│   ├── base.html
│   ├── errors/              # 403.html, 404.html
│   ├── accounts/            # Login, register, profiles, custom Admin Panel
│   ├── jobs/                # Home, search list, detail, recruiter dashboard/CRUD
│   └── applications/        # Seeker dashboard, apply, timeline, applicants table
├── static/
│   ├── css/style.css        # Responsive modern design system
│   └── js/main.js           # Mobile nav, PDF dropzone, AJAX status, modals
└── media/                   # Created automatically on PDF upload (gitignored)
```

---

## Step-by-Step Installation & Setup (Windows PowerShell)

### 1. Open the project folder and activate the virtual environment
```powershell
cd C:\Users\ADMIN\.gemini\antigravity\scratch\job_portal
.\.venv\Scripts\Activate.ps1
```
*(If setting up from scratch on another machine:)*
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Create the MySQL Database
Open **MySQL Workbench** or run the MySQL CLI using your installed MySQL 8 binary:
```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```
Inside MySQL, run:
```sql
CREATE DATABASE IF NOT EXISTS job_portal_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
EXIT;
```
Or execute the provided script:
```powershell
Get-Content database_setup.sql | & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```

### 3. Configure `.env` with your MySQL password
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```
Open `.env` and set your actual MySQL password:
```env
SECRET_KEY=replace-with-a-random-long-string
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=job_portal_db
DB_USER=root
DB_PASSWORD=YOUR_REAL_MYSQL_PASSWORD
DB_HOST=127.0.0.1
DB_PORT=3306
```

### 4. Apply Migrations to MySQL
```powershell
python manage.py makemigrations accounts jobs applications
python manage.py migrate
```

### 5. Load Sample Demo Data (Optional, Recommended for Testing)
```powershell
python manage.py seed_data
```
This creates demo accounts, categories, 6 realistic job postings, a valid sample PDF resume, and a sample application with status history:

| Role | Username | Password |
| --- | --- | --- |
| **Admin** | `admin` | `Admin@12345` |
| **Recruiter** | `recruiter_demo` | `Recruiter@123` |
| **Job Seeker** | `seeker_demo` | `Seeker@123` |

*(Or create your own admin with `python manage.py createsuperuser`.)*

### 6. Run the Development Server
```powershell
python manage.py runserver
```
Visit:
- **Portal Home:** http://127.0.0.1:8000/
- **Browse Jobs:** http://127.0.0.1:8000/jobs/
- **Custom Admin Panel:** http://127.0.0.1:8000/accounts/admin-panel/
- **Django Admin Panel:** http://127.0.0.1:8000/admin/

---

## Testing Instructions

### Automated Test Suite
To run against **MySQL** (requires MySQL user to have database create/drop privileges for test DB):
```powershell
python manage.py test
```
To run the automated test suite **offline/immediately** without touching MySQL:
```powershell
python manage.py test --settings=config.test_settings
```

### Manual Role-by-Role Checklist
1. **Job Seeker:** Register or log in as `seeker_demo`, update profile, upload a `.pdf` resume, verify non-PDF files are rejected, search/filter jobs, apply to a job, inspect Status Timeline, and test withdrawing an open application.
2. **Recruiter:** Log in as `recruiter_demo`, edit company profile, post a new job, edit/pause/reopen it, open **Applicants**, preview and download the PDF resume, change the status dropdown (updates immediately via AJAX), and add private notes on the detail page.
3. **Admin:** Log in as `admin`, check **Admin Panel** to toggle users active/inactive, moderate jobs, view all applications, and open **Django Admin** (`/admin/`) for full table administration.

---

## Common Errors & Fixes

| Error | Cause | Fix |
| --- | --- | --- |
| `Access denied for user 'root'@'localhost'` | Wrong or missing `DB_PASSWORD` in `.env` | Open `.env` and enter the exact password you set during MySQL 8 installation. |
| `Unknown database 'job_portal_db'` | Database not created yet | Run `database_setup.sql` in MySQL Workbench or MySQL CLI. |
| `Can't connect to MySQL server on '127.0.0.1'` | MySQL service is stopped | Open PowerShell as Admin and run `Start-Service MySQL80`. |
| `'cryptography' package is required for sha256_password or caching_sha2_password` | Missing MySQL 8 auth dependency | Run `pip install cryptography` (already included in `requirements.txt`). |
| `mysql` is not recognized in PowerShell | MySQL `bin` directory isn't on Windows `PATH` | Use `& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p` or add that `bin` folder to Environment Variables. |
| `The uploaded file is not a valid PDF document` | File was renamed to `.pdf` without real PDF content | Export/save a genuine PDF file (starts with `%PDF-` header bytes) under 5 MB. |
| `Execution of scripts is disabled on this system` when running `Activate.ps1` | Windows PowerShell execution policy | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or invoke `.\.venv\Scripts\python.exe manage.py ...` directly. |
