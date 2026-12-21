"""Forms for submitting job applications and updating candidate status."""
from django import forms

from accounts.forms import BaseStyledFormMixin
from accounts.validators import validate_pdf_file
from .models import Application


class ApplicationCreateForm(BaseStyledFormMixin, forms.ModelForm):
    """Application form allowing a fresh PDF upload or reuse of the profile PDF."""

    resume = forms.FileField(
        required=False,
        label="Upload PDF Resume (Optional if saved in profile)",
        widget=forms.FileInput(attrs={"accept": ".pdf,application/pdf"}),
    )

    class Meta:
        model = Application
        fields = ("resume", "cover_letter")
        widgets = {
            "cover_letter": forms.Textarea(
                attrs={
                    "rows": 6,
                    "placeholder": "Share why you are a strong fit for this role, highlight relevant projects, and mention your availability...",
                    "data-char-limit": "3000",
                }
            ),
        }

    def __init__(self, *args, has_profile_resume=False, **kwargs):
        self.has_profile_resume = has_profile_resume
        super().__init__(*args, **kwargs)
        self._apply_styling()

    def clean_resume(self):
        resume = self.cleaned_data.get("resume")
        if resume:
            validate_pdf_file(resume)
        elif not self.has_profile_resume:
            raise forms.ValidationError(
                "Please upload a PDF resume (or save a default resume in your profile first)."
            )
        return resume


class ApplicationStatusUpdateForm(BaseStyledFormMixin, forms.ModelForm):
    """Recruiter form for moving an application through the hiring pipeline."""

    status_note = forms.CharField(
        max_length=300,
        required=False,
        label="Update Note (Optional — recorded in status timeline)",
        widget=forms.TextInput(attrs={"placeholder": "e.g., Technical interview scheduled for Friday 2 PM"}),
    )

    class Meta:
        model = Application
        fields = ("status", "recruiter_notes")
        widgets = {
            "recruiter_notes": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Private internal notes for your hiring team (not shown to candidates)...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Exclude candidate-only 'withdrawn' status from recruiter dropdown
        self.fields["status"].choices = [
            choice
            for choice in Application.Status.choices
            if choice[0] in Application.RECRUITER_SETTABLE_STATUSES
        ]
        self._apply_styling()
