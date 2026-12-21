"""Django Admin configuration for users and profiles."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import CompanyProfile, JobSeekerProfile, User


class JobSeekerProfileInline(admin.StackedInline):
    model = JobSeekerProfile
    can_delete = False
    extra = 0


class CompanyProfileInline(admin.StackedInline):
    model = CompanyProfile
    can_delete = False
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "display_name", "role", "is_active", "is_staff", "date_joined")
    list_filter = ("role", "is_active", "is_staff", "is_superuser")
    search_fields = ("username", "email", "first_name", "last_name", "phone")
    ordering = ("-date_joined",)

    fieldsets = BaseUserAdmin.fieldsets + (
        ("Role & Contact", {"fields": ("role", "phone")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Role & Contact", {"fields": ("email", "role", "phone")}),
    )

    def get_inlines(self, request, obj=None):
        if obj is None:
            return []
        if obj.role == User.Role.JOB_SEEKER:
            return [JobSeekerProfileInline]
        if obj.role == User.Role.RECRUITER:
            return [CompanyProfileInline]
        return []


@admin.register(JobSeekerProfile)
class JobSeekerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "headline", "location", "experience_years", "has_resume", "updated_at")
    search_fields = ("user__username", "user__email", "headline", "skills", "location")
    list_filter = ("experience_years",)

    @admin.display(boolean=True, description="Resume")
    def has_resume(self, obj):
        return bool(obj.resume)


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ("company_name", "user", "industry", "location", "size", "updated_at")
    search_fields = ("company_name", "user__username", "industry", "location")
    list_filter = ("size", "industry")
