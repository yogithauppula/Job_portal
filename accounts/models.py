"""Database models for users, job seeker profiles, and company profiles."""
import os
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from .validators import validate_pdf_file

phone_validator = RegexValidator(
    regex=r"^\+?[\d\s\-()]{7,20}$",
    message="Enter a valid phone number (7–20 digits, optional +, spaces, or dashes).",
)


def resume_upload_path(instance, filename):
    """Generate a clean, collision-resistant storage path for PDF resumes."""
    base, ext = os.path.splitext(os.path.basename(filename))
    safe_base = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in base)[:60]
    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    return f"resumes/{timezone.now().strftime('%Y/%m')}/user_{instance.user_id}_{safe_base}_{timestamp}{ext.lower()}"


class User(AbstractUser):
    """Custom user model supporting Job Seekers, Recruiters, and Admins."""

    class Role(models.TextChoices):
        JOB_SEEKER = "job_seeker", "Job Seeker"
        RECRUITER = "recruiter", "Recruiter"
        ADMIN = "admin", "Admin"

    email = models.EmailField(unique=True, help_text="Required. Must be unique.")
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.JOB_SEEKER,
        db_index=True,
    )
    phone = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def display_name(self):
        return self.get_full_name().strip() or self.username

    @property
    def is_job_seeker(self):
        return self.role == self.Role.JOB_SEEKER

    @property
    def is_recruiter(self):
        return self.role == self.Role.RECRUITER

    @property
    def is_admin_user(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def save(self, *args, **kwargs):
        # Keep superusers consistently labeled with the admin role
        if self.is_superuser and self.role != self.Role.ADMIN:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)


class JobSeekerProfile(models.Model):
    """Extended profile and default PDF resume for a Job Seeker."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="seeker_profile",
    )
    headline = models.CharField(
        max_length=160,
        blank=True,
        help_text="e.g., Full Stack Python Developer",
    )
    bio = models.TextField(blank=True, max_length=2000)
    skills = models.CharField(
        max_length=500,
        blank=True,
        help_text="Comma-separated skills, e.g., Python, Django, MySQL, JavaScript",
    )
    location = models.CharField(max_length=120, blank=True)
    experience_years = models.PositiveSmallIntegerField(default=0)
    education = models.CharField(max_length=200, blank=True)
    portfolio_url = models.URLField(blank=True)
    resume = models.FileField(
        upload_to=resume_upload_path,
        blank=True,
        null=True,
        validators=[validate_pdf_file],
        help_text="PDF only, maximum size 5 MB.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Job Seeker Profile"
        verbose_name_plural = "Job Seeker Profiles"

    def __str__(self):
        return f"Profile of {self.user.username}"

    @property
    def skills_list(self):
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    @property
    def resume_filename(self):
        if not self.resume:
            return ""
        return os.path.basename(self.resume.name)

    @property
    def completion_percentage(self):
        checks = [
            bool(self.user.first_name and self.user.last_name),
            bool(self.user.phone),
            bool(self.headline),
            bool(self.bio),
            bool(self.skills),
            bool(self.location),
            bool(self.education),
            bool(self.resume),
        ]
        return int((sum(checks) / len(checks)) * 100)


class CompanyProfile(models.Model):
    """Employer profile owned by a Recruiter."""

    class CompanySize(models.TextChoices):
        STARTUP = "1-10", "1–10 employees"
        SMALL = "11-50", "11–50 employees"
        MEDIUM = "51-200", "51–200 employees"
        LARGE = "201-500", "201–500 employees"
        ENTERPRISE = "500+", "500+ employees"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="company_profile",
    )
    company_name = models.CharField(max_length=160)
    industry = models.CharField(max_length=120, blank=True)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=150, blank=True)
    size = models.CharField(
        max_length=20,
        choices=CompanySize.choices,
        default=CompanySize.SMALL,
    )
    description = models.TextField(blank=True, max_length=2500)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Company Profile"
        verbose_name_plural = "Company Profiles"

    def __str__(self):
        return self.company_name or f"Company ({self.user.username})"

    @property
    def initials(self):
        words = (self.company_name or self.user.username).split()
        if len(words) >= 2:
            return (words[0][0] + words[1][0]).upper()
        return (words[0][:2] if words else "CO").upper()

    @property
    def is_complete(self):
        return bool(self.company_name and self.industry and self.location and self.description)
