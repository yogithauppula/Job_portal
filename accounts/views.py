"""Views for authentication, profiles, role routing, and custom Admin management."""
import os
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import admin_required, job_seeker_required, recruiter_required
from .forms import (
    CompanyProfileForm,
    JobSeekerProfileForm,
    JobSeekerRegistrationForm,
    LoginForm,
    RecruiterRegistrationForm,
    UserBasicInfoForm,
)
from .models import CompanyProfile, JobSeekerProfile, User


def register_choice(request):
    """Let new users pick whether to join as a Job Seeker or Recruiter."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    return render(request, "accounts/register_choice.html")


def register_job_seeker(request):
    """Handle Job Seeker account registration."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = JobSeekerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome, {user.display_name}! Complete your profile and upload your PDF resume to start applying.",
            )
            return redirect("accounts:seeker_profile")
    else:
        form = JobSeekerRegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form, "role_label": "Job Seeker", "is_recruiter": False},
    )


def register_recruiter(request):
    """Handle Recruiter account registration."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = RecruiterRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome, {user.display_name}! Finish your company profile and post your first job.",
            )
            return redirect("accounts:company_profile")
    else:
        form = RecruiterRegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form, "role_label": "Recruiter", "is_recruiter": True},
    )


def login_view(request):
    """Authenticate user by username or email and redirect to their role dashboard."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if not form.cleaned_data.get("remember_me"):
                request.session.set_expiry(0)  # Expire on browser close
            messages.success(request, f"Welcome back, {user.display_name}!")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect("accounts:dashboard")
    else:
        form = LoginForm(request)

    return render(request, "accounts/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    """Sign out the current user via POST request (CSRF-protected)."""
    logout(request)
    messages.info(request, "You have been signed out safely.")
    return redirect("jobs:home")


@login_required
def dashboard_redirect(request):
    """Send each authenticated user to the dashboard appropriate for their role."""
    user = request.user
    if user.is_admin_user:
        return redirect("accounts:admin_dashboard")
    if user.is_recruiter:
        return redirect("jobs:recruiter_dashboard")
    return redirect("applications:seeker_dashboard")


@job_seeker_required
def job_seeker_profile_edit(request):
    """Create/update a Job Seeker's personal info, skills, and PDF resume."""
    profile, _ = JobSeekerProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        user_form = UserBasicInfoForm(request.POST, instance=request.user)
        profile_form = JobSeekerProfileForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile has been updated successfully.")
            return redirect("accounts:seeker_profile")
        messages.error(request, "Please fix the highlighted errors below.")
    else:
        user_form = UserBasicInfoForm(instance=request.user)
        profile_form = JobSeekerProfileForm(instance=profile)

    return render(
        request,
        "accounts/seeker_profile.html",
        {"user_form": user_form, "profile_form": profile_form, "profile": profile},
    )


@login_required
def view_profile_resume(request, profile_id):
    """
    Authorized download/preview for a Job Seeker's profile PDF resume.
    Accessible by the profile owner, admins, or a recruiter who received an
    application from that job seeker.
    """
    from applications.models import Application

    profile = get_object_or_404(JobSeekerProfile, pk=profile_id)
    if not profile.resume:
        raise Http404("No resume has been uploaded for this profile.")

    user = request.user
    has_applied_to_recruiter = Application.objects.filter(
        applicant=profile.user, job__recruiter=user
    ).exists()

    if not (user == profile.user or user.is_admin_user or has_applied_to_recruiter):
        raise PermissionDenied("You are not authorized to access this resume.")

    try:
        file_handle = profile.resume.open("rb")
    except FileNotFoundError as exc:
        raise Http404("Resume file not found on server.") from exc

    inline = request.GET.get("preview") == "1"
    safe_name = os.path.basename(profile.resume.name)
    return FileResponse(
        file_handle,
        as_attachment=not inline,
        filename=safe_name,
        content_type="application/pdf",
    )


@recruiter_required
def recruiter_company_edit(request):
    """Create/update the logged-in Recruiter's Company Profile."""
    company, _ = CompanyProfile.objects.get_or_create(
        user=request.user,
        defaults={"company_name": f"{request.user.display_name} Company"},
    )

    if request.method == "POST":
        user_form = UserBasicInfoForm(request.POST, instance=request.user)
        company_form = CompanyProfileForm(request.POST, instance=company)
        if user_form.is_valid() and company_form.is_valid():
            user_form.save()
            company_form.save()
            messages.success(request, "Company profile saved successfully.")
            return redirect("accounts:company_profile")
        messages.error(request, "Please fix the highlighted errors below.")
    else:
        user_form = UserBasicInfoForm(instance=request.user)
        company_form = CompanyProfileForm(instance=company)

    return render(
        request,
        "accounts/company_profile.html",
        {"user_form": user_form, "company_form": company_form, "company": company},
    )


# ---------------------------------------------------------------------------
# Custom Admin Management Dashboard (in addition to /admin/)
# ---------------------------------------------------------------------------

@admin_required
def admin_dashboard(request):
    """Platform-wide KPIs and recent activity for Administrators."""
    from applications.models import Application
    from jobs.models import Job

    context = {
        "total_users": User.objects.count(),
        "total_seekers": User.objects.filter(role=User.Role.JOB_SEEKER).count(),
        "total_recruiters": User.objects.filter(role=User.Role.RECRUITER).count(),
        "total_jobs": Job.objects.count(),
        "active_jobs": Job.objects.filter(is_active=True).count(),
        "total_applications": Application.objects.count(),
        "recent_users": User.objects.order_by("-date_joined")[:6],
        "recent_jobs": Job.objects.select_related("company", "recruiter").order_by("-created_at")[:6],
        "recent_applications": Application.objects.select_related(
            "job", "job__company", "applicant"
        ).order_by("-applied_at")[:6],
    }
    return render(request, "accounts/admin_dashboard.html", context)


@admin_required
def admin_users_list(request):
    """List, search, and filter all platform users."""
    role = request.GET.get("role", "").strip()
    q = request.GET.get("q", "").strip()

    users = User.objects.annotate(
        jobs_posted=Count("posted_jobs", distinct=True),
        applications_sent=Count("applications", distinct=True),
    ).order_by("-date_joined")

    if role in dict(User.Role.choices):
        users = users.filter(role=role)
    if q:
        users = users.filter(
            Q(username__icontains=q)
            | Q(email__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )

    return render(
        request,
        "accounts/admin_users.html",
        {"users": users, "selected_role": role, "query": q, "role_choices": User.Role.choices},
    )


@admin_required
@require_POST
def admin_toggle_user_active(request, user_id):
    """Activate or deactivate a user account (prevents self-lockout)."""
    target = get_object_or_404(User, pk=user_id)
    if target == request.user:
        messages.warning(request, "You cannot deactivate your own admin account.")
        return redirect("accounts:admin_users")

    target.is_active = not target.is_active
    target.save(update_fields=["is_active"])
    state = "activated" if target.is_active else "deactivated"
    messages.success(request, f"User '{target.username}' has been {state}.")
    return redirect("accounts:admin_users")


@admin_required
@require_POST
def admin_delete_user(request, user_id):
    """Delete a non-self user account from the platform."""
    target = get_object_or_404(User, pk=user_id)
    if target == request.user:
        messages.warning(request, "You cannot delete your own admin account.")
        return redirect("accounts:admin_users")

    username = target.username
    target.delete()
    messages.success(request, f"User '{username}' has been permanently deleted.")
    return redirect("accounts:admin_users")


@admin_required
def admin_jobs_list(request):
    """View and moderate all job postings."""
    from jobs.models import Job

    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    jobs = (
        Job.objects.select_related("company", "recruiter", "category")
        .annotate(num_applicants=Count("applications"))
        .order_by("-created_at")
    )
    if q:
        jobs = jobs.filter(
            Q(title__icontains=q)
            | Q(company__company_name__icontains=q)
            | Q(location__icontains=q)
        )
    if status == "active":
        jobs = jobs.filter(is_active=True)
    elif status == "inactive":
        jobs = jobs.filter(is_active=False)

    return render(
        request,
        "accounts/admin_jobs.html",
        {"jobs": jobs, "query": q, "selected_status": status},
    )


@admin_required
@require_POST
def admin_toggle_job_status(request, job_id):
    """Admin quick-toggle to pause or re-activate any job posting."""
    from jobs.models import Job

    job = get_object_or_404(Job, pk=job_id)
    job.is_active = not job.is_active
    job.save(update_fields=["is_active"])
    state = "activated" if job.is_active else "paused"
    messages.success(request, f"Job '{job.title}' has been {state}.")
    return redirect("accounts:admin_jobs")


@admin_required
@require_POST
def admin_delete_job(request, job_id):
    """Admin deletion of any job posting."""
    from jobs.models import Job

    job = get_object_or_404(Job, pk=job_id)
    title = job.title
    job.delete()
    messages.success(request, f"Job '{title}' has been removed.")
    return redirect("accounts:admin_jobs")


@admin_required
def admin_applications_list(request):
    """Monitor all submitted applications across the portal."""
    from applications.models import Application

    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()

    applications = Application.objects.select_related(
        "job", "job__company", "applicant"
    ).order_by("-applied_at")

    if status in dict(Application.Status.choices):
        applications = applications.filter(status=status)
    if q:
        applications = applications.filter(
            Q(job__title__icontains=q)
            | Q(job__company__company_name__icontains=q)
            | Q(applicant__username__icontains=q)
            | Q(applicant__first_name__icontains=q)
            | Q(applicant__last_name__icontains=q)
            | Q(applicant__email__icontains=q)
        )

    return render(
        request,
        "accounts/admin_applications.html",
        {
            "applications": applications,
            "selected_status": status,
            "query": q,
            "status_choices": Application.Status.choices,
        },
    )


def permission_denied_view(request, exception=None):
    return render(request, "errors/403.html", {"message": str(exception or "")}, status=403)


def page_not_found_view(request, exception=None):
    return render(request, "errors/404.html", status=404)
