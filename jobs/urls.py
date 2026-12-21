"""URL routes for home, job search/detail, and recruiter job CRUD."""
from django.urls import path
from . import views

app_name = "jobs"

urlpatterns = [
    path("", views.home, name="home"),
    path("jobs/", views.job_list, name="job_list"),
    path("jobs/<slug:slug>/", views.job_detail, name="job_detail"),
    # Recruiter routes
    path("recruiter/dashboard/", views.recruiter_dashboard, name="recruiter_dashboard"),
    path("recruiter/jobs/", views.recruiter_jobs, name="recruiter_jobs"),
    path("recruiter/jobs/new/", views.job_create, name="job_create"),
    path("recruiter/jobs/<int:pk>/edit/", views.job_update, name="job_update"),
    path("recruiter/jobs/<int:pk>/delete/", views.job_delete, name="job_delete"),
    path("recruiter/jobs/<int:pk>/toggle/", views.job_toggle_active, name="job_toggle_active"),
]
