"""URL routes for authentication, profiles, and Admin management."""
from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register_choice, name="register_choice"),
    path("register/job-seeker/", views.register_job_seeker, name="register_job_seeker"),
    path("register/recruiter/", views.register_recruiter, name="register_recruiter"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_redirect, name="dashboard"),
    path("profile/seeker/", views.job_seeker_profile_edit, name="seeker_profile"),
    path("profile/company/", views.recruiter_company_edit, name="company_profile"),
    path("resume/<int:profile_id>/", views.view_profile_resume, name="view_profile_resume"),
    # Custom Admin Panel
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-panel/users/", views.admin_users_list, name="admin_users"),
    path("admin-panel/users/<int:user_id>/toggle/", views.admin_toggle_user_active, name="admin_toggle_user"),
    path("admin-panel/users/<int:user_id>/delete/", views.admin_delete_user, name="admin_delete_user"),
    path("admin-panel/jobs/", views.admin_jobs_list, name="admin_jobs"),
    path("admin-panel/jobs/<int:job_id>/toggle/", views.admin_toggle_job_status, name="admin_toggle_job"),
    path("admin-panel/jobs/<int:job_id>/delete/", views.admin_delete_job, name="admin_delete_job"),
    path("admin-panel/applications/", views.admin_applications_list, name="admin_applications"),
]
