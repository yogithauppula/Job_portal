"""Forms for creating, editing, and searching job postings."""
from django import forms
from django.utils import timezone

from accounts.forms import BaseStyledFormMixin
from .models import Category, Job


class JobForm(BaseStyledFormMixin, forms.ModelForm):
    """Recruiter form for posting or updating a job."""

    class Meta:
        model = Job
        fields = (
            "title",
            "category",
            "location",
            "job_type",
            "experience_level",
            "salary_min",
            "salary_max",
            "deadline",
            "skills_required",
            "description",
            "requirements",
            "is_active",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Senior Python Django Developer"}),
            "location": forms.TextInput(attrs={"placeholder": "e.g., Bengaluru, India / Remote"}),
            "salary_min": forms.NumberInput(attrs={"placeholder": "e.g., 65000", "min": 0}),
            "salary_max": forms.NumberInput(attrs={"placeholder": "e.g., 95000", "min": 0}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
            "skills_required": forms.TextInput(attrs={"placeholder": "Python, Django, MySQL, REST APIs, JavaScript"}),
            "description": forms.Textarea(
                attrs={
                    "rows": 6,
                    "placeholder": "Describe the role, team, day-to-day responsibilities, and impact...",
                }
            ),
            "requirements": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "List required qualifications and skills (one per line)...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "Select a category"
        self.fields["is_active"].label = "Publish immediately (visible to job seekers)"
        self._apply_styling()

    def clean(self):
        cleaned = super().clean()
        salary_min = cleaned.get("salary_min")
        salary_max = cleaned.get("salary_max")
        deadline = cleaned.get("deadline")

        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            self.add_error("salary_max", "Maximum salary must be greater than or equal to minimum salary.")

        # Enforce future deadline only when creating or changing to a new past date
        if deadline and deadline < timezone.localdate():
            if not self.instance.pk or deadline != self.instance.deadline:
                self.add_error("deadline", "Application deadline cannot be in the past.")

        return cleaned


class JobSearchForm(forms.Form):
    """GET filter form for searching and sorting public job postings."""

    SORT_CHOICES = (
        ("-created_at", "Newest First"),
        ("created_at", "Oldest First"),
        ("-salary_max", "Highest Salary"),
        ("title", "Title (A–Z)"),
    )

    q = forms.CharField(required=False, label="Keyword")
    location = forms.CharField(required=False, label="Location")
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="All Categories",
    )
    job_type = forms.ChoiceField(
        choices=[("", "All Job Types")] + list(Job.JobType.choices),
        required=False,
    )
    experience_level = forms.ChoiceField(
        choices=[("", "All Experience Levels")] + list(Job.ExperienceLevel.choices),
        required=False,
    )
    min_salary = forms.IntegerField(required=False, min_value=0)
    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False, initial="-created_at")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-control form-select"
            else:
                field.widget.attrs["class"] = "form-control"
        self.fields["q"].widget.attrs["placeholder"] = "Job title, skill, or company"
        self.fields["location"].widget.attrs["placeholder"] = "City or Remote"
        self.fields["min_salary"].widget.attrs["placeholder"] = "Min salary (USD)"
