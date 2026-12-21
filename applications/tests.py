"""End-to-end automated tests for HirePulse Job Portal."""
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import CompanyProfile, JobSeekerProfile, User
from applications.models import Application, ApplicationStatusHistory
from jobs.models import Category, Job


def make_pdf(filename="resume.pdf", body=b"Sample resume"):
    return SimpleUploadedFile(
        filename,
        b"%PDF-1.4\n1 0 obj <<>> endobj\n" + body + b"\n%%EOF\n",
        content_type="application/pdf",
    )


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class JobPortalWorkflowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        from django.conf import settings
        shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.category = Category.objects.create(name="Software Engineering")

        self.admin = User.objects.create_superuser(
            username="admin_test",
            email="admin@test.local",
            password="Password@123",
        )
        self.recruiter = User.objects.create_user(
            username="recruiter1",
            email="rec1@test.local",
            password="Password@123",
            first_name="Maya",
            last_name="Patel",
            role=User.Role.RECRUITER,
        )
        self.company = CompanyProfile.objects.get(user=self.recruiter)
        self.company.company_name = "Horizon Tech"
        self.company.save()

        self.other_recruiter = User.objects.create_user(
            username="recruiter2",
            email="rec2@test.local",
            password="Password@123",
            role=User.Role.RECRUITER,
        )

        self.seeker = User.objects.create_user(
            username="seeker1",
            email="seeker1@test.local",
            password="Password@123",
            first_name="Alex",
            last_name="Rivera",
            role=User.Role.JOB_SEEKER,
        )
        self.other_seeker = User.objects.create_user(
            username="seeker2",
            email="seeker2@test.local",
            password="Password@123",
            role=User.Role.JOB_SEEKER,
        )

        self.job = Job.objects.create(
            recruiter=self.recruiter,
            company=self.company,
            category=self.category,
            title="Python Django Developer",
            location="Remote",
            job_type=Job.JobType.FULL_TIME,
            experience_level=Job.ExperienceLevel.MID,
            salary_min=80000,
            salary_max=110000,
            description="Build clean Django and MySQL apps.",
            requirements="2+ years Python\nMySQL skills",
            skills_required="Python, Django, MySQL",
            deadline=timezone.localdate() + timedelta(days=30),
            is_active=True,
        )

    def test_public_home_and_job_search_filters(self):
        self.assertEqual(self.client.get(reverse("jobs:home")).status_code, 200)

        res = self.client.get(reverse("jobs:job_list"), {"q": "Django", "location": "Remote"})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Python Django Developer")

        res_miss = self.client.get(reverse("jobs:job_list"), {"q": "Rust"})
        self.assertNotContains(res_miss, "Python Django Developer")

    def test_registration_and_email_login(self):
        reg = self.client.post(
            reverse("accounts:register_job_seeker"),
            {
                "username": "newseeker",
                "first_name": "Sam",
                "last_name": "Lee",
                "email": "sam.lee@example.com",
                "phone": "+1 555 000 1111",
                "password1": "StrongPass@99",
                "password2": "StrongPass@99",
            },
        )
        self.assertRedirects(reg, reverse("accounts:seeker_profile"))
        self.assertTrue(User.objects.filter(username="newseeker", role=User.Role.JOB_SEEKER).exists())

        self.client.post(reverse("accounts:logout"))

        # Login with email instead of username (dashboard routes to seeker dashboard)
        login_res = self.client.post(
            reverse("accounts:login"),
            {"identifier": "sam.lee@example.com", "password": "StrongPass@99"},
            follow=True,
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertRedirects(
            self.client.get(reverse("accounts:dashboard")),
            reverse("applications:seeker_dashboard"),
        )

    def test_seed_data_and_all_role_pages_render(self):
        import io
        from django.core.management import call_command

        call_command("seed_data", stdout=io.StringIO())

        # Public pages
        for url in [
            reverse("jobs:home"),
            reverse("jobs:job_list"),
            reverse("accounts:register_choice"),
            reverse("accounts:register_job_seeker"),
            reverse("accounts:register_recruiter"),
            reverse("accounts:login"),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, f"Failed: {url}")

        # Job Seeker pages
        seeker = User.objects.get(username="seeker_demo")
        self.client.force_login(seeker)
        app = Application.objects.filter(applicant=seeker).first()
        for url in [
            reverse("applications:seeker_dashboard"),
            reverse("applications:my_applications"),
            reverse("accounts:seeker_profile"),
            reverse("jobs:job_detail", args=[app.job.slug]),
            reverse("applications:detail", args=[app.pk]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, f"Seeker failed: {url}")

        # Recruiter pages
        recruiter = User.objects.get(username="recruiter_demo")
        self.client.force_login(recruiter)
        job = Job.objects.filter(recruiter=recruiter).first()
        for url in [
            reverse("jobs:recruiter_dashboard"),
            reverse("jobs:recruiter_jobs"),
            reverse("jobs:job_create"),
            reverse("jobs:job_update", args=[job.pk]),
            reverse("jobs:job_delete", args=[job.pk]),
            reverse("accounts:company_profile"),
            reverse("applications:recruiter_applicants"),
            reverse("applications:detail", args=[app.pk]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, f"Recruiter failed: {url}")

        # Admin pages
        admin_user = User.objects.get(username="admin")
        self.client.force_login(admin_user)
        for url in [
            reverse("accounts:admin_dashboard"),
            reverse("accounts:admin_users"),
            reverse("accounts:admin_jobs"),
            reverse("accounts:admin_applications"),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200, f"Admin failed: {url}")

    def test_role_based_permissions(self):
        self.client.force_login(self.seeker)
        self.assertEqual(self.client.get(reverse("jobs:job_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:admin_dashboard")).status_code, 403)

        self.client.force_login(self.other_recruiter)
        self.assertEqual(self.client.get(reverse("jobs:job_update", args=[self.job.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("accounts:admin_dashboard")).status_code, 403)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("accounts:admin_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:admin_users")).status_code, 200)

    def test_pdf_validation_rejects_fake_pdf_and_accepts_real_pdf(self):
        self.client.force_login(self.seeker)

        fake_pdf = SimpleUploadedFile("virus.pdf", b"NOT_A_PDF_EXE", content_type="application/pdf")
        bad = self.client.post(
            reverse("accounts:seeker_profile"),
            {
                "first_name": "Alex",
                "last_name": "Rivera",
                "email": "seeker1@test.local",
                "experience_years": 2,
                "resume": fake_pdf,
            },
        )
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, "not a valid PDF")

        good = self.client.post(
            reverse("accounts:seeker_profile"),
            {
                "first_name": "Alex",
                "last_name": "Rivera",
                "email": "seeker1@test.local",
                "headline": "Python Dev",
                "experience_years": 2,
                "resume": make_pdf("alex.pdf"),
            },
        )
        self.assertRedirects(good, reverse("accounts:seeker_profile"))
        profile = JobSeekerProfile.objects.get(user=self.seeker)
        self.assertTrue(bool(profile.resume))

    def test_apply_duplicate_guard_status_update_and_resume_security(self):
        self.client.force_login(self.seeker)
        res = self.client.post(
            reverse("applications:apply", args=[self.job.slug]),
            {"resume": make_pdf("cv.pdf"), "cover_letter": "Excited to join!"},
        )
        app = Application.objects.get(job=self.job, applicant=self.seeker)
        self.assertRedirects(res, reverse("applications:detail", args=[app.pk]))
        self.assertEqual(ApplicationStatusHistory.objects.filter(application=app).count(), 1)

        # Duplicate application prevented cleanly
        dup = self.client.get(reverse("applications:apply", args=[self.job.slug]))
        self.assertRedirects(dup, reverse("applications:detail", args=[app.pk]))

        # Unrelated user cannot view or download PDF
        self.client.force_login(self.other_seeker)
        self.assertEqual(self.client.get(reverse("applications:detail", args=[app.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("applications:download_resume", args=[app.pk])).status_code, 403)

        self.client.force_login(self.other_recruiter)
        self.assertEqual(self.client.get(reverse("applications:download_resume", args=[app.pk])).status_code, 403)

        # Owning recruiter can download PDF and update status via AJAX
        self.client.force_login(self.recruiter)
        dl = self.client.get(reverse("applications:download_resume", args=[app.pk]))
        self.assertEqual(dl.status_code, 200)
        self.assertEqual(dl["Content-Type"], "application/pdf")

        ajax = self.client.post(
            reverse("applications:update_status", args=[app.pk]),
            {"status": Application.Status.SHORTLISTED, "status_note": "Great portfolio"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(ajax.status_code, 200)
        self.assertTrue(ajax.json()["ok"])
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.SHORTLISTED)
        self.assertEqual(ApplicationStatusHistory.objects.filter(application=app).count(), 2)

        # Candidate can withdraw open application
        self.client.force_login(self.seeker)
        wd = self.client.post(reverse("applications:withdraw", args=[app.pk]))
        self.assertRedirects(wd, reverse("applications:my_applications"))
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.WITHDRAWN)

    def test_recruiter_job_crud_and_salary_validation(self):
        self.client.force_login(self.recruiter)

        # Invalid salary range (min > max)
        bad = self.client.post(
            reverse("jobs:job_create"),
            {
                "title": "Invalid Salary Role",
                "location": "Remote",
                "job_type": Job.JobType.FULL_TIME,
                "experience_level": Job.ExperienceLevel.ENTRY,
                "salary_min": 120000,
                "salary_max": 90000,
                "description": "Test",
                "requirements": "Test",
                "is_active": True,
            },
        )
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, "Maximum salary must be greater than or equal")

        # Valid create
        create = self.client.post(
            reverse("jobs:job_create"),
            {
                "title": "Backend Engineer",
                "category": self.category.pk,
                "location": "Austin, TX",
                "job_type": Job.JobType.FULL_TIME,
                "experience_level": Job.ExperienceLevel.MID,
                "salary_min": 90000,
                "salary_max": 120000,
                "description": "Build scalable APIs.",
                "requirements": "Python\nMySQL",
                "skills_required": "Python, MySQL",
                "is_active": True,
            },
        )
        self.assertRedirects(create, reverse("jobs:recruiter_jobs"))
        created_job = Job.objects.get(title="Backend Engineer")

        # Toggle active status
        self.client.post(reverse("jobs:job_toggle_active", args=[created_job.pk]))
        created_job.refresh_from_db()
        self.assertFalse(created_job.is_active)

        # Delete
        self.client.post(reverse("jobs:job_delete", args=[created_job.pk]))
        self.assertFalse(Job.objects.filter(pk=created_job.pk).exists())
