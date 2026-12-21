"""Django Admin configuration for Categories and Job Postings."""
from django.contrib import admin
from .models import Category, Job


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "job_count")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)

    @admin.display(description="Jobs")
    def job_count(self, obj):
        return obj.jobs.count()


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "company",
        "category",
        "job_type",
        "experience_level",
        "location",
        "is_active",
        "deadline",
        "created_at",
    )
    list_filter = ("is_active", "job_type", "experience_level", "category", "created_at")
    search_fields = ("title", "company__company_name", "location", "skills_required", "description")
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ("is_active",)
    date_hierarchy = "created_at"
