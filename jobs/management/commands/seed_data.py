"""
Management command to populate sample data for testing all roles immediately.

Usage:
    python manage.py seed_data
"""
from datetime import timedelta
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import CompanyProfile, JobSeekerProfile, User
from applications.models import Application, ApplicationStatusHistory
from jobs.models import Category, Job


def build_minimal_pdf(title="Sample Resume"):
    """Return a valid, tiny single-page PDF document for demo uploads."""
    content = (
        f"%PDF-1.4\n"
        f"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        f"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        f"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        f"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        f"5 0 obj << /Length 98 >> stream\n"
        f"BT /F1 18 Tf 72 720 Td ({title}) Tj 0 -30 Td /F1 12 Tf "
        f"(HirePulse Job Portal - Sample PDF Resume) Tj ET\n"
        f"endstream endobj\n"
        f"xref\n0 6\n0000000000 65535 f \n"
        f"0000000009 00000 n \n0000000058 00000 n \n"
        f"0000000115 00000 n \n0000000241 00000 n \n"
        f"0000000309 00000 n \n"
        f"trailer << /Size 6 /Root 1 0 R >>\nstartxref\n458\n%%EOF\n"
    )
    return ContentFile(content.encode("latin-1"), name="sample_resume.pdf")


class Command(BaseCommand):
    help = "Seed sample users, companies, categories, jobs, PDF resume, and applications."

    def handle(self, *args, **options):
        today = timezone.localdate()

        # 1. Categories
        category_specs = [
            ("Software Engineering", "Backend, frontend, and full-stack development roles."),
            ("Data & Analytics", "Business intelligence, SQL, and data engineering roles."),
            ("Product & Design", "UI/UX design, product management, and research."),
            ("DevOps & Cloud", "Infrastructure, CI/CD, Linux, and cloud engineering."),
            ("Quality Assurance", "Manual and automated software testing."),
            ("Marketing & Growth", "Digital marketing, SEO, and content strategy."),
        ]
        categories = {}
        for name, desc in category_specs:
            cat, _ = Category.objects.get_or_create(name=name, defaults={"description": desc})
            categories[name] = cat

        # 2. Admin user
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@hirepulse.local",
                "first_name": "Portal",
                "last_name": "Admin",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("Admin@12345")
            admin_user.save()

        # 3. Recruiters & Companies
        recruiter1, created = User.objects.get_or_create(
            username="recruiter_demo",
            defaults={
                "email": "hr@horizontech.local",
                "first_name": "Maya",
                "last_name": "Patel",
                "phone": "+1 415 555 0142",
                "role": User.Role.RECRUITER,
            },
        )
        if created:
            recruiter1.set_password("Recruiter@123")
            recruiter1.save()

        company1, _ = CompanyProfile.objects.update_or_create(
            user=recruiter1,
            defaults={
                "company_name": "Horizon Tech Solutions",
                "industry": "Software & SaaS",
                "location": "San Francisco, CA / Remote",
                "size": CompanyProfile.CompanySize.MEDIUM,
                "website": "https://horizontech.example.com",
                "description": (
                    "Horizon Tech builds reliable cloud-based workflow software used by "
                    "thousands of distributed teams worldwide. We value clean engineering, "
                    "mentorship, and work-life balance."
                ),
            },
        )

        recruiter2, created = User.objects.get_or_create(
            username="recruiter_cloud",
            defaults={
                "email": "talent@northstarlabs.local",
                "first_name": "David",
                "last_name": "Kim",
                "phone": "+1 206 555 0188",
                "role": User.Role.RECRUITER,
            },
        )
        if created:
            recruiter2.set_password("Recruiter@123")
            recruiter2.save()

        company2, _ = CompanyProfile.objects.update_or_create(
            user=recruiter2,
            defaults={
                "company_name": "Northstar Data Labs",
                "industry": "Analytics & FinTech",
                "location": "Seattle, WA",
                "size": CompanyProfile.CompanySize.LARGE,
                "website": "https://northstarlabs.example.com",
                "description": (
                    "Northstar Data Labs turns complex financial operations into clear "
                    "dashboards and automated reporting pipelines for modern enterprises."
                ),
            },
        )

        # 4. Job Seeker with a valid sample PDF resume
        seeker, created = User.objects.get_or_create(
            username="seeker_demo",
            defaults={
                "email": "alex.rivera@example.com",
                "first_name": "Alex",
                "last_name": "Rivera",
                "phone": "+1 512 555 0199",
                "role": User.Role.JOB_SEEKER,
            },
        )
        if created:
            seeker.set_password("Seeker@123")
            seeker.save()

        seeker_profile, _ = JobSeekerProfile.objects.get_or_create(user=seeker)
        seeker_profile.headline = "Full Stack Python & Django Developer"
        seeker_profile.location = "Austin, TX (Open to Remote)"
        seeker_profile.experience_years = 3
        seeker_profile.education = "B.S. in Computer Science"
        seeker_profile.skills = "Python, Django, MySQL, HTML, CSS, JavaScript, Git, REST APIs"
        seeker_profile.portfolio_url = "https://alexrivera.example.com"
        seeker_profile.bio = (
            "Passionate Python web developer focused on building accessible, "
            "database-backed Django applications with clean architectures and reliable tests."
        )
        if not seeker_profile.resume:
            seeker_profile.resume.save(
                "alex_rivera_resume.pdf",
                build_minimal_pdf("Alex Rivera - Python Developer"),
                save=False,
            )
        seeker_profile.save()

        # 5. Sample Jobs
        job_specs = [
            {
                "recruiter": recruiter1,
                "company": company1,
                "category": categories["Software Engineering"],
                "title": "Python Django Full Stack Developer",
                "location": "Remote",
                "job_type": Job.JobType.FULL_TIME,
                "experience_level": Job.ExperienceLevel.MID,
                "salary_min": 85000,
                "salary_max": 115000,
                "deadline": today + timedelta(days=30),
                "skills_required": "Python, Django, MySQL, HTML, CSS, JavaScript",
                "description": (
                    "Join our core platform team to design, build, and maintain customer-facing "
                    "Django web applications backed by MySQL. You will collaborate closely with "
                    "product designers and fellow engineers across the full development lifecycle."
                ),
                "requirements": (
                    "2+ years building web applications with Python and Django\n"
                    "Strong relational database skills with MySQL or PostgreSQL\n"
                    "Comfortable writing responsive HTML, CSS, and vanilla JavaScript\n"
                    "Experience with Git, automated testing, and code reviews"
                ),
            },
            {
                "recruiter": recruiter1,
                "company": company1,
                "category": categories["Software Engineering"],
                "title": "Junior Frontend Developer (HTML/CSS/JS)",
                "location": "San Francisco, CA",
                "job_type": Job.JobType.FULL_TIME,
                "experience_level": Job.ExperienceLevel.ENTRY,
                "salary_min": 62000,
                "salary_max": 78000,
                "deadline": today + timedelta(days=25),
                "skills_required": "HTML5, CSS3, JavaScript, Responsive Design, Accessibility",
                "description": (
                    "Help craft clean, fast, accessible user interfaces for our SaaS suite. "
                    "Great opportunity for an early-career developer who loves typography, "
                    "layout precision, and interactive polish."
                ),
                "requirements": (
                    "Solid grasp of semantic HTML, Flexbox, CSS Grid, and ES6+ JavaScript\n"
                    "Portfolio or academic projects demonstrating responsive web layouts\n"
                    "Familiarity with consuming JSON endpoints and form validation"
                ),
            },
            {
                "recruiter": recruiter2,
                "company": company2,
                "category": categories["Data & Analytics"],
                "title": "SQL & Data Operations Analyst",
                "location": "Seattle, WA",
                "job_type": Job.JobType.FULL_TIME,
                "experience_level": Job.ExperienceLevel.ENTRY,
                "salary_min": 68000,
                "salary_max": 86000,
                "deadline": today + timedelta(days=21),
                "skills_required": "SQL, MySQL, Python, Excel, Reporting",
                "description": (
                    "Own weekly financial reporting queries, verify pipeline data quality, "
                    "and partner with operations managers to automate repetitive CSV workflows."
                ),
                "requirements": (
                    "Proficiency writing joins, aggregations, and window queries in MySQL\n"
                    "Basic Python scripting for cleaning tabular data\n"
                    "Strong attention to detail and written communication skills"
                ),
            },
            {
                "recruiter": recruiter2,
                "company": company2,
                "category": categories["DevOps & Cloud"],
                "title": "Backend Infrastructure Engineer",
                "location": "Remote",
                "job_type": Job.JobType.CONTRACT,
                "experience_level": Job.ExperienceLevel.SENIOR,
                "salary_min": 115000,
                "salary_max": 145000,
                "deadline": today + timedelta(days=40),
                "skills_required": "Linux, MySQL, Nginx, Gunicorn, Docker, CI/CD",
                "description": (
                    "Scale our production Django + MySQL clusters, improve observability, "
                    "and automate zero-downtime deployment pipelines."
                ),
                "requirements": (
                    "5+ years administering Linux web servers and MySQL 8 databases\n"
                    "Experience configuring Nginx, Gunicorn, TLS, and automated backups\n"
                    "Strong troubleshooting skills across networking and app performance"
                ),
            },
            {
                "recruiter": recruiter1,
                "company": company1,
                "category": categories["Quality Assurance"],
                "title": "QA Automation Intern",
                "location": "Hybrid – San Francisco, CA",
                "job_type": Job.JobType.INTERNSHIP,
                "experience_level": Job.ExperienceLevel.ENTRY,
                "salary_min": 36000,
                "salary_max": 45000,
                "deadline": today + timedelta(days=18),
                "skills_required": "Python, Testing, Django Test Client, Bug Reporting",
                "description": (
                    "Work directly with our QA leads to write end-to-end test scripts, "
                    "verify form validation across browsers, and reproduce customer bug reports."
                ),
                "requirements": (
                    "Currently pursuing or recently completed a degree in CS or related field\n"
                    "Basic familiarity with Python and web browser developer tools\n"
                    "Curiosity for finding edge cases in real-world workflows"
                ),
            },
            {
                "recruiter": recruiter2,
                "company": company2,
                "category": categories["Product & Design"],
                "title": "UI/UX Product Designer",
                "location": "Seattle, WA / Remote",
                "job_type": Job.JobType.PART_TIME,
                "experience_level": Job.ExperienceLevel.MID,
                "salary_min": 55000,
                "salary_max": 75000,
                "deadline": today + timedelta(days=35),
                "skills_required": "Figma, Wireframing, Design Systems, User Testing",
                "description": (
                    "Design clear dashboard workflows, tables, and interactive forms for "
                    "enterprise finance teams."
                ),
                "requirements": (
                    "2+ years designing B2B web applications\n"
                    "Ability to collaborate directly with frontend engineers on CSS tokens"
                ),
            },
        ]

        created_jobs = []
        for spec in job_specs:
            job, _ = Job.objects.get_or_create(
                title=spec["title"],
                company=spec["company"],
                defaults=spec,
            )
            created_jobs.append(job)

        # 6. Sample Application with history
        first_job = created_jobs[0]
        app, app_created = Application.objects.get_or_create(
            job=first_job,
            applicant=seeker,
            defaults={
                "cover_letter": (
                    "Hi Maya, I have 3 years of experience building Python Django apps "
                    "with MySQL and responsive HTML/CSS/JS interfaces. I would love to "
                    "contribute to Horizon Tech's core platform team."
                ),
                "status": Application.Status.SHORTLISTED,
                "recruiter_notes": "Strong Django + MySQL background. Schedule technical screen.",
            },
        )
        if app_created:
            app.resume.save(
                "alex_rivera_resume.pdf",
                build_minimal_pdf("Alex Rivera - Python Developer"),
                save=True,
            )
            ApplicationStatusHistory.objects.create(
                application=app,
                old_status="",
                new_status=Application.Status.PENDING,
                changed_by=seeker,
                note="Application submitted by candidate.",
            )
            ApplicationStatusHistory.objects.create(
                application=app,
                old_status=Application.Status.PENDING,
                new_status=Application.Status.SHORTLISTED,
                changed_by=recruiter1,
                note="Shortlisted after reviewing Python/Django portfolio.",
            )

        self.stdout.write(self.style.SUCCESS("Sample data seeded successfully!"))
        self.stdout.write("")
        self.stdout.write("Demo Credentials:")
        self.stdout.write("  Admin:      admin           / Admin@12345")
        self.stdout.write("  Recruiter:  recruiter_demo  / Recruiter@123")
        self.stdout.write("  Job Seeker: seeker_demo     / Seeker@123")
