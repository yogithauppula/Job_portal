"""Django Admin configuration for Applications and Status History."""
from django.contrib import admin
from .models import Application, ApplicationStatusHistory


class ApplicationStatusHistoryInline(admin.TabularInline):
    model = ApplicationStatusHistory
    extra = 0
    readonly_fields = ("old_status", "new_status", "changed_by", "note", "changed_at")
    can_delete = False


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("applicant", "job", "company_name", "status", "applied_at", "updated_at")
    list_filter = ("status", "applied_at")
    search_fields = (
        "applicant__username",
        "applicant__email",
        "applicant__first_name",
        "applicant__last_name",
        "job__title",
        "job__company__company_name",
    )
    inlines = [ApplicationStatusHistoryInline]
    date_hierarchy = "applied_at"

    @admin.display(description="Company")
    def company_name(self, obj):
        return obj.job.company.company_name


@admin.register(ApplicationStatusHistory)
class ApplicationStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("application", "old_status", "new_status", "changed_by", "changed_at")
    list_filter = ("new_status", "changed_at")
    readonly_fields = ("application", "old_status", "new_status", "changed_by", "note", "changed_at")
