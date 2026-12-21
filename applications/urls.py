"""URL routes for job applications, dashboards, status updates, and resume downloads."""
from django.urls import path
from . import views

app_name = "applications"

urlpatterns = [
    path("dashboard/", views.job_seeker_dashboard, name="seeker_dashboard"),
    path("my-applications/", views.my_applications, name="my_applications"),
    path("apply/<slug:slug>/", views.apply_for_job, name="apply"),
    path("recruiter/applicants/", views.recruiter_applicants, name="recruiter_applicants"),
    path("<int:pk>/", views.application_detail, name="detail"),
    path("<int:pk>/status/", views.update_application_status, name="update_status"),
    path("<int:pk>/withdraw/", views.withdraw_application, name="withdraw"),
    path("<int:pk>/resume/", views.download_resume, name="download_resume"),
]
