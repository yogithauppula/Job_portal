"""Database models for Job Applications and Status Change History."""
import os
from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.validators import validate_pdf_file
from jobs.models import Job


def application_resume_path(instance, filename):
    """Store submitted application resumes cleanly under media/resumes/applications/."""
    base, ext = os.path.splitext(os.path.basename(filename))
    safe_base = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in base)[:60]
    timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
    return (
        f"resumes/applications/{timezone.now().strftime('%Y/%m')}/"
        f"job_{instance.job_id}_user_{instance.applicant_id}_{safe_base}_{timestamp}{ext.lower()}"
    )


class Application(models.Model):
    """Tracks a Job Seeker's application to a specific Job Posting."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending Review"
        REVIEWED = "reviewed", "Reviewed"
        SHORTLISTED = "shortlisted", "Shortlisted"
        INTERVIEW = "interview", "Interview Scheduled"
        HIRED = "hired", "Hired"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    RECRUITER_SETTABLE_STATUSES = [
        Status.PENDING,
        Status.REVIEWED,
        Status.SHORTLISTED,
        Status.INTERVIEW,
        Status.HIRED,
        Status.REJECTED,
    ]

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    resume = models.FileField(
        upload_to=application_resume_path,
        validators=[validate_pdf_file],
        help_text="PDF resume submitted with this application.",
    )
    cover_letter = models.TextField(blank=True, max_length=3000)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    recruiter_notes = models.TextField(
        blank=True,
        max_length=2000,
        help_text="Internal notes visible only to the recruiter and administrators.",
    )
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_at"]
        verbose_name = "Application"
        verbose_name_plural = "Applications"
        constraints = [
            models.UniqueConstraint(
                fields=["job", "applicant"],
                name="unique_job_application",
            )
        ]

    def __str__(self):
        return f"{self.applicant.display_name} → {self.job.title} ({self.get_status_display()})"

    @property
    def resume_filename(self):
        if not self.resume:
            return ""
        return os.path.basename(self.resume.name)

    @property
    def can_withdraw(self):
        return self.status in {
            self.Status.PENDING,
            self.Status.REVIEWED,
            self.Status.SHORTLISTED,
            self.Status.INTERVIEW,
        }

    @property
    def status_css(self):
        mapping = {
            self.Status.PENDING: "pending",
            self.Status.REVIEWED: "reviewed",
            self.Status.SHORTLISTED: "shortlisted",
            self.Status.INTERVIEW: "interview",
            self.Status.HIRED: "hired",
            self.Status.REJECTED: "rejected",
            self.Status.WITHDRAWN: "withdrawn",
        }
        return mapping.get(self.status, "pending")


class ApplicationStatusHistory(models.Model):
    """Audit trail recording every status transition of an application."""

    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="history",
    )
    old_status = models.CharField(max_length=20, choices=Application.Status.choices, blank=True)
    new_status = models.CharField(max_length=20, choices=Application.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="status_changes",
    )
    note = models.CharField(max_length=300, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]
        verbose_name = "Application Status History"
        verbose_name_plural = "Application Status Histories"

    def __str__(self):
        return f"{self.application_id}: {self.old_status or 'NEW'} → {self.new_status}"
