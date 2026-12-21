"""Database models for Job Categories and Job Postings."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import CompanyProfile


class Category(models.Model):
    """Job category taxonomy (e.g., Software Engineering, Data Analytics, Design)."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Job Category"
        verbose_name_plural = "Job Categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Job(models.Model):
    """Job posting created and managed by a Recruiter."""

    class JobType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"
        REMOTE = "remote", "Remote"

    class ExperienceLevel(models.TextChoices):
        ENTRY = "entry", "Entry Level (0–2 yrs)"
        MID = "mid", "Mid Level (2–5 yrs)"
        SENIOR = "senior", "Senior Level (5–8 yrs)"
        LEAD = "lead", "Lead / Principal (8+ yrs)"

    recruiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posted_jobs",
    )
    company = models.ForeignKey(
        CompanyProfile,
        on_delete=models.CASCADE,
        related_name="jobs",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    title = models.CharField(max_length=180, db_index=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    location = models.CharField(max_length=150, db_index=True)
    job_type = models.CharField(
        max_length=20,
        choices=JobType.choices,
        default=JobType.FULL_TIME,
        db_index=True,
    )
    experience_level = models.CharField(
        max_length=20,
        choices=ExperienceLevel.choices,
        default=ExperienceLevel.ENTRY,
        db_index=True,
    )
    salary_min = models.PositiveIntegerField(null=True, blank=True, help_text="Annual minimum salary (USD)")
    salary_max = models.PositiveIntegerField(null=True, blank=True, help_text="Annual maximum salary (USD)")
    description = models.TextField()
    requirements = models.TextField(help_text="Key qualifications, one per line works nicely.")
    skills_required = models.CharField(
        max_length=500,
        blank=True,
        help_text="Comma-separated skills, e.g., Python, Django, MySQL",
    )
    deadline = models.DateField(null=True, blank=True, help_text="Optional application closing date.")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Job Posting"
        verbose_name_plural = "Job Postings"
        indexes = [
            models.Index(fields=["is_active", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.title} at {self.company.company_name}"

    def clean(self):
        super().clean()
        if self.salary_min is not None and self.salary_max is not None:
            if self.salary_min > self.salary_max:
                raise ValidationError(
                    {"salary_max": "Maximum salary must be greater than or equal to minimum salary."}
                )

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(f"{self.title}-{self.company.company_name}")[:190] or "job"
            slug = base_slug
            counter = 1
            while Job.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        if not self.deadline:
            return False
        return self.deadline < timezone.localdate()

    @property
    def is_accepting_applications(self):
        return self.is_active and not self.is_expired

    @property
    def salary_display(self):
        if self.salary_min and self.salary_max:
            return f"${self.salary_min:,.0f} – ${self.salary_max:,.0f}/yr"
        if self.salary_min:
            return f"From ${self.salary_min:,.0f}/yr"
        if self.salary_max:
            return f"Up to ${self.salary_max:,.0f}/yr"
        return "Competitive / Not disclosed"

    @property
    def skills_list(self):
        if not self.skills_required:
            return []
        return [s.strip() for s in self.skills_required.split(",") if s.strip()]

    @property
    def requirements_list(self):
        return [line.strip("•- ") for line in self.requirements.splitlines() if line.strip()]

    @property
    def applicant_count(self):
        if hasattr(self, "num_applicants"):
            return self.num_applicants
        return self.applications.count()
