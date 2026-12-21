"""Role-based authorization decorators for protecting Django views."""
from functools import wraps
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):
    """
    Allow access only to authenticated users whose role matches `allowed_roles`.
    Superusers are always permitted when 'admin' is in allowed_roles.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.info(request, "Please sign in to continue.")
                return redirect_to_login(request.get_full_path())

            user_role = getattr(request.user, "role", None)
            is_allowed_admin = request.user.is_superuser and "admin" in allowed_roles
            if user_role in allowed_roles or is_allowed_admin:
                return view_func(request, *args, **kwargs)

            raise PermissionDenied("You do not have permission to access this page.")

        return _wrapped_view

    return decorator


def job_seeker_required(view_func):
    """Restrict view access to Job Seekers only."""
    return role_required("job_seeker")(view_func)


def recruiter_required(view_func):
    """Restrict view access to Recruiters only."""
    return role_required("recruiter")(view_func)


def admin_required(view_func):
    """Restrict view access to Platform Admins / Superusers only."""
    return role_required("admin")(view_func)
