"""Views for public job discovery and Recruiter job management (CRUD)."""
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import recruiter_required
from accounts.models import CompanyProfile, User
from applications.models import Application

from .forms import JobForm, JobSearchForm
from .models import Category, Job


def _active_open_jobs_qs():
    """Return active jobs whose deadline has not passed (or has no deadline)."""
    today = timezone.localdate()
    return (
        Job.objects.filter(is_active=True)
        .filter(Q(deadline__isnull=True) | Q(deadline__gte=today))
        .select_related("company", "category")
        .annotate(num_applicants=Count("applications"))
    )


def home(request):
    """Landing page with hero search, stats, categories, and latest jobs."""
    open_jobs = _active_open_jobs_qs()
    featured_jobs = open_jobs.order_by("-created_at")[:6]
    categories = (
        Category.objects.annotate(
            active_job_count=Count(
                "jobs",
                filter=Q(jobs__is_active=True)
                & (Q(jobs__deadline__isnull=True) | Q(jobs__deadline__gte=timezone.localdate())),
            )
        )
        .order_by("-active_job_count", "name")[:8]
    )

    stats = {
        "open_jobs": open_jobs.count(),
        "companies": CompanyProfile.objects.count(),
        "candidates": User.objects.filter(role=User.Role.JOB_SEEKER).count(),
        "applications": Application.objects.count(),
    }

    return render(
        request,
        "jobs/home.html",
        {
            "featured_jobs": featured_jobs,
            "categories": categories,
            "stats": stats,
        },
    )


def job_list(request):
    """Browse, search, filter, sort, and paginate open job postings."""
    form = JobSearchForm(request.GET or None)
    jobs = _active_open_jobs_qs()
    active_filters = False

    if form.is_valid():
        data = form.cleaned_data
        q = (data.get("q") or "").strip()
        location = (data.get("location") or "").strip()
        category = data.get("category")
        job_type = data.get("job_type")
        experience_level = data.get("experience_level")
        min_salary = data.get("min_salary")
        sort = data.get("sort") or "-created_at"

        if q:
            jobs = jobs.filter(
                Q(title__icontains=q)
                | Q(skills_required__icontains=q)
                | Q(description__icontains=q)
                | Q(company__company_name__icontains=q)
            )
            active_filters = True
        if location:
            jobs = jobs.filter(location__icontains=location)
            active_filters = True
        if category:
            jobs = jobs.filter(category=category)
            active_filters = True
        if job_type:
            jobs = jobs.filter(job_type=job_type)
            active_filters = True
        if experience_level:
            jobs = jobs.filter(experience_level=experience_level)
            active_filters = True
        if min_salary is not None:
            jobs = jobs.filter(Q(salary_max__gte=min_salary) | Q(salary_min__gte=min_salary))
            active_filters = True

        allowed_sorts = {"-created_at", "created_at", "-salary_max", "title"}
        jobs = jobs.order_by(sort if sort in allowed_sorts else "-created_at")
    else:
        jobs = jobs.order_by("-created_at")

    paginator = Paginator(jobs, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Keep query parameters intact across pagination links
    query_params = request.GET.copy()
    query_params.pop("page", None)

    applied_job_ids = set()
    if request.user.is_authenticated and request.user.is_job_seeker:
        applied_job_ids = set(
            Application.objects.filter(applicant=request.user).values_list("job_id", flat=True)
        )

    return render(
        request,
        "jobs/job_list.html",
        {
            "form": form,
            "page_obj": page_obj,
            "total_results": paginator.count,
            "active_filters": active_filters,
            "query_string": query_params.urlencode(),
            "applied_job_ids": applied_job_ids,
        },
    )


def job_detail(request, slug):
    """Show full job details, company card, application state, and related jobs."""
    job = get_object_or_404(
        Job.objects.select_related("company", "category", "recruiter").annotate(
            num_applicants=Count("applications")
        ),
        slug=slug,
    )

    user_application = None
    if request.user.is_authenticated and request.user.is_job_seeker:
        user_application = Application.objects.filter(job=job, applicant=request.user).first()

    related_jobs = (
        _active_open_jobs_qs()
        .exclude(pk=job.pk)
        .filter(Q(category=job.category) | Q(job_type=job.job_type))
        .order_by("-created_at")[:3]
    )

    is_owner = request.user.is_authenticated and job.recruiter == request.user

    return render(
        request,
        "jobs/job_detail.html",
        {
            "job": job,
            "user_application": user_application,
            "related_jobs": related_jobs,
            "is_owner": is_owner,
        },
    )


# ---------------------------------------------------------------------------
# Recruiter Dashboard & Job CRUD
# ---------------------------------------------------------------------------

@recruiter_required
def recruiter_dashboard(request):
    """Recruiter overview showing hiring KPIs, recent jobs, and recent applicants."""
    company, _ = CompanyProfile.objects.get_or_create(
        user=request.user,
        defaults={"company_name": f"{request.user.display_name} Company"},
    )
    my_jobs = Job.objects.filter(recruiter=request.user).annotate(
        num_applicants=Count("applications")
    )
    my_apps = Application.objects.filter(job__recruiter=request.user)

    context = {
        "company": company,
        "total_jobs": my_jobs.count(),
        "active_jobs": my_jobs.filter(is_active=True).count(),
        "total_applicants": my_apps.count(),
        "pending_count": my_apps.filter(status=Application.Status.PENDING).count(),
        "shortlisted_count": my_apps.filter(
            status__in=[Application.Status.SHORTLISTED, Application.Status.INTERVIEW]
        ).count(),
        "hired_count": my_apps.filter(status=Application.Status.HIRED).count(),
        "recent_jobs": my_jobs.order_by("-created_at")[:5],
        "recent_applications": my_apps.select_related(
            "job", "applicant", "applicant__seeker_profile"
        ).order_by("-applied_at")[:6],
    }
    return render(request, "jobs/recruiter_dashboard.html", context)


@recruiter_required
def recruiter_jobs(request):
    """List all jobs posted by the logged-in recruiter with filter controls."""
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()

    jobs = (
        Job.objects.filter(recruiter=request.user)
        .select_related("category", "company")
        .annotate(num_applicants=Count("applications"))
        .order_by("-created_at")
    )
    if status == "active":
        jobs = jobs.filter(is_active=True)
    elif status == "paused":
        jobs = jobs.filter(is_active=False)
    if q:
        jobs = jobs.filter(Q(title__icontains=q) | Q(location__icontains=q))

    return render(
        request,
        "jobs/recruiter_jobs.html",
        {"jobs": jobs, "selected_status": status, "query": q},
    )


@recruiter_required
def job_create(request):
    """Create a new job posting linked to the recruiter's company profile."""
    company, _ = CompanyProfile.objects.get_or_create(
        user=request.user,
        defaults={"company_name": f"{request.user.display_name} Company"},
    )

    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.recruiter = request.user
            job.company = company
            job.save()
            messages.success(request, f"Job '{job.title}' has been posted successfully!")
            return redirect("jobs:recruiter_jobs")
        messages.error(request, "Please correct the errors below before posting.")
    else:
        form = JobForm()

    return render(
        request,
        "jobs/job_form.html",
        {"form": form, "company": company, "is_edit": False},
    )


@recruiter_required
def job_update(request, pk):
    """Update an existing job posting owned by the logged-in recruiter."""
    job = get_object_or_404(Job, pk=pk, recruiter=request.user)

    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, f"Job '{job.title}' has been updated.")
            return redirect("jobs:recruiter_jobs")
        messages.error(request, "Please correct the errors below.")
    else:
        form = JobForm(instance=job)

    return render(
        request,
        "jobs/job_form.html",
        {"form": form, "job": job, "company": job.company, "is_edit": True},
    )


@recruiter_required
def job_delete(request, pk):
    """Confirm and delete a job posting owned by the logged-in recruiter."""
    job = get_object_or_404(Job, pk=pk, recruiter=request.user)

    if request.method == "POST":
        title = job.title
        job.delete()
        messages.success(request, f"Job '{title}' and its associated applications were deleted.")
        return redirect("jobs:recruiter_jobs")

    return render(request, "jobs/job_confirm_delete.html", {"job": job})


@recruiter_required
@require_POST
def job_toggle_active(request, pk):
    """Quickly pause or reopen a recruiter's job posting."""
    job = get_object_or_404(Job, pk=pk, recruiter=request.user)
    job.is_active = not job.is_active
    job.save(update_fields=["is_active"])
    state = "reopened" if job.is_active else "paused"
    messages.success(request, f"Job '{job.title}' is now {state}.")
    return redirect(request.POST.get("next") or "jobs:recruiter_jobs")
