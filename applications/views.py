"""Views for job applications, dashboards, status updates, and secure PDF downloads."""
import os
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import job_seeker_required, recruiter_required
from accounts.models import JobSeekerProfile
from jobs.models import Job

from .forms import ApplicationCreateForm, ApplicationStatusUpdateForm
from .models import Application, ApplicationStatusHistory


# ---------------------------------------------------------------------------
# Job Seeker Workflow
# ---------------------------------------------------------------------------

@job_seeker_required
def job_seeker_dashboard(request):
    """Dashboard summarizing a Job Seeker's profile, applications, and latest jobs."""
    profile, _ = JobSeekerProfile.objects.get_or_create(user=request.user)
    apps = Application.objects.filter(applicant=request.user).select_related(
        "job", "job__company", "job__category"
    )
    applied_job_ids = list(apps.values_list("job_id", flat=True))

    today = timezone.localdate()
    recommended_jobs = (
        Job.objects.filter(is_active=True)
        .filter(Q(deadline__isnull=True) | Q(deadline__gte=today))
        .exclude(id__in=applied_job_ids)
        .select_related("company", "category")
        .order_by("-created_at")[:4]
    )

    context = {
        "profile": profile,
        "total_applied": apps.count(),
        "pending_count": apps.filter(
            status__in=[Application.Status.PENDING, Application.Status.REVIEWED]
        ).count(),
        "shortlisted_count": apps.filter(
            status__in=[Application.Status.SHORTLISTED, Application.Status.INTERVIEW]
        ).count(),
        "hired_count": apps.filter(status=Application.Status.HIRED).count(),
        "recent_applications": apps.order_by("-applied_at")[:6],
        "recommended_jobs": recommended_jobs,
    }
    return render(request, "applications/seeker_dashboard.html", context)


@job_seeker_required
def apply_for_job(request, slug):
    """Allow a Job Seeker to apply to an active, non-expired job with a PDF resume."""
    job = get_object_or_404(Job.objects.select_related("company", "category"), slug=slug)

    existing = Application.objects.filter(job=job, applicant=request.user).first()
    if existing:
        messages.info(request, "You have already applied for this job.")
        return redirect("applications:detail", pk=existing.pk)

    if not job.is_accepting_applications:
        messages.error(request, "This job posting is no longer accepting applications.")
        return redirect("jobs:job_detail", slug=job.slug)

    profile, _ = JobSeekerProfile.objects.get_or_create(user=request.user)
    has_profile_resume = bool(profile.resume)

    if request.method == "POST":
        form = ApplicationCreateForm(
            request.POST,
            request.FILES,
            has_profile_resume=has_profile_resume,
        )
        if form.is_valid():
            try:
                with transaction.atomic():
                    application = form.save(commit=False)
                    application.job = job
                    application.applicant = request.user
                    application.status = Application.Status.PENDING

                    uploaded = form.cleaned_data.get("resume")
                    if uploaded:
                        application.resume = uploaded
                    elif has_profile_resume:
                        # Copy profile PDF snapshot so later profile edits don't alter past applications
                        profile.resume.open("rb")
                        try:
                            pdf_bytes = profile.resume.read()
                        finally:
                            profile.resume.close()
                        application.resume.save(
                            os.path.basename(profile.resume.name),
                            ContentFile(pdf_bytes),
                            save=False,
                        )

                    application.save()
                    ApplicationStatusHistory.objects.create(
                        application=application,
                        old_status="",
                        new_status=Application.Status.PENDING,
                        changed_by=request.user,
                        note="Application submitted by candidate.",
                    )
            except IntegrityError:
                messages.info(request, "You have already applied for this job.")
                return redirect("jobs:job_detail", slug=job.slug)

            messages.success(request, f"Your application for '{job.title}' has been submitted!")
            return redirect("applications:detail", pk=application.pk)
        messages.error(request, "Please fix the errors below before submitting.")
    else:
        form = ApplicationCreateForm(has_profile_resume=has_profile_resume)

    return render(
        request,
        "applications/apply.html",
        {"form": form, "job": job, "profile": profile, "has_profile_resume": has_profile_resume},
    )


@job_seeker_required
def my_applications(request):
    """List and filter all jobs the logged-in Job Seeker has applied to."""
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()

    apps = Application.objects.filter(applicant=request.user).select_related(
        "job", "job__company", "job__category"
    )
    if status in dict(Application.Status.choices):
        apps = apps.filter(status=status)
    if q:
        apps = apps.filter(
            Q(job__title__icontains=q)
            | Q(job__company__company_name__icontains=q)
            | Q(job__location__icontains=q)
        )

    return render(
        request,
        "applications/my_applications.html",
        {
            "applications": apps.order_by("-applied_at"),
            "selected_status": status,
            "query": q,
            "status_choices": Application.Status.choices,
        },
    )


@job_seeker_required
@require_POST
def withdraw_application(request, pk):
    """Allow an applicant to withdraw an open application."""
    application = get_object_or_404(Application, pk=pk, applicant=request.user)
    if not application.can_withdraw:
        messages.warning(request, "This application can no longer be withdrawn.")
        return redirect("applications:detail", pk=application.pk)

    old_status = application.status
    with transaction.atomic():
        application.status = Application.Status.WITHDRAWN
        application.save(update_fields=["status", "updated_at"])
        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=Application.Status.WITHDRAWN,
            changed_by=request.user,
            note="Withdrawn by candidate.",
        )

    messages.info(request, f"Your application for '{application.job.title}' has been withdrawn.")
    return redirect("applications:my_applications")


# ---------------------------------------------------------------------------
# Recruiter Applicant Management
# ---------------------------------------------------------------------------

@recruiter_required
def recruiter_applicants(request):
    """View, search, and filter applicants across all of the recruiter's jobs."""
    job_id = request.GET.get("job", "").strip()
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()

    recruiter_jobs = Job.objects.filter(recruiter=request.user).order_by("-created_at")
    apps = (
        Application.objects.filter(job__recruiter=request.user)
        .select_related("job", "job__company", "applicant", "applicant__seeker_profile")
        .order_by("-applied_at")
    )

    selected_job = None
    if job_id.isdigit():
        selected_job = recruiter_jobs.filter(pk=int(job_id)).first()
        if selected_job:
            apps = apps.filter(job=selected_job)
    if status in dict(Application.Status.choices):
        apps = apps.filter(status=status)
    if q:
        apps = apps.filter(
            Q(applicant__first_name__icontains=q)
            | Q(applicant__last_name__icontains=q)
            | Q(applicant__username__icontains=q)
            | Q(applicant__email__icontains=q)
            | Q(applicant__seeker_profile__skills__icontains=q)
            | Q(job__title__icontains=q)
        )

    settable_statuses = [
        (value, label)
        for value, label in Application.Status.choices
        if value in Application.RECRUITER_SETTABLE_STATUSES
    ]

    return render(
        request,
        "applications/recruiter_applicants.html",
        {
            "applications": apps,
            "recruiter_jobs": recruiter_jobs,
            "selected_job": selected_job,
            "selected_status": status,
            "query": q,
            "status_choices": Application.Status.choices,
            "settable_statuses": settable_statuses,
        },
    )


@recruiter_required
@require_POST
def update_application_status(request, pk):
    """
    Update an application's status and internal notes.
    Supports both standard form POST redirects and AJAX JSON fetch requests.
    """
    application = get_object_or_404(
        Application.objects.select_related("job", "applicant"),
        pk=pk,
        job__recruiter=request.user,
    )
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    new_status = request.POST.get("status", "").strip()
    if new_status not in Application.RECRUITER_SETTABLE_STATUSES:
        if is_ajax:
            return JsonResponse({"ok": False, "error": "Invalid status selected."}, status=400)
        messages.error(request, "Invalid status selected.")
        return redirect("applications:detail", pk=application.pk)

    status_note = request.POST.get("status_note", "").strip()[:300]
    recruiter_notes = request.POST.get("recruiter_notes")
    old_status = application.status

    with transaction.atomic():
        application.status = new_status
        fields_to_update = ["status", "updated_at"]
        if recruiter_notes is not None:
            application.recruiter_notes = recruiter_notes.strip()[:2000]
            fields_to_update.append("recruiter_notes")
        application.save(update_fields=fields_to_update)

        if old_status != new_status or status_note:
            ApplicationStatusHistory.objects.create(
                application=application,
                old_status=old_status,
                new_status=new_status,
                changed_by=request.user,
                note=status_note or f"Status updated to {application.get_status_display()}.",
            )

    if is_ajax:
        return JsonResponse(
            {
                "ok": True,
                "status": application.status,
                "status_label": application.get_status_display(),
                "status_css": application.status_css,
                "message": f"Updated {application.applicant.display_name} to {application.get_status_display()}.",
            }
        )

    messages.success(
        request,
        f"Updated {application.applicant.display_name}'s status to {application.get_status_display()}.",
    )
    next_url = (request.POST.get("next") or "").strip()
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("applications:detail", pk=application.pk)


# ---------------------------------------------------------------------------
# Shared Authorized Views (Detail & Resume Download)
# ---------------------------------------------------------------------------

def _can_view_application(user, application):
    return (
        user == application.applicant
        or user == application.job.recruiter
        or user.is_admin_user
    )


@login_required
def application_detail(request, pk):
    """Display full application details, timeline history, and recruiter review panel."""
    application = get_object_or_404(
        Application.objects.select_related(
            "job", "job__company", "job__category", "job__recruiter", "applicant"
        ).prefetch_related("history__changed_by"),
        pk=pk,
    )
    if not _can_view_application(request.user, application):
        raise PermissionDenied("You are not authorized to view this application.")

    applicant_profile = JobSeekerProfile.objects.filter(user=application.applicant).first()
    is_recruiter_owner = request.user == application.job.recruiter
    is_applicant = request.user == application.applicant
    status_form = ApplicationStatusUpdateForm(instance=application) if is_recruiter_owner else None

    return render(
        request,
        "applications/application_detail.html",
        {
            "application": application,
            "applicant_profile": applicant_profile,
            "history": application.history.all(),
            "is_recruiter_owner": is_recruiter_owner,
            "is_applicant": is_applicant,
            "status_form": status_form,
        },
    )


@login_required
def download_resume(request, pk):
    """
    Securely serve an application's PDF resume only to the applicant,
    the job's owning recruiter, or a platform administrator.
    Pass ?preview=1 to view inline inside the browser.
    """
    application = get_object_or_404(
        Application.objects.select_related("job", "applicant"),
        pk=pk,
    )
    if not _can_view_application(request.user, application):
        raise PermissionDenied("You are not authorized to download this resume.")

    if not application.resume:
        raise Http404("No resume attached to this application.")

    try:
        file_handle = application.resume.open("rb")
    except FileNotFoundError as exc:
        raise Http404("Resume file could not be found on the server.") from exc

    inline = request.GET.get("preview") == "1"
    safe_name = os.path.basename(application.resume.name)
    return FileResponse(
        file_handle,
        as_attachment=not inline,
        filename=safe_name,
        content_type="application/pdf",
    )
