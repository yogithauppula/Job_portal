# HirePulse — Job Portal and Application Management System

# Job Portal

A web-based Job Portal developed using Python, Django, and MySQL. It connects job seekers with recruiters through a simple platform.

## Technologies Used
-Python
-Django
-MySQL
-HTML
-CSS
-JavaScript

## Key Features
-User registration and login
-Role-based access for Admin, Recruiters, and Job Sekers
-Job seeker profiles and PDF resume uploads
-Job posting and management
-Job search and filtering
-Job applications and status tracking
-Recruiter dashboard to manage applicants
-Admin dashboard

## Installation

1.Clone the repository:

   '''bash
   git clone https://github.com/yogithauppula/Job_portal.git
   '''cd Job_portal
   

2.Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

3.Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4.Create a MySQL database and configure database credentials in the `.env` file using `.env.example`.

5.Run migrations:

   ```bash
   python manage.py migrate
   ```

6.Start the development server:

   ```bash
   python manage.py runserver
   ```

Open `http://127.0.0.1:8000/` in your browser.

## Run Tests

```bash
python manage.py test
```

## Security

Keep secret keys and database credentials in `.env`. Never upload '.env'to GitHub.